# A3 basis: between-scan spread of the same item's volume on the two existing real scans, by stage order

Tool `pipeline/tools/a3_basis.py`; formula: d_i = 100 |v_plate - v_towel| / mean(v_plate, v_towel); SD = sqrt(mean_i(d_i^2 / 2)); items paired by volume rank; N = 2 differences.  Sources: `results/realcheck/sizing.json` (REAL_CHECK T4), the FROZEN1 run files under `results/famm/real/{auto,m}/runs/FROZEN1/real/`.

| cells | pose refinement on plate scan / towel scan | item differences between the scans, % | between-scan SD, % (N = 2 differences) | SD of the mean of three scans, % |
|---|---|---|---|---|
| REAL_CHECK T4 (stored masks first, `sizing.json`) | not recorded here | 9.27, 3.65 | **4.98** (sizing.json: 4.98) | 2.88 |
| FROZEN1, automatic order (family-M run files) | refine (0.533) / refused (0.268) | 25.64, 15.56 | **14.99** | 8.66 |
| FROZEN1, masks-first order (family-M run files) | refine (0.531) / refine (0.271) | 10.86, 4.05 | **5.80** | 3.35 |

Error SD of the item mean (three scans averaged) in the power cells of the registered design (`results/realsession/power_grid.json`, `scenarios`): 2.88, 4.76, 7.14 %.

Volumes (mL) behind the rows, smaller item first (plate scan; towel scan): automatic: 212836 [101.668, 262.153], 213105 [78.566, 224.314]; masks-first: 212836 [100.63, 259.467], 213105 [90.263, 249.174].

Caveat: two scans, two items, N = 2 differences; the spread is itself very uncertain (docs/REAL_CHECK.md T4).  The truth of the two real items is a handbook-density quotient, not a measured volume, but the between-scan spread does not use any truth.
