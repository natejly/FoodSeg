"""Tidy vs natural plating: per-item / per-name / per-scan volume error of the adopted pipeline with GT masks, split by contact / support / tilt / visibility.

    python -m eval.plating_analyze --runs VOLDIR --gtinfo gtinfo.json --metrics METRICS_DIR --pairs pairs.tsv --out DIR
        [--tidy-root R --natural-root R] [--boot 2000] [--arm-tags tidy,natural] [--rung B]

VOLDIR is a `eval.volseg_run --masks gt --rungs B --tag <arm> --list <arm list>` output (VOLDIR/<arm>/B/<arm>/<scene>.json, learned correction off); the list lines are `<arm>\\t<scan dir>`.
METRICS_DIR/<arm>.jsonl are the lines of `synth.plating_metrics` (exact meshes at the final pose). pairs.tsv is eval.plating_plan's. Scoring is eval.volseg_score's (strict per-item:
a missed item counts as -100 %, per-name total by the owner's name, per-scan total), units are scenes (bootstrap = scenes resampled with replacement), paired where both arms exist.
A scene is a PAIR only when both arms ran and their camera poses are identical (same placement attempt, so same dish, cameras and sensor draws); other scenes are dropped from the paired tables.

Tables: headline (item / name / scan median APE per arm + paired natural - tidy), the TOUCHING PENALTY inside each arm (median APE of items in contact with a neighbour minus isolated ones, from the exact meshes),
natural-arm strata (support, tilt, flipped, visible fraction, occlusion), and a multivariate model (|ln est/gt| on standardised factors, scene-clustered bootstrap) that says which factor matters most.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

FACTORS = ("touching", "on_item", "tilt_axis", "flipped", "hidden", "occluded", "log_size")


# ---- joins ------------------------------------------------------------------------------------------------

def load_metrics(path: Path) -> dict[str, dict]:
    out = {}
    if Path(path).exists():
        for ln in Path(path).read_text().splitlines():
            if ln.strip():
                r = json.loads(ln)
                out[r["scene_id"]] = r
    return out


def cameras_match(spec_a: Path, spec_b: Path, tol: float = 1e-6) -> bool:
    try:
        a = json.loads(Path(spec_a).read_text())["camera"]["c2w"]
        b = json.loads(Path(spec_b).read_text())["camera"]["c2w"]
    except (OSError, KeyError, ValueError):
        return False
    return len(a) == len(b) and bool(np.allclose(np.asarray(a, float), np.asarray(b, float), atol=tol))


def item_rows(arm: dict, arm_name: str, metrics: dict, pairs: dict, gtinfo: dict, set_name: str) -> list[dict]:
    """One row per scored GT item of an arm (volseg_score.load_arm output) joined with the exact-mesh metrics of the scene."""
    rows = []
    for sc, d in arm["scenes"].items():
        meta = pairs.get(sc, {})
        met = metrics.get(sc)
        mi = {int(i["id"]): i for i in met["items"]} if met else {}
        gi = gtinfo.get(f"{set_name}:{sc}", {}).get("items", {})
        for gid, x in d["gt"].items():
            m = mi.get(int(gid), {})
            ape = abs(x["est"] / x["vol"] - 1) * 100 if x["vol"] > 0 else float("nan")
            rows.append({
                "arm": arm_name, "scene": sc, "gid": int(gid), "name": x["name"], "vol": float(x["vol"]), "est": float(x["est"]), "missed": bool(x["missed"]),
                "ape": ape, "signed": (x["est"] / x["vol"] - 1) * 100 if x["vol"] > 0 else float("nan"),
                "abs_log": abs(np.log(max(x["est"], 1e-3) / x["vol"])) if x["vol"] > 0 else float("nan"),
                "split": meta.get("split"), "stratum": meta.get("stratum"), "dish": meta.get("dish"),
                "touching_gt": bool(x.get("touching")), "hid_gt": x.get("hid"),
                "touching": bool(m.get("touching", False)), "n_contacts": int(m.get("n_contacts", 0)), "support": m.get("support"),
                "on_item": bool(m.get("support") in ("item", "mixed")), "leaning": bool(m.get("leaning", False)),
                "tilt_flat": float(m.get("tilt_flat_deg", np.nan)), "tilt_axis": float(m.get("tilt_axis_deg", np.nan)), "tilt_scan": float(m.get("tilt_scan_deg", np.nan)),
                "flipped": bool(m.get("tilt_scan_deg", 0) > 120), "vis_any": float(m.get("vis_any", np.nan)),
                "hidden": float(m.get("hidden_frac", np.nan)), "occluded": float(m.get("occ_items", np.nan)),
                "contact_area": float(m.get("contact_area_mm2", np.nan)), "dish_contact": float(m.get("dish_contact_mm2", np.nan)),
                "mesh_metrics": bool(m)})
    return rows


# ---- statistics ---------------------------------------------------------------------------------------------

def cluster_boot_median(rows: list[dict], key: str = "ape", B: int = 2000, seed: int = 0, filt=None) -> tuple[float, float, float, int]:
    """Median of `key` over items with scene-clustered bootstrap CI (scenes resampled with replacement). -> (median, lo, hi, n items)."""
    by = defaultdict(list)
    for r in rows:
        if (filt is None or filt(r)) and np.isfinite(r[key]):
            by[r["scene"]].append(r[key])
    sc = sorted(by)
    if not sc:
        return float("nan"), float("nan"), float("nan"), 0
    arr = [np.asarray(by[s]) for s in sc]
    rng = np.random.default_rng(seed)
    med = float(np.median(np.concatenate(arr)))
    bs = [float(np.median(np.concatenate([arr[i] for i in rng.integers(0, len(sc), len(sc))]))) for _ in range(B)]
    return med, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), int(sum(len(a) for a in arr))


def cluster_boot_diff(a: list[dict], b: list[dict], key: str = "ape", B: int = 2000, seed: int = 0, fa=None, fb=None) -> tuple[float, float, float, int, int]:
    """median(a) - median(b) of `key`, scenes resampled jointly (a and b may be different items of the same scenes, or the paired arms)."""
    ga, gb = defaultdict(list), defaultdict(list)
    for r in a:
        if (fa is None or fa(r)) and np.isfinite(r[key]):
            ga[r["scene"]].append(r[key])
    for r in b:
        if (fb is None or fb(r)) and np.isfinite(r[key]):
            gb[r["scene"]].append(r[key])
    sc = sorted(set(ga) | set(gb))
    if not ga or not gb:
        return float("nan"), float("nan"), float("nan"), sum(map(len, ga.values())), sum(map(len, gb.values()))
    rng = np.random.default_rng(seed)

    def stat(idx):
        xa = np.concatenate([np.asarray(ga[sc[i]]) for i in idx if sc[i] in ga] or [np.zeros(0)])
        xb = np.concatenate([np.asarray(gb[sc[i]]) for i in idx if sc[i] in gb] or [np.zeros(0)])
        return float(np.median(xa) - np.median(xb)) if len(xa) and len(xb) else float("nan")
    est = stat(range(len(sc)))
    bs = np.array([stat(rng.integers(0, len(sc), len(sc))) for _ in range(B)])
    bs = bs[np.isfinite(bs)]
    return est, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), sum(map(len, ga.values())), sum(map(len, gb.values()))


def paired_item_delta(nat: list[dict], tid: list[dict], key: str = "ape", B: int = 2000, seed: int = 0, filt=None) -> tuple[float, float, float, int]:
    """Median over items of (natural - tidy) `key` for the same (scene, gid); filt is applied on the NATURAL row. Scene-clustered bootstrap."""
    t = {(r["scene"], r["gid"]): r for r in tid}
    by = defaultdict(list)
    for r in nat:
        o = t.get((r["scene"], r["gid"]))
        if o is None or (filt is not None and not filt(r)) or not (np.isfinite(r[key]) and np.isfinite(o[key])):
            continue
        by[r["scene"]].append(r[key] - o[key])
    sc = sorted(by)
    if not sc:
        return float("nan"), float("nan"), float("nan"), 0
    arr = [np.asarray(by[s]) for s in sc]
    rng = np.random.default_rng(seed)
    med = float(np.median(np.concatenate(arr)))
    bs = [float(np.median(np.concatenate([arr[i] for i in rng.integers(0, len(sc), len(sc))]))) for _ in range(B)]
    return med, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), int(sum(len(a) for a in arr))


def design(rows: list[dict]) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Standardised factor matrix (n, len(FACTORS)) and y = |ln est/gt| for rows with exact-mesh metrics."""
    R = [r for r in rows if r["mesh_metrics"] and np.isfinite(r["abs_log"]) and np.isfinite(r["tilt_axis"]) and np.isfinite(r["hidden"])]
    X = np.array([[float(r["touching"]), float(r["on_item"]), r["tilt_axis"], float(r["flipped"]), r["hidden"], r["occluded"], np.log(max(r["vol"], 1e-3))] for r in R])
    y = np.array([r["abs_log"] for r in R])
    return X, y, [r["scene"] for r in R]


