import csv, json, ast
from pathlib import Path
L = Path("/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/ladder")
UND = "undercut/underside hidden under the visible top (red wedge in slice = hull-only volume no view can remove)"
CAUSE = {
 "mf3d": {
  "Carrot__carrot_3": "wide curved slab raised off the table: " + UND, "Papaya__new_pappaya_2": "half papaya, hollow/concave cut face hidden under the dome: " + UND,
  "Chocolate__new_chocolate_1": "thin 1.4 cm slab with hollow underside (GT fill 0.39): " + UND, "Nachos__new_nachos_1": "heap of chips with a cavity beneath: " + UND,
  "Tuna_salad__new_tuna_salad_2": "dish-shaped pile, rim over a hollow interior: " + UND, "Breaded_Fish__breaded_fish_2": UND + " (bottom lifted)",
  "Breaded_Fish__breaded_fish_3": UND + " (bottom lifted)", "Mac__new_mac_and_cheese_1": "mushroom profile, top rim wider than base: overhang cavity is occluded by the rim",
  "Peanuts__new_peanut_6": "conical heap with flat overhanging top: overhang cavity occluded by the rim", "Chicken_breast__breast_2": UND,
  "Breaded_Fish__breaded_fish_1": UND, "Salmon_Grill__new_salmon_1": "slab, underside gap along base + 0.7 mm shell residual", "Mac__mac1": "base gap under dome: " + UND,
  "Mashed_Potato__new_mashed_potato_2": "thin base gap: " + UND, "Chicken_tender__tender_1": "base gap under rounded body: " + UND},
 "nv3d_c": {
  "id-98-lobster-75g": "curved body with large cavity beneath (GT fill 0.17): hidden volume, VH_ideal +46 %",
  "id-13-salad-beef-strip-1g": "1.2 mL sliver: shell 0.7 mm removes ~38 % of its volume (shell-0 run: -3 %)", "id-97-french-fry-6g": "thin 2 cm stick, 7.5 mL: shell over-subtraction (shell 0: -6 %)",
  "id-62-lasagna-390g": "15 cm slab, base lifted along its whole width: " + UND, "id-8-nature-valley-granola-bar-1g": "2.2 mL: shell over-subtraction (shell 0: +8 %)",
  "id-59-rib-98g": UND, "id-100-steak-153g": UND, "id-85-pork-feet-116g": UND, "id-12-carrot-9g": "11 mL thin cylinder: shell over-subtraction (shell 0: -0.6 %)",
  "id-102-steak-piece-13g": "16 mL thin upright piece: shell over-subtraction (shell 0: -0.5 %)", "id-24-near-whole-chicken-680g": UND,
  "id-5-salad-chicken-strip-15g": UND, "id-103-steak-piece-14g": "17 mL thin upright piece: shell over-subtraction (shell 0: +0.9 %)", "id-26-chicken-leg-133g": UND,
  "id-6-salad-chicken-strip-18g": "17 mL thin strip: shell over-subtraction (shell 0: +5 %)"},
}
DRIFT = "pose drift: fused cloud displaced/ghosted vs the GT silhouettes (see sheet), sigma_hat inflated to {m} mm so the margin is large and carve survivors shift/erode; GT poses recover it to {b:+.0f} %"


def tab(b, extra=""):
    rows = list(csv.DictReader(open(L / "out" / f"worst15_{b}.csv")))
    out = [f"| key | class | GT mL | default % | a | b | c0 | d26 (hull) | GT top-map % | plane off mm | sigma_hat mm | " + ("drift RMS mm | " if b == "nv3d_d" else "") + "cause |", "|---|---|---|---|---|---|---|---|---|---|---|" + ("---|" if b == "nv3d_d" else "") + "---|"]
    for r in rows:
        if b == "nv3d_d":
            bb = float(r["b"])
            c = (DRIFT.format(m=r["margin_mm"], b=bb) if r["key"] != "id-98-lobster-75g" else "hidden volume (VH_ideal +46 %, GT poses still +60 %) plus drift")
        else:
            c = CAUSE[b][r["key"]]
        out.append(f"| {r['key']} | {r['type']} | {r['gt_ml']} | {r['default_signed']} | {r['a']} | {r['b']} | {r['c0']} | {r['d26']} | {r['gt_topmap']} | {r['plane_off_mm']} | {r['sigma_hat_mm']} | " + (f"{r['drift_rms_mm']} | " if b == "nv3d_d" else "") + f"{c} |")
    return "\n".join(out)


(L / "out" / "worst_tables.md").write_text("\n\n".join(f"#### {b}\n\n{tab(b)}" for b in ("mf3d", "nv3d_c", "nv3d_d")))
