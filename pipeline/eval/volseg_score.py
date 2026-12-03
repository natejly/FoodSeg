"""Score the volume ladder / arms of eval.volseg_run: per-item strict, per-NAME total, per-scan total, signed bias, strata, paired scene-clustered deltas.

    python -m eval.volseg_score --runs ROOT --gtinfo gtinfo.json --scenes LIST --arm LABEL=TAG:RUNG:VAR[:POST] ... --ref LABEL --out OUT [--boot 10000]

Arm spec  LABEL=TAG:RUNG:VAR[:POST]   reads ROOT/TAG/RUNG/<set>/<scene>.json
  VAR   raw  = volume before the learned correction (volume_pipeline_ml when the correction was applied), corr = volume_ml as stored (stack_sam_v2 where applied)
  POST  none | compPart | compTot | scenePart | sceneTot | joint=BASE_TAG
        compPart   ORACLE (GT): per GT contact component (items whose GT surfaces are within 4 mm), keep the estimated component total, split it by GT volume
                   (removes the allocation error between touching items; a pair-level oracle, unlike the scene-wide algebra of LADDER.md)
        compTot    ORACLE: set the component total to the GT total, split in the estimated proportions (removes the total error, keeps the allocation)
        scenePart / sceneTot  the same with the whole scene as one group (the LADDER.md algebra)
        joint=B    the run holds one body per touching contact component (volseg_run --masks joint); each group volume is divided between its members in proportion
                   to the members' own (alone) volumes of arm tag B, same rung; no GT is used.
Conventions: per-item = eval.honest_metric strict (one row per scored GT item, missed / merged away = 100 %, pick='largest' proxy); per-NAME = per (scene, GT name):
APE of (sum of kept item volumes carrying that name) against (sum of GT volumes of that name): same-name merges cost nothing; per-scan = all kept items against all scored GT.
Item names for per-name are the pipeline's own item names (SAM prompts; `label_names` of a seg run); names outside the oracle name set are 'unassigned' (counted, not credited).
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from eval import honest_metric as H


def norm(s) -> str:
    return str(s).lower().strip()


def vol_of(it: dict, var: str) -> float | None:
    v = it.get("volume_pipeline_ml") if var == "raw" and it.get("volume_pipeline_ml") is not None else it.get("volume_ml")
    return None if v is None else float(v)


def scene_arm(j: dict, key: str, var: str, post: str, gi: dict, base: dict | None = None) -> dict:
    """-> {'gt': {gid: dict}, 'names': {name: [gt, est]}, 'tot': [gt, est], 'unassigned': ml, 'sep': [...]} for one run JSON."""
    src = j
    ov: dict[int, float] = {}
    if post.startswith("joint="):
        assert base is not None, "joint needs the base run"
        src = base
        ov = {int(i["id"]): vol_of(i, var) or 0.0 for i in base["items"]}
        bv = {int(i["id"]): (vol_of(i, "raw") or 0.0) for i in base["items"]}
        gv = {int(i["id"]): vol_of(i, var) or 0.0 for i in j["items"]}
        for g, mem in (j.get("joint_groups") or {}).items():
            tot = gv.get(int(g))
            mem = [m for m in mem if m in bv]
            if tot is None or not mem:
                continue
            s = sum(bv[m] for m in mem)
            for m in mem:
                ov[m] = tot * (bv[m] / s if s > 0 else 1.0 / len(mem))
    else:
        ov = {int(i["id"]): vol_of(i, var) for i in j["items"] if vol_of(i, var) is not None}
    rows, _ = H.scene_rows(src, key, override=ov, pick="largest")
    lab = (src.get("label_names") or {})
    csize: dict = defaultdict(int)
    for x in gi["items"].values():
        if x["scored"]:
            csize[x["comp"]] += 1
    gt = {}
    for r in rows:
        info = gi["items"][str(r["gid"])]
        info = {**info, "touching": csize[info["comp"]] >= 2}          # touching = member of a GT contact component (4 mm) with >= 2 scored items
        gt[r["gid"]] = {"vol": r["vol"], "est": 0.0 if r["missed"] else float(r["est"]), "missed": r["missed"], "item": r["item"], "name": norm(info["name"]),
                        "touching": info["touching"], "comp": info["comp"], "hid": info.get("hidden_frac")}
    if post in ("compPart", "compTot", "scenePart", "sceneTot"):
        grp = defaultdict(list)
        for g, d in gt.items():
            grp["scene" if post.startswith("scene") else d["comp"]].append(g)
        for mem in grp.values():
            E, V = sum(gt[g]["est"] for g in mem), sum(gt[g]["vol"] for g in mem)
            Ep = {g: gt[g]["est"] for g in mem}
            for g in mem:
                if post.endswith("Part"):
                    gt[g]["est"] = E * gt[g]["vol"] / V
                else:
                    gt[g]["est"] = V * Ep[g] / E if E > 0 else gt[g]["est"]
                gt[g]["missed"] = False
    names: dict[str, list] = defaultdict(lambda: [0.0, 0.0])
    namesP: dict[str, list] = defaultdict(lambda: [0.0, 0.0])        # same, but kept items credited by the pipeline's own item name (end to end)
    for d in gt.values():
        names[d["name"]][0] += d["vol"]
        namesP[d["name"]][0] += d["vol"]
    gtnames = set(names)
    gname = {int(g["id"]): norm(gi["items"][str(g["id"])]["name"]) for g in src["gt_match"]["gt_items"] if g["scored"]}
    gvol = {int(g["id"]): float(g["volume_ml"]) for g in src["gt_match"]["gt_items"] if g["scored"]}
    own = {int(k): v.get("gt_ids", []) for k, v in src["gt_match"]["items"].items()}
    un = 0.0
    tot_est = 0.0
    if post in ("compPart", "compTot", "scenePart", "sceneTot"):
        for d in gt.values():
            names[d["name"]][1] += d["est"]
            namesP[d["name"]][1] += d["est"]
        tot_est = sum(d["est"] for d in gt.values())
    else:
        for it in src["items"]:
            v = ov.get(int(it["id"]))
            if v is None:
                continue
            tot_est += v
            nm = norm(lab.get(str(it["id"])) or it.get("name"))
            if nm in gtnames:
                namesP[nm][1] += v
            mem = [g for g in own.get(int(it["id"]), []) if g in gvol]
            if mem:                                   # perfect item naming: the kept item carries the name of the (largest) GT item it owns
                names[gname[max(mem, key=lambda g: gvol[g])]][1] += v
            elif nm in gtnames:                       # orphan fragment: its own name
                names[nm][1] += v
            else:
                un += v
    # pair separation: touching GT pairs, kept items distinct (both own a kept item and they differ)
    sep = []
    gl = list(gt)
    for a in range(len(gl)):
        for b in range(a + 1, len(gl)):
            A, B = gt[gl[a]], gt[gl[b]]
            if A["comp"] == B["comp"] and A["touching"] and B["touching"]:
                sep.append({"same_name": A["name"] == B["name"], "sep": (not A["missed"]) and (not B["missed"]) and A["item"] != B["item"]})
    return {"gt": gt, "names": dict(names), "namesP": dict(namesP), "tot": [sum(d["vol"] for d in gt.values()), tot_est], "unassigned": un, "sep": sep}


def load_arm(runs: Path, spec: str, scenes: list[tuple[str, str]], gtinfo: dict) -> dict:
    tag, rung, var, *rest = spec.split(":")
    post = rest[0] if rest else "none"
    out = {"scenes": {}, "errors": [], "missing": []}
    for sset, sc in scenes:
        f = runs / tag / rung / sset / f"{sc}.json"
        if not f.exists():
            out["missing"].append(sc)
            continue
        j = json.loads(f.read_text())
        if "error" in j or not j.get("gt_match"):
            out["errors"].append(sc)
            continue
        base = None
        if post.startswith("joint="):
            fb = runs / post.split("=")[1] / rung / sset / f"{sc}.json"
            if not fb.exists():
                out["missing"].append(sc)
                continue
            base = json.loads(fb.read_text())
            if "error" in base or not base.get("gt_match"):
                out["errors"].append(sc)
                continue
        out["scenes"][sc] = scene_arm(j, f"{sset}:{sc}", var, post, gtinfo[f"{sset}:{sc}"], base)
    return out


# ------------------------------------------------------------------ statistics
def boot_stat(per: dict[str, np.ndarray], scenes: list[str], B: int, seed: int = 0, fn=np.median) -> tuple[float, float, float, int]:
    arr = [per.get(s, np.zeros(0)) for s in scenes]
    n = sum(len(a) for a in arr)
    if not n:
        return (float("nan"),) * 3 + (0,)
    rng = np.random.default_rng(seed)
    d = np.empty(B)
    for b in range(B):
        x = np.concatenate([arr[i] for i in rng.integers(0, len(scenes), len(scenes))])
        d[b] = fn(x) if len(x) else np.nan                      # a resample with no unit (stratum absent in the drawn scenes) is skipped
    return float(fn(np.concatenate(arr))), float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5)), n


def paired(a: dict[str, np.ndarray], b: dict[str, np.ndarray], scenes: list[str], B: int, seed: int = 0) -> tuple[float, float, float, int]:
    """Median(a) - median(b) over the same units (arrays aligned per scene), scene-clustered bootstrap."""
    sc = [s for s in scenes if s in a and s in b and len(a[s]) == len(b[s])]
    A = [a[s] for s in sc]
    Bv = [b[s] for s in sc]
    n = sum(len(x) for x in A)
    if not n:
        return (float("nan"),) * 3 + (0,)
    rng = np.random.default_rng(seed)
    d = np.empty(B)
    for k in range(B):
        ix = rng.integers(0, len(sc), len(sc))
        xa, xb = np.concatenate([A[i] for i in ix]), np.concatenate([Bv[i] for i in ix])
        d[k] = np.median(xa) - np.median(xb) if len(xa) else np.nan
    return float(np.median(np.concatenate(A)) - np.median(np.concatenate(Bv))), float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5)), n


def fmt(t, d=1) -> str:
    return "n/a" if t[3] == 0 else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def units(arm: dict, kind: str, filt=None, signed: bool = False) -> dict[str, np.ndarray]:
    """Per-scene arrays of APE (%) (or signed error) for kind item | name | scan, rows aligned by a fixed order (gid / name sorted)."""
    out = {}
    for sc, d in arm["scenes"].items():
        if kind == "item":
            v = [(g, x) for g, x in sorted(d["gt"].items()) if filt is None or filt(x)]
            e = np.array([(x["est"] / x["vol"] - 1) * 100 for g, x in v])
        elif kind in ("name", "nameP"):
            cnt = defaultdict(int)
            for x in d["gt"].values():
                cnt[x["name"]] += 1
            v = [(n, t) for n, t in sorted(d["names" if kind == "name" else "namesP"].items()) if t[0] > 0 and (filt is None or filt({"name": n, "dup": cnt[n] >= 2}))]
            e = np.array([(t[1] / t[0] - 1) * 100 for n, t in v])
        else:
            e = np.array([(d["tot"][1] / d["tot"][0] - 1) * 100]) if d["tot"][0] > 0 else np.zeros(0)
        out[sc] = e if signed else np.abs(e)
    return out


def tertiles(gtinfo: dict, scene_keys: list[str]) -> tuple[float, float]:
    v = [x["vol"] for k in scene_keys for x in gtinfo[k]["items"].values() if x["scored"]]
    return float(np.percentile(v, 100 / 3)), float(np.percentile(v, 200 / 3))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--gtinfo", type=Path, required=True)
    ap.add_argument("--scenes", type=Path, required=True)
    ap.add_argument("--arm", action="append", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--title", default="")
    a = ap.parse_args(argv)
    gtinfo = json.loads(a.gtinfo.read_text())
    sl = [ln.split("\t") for ln in a.scenes.read_text().splitlines() if ln.strip()]
    scenes = [(s, Path(d).name) for s, d in sl]
    arms = {}
    for sp in a.arm:
        lab, spec = sp.split("=", 1)
        arms[lab] = load_arm(a.runs, spec, scenes, gtinfo)
    # common scene set across all arms (paired comparisons, same N everywhere)
    common = sorted(set.intersection(*[set(x["scenes"]) for x in arms.values()]))
    keys = [f"{s}:{c}" for s, c in scenes if c in common]
    t1, t2 = tertiles(gtinfo, keys)
    sparse = lambda sc: sc.startswith("s9010")           # noqa: E731
    B = a.boot
    L = [f"# {a.title or 'volseg'}\n", f"scenes with every arm: {len(common)} ({sum(sparse(c) for c in common)} sparse pilot, {sum(not sparse(c) for c in common)} crowded); "
         f"errors/missing per arm: " + "; ".join(f"{k}: {len(v['errors'])}/{len(v['missing'])}" for k, v in arms.items()) + f"; reference arm = {a.ref}; bootstrap {B} scene-clustered draws.\n",
         f"Item-size tertile cuts (GT mL, pooled): {t1:.1f}, {t2:.1f}.\n"]
    res: dict = {"common": common, "arms": {}}
    L.append("## Headline (median APE %, [95 % CI]; signed bias = median of est/gt - 1, %)\n")
    L.append("| arm | n items | per-item strict | d item vs ref | n names | per-name total (owner-named) | d name vs ref | per-name total (pipeline item names) | d nameP vs ref | n scans | per-scan total | d scan vs ref | item bias | name bias | unassigned vol % |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    sub = {k: {"scenes": {s: v for s, v in x["scenes"].items() if s in common}} for k, x in arms.items()}
    U = {(k, kind): units(sub[k], kind) for k in arms for kind in ("item", "name", "nameP", "scan")}
    for k in arms:
        r = {}
        for kind in ("item", "name", "nameP", "scan"):
            r[kind] = boot_stat(U[(k, kind)], common, B)
            r["d_" + kind] = None if k == a.ref else paired(U[(k, kind)], U[(a.ref, kind)], common, B)
        cells = [k]
        for kind in ("item", "name", "nameP", "scan"):
            st, dd = r[kind], r["d_" + kind]
            cells += ([str(st[3])] if kind != "nameP" else []) + [fmt(st), "ref" if dd is None else fmt(dd)]
        bi = boot_stat(units(sub[k], "item", signed=True), common, B)
        bn = boot_stat(units(sub[k], "name", signed=True), common, B)
        un = sum(d["unassigned"] for d in sub[k]["scenes"].values()) / max(sum(d["tot"][1] for d in sub[k]["scenes"].values()), 1e-9) * 100
        cells += [fmt(bi), fmt(bn), f"{un:.1f}"]
        L.append("| " + " | ".join(cells) + " |")
        res["arms"][k] = {"item": r["item"], "name": r["name"], "nameP": r["nameP"], "scan": r["scan"], "bias_item": bi, "bias_name": bn, "unassigned_pct": un,
                          "d_item": r["d_item"], "d_name": r["d_name"], "d_nameP": r["d_nameP"], "d_scan": r["d_scan"]}
    cont = {s: gtinfo[f"{sset}:{c}"]["container"] for sset, c in scenes for s in [c]}

    def table(title, kind, defs):
        L.append(f"\n## {title}\n")
        L.append("| arm | " + " | ".join(n for n, _, _ in defs) + " |")
        L.append("|---|" + "---|" * len(defs))
        for k in arms:
            cells = [k]
            for n, sc_f, it_f in defs:
                scs = [s for s in common if sc_f(s)]
                u = units({"scenes": {s: sub[k]["scenes"][s] for s in scs}}, kind, it_f)
                cells.append(fmt(boot_stat(u, scs, B)) + f" (n={sum(len(v) for v in u.values())})" if scs else "n/a")
            L.append("| " + " | ".join(cells) + " |")
    allsc = lambda s: True          # noqa: E731
    table("Per-item strict median APE by stratum", "item", [
        ("all", allsc, None), ("sparse", sparse, None), ("crowded", lambda s: not sparse(s), None),
        ("plate", lambda s: cont[s] == "plate", None), ("bowl", lambda s: cont[s] != "plate", None),
        ("touching", allsc, lambda x: x["touching"]), ("isolated", allsc, lambda x: not x["touching"]),
        (f"size <= {t1:.0f} mL", allsc, lambda x: x["vol"] <= t1), (f"size {t1:.0f}-{t2:.0f}", allsc, lambda x: t1 < x["vol"] <= t2), (f"size > {t2:.0f}", allsc, lambda x: x["vol"] > t2)])
    table("Per-NAME total median APE by stratum", "name", [
        ("all", allsc, None), ("sparse", sparse, None), ("crowded", lambda s: not sparse(s), None),
        ("plate", lambda s: cont[s] == "plate", None), ("bowl", lambda s: cont[s] != "plate", None),
        ("name has >=2 instances", allsc, lambda x: x["dup"]), ("single-instance name", allsc, lambda x: not x["dup"])])
    table("Per-NAME total median APE, pipeline's own item names, by stratum", "nameP", [
        ("all", allsc, None), ("sparse", sparse, None), ("crowded", lambda s: not sparse(s), None),
        ("name has >=2 instances", allsc, lambda x: x["dup"]), ("single-instance name", allsc, lambda x: not x["dup"])])
    L.append("\n## Touching GT pairs kept as two separate items (pair-separated rate, %)\n")
    L.append("| arm | different-name touching pairs | same-name touching pairs |\n|---|---|---|")
    for k in arms:
        sp = [p for d in sub[k]["scenes"].values() for p in d["sep"]]
        dn, sn = [p["sep"] for p in sp if not p["same_name"]], [p["sep"] for p in sp if p["same_name"]]
        L.append(f"| {k} | {100 * np.mean(dn):.1f} (n={len(dn)}) | {100 * np.mean(sn):.1f} (n={len(sn)}) |" if dn and sn else f"| {k} | {100 * np.mean(dn):.1f} (n={len(dn)}) | n/a |" if dn else f"| {k} | n/a | n/a |")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "report.md").write_text("\n".join(L) + "\n")
    (a.out / "report.json").write_text(json.dumps(res, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
