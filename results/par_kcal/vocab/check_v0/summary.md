# K10n summary: names-only check of the vocabulary map v0

**Result: Both blocks fail the rule (non-kind-of block RIGHT 63, WRONG 112; kind-of block RIGHT 9, WRONG 23) and are removed. `results/par_kcal/vocab/aliases_v1.csv` is written: v0 without them, which is the header line only (no alias is left): 0 aliases (249 removed), sha256 `4e58a9c7c3663a814e75a71a0321d7efd4552a48c3c46e51df184e66cce4f931`.**

Label: a names-only check of a blind vocabulary map by a rule that was logged before any name pair was opened (README). Nothing is fitted; nothing is added to the map.
Data: every row with a pipeline name of `dev.csv` and `val.csv` of MAIN's name-pair export, the five arms together (BASE, CAP, SEG, FROZEN1, NAM8). Scope: the export is described as validation and development plates (its README); the two files have no dish-type column, so no plate/bowl split was made and none could be checked here.

## 1. The rule's verdict

| block | aliases in block | RIGHT rows | WRONG rows | verdict |
|---|---|---|---|---|
| non-kind-of | 59 | 63 | 112 | FAILS: removed |
| kind-of | 190 | 9 | 23 | FAILS: removed |

Counted over rows (not distinct names), both files, all five arms, among the rows whose name step (a) does not resolve and whose true category has a row. RIGHT: the fired alias sends the name to the row of the item's true category. WRONG: to the row of another category (also when the pipeline had named another food). A block fails when WRONG is greater than RIGHT.

The same two numbers over distinct (pred_name, category) pairs (decides nothing): non-kind-of RIGHT 7, WRONG 10; kind-of RIGHT 2, WRONG 6.

## 2. Share of names resolved by step (a)

| scope (rows, all arms) | rows with a name | (a) to true row | share | (a) to another row | share | not by (a) | share | no true row | (a) to true, of rows with a true row |
|---|---|---|---|---|---|---|---|---|---|
| dev.csv | 240 | 119 | 49.6% | 34 | 14.2% | 87 | 36.2% | 0 | 49.6% |
| val.csv | 1905 | 474 | 24.9% | 511 | 26.8% | 920 | 48.3% | 0 | 24.9% |
| both files | 2145 | 593 | 27.6% | 545 | 25.4% | 1007 | 46.9% | 0 | 27.6% |

Over distinct (pred_name, category) pairs, both files, all arms: 255 pairs, (a) to true row 15 (5.9%), (a) to another row 59, not by (a) 181, no true row 0.

## 3. Counts by file and arm (rows)

Columns: `rows` rows with a pipeline name; `no true row` the true category has no row (neither the frozen table nor a census placeholder); `(a) to true` / `(a) to other` step (a) resolves the name to the row of the true category / of another category; `not by (a)` step (a) does not resolve. Of those, per block (NK non-kind-of, K kind-of): RIGHT, WRONG, none (no alias of the block resolves the name, or the guard refuses). Each block's three columns add up to `not by (a)`. The rule's verdict is the line `both all arms` of section 3; the other lines are information.

| scope | rows | no true row | (a) to true | (a) to other | not by (a) | NK RIGHT | NK WRONG | NK none | K RIGHT | K WRONG | K none |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dev BASE | 48 | 0 | 20 | 11 | 17 | 2 | 0 | 15 | 0 | 0 | 17 |
| dev CAP | 48 | 0 | 22 | 11 | 15 | 1 | 0 | 14 | 0 | 0 | 15 |
| dev SEG | 48 | 0 | 27 | 2 | 19 | 8 | 1 | 10 | 0 | 0 | 19 |
| dev FROZEN1 | 48 | 0 | 26 | 0 | 22 | 8 | 1 | 13 | 0 | 0 | 22 |
| dev NAM8 | 48 | 0 | 24 | 10 | 14 | 1 | 1 | 12 | 0 | 0 | 14 |
| dev all arms | 240 | 0 | 119 | 34 | 87 | 20 | 3 | 64 | 0 | 0 | 87 |

