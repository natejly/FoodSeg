# K10n: names-only check of the vocabulary map v0 on two files of name pairs

Label: a names-only check of a blind vocabulary map by a rule that was logged before any name pair was opened. Nothing is fitted; nothing is added to the map; the pair files hold no volume, mass, density or kcal. Scope: the pair files are described as plates (95 validation plates, 21 older development plates); they have no dish-type column, so no plate/bowl split was made and none could be checked here.

## The rule, word for word

Copied from `/home/nate/data/foodseg_par/coord/entry_57_kcal_vocab_rule.md` (sha256 `cfc5a0131d30d7e0076101ff48f199a586ba196562937057068df90c5da434b3`); the planner logged it at 20:59 CST on 2026-12-06, before any name pair was opened by this session.

```text
## 2026-12-06 20:59 CST PAR/kcal - rule for a names-only check of the vocabulary map v0 on MAIN's export, DECLARED before PAR opens any name pair (the files `val.csv` and `dev.csv` of `/home/nate/data/foodseg_main/for_par/name_pairs/` only; the two sealed-family files stay unopened)
- What is checked: the map `results/par_kcal/vocab/aliases_v0.csv` (sha256 57ebf6f3...0b7b), nothing else. No name layer is built or fitted. Data: every row of `val.csv` and `dev.csv` with a pipeline name, all five arms together (BASE, CAP, SEG, FROZEN1, NAM8); foods of validation and development plates, none of a sealed family.
- Per row: the pipeline's name is resolved by the frozen lookup of version 2 on a table that holds the 55 rows of the frozen table and a placeholder row for each of the 20 census categories. Resolved by step (a): not counted. Otherwise step (b) with the map: RIGHT (the row of the item's true category), WRONG (the row of another category), or no row.
- Rule, applied mechanically to two blocks of the map: the 59 aliases that are not `kind-of`, and the 190 `kind-of` aliases. A block stays unless it sends more rows to WRONG than to RIGHT (counted over rows, names not resolved by step (a)). A block that fails is removed; the map without it is written as `aliases_v1.csv` (a subset of v0, nothing added), its sha256 is logged, and the with-alias lines offered to MAIN use it. A wrong resolution that comes from the pipeline having named another food counts as WRONG all the same (as in the rule of stage K7b).
- Also reported, deciding nothing: the share of names resolved by step (a); counts per alias; the WRONG cases listed; the same counts over distinct (name, true category) pairs.
```

As applied here (brief K10n, section 1): the two blocks of `results/par_kcal/vocab/aliases_v0.csv` (sha256 `57ebf6f34b0fd040011dd4db3a6783665edc8bcaec51440877f1ba520d8d0b7b`) are the 59 aliases whose `relation` is not `kind-of` and the 190 `kind-of` aliases. Counted over the rows whose pipeline name step (a) does not resolve, all arms (and both files) together: a block stays unless it sends more rows to the row of ANOTHER category (WRONG) than to the row of the item's true category (RIGHT). A block that fails is removed (`aliases_v1.csv` = v0 without it: same columns, same order, nothing added, nothing else removed). The table is the frozen version-2 table (55 rows) plus, in memory, a placeholder row for each of the 20 census categories without a row; steps a and b of the frozen lookup (`par_kcal_v2.resolve_trace`, guard included).

## Result

Both blocks fail the rule (non-kind-of block RIGHT 63, WRONG 112; kind-of block RIGHT 9, WRONG 23) and are removed. `results/par_kcal/vocab/aliases_v1.csv` is written: v0 without them, which is the header line only (no alias is left): 0 aliases (249 removed), sha256 `4e58a9c7c3663a814e75a71a0321d7efd4552a48c3c46e51df184e66cce4f931`.

- non-kind-of block (59 aliases): RIGHT 63, WRONG 112: FAILS, removed.
- kind-of block (190 aliases): RIGHT 9, WRONG 23: FAILS, removed.
- Rows with a pipeline name: 2145 (dev 240, val 1905); step (a) resolves 593 (27.6%) to the true row and 545 to another row; 1007 are not resolved by (a) and have a true row; 0 have no true row.
- With no alias left, step (b) of the frozen lookup finds nothing: a name has a row by step (a) alone (a mechanical consequence of the rule; nothing was decided beyond it).

Tables by file and arm, over rows and over distinct pairs, the WRONG cases, the counts per alias and the observations that were not acted on are in `summary.md`.

## What was opened

- By the script, from `/home/nate/data/foodseg_main/for_par/name_pairs/`: `val.csv` and `dev.csv`, named in full (sha256 `158340eece6940ded19f48a6d9067c908b9111259d16b35aac2911eb37eef936` and `b7f4e62e06c00565044005fab0a14ea4eb4f302da15e0e646e8f4ec4f1cddd5c`; they agree with the table of section 3 of the pairs README). An audit hook refuses every other open under `/home/nate/data/foodseg_main/`; the list of what was opened there is `opened_under_foodseg_main` of `summary.json`.
- By hand (the Read tool, not by the script): that folder's `README.md`, nothing else of it.
- The two files of names of a sealed test set in that folder were not opened, listed, counted, searched or globbed; no other path under `/home/nate/data/foodseg_main/`, nothing of `results/par_kcal/heldout2/` except `census_names.csv`, nothing of the other session's worktree, no web, no paid API, no cluster.
- Read for the data and the method, not edited: `results/par_kcal/vocab/aliases_v0.csv` and its README, `results/par_kcal/v2/table.json` (and its sha256 file), `results/par_kcal/heldout2/census_names.csv`, `pipeline/eval/par_kcal_v2.py` (the lookup), `pipeline/eval/par_kcal_price.py` (the normaliser's wrapper), the lines of `pipeline/eval/par_kcal_truth.py` that load the frozen normaliser, `pipeline/tests/test_par_kcal_vocab.py` and `results/par_kcal/scripts/k9_census.py` (how the check table is built in memory; conventions), `scripts/famm_seal_check.py`; outside git, the brief of this check, the planner's rule file above and the status file of the worker that made the map.

## Files

- `summary.json`, `summary.md`: the tables and the verdict.
- `cases.csv`: every row where an alias matched (set, arm, scene, gid, pred_name, category, alias, relation, block, target row, true row, result).
- `per_alias.csv`: every alias of v0 with its RIGHT and WRONG counts (and the guard refusals).
- `README.md`: this file.
- `indep_check.txt`: the report of `../../scripts/k10_indep.py`, an independent recount (its own reading of the files and its own loops) of every number and line of the files above and of the v1 file.
- `../../scripts/k10_vocab_check.py`: the script that made the files above.
- `../aliases_v1.csv`: the map after the rule; `../../../../pipeline/tests/test_par_kcal_vocab_v1.py`: its tests.

## Reproduce

From the checkout root: `bash /home/nate/data/foodseg_par/kcal/run_py.sh script results/par_kcal/scripts/k10_vocab_check.py` (optionally `--out-dir DIR --v1-path PATH`); a second run gives byte-identical files (no clock in them).