def fit_std(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, float]:
    """OLS of y on standardised columns (+ intercept): (coefficients per 1 SD of each factor, R^2). Constant columns get 0."""
    mu, sd = X.mean(0), X.std(0)
    Z = np.where(sd > 1e-12, (X - mu) / np.where(sd > 1e-12, sd, 1), 0.0)
    A = np.c_[np.ones(len(Z)), Z]
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - A @ beta
    r2 = 1 - float((res ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-12))
    return beta[1:], r2


def factor_model(rows: list[dict], B: int = 500, seed: int = 0) -> dict:
    """Which factor matters most: standardised coefficients (|ln est/gt| per SD), scene-clustered bootstrap CI, and the R^2 lost when a factor is dropped."""
    X, y, sc = design(rows)
    if len(y) < 20:
        return {"n": int(len(y)), "note": "too few items"}
    beta, r2 = fit_std(X, y)
    drop = {f: r2 - fit_std(np.delete(X, k, 1), y)[1] for k, f in enumerate(FACTORS)}
    scenes = sorted(set(sc))
    idx = defaultdict(list)
    for i, s in enumerate(sc):
        idx[s].append(i)
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(B):
        pick = np.concatenate([idx[scenes[j]] for j in rng.integers(0, len(scenes), len(scenes))]).astype(int)
        bs.append(fit_std(X[pick], y[pick])[0])
    bs = np.array(bs)
    return {"n": int(len(y)), "n_scenes": len(scenes), "r2": r2,
            "factors": {f: {"coef": float(beta[k]), "lo": float(np.percentile(bs[:, k], 2.5)), "hi": float(np.percentile(bs[:, k], 97.5)), "r2_drop": float(drop[f]),
                            "sd": float(X[:, k].std()), "mean": float(X[:, k].mean())} for k, f in enumerate(FACTORS)}}


