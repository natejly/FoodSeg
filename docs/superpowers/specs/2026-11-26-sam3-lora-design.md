# SAM 3 LoRA fine-tune on FoodScan data, with a pre-registered benchmark

Date 2026-11-26. Status: draft for approval. Related: `2026-11-26-demo-app-design.md` (the main path
adopts the adapter only if it wins here).

## Intent

Segmentation is now the largest error on plated meals. Best dev strict per-item volume APE is 31.4%
("single food item" prompt + `--merge none`). v5 held-out with SAM 3 masks is 80% strict, and 33% of
ground-truth items sit inside merged blobs. The main failure is SAM 3 putting two adjacent, differently
named foods in one mask (166 of 552 dev items). Name prompts also miss often (0.60 item hit rate).

Goal: fine-tune SAM 3 with LoRA on our labelled data, measure the change honestly against a baseline
fixed in advance, and adopt the adapter in the main path only if it clearly helps. A null or negative
result is a valid outcome and gets written up the same way.


**Correction (2026-11-27).** The "166 of 552 dev items" merged figure comes from the prompting study's `default` config (generic prompt "food", simplified names): `results/samprompt/README.md:4`, `results/samprompt/tables/lost_default/lost_taxonomy.md:45` (stacked / touching row; 166 sits in the column "lost but matched alone in GT-mask run", I could not confirm the exact definition behind it as a merged count). The benchmark baseline (fs+mn, generic "single food item", full names, merge none) has 56 merged GT items of 552 (10.1 %) under the harness definition. The "33 % of ground-truth items in merged blobs" on v5 is also from the default config. The original sentence above is left unchanged.

## Goals

1. A LoRA adapter for SAM 3's image model, trained on instance-labelled synthetic scenes.
2. A benchmark pre-registered before any training: eval sets, baseline, metrics and the decision rule,
   committed in `results/sam3_lora/PREREG.md`.
3. A write-up in `results/sam3_lora/README.md`, indexed from `results/BEST_RESULTS.md`: data, commands,
   job IDs, tables with bootstrap CIs, failure analysis, negative results.
4. If adopted: the adapter is a setting of the main path (`foodscan.main`), and the main-path checks
   rerun.

## Non-goals

- Full fine-tuning of SAM 3. That's an option only if LoRA is clearly limited by capacity, and it would
  need a new decision.
- Training the VLM namer or changing naming. Prompts stay fixed during the benchmark.
- Fine-tuning SAM 3's video tracker, unless the main path uses video mode (see Open checks).
- Any accuracy claim on real food beyond what the tiny real set supports.

## Anti-goals

- Leakage: any mesh asset, procedural generator or scene that is in training also appears in an eval set.
- Changing the eval set, metric or baseline after seeing results, or picking the best checkpoint on the
  test set.
- A "win" that comes only from a weaker baseline. The baseline is the best existing config, not the
  default.

## Data

- **Train:** the synthetic training scenes (about 820 scenes, 24-view orbits, about 20k frames, per-frame
  instance masks in `gt/masks/`, item names in `gt.json`) plus NV-3D train (240 scenes). Splits are by
  `asset_id` and generator. `v5_split check` must pass against every eval set before training starts.
- **Validation (checkpoint selection, early stopping):** the existing train-side validation folds. Never
  the dev or test sets below.
- **Prompts at training time:** the main path's actual prompts. The generic concept ("single food item"
  and "food") targets every food instance. Each item's name targets that item's mask, using the names in
  `gt.json`. Plate, bowl, cutlery and table are hard negatives for the food prompts. Do not train on the
  exact name strings used in eval scenes, beyond what the shared vocabulary makes unavoidable. Report the
  overlap.
- **FoodSeg103:** not used in v1. Its per-class masks would teach merging adjacent same-class items.
- **Real frames:** not used for training (too few). Report-only, see Evaluation.

## Training

- Tooling, decided by a smoke test before any real run:
  1. The official `facebookresearch/sam3` training code (`sam3/train/train.py`, Hydra configs) with
     segmentation enabled.
  2. If the official code can't train the mask head or can't do LoRA cheaply, use the community
     `Sompote/sam3_lora` (COCO RLE labels, frozen text encoder, optional mask-decoder adaptation).
- Smoke test (required, written up): one batch, confirm the mask-loss gradient reaches the adapted
  layers, loss decreases over about 50 steps on a tiny subset, and the adapter loads into the same
  `build_sam3_image_model` path `segment.py` uses.
- What's trained: LoRA on the image encoder and mask decoder attention. Text encoder frozen. Rank, LR and
  epochs are the builder's call, tuned only on the validation folds.
