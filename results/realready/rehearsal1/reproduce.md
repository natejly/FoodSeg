# Rehearsal against the existing real tables

## frozen / automatic: PASS (4 item measurements against the FROZEN1 rows, max |d volume| 0.000000 mL)

| scan | true item | name (reference) | name (rehearsal) | volume mL (reference) | volume mL (rehearsal) | d | mass g (ref / rehearsal) | kcal (ref / rehearsal) |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | sweet potato | sweet potato | sweet potato | 262.153 | 262.153 | 0.000000 | 288.37 / 288.37 | 248.00 / 248.00 |
| 20261017_212836_scan | kiwi | mango | mango | 101.668 | 101.668 | 0.000000 | 101.67 / 101.67 | 61.00 / 61.00 |
| 20261017_213105_scan | sweet potato | sweet potato | sweet potato | 224.314 | 224.314 | 0.000000 | 246.75 / 246.75 | 212.20 / 212.20 |
| 20261017_213105_scan | kiwi | mango | mango | 78.566 | 78.566 | 0.000000 | 78.57 / 78.57 | 47.14 / 47.14 |

## frozen / masks-first: FAIL (4 item measurements against the FROZEN1 rows, max |d volume| 0.189703 mL)

| scan | true item | name (reference) | name (rehearsal) | volume mL (reference) | volume mL (rehearsal) | d | mass g (ref / rehearsal) | kcal (ref / rehearsal) |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | sweet potato | sweet potato | sweet potato | 259.467 | 259.657 | 0.189703 | 285.41 / 285.62 | 245.46 / 245.64 |
| 20261017_212836_scan | kiwi | mango | mango | 100.630 | 100.633 | 0.003532 | 100.63 / 100.63 | 60.38 / 60.38 |
| 20261017_213105_scan | sweet potato | sweet potato | sweet potato | 249.174 | 249.135 | -0.038995 | 274.09 / 274.05 | 235.72 / 235.68 |
| 20261017_213105_scan | kiwi | mango | mango | 90.263 | 90.282 | 0.019219 | 90.26 / 90.28 | 54.16 / 54.17 |

## shipped / automatic: FAIL (4 item measurements against the BASE rows, max |d volume| n/a mL)

| scan | true item | name (reference) | name (rehearsal) | volume mL (reference) | volume mL (rehearsal) | d | mass g (ref / rehearsal) | kcal (ref / rehearsal) |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | sweet potato | sweet potato | None | 262.153 | n/a | n/a | 288.37 / n/a | 248.00 / n/a |
| 20261017_212836_scan | kiwi | kiwi | None | 101.668 | n/a | n/a | 101.67 / n/a | 62.02 / n/a |
| 20261017_213105_scan | sweet potato | sweet potato | None | 224.314 | n/a | n/a | 246.75 / n/a | 212.20 / n/a |
| 20261017_213105_scan | kiwi | kiwi | None | 78.566 | n/a | n/a | 78.57 / n/a | 47.93 / n/a |

## shipped / masks-first: FAIL (4 item measurements against the BASE rows, max |d volume| n/a mL)

| scan | true item | name (reference) | name (rehearsal) | volume mL (reference) | volume mL (rehearsal) | d | mass g (ref / rehearsal) | kcal (ref / rehearsal) |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | sweet potato | sweet potato | None | 259.467 | n/a | n/a | 285.41 / n/a | 245.46 / n/a |
| 20261017_212836_scan | kiwi | kiwi | None | 100.630 | n/a | n/a | 100.63 / n/a | 61.38 / n/a |
| 20261017_213105_scan | sweet potato | sweet potato | None | 249.174 | n/a | n/a | 274.09 / n/a | 235.72 / n/a |
| 20261017_213105_scan | kiwi | kiwi | None | 90.263 | n/a | n/a | 90.26 / n/a | 55.06 / n/a |

## Reference kcal (table kcal per 100 g of the true name x weighed mass), sealed `real_table` against `realsession_kcal` at the explicit level L1b

| true item | weighed mass g | sealed reference kcal | explicit-level reference kcal | difference | exact table row |
|---|---|---|---|---|---|
| kiwi | 95 | 57.95 | 57.95 | 0.0000 | True |
| sweet potato | 270 | 232.20 | 232.20 | 0.0000 | True |
