"""SAM 3D on plated dev scenes, stage 4: arms S0-S3, TUNE selection, TEST once (results/sam3d_plated/PREREG.md). Numpy + foodscan.partition only.

    python -m eval.sam3d_plated_score tune --root ROOT --info gt_info.json --order dev_hash_order.txt --out OUTDIR [--n-scenes N]
    python -m eval.sam3d_plated_score test --root ROOT --info gt_info.json --order ... --out OUTDIR --frozen FROZEN_S.json

tune: scores every pre-registered candidate on TUNE scenes only (and never opens TEST rows), picks on the GT-mask arm, writes OUTDIR/FROZEN_S.json + tune tables.
test: scores S0 and the frozen S1 / S2 on TEST (both mask arms) + TUNE for reference, writes tables and the S3 features CSV (all scenes, flagged).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from eval.honest_metric import boot_median, scene_rows
from eval.plated_ladder_report import TOUCH, STRATA, strata
from eval.synthstack_report import boot

CLIPS, RULES, ALPHAS = ("flat", "table"), ("single", "cons"), (0.5, 1.0)


def is_tune(sset: str, scene: str) -> bool:
    return int(hashlib.sha1(f"{sset}:{scene}".encode()).hexdigest()[-1], 16) % 2 == 0


def sam_vol(fit_item: dict | None, clip: str, rule: str):
    vs = (fit_item or {}).get("views") or []
    if not vs:
        return None
    if rule == "single":
        return float(max(vs, key=lambda v: v["area"])[f"{clip}_ml"])
    return float(np.median([v[f"{clip}_ml"] for v in vs]))


def groups_of(root: Path, j: dict) -> list[list[int]]:
    """run_meal's own touch groups (partition.contact_groups, 6 mm contact, no overlap condition) on the kept items' lifted food points above the fitted table plane."""
    from foodscan.partition import contact_groups
    from foodscan.volume import fit_support_plane_info
    z = np.load(root / j["masks"] / "s0" / j["set"] / f"{j['scene']}.lift.npz")
    xyz, lab = z["xyz"].astype(float), z["lift_label"]
    plane, _ = fit_support_plane_info(xyz[np.isin(lab, [0, 253])], up_hint=np.array([0, 1.0, 0]))
    pts = {}
    for it in j["items"]:
        p = xyz[lab == int(it["id"])]
        p = p[plane.height(p) > 0.001]
        if len(p) >= 5:
            pts[int(it["id"])] = p
    return contact_groups(pts, tol=0.006)


def load_arm(root: Path, arm: str, scenes: set | None) -> dict:
    out = {}
    for f in sorted((root / arm / "s0").glob("*/s*.json")):
        j = json.loads(f.read_text())
        if "error" in j or not j.get("gt_match"):
            continue
        key = f"{j['set']}:{j['scene']}"
        if scenes is not None and key not in scenes:
            continue
        ff = root / arm / "fit" / j["set"] / f"{j['scene']}.json"
        j["fit"] = json.loads(ff.read_text()) if ff.exists() else {}
        j["groups"] = groups_of(root, j) if len(j["items"]) > 1 else []
        j["key"] = key
        out[key] = j
    return out


def s1_override(j: dict, clip: str, rule: str) -> dict:
    return {int(i["id"]): v for i in j["items"] if (v := sam_vol(j["fit"].get(str(i["id"])), clip, rule)) is not None}


def s2_override(j: dict, clip: str, rule: str, a: float) -> dict:
    s1, v0 = s1_override(j, clip, rule), {int(i["id"]): float(i["volume_ml"]) for i in j["items"]}
    out = dict(v0)
    for g in j["groups"]:
        w = {i: s1.get(i, v0[i]) for i in g}
        T, W = sum(v0[i] for i in g), sum(w.values())
        if W <= 0:
            continue
        for i in g:
            out[i] = a * T * w[i] / W + (1 - a) * v0[i]
    return out


def variants(runs: dict, cands: list[tuple]) -> dict:
    """name -> {scene key: override dict (None = S0)}"""
    V = {"S0": {k: None for k in runs}}
    for c in cands:
        name = ".".join(str(x) for x in c)
        V[name] = {k: (s1_override(j, c[1], c[2]) if c[0] == "S1" else s2_override(j, c[1], c[2], c[3])) for k, j in runs.items()}
    return V


def rows_for(runs: dict, ov: dict) -> list[dict]:
    rows = []
    for k, j in runs.items():
        rr, _ = scene_rows(j, k, override=ov[k])
        rows += rr
    return sorted(rows, key=lambda x: (x["scene"], x["gid"]))


def apes(rows):
    return np.array([100.0 if r["est"] is None else 100 * abs(r["est"] / r["vol"] - 1) for r in rows])


def dish_ape(runs: dict, ov: dict) -> tuple[np.ndarray, np.ndarray]:
    a, s = [], []
    for k, j in runs.items():
        v = {int(i["id"]): float(i["volume_ml"]) for i in j["items"]}
        v.update(ov[k] or {})
        gt = j["gt_match"]["scored_total_ml"]
        if gt > 0:
            a.append(100 * abs(sum(v.values()) / gt - 1)); s.append(k)
    return np.array(a), np.array(s, object)


def share_err(runs: dict, ov: dict, info: dict) -> tuple[float, int]:
    """mean |est share - GT share| (percentage points) over members of GT groups with >= 2 scored items (GT masks: item id = GT id)."""
    errs = []
    for k, j in runs.items():
        v = {int(i["id"]): float(i["volume_ml"]) for i in j["items"]}
        v.update(ov[k] or {})
        by = {}
        for gid, g in info[k]["items"].items():
            if int(gid) in v and g["gt_ml"] > 1.0:
                by.setdefault(g["group"], []).append(int(gid))
        for mem in by.values():
            if len(mem) < 2:
                continue
            se, sg = sum(v[i] for i in mem), sum(info[k]["items"][str(i)]["gt_ml"] for i in mem)
            errs += [100 * abs(v[i] / se - info[k]["items"][str(i)]["gt_ml"] / sg) for i in mem]
    return (float(np.mean(errs)) if errs else float("nan")), len(errs)


def table(title: str, runs: dict, V: dict, info: dict, ref: str = "S0") -> tuple[str, dict]:
    R = {n: rows_for(runs, ov) for n, ov in V.items()}
    ix = strata(R[ref], info, float(np.percentile([x["vol"] for x in R[ref]], 100 / 3)))
    sc = np.array([r["scene"] for r in R[ref]], object)
    A = {n: apes(r) for n, r in R.items()}
    out = [f"### {title}\n", f"| variant | n | median APE [95 % CI] | change vs {ref} [CI] | % < 10 | dish-total median APE | " + " | ".join(STRATA[1:]) + " |", "|---|---|---|---|---|---|" + "---|" * (len(STRATA) - 1)]
    summ = {}
    for n, a in A.items():
        m, lo, hi = boot_median(a, sc)
        d, ci = (boot(sc, a, A[ref]) if n != ref else (0.0, (0.0, 0.0)))
        da, _ = dish_ape(runs, V[n])
        cells = [f"{np.median(a[ix[s]]):.1f} ({len(ix[s])})" if len(ix[s]) >= 3 else "" for s in STRATA[1:]]
        out.append(f"| {n} | {len(a)} | **{m:.1f}** [{lo:.1f}, {hi:.1f}] | " + ("" if n == ref else f"{d:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]") + f" | {100 * (a < 10).mean():.0f} | {np.median(da):.1f} | " + " | ".join(cells) + " |")
        summ[n] = {"median": m, "lo": lo, "hi": hi, "d": d, "ci": [float(ci[0]), float(ci[1])], "n": len(a)}
    return "\n".join(out) + "\n", summ


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["tune", "test"])
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--info", type=Path, required=True)
    ap.add_argument("--order", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n-scenes", type=int)
    ap.add_argument("--frozen", type=Path)
    a = ap.parse_args(argv)
    info = json.loads(a.info.read_text())
    order = [ln.split("\t") for ln in a.order.read_text().splitlines() if ln.strip()]
    keep = {f"{s}:{d.rsplit('/', 1)[-1]}" for s, d in order[:a.n_scenes]}
    if a.stage == "tune":      # TEST scenes are never loaded at selection time
        keep = {k for k in keep if is_tune(*k.split(":"))}
    a.out.mkdir(parents=True, exist_ok=True)
    arms = {m: load_arm(a.root, m, keep) for m in ("gt", "sam")}
    for m, r in arms.items():
        for j in r.values():
            for g_ in j["gt_match"]["gt_items"]:
                TOUCH[(j["key"], int(g_["id"]))] = float(g_["touch"])
    side = {"tune": lambda k: is_tune(*k.split(":")), "test": lambda k: not is_tune(*k.split(":"))}
    sub = lambda r, which: {k: j for k, j in r.items() if side[which](k)}      # noqa: E731
    has_cons = {m: sum(1 for j in r.values() for f in j["fit"].values() if len(f["views"]) >= 2) > 0 for m, r in arms.items()}
    md = [f"<!-- scenes: " + ", ".join(f"{m} {len(r)} ({len(sub(r, 'tune'))} TUNE / {len(sub(r, 'test'))} TEST)" for m, r in arms.items()) + f"; consensus views exist: {has_cons} -->\n"]
    if a.stage == "tune":
        rules = [r for r in RULES if r == "single" or has_cons["gt"]]
        c1 = [("S1", c, r) for c in CLIPS for r in rules]
        t, s1 = table("TUNE, GT masks, S1 candidates", sub(arms["gt"], "tune"), variants(sub(arms["gt"], "tune"), c1), info)
        md.append(t)
        nm = lambda c: ".".join(str(x) for x in c)      # noqa: E731
        pick = lambda S, cs: min(cs, key=lambda c: (round(S[nm(c)]["median"] / 0.1), cs.index(c)))      # noqa: E731  ties within 0.1 -> earlier (simpler) candidate
        b1 = pick(s1, c1)
        clip, rule = b1[1], b1[2]
        c2 = [("S2", clip, r, al) for al in ALPHAS for r in rules]
        t, s2 = table(f"TUNE, GT masks, S2 candidates (clip {clip})", sub(arms["gt"], "tune"), variants(sub(arms["gt"], "tune"), c2), info)
        md.append(t)
        b2 = pick(s2, c2)
        r2, a2 = b2[2], b2[3]
        best1, best2 = nm(b1), nm(b2)
        fro = {"S1": {"clip": clip, "rule": rule}, "S2": {"clip": clip, "rule": r2, "alpha": float(a2)}, "tune_S0": s1["S0"]["median"], "tune_S1": s1[best1]["median"], "tune_S2": s2[best2]["median"]}
        (a.out / "FROZEN_S.json").write_text(json.dumps(fro, indent=1))
        md.append(f"Frozen: `{json.dumps(fro)}`\n")
        # allocation diagnostic (TUNE, GT masks)
        r = sub(arms["gt"], "tune")
        V = variants(r, [("S2", clip, r2, float(a2))])
        md.append("Allocation (GT masks, TUNE): mean |share error| pp over GT-group members (n): " + "; ".join(f"{n}: {share_err(r, ov, info)[0]:.1f} ({share_err(r, ov, info)[1]})" for n, ov in V.items()) + "\n")
        (a.out / "tune_tables.md").write_text("\n".join(md))
        print("\n".join(md))
        return
    fro = json.loads(a.frozen.read_text())
    cand = [("S1", fro["S1"]["clip"], fro["S1"]["rule"]), ("S2", fro["S2"]["clip"], fro["S2"]["rule"], fro["S2"]["alpha"])]
    for which in ("test", "tune"):
        for m in ("gt", "sam"):
            r = sub(arms[m], which)
            if not r:
                continue
            t, summ = table(f"{which.upper()}, {m.upper()} masks (frozen config)", r, variants(r, cand), info)
            md.append(t)
            if m == "gt":
                V = variants(r, cand)
                md.append(f"Allocation, {which.upper()} GT masks, mean |share error| pp (n): " + "; ".join(f"{n}: {share_err(r, ov, info)[0]:.1f} ({share_err(r, ov, info)[1]})" for n, ov in V.items()) + "\n")
            json.dump(summ, open(a.out / f"summary_{which}_{m}.json", "w"), indent=1)
    # extra diagnostics on both arms: S1 vs fallback coverage
    for m in ("gt", "sam"):
        its = [(j, i) for j in arms[m].values() for i in j["items"]]
        cov = sum(1 for j, i in its if sam_vol(j["fit"].get(str(i["id"])), fro["S1"]["clip"], fro["S1"]["rule"]) is not None)
        md.append(f"S1 coverage {m}: {cov}/{len(its)} kept items have a SAM 3D volume (the rest keep the S0 volume).\n")
    (a.out / "test_tables.md").write_text("\n".join(md))
    print("\n".join(md))
    # S3 features, all scenes
    cols = ["arm", "set", "scene", "split", "item_id", "gid", "name", "kind", "s0_ml", "env_ml", "n_views", "sam_single_flat_ml", "sam_single_table_ml", "sam_cons_flat_ml", "sam_cons_table_ml", "ratio_single_flat", "ratio_cons_flat",
            "ratio_cons_table", "view_spread", "group_id", "group_size", "sam_share", "s0_share", "icp_resid_mm_med", "ext_scale_med", "dz_mm", "target_ml"]
    (a.out / "features").mkdir(exist_ok=True)
    for m in ("gt", "sam"):
        with open(a.out / "features" / f"features_{m}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, cols)
            w.writeheader()
            for k, j in sorted(arms[m].items()):
                v0 = {int(i["id"]): float(i["volume_ml"]) for i in j["items"]}
                gix = {i: (gi, len(g)) for gi, g in enumerate(j["groups"]) for i in g}
                for it in j["items"]:
                    iid = int(it["id"]); f = j["fit"].get(str(iid)) or {"views": []}
                    vs = f["views"]
                    sv = {(c, r): sam_vol(f, c, r) for c in CLIPS for r in RULES}
                    flat = [v["flat_ml"] for v in vs]
                    g = j["groups"][gix[iid][0]] if iid in gix else [iid]
                    wsum = sum((sam_vol(j["fit"].get(str(i)), "flat", "cons") or v0[i]) for i in g)
                    gm = j["gt_match"]["items"].get(str(iid), {})
                    ratio = lambda x: "" if x is None or not v0[iid] else x / v0[iid]       # noqa: E731
                    w.writerow({"arm": m, "set": j["set"], "scene": j["scene"], "split": "TUNE" if is_tune(j["set"], j["scene"]) else "TEST", "item_id": iid, "gid": (gm.get("gt_ids") or [""])[0],
                                "name": it["name"], "kind": it.get("kind"), "s0_ml": v0[iid], "env_ml": it.get("volume_envelope_ml"), "n_views": len(vs),
                                "sam_single_flat_ml": "" if sv["flat", "single"] is None else sv["flat", "single"], "sam_single_table_ml": "" if sv["table", "single"] is None else sv["table", "single"],
                                "sam_cons_flat_ml": "" if sv["flat", "cons"] is None else sv["flat", "cons"], "sam_cons_table_ml": "" if sv["table", "cons"] is None else sv["table", "cons"],
                                "ratio_single_flat": ratio(sv["flat", "single"]), "ratio_cons_flat": ratio(sv["flat", "cons"]), "ratio_cons_table": ratio(sv["table", "cons"]),
                                "view_spread": (max(flat) - min(flat)) / max(np.median(flat), 1e-6) if len(flat) > 1 else "", "group_id": gix[iid][0] if iid in gix else -1,
                                "group_size": len(g), "sam_share": (sam_vol(f, "flat", "cons") or v0[iid]) / wsum if wsum else "", "s0_share": v0[iid] / max(sum(v0[i] for i in g), 1e-9),
                                "icp_resid_mm_med": float(np.median([v["icp_resid_mm"] for v in vs])) if vs else "", "ext_scale_med": float(np.median([v["ext_scale"] for v in vs])) if vs else "",
                                "dz_mm": f.get("dz_mm", ""), "target_ml": gm.get("target_ml", "")})


if __name__ == "__main__":
    main()
