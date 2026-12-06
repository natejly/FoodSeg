# The session-day commands of the run sheet, executed as printed (verification iii)

Block of `docs/REAL_SESSION_RUN.md` (the A9 passage, section 11) as it stands after the review, extracted from the document by script (`extract_chain.py`) and run by `bash` from the repo root, with `$S1` set to a SCRATCH copy of the rehearsal session folder (`/home/nate/data/foodseg_main/realsession/a9_chain_scratch/S1`: `items.csv`, `scans.csv`, `plate_floor.csv` of `session/` here, a `plates.csv` with P01 and P02, `scans` -> `/home/nate/Thesis/lidarsim_data/real2`, `out/fetch` = a copy of `results/realsession/a3_tv_rehearsal/fetch`); `data/real_session/` of the repo was not touched. The cluster is not used: the `ssh ... bouchet` of the block is replaced by a stub first on the PATH that runs the remote command locally in a copy of the saved-mask folders (`remote_session1/root/runs/<arm>/real/<scan>.masks`, copied from `/home/nate/data/foodseg_main/realsession/a9_rehearsal_inputs/`); the `tar -c -T -` and `tar -x -C` of the line are the real ones, so the list `masks-list` prints, the stream and the folder layout the next command expects are all exercised. Nothing else is substituted.

```
export PATH=/home/nate/venvs/foodseg-cls/bin:$PATH      # python3 below = the venv's python (it has open3d; the system python3 has none and `run` would write an error record for every run)
cd pipeline
A9="--fetch $S1/out/fetch --items $S1/items.csv --scans $S1/scans.csv --plates $S1/plates.csv --scans-root $S1/scans"      # plate_floor.csv is read from $S1 if it exists (or --plate-floor FILE)
python3 -m eval.realsession_support masks-list $A9 > $S1/out/a9_masks.txt          # the saved masks of the automatic run, one folder per scored scan, about 1 MB each
mkdir -p $S1/out/a9/inputs && ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet "cd /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realready/sessions/session1 && tar -c -T -" < $S1/out/a9_masks.txt | tar -x -C $S1/out/a9/inputs
python3 -m eval.realsession_support run   $A9 --masks-root $S1/out/a9/inputs/root --out $S1/out/a9 --workers 1      # 3 runs per scan (shifts 0, -1, +1) plus up to one per item with plate_floor.csv; resumable; to split the cells add --shard I --nshards N, to redo runs that ended in an error add --retry-errors
python3 -m eval.realsession_support table $A9 --out $S1/out/a9                                                                 # SUPPORT.md, support_items.csv, support.json, identity.csv, a9_measured_arms_*.csv
```

## First execution, the block as it stood before the review: two defects

