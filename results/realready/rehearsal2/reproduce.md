# Rehearsal against the existing real tables

## frozen / automatic: PASS (4 item measurements against the FROZEN1 rows, max |d volume| 0.000000 mL)

| scan | true item | name (reference) | name (rehearsal) | volume mL (reference) | volume mL (rehearsal) | d | mass g (ref / rehearsal) | kcal (ref / rehearsal) |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | sweet potato | sweet potato | sweet potato | 262.153 | 262.153 | 0.000000 | 288.37 / 288.37 | 248.00 / 248.00 |
| 20261017_212836_scan | kiwi | mango | mango | 101.668 | 101.668 | 0.000000 | 101.67 / 101.67 | 61.00 / 61.00 |
| 20261017_213105_scan | sweet potato | sweet potato | sweet potato | 224.314 | 224.314 | 0.000000 | 246.75 / 246.75 | 212.20 / 212.20 |
| 20261017_213105_scan | kiwi | mango | mango | 78.566 | 78.566 | 0.000000 | 78.57 / 78.57 | 47.14 / 47.14 |

## frozen / masks-first: PASS (4 item measurements against the FROZEN1 rows, max |d volume| 0.000000 mL)

| scan | true item | name (reference) | name (rehearsal) | volume mL (reference) | volume mL (rehearsal) | d | mass g (ref / rehearsal) | kcal (ref / rehearsal) |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | sweet potato | sweet potato | sweet potato | 259.467 | 259.467 | 0.000000 | 285.41 / 285.41 | 245.46 / 245.46 |
| 20261017_212836_scan | kiwi | mango | mango | 100.630 | 100.630 | 0.000000 | 100.63 / 100.63 | 60.38 / 60.38 |
| 20261017_213105_scan | sweet potato | sweet potato | sweet potato | 249.174 | 249.174 | 0.000000 | 274.09 / 274.09 | 235.72 / 235.72 |
| 20261017_213105_scan | kiwi | mango | mango | 90.263 | 90.263 | 0.000000 | 90.26 / 90.26 | 54.16 / 54.16 |

## shipped / automatic: PASS (4 item measurements against the BASE rows, max |d volume| 0.000000 mL)

| scan | true item | name (reference) | name (rehearsal) | volume mL (reference) | volume mL (rehearsal) | d | mass g (ref / rehearsal) | kcal (ref / rehearsal) |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | sweet potato | sweet potato | sweet potato | 262.153 | 262.153 | 0.000000 | 288.37 / 288.37 | 248.00 / 248.00 |
| 20261017_212836_scan | kiwi | kiwi | kiwi | 101.668 | 101.668 | 0.000000 | 101.67 / 101.67 | 62.02 / 62.02 |
| 20261017_213105_scan | sweet potato | sweet potato | sweet potato | 224.314 | 224.314 | 0.000000 | 246.75 / 246.75 | 212.20 / 212.20 |
| 20261017_213105_scan | kiwi | kiwi | kiwi | 78.566 | 78.566 | 0.000000 | 78.57 / 78.57 | 47.93 / 47.93 |

## shipped / masks-first: PASS (4 item measurements against the BASE rows, max |d volume| 0.000000 mL)

| scan | true item | name (reference) | name (rehearsal) | volume mL (reference) | volume mL (rehearsal) | d | mass g (ref / rehearsal) | kcal (ref / rehearsal) |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | sweet potato | sweet potato | sweet potato | 259.467 | 259.467 | 0.000000 | 285.41 / 285.41 | 245.46 / 245.46 |
| 20261017_212836_scan | kiwi | kiwi | kiwi | 100.630 | 100.630 | 0.000000 | 100.63 / 100.63 | 61.38 / 61.38 |
| 20261017_213105_scan | sweet potato | sweet potato | sweet potato | 249.174 | 249.174 | 0.000000 | 274.09 / 274.09 | 235.72 / 235.72 |
| 20261017_213105_scan | kiwi | kiwi | kiwi | 90.263 | 90.263 | 0.000000 | 90.26 / 90.26 | 55.06 / 55.06 |

## Reference kcal (table kcal per 100 g of the true name x weighed mass), sealed `real_table` against `realsession_kcal` at the explicit level L1b

| true item | weighed mass g | sealed reference kcal | explicit-level reference kcal | difference | exact table row |
|---|---|---|---|---|---|
| kiwi | 95 | 57.95 | 57.95 | 0.0000 | True |
| sweet potato | 270 | 232.20 | 232.20 | 0.0000 | True |
