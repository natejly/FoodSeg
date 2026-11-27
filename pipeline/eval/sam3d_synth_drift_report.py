"""Table for results/sam3d_synth/drift/RESULTS.md from raw/<COND>/{rows_val,rows_test,diag}.json + scans/*/pose_meta.json."""
import json, sys
from pathlib import Path
import numpy as np

raw = Path(sys.argv[1]); conds = sys.argv[2:]
rows = {c: {(r["scene"], r["item"]): r for sp in ("val", "test") for r in json.loads((raw / c / f"rows_{sp}.json").read_text())} for c in conds}
f = lambda r, k: float(r[k]) if isinstance(r.get(k), (int, float)) and np.isfinite(r[k]) else np.nan
keys = [k for k in rows[conds[0]] if all(k in rows[c] for c in conds) and f(rows[conds[0]][k], "gt_ml") > 1 and not rows[conds[0]][k]["off_container"]
        and all(np.isfinite(f(rows[c][k], "env_ml")) and np.isfinite(f(rows[c][k], "auto1.0_ml")) for c in conds)]
print(f"items: {len(keys)} common (gt_ml > 1, on the dish, envelope and auto present in every condition)\n")
def vol(c, col):
    v = np.array([100 * (f(rows[c][k], col) / f(rows[c][k], "gt_ml") - 1) for k in keys])
    return f"{np.median(abs(v)):.1f} / {np.mean(abs(v)):.1f} / {np.median(v):+.1f}"
H = ["cond", "footprint cov (vol / cells)", "lost: never seen / seen-lost-fusion / lost-lift-label / other", "plane APE med/mean/signed", "auto k=1 APE med/mean/signed",
     "plane/GT-height-map med", "hidden-pt dist mm (med/mean)", "pose err mean/end (mm, deg) raw", "pose err aligned (mm, deg)", "fused->GT NN mm", "ICP gate fallback", "refine s/scene (med)"]
out = ["| " + " | ".join(H) + " |", "|" + "---|" * len(H)]
for c in conds:
    d = json.loads((raw / c / "diag.json").read_text())["total"]; L = d["lost_vol"]
    pm = [json.loads(p.read_text()) for p in sorted((raw / c / "scans").glob("*/pose_meta.json"))]
    rt = np.array([np.mean(m["err"]["raw_t_mm"]) for m in pm]); re_ = np.array([np.mean(m["err"]["raw_r_deg"]) for m in pm])
    ret = np.array([m["err"]["raw_t_mm"][-1] for m in pm]); rer = np.array([m["err"]["raw_r_deg"][-1] for m in pm])
    at = np.array([np.mean(m["err"]["al_t_mm"]) for m in pm]); ar = np.array([np.mean(m["err"]["al_r_deg"]) for m in pm])
    nn = np.median([m["fused_nn_mm"] for m in pm]); secs = np.median([m["secs"] for m in pm])
    hid = np.array([f(rows[c][k], "env_hid_mm") for k in keys]); hid = hid[np.isfinite(hid)]
    ratio = np.median([f(rows[c][k], "env_ml") / f(rows[c][k], "gt_env_ml") for k in keys if f(rows[c][k], "gt_env_ml") > 0])
    fb = np.nanmean([1 - f(rows[c][k], "auto1.0_used") for k in keys])
    lost = " / ".join(f"{100 * d[b] / L:.0f}%" for b in ("never_visible", "clean_vis_never_returned", "returned_label_not_item", "returned_but_no_fused_pt_in_cell"))
    out.append("| " + " | ".join([c, f"{100 * d['coverage_vol']:.1f}% / {100 * d['coverage_cells']:.1f}%", lost, vol(c, "env_ml"), vol(c, "auto1.0_ml"), f"{ratio:.2f}",
                                  f"{np.median(hid):.2f} / {np.mean(hid):.2f}", f"{np.median(rt):.1f}, {np.median(re_):.2f} / {np.median(ret):.1f}, {np.median(rer):.2f}",
                                  f"{np.median(at):.1f}, {np.median(ar):.2f}", f"{nn:.2f}", f"{100 * fb:.0f}%", f"{secs:.1f}" if secs else "-"]) + " |")
print("\n".join(out))
