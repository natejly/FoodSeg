"""The markdown tables of docs/S3D_FIT.md section 2.0, cut out of the committed files of stage 2a2 (results/s3dfit/stage2/*.csv|json): nothing is recomputed, every row is a row of a named file with the numbers rounded as the
number check expects (an interval `x [lo, hi]` = the point and the two ends of ONE row).  Run from the repo root:  python3 scripts/s3f_doc20_tables.py OUTDIR  (writes one .md file per table)."""
import json
import sys
from pathlib import Path

import pandas as pd

R = Path("results/s3dfit")
SENS = {"ip": "iphone_v2", "v3b": "lidar_v3b"}


def iv(r, p="median", d=1):
    return f"{r[p]:.{d}f} [{r[p + '_lo']:.{d}f}, {r[p + '_hi']:.{d}f}]"


def md(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]) + "\n"


def q6_shift():
    s = pd.read_csv(R / "stage2/q6_summary.csv")
    rows = []
    for q, d in (("mag", 1), ("bd0", 1), ("bd1", 1), ("iou0", 3), ("iou1", 3)):
        for sensor in ("ip", "v3b"):
            for rung, masks in (("B", "gt"), ("B", "sam"), ("P", "gt")):
                r = s[(s.quantity == q) & (s.sensor == sensor) & (s.rung == rung) & (s.masks == masks)].iloc[0]
                rows.append([q, SENS[sensor], rung, masks, int(r.n), iv(r, "median", d), f"{r.p10:.{d}f}", f"{r.p90:.{d}f}"])
    return md(["quantity", "sensor", "rung", "masks", "n", "median [95 %]", "p10", "p90"], rows)


def q6_offset():
    s = pd.read_csv(R / "stage2/q6_summary.csv")
    rows = []
    for q in ("tau_mm", "tau_resid"):
        for sensor in ("ip", "v3b"):
            for rung, masks in (("B", "gt"), ("B", "sam"), ("P", "gt")):
                r = s[(s.quantity == q) & (s.sensor == sensor) & (s.rung == rung) & (s.masks == masks)].iloc[0]
                rows.append([q, SENS[sensor], rung, masks, int(r.n), iv(r, "median", 1), f"{r.p10:.1f}", f"{r.p90:.1f}"])
    return md(["quantity", "sensor", "rung", "masks", "n", "median [95 %]", "p10", "p90"], rows)


def q6_paired():
    p = pd.read_csv(R / "stage2/q6_paired.csv")
    rows = []
    for comp in ("pose_B_minus_P", "chain_minus_gt_at_B"):
        for q, d in (("mag", 1), ("bd0", 1), ("bd1", 1), ("iou0", 3), ("tau_mm", 1), ("tau_resid", 1)):
            for sensor in ("ip", "v3b"):
                r = p[(p.comparison == comp) & (p.quantity == q) & (p.sensor == sensor)].iloc[0]
                rows.append([comp, q, SENS[sensor], int(r.n), iv(r, "median_diff", d)])
    return md(["comparison", "quantity", "sensor", "n", "median difference [95 %]"], rows)


def vsil_q(q, configs, ctx=("gt", "B", "all46", "all")):
    t = pd.read_csv(R / "stage2/vsil_tables.csv")
    d = t[(t.q == q) & (t.masks == ctx[0]) & (t.rung == ctx[1]) & (t["set"] == ctx[2]) & (t["pop"] == ctx[3])].set_index("config")
    rows = []
    for c in configs:
        r = d.loc[c]
        rows.append([c, r.kind, f"{r.median_ip:.1f} [{r.lo_ip:.1f}, {r.hi_ip:.1f}]", f"{r.median_v3b:.1f} [{r.lo_v3b:.1f}, {r.hi_v3b:.1f}]", f"{r.score:.1f} [{r.score_lo:.1f}, {r.score_hi:.1f}]",
                     f"{r.signed_ip:.1f} / {r.signed_v3b:.1f}", f"{r.d_plane:.1f} [{r.d_plane_lo:.1f}, {r.d_plane_hi:.1f}]", f"{r.d_bl75:.1f} [{r.d_bl75_lo:.1f}, {r.d_bl75_hi:.1f}]"])
    return md(["config", "kind", "median ip [95 %]", "median v3b [95 %]", "score [95 %]", "signed ip / v3b", "score minus plane/stock [95 %]", "score minus blend/w0.75 [95 %]"], rows)