| scope | rows | no true row | (a) to true | (a) to other | not by (a) | NK RIGHT | NK WRONG | NK none | K RIGHT | K WRONG | K none |
|---|---|---|---|---|---|---|---|---|---|---|---|
| val BASE | 381 | 0 | 81 | 148 | 152 | 0 | 5 | 147 | 1 | 10 | 141 |
| val CAP | 381 | 0 | 85 | 151 | 145 | 0 | 8 | 137 | 3 | 10 | 132 |
| val SEG | 381 | 0 | 103 | 38 | 240 | 22 | 40 | 178 | 0 | 0 | 240 |
| val FROZEN1 | 381 | 0 | 111 | 32 | 238 | 21 | 39 | 178 | 0 | 1 | 237 |
| val NAM8 | 381 | 0 | 94 | 142 | 145 | 0 | 17 | 128 | 5 | 2 | 138 |
| val all arms | 1905 | 0 | 474 | 511 | 920 | 43 | 109 | 768 | 9 | 23 | 888 |

| scope | rows | no true row | (a) to true | (a) to other | not by (a) | NK RIGHT | NK WRONG | NK none | K RIGHT | K WRONG | K none |
|---|---|---|---|---|---|---|---|---|---|---|---|
| both BASE | 429 | 0 | 101 | 159 | 169 | 2 | 5 | 162 | 1 | 10 | 158 |
| both CAP | 429 | 0 | 107 | 162 | 160 | 1 | 8 | 151 | 3 | 10 | 147 |
| both SEG | 429 | 0 | 130 | 40 | 259 | 30 | 41 | 188 | 0 | 0 | 259 |
| both FROZEN1 | 429 | 0 | 137 | 32 | 260 | 29 | 40 | 191 | 0 | 1 | 259 |
| both NAM8 | 429 | 0 | 118 | 152 | 159 | 1 | 18 | 140 | 5 | 2 | 152 |
| both all arms | 2145 | 0 | 593 | 545 | 1007 | 63 | 112 | 832 | 9 | 23 | 975 |

## 4. Counts by file and arm (distinct (pred_name, category) pairs)

Same columns; each pair counted once within its line.

| scope | rows | no true row | (a) to true | (a) to other | not by (a) | NK RIGHT | NK WRONG | NK none | K RIGHT | K WRONG | K none |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dev BASE | 31 | 0 | 8 | 8 | 15 | 2 | 0 | 13 | 0 | 0 | 15 |
| dev CAP | 32 | 0 | 9 | 8 | 15 | 1 | 0 | 14 | 0 | 0 | 15 |
| dev SEG | 25 | 0 | 10 | 2 | 13 | 4 | 1 | 8 | 0 | 0 | 13 |
| dev FROZEN1 | 26 | 0 | 9 | 0 | 17 | 4 | 1 | 12 | 0 | 0 | 17 |
| dev NAM8 | 30 | 0 | 9 | 7 | 14 | 1 | 1 | 12 | 0 | 0 | 14 |
| dev all arms | 71 | 0 | 11 | 17 | 43 | 4 | 2 | 37 | 0 | 0 | 43 |

| scope | rows | no true row | (a) to true | (a) to other | not by (a) | NK RIGHT | NK WRONG | NK none | K RIGHT | K WRONG | K none |
|---|---|---|---|---|---|---|---|---|---|---|---|
| val BASE | 84 | 0 | 3 | 22 | 59 | 0 | 3 | 56 | 1 | 4 | 54 |
| val CAP | 97 | 0 | 3 | 28 | 66 | 0 | 4 | 62 | 2 | 3 | 61 |
| val SEG | 59 | 0 | 3 | 10 | 46 | 3 | 4 | 39 | 0 | 0 | 46 |
| val FROZEN1 | 60 | 0 | 4 | 9 | 47 | 3 | 4 | 40 | 0 | 1 | 46 |
| val NAM8 | 81 | 0 | 3 | 27 | 51 | 0 | 4 | 47 | 1 | 2 | 48 |
| val all arms | 184 | 0 | 4 | 42 | 138 | 3 | 8 | 127 | 2 | 6 | 130 |

| scope | rows | no true row | (a) to true | (a) to other | not by (a) | NK RIGHT | NK WRONG | NK none | K RIGHT | K WRONG | K none |
|---|---|---|---|---|---|---|---|---|---|---|---|
| both BASE | 115 | 0 | 11 | 30 | 74 | 2 | 3 | 69 | 1 | 4 | 69 |
| both CAP | 129 | 0 | 12 | 36 | 81 | 1 | 4 | 76 | 2 | 3 | 76 |
| both SEG | 84 | 0 | 13 | 12 | 59 | 7 | 5 | 47 | 0 | 0 | 59 |
| both FROZEN1 | 86 | 0 | 13 | 9 | 64 | 7 | 5 | 52 | 0 | 1 | 63 |
| both NAM8 | 111 | 0 | 12 | 34 | 65 | 1 | 5 | 59 | 1 | 2 | 62 |
| both all arms | 255 | 0 | 15 | 59 | 181 | 7 | 10 | 164 | 2 | 6 | 173 |

