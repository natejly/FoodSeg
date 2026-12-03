"""madima track: tables and plots of the real-depth-vs-GT analysis and of the simulated twins (docs/MADIMA23.md section 5).

    python -I -m eval.madima_depth_report --depth DEPTH_DIR --twin TWIN_DIR --out ../results/madima/depth [--plots]

Per statistic: median over views [IQR] for the real depth and for each simulated twin (iphone_v2, v3b_low / nom / high; seeds averaged per view), split by group (plastic / real food) and
capture distance, plus the per-view paired log-ratio twin / real so that "which preset resembles the real sensor" is a number.  Nothing here is fitted.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

PRESETS = ("iphone_v2", "v3b_low", "v3b_nom", "v3b_high")


def get(d: dict, path: str):
    cur = d
    for k in path.split("."):
        if cur is None:
            return None
        cur = cur.get(k) if isinstance(cur, dict) else None
    return cur


STATS = [
    ("table MAD-sigma (mm)", "regions.table.mad_sigma"), ("table RMS (mm)", "regions.table.rms"), ("table RMS after plane (mm)", "regions.table.after_plane_rms"),
    ("plate MAD-sigma (mm)", "regions.plate.mad_sigma"), ("plate RMS (mm)", "regions.plate.rms"), ("plate RMS after plane (mm)", "regions.plate.after_plane_rms"),
    ("food MAD-sigma (mm)", "regions.food.mad_sigma"), ("food RMS (mm)", "regions.food.rms"), ("food edge band MAD-sigma (mm)", "regions.edge_food.mad_sigma"),
    ("low-freq bias, table, 20 mm smoothing (mm rms)", "bias_lowfreq.table.rms_mm"), ("low-freq bias, plate (mm rms)", "bias_lowfreq.plate.rms_mm"),
    ("encoding fit rms, all regions (mm)", "affine.fit_rms_mm"), ("gain b (file units / mm)", "affine.b_units_per_mm"),
    ("flat 9x9 patch RMS, 3x-reduced grid (mm)", "patch_rms_real_3x_mm"), ("flat 9x9 patch RMS, native grid (mm)", "patch_rms_real_mm"), ("quantisation floor of the format, 3x grid (mm)", "patch_rms_quant_floor_3x_mm"),
    ("edge width median (px of the 256x192 grid)", "edges_est.width_med_px"), ("edge share <= 1.5 px", "edges_est.frac_le_1p5"), ("edge RGB-gradient rank", "edges_est.rgb_rank_med"),
    ("edges found (steps >= 20 mm)", "edges_est.n_edges"), ("dropout share in scene", "dropout_share_in_scene"),
    ("MAD-sigma at incidence 0-15 deg (mm)", "incidence.0-15.mad_sigma_mm"), ("MAD-sigma at incidence 60-70 deg (mm)", "incidence.60-70.mad_sigma_mm"),
    ("table minus plate range offset, plate+food fit (mm)", "table_offset_vs_plate_pf_mm"),
]


def load(depth_dir: Path, twin_dir: Path):
    views = {}
    for f in sorted(depth_dir.glob("*.json")):
        r = json.loads(f.read_text())
        if "error" in r:
            continue
        key = (r["meal"], r["dist"])
        views[key] = {"group": r["group"], "real": r["real"], "twins": {}, "bias_factor": None, "pose": r["pose"]["info"]}
    for f in sorted(twin_dir.glob("*.json")):
        r = json.loads(f.read_text())
        if "error" in r:
            continue
        key = (r["meal"], r["dist"])
        if key not in views:
            continue
        views[key]["bias_factor"] = r["bias_factor"]
        for p, lst in r["twins"].items():
            views[key]["twins"][p] = lst
    return views


def per_view(views, path: str, who: str):
    """{(meal, dist): value}: real value, or the mean over the twin's seeds."""
    out = {}
    for k, v in views.items():
        if who == "real":
            x = get(v["real"], path)
            vals = [x]
        else:
            vals = [get(t, path) for t in v["twins"].get(who, [])]
        vals = [float(t) for t in vals if t is not None and np.isfinite(t)]
        if vals:
            out[k] = float(np.mean(vals))
    return out


def fmt(x):
    return "-" if x is None or not np.isfinite(x) else (f"{x:.3g}" if abs(x) < 100 else f"{x:.0f}")


def med_iqr(vals):
    v = np.array([x for x in vals if np.isfinite(x)])
    if not len(v):
        return "-"
    return f"{fmt(np.median(v))} [{fmt(np.percentile(v, 25))}, {fmt(np.percentile(v, 75))}]"


