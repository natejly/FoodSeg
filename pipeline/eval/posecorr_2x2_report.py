"""2x2 CARVE_SHELL_MM (0.7 / 0) x pose_correct (off / on) tables on v3 val+test and v4 test, plus pooled. Prints markdown.

    python -m eval.posecorr_2x2_report V3_OFF V3_ON V4_OFF V4_ON    (local copies of cluster roots: scans/*/result.json)
Items: gt > 1 mL, on container. Stacked = stack_frac_any >= 0.10: v3 from results/sam3d_synth/v3/leakage/leakage.json (G-pose leakage run), v4 from
posecorr_split_run.stack_fracs of the OFF run (same formula, GT points only). Bootstrap: resample SCENES, ON/OFF cells vs a reference cell, difference of medians.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pipeline"))
from foodscan.density_table import infer_kind  # noqa: E402

CELLS = {"A": ("shell 0.7 / pose off (shipped auto)", "off", "ship_auto_ml"), "B": ("shell 0 / pose off", "off", "ship_auto_shell0_ml"),
         "C": ("shell 0.7 / pose on", "on", "ship_auto_ml"), "D": ("shell 0 / pose on", "on", "ship_auto_shell0_ml"),
         "P0": ("plane + underside-v1 / pose off (shipped plane)", "off", "ship_plane_ml"), "P1": ("plane + underside-v1 / pose on", "on", "ship_plane_ml")}
N_BOOT = 4000
GATES = (1000, 500)
GCELLS = {f"G{N}{t}": f"pose gate N={N}, {l}" for N in GATES for t, l in (("a", "shell 0.7"), ("b", "shell 0"), ("p", "plane"))}
GCONTRASTS = [c for N in GATES for c in ((f"G{N}a", "A"), (f"G{N}a", "C"), (f"G{N}b", "B"), (f"G{N}b", "D"), (f"G{N}p", "P0"), (f"G{N}p", "P1"))]
CONTRASTS = [("B", "A"), ("C", "A"), ("D", "A"), ("D", "C"), ("P0", "A"), ("P1", "P0")]
SOFT_SRC = ("procedural_piece", "procedural_topping")        # == soft_items.json soft|topping on v3 (71 + 9 items; nv3d and leaves are rigid)


def load(root: Path):
    return {p.parent.name: json.loads(p.read_text()) for p in sorted(root.glob("scans/*/result.json"))}


def load_sam(paths):
    """{(scene, item): ext_ml} from sam3d_synth_eval rows (median over views of the extent-matched, plane-clipped, voxel-filled pm mesh)."""
    out = {}
    for p in paths:
        for r in json.loads(Path(p).read_text()):
            if r.get("ext_ml") is not None and np.isfinite(r["ext_ml"]):
                out[(r["scene"], r["item"])] = r["ext_ml"]
    return out


def table(rows, title, cells, contrasts, subs, rng):
    out = [f"### {title}", "", "| subset | n (scenes) | estimator | median APE | mean APE | median signed |", "|---|---|---|---|---|---|"]
    ctab = []
    for sn, ssel in subs.items():
        S = [r for r in rows if ssel(r)]
        if len(S) < 3:
            continue
        g = np.array([r["gt"] for r in S])
        sc = sorted({(r["ds"], r["scene"]) for r in S})
        sidx = {x: np.array([i for i, r in enumerate(S) if (r["ds"], r["scene"]) == x]) for x in sc}
        ape = {}
        for c, lab in cells.items():
            sg = 100 * (np.array([r[c] for r in S]) / g - 1); ape[c] = np.abs(sg)
            out.append(f"| {sn} | {len(S)} ({len(sc)}) | {c} {lab} | {np.median(ape[c]):.1f} | {ape[c].mean():.1f} | {np.median(sg):+.1f} |")
        boots = [np.concatenate([sidx[sc[j]] for j in rng.integers(0, len(sc), len(sc))]) for _ in range(N_BOOT)]
        for a, b in contrasts:
            d = np.array([np.median(ape[a][i]) - np.median(ape[b][i]) for i in boots]); lo, hi = np.percentile(d, [2.5, 97.5])
            ctab.append(f"| {sn} | {a} vs {b} | {np.median(ape[a]) - np.median(ape[b]):+.1f} [{lo:+.1f}, {hi:+.1f}] |")
    return out + ["", "Median-APE difference first minus second, scene-clustered bootstrap 95 % CI:", "", "| subset | contrast | diff pp [CI] |", "|---|---|---|"] + ctab + [""]


def main():
    v3 = {"off": load(Path(sys.argv[1])), "on": load(Path(sys.argv[2]))}
    v4 = {"off": load(Path(sys.argv[3])), "on": load(Path(sys.argv[4]))}
    sam = {"v3": load_sam(sorted((REPO / "results/sam3d_synth/v3").glob("rows_A_*_s*.json"))), "v4": load_sam(sys.argv[5:])}
    leak = {(i["scene"], i["id"]): i["stack_frac_any"] for i in json.loads((REPO / "results/sam3d_synth/v3/leakage/leakage.json").read_text())["items"]}
    rows, agree = [], []
    for ds, R in (("v3", v3), ("v4", v4)):
        for sc in sorted(set(R["off"]) & set(R["on"])):
            on_items = {i["id"]: i for i in R["on"][sc]["items"]}
            for it in R["off"][sc]["items"]:
                o = on_items.get(it["id"])
                if o is None or not it.get("gt_ml") or it["gt_ml"] <= 1 or it["off_container"]:
                    continue
                own = it.get("stack_frac_any")
                if ds == "v3":
                    if (sc, it["id"]) not in leak:
                        continue
                    if own is not None:
                        agree.append((leak[(sc, it["id"])] >= 0.1) == (own >= 0.1))
                    stk = leak[(sc, it["id"])]
                else:
                    stk = own
                if stk is None:
                    continue
                r = dict(ds=ds, scene=sc, id=it["id"], gt=it["gt_ml"], stk=stk >= 0.1, soft=it["source"] in SOFT_SRC,
                         leaf=it["source"] == "procedural_leaves" or infer_kind(it["name"])[0] == "leaf", S=sam[ds].get((sc, it["id"])))
                for c, (_, cond, f) in CELLS.items():
                    r[c] = (it if cond == "off" else o)[f]
                pc = R["on"][sc]["pose_correct"]
                for N in GATES:                       # variant (1): ON only if feature mode ran with >= N SIFT matches, else poses uncorrected; never plane-only
                    ok = pc.get("mode") in ("feature", "plane+feature") and (pc.get("n_matches") or 0) >= N
                    r[f"G{N}"] = ok
                    for t, f in (("a", "ship_auto_ml"), ("b", "ship_auto_shell0_ml"), ("p", "ship_plane_ml")):
                        r[f"G{N}{t}"] = (o if ok else it)[f]
                rows.append(r)
    n = lambda d: sum(r["ds"] == d for r in rows)                                                           # noqa: E731
    out = [f"items v3 {n('v3')}, v4 {n('v4')}; scenes v3 {len({r['scene'] for r in rows if r['ds'] == 'v3'})}, v4 {len({r['scene'] for r in rows if r['ds'] == 'v4'})}; "
           f"stacked {sum(r['stk'] for r in rows)}, soft {sum(r['soft'] for r in rows)}, leaf {sum(r['leaf'] for r in rows)}; items with a SAM 3D ext value: v3 {sum(r['ds'] == 'v3' and r['S'] is not None for r in rows)}, "
           f"v4 {sum(r['ds'] == 'v4' and r['S'] is not None for r in rows)}. stack_fracs vs leakage.json on v3: class agrees on {100 * np.mean(agree):.1f} % of {len(agree)} items.", ""]
    for N in GATES:
        sc_ = {(r["ds"], r["scene"]): r[f"G{N}"] for r in rows}
        out += [f"Gate N={N}: pose correction kept in {sum(sc_.values())} of {len(sc_)} scenes (flipped to uncorrected: {sum(not v for v in sc_.values())}).", ""]
    subs = {"all": lambda r: True, "stacked": lambda r: r["stk"], "isolated": lambda r: not r["stk"], "isolated non-leaf": lambda r: not r["stk"] and not r["leaf"],
            "soft": lambda r: r["soft"], "rigid": lambda r: not r["soft"]}
    rng = np.random.default_rng(0)
    for dsn, dsel in (("v3", lambda r: r["ds"] == "v3"), ("v4", lambda r: r["ds"] == "v4"), ("pooled v3+v4", lambda r: True)):
        R_ = [r for r in rows if dsel(r)]
        if not R_:
            continue
        out += table(R_, f"{dsn}: shell x pose_correct, plane", {**{k: v[0] for k, v in CELLS.items()}, **GCELLS}, CONTRASTS + GCONTRASTS, subs, rng)
        Rs = [dict(r, **{"S": r["S"]}) for r in R_ if r["S"] is not None]
        if len(Rs) >= 10:
            cs = {"A": CELLS["A"][0], "P0": CELLS["P0"][0], "S": "SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views)"}
            out += table(Rs, f"{dsn}: SAM 3D ext vs shipped auto / plane, only the {len(Rs)} items with SAM 3D output", cs, [("S", "A"), ("P0", "A"), ("S", "P0")], subs, rng)
    print("\n".join(out))


if __name__ == "__main__":
    main()
