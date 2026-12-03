"""Score H6 predictions (`eval.heat_h6_fit`) against the frozen pipeline volumes of the same instances.  numpy only.

    python -m eval.heat_h6_report dev  --pkl single=... food=... --preds preds_dev_gbm.json [preds_dev_nn.json ..] --out results/heat/h6/dev.md
    python -m eval.heat_h6_report xfer --pkl tag=... [..] --preds preds_ng.json --key xfer [--key-nn xfer_nn] --out OUT.md

Units: per (scene, name) APE of the sum of the name's volumes against the sum of its scored GT items (per-name), and per scored GT item (strict: the instance matched to the item, missed = 100 %).
Scene-clustered bootstrap (2000 draws) of the median; paired deltas of medians vs the reference arm on the same units.
"""
from __future__ import annotations

import argparse
import json
import pickle
from pathlib import Path

import numpy as np

from eval import volseg_score as VS

B = 2000


class _Compat(pickle.Unpickler):
    """read pickles written under numpy 2 (cluster) with numpy 1.x (laptop): numpy._core -> numpy.core"""

    def find_class(self, module, name):
        return super().find_class(module.replace("numpy._core", "numpy.core"), name)


def load(specs: list[str]) -> dict[str, dict]:
    recs = {}
    for sp in specs:
        tag, path = sp.split("=", 1)
        for r in _Compat(open(path, "rb")).load()["recs"]:
            r["uid"], r["tag"] = f"{tag}:{r['scene']}", tag
            recs[r["uid"]] = r
    return recs


def merge_preds(files: list[str], key: str | None = None) -> dict:
    out: dict = {}

    def mg(d, s):
        for k, v in s.items():
            if isinstance(v, dict) and isinstance(d.get(k), dict):
                mg(d[k], v)
            else:
                d[k] = v
    for f in files:
        j = json.loads(Path(f).read_text())
        mg(out, j if key is None else {key: j.get(key, {})})
    return out


# ----------------------------------------------------------------------------- estimators per (scene, name)
def consistency(vs: dict[str, float], corr: float, rho: float) -> dict[str, float]:
    s = sum(vs.values())
    return {k: (v * corr * rho / s if s > 0 else v) for k, v in vs.items()}


def name_arms(rec: dict, P: dict, proto: str, rhos: dict) -> dict[str, dict[str, float]]:
    """arm -> {name: estimated volume} for one scene."""
    uid = rec["uid"]
    arms: dict[str, dict[str, float]] = {}
    nr = {r["name"]: r for r in rec["name_rows"]}
    arms["A1 + frozen pipeline volume"] = {n: r["pipe_A1"] for n, r in nr.items()}
    if "pipe_oracle" in next(iter(nr.values())):
        arms["oracle identity + frozen pipeline volume (ceiling, GT)"] = {n: r["pipe_oracle"] for n, r in nr.items()}
    arms["H2 soft allocation (phase 1)"] = {n: r["h2"] for n, r in nr.items()}
    # instance model: corrected instance volumes summed by assigned name
    ip = (P.get(proto, {}).get("inst", {}) or {}).get(uid)
    if ip is not None:
        for key, lab in (("gbmi", "H6-I corrected (GBM)"), ("bias", "bias-only correction")):
            est = {n: 0.0 for n in nr}
            for row in rec["inst"]:
                v = ip.get(str(row["id"]))
                if v is not None and row["name"] in est:
                    est[row["name"]] += row["pipe"] * float(np.exp(v[key]))
            arms[lab] = est
    npred = (P.get(proto, {}).get("name", {}) or {}).get(uid, {})
    for nm in nr:
        for arm, v in (npred.get(nm) or {}).items():
            arms.setdefault(f"H6-F {arm}", {})[nm] = v["v"]
    return arms