def table(views, sel_name, sel):
    L = [f"### {sel_name} (n = {sum(1 for k in views if sel(k, views[k]))} views)", "", "| statistic | real | iphone_v2 | v3b low | v3b nom | v3b high | closest preset (median |log ratio|) |", "|---|---|---|---|---|---|---|"]
    for name, path in STATS:
        pv = {w: per_view(views, path, w) for w in ("real", *PRESETS)}
        row = [med_iqr([v for k, v in pv["real"].items() if sel(k, views[k])])]
        lr = {}
        for p in PRESETS:
            row.append(med_iqr([v for k, v in pv[p].items() if sel(k, views[k])]))
            ks = [k for k in pv["real"] if k in pv[p] and sel(k, views[k]) and pv["real"][k] > 0 and pv[p][k] > 0]
            if ks and path not in ("affine.b_units_per_mm", "table_offset_vs_plate_pf_mm"):
                lr[p] = float(np.median([abs(np.log(pv[p][k] / pv["real"][k])) for k in ks]))
        best = min(lr, key=lr.get) if lr else "-"
        row.append(f"{best} ({lr[best]:.2f})" if lr else "-")
        L.append(f"| {name} | " + " | ".join(row) + " |")
    return "\n".join(L)


def amplitude_equivalent(views, sel):
    """Real low-frequency bias expressed as the simulator's persistent-field amplitude (bias_amp_m, mm): rms_real / estimator value for a unit (1 mm) field at this view's geometry."""
    out = {"table": [], "plate": []}
    for k, v in views.items():
        if not sel(k, v) or not v["bias_factor"]:
            continue
        for r in ("table", "plate"):
            x = get(v["real"], f"bias_lowfreq.{r}.rms_mm")
            f = v["bias_factor"].get(r)
            if x is not None and f and np.isfinite(x) and f > 0:
                out[r].append(x / f)
    return {r: (float(np.median(a)) if a else None, [float(np.percentile(a, 25)), float(np.percentile(a, 75))] if a else None, len(a)) for r, a in out.items()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--depth", type=Path, required=True)
    ap.add_argument("--twin", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--plots", action="store_true")
    a = ap.parse_args(argv)
    views = load(a.depth, a.twin)
    a.out.mkdir(parents=True, exist_ok=True)
    sels = [("all views", lambda k, v: True), ("plastic food", lambda k, v: v["group"] == "plastic"), ("real food", lambda k, v: v["group"] == "real"),
            ("capture at 40 cm", lambda k, v: k[1] == "40"), ("capture at 60 cm", lambda k, v: k[1] == "60")]
    md = ["# Madima23: real LiDAR depth vs ground-truth geometry, next to the simulated sensors (identical analysis code)", "",
          "Median over views [IQR]. Twins: the same GT depth and RGB pushed through the simulator, the file format (3x bilinear up-sampling, real view's affine, PNG level grid) and the identical analysis.", ""]
    for n, s in sels:
        md.append(table(views, n, s))
        md.append("")
        ae = amplitude_equivalent(views, s)
        md.append(f"Low-frequency bias as simulator amplitude (`bias_amp_m`, mm rms of the 30 mm-scale field; estimator calibrated on the simulator's own field at this geometry): "
                  f"table {fmt(ae['table'][0]) if ae['table'][0] is not None else '-'} (IQR {ae['table'][1]}, n = {ae['table'][2]}), plate {fmt(ae['plate'][0]) if ae['plate'][0] is not None else '-'} (IQR {ae['plate'][1]}, n = {ae['plate'][2]}). "
                  "Simulated levels: v3b low 0.5, nominal 1.5, high 4.8 mm; iphone_v2 draws 0.5-3 mm.")
        md.append("")
    (a.out / "depth_vs_twins.md").write_text("\n".join(md))
    # per-view csv (real) for the data card
    rows = ["meal,group,dist,b_units_per_mm,fit_rms_mm,table_mad,plate_mad,food_mad,bias_table,bias_plate,patch3x,edge_w,item_iou_after_depth_refine"]
    for (m, d), v in sorted(views.items()):
        r = v["real"]
        rows.append(",".join(str(x) for x in (m, v["group"], d, fmt(get(r, "affine.b_units_per_mm")), fmt(get(r, "affine.fit_rms_mm")), fmt(get(r, "regions.table.mad_sigma")), fmt(get(r, "regions.plate.mad_sigma")),
                                               fmt(get(r, "regions.food.mad_sigma")), fmt(get(r, "bias_lowfreq.table.rms_mm")), fmt(get(r, "bias_lowfreq.plate.rms_mm")), fmt(get(r, "patch_rms_real_3x_mm")),
                                               fmt(get(r, "edges_est.width_med_px")), fmt(1 - (v["pose"].get("sil_cost_after") or 0)))))
    (a.out / "real_views.csv").write_text("\n".join(rows) + "\n")
    print("\n".join(md[:60]))


if __name__ == "__main__":
    main()
