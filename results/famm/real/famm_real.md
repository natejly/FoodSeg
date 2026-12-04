# Family M on the two real scans

Items paired with the weighed truth by volume rank (never by name). N = 4 item measurements (2 scans x kiwi, sweet potato): report only, no interval, no label.

| scan | arm | item | name automatic / M | volume mL automatic (err %) | volume mL M (err %) | change % | mass g automatic / M (true) | kcal automatic / M |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836 | BASE | kiwi | kiwi / kiwi | 101.7 (+12.3) | 100.6 (+11.2) | -1.0 | 101.7 / 100.6 (95) | 62.0 / 61.4 |
| 20261017_212836 | BASE | sweet potato | sweet potato / sweet potato | 262.2 (+4.0) | 259.5 (+3.0) | -1.0 | 288.4 / 285.4 (270) | 248.0 / 245.5 |
| 20261017_213105 | BASE | kiwi | kiwi / kiwi | 78.6 (-13.2) | 90.3 (-0.3) | +14.9 | 78.6 / 90.3 (95) | 47.9 / 55.1 |
| 20261017_213105 | BASE | sweet potato | sweet potato / sweet potato | 224.3 (-11.0) | 249.2 (-1.1) | +11.1 | 246.7 / 274.1 (270) | 212.2 / 235.7 |
| 20261017_212836 | FROZEN1 | kiwi | mango / mango | 101.7 (+12.3) | 100.6 (+11.2) | -1.0 | 101.7 / 100.6 (95) | 61.0 / 60.4 |
| 20261017_212836 | FROZEN1 | sweet potato | sweet potato / sweet potato | 262.2 (+4.0) | 259.5 (+3.0) | -1.0 | 288.4 / 285.4 (270) | 248.0 / 245.5 |
| 20261017_213105 | FROZEN1 | kiwi | mango / mango | 78.6 (-13.2) | 90.3 (-0.3) | +14.9 | 78.6 / 90.3 (95) | 47.1 / 54.2 |
| 20261017_213105 | FROZEN1 | sweet potato | sweet potato / sweet potato | 224.3 (-11.0) | 249.2 (-1.1) | +11.1 | 246.7 / 274.1 (270) | 212.2 / 235.7 |

Ratio of the same item, 20261017_212836 (plate) / 20261017_213105 (towel), volume:

| arm | item | automatic | M |
|---|---|---|---|
| BASE | kiwi | 1.294 | 1.115 |
| BASE | sweet potato | 1.169 | 1.041 |
| FROZEN1 | kiwi | 1.294 | 1.115 |
| FROZEN1 | sweet potato | 1.169 | 1.041 |

Pose refinement and carve gate per run:

| run | automatic mode / gain_all / gain_obj | M mode / gain_all / gain_obj | carve (automatic, M) | M mask evidence |
|---|---|---|---|---|
| BASE 20261017_212836 | refine / 0.533 / 0.587 | refine / 0.531 / 0.555 | True, True | {'support_local': True, 'halo_fix': False, 'mask_carve': False, 'n_mask_views': 292, 'n_ring_px': 393295} |
| BASE 20261017_213105 | refused / 0.268 / 0.371 | refine / 0.271 / 0.337 | True, True | {'support_local': True, 'halo_fix': False, 'mask_carve': False, 'n_mask_views': 207, 'n_ring_px': 315129} |
| FROZEN1 20261017_212836 | refine / 0.533 / 0.587 | refine / 0.531 / 0.555 | True, True | {'support_local': True, 'halo_fix': False, 'mask_carve': False, 'n_mask_views': 292, 'n_ring_px': 393295} |
| FROZEN1 20261017_213105 | refused / 0.268 / 0.371 | refine / 0.271 / 0.337 | True, True | {'support_local': True, 'halo_fix': False, 'mask_carve': False, 'n_mask_views': 207, 'n_ring_px': 315129} |

Reproduction of the committed automatic rows (results/frozen/real/real_table.json): 8 items compared, max abs volume difference 0.00e+00 mL.