- Compute: Bouchet, `gpu_h100` or `gpu_rtx6000` (`gpu_devel` for smoke tests). Work in a dedicated copy
  dir (e.g. `$PROJ/sam3_lora/`), never `sync.sh`. Weights and checkpoints go under `$PROJ` (scratch purges
  after 30 days). Cap CPU threads.

## Evaluation (pre-registered)

- **Baseline:** stock SAM 3 with the best existing config ("single food item" + `--merge none`, the same
  thresholds), run through the same harness in the same job script as the LoRA arm.
- **Dev set (development, may be looked at many times):** the 174-scene dev list (552 items).
- **Test set (looked at once, after the config is frozen):** v5 held-out (150 scenes, 509 items, zero
  mesh/generator/template overlap with train). v5 already has baseline numbers reported. It is used once
  for the LoRA arm. The v4 test/novel sets are not used (not pristine).
- **Metrics:**
  - Primary: strict per-item volume median APE (`results/error_budget/HONEST_METRIC.md`), oracle names
    held fixed.
  - Secondary, 2D (`pipeline/eval/samprompt_score.py`): own-mask share, multi-item (merge) share, missed
    share, mask IoU.
  - Also: dish-total APE.
  - All with scene-level bootstrap 95% CIs on the LoRA − baseline paired difference.
- **Decision rule:** adopt if, on v5, the paired strict-APE difference is below 0 with the 95% CI
  excluding 0, and the merge share does not rise. Otherwise do not adopt, and write up why.
- **Real-food check (report only):** hand-label item masks on keyframes of the real scans with
  `pipeline/tools/label_items.py` (the user clicks, about 5–10 min per scan), then report 2D IoU and
  merge counts for both arms. No decision rests on it.
- **End to end (report only):** if adopted, rerun the main path with VLM names on the real scans and on
  the user's weighed-food scans from the app design's mode check.

## Open checks for the builder (answer in the write-up, don't guess)

- Does the main path segment in image mode or video mode? If video, either confirm the adapter applies to
  the video predictor's detector, or report that it doesn't.
- The `segment.py:92` name-truncation bug ("mac and cheese" becomes "and cheese") affects both arms
  equally, but it should be fixed before the baseline run, with the fix noted in PREREG.

## Order

1. Write and commit `PREREG.md`. Run the leakage check.
2. Tooling smoke test.
3. Baseline rerun on dev.
4. Training plus dev iterations.
5. Freeze, then one v5 run.
6. Real-food report, write-up.
7. Adopt or not.

This track is independent of the app track until step 7.

## Calls made after the builder check (Claude's calls, user may override)

- **Disjointness.** The dev list (`lists/dev.txt`) draws from train-side sets. So the LoRA training set is
  the train-side scenes minus the dev scenes minus the validation folds. A check script (extending
  `v5_split check`) runs before training and enforces it: scene-disjoint train/val/dev, and
  asset-, generator- and template-disjoint between train (including NV-3D train) and v5. Dev shares assets
  with train, which is unavoidable. The script reports that overlap, and this is why the decision rests
  on v5 only.
- **Image vs video mode.** First establish which mode produced the 31.4% baseline and which mode the main
  path uses (`segment.py` defaults to video). Benchmark and adopt in that same mode. If it is video, the
  adapter must be wired into the video predictor's detector, and the smoke test must prove it loads there.
  An image-only result does not count.
- **Checkpoint.** The adapter targets exactly the checkpoint and builder `segment.py` loads on Bouchet
  (SAM 3 or SAM 3.1 multiplex, whichever is used). The smoke test loads it through that path.
- **Prompts.** Train on what the main path sends: the generic prompt plus item names passed through the same
  `simplify_names` code, with the same 12-prompt cap. Container and clutter prompts (plate, bowl,
  cutlery) are trained as their own positive concepts. They are negatives only for the food prompts. The
  decision is scored with the full main-path prompt set (generic + oracle names), the same as the
  baseline. Fix `segment.py:92` first.
- **Code snapshot.** The benchmark runs on the merged branch from the app track's step 1. LoRA steps 1–2
  (PREREG, leakage check, smoke test) can start now. Step 3 (baseline rerun) waits for the merge. Every
  result row records the git commit and `mask_source`, and the scorer refuses rows whose `mask_source`
  is not `sam3` / `sam3_lora`. This guards against the earlier GT-mask mix-up.
- **Power.** PREREG includes a power estimate from the dev paired-difference variance. A null on v5 is an
  acceptable, reportable outcome. No new held-out set is generated.
- **Budget.** At most about 100 GPU-hours and 10 training runs in total, smoke tests excluded. Going past
  that comes back to the user.
- **Scoring pipeline, frame subset, real keyframes.** Builder's choice, declared in PREREG before the
  baseline run.

## Left to the builder

LoRA hyperparameters, data loader and format conversion, batch construction, which validation fold
metric drives early stopping (declared in PREREG), and job sizing.
