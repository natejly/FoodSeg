# SAM 3 LoRA benchmark: stock baseline on dev (2026-11-26)

Task 3 of the plan. Stock SAM 3, image mode, config `fsmn` of PREREG section 1/4 (generic "single food item" at 0.3, oracle names, `simplify_names=False`, `--merge none`, poses arkit, volume auto), 174 dev scenes, 552 scored GT items.
Code: `026f4de1` on `sam3-lora` rebased onto `nov-checkpoint` 38a3db94 (name-truncation fix present). Cluster: Bouchet, `$PROJ/sam3_lora/`, scratch `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora/stock/dev/{dump,runs,ov,out}`.

## Result

| | strict median APE (missed = 100 %) | old proportional metric | group-sum | % GT missed | merged GT share | dish-total median APE |
|---|---|---|---|---|---|---|
| this rerun (`stock`) | **31.3 [27.3, 36.1]** | 26.7 [23.6, 30.9] | 27.1 [24.0, 30.9] | 6.9 (5.3 blob) | 10.1 % | 16.4 [14.2, 18.7] |
| the 31.4 % run (`fsmn`, `results/samprompt/README.md`) | 31.4 | 27.7 | 27.7 | 6.9 | n/a | n/a |

CIs: scene-clustered bootstrap, 10,000 resamples, seed 0. **Reproduced: 31.3 vs 31.4.** Paired per GT item against the old `fsmn` run (same 552 items, 174 scenes; `baseline/paired_old_fsmn_vs_new_stock.md`): strict **-0.1 [-0.4, +0.8]**, group-sum +0.2 [-0.3, +0.8], % missed 6.9 vs 6.9. So the name-truncation fix, the new dump (names now whole: "mac and cheese" no longer "and cheese") and the GPU generation (RTX PRO 6000 Blackwell now) move the strict median by 0.1 point, inside noise. The baseline for the decision is this rerun.
2D, same dump (`eval.samprompt_score`, 13,008 frame-item pairs): own 81.6 %, multi 11.5 %, missed 6.9 %, IoU 0.824, split 5.8 % (`baseline/s2d_stock.json`). Full report with all tables: `baseline/report_stock.md`; scorer output: `baseline/strict_stock.json`.

## Gates

- Image mode (Amendment 2): `pipeline/foodscan/main.py:36` `"seg_mode": "image"`, passed to `run_meal.run` at `main.py:256`; oracle branch `main.py:247` takes the `run_meal.py:114` default (image). PASSED.
- Provenance (Amendment 2), measured in the job environment (job 34840306, and at the start of dump job 34840312 task 0): weights sha256 `9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e` (3450062241 B), `sam3==0.1.4`, RECORD sha256 `60cf0976d5af3d470bcdc4a33152a66b10fe0f56966135daeb7b2ec3a7feb87d`, tree hash (140 files, from site-packages, `sha256sum` output lines hashed) `76b45139f0792ed6ee734ec813987c0e533241742bdb8066f18cc57de87bff9a`. All equal the registered values; the sbatch aborts otherwise. Raw: `baseline/provenance_*.txt`.
- Scorer guard: every run row carries `mask_source: "sam3"` (dump index -> result row) and `eval/sam3_lora/score.py` scores with `require_source=True`; `tests/test_sam3_lora_guard.py` (rows with `gt`/`oracle`/missing/other raise). The scored rows' `meta` (in `strict_stock.json`): 174 rows, `mask_source` sam3, commit `026f4de1`, tf32 true.

## Numerics (TF32, fp16)

