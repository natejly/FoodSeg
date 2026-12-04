# Per-scan log (every pipeline and stage order)

Columns after `valid`: for the frozen pipeline (FROZEN1 on guided scans, SEG on free scans) the pose-refinement decision and the estimator of the automatic order / the masks-first order, then the items (name: volume, mass, kcal) of both orders; then the items of the shipped pipeline (CAP on guided scans, BASE on free scans).

| scan | plate | mode (sheet / meta) | stop | frames | covered % (end) | valid | refinement auto / M | estimator auto / M | status auto / M | frozen: items, automatic | frozen: items, masks-first | shipped: items, automatic | shipped: items, masks-first | flags |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | P01 | guided / - | user | 292 |  () | yes | accepted / accepted | carve / carve | ok / ok | sweet potato: 262.2 mL, 288.4 g, 248.0 kcal; mango: 101.7 mL, 101.7 g, 61.0 kcal | sweet potato: 259.5 mL, 285.4 g, 245.5 kcal; mango: 100.6 mL, 100.6 g, 60.4 kcal | sweet potato: 262.2 mL, 288.4 g, 248.0 kcal; kiwi: 101.7 mL, 101.7 g, 62.0 kcal | sweet potato: 259.5 mL, 285.4 g, 245.5 kcal; kiwi: 100.6 mL, 100.6 g, 61.4 kcal |  |
| 20261017_213105_scan | P01 | free / - | free | 207 |  () | yes | refused / accepted | carve / carve | ok / ok | sweet potato: 224.3 mL, 246.7 g, 212.2 kcal; mango: 78.6 mL, 78.6 g, 47.1 kcal | sweet potato: 249.2 mL, 274.1 g, 235.7 kcal; mango: 90.3 mL, 90.3 g, 54.2 kcal | sweet potato: 224.3 mL, 246.7 g, 212.2 kcal; kiwi: 78.6 mL, 78.6 g, 47.9 kcal | sweet potato: 249.2 mL, 274.1 g, 235.7 kcal; kiwi: 90.3 mL, 90.3 g, 55.1 kcal |  |