# ---- report -----------------------------------------------------------------------------------------------

def fmt(t, d=1) -> str:
    return "n/a" if not t or t[-1] == 0 or not np.isfinite(t[0]) else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def scan_rows(rows: list[dict]) -> list[dict]:
    """Per-scan total error rows (est total / gt total - 1, APE %) with key 'ape'."""
    by = defaultdict(lambda: [0.0, 0.0])
    for r in rows:
        by[r["scene"]][0] += r["vol"]
        by[r["scene"]][1] += r["est"]
    return [{"scene": s, "gid": 0, "ape": abs(v[1] / v[0] - 1) * 100 if v[0] > 0 else float("nan")} for s, v in by.items()]


def name_rows(rows: list[dict]) -> list[dict]:
    by = defaultdict(lambda: [0.0, 0.0])
    for r in rows:
        by[(r["scene"], r["name"])][0] += r["vol"]
        by[(r["scene"], r["name"])][1] += r["est"]
    return [{"scene": s, "gid": hash(n) % (1 << 30), "ape": abs(v[1] / v[0] - 1) * 100} for (s, n), v in by.items() if v[0] > 0]


def report(rows_by_arm: dict[str, list[dict]], B: int = 2000, plated: str = "natural") -> tuple[str, dict]:
    tid, nat = rows_by_arm["tidy"], rows_by_arm[plated]
    res: dict = {"arms": {}}
    L = []
    scenes = sorted({r["scene"] for r in nat} & {r["scene"] for r in tid})
    L.append(f"Matched pairs: {len(scenes)} scenes, {sum(r['scene'] in scenes for r in nat)} natural / {sum(r['scene'] in scenes for r in tid)} tidy scored items; bootstrap {B} scene-clustered draws.\n")
    L.append("## Headline: median APE % [95 % CI] (strict: a missed item is -100 %)\n")
    L.append("| arm | per-item | per-name total | per-scan total | item bias (signed median) | missed items |")
    L.append("|---|---|---|---|---|---|")
    for k, rr in rows_by_arm.items():
        r0 = [r for r in rr if r["scene"] in scenes]
        it, nm, sc_ = cluster_boot_median(r0, "ape", B), cluster_boot_median(name_rows(r0), "ape", B), cluster_boot_median(scan_rows(r0), "ape", B)
        bi = cluster_boot_median(r0, "signed", B)
        miss = sum(r["missed"] for r in r0)
        L.append(f"| {k} | {fmt(it)} (n={it[3]}) | {fmt(nm)} (n={nm[3]}) | {fmt(sc_)} (n={sc_[3]}) | {fmt(bi)} | {miss} |")
        res["arms"][k] = {"item": it, "name": nm, "scan": sc_, "bias": bi, "missed": miss}
    r_t, r_n = [r for r in tid if r["scene"] in scenes], [r for r in nat if r["scene"] in scenes]
    d_item = cluster_boot_diff(r_n, r_t, "ape", B)
    d_pair = paired_item_delta(r_n, r_t, "ape", B)
    d_name = cluster_boot_diff(name_rows(r_n), name_rows(r_t), "ape", B)
    d_scan = cluster_boot_diff(scan_rows(r_n), scan_rows(r_t), "ape", B)
    L.append(f"\n{plated} - tidy (points): per-item {fmt(d_item[:3] + (1,))}; per-item paired on the same item {fmt(d_pair)} (n={d_pair[3]}); per-name {fmt(d_name[:3] + (1,))}; per-scan {fmt(d_scan[:3] + (1,))}.\n")
    res["delta"] = {"item": d_item, "item_paired": d_pair, "name": d_name, "scan": d_scan}
    L.append("## Touching penalty inside each arm (exact-mesh contact: any other item within 1.5 mm)\n")
    L.append("| arm | touching | isolated | touching - isolated | share of items touching |")
    L.append("|---|---|---|---|---|")
    res["touch"] = {}
    for k, rr in (("tidy", r_t), (plated, r_n)):
        rr = [r for r in rr if r["mesh_metrics"]]
        a, b = cluster_boot_median(rr, "ape", B, filt=lambda r: r["touching"]), cluster_boot_median(rr, "ape", B, filt=lambda r: not r["touching"])
        dd = cluster_boot_diff(rr, rr, "ape", B, fa=lambda r: r["touching"], fb=lambda r: not r["touching"])
        share = float(np.mean([r["touching"] for r in rr])) if rr else float("nan")
        L.append(f"| {k} | {fmt(a)} (n={a[3]}) | {fmt(b)} (n={b[3]}) | {fmt(dd[:3] + (1,))} | {100 * share:.0f} % |")
        res["touch"][k] = {"touching": a, "isolated": b, "diff": dd[:3], "share": share}
    L.append(f"\n## {plated} arm by factor (median APE %, paired delta vs the same item in the tidy arm)\n")
    L.append("| stratum | n | natural APE | paired natural - tidy |")
    L.append("|---|---|---|---|")
    nm = [r for r in r_n if r["mesh_metrics"]]
    hid = np.array([r["hidden"] for r in nm if np.isfinite(r["hidden"])])
    cuts = (float(np.percentile(hid, 100 / 3)), float(np.percentile(hid, 200 / 3))) if len(hid) >= 6 else (0.3, 0.5)
    strata = [("all", lambda r: True), ("isolated", lambda r: not r["touching"]), ("touching", lambda r: r["touching"]),
              ("support: dish only", lambda r: r["support"] == "dish"), ("support: on an item", lambda r: r["on_item"]),
              ("leaning", lambda r: r["leaning"]), ("scan axis vertical (tilt < 10 deg, flips folded)", lambda r: r["tilt_axis"] < 10),
              ("tilted 10-30 deg", lambda r: 10 <= r["tilt_axis"] < 30), ("tilted >= 30 deg", lambda r: r["tilt_axis"] >= 30),
              ("flipped (scan up axis > 120 deg off)", lambda r: r["flipped"]),
              ("underside not turned up (scan up axis <= 105 deg off)", lambda r: r["tilt_scan"] <= 105),
              ("underside partly up (> 105 deg off)", lambda r: r["tilt_scan"] > 105),
              (f"hidden share <= {cuts[0]:.2f}", lambda r: r["hidden"] <= cuts[0]), (f"hidden share {cuts[0]:.2f}-{cuts[1]:.2f}", lambda r: cuts[0] < r["hidden"] <= cuts[1]),
              (f"hidden share > {cuts[1]:.2f}", lambda r: r["hidden"] > cuts[1]),
              ("occluded by neighbours > 10 %", lambda r: r["occluded"] > 0.10)]
    res["strata"] = {}
    for name, f in strata:
        a = cluster_boot_median(nm, "ape", B, filt=f)
        d = paired_item_delta(nm, r_t, "ape", B, filt=f)
        L.append(f"| {name} | {a[3]} | {fmt(a)} | {fmt(d)} |")
        res["strata"][name] = {"n": a[3], "ape": a, "delta": d}
    L.append("\n## Which factor matters most (|ln est/gt| on standardised factors; scene-clustered bootstrap; both arms pooled and the plated arm alone)\n")
    L.append("| factor | pooled coef per SD [95 % CI] | R^2 lost if dropped | plated-arm-only coef [CI] |")
    L.append("|---|---|---|---|")
    fm_all = factor_model([r for r in rows_by_arm["tidy"] + rows_by_arm[plated] if r["scene"] in scenes])
    fm_nat = factor_model(r_n)
    res["factor_model"] = {"pooled": fm_all, "natural": fm_nat}
    if "factors" in fm_all:
        for f in FACTORS:
            a, b = fm_all["factors"][f], fm_nat.get("factors", {}).get(f)
            L.append(f"| {f} | {a['coef']:+.3f} [{a['lo']:+.3f}, {a['hi']:+.3f}] | {a['r2_drop']:.3f} | " + (f"{b['coef']:+.3f} [{b['lo']:+.3f}, {b['hi']:+.3f}]" if b else "n/a") + " |")
        L.append(f"\nR^2 pooled {fm_all['r2']:.3f} (n={fm_all['n']}, {fm_all['n_scenes']} scenes).")
    return "\n".join(L) + "\n", res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--gtinfo", type=Path, required=True)
    ap.add_argument("--metrics", type=Path, required=True)
    ap.add_argument("--pairs", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tidy-root", type=Path, default=None, help="gen root of the tidy arm (specs/<sid>/spec.json): pair check on the camera poses")
    ap.add_argument("--natural-root", type=Path, default=None, help="gen root of the plated arm")
    ap.add_argument("--plated", default="natural", help="name of the plated arm (natural | heaped): run tag, list set and gen root name")
    ap.add_argument("--rung", default="B")
    ap.add_argument("--tag-prefix", default="", help="volseg_run tag = prefix + arm (sam_ for the SAM 3 mask runs)")
    ap.add_argument("--var", default="raw", help="volume variant of eval.volseg_score.vol_of (raw = uncorrected pipeline volume)")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    from eval import volseg_score as VS
    gtinfo = json.loads(a.gtinfo.read_text())
    pairs = {}
    for ln in a.pairs.read_text().splitlines():
        if ln.strip():
            sid, split, layout, stratum, dish, n_items, src = ln.split("\t")
            pairs[sid] = {"split": split, "layout": layout, "stratum": stratum, "dish": dish, "n_items": int(n_items), "source": src}
    rows_by_arm, dropped = {}, {}
    for arm in ("tidy", a.plated):
        scenes = [(arm, sid) for sid in sorted(pairs)]
        ld = VS.load_arm(a.runs, f"{a.tag_prefix}{arm}:{a.rung}:{a.var}", scenes, gtinfo)
        met = load_metrics(a.metrics / f"{arm}.jsonl")
        rows_by_arm[arm] = item_rows(ld, arm, met, pairs, gtinfo, arm)
        dropped[arm] = {"errors": ld["errors"], "missing": ld["missing"]}
    ok = {sid for sid in pairs if {r["scene"] for r in rows_by_arm["tidy"]} >= {sid} and {r["scene"] for r in rows_by_arm[a.plated]} >= {sid}}
    if a.tidy_root and a.natural_root:
        ok = {sid for sid in ok if cameras_match(a.tidy_root / "specs" / sid / "spec.json", a.natural_root / "specs" / sid / "spec.json")}
    for arm in rows_by_arm:
        rows_by_arm[arm] = [r for r in rows_by_arm[arm] if r["scene"] in ok]
    txt, res = report(rows_by_arm, a.boot, a.plated)
    a.out.mkdir(parents=True, exist_ok=True)
    head = f"# Tidy vs natural plating (docs/PLATING.md)\n\npairs kept {len(ok)} of {len(pairs)}; per-arm errors / missing: " + "; ".join(f"{k}: {len(v['errors'])} / {len(v['missing'])}" for k, v in dropped.items()) + "\n\n"
    (a.out / "report.md").write_text(head + txt)
    (a.out / "report.json").write_text(json.dumps({"pairs": sorted(ok), "dropped": dropped, **res}, default=float))
    with open(a.out / "items.jsonl", "w") as f:
        for arm, rr in rows_by_arm.items():
            for r in rr:
                f.write(json.dumps(r, default=float) + "\n")
    print(head + txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