def units_name(recs: dict, P: dict, proto: str, tag: str | None = None, nn_key: str | None = None, rho_var: dict | None = None):
    """arm -> {scene: array of APE}, arm -> {scene: array of signed error}, coverage lists."""
    U, Sg, cov = {}, {}, {}
    for uid, r in recs.items():
        if tag and r["tag"] != tag:
            continue
        arms = name_arms(r, P, proto, rho_var or {})
        if nn_key:
            for nm, d in ((P.get(nn_key, {}) or {}).get(uid, {})).items():
                for arm, v in d.items():
                    arms.setdefault(f"H6-{arm}", {})[nm] = v["v"]
        gt = {row["name"]: row["gt"] for row in r["name_rows"] if row["gt"] > 0}
        for arm, est in arms.items():
            if not all(n in est for n in gt):
                continue
            a = np.array([abs(est[n] / g - 1) * 100 for n, g in sorted(gt.items())])
            s = np.array([(est[n] / g - 1) * 100 for n, g in sorted(gt.items())])
            U.setdefault(arm, {})[r["scene"]] = a
            Sg.setdefault(arm, {})[r["scene"]] = s
        # consistency variants of the per-food models
        for arm in [a for a in list(arms) if a.startswith("H6-F ") or a.startswith("H6-nn")]:
            if not all(n in arms[arm] for n in gt):
                continue
            rho = (rho_var or {}).get("rho", 1.0)
            ce = consistency({n: arms[arm][n] for n in gt}, r["corr"], rho)
            lab = arm + " + sum-to-total"
            U.setdefault(lab, {})[r["scene"]] = np.array([abs(ce[n] / g - 1) * 100 for n, g in sorted(gt.items())])
            Sg.setdefault(lab, {})[r["scene"]] = np.array([(ce[n] / g - 1) * 100 for n, g in sorted(gt.items())])
    return U, Sg


def coverage(recs: dict, P: dict, proto: str, tag: str | None = None, nn_key: str | None = None):
    """80 % interval coverage of the GT per-name volume (gbmf / nn) and of the GT item volume (instance model q10-q90)."""
    out: dict = {}
    for uid, r in recs.items():
        if tag and r["tag"] != tag:
            continue
        npred = (P.get(proto, {}).get("name", {}) or {}).get(uid, {})
        src = [npred]
        if nn_key:
            src.append(((P.get(nn_key, {}) or {}).get(uid, {})))
        for s in src:
            for row in r["name_rows"]:
                if row["gt"] <= 0:
                    continue
                for arm, v in (s.get(row["name"]) or {}).items():
                    out.setdefault(arm, []).append((v["lo"] <= row["gt"] <= v["hi"], np.log(max(v["hi"], 1e-3) / max(v["lo"], 1e-3))))
        ip = (P.get(proto, {}).get("inst", {}) or {}).get(uid) or {}
        for row in r["inst"]:
            v = ip.get(str(row["id"]))
            if v is not None and row["target"]:
                lo, hi = row["pipe"] * np.exp(v["q10"]), row["pipe"] * np.exp(v["q90"])
                out.setdefault("H6-I instance interval", []).append((lo <= row["target"] <= hi, np.log(hi / lo)))
    return out


def units_item(recs: dict, P: dict, proto: str, tag: str | None = None):
    """per scored GT item strict APE: zero correction (frozen pipeline) vs H6-I vs bias-only."""
    U: dict = {}
    for uid, r in recs.items():
        if tag and r["tag"] != tag:
            continue
        ip = (P.get(proto, {}).get("inst", {}) or {}).get(uid)
        if ip is None:
            continue
        rows = {str(x["id"]): x for x in r["inst"]}
        for arm, key in (("frozen pipeline", None), ("H6-I corrected", "gbmi"), ("bias-only", "bias")):
            a = []
            for g, d in sorted(r["gt_rows"].items(), key=lambda kv: int(kv[0])):
                it = d["item"]
                x = rows.get(str(it)) if it is not None else None
                if x is None:
                    a.append(100.0)
                    continue
                v = x["pipe"] * (1.0 if key is None else float(np.exp(ip[str(it)][key])))
                a.append(abs(v / d["vol"] - 1) * 100)
            U.setdefault(arm, {})[r["scene"]] = np.array(a)
    return U


# ----------------------------------------------------------------------------- tables
def table(U: dict, ref: str, scenes: list[str] | None = None, order: list[str] | None = None) -> str:
    arms = order or list(U)
    L = ["| arm | n units | median APE % [CI] | mean APE % (capped 100) | paired delta vs " + ref + " | signed median % |", "|---|---|---|---|---|---|"]
    for a in arms:
        if a not in U:
            continue
        sc = scenes or sorted(U[a])
        sc = [s for s in sc if s in U[a]]
        st = VS.boot_stat(U[a], sc, B)
        cap = np.concatenate([np.minimum(U[a][s], 100) for s in sc]).mean()
        d = "ref" if a == ref else (VS.fmt(VS.paired(U[a], U[ref], sc, B)) if ref in U else "n/a")
        L.append(f"| {a} | {st[3]} | {VS.fmt(st)} | {cap:.1f} | {d} | |")
    return "\n".join(L)