The sam3 import enables TF32 (`sam3/model_builder.py:46-55`). Policy: TF32 ON for matmul and cuDNN, set explicitly after model build by `eval.sam3_lora.dump.set_numerics`, identical for both arms (production default). Also fp16 autocast and fp16 backbone (`segment.Sam3ImageBackend`), `matmul_precision` "high", torch 2.14.1+cu130. All recorded in each dump index and copied into each result row (`numerics`), together with `git_commit`, `arm`, `mask_source`, `weights_sha256`. (Note: the cluster torch is newer than at the 31.4 % run's time; no change observed beyond the 0.1 above.)

## Commands and jobs

Script `scripts/bouchet/sam3_lora_eval.sbatch` (`ARM=stock|lora SET=dev|v5 STAGE=prov|dump|run|score`; code rsynced to `$PROJ/sam3_lora/code` with a `COMMIT` file and `data/density`; `HF_HUB_OFFLINE=1`, `HF_HOME=$PROJ/checkpoints/hf_cache`).

| step | command | job | resources |
|---|---|---|---|
| provenance | `sbatch -p day --gpus=0 ... --export=ALL,ARM=stock,SET=dev,STAGE=prov` | 34840306 | CPU |
| SAM dump (174 scenes) | `sbatch --array=0-3 --export=ALL,ARM=stock,SET=dev,STAGE=dump` (only task 0 got a GPU, did all 174 scenes, 0 failures; tasks 1-3 cancelled while pending) | 34840312 (task 0 = 34840365) | gpu_rtx6000 (RTX PRO 6000 Blackwell), **35 min 49 s = 0.60 GPU-h** |
| run_meal replay, merge none | `sbatch -p day --gpus=0 ... --array=0-15 --export=ALL,ARM=stock,SET=dev,STAGE=run` | 34843424 FAILED (174 errors: `data/density/bulk_density.csv` not copied to the cluster code dir; outputs deleted); rerun **34844620** (174 ok, 0 errors) | CPU, 16 tasks |
| overlap + strict + 2D + report | `... STAGE=score` | 34845609 | CPU, 17 min |
| old-vs-new pairing | `eval.samprompt_strict_paired` on `fsmn_old,stock_new` | 34847106 | CPU |

Equivalent explicit commands inside the stages: `eval.sam3_lora.dump --arm stock` (= `eval.samlift_dump` machinery with key "food" := "single food item"), `eval.samlift_run --variant stock --kw '{"merge":"none"}'`, `eval.samlift_freed overlap`, `eval.sam3_lora.score`, `eval.samprompt_score`, `eval.samlift_report --strict --ov`.
**GPU-hours used for the baseline: 0.60** (budget 100; smoke tests excluded earlier). The LoRA arm will reuse the same script with `ARM=lora ADAPTER=...`.

## Caveats

- Dev numbers never decide (PREREG section 8). 97 % of dev items carry a name string that is in the training prompts (Amendment 3), and dev scenes share assets with train (Amendment 1).
- The benchmark baseline (`merge none`) is not the production main path (`main.py:38` uses `merge: "name"`, `--merge none` is dev opt-in per BEST_RESULTS). Decided by PREREG section 4; both arms use `none`.
- The GPU was an RTX PRO 6000 Blackwell here; the 31.4 % run was on a different node generation (not recorded). The 0.1 point shift above includes that.
- The commit in the rows (`026f4de1`) predates this document's commit only by documentation, the PREREG amendment and a comment in the sbatch; no executed code differs.

## Fix round 1 (2026-11-27): scorer assertions, re-scored

`eval.sam3_lora.score` now runs in benchmark mode (PREREG Amendment 5). Re-run on the existing stock dev outputs (CPU job 34848697, `STAGE=score`, no new dump): the new assertions pass (expected scenes 174 = loaded 174, 0 errored, overlap file for every scene, `n_gt_scored` 552 = strict rows 552, one commit / numerics / weights sha / pipeline version across all rows) and the number is unchanged: **strict 31.3 [27.3, 36.1]**. `strict_stock.json` now also records `bootstrap` {seed 0, n_boot 10000}, `errors`, `expected_scenes`, `n_gt_scored` and the per-arm provenance `meta`. Rows still carry `git_commit` `026f4de1` (the dump commit); the scorer ran at the fix commit.
