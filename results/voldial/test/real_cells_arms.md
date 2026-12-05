# The four real cells under every arm of the frozen file (A7 item 8)

Signed error in % of the truth (V - V_truth) / V_truth. **Caption: the truth is the weighed mass over the handbook density, not a measured volume (kiwi 90.5 mL, sweet potato 252 mL); two scans of two foods; development data, it selects nothing.** A = scan 20261017_212836, B = scan 20261017_213105.

| arm | label | A kiwi | A sweet potato | B sweet potato | B kiwi | mean abs error | worst abs error | G3 worst excess over R0 (points) | G3 |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | +6.3 | -0.7 | -9.6 | -8.7 | 6.3 | 9.6 | +8.3 | fail |
| C2 | plane/stock | +5.3 | -1.7 | -12.2 | -11.3 | 7.6 | 12.2 | +10.9 | fail |
| C3 | BL/w0.5 | +7.2 | +0.3 | -6.9 | -6.1 | 5.1 | 7.2 | +5.6 | fail |
| C4 | BS/on_carve/d8m8/w0.75 | +4.8 | -1.5 | -9.9 | -9.4 | 6.4 | 9.9 | +8.9 | fail |
| C5 | BS/only/d2m1/w0.75 | +3.6 | -3.1 | -10.1 | -8.8 | 6.4 | 10.1 | +8.8 | fail |
| R0 | stock/stock | +9.2 | +2.4 | -1.3 | -0.5 | 3.3 | 9.2 | +0.0 | pass |
| R1 | carve/stock | +9.2 | +2.4 | -1.3 | -0.5 | 3.3 | 9.2 | +0.0 | pass |

Identity of the F7 job's own volumes with the committed real cells (`results/corrfit_real/real_cells.csv`, largest absolute difference in mL): stock 5.12e-13, carve 5.12e-13, plane 2.84e-14.
C1, C2, C3 and R0 against `results/voldial/round2a/tables/g3.csv` (APE of the four cells, largest absolute difference in percentage points): 2.82e-13.