def signed(Sg: dict, arms: list[str]) -> dict:
    return {a: float(np.median(np.concatenate(list(Sg[a].values())))) for a in arms if a in Sg}


def cov_table(cv: dict) -> str:
    L = ["| head | n | coverage of the nominal 80 % interval | median ln(hi/lo) |", "|---|---|---|---|"]
    for a, v in sorted(cv.items()):
        L.append(f"| {a} | {len(v)} | {100 * np.mean([x[0] for x in v]):.0f} % | {np.median([x[1] for x in v]):.2f} |")
    return "\n".join(L)


def cmd_dev(a) -> None:
    recs = load(a.pkl)
    P = merge_preds(a.preds)
    L = [f"# H6 DEV pilot ({len(recs)} scene-dump pairs, {len({r['scene'] for r in recs.values()})} distinct scenes)\n"]
    for proto, nn_key in (("loso", None), ("loco", None), ("cv_nn", "cv_nn")):
        if proto != "cv_nn" and proto not in P:
            continue
        if proto == "cv_nn" and "cv_nn" not in P:
            continue
        for tag in sorted({r["tag"] for r in recs.values()}):
            if proto == "cv_nn":
                U, Sg = units_name(recs, {"cv_nn": {"inst": {}, "name": {}}, **P}, "cv_nn", tag, "cv_nn", {"rho": ((P.get("loso", {}) or {}).get("rho", {}) or {}).get("full", 1.0)})
                # gbm arms of the same scenes come from loso for the comparison rows
                U2, Sg2 = units_name(recs, P, "loso", tag)
                for k, v in U2.items():
                    if k.startswith("A1") or k.startswith("oracle") or k.startswith("H2") or k.startswith("H6-I"):
                        U[k] = v
                        Sg[k] = Sg2[k]
            else:
                U, Sg = units_name(recs, P, proto, tag, None, {"rho": ((P.get(proto, {}) or {}).get("rho", {}) or {}).get("full", 1.0)})
            if not U:
                continue
            title = {"loso": "leave-scene-out", "loco": "leave-food-category-out", "cv_nn": "8-fold grouped CV (neural models; gradient boosting rows = leave-scene-out)"}[proto]
            L.append(f"\n## {title}, dump `{tag}`\n")
            L.append("Per-name volume APE (A1 names for the instance model):\n")
            order = [x for x in U if x.startswith("A1") or x.startswith("oracle") or x.startswith("H2") or x.startswith("bias") or x.startswith("H6-I")] + sorted(x for x in U if x.startswith("H6-F") or x.startswith("H6-nn"))
            L.append(table(U, "A1 + frozen pipeline volume", None, order))
            sg = signed(Sg, order)
            L.append("\nsigned median error %: " + "; ".join(f"{k}: {v:+.1f}" for k, v in sg.items()))
            if proto in ("loso", "loco"):
                Ui = units_item(recs, P, proto, tag)
                if Ui:
                    L.append("\nPer scored GT item, strict (matched instance, missed = 100 %):\n")
                    L.append(table(Ui, "frozen pipeline"))
                    if _conv(a) and proto == "loso":
                        L.append("\nPer-item strict APE by surfbias strata:\n")
                        L.append(item_strata(recs, P, proto, _conv(a), tag))
            cv = coverage(recs, P, "loso" if proto == "cv_nn" else proto, tag, "cv_nn" if proto == "cv_nn" else None)
            if cv:
                L.append("\nInterval calibration:\n")
                L.append(cov_table(cv))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


