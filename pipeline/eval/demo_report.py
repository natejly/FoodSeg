"""Demo output for one scan, from run_meal outputs (result.json, masks/, lift.npz).

    python pipeline/eval/demo_report.py SCAN_DIR RESULT_DIR OUT_DIR [--truth data/demo_truth.json] [--n5k results/real_alt/n5k/summary.json]
Local regen (after `rsync -a bouchet:$SCR/meal/<scan>/ results/demo_meal/<scan>/` and `rsync -a bouchet:$SCR/demo/ results/demo/`):
    python pipeline/eval/demo_report.py data/scans/<scan> results/demo_meal/<scan> results/demo/<scan> --names-json results/demo/<scan>/names.json
Writes OUT_DIR/{01_rgb_keyframe,02_segmentation,03_items_3d,04_nutrition_table,00_demo_summary}.png, nutrition.md, nutrition.json.
Reuses real_meal_viz.py (items.png); SAM 3D volume is an optional column (SAM3D_DIR/<scan>/volumes.json, '<name>/pm').
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from foodscan.loader import Scan
from foodscan.segment import load_masks

PAL = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#42d4f4"]
match = lambda d, name: next((v for k, v in d.items() if k in name or name in k), None)


def fmt(x, f="{:.0f}"):
    return "-" if x is None else f.format(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scan_dir"); ap.add_argument("result_dir"); ap.add_argument("out_dir")
    ap.add_argument("--truth", default=str(HERE.parents[1] / "data/demo_truth.json"))
    ap.add_argument("--n5k", default=str(HERE.parents[1] / "results/real_alt/n5k/summary.json"))
    ap.add_argument("--names-json", default="", help="names.json from demo.sbatch (names, names_source, latency_s)")
    ap.add_argument("--sam3d", default=str(HERE.parents[1] / "results/sam3d_real"))
    a = ap.parse_args()
    scan_dir, rd, out = Path(a.scan_dir), Path(a.result_dir), Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    res = json.loads((rd / "result.json").read_text()); scan_name = res["scan"]
    # fixed item order -> same colors in 02 seg and 03 3D (real_meal_viz colors by order): reverse-alphabetical = sweet potato red, kiwi green
    res["items"].sort(key=lambda it: it["name"], reverse=True); items = res["items"]
    (rd / "result.json").write_text(json.dumps(res, indent=1))
    tp = Path(a.truth)
    truth = json.loads(tp.read_text()).get(scan_name, {}) if tp.exists() else {}
    truth.pop("note", None)
    n5k = next((r for r in json.loads(Path(a.n5k).read_text()) if r["scan"] == scan_name and abs(r["cam_h"] - 0.319) < 1e-6), None) if Path(a.n5k).exists() else None
    nm = json.loads(Path(a.names_json).read_text()) if a.names_json and Path(a.names_json).exists() else None
    sv = Path(a.sam3d) / scan_name / "volumes.json"
    sam = json.loads(sv.read_text()) if sv.exists() else {}
    sam_ml = lambda n: (lambda r: (r or {}).get("extent_matched", {}).get("median"))(match({k[:-3]: v for k, v in sam.items() if k.endswith("/pm")}, n))

    # reuse real_meal_viz for the per-item 3D figure
    gt_g = ",".join(f"{k}={v['mass_g']}" for k, v in truth.items())
    r = subprocess.run([sys.executable, str(HERE / "real_meal_viz.py"), str(scan_dir), str(rd), "--truth", gt_g])
    if r.returncode and not (rd / "viz" / "items.png").exists():
        sys.exit("real_meal_viz failed (needs open3d) and no earlier items.png")
    if r.returncode:
        print("WARNING: real_meal_viz failed (open3d missing?); reusing existing viz/items.png")
    shutil.copy(rd / "viz" / "items.png", out / "03_items_3d.png")

    # 1. RGB keyframe, 2. segmentation overlay on the same frame
    scan = Scan(scan_dir); masks, _ = load_masks(scan_dir, rd / "masks")
    fidx = sorted(masks); fi = fidx[len(fidx) // 2]
    img = {f.index: f for f in scan.frames}[fi].rgb()
    plt.imsave(out / "01_rgb_keyframe.png", img)
    m = masks[fi]
    if m.shape[:2] != img.shape[:2]:
        import cv2; m = cv2.resize(m, img.shape[1::-1], interpolation=cv2.INTER_NEAREST)
    ov = img.astype(float) / 255; col = {it["id"]: PAL[i % len(PAL)] for i, it in enumerate(items)}
    for lid, c in col.items():
        ov[m == lid] = 0.5 * ov[m == lid] + 0.5 * np.array(matplotlib.colors.to_rgb(c))
    fig, ax = plt.subplots(figsize=(10, 7.5)); ax.imshow(ov); ax.axis("off")
    ax.set_title(scan_name, fontsize=12); ax.legend(frameon=True, fontsize=13, handles=[plt.Line2D([], [], marker="s", ls="", color=col[it["id"]], label=it["name"]) for it in items], loc="lower center", ncol=len(items))
    fig.tight_layout(); fig.savefig(out / "02_segmentation.png", dpi=100); plt.close(fig)

    # 4. nutrition table (json + md + png)
    rows = []
    for it in items:
        t = match(truth, it["name"]) or {}
        rows.append({"item": it["name"], "volume_ml": it["volume_ml"], "true_volume_ml": t.get("volume_ml"),
                     "sam3d_volume_ml": sam_ml(it["name"]), "sam3d_mass_g": (lambda v: None if v is None else v * it["density_used_g_ml"])(sam_ml(it["name"])), "mass_g": it["mass_g"], "true_mass_g": t.get("mass_g"),
                     "kcal": it.get("kcal"), "protein_g": it.get("protein_g"), "carb_g": it.get("carb_g"), "fat_g": it.get("fat_g"),
                     "nutrition_source": it.get("nutrition_source")})
    tot = res.get("totals", {})
    (out / "nutrition.json").write_text(json.dumps({"scan": scan_name, "items": rows, "totals": tot, "truth": truth, "nutrition5k_dish_baseline": n5k, "naming": nm}, indent=1))
    hdr = ["item", "vol mL", "true mL", "SAM3D mL", "mass g", "SAM3D g", "true g", "kcal", "protein g", "carb g", "fat g"]
    cells = [[r["item"], fmt(r["volume_ml"]), fmt(r["true_volume_ml"]), fmt(r["sam3d_volume_ml"]), fmt(r["mass_g"]), fmt(r["sam3d_mass_g"]), fmt(r["true_mass_g"]),
              fmt(r["kcal"]), fmt(r["protein_g"], "{:.1f}"), fmt(r["carb_g"], "{:.1f}"), fmt(r["fat_g"], "{:.1f}")] for r in rows]
    sm = [r["sam3d_mass_g"] for r in rows]
    cells.append(["TOTAL", fmt(tot.get("volume_ml")), "", "", fmt(tot.get("mass_g")), fmt(sum(sm) if None not in sm else None), fmt(sum(r["true_mass_g"] for r in rows if r["true_mass_g"]) or None),
                  fmt(tot.get("kcal")), fmt(tot.get("protein_g"), "{:.1f}"), fmt(tot.get("carb_g"), "{:.1f}"), fmt(tot.get("fat_g"), "{:.1f}")])
    md = f"# {scan_name}\n\n| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr) + "\n" + "\n".join("| " + " | ".join(c) + " |" for c in cells)
    FOOT = "mass g = TSDF-envelope volume x solid-material rule x density; SAM3D g = SAM 3D extent-matched median volume x the same density_used_g_ml (no envelope correction)."
    md += "\n\n" + FOOT
    warn = [f"- {it['name']}: {it['nutrition_warning']}" for it in items if it.get("nutrition_warning")]
    if nm:
        md += f"\n\nNames: {nm.get('names') or nm.get('fallback')} (source: {nm.get('names_source')}" + (f", {nm['model']}, {nm['latency_s']} s" if nm.get("latency_s") else "") + ")"
    if n5k:
        md += f"\n\nNutrition5k image-model baseline (dish-level, cam_h 0.319): {n5k['mass_g']:.0f} g, {n5k['kcal']:.0f} kcal\n"
    (out / "nutrition.md").write_text(md + "\n" + ("\n" + "\n".join(warn) + "\n" if warn else ""))
    fig, ax = plt.subplots(figsize=(13, 1.2 + 0.5 * len(cells))); ax.axis("off")
    tb = ax.table(cellText=cells, colLabels=hdr, loc="center"); tb.auto_set_font_size(False); tb.set_fontsize(12); tb.auto_set_column_width(list(range(len(hdr)))); tb.scale(1, 2);
    for (ri, _), c in tb.get_celld().items():
        if ri == 0 or ri == len(cells): c.set_text_props(weight="bold")
    ax.text(0.5, 0.02, FOOT, ha="center", fontsize=8, transform=ax.transAxes); ax.set_title(scan_name + (f"   |   Nutrition5k baseline (dish): {n5k['mass_g']:.0f} g, {n5k['kcal']:.0f} kcal" if n5k else ""))
    fig.tight_layout(); fig.savefig(out / "04_nutrition_table.png", dpi=110); plt.close(fig)
    # 0. 2x2 summary: RGB | segmentation / 3D items | table
    fig, axs = plt.subplots(2, 2, figsize=(16, 11))
    for a_, f_, t_ in zip(axs.ravel(), ["01_rgb_keyframe", "02_segmentation", "03_items_3d", "04_nutrition_table"], ["Input frame", "SAM 3 segmentation", "3D items", "Mass and nutrition"]):
        a_.imshow(plt.imread(out / f"{f_}.png")); a_.axis("off"); a_.set_title(t_, fontsize=14)
    fig.tight_layout(); fig.savefig(out / "00_demo_summary.png", dpi=100); plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    main()
