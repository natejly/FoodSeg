# Vocabulary map (alias -> row name) for the density table, version 0

**Label: a vocabulary mapping onto the table's rows; not learned from any pipeline output.**

## What it is

`aliases_v0.csv` maps an alias (a synonym, a regional name, a spelling variant, a common menu or shop name, an abbreviation, or a narrower name of a food whose row is plainly
its class) to the name of a row of the density table. Columns: `alias,row_name,relation,note`. `row_name` is exactly the category name of a row, either of the version-2 table
(`results/par_kcal/v2/table.json`, 55 rows) or of the census of the categories that will get rows later (`results/par_kcal/heldout2/census_names.csv`, 30 categories, 10 of them
already rows of the table): 75 row names in all.

It is the alias map that step (b) of the frozen name resolution of version 2 takes (`pipeline/eval/par_kcal_v2.py`: `resolve_trace`, `resolve_row`; the file parses with
`read_alias_pairs`). Step (b) compares the normalised alias (the frozen normaliser) with the normalised row name, and then applies the guard: the shipped kind of the alias must
equal the shipped kind of the row's own name, otherwise there is no row. Nothing frozen was touched and no existing file was edited.

On the version-2 table alone only the aliases of the 55 table rows act (165 aliases); the 84 aliases of the 20 rows that exist only in the census find no row and do nothing until
a table that holds those rows is used.

## Written blind

The map was written from the row names and from general knowledge of how foods are called, never from names that the pipeline produced. The reason is the sealed test set, whose
foods are among the rows: a map that had seen the pipeline's names for them could not be used there.

Opened (read):

- the brief of the task (outside git) and the header of the python wrapper of the stage;
- `results/par_kcal/v2/table.json`, through a small script that printed only each row's key, category, name and the shipped kind of the name (no density, count or other number
  was printed or read);
- `results/par_kcal/heldout2/census_names.csv` (the whole file: 30 categories, names, normalised keys);
- `pipeline/eval/par_kcal_v2.py` (the list of its top-level definitions, the name resolution with its guard, `shipped_kind`, `_alias_map`, `read_alias_pairs`) and the first 140 lines
  of `pipeline/eval/par_kcal_price.py` (the normaliser's wrapper and the table builder);
- `results/par_kcal/k7/b_batch_example_aliases.csv`, the one-line example file, for the file format only.

Called, not read: the frozen normaliser and the frozen shipped kind, through `par_kcal_price.norm_name` and `par_kcal_v2.shipped_kind`, on strings written by the worker.

Not opened: anything under `results/mf3d/`, `results/namer2/`, `results/name3d/`, `results/frozen/`, `results/confirm/`, `results/par_kcal/k6/`, `results/par_kcal/k8/` and the rest of
`results/par_kcal/k7/`; the rest of `results/par_kcal/heldout2/`; `docs/KCAL_STAGE.md`, `docs/KCAL_SESSION.md`; the scratch trees of the earlier stages; any file of name pairs,
predictions or judged names; the other worktree. No search of the repository for food names, no query of the knowledge graph, no web access, no paid service, no sub-agent.

## Rules for an alias

1. It names the same food in the same form as the row: a synonym, a regional name, a spelling variant, a common menu or shop name, an abbreviation. `relation` says which:
   `synonym`, `regional`, `spelling`, `menu`, `abbrev`.
2. A narrower name may point to a generic row only when the row is plainly the class it belongs to and no other row is closer (`relation` = `kind-of`: a flavoured, filled-by-name
   or topped variant, a variety, a species, a trim of the same cut). Never a broader name; never a different preparation that changes the food's density class (fried against raw,
   whole against sliced, filled against plain); never an ingredient for a dish or a dish for an ingredient.
3. After normalisation an alias equals no row key, no other alias and no normalised name of another census category.
4. Ambiguous strings are left out: if a reasonable person could mean another food of the table, or a clearly different food, by the string, it is not in the map. A missing alias
   costs nothing; a wrong one gives a food the density of another.
5. Plain adjective + row name combinations (colour, cooking state, size) are not added wholesale; one is added only where it is a fixed name of that same food (for example the
   colours of the bell pepper, the onion and the cabbage).

## How it was made and checked

1. 301 candidates were written from the 75 row names and general knowledge.
2. Each candidate was run through the frozen lookup (`resolve_trace` with the candidates as the alias map) on a table held in memory: the 55 rows of the version-2 table plus a
   placeholder row under the normalised key of each of the 20 census-only categories (name = the census name; no table file was written). 256 candidates resolved to their target
   by step (b); 45 were stopped by the guard; none collided with a row key, with a census category, or with another alias.
3. The 45 stopped by the guard are in `blocked_by_guard_v0.csv` with the two shipped kinds, and are not in the map. In 36 of them the shipped kind of the alias is `pile`, which is
   what strings such as `pbj` or `kumara` get; it looks like the kind of a string the shipped rule has no keyword for (not read from the code). The same default lets aliases of
   rows of kind `pile` pass the guard without it proving anything, so those aliases (edamame, lasagna, lobster, french fry, cereal bar, tortilla chip rows) were reviewed by hand.
4. The 256 were then read once more as a critic, alias by alias, asking which other food the string could name. 7 were removed: the reasons are in `removed_v0.csv`
   (stage `critic`). The same file lists 77 strings that were considered while writing and left out before they were ever listed (stage `excluded`), with the reason: they are the
   strings a later reader is most likely to add and should not (`hot dog` for the bare sausage, `bread`, `wings`, `yam`, `pizza slice`, `chips`, ...).
5. `pipeline/tests/test_par_kcal_vocab.py` repeats the checks against the frozen code (parse by `read_alias_pairs`, targets, uniqueness and collisions, every alias resolves to its
   target by step (b), the blocked list is exactly what the guard blocks, removed strings are not in the map, README counts) and pins the sha256 of `aliases_v0.csv`.

## Counts

- aliases: 249
- rows with at least one alias: 64
- removed in the critic pass: 7
- considered and excluded before listing: 77
- blocked by the guard: 45

Of the 249 aliases, 165 point to rows of the version-2 table (45 of its 55 rows) and 84 to census-only rows (19 of the 20). Relations: `kind-of` 190, `synonym` 24, `spelling` 16,
`regional` 11, `menu` 5, `abbrev` 3; filtering on the `relation` column drops a whole class of names at once. Rows without an alias (11): Apple, Bagel, Banana, Croissant, Fried
mushrooms, Mango, Peach, Strawberry (no real synonym, or doubt about the food's form); Cauliflower, Falafel, Sweet Potato (the only candidates were stopped by the guard).

## Files

- `aliases_v0.csv`: the map (sorted by row name, then alias; sha256 pinned in the test).
- `blocked_by_guard_v0.csv`: `alias,row_name,relation,kind_alias,kind_row,note`.
- `removed_v0.csv`: `alias,row_name,stage,reason` (stage `critic` or `excluded`).
- `README.md`: this file.
- `../../../pipeline/tests/test_par_kcal_vocab.py`: the tests.