def pruning():
    j = json.load(open(R / "stage2/pruning.json"))
    rows = []
    for k, v in j["compositions"].items():
        rows.append([f"TRUE x ORACLE {k}", f"{v['true_oracle_score']:.1f}", f"{v['plane_score']:.1f}", int(v["n_items"]), "pruned" if v["pruned"] else "stays"])
    return md(["composition", "score", "plane closing", "n items", "decision"], rows)


def gate():
    g = json.load(open(R / "stage2/gate_summary.json"))["env_gate"]["quantities"]
    rows = []
    for k, label in (("S_ext_ml", "S_ext (mL)"), ("S_raw_ml", "S_raw (mL)"), ("hP_m", "hP (m)"), ("LP_m", "LP (m)"), ("ext_scale_rel", "ext_scale_rel (per mesh)"), ("e0i_resid_mm", "E0i residual (mm, per mesh)"),
                     ("local_volume_m3_fresh_fill", "fresh voxel fill (m3, one mesh per group)")):
        v = g[k]
        rows.append([label, int(v["n"]), f"{v['max_abs']:.1e}", f"{v['max_rel']:.1e}"])
    return md(["quantity", "n compared", "largest absolute difference", "largest relative difference"], rows)


def local_readout():
    """A3.1 (b): the same recomputation on this machine's environment, a read-out (`stage2/gate_local_readout.json`, the summary of the local run of tools.s3f_smoke without --gate-rel)."""
    g = json.load(open(R / "stage2/gate_local_readout.json"))["env_gate"]["quantities"]
    rows = []
    for k, label in (("S_ext_ml", "S_ext (mL)"), ("S_raw_ml", "S_raw (mL)"), ("hP_m", "hP (m)"), ("LP_m", "LP (m)"), ("ext_scale_rel", "ext_scale_rel (per mesh)"), ("e0i_resid_mm", "E0i residual (mm, per mesh)"),
                     ("local_volume_m3_fresh_fill", "fresh voxel fill (m3, one mesh per group)")):
        v = g[k]
        rows.append([label, int(v["n"]), f"{v['max_abs']:.1e}", f"{v['max_rel']:.1e}"])
    return md(["quantity", "n compared", "largest absolute difference", "largest relative difference"], rows)


def f_diff_csv(smoke_dir, item_rows="results/s3deasy/item_rows.csv", out=R / "stage2/gate_local_f_diff.csv", tol=1e-6):
    """The cells whose locally recomputed F differs from the committed `f` row by more than `tol` mL (the local run's cell files against the earlier track's rows)."""
    import glob
    rows = pd.read_csv(item_rows, low_memory=False)
    f = rows[rows.arm == "f"].set_index(["celltag", "scene"])["volume_ml"]
    out_rows = []
    for p in sorted(glob.glob(str(Path(smoke_dir) / "smoke" / "*" / "*.json"))):
        r = json.load(open(p))
        key = (r["celltag"], r["scene"])
        if key in f.index and (r.get("f") or {}).get("f_ml") is not None:
            d = float(r["f"]["f_ml"]) - float(f.loc[key])
            if abs(d) > tol:
                out_rows.append({"celltag": key[0], "scene": key[1], "f_local_ml": float(r["f"]["f_ml"]), "f_committed_ml": float(f.loc[key]), "diff_ml": d, "diff_voxels": d / (1.5e-3 ** 3 * 1e6), "rel": abs(d) / float(f.loc[key])})
    pd.DataFrame(out_rows).to_csv(out, index=False)
    return pd.DataFrame(out_rows)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    Q1 = ["plane|stock", "blend|w0.75", "TRUE|V_close", "TRUE|V_tight", "TRUE|V_mesh", "TRUE|V_sil", "f"]
    Q2 = ["SAM|aligned", "SAM|V_close", "SAM|V_mesh", "SAM|V_sil", "SAMbest|V_sil", "SAM8|V_sil"]
    if (R / "stage2/gate_local_readout.json").exists():
        (out / "local_readout.md").write_text(local_readout())
        print("local_readout", 7, "rows")
    for name, text in (("q6_shift", q6_shift()), ("q6_offset", q6_offset()), ("q6_paired", q6_paired()), ("vsil_q1", vsil_q("Q1v", Q1)), ("vsil_q2", vsil_q("Q2v", Q2)), ("pruning", pruning()), ("gate", gate())):
        (out / f"{name}.md").write_text(text)
        print(name, text.count("\n") - 2, "rows")