def cmd_xfer(a) -> None:
    recs = load(a.pkl)
    P = merge_preds(a.preds)
    L = [f"# H6 transfer: {len(recs)} scenes\n"]
    for tag in sorted({r["tag"] for r in recs.values()}):
        U, Sg = units_name(recs, P, a.key, tag, a.key_nn, {"rho": ((P.get(a.key, {}) or {}).get("rho", {}) or {}).get("full", 1.0)})
        L.append(f"\n## `{tag}` ({len([r for r in recs.values() if r['tag'] == tag])} scenes)\n")
        order = [x for x in U if x.startswith("A1") or x.startswith("oracle") or x.startswith("H2") or x.startswith("bias") or x.startswith("H6-I")] + sorted(x for x in U if x.startswith("H6-F") or x.startswith("H6-nn"))
        L.append(table(U, "A1 + frozen pipeline volume", None, order))
        Ui = units_item(recs, P, a.key, tag)
        if Ui:
            L.append("\nPer scored GT item, strict:\n")
            L.append(table(Ui, "frozen pipeline"))
        cv = coverage(recs, P, a.key, tag, a.key_nn)
        if cv:
            L.append("\n" + cov_table(cv))
        if _conv(a):
            L.append("\nPer-item strict APE by surfbias strata:\n")
            L.append(item_strata(recs, P, a.key, _conv(a), tag))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


def item_strata(recs: dict, P: dict, proto: str, conv: dict, tag: str | None = None) -> str:
    """surfbias strata of the per-item strict APE: convex vs concave / irregular (median split of the evaluated items) and plate vs bowl; arms = frozen pipeline, bias-only, H6-I."""
    rows = []
    for uid, r in recs.items():
        if tag and r["tag"] != tag:
            continue
        ip = (P.get(proto, {}).get("inst", {}) or {}).get(uid)
        if ip is None:
            continue
        inst = {str(x["id"]): x for x in r["inst"]}
        for g, d in sorted(r["gt_rows"].items(), key=lambda kv: int(kv[0])):
            c = ((conv.get(r["scene"]) or {}).get(g) or {}).get("conv")
            it = d["item"]
            x = inst.get(str(it)) if it is not None else None
            vals = {}
            for arm, key in (("frozen pipeline", None), ("bias-only", "bias"), ("H6-I corrected", "gbmi")):
                vals[arm] = 100.0 if x is None else abs(x["pipe"] * (1.0 if key is None else float(np.exp(ip[str(it)][key]))) / d["vol"] - 1) * 100
            rows.append((r["scene"], c, r["meta"].get("container"), vals))
    cs = np.array([c for _, c, _, _ in rows if c is not None])
    if not len(cs):
        return "(no convexity available)"
    med = float(np.median(cs))
    G = {"all": lambda c, k: True, f"convex (>= {med:.2f})": lambda c, k: c is not None and c >= med, "concave / irregular": lambda c, k: c is not None and c < med,
         "plate": lambda c, k: k == "plate", "bowl": lambda c, k: k != "plate"}
    L = ["| arm | " + " | ".join(G) + " |", "|" + "---|" * (len(G) + 1)]
    for arm in ("frozen pipeline", "bias-only", "H6-I corrected"):
        cells = []
        for gname, f in G.items():
            U: dict = {}
            for sc, c, k, v in rows:
                if f(c, k):
                    U.setdefault(sc, []).append(v[arm])
            U = {a: np.array(b) for a, b in U.items()}
            cells.append(f"{VS.fmt(VS.boot_stat(U, list(U), B))} (n={sum(len(b) for b in U.values())})" if U else "n/a")
        L.append(f"| {arm} | " + " | ".join(cells) + " |")
    return "\n".join(L)


def _conv(a):
    return json.loads(Path(a.conv).read_text()) if getattr(a, "conv", None) else None


def _pooled_median(U: dict, arm: str):
    if arm not in U or not U[arm]:
        return float("nan")
    return float(np.median(np.concatenate(list(U[arm].values()))))


