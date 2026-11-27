# underside_v1: underside correction for the plane-closing fallback (shipped, one caveat)

Plane closing (`--volume plane`, and the `auto` fallback for top1 / few-view scans) fills straight down from the visible top surface, which over-counts rounded items
(+21..26 % on MF3D isolated items). Correction in `pipeline/foodscan/volume.py`, plane path only:

    volume_ml = envelope - UNDERSIDE_K * footprint_area * h_rim          (UNDERSIDE_K = 0.20, never below 0.5 x envelope)

`h_rim` = median height of the 2 mm cell-mean top surface in a band 2-6 mm inside the footprint edge (`underside_corrected_ml`). Reading: the prism under the rim
shelf (area x rim height) is where an undercut hides; a dome or flat pile has its rim near the support and loses little, a rounded body whose widest part sits high
loses more (a ball would lose 1/3 of the shelf; the fit gives 0.20 because the side views already carve some of it away). One fitted parameter, fitted on **MF3D dev
categories only** (110 pooled orbit+top1 items, minimise mean |log(pred / mesh volume)|, `eval/underside_fit.py`). Applied in `item_volume_result` only when `carved_ml is None`.
`volume_envelope_ml` stays raw, so the mass rule (it divides by ENVELOPE_RATIO, which already absorbs the overshoot) is unchanged; only the reported `volume_ml` of plane-path items moves.

## Before / after (bias / median APE / mean APE, %, vs exact GT volume; oracle names + GT masks, `--volume plane`)
| set | split | n | before | after (shipped) | scalar c x envelope (c = 0.805, same dev fit) |
|---|---|---|---|---|---|
| MF3D top1 | dev (fit) | 55 | +26.8 / 26.8 / 39.7 | +2.0 / 10.3 / 19.8 | +2.1 / 10.7 / 20.7 |
| MF3D top1 | held-out | 57 | +25.9 / 25.9 / 39.0 | +2.1 / 9.1 / 17.7 | +1.4 / 10.2 / 19.7 |
| MF3D orbit-plane | dev (fit) | 55 | +21.3 / 21.3 / 29.2 | -1.8 / 7.6 / 13.8 | -2.4 / 9.2 / 13.8 |
| MF3D orbit-plane | held-out | 57 | +22.6 / 22.6 / 30.8 | +1.4 / 7.9 / 12.4 | -1.3 / 7.6 / 13.7 |
| synth nvpilot_v3, non-stacked | val | 41 | +8.0 / 16.1 / 165.9 | -4.3 / 20.3 / 134.1 | -13.0 / 23.5 / 134.4 |
| synth nvpilot_v3, non-stacked | test | 27 | +43.9 / 43.9 / 255.5 | +12.9 / 19.2 / 192.1 | +15.8 / 21.5 / 196.8 |
| synth nvpilot_v3, non-stacked | val+test | 68 | +18.5 / 28.5 / 201.4 | +2.3 / 19.7 / 157.1 | -4.6 / 22.3 / 159.2 |

Real scans, `--volume plane` forced, saved GT-instance masks (mL, GT kiwi 90.5, sweet potato 252; error % in brackets):
| scan | kiwi before -> after | sweet potato before -> after |
|---|---|---|
| 20261017_212836_scan | 116.0 (+28.2) -> 94.1 (+4.0) | 279.2 (+10.8) -> 225.8 (-10.4) |
| 20261017_213105_scan | 102.3 (+13.0) -> 84.0 (-7.2) | 267.4 (+6.1) -> 221.5 (-12.1) |
Median |error| over the 4 items 11.9 -> 8.8 %, median signed +11.9 -> -8.8 %: the kiwi gets much better, the sweet potatoes (elongated, vertical-sided) are pushed to a ~10 % under-count.

