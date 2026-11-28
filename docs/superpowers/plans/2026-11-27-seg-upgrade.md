# Main-path segmentation upgrade: design and implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

Date 2026-11-27. Follows `results/sam3_lora/README.md` (the LoRA adapter failed its pre-registered v5 test and
was not adopted). Goal of this track: a segmentation change that is **confirmed on fresh held-out data and
adopted in the main path** (`foodscan.main`).

**Goal:** Pick a better segmentation configuration for the main path on dev, confirm it once on a fresh
held-out set (v6) under a rule written beforehand, and adopt it only if it passes.

**Architecture:** Three arms run through the existing dump → CPU replay → strict scorer harness
(`pipeline/eval/sam3_lora/`, `scripts/bouchet/sam3_lora_eval.sbatch`): C0 is the current main-path config,
C1 is the prompt config alone, CAND is the frozen best candidate. A new mask combiner lets the LoRA adapter
act only as a splitter on top of stock masks.

**Tech Stack:** Python 3.10, SAM 3 (sam3 0.1.4, image mode), frozen adapter R4, Slurm on Bouchet, the
synthetic scene generator (`pipeline/synth/`, `scripts/bouchet/synthv5_*`).

## Why (what the LoRA results showed)

- The main path uses the default prompts with `merge="name"`. The benchmark baseline used "single food item"
  + `--merge none` (fs+mn). On v5, stock fs+mn scored strict median APE 33.6 [27.8, 41.2] with 16.7% of items
  merged. An earlier v5 run with the default config scored about 80 [60, 98] with 33% merged
  (`results/BEST_RESULTS.md` §10). On dev the same comparison was 44.2 vs 31.4. Those runs were not paired
  and not on one commit, so the gap is a strong lead, not a confirmed result.
- The adapter halves merged and missed items on v5 but does not improve volume. Descriptively: 54 freed
  items only reach APE 64, 14 clean items become merged, and clean items are about 1 point worse. A hybrid
  that keeps stock masks where stock is fine removes the last two effects by construction.
- v5 is spent. A new claim needs new held-out scenes.

## Arms

- **C0 (current main path):** exactly the segmentation settings `foodscan.main.SETTINGS` sends today
  (default prompts, `merge="name"`, stock SAM 3, image mode).