def cmd_lcurve(a) -> None:
    """Learning curve (`heat_h6_fit lcurve` predictions): pooled median APE vs the number of training scenes, per evaluation group (split x recipe); mean and range over the random subset orders."""
    recs = load(a.pkl)
    P = merge_preds(a.preds)
    keys = sorted(P, key=lambda k: (int(k[1:].split("_")[0]), k))
    sizes = sorted({int(k[1:].split("_")[0]) for k in keys})
    L = ["# H6 learning curve (training scenes -> median APE %; mean [min, max] over random subset orders)\n"]
    groups = [(t, rc) for t in sorted({r["tag"] for r in recs.values()}) for rc in ("all", "v1", "v2")]
    cols = [("A1 + frozen pipeline volume", "per-name", "bar"), ("H6-I corrected (GBM)", "per-name", "H6-I"), ("bias-only correction", "per-name", "bias-only"),
            ("H6-F gbmf_full", "per-name", "H6-F full"), ("H6-F gbmf_hard", "per-name", "H6-F hard"), ("H6-F gbmf_geom", "per-name", "H6-F geom")]
    for tag, rc in groups:
        sub = {u: r for u, r in recs.items() if r["tag"] == tag and (rc == "all" or (r["meta"].get("recipe") or "v1") == rc)}
        if not sub:
            continue
        L.append(f"\n## {tag}, recipe {rc} ({len(sub)} scenes)\n")
        L.append("| n train scenes | " + " | ".join(c[2] for c in cols) + " | per-item strict: frozen pipeline | per-item strict: H6-I |")
        L.append("|" + "---|" * (len(cols) + 3))
        for n in sizes:
            ks = [k for k in keys if int(k[1:].split("_")[0]) == n]
            vals = {c[2]: [] for c in cols}
            vi = {"frozen pipeline": [], "H6-I corrected": []}
            for k in ks:
                U, _ = units_name(sub, P, k, None, None, {"rho": ((P[k] or {}).get("rho", {}) or {}).get("full", 1.0)})
                for arm, _, lab in cols:
                    vals[lab].append(_pooled_median(U, arm))
                Ui = units_item(sub, P, k, None)
                for arm in vi:
                    vi[arm].append(_pooled_median(Ui, arm))
            f = lambda v: f"{np.nanmean(v):.1f} [{np.nanmin(v):.1f}, {np.nanmax(v):.1f}]" if len(v) > 1 else f"{v[0]:.1f}"   # noqa: E731
            L.append(f"| {n} | " + " | ".join(f(vals[c[2]]) for c in cols) + f" | {f(vi['frozen pipeline'])} | {f(vi['H6-I corrected'])} |")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


def cmd_recipe(a) -> None:
    """xfer report split by recipe: the tables of cmd_xfer for every (tag, recipe) group."""
    recs = load(a.pkl)
    P = merge_preds(a.preds)
    L = [f"# H6 transfer by recipe ({len(recs)} scenes)\n"]
    for tag in sorted({r["tag"] for r in recs.values()}):
        for rc in ("all", "v1", "v2"):
            sub = {u: r for u, r in recs.items() if r["tag"] == tag and (rc == "all" or (r["meta"].get("recipe") or "v1") == rc)}
            if not sub:
                continue
            U, Sg = units_name(sub, P, a.key, None, a.key_nn, {"rho": ((P.get(a.key, {}) or {}).get("rho", {}) or {}).get("full", 1.0)})
            L.append(f"\n## `{tag}`, recipe {rc} ({len(sub)} scenes)\n")
            order = [x for x in U if x.startswith("A1") or x.startswith("oracle") or x.startswith("H2") or x.startswith("bias") or x.startswith("H6-I")] + sorted(x for x in U if x.startswith("H6-F") or x.startswith("H6-nn"))
            L.append(table(U, "A1 + frozen pipeline volume", None, order))
            Ui = units_item(sub, P, a.key, None)
            if Ui:
                L.append("\nPer scored GT item, strict:\n")
                L.append(table(Ui, "frozen pipeline"))
            cv = coverage(sub, P, a.key, None, a.key_nn)
            if cv:
                L.append("\n" + cov_table(cv))
            if _conv(a):
                L.append("\nPer-item strict APE by surfbias strata:\n")
                L.append(item_strata(sub, P, a.key, _conv(a), None))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dev", "xfer", "lcurve", "recipe"])
    ap.add_argument("--pkl", nargs="+", required=True)
    ap.add_argument("--preds", nargs="+", required=True)
    ap.add_argument("--key", default="xfer")
    ap.add_argument("--key-nn", default=None)
    ap.add_argument("--conv", default=None, help="heat_h6_conv json (convexity per GT item) for the surfbias strata")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    {"dev": cmd_dev, "xfer": cmd_xfer, "lcurve": cmd_lcurve, "recipe": cmd_recipe}[a.cmd](a)


if __name__ == "__main__":
    main()