Synth items: `gt_ml > 1`, on the dish, not stacked (`stack_frac_any < 0.10` from `sam3d_synth_v3_drift/leakage/leakage.json`, i.e. `eval/sam3d_synth_leakage.py`), GT poses + GT masks + oracle dish
support (`footprint2_synth/c0/G`), envelope vs `gt_ml` (full item volume). Synth mean APE is dominated by leaves / toppings (gt 5-10 mL, envelope 10-30x bigger: material volume vs
enclosure), which no shape correction can fix. MF3D n: 55 / 57 (watertight non-bowl, `drift_v1/split.json`, dev = even alphabetical categories).

## Ship rule and the caveat
Held-out MF3D (top1 and orbit) and pooled non-stacked synth improve in median APE (25.9 -> 9.1, 22.6 -> 7.9, 28.5 -> 19.7) and |bias| is not worse anywhere (synth +18.5 -> +2.3, val +8.0 -> -4.3, test +43.9 -> +12.9),
so it ships. **Not clean on synth val taken alone**: median APE 16.1 -> 20.3 (the baseline was already near-unbiased there, +8 %). Paired bootstrap of the median-APE change: val +4.2 pp
(95 % CI -36..+12, 21 items better / 20 worse), test -24.7 pp (CI -44..-4, 20 / 7), pooled -8.7 pp (CI -28..+5, 41 / 27). So the synth evidence is a significant gain on test, nothing detectable on val,
and not significant pooled; the MF3D gain is large and consistent. If the rule is read as "val and test must each improve", this is a null on synth val.
The shape term earns a little over a plain scalar: pooled synth 19.7 vs 22.3, MF3D held-out top1 9.1 vs 10.2, orbit 7.9 vs 7.6 (a tie). Other features were tried on the same dev fit
(rim slope, H/D, hr/H, volume above rim, mirror-the-top, slope-gated shelf): none beat the shelf term by a useful margin; mirroring the visible top fails for vertical-sided items (rim is at full height).

## Known failure mode
Vertical-sided / flat-topped items (box, slab, pancake stack in orbit): rim height = full height, so the model removes 0.2 x A x H although there is no undercut (the synthetic box in
`tests/test_mass_step.py` goes 16 -> 12.5 mL). Those two existing assertions (`volume_ml == volume_envelope_ml` on the plane path) were changed: the alias no longer holds, `volume_envelope_ml` is unchanged.
Not a substitute for carving: carved volumes are untouched (below), and `--volume auto` still prefers carving when it can.

## Verification
- Carve path untouched: 188 `item_volume_result` calls on dumped real / MF3D / synth items, old module (hunk removed) vs new: with `carved_ml` the output dict is bit-identical; without, only `volume_ml` differs (94 / 94 changed).
  (End-to-end reruns are not bit-reproducible run to run on this machine even with seeds, hence the call-level check.)
- `cd pipeline && python -m pytest tests -q`: 211 passed, 21 skipped, 0 failed (new `tests/test_underside.py`; two assertions in `tests/test_mass_step.py` updated as above).
- The dumped plane envelopes reproduce the existing baselines (MF3D top1 dev +26.8 / test +25.9 as in `footprint_v1`).

## Reproduce
Cluster (CPU, own copy `$PROJ/pipeline_underside`, never sync.sh): `scripts/bouchet/underside_dump.sbatch` (array 0-13, MF3D run A plane via `eval/underside_dump.py mf3d`), `underside_dump.py synth ...` (job 32789703),
dumps in `$PROJ/results/metafood3d/e2e/runs/underside_v1/dump/{mf3d/items,synth}` (the MF3D jobs log a late FileNotFoundError from the mass step, missing data/density in the copy dir, after the item dump is written; harmless).
Real: `python -m eval.underside_dump real SCAN MASKS OUT --names kiwi,"sweet potato"` locally. Fit + tables: `python -m eval.underside_fit DUMP_ROOT` (needs `synth_rows_{val,test}.json` = `data/footprint2_synth/c0/G/rows_*.json` in DUMP_ROOT).