- **C1:** stock SAM 3, "single food item" prompt + `--merge none` (the LoRA benchmark's stock arm).
- **Other dev candidates:** C2 = "single food item" + `merge="name"`, stock. C3 = C1 with adapter R4
  everywhere (the arm that failed v5; included for reference). C4 = hybrid: C1's stock masks, with adapter
  R4 used only to (a) replace a stock mask that the adapter resolves into two or more sizeable instances and
  (b) add adapter instances where stock has no mask. C4m = C4 with `merge="name"`.
- **CAND:** the one candidate frozen at the end of Task 1.

Oracle names throughout (naming is held fixed, as in the LoRA benchmark).

## Metrics (all per GT item unless noted; scene-clustered paired bootstrap, seed 0, 10000 resamples)

- **Own-item rate:** share of GT items matched alone to a kept item (not missed, not inside a merged blob),
  harness definition (1 − merged share − missed share).
- **Strict median APE** and the paired **difference of strict medians**: the scorer's
  `paired_strict_lora_minus_stock` statistic, unchanged.
- **Mean paired strict APE difference:** mean over GT items of (arm − reference) strict APE, each item's APE
  capped at 100 so one wild over-estimate cannot dominate. New; added to the scorer in Task 1.
- **Extra items per scene:** kept items not matched to any GT item (fragments, clutter), mean per scene.
  This matters for the demo: each extra item is a spurious row and spurious calories.
- **Dish-total APE** (median) and the 2D shares (own / multi / missed), reported.

## Decision rules

Dev is exploratory. v6 is confirmatory and is looked at once.

**Freeze rule (Task 1, dev only).** Among C1, C2, C3, C4, C4m: drop any candidate whose dev mean paired
strict APE vs C1 is worse than +1.0 point (point estimate) or whose extra items per scene exceed C0's by
more than 0.25. Of the rest, CAND is the one with the highest dev own-item rate; within 0.5 points, prefer
the one that needs no adapter, then the lower strict median. If CAND is C1, the v6 test has two arms.

**v6 rule (Task 3), fixed-sequence so no multiplicity correction is needed:**

- **Test A, C1 vs C0.** Pass iff all hold: (a) own-item rate difference (C1 − C0) has its 95% lower bound
  above 0; (b) difference of strict medians (C1 − C0) has its 95% upper bound below 0; (c) extra items per
  scene, C1 − C0 ≤ +0.25 (unrounded point estimates); (d) dish-total median APE, C1 ≤ C0 (point).
- **Test B, CAND vs C1** (only if Test A passes and CAND ≠ C1). Pass iff all hold: (a) own-item rate
  difference (CAND − C1) has its 95% lower bound above 0; (b) mean paired strict APE difference
  (CAND − C1) has its 95% upper bound below +2.0 points (non-inferiority); (c) extra items per scene,
  CAND − C1 ≤ +0.25; (d) dish-total median APE, CAND − C1 ≤ +1.0 point.
- **Adoption:** A and B pass → adopt CAND. Only A passes → adopt C1. A fails → the main path stays on C0.
  Any abort after a v6 score exists is final; a job that fails before any score is written may be rerun
  for infrastructure reasons only.

**Amendment 2026-11-27 (before any dev or v6 result).** Rulings recorded here; the text above stays as written
and these rulings supersede it where they differ.

- **Own-item rate** is `matched / n_gt` from the harness `gt_rows` (status "matched"). The wording
  "1 − merged share − missed share" is superseded: it double counts blob members.
- **Test A(d)** becomes: dish-total median APE, C1 − C0 ≤ +1.0 point (unrounded point estimates), the same
  tolerance Test B(d) has. A zero-tolerance point comparison could fail Test A on noise while every
  interval-based condition passes. The tolerance is set before any C0-vs-C1 result from this harness exists.
- **Both comparisons are always computed and reported** (C1 vs C0, and CAND vs C1 when CAND is not C1).
  Adoption follows the fixed sequence; if A fails, B's numbers are descriptive and cannot trigger adoption.
- **Ties:** every "≤ +x" condition passes at equality; every "CI bound above / below 0" condition fails when the
  bound equals 0.

## Global Constraints

- Cluster: `ssh -o BatchMode=yes -o ConnectTimeout=8 bouchet` only; work under `$PROJ/seg_upgrade/`
  (`PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`); reuse dumps and the frozen adapter under
  `$PROJ/sam3_lora/` read-only. Never `sync.sh`, never modify shared envs, only scancel your own jobs.
  Compute nodes are offline (`HF_HUB_OFFLINE=1`, `HF_HOME=$PROJ/checkpoints/hf_cache`).
- Frozen adapter: `$PROJ/sam3_lora/frozen/adapter_r4_4ep_step4500.pt`, sha256
  `aa54f267c0482b5acae3deb5fc7a08d90ae7de9751e518be288981ccca5abb3f`. No retraining in this track.
- GPU budget: the LoRA track used about 25.6 of 100 GPU-hours; this track may use up to 45 more. Past
  that, stop and report.
- All arms in one comparison share one deployed commit, numerics (TF32 on, fp16 inference) and weights;
  the scorer's coverage and provenance assertions stay on. v5 is never touched again.
- Write-ups under `results/seg_upgrade/`, indexed from `results/BEST_RESULTS.md`; pre-registration in
  `results/seg_upgrade/PREREG.md`, append-only after its first commit. Negative results are reported plainly.
- Repo: `/Users/natejly/Desktop/Thesis`, branch `nov-checkpoint`; commit there, never push. Tests from
  `pipeline/` with bare `python -m pytest`; cap threads (`OMP_NUM_THREADS=2`).
- Commit messages end with `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`.

## Review Focus

- **Arm C0 is not really the main path.** A test asserts the C0 replay config equals what
  `foodscan.main.SETTINGS` passes to `run_meal` for segmentation (Task 1).
- **The combiner over-splits a clean item into fragments.** Unit tests with a clean stock mask and two
  adapter fragments below the size floor: stock mask kept (Task 1).
- **Extra items hidden by the metric.** The extra-items count is tested on a fixture with one orphan kept
  item (Task 1).
- **v6 leaks training assets, or v6 is opened early.** Leakage check must pass before any dump; a freeze
  marker guards every v6 stage (Tasks 2 and 3).
- **Adopted setting differs from the tested arm.** A test asserts the adopted `SETTINGS` segmentation
  values equal the winning arm's replay config (Task 4).

---

### Task 1: Dev exploration, combiner, candidate freeze

**Files:**
- Modify: `pipeline/foodscan/segment.py` (add `combine_split`; `Sam3ImageBackend` gains `lora_mode`)
- Modify: `pipeline/eval/sam3_lora/score.py` (mean capped paired difference, extra items per scene, own-item rate; existing outputs unchanged)
- Create: `pipeline/eval/seg_upgrade/arms.py` (arm name → replay config), `pipeline/eval/seg_upgrade/compare.py`
- Create: `results/seg_upgrade/DEV.md`
- Test: `pipeline/tests/test_seg_upgrade.py`

**Interfaces:**
- Produces:
  - `segment.combine_split(stock: list[dict], lora: list[dict], *, min_frac: float, min_px: int, iou_same: float) -> list[dict]`:
    instances are the per-frame dicts the image backend already emits (mask, score, prompt). Pure function.
  - `Sam3ImageBackend(..., lora_ckpt=None, lora_mode="all")` with `lora_mode in {"all", "split"}`;
    `"split"` runs stock and adapter models and returns `combine_split` output. Default behaviour unchanged.
  - `arms.ARMS: dict[str, dict]` with keys `C0, C1, C2, C3, C4, C4m` → the replay/segmentation config.
  - `compare.py --ref ARM --arm ARM --list LIST --runs ROOT --out JSON` → JSON with
    `own_item_rate_diff`, `paired_median_diff`, `mean_capped_diff`, `extra_items_per_scene` (per arm and
    difference), `dish_total_median` (per arm), each difference as `[point, lo95, hi95]`.

- [ ] **Step 1: Failing tests.**

```python
def test_c0_matches_main_settings()        # arms.ARMS["C0"] seg fields == those foodscan.main passes to run_meal
def test_combine_keeps_clean_stock_mask()  # one stock mask, two adapter fragments each < min_frac of it -> output == stock mask
def test_combine_splits_multi_item_mask()  # one stock mask covering two adapter instances each >= min_frac -> two instances, stock one gone
def test_combine_adds_missed_instance()    # adapter instance with no stock overlap -> added
def test_combine_no_duplicates()           # adapter instance IoU >= iou_same with a stock mask -> stock kept, adapter dropped
def test_lora_mode_all_unchanged()         # lora_mode="all" path identical to before (mock)
def test_extra_items_counts_orphans()      # fixture scene with one unmatched kept item -> extra_items_per_scene == 1.0
def test_mean_capped_diff_caps_at_100()    # item APE 250 vs 20 -> contributes 100 - 20
def test_existing_strict_outputs_unchanged()  # score.py JSON for an existing fixture keeps its old keys/values
```

- [ ] **Step 2: Run, verify they fail. Implement. Verify they pass** (`python -m pytest -q tests/test_seg_upgrade.py tests/test_sam3_lora_*.py`).
- [ ] **Step 3: Dev runs.** Reuse the existing dev dumps where the config allows a CPU-only replay (stock
  fs prompts, adapter R4). Dump again only what is missing (the default-prompt set for C0; one stock dump
  at the new commit if the scorer's same-commit assertion needs it). Replay all six arms on the 174 dev
  scenes. Record GPU-hours.
- [ ] **Step 4: Tune `min_frac`, `min_px`, `iou_same` on dev only** (small grid, at most 12 combinations,
  listed in DEV.md before running). Pick by dev own-item rate subject to the freeze rule's two guards.
- [ ] **Step 5: Ceiling diagnostic (descriptive).** For the items the adapter frees, report strict APE
  under GT masks if a GT-mask replay exists for dev, to say whether those items are limited by masks or by
  geometry.
- [ ] **Step 6: Apply the freeze rule, write `results/seg_upgrade/DEV.md`** (table of all arms with the
  metrics above and paired differences vs C0 and vs C1, the tuned combiner parameters, CAND, and the
  statement that dev is exploratory). Commit.

### Task 2: Fresh held-out set v6

**Files:**
- Create: `scripts/bouchet/synthv6_heldout_submit.sh` (from the v5 script), `results/seg_upgrade/V6.md`,
  `results/seg_upgrade/splits/v6.txt`
- Modify: `pipeline/eval/sam3_lora/split_check.py` and `pipeline/eval/samlift_report.py` only as needed to
  register the `v6h` set as reserved

- [ ] **Step 1: Size it.** From the dev paired SEs in DEV.md, choose N scenes (minimum 150, maximum 300)
  so Test A's and Test B's interval half-widths are no larger than half the dev effects; record the
  calculation in V6.md.
- [ ] **Step 2: Generate** with the v5 recipe and new seeds, from the asset pool held out of training.
  Scenes are new; state plainly in V6.md which meshes, generators and templates v6 shares with v5.
- [ ] **Step 3: Leakage check.** v6 vs train + val + dev: zero mesh, generator and template overlap, or
  stop. Add `v6h` to `RESERVED` with the same freeze-marker guard as v5 (test: scoring v6 without a marker
  raises).
- [ ] **Step 4: Commit** the list, V6.md and the guard. No dump, no score.

### Task 3: Pre-registration and the single v6 run

**Files:**
- Create: `results/seg_upgrade/PREREG.md`, `results/seg_upgrade/README.md`, `results/seg_upgrade/v6/`

- [ ] **Step 1: Write and commit `PREREG.md`** before any v6 dump: arms with their exact configs and the
  frozen combiner parameters, metrics with exact output files and fields, the v6 rule above verbatim, the
  abort policy, the power statement, and the disclosures (hypotheses came from v5 and dev; v6 shares
  assets with v5; fs+mn was first chosen on a dev subset).
- [ ] **Step 2: Deploy the committed tree** to a fresh code dir, write the freeze marker (commit, adapter
  sha), run C0, C1 and CAND on v6 once.
- [ ] **Step 3: Read off Tests A and B mechanically**, record the verdict, then run descriptive failure
  analysis.
- [ ] **Step 4: Write `README.md`** (question, arms, dev exploratory table, v6 confirmatory tables, verdict
  quoted against the rule, caveats: synthetic only, oracle names, asset sharing with v5), append the run
  record to PREREG, index from `BEST_RESULTS.md`. Commit.

### Task 4: Adopt and verify (only what the v6 rule allows)

**Files:**
- Modify: `pipeline/foodscan/main.py` (`SETTINGS` segmentation values, each with a pointer to
  `results/seg_upgrade/README.md`), `scripts/bouchet/main.sbatch` (adapter path only if CAND needs it)
- Modify: `docs/demo_runbook.md`, `results/main_path/README.md`, `results/BEST_RESULTS.md`
- Test: `pipeline/tests/test_main_path.py`

- [ ] **Step 1: Failing test** `test_settings_match_adopted_arm`: `SETTINGS` segmentation values equal
  `arms.ARMS[<adopted>]`. Update `test_settings_match_best_results` to the new documented table.
- [ ] **Step 2: Change `SETTINGS`, run the main-path and server tests.**
- [ ] **Step 3: Redeploy** (`deploy_demo_app.sh`) and rerun both real scans through `main.sbatch`. Report
  item count, names, kcal and warnings next to the previous main-path results; an extra spurious item or a
  failed run blocks adoption and is reported.
- [ ] **Step 4: Update docs, commit.** If the rule adopted nothing, write that up instead and leave
  `SETTINGS` alone.
