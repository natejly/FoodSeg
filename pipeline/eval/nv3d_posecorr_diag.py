"""Local diagnosis of pose-correct on the drifted NV-3D orbit scans, from the run JSONs only.

    python -m eval.nv3d_posecorr_diag RAW      # RAW = results/nv3d/e2e/raw ; writes RAW/../posecorr_diag.md and .csv
Pairs d_s07 (no correction) with d_s07_pc per scan: bias change = signed % error(pc) - signed % error(base), vs mode, matches, rms0/rms1, margin."""
import csv, json, sys
from pathlib import Path
import numpy as np

raw = Path(sys.argv[1])
rank = lambda a: np.argsort(np.argsort(a)).astype(float)                       # noqa: E731
sp = lambda a, b: float(np.corrcoef(rank(a), rank(b))[0, 1])                    # noqa: E731
rows = []
for f in sorted((raw / "gt").glob("*.json")):
    g = json.loads(f.read_text()); k = f.stem
    r = {}
    for n in ("d_s07", "d_s07_pc"):
        j = json.loads((raw / "runs" / n / "A/orbit" / f"{k}.json").read_text())["result"]
        r[n] = (j["totals"]["volume_ml"], j["support"]["carve"], j["support"].get("pose_correct") or {})
    e = {n: 100 * (r[n][0] - g["vol_gt"]) / g["vol_gt"] for n in r}
    cb, cp, pc = r["d_s07"][1], r["d_s07_pc"][1], r["d_s07_pc"][2]
    rows.append(dict(key=k, truth_src=g["truth_src"], err_base=e["d_s07"], err_pc=e["d_s07_pc"], d_bias=e["d_s07_pc"] - e["d_s07"],
                     mode=pc.get("mode"), n_matches=pc.get("n_matches", 0), rms0=pc.get("rms0_mm"), rms1=pc.get("rms1_mm"),
                     margin_b=cb.get("margin_mm"), margin_p=cp.get("margin_mm"), used_b=cb.get("used"), used_p=cp.get("used")))
R = [r for r in rows if r["truth_src"] != "ref" and r["used_b"] and r["used_p"]]
fb = [r for r in rows if r["mode"] not in ("feature", "plane+feature")]
L = [f"scans {len(rows)}, closed-mesh and carved in both {len(R)}; plane-only fallbacks {len(fb)} (of {len(rows)}); plane+feature {len(rows) - len(fb)}"]
m = np.array([r["n_matches"] for r in rows if r["mode"] in ("feature", "plane+feature")])
L.append(f"SIFT matches (plane+feature scans): min {m.min()} / median {int(np.median(m))} / max {m.max()}; fallback scans: " +
         (f"median {int(np.median([r['n_matches'] for r in fb]))} matches recorded" if fb else "none"))
for lab, rs in (("plane+feature", [r for r in R if r["mode"] in ("feature", "plane+feature")]), ("plane-only", [r for r in R if r["mode"] not in ("feature", "plane+feature")])):
    if rs:
        L.append(f"{lab}: n={len(rs)} median bias before {np.median([r['err_base'] for r in rs]):+.1f} -> after {np.median([r['err_pc'] for r in rs]):+.1f} %; "
                 f"median margin {np.median([r['margin_b'] for r in rs]):.1f} -> {np.median([r['margin_p'] for r in rs]):.1f} mm")
F = [r for r in R if r["mode"] in ("feature", "plane+feature")]
L += ["", "Spearman of the per-scan bias change (pc - base, pp) with:", "| variable | all carved (n=%d) | plane+feature only (n=%d) |" % (len(R), len(F)), "|---|---|---|"]
for lab, fn in (("margin after (mm)", lambda r: r["margin_p"]), ("margin change (after - before)", lambda r: r["margin_p"] - r["margin_b"]),
                ("margin before (mm)", lambda r: r["margin_b"]), ("bias before (%)", lambda r: r["err_base"]),
                ("SIFT matches", lambda r: r["n_matches"]), ("rms0 (mm)", lambda r: r["rms0"]), ("rms1 (mm)", lambda r: r["rms1"]),
                ("rms1 - rms0 (mm)", lambda r: r["rms1"] - r["rms0"])):
    c = []
    for rs in (R, F):
        x = [(fn(r), r["d_bias"]) for r in rs if None not in (r["rms0"], r["rms1"]) or "rms" not in lab]
        c.append(f"{sp(*zip(*x)):+.2f}" if len(x) > 3 else "-")
    L.append(f"| {lab} | {c[0]} | {c[1]} |")
rm0 = [r["rms0"] for r in rows if r["rms0"] is not None]; rm1 = [r["rms1"] for r in rows if r["rms1"] is not None]
L += ["", f"Correction's own pose-error estimate (feature step residual, not GT): rms0 median {np.median(rm0):.1f} -> rms1 {np.median(rm1):.1f} mm "
          f"(rms1 < rms0 in {sum(a > b for a, b in zip(rm0, rm1))}/{len(rm0)} scans)",
      f"Margin before/after (median, carved both): {np.median([r['margin_b'] for r in R]):.1f} -> {np.median([r['margin_p'] for r in R]):.1f} mm; margin shrank in {sum(r['margin_p'] < r['margin_b'] for r in R)}/{len(R)}",
      f"Bias change pc - base: median {np.median([r['d_bias'] for r in R]):+.1f} pp; worse by >5 pp in {sum(r['d_bias'] < -5 for r in R)}, better by >5 pp in {sum(r['d_bias'] > 5 for r in R)}",
      "", "Worst 8 scans (largest bias drop):", "| key | mode | matches | rms0 -> rms1 mm | margin mm before -> after | bias % before -> after |", "|---|---|---|---|---|---|"]
for r in sorted(R, key=lambda r: r["d_bias"])[:8]:
    L.append(f"| {r['key']} | {r['mode']} | {r['n_matches']} | {r['rms0']} -> {r['rms1']} | {r['margin_b']:.1f} -> {r['margin_p']:.1f} | {r['err_base']:+.0f} -> {r['err_pc']:+.0f} |")
out = raw.parent / "posecorr_diag.md"
out.write_text("\n".join(L) + "\n")
with open(raw.parent / "posecorr_diag.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
print("\n".join(L))