## 5. The WRONG cases

16 distinct (name, true category, alias) cases, 135 rows (all of them are lines of `cases.csv` with result WRONG). All are listed.

| pipeline name | true category | alias fired | relation | sent to the row of | rows | set | arms |
|---|---|---|---|---|---|---|---|
| cookie | Crab cake | cookie | spelling | Cookies | 45 | val | 4 |
| cookie | Falafel | cookie | spelling | Cookies | 32 | val | 2 |
| brownie | Falafel | brownie | spelling | Brownies | 14 | val | 3 |
| brownie | Crab cake | brownie | spelling | Brownies | 9 | val | 3 |
| bread roll | Kiwi | bread roll | kind-of | Yeast_bread | 7 | val | 2 |
| bread roll | Tomato_slice | bread roll | kind-of | Yeast_bread | 7 | val | 2 |
| bread roll | Falafel | bread roll | kind-of | Yeast_bread | 6 | val | 3 |
| cookie | Kiwi | cookie | spelling | Cookies | 3 | val | 2 |
| cookie | Yeast_bread | cookie | spelling | Cookies | 3 | val | 2 |
| brownie | Kiwi | brownie | spelling | Brownies | 2 | val | 2 |
| hot dog sandwich | sausages | hot dog sandwich | synonym | Frankfurter_Sandwich | 2 | dev | 2 |
| brownie | Yeast_bread | brownie | spelling | Brownies | 1 | val | 1 |
| brownie | falafel | brownie | spelling | Brownies | 1 | dev | 1 |
| cherry tomato | Tomato_slice | cherry tomato | kind-of | Tomato | 1 | val | 1 |
| sugar cookie | Kiwi | sugar cookie | kind-of | Cookies | 1 | val | 1 |
| white bread | Falafel | white bread | kind-of | Yeast_bread | 1 | val | 1 |

## 6. Aliases that fired

12 of 249 aliases resolved at least one row to a RIGHT or WRONG row (full list, with the guard refusals, in `per_alias.csv`). Aliases with WRONG > 0:

| alias | relation | target row | RIGHT | WRONG |
|---|---|---|---|---|
| cookie | spelling | Cookies | 8 | 83 |
| brownie | spelling | Brownies | 0 | 27 |
| bread roll | kind-of | Yeast_bread | 8 | 20 |
| hot dog sandwich | synonym | Frankfurter_Sandwich | 0 | 2 |
| cherry tomato | kind-of | Tomato | 0 | 1 |
| sugar cookie | kind-of | Cookies | 0 | 1 |
| white bread | kind-of | Yeast_bread | 1 | 1 |

## 7. Aside: rows whose true category has no row

None: the true category of each of the 2145 rows with a name is a row of the frozen table or one of the census placeholders, so the bucket `no true row` is empty.

## 8. Sanity: rows the pairs file marks `exact` = 1

601 rows have `exact` = 1 (the pipeline's name equals the true name after the pairs file's own normalisation). Of them, step (a) of the frozen lookup resolves 593 to the true row, 0 to another row; 8 are not resolved by (a) and 0 have no true row.

## Observations, not acted on

- Aliases whose WRONG is greater than their RIGHT: 6: `brownie` (spelling, RIGHT 0, WRONG 27); `cookie` (spelling, RIGHT 8, WRONG 83); `sugar cookie` (kind-of, RIGHT 0, WRONG 1); `hot dog sandwich` (synonym, RIGHT 0, WRONG 2); `cherry tomato` (kind-of, RIGHT 0, WRONG 1); `bread roll` (kind-of, RIGHT 8, WRONG 20). The rule judges blocks, not single aliases: no alias was judged on its own and none was changed.
- The aliases with the most WRONG rows: `cookie` 83, `brownie` 27, `bread roll` 20; together 130 of the 135 WRONG rows (96.3%). The rule counts a row WRONG whatever the reason (a name the pipeline gave to an item of another category, or an alias that is wrong); no reason was looked into.
- Rows not resolved by step (a) and not resolved by the map either (no alias, or the guard refused), among rows with a true row: 800 of 1007 (79.4%); 78 distinct names. The names are not listed anywhere in these outputs, so that no alias can be written from them.
- Rows resolved by step (a) to the row of a category other than the item's own: 545 (25.4%); the map is not involved.
- Guard refusals of an alias among rows with a true row: non-kind-of 0, kind-of 0 (counted in `none` of the blocks).