* `run` could not be typed as printed: the line carried the editorial bracket `[--shard I --nshards N]` before its comment, bash passed it as arguments, and the command ended with `realsession_support.py run: error: argument --nshards: invalid int value: 'N]'`; the `table` after it then printed `A9: 4 scored rows, 0 computed; tables in /home/nate/data/foodseg_main/realsession/a9_chain_scratch/S1/out/a9` (every run missing: a status, not a crash).
* `python3` is the system python, which has no open3d (the block's prose said 'the python of a venv', the lines said `python3`): `run` would have written an error record for every run. The first line of the block now puts the venv's python first on the PATH and `run` stops at once with the reason when open3d is missing (`require_open3d`, a test).
Both are fixed in the document and the code (`docs/REAL_SESSION_RUN.md`, `realsession_support.py`); `masks-list` and the mask stream worked as printed from the start.

## Second execution, the block as it stands: every command works as printed

| line of the block | result |
|---|---|
| `export PATH=...venv/bin:$PATH` | `python3` = the venv's python |
| `cd pipeline`, `A9=...` | as printed |
| `masks-list $A9 > $S1/out/a9_masks.txt` | 2 lines: `root/runs/FROZEN1/real/20261017_212836_scan.masks`, `root/runs/SEG/real/20261017_213105_scan.masks` |
| `mkdir -p $S1/out/a9/inputs && ssh ... \| tar -x -C $S1/out/a9/inputs` | the two saved-mask folders extracted under `$S1/out/a9/inputs/root/runs/...` (what `--masks-root` names) |
| `run $A9 --masks-root ... --out $S1/out/a9 --workers 1` | a9 20261017_212836_scan FROZEN1 shift +0.000 ok identity ok; a9 20261017_212836_scan FROZEN1 shift -1.000 ok; a9 20261017_212836_scan FROZEN1 shift +1.000 ok; a9 20261017_213105_scan SEG shift +0.000 ok identity ok; a9 20261017_213105_scan SEG shift -5.000 ok; a9 20261017_213105_scan SEG shift -1.000 ok; a9 20261017_213105_scan SEG shift +1.000 ok; A9 run: 2 cells, 7 runs, 0 cell(s) with a failed identity gate or an error run |
| `table $A9 --out $S1/out/a9` | A9: 4 scored rows, 4 computed; tables in $SCR/S1/out/a9 |

Log lines of the run and table (`chain_v2.log`):

```
no line in plate_floor.csv for plate(s): P01 (their items get no (e) to (g))
2 cells of 2 in this shard, 1 worker(s)
a9 20261017_212836_scan FROZEN1 shift +0.000 ok identity ok
a9 20261017_212836_scan FROZEN1 shift -1.000 ok
a9 20261017_212836_scan FROZEN1 shift +1.000 ok
a9 20261017_213105_scan SEG shift +0.000 ok identity ok
a9 20261017_213105_scan SEG shift -5.000 ok
a9 20261017_213105_scan SEG shift -1.000 ok
a9 20261017_213105_scan SEG shift +1.000 ok
A9 run: 2 cells, 7 runs, 0 cell(s) with a failed identity gate or an error run
no line in plate_floor.csv for plate(s): P01 (their items get no (e) to (g))
A9: 4 scored rows, 4 computed; tables in $SCR/S1/out/a9
chain exit 0
```

Tables of the scratch chain against the committed tables of `results/realsession/a9_rehearsal/` (made by the same code from the committed run files; the `table` of the block has no `--reference density` and no `--label`, so only `support.json` differs, in those two fields): `support_items.csv` byte-identical; `identity.csv` byte-identical; `a9_measured_arms_items.csv` byte-identical; `a9_measured_arms_scans.csv` byte-identical. The run files of the scratch chain equal the committed ones in every number but `seconds` (`run_consistency.md`, 4b).

## The two situations of the optional file, with the printed lines

* **The owner skipped the optional box** (no `plate_floor.csv`; the runs of 0, -1, +1 exist): the `table` line alone prints `no $SCR/S1b/plate_floor.csv: (e) to (g) are not produced; (a) to (d) only` and `A9: 4 scored rows, 4 computed; tables in $SCR/S1b/out/a9`; 4 of 4 rows computed, (e) to (g) columns empty (all rows say 'not computed: no plate_floor.csv'), `SUPPORT.md` prints (a) to (d) and the expectation (iii).
* **`plate_floor.csv` written after the runs** (the same folder, the file `P02,0` put in place, the lines `run` and `table` of the block executed again): `run` made only the missing run of the measured shift and read the other six files (checked on the files: the six records are equal to those of the first chain, `s-5.000.json` is the only one made again, with `seconds` 127.5 against 131.3 and every other field equal): `a9 20261017_212836_scan FROZEN1 shift +0.000 ok identity ok`, `a9 20261017_212836_scan FROZEN1 shift -1.000 ok`, `a9 20261017_212836_scan FROZEN1 shift +1.000 ok`, `a9 20261017_213105_scan SEG shift +0.000 ok identity ok`, `a9 20261017_213105_scan SEG shift -5.000 ok`, `a9 20261017_213105_scan SEG shift -1.000 ok`, `a9 20261017_213105_scan SEG shift +1.000 ok`; `support_items.csv` byte-identical to the committed one; `identity.csv` byte-identical to the committed one; `a9_measured_arms_items.csv` byte-identical to the committed one; `a9_measured_arms_scans.csv` byte-identical to the committed one. That one run (the towel scan, 207 frames, forced-carve cell at shift -5.000) took 2:08.24 wall clock and a peak of 1.5 GiB resident (`/usr/bin/time -v`, `C_time.log`), alone on the machine apart from other agents' work.

Not exercised: the real `ssh` to the cluster (the control master is the owner's; not needed here), the saved masks of a real session (only the two rehearsal scans exist), a run on a CPU node. The doc says the session's cells are to be run on a CPU node in shards; the block above runs them on the machine it is typed on, and `--shard`/`--nshards` split the cells; a cluster wrapper for A9 does not exist.
