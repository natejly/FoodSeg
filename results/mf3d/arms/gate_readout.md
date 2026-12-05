# Gate path read-outs (51 DEV scenes of EASY-single, nine arms; development assets, nothing tuned or selected)

Source: `dev_items_for_par.csv` (no truth mass or kcal).  The gate decision is the scene's: every item of a scene is on the scene's path.

## (a) Items per gate path per arm (scored items + extras)

| arm | carve: scored + extra | plane_closing: scored + extra | other paths |
|---|---|---|---|
| BASE | 50 + 6 | 1 + 0 | 0 |
| CAP | 50 + 10 | 1 + 0 | 0 |
| SEG | 50 + 5 | 1 + 0 | 0 |
| FROZEN1 | 50 + 7 | 1 + 0 | 0 |
| NAM8 | 50 + 8 | 1 + 0 | 0 |
| GTM_T0 | 50 + 0 | 1 + 0 | 0 |
| GTM_T2 | 50 + 0 | 1 + 0 | 0 |
| ORN_T0 | 50 + 5 | 1 + 0 | 0 |
| ORN_T2 | 50 + 7 | 1 + 0 | 0 |

Total rows per path: carve 498, plane_closing 9.

## (b) The volume the mass rule took relative to the reported volume (`pred_volume_ml`)

`mass_volume_ml / pred_volume_ml` (the rule's input volume) and `solid_ml_in_mass_rule / pred_volume_ml` (the volume the density was multiplied with); n, median, [min, max].

| gate path | kind | n rows | mass_volume_ml / reported: median [min, max] | solid_ml_in_mass_rule / reported: median [min, max] |
|---|---|---|---|---|
| carve | all | 487 | 1.000 [1.000, 1.280] | 1.000 [1.000, 1.000] |
| carve | liquid | 2 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |
| carve | pieces | 198 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |
| carve | pile | 63 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |
| carve | single | 158 | 1.280 [1.280, 1.280] | 1.000 [1.000, 1.000] |
| carve | solid | 66 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |
| plane_closing | all | 9 | 1.140 [1.135, 1.207] | 0.943 [0.890, 1.140] |
| plane_closing | single | 6 | 1.206 [1.140, 1.207] | 0.942 [0.890, 0.943] |
| plane_closing | solid | 3 | 1.140 [1.135, 1.140] | 1.140 [1.135, 1.140] |

Recomputation check: of 496 rows with both volumes, 0 differ from the table's `mass_vol_over_reported`, 0 from `solid_over_reported`, and 0 plane-closing rows flagged `mass_vol_is_envelope` have a mass volume different from `volume_envelope_ml`.

## The rows that are not on the carve path

| scene | category | arm | role | kind | reported (ml) | envelope (ml) | mass_volume (ml) | solid in mass rule (ml) | mass_volume / reported | solid / reported | mass volume is the envelope |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s998027 | chicken breast | CAP | scored | single | 307.841 | 350.844 | 350.844 | 274.097 | 1.140 | 0.890 | 1 |
| s998027 | chicken breast | FROZEN1 | scored | solid | 307.841 | 350.844 | 350.844 | 350.844 | 1.140 | 1.140 | 1 |
| s998027 | chicken breast | NAM8 | scored | single | 307.841 | 350.844 | 350.844 | 274.097 | 1.140 | 0.890 | 1 |
| s998027 | chicken breast | GTM_T2 | scored | solid | 311.060 | 353.022 | 353.022 | 353.022 | 1.135 | 1.135 | 1 |
| s998027 | chicken breast | ORN_T2 | scored | solid | 307.841 | 350.844 | 350.844 | 350.844 | 1.140 | 1.140 | 1 |
| s998046 | lemon | BASE | scored | single | 227.948 | 275.020 | 275.020 | 214.859 | 1.207 | 0.943 | 1 |
| s998046 | lemon | SEG | scored | single | 227.948 | 275.020 | 275.020 | 214.859 | 1.207 | 0.943 | 1 |
| s998046 | lemon | GTM_T0 | scored | single | 229.085 | 276.221 | 276.221 | 215.798 | 1.206 | 0.942 | 1 |
| s998046 | lemon | ORN_T0 | scored | single | 227.948 | 275.020 | 275.020 | 214.859 | 1.207 | 0.943 | 1 |
