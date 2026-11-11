# SAM 3D shape prior fused with the carve: does it beat carve + frac?

Branch `resume-precrash`, 2026-11-11. All numbers are median APE (%) unless stated. Full tables: `tables_mf3d.md`, `tables_nv3d.md`, `tables_real.md`, `tables_synth.md`, per-item CSV `per_item_mf3d.csv`. Figures: `figs/`.

## Verdict

**(c), and the approach is bounded: SAM 3D is not accurate enough in the hidden region, and even a perfect prior (GT mesh) does not beat carve + frac.**

1. **The ceiling is not below the current default.** The oracle fusion (same fusion, GT mesh in the unobservable zone, shell model, no fitted constant) gets 3.47 on MF3D held-out vs 3.18 for carve+frac (CI of the difference [-0.83, +1.92]), and 3.92 on NV-3D vs 1.94 (CI [+1.33, +2.62], worse). It does beat carve + shell only (4.71, 5.69) and removes most of the same excess that frac removes, but it does not improve on frac. The remaining error after any hidden-region prior is the shell/boundary term and carve noise, not the hidden volume.
2. **SAM 3D fused** is 3.83 on MF3D held-out (+0.65 vs default, CI [-1.20, +3.41]), 6.50 on NV-3D (+4.56 [+3.43, +6.34], clearly worse), 8.71 -> 13.90 on 4 real item-scans (n too small), and on synth v3/v4 worse than the amodal-fill rung it was meant to replace (+8.8 [+0.8, +22.1] v3, +7.2 [+2.0, +11.8] v4). CI never excludes 0 in the favourable direction.
3. **(a) Direct volume after fixing registration:** still poor. After a visible-only similarity fit SAM 3D alone is 7.25 (held-out), 10.4 (NV-3D), vs 3.18 / 1.94. The old -13% bias was mostly a scale/registration artefact (see decomposition) but the residual spread (IQR about 16 points) is shape error.
4. The only place fusion looks good is flat items on MF3D (fused 2.73 vs default 4.66, n = 17, CI [-5.41, +4.19]) and a few categories (Breaded_Fish, Tuna_salad, Salmon_Grill); not significant, and not reproduced on NV-3D flat (7.21 vs 7.48, n = 6).

## What was built (all new files)

`pipeline/sam3d_fuse/`: `sdf.py` (SDF of filled meshes; `exact=True` for GT), `register.py` (robust similarity registration: observed-surface term, free-space term vs the carve survivors, support-plane hinge), `place.py`, `fuse.py` (carve grid, unobservable zone via `hull_excess.exposure`, fused occupancy, shell correction on the observed boundary only, harmonic no-prior closure), `hook.py` (runs `run_meal` unchanged and captures its carve), `analyze.py`, `stats.py`, `synth_gt.py`, tests in `tests/` (5 + 1 pass). Drivers: `pipeline/eval/s3dfuse_{run,real,report,fig,gtmesh,gtcheck,synth,synth_report,synth_check}.py`, `scripts/bouchet/s3dfuse_*`. foodscan, tests and `eval/sam3d_real` untouched (imported read-only).

Fusion: voxel of the carve survivors is kept if it is *exposed* (>= min_votes cameras have a survivor-free line of sight), otherwise kept iff its signed distance to the registered SAM 3D mesh is <= tol. Volume = voxels x vox^3 - shell offset x area of the observed carve boundary of the fused set. Fused set is a subset of the carve hull: it can only remove volume. Knobs: view rule (median / vote / best-by-registration-cost / top / oblique), tol, deep (trust carve deeper than d mm). **Frozen on the 62 MF3D dev watertight items only: rule best, tol 1 mm, deep none** (dev 5.14; the top-40 grid is in `tables_mf3d.md`; median, vote and oblique rules are within 0.1-0.3; single top-down view is worse, not in the top 40). For synth the ivr store has only median / vote and tol <= 2; frozen on v3 (median, tol 2, deep 12), applied once to v4.

Snapshot/pins: `$PROJ/resume_s3dfuse/code` = worktree HEAD 5923e655 + dirty diff (`snapshot_state.txt`); run_meal pinned `pose_refine=False, support_local=False, dish_surface=off, fuse_stride=2, fuse_min_conf=2`, carve stack defaults (all views, shell model, frac). My recomputed default reproduces the recorded numbers exactly (MF3D held-out 3.18 / +1.08 signed; check_default_ml == default_ml on every item; synth R2 reproduced to 0.0000 mL).

Baseline note: the final default (pose refine + support-local + dish surface on) is, per the coordinator, 3.37 (MF3D held-out) and 2.17 (NV-3D) on these clean sets, i.e. neutral; I did not re-measure it. My tables compare against the pinned carve stack (3.18 / 1.94). NV-3D n = 97 (the 99 set minus 2 keys without usable SAM rows; the same default on all 99 is 1.98).

## Task 1: bias decomposition (125 watertight MF3D objects; signed % of GT volume, median [IQR]; per object = median over its 8 views)

| placement | all 125 | rounded 32 | flat 39 | irregular 39 | pile 15 | held-out 63 |
|---|---|---|---|---|---|---|
| shipped fit (extent scale + ICP + clip; existing rows) | +2.0 [-9.2, +12.8] | +2.8 | -2.9 | +2.9 | +5.6 | +3.5 |
| raw SAM 3D pose scale | +13.1 [-7.5, +31.9] | +2.2 | +30.4 | +9.0 | +14.2 | +7.3 |
| shipped extent scale, no ICP | -10.9 [-19.8, +0.8] | -5.9 | -17.5 | -9.8 | -9.8 | -11.5 |
| **visible-only similarity fit** (scale free, plane constraint) | **-2.7 [-8.8, +7.0]** | -7.4 | +12.6 | -2.7 | -1.5 | -4.2 |
| visible fit + free-space term | -8.8 [-17.3, -2.8] | -9.6 | -1.3 | -10.8 | -13.4 | -10.8 |
| oracle similarity fit to GT surface | -0.7 [-5.6, +3.5] | -1.2 | +4.0 | -2.6 | -2.9 | -2.8 |

- **(a) scale:** raw pose scale is +4.4% (linear) too large vs the oracle scale, the shipped extent scale -3.7% too small (that is the -11% volume), visible-only fit -0.7% [-2.1, +2.1] (volume about -2%). Pose scale error is category dependent (flat +7.3%).
- **The old "-13%" (151 held-out objects incl. non-watertight vs sheet volume) does not appear on the watertight 125** (+2.0% shipped); the extent scaling alone is -10.9%, and part of the old figure is the non-watertight sheet-volume truth.
- **(b) pose:** visible-fit vs oracle pose: rotation 4.6 deg [2.1, 8.9], centroid 1.9 mm [1.1, 3.6].
- **(c) visible shape:** observed surface vs visible-fit mesh: median signed -0.01 mm, MAD 1.3 mm (fit is not the problem).
- **(d) hidden shape:** GT hidden samples to the mesh: +0.45 mm median [-0.7, +2.8] (vis fit), -0.17 mm at oracle fit; per-zone volume error at the oracle fit (mesh minus GT, % GT): exposed hull -4.3, unobservable hull -3.0, mesh beyond the carve hull +8.9 (the mesh boundary is 1-2 mm sloppy relative to a 2 mm voxel hull; the fusion cannot add that, it is cut by the hull). Unobservable share of the hull: 0.79 median.
- **(e) fill/voxelisation:** the corrected fill is within 0.1% at fine pitch for non-hollow meshes (FILL_FIX.md); here the SDF uses `fill_voxels` for SAM meshes, GT uses an exact fill (a first run used the same closing fill for GT and fattened thin meshes: 25 of 100 GT fills were 2-36% too large; those rows are superseded and the whole MF3D / NV-3D run was redone).
- **Free-space constraint costs volume:** it pins the mesh inside the carve hull, which is itself a fat hull with 1-2 mm shell uncertainty, so scale is shrunk -2.4% vs oracle (-8.8% volume). Visible-only registration is the better prior registration; the frozen fusion config still used the free-space fit (not re-run with the vis fit: the oracle ceiling makes it moot).

## Task 3: one-shot results (median APE; signed bias; mean; p90; < 5%; CI = paired bootstrap of the change in median APE, 10k, seed 0)

MF3D watertight held-out (n = 63):

| variant | med APE | signed | mean | p90 | <5% | vs default [CI] | vs shell-only [CI] |
|---|---|---|---|---|---|---|---|
| default carve+frac | 3.18 | +1.08 | 7.90 | 20.9 | 65 | - | -1.53 [-5.13, -0.36] |
| carve + shell only | 4.71 | +4.71 | 11.70 | 28.4 | 52 | +1.53 | - |
| **fused SAM 3D** | 3.83 | -0.88 | 9.36 | 19.3 | 54 | +0.65 [-1.20, +3.41] | -0.88 [-5.27, +1.71] |
| SAM 3D alone, registered | 8.52 | -8.38 | 14.01 | 26.2 | 29 | +5.34 [+2.09, +9.11] | |
| SAM 3D alone, visible-only fit | 7.25 | -5.14 | 12.78 | 28.5 | 35 | +4.07 [+1.04, +7.70] | |
| no-prior harmonic closure | 8.25 | +1.03 | 11.47 | 23.6 | 40 | +5.06 | |
| **oracle fusion (GT mesh)** | **3.47** | +3.47 | 5.64 | 12.0 | 59 | +0.28 [-0.83, +1.92] | -1.24 [-4.31, -0.78] |

Dev (62, tuned on): default 2.78, shell 6.61, fused 5.14, oracle 3.80. All 125: default 2.93, shell 6.00, fused 4.73 (+1.79 [+0.63, +3.85]), oracle 3.75.
MF3D non-watertight vs sheet volume (no oracle; never fitted by anything): held-out part n = 43: default 5.37, shell 9.82, fused 7.90 (+2.53 [-1.08, +6.33]); rest n = 122: 5.89 / 11.01 / 6.34; all 165: 5.70 / 10.89 / 7.13 (+1.43 [-0.33, +4.37]).
NV-3D clean (n = 97): default 1.94, shell 5.69, fused 6.50 (+4.56 [+3.43, +6.34]; signed -4.88), SAM alone 12.39 (visible-only 10.44), harmonic 4.99, oracle 3.92 (+1.98 [+1.33, +2.62] vs default). <5%: default 80, fused 34, oracle 66.
Per shape type (held-out MF3D): rounded default 2.22 / fused 1.96 / oracle 2.60; flat 4.66 / 2.73 / 6.88; irregular 4.60 / 5.45 / 2.37; pile 12.12 / 12.73 / 8.41 (n = 15/17/22/9). Per category rows: `tables_mf3d.md`.

**Hidden-region error (how much of the hull excess does SAM 3D remove?)** MF3D held-out: shell-only excess +4.7% median; the oracle fusion removes 1.67% of GT volume (39% of the excess on items with excess > 1%), the SAM 3D fusion removes 9.99% (106% of the excess): it over-removes. Fused minus oracle = -5.4% [-9.7, -1.1] median, |.| 5.6%; Pearson r between volume removed by SAM and by the oracle 0.39 (0.52 on all 125). So SAM 3D's hidden shape is biased small and noisy by a few mm: the mesh boundary after registration is 1-2 mm inside the true surface in the hidden region, which at a 2 mm voxel hull equals several percent of volume.

Real scans (4 item-scans, own pipeline run with refine + support-local; truth = mass/density): default 8.71 (kiwi 212836 +34%, sweet potato 212836 +15%, 213105: +2%, +2%), shell 12.38, fused (best view) 13.90 (signed: kiwi 212836 +17%, sweet potato 212836 -2%, kiwi 213105 -10%, sweet potato 213105 -18%), SAM alone 16.9. The 4.0% real default of REAL_AND_DEFAULTS is not reproduced here (support-local apparently fell back on the 212836 scan; the +34% equals its "refined, no support-local" row), n = 4 and truth is not a measured volume, so no claim either way.

Synthetic plated scenes (harness, GT masks/dish; sam3d_fuse replaces the amodal-fill rung R3; R2 and R3 reproduced from stored rows, carve recomputation matches ship_model_ml to 0.0000%): v3 val+test n = 142 (135 with a fused value, 7 fallback to R2: gate off 6, no mesh 1): R2 21.1, R3 20.0, fused 28.8 (signed -18.7), R4 18.1, R4' 28.8; fused vs R3 +8.8 [+0.8, +22.1]. **v4 one-shot** n = 175 (166 with value, 9 gate off): R2 25.0, R3 24.6, fused 31.9 (signed -22.5), R4 23.9, R4' 31.7; fused vs R3 +7.2 [+2.0, +11.8], vs R2 +6.8 [+0.4, +10.2]. Stacked v4 items (98): R3 27.2, fused 40.3 (+13.2 [+5.6, +22.6]); isolated (77): 21.2 -> 18.8 (-2.4 [-10.2, +8.2]); buried (39) +22.0 [+9.6, +34.1]. Oracle fusion on synth is itself worse than shell-only (total error -16.4% vs -8.7% on v4, 64 items; GT-mesh oracle only where watertight, i.e. 65 / 64 items), because the carve hull on stacked items is already too small. Prior SAM-stacked (v3 gain did not replicate on v4) is consistent with this.
Missing meshes: v4 8 items had none; the 12 items were rerun after generating relaxed-view SAM 3D (GPU job on H200), v4 now has 166 fused values; v3 `s000250__i3` has no qualifying frame, and the v3 extra generation for `s000287__i1/i2` was not run (2 items fall back to R2: not material).

### Registrations pinned at the 0.60 scale lower bound (review of the synth driver)
I read `s3dfuse_synth.py` and `synth_gt.py`; the carve rebuild is the harness code (verified: R2 identical to stored on 142/175 items, max diff 0.0000), pose transplant and dish-lowered plane are as in the harness. Finding: **the bound is not wrong and the observed surface is not too partial; the free-space term is the cause.** Views pinned (s_full < 0.605): v3 74/1594 (stacked 8.5% of views, isolated 0.6%), v4 59/958 (stacked 10.4%, isolated 1.1%); with the visible-only fit (no free-space term) only 4 and 2 views pin (0.4%). On stacked items the carve candidate region is only the visible footprint columns, so a (correct, amodal) SAM mesh extends outside the survivors and the term shrinks it to the bound. At item level (>= 50% views pinned): v3 7 items (median stack fraction 0.72), v4 12 items (0.90). With those items separated: v3 unpinned n = 116 R2 17.4 / R3 11.8 / fused 23.4; v4 unpinned n = 143: 20.8 / 20.2 / 27.9; pinned: v3 72.1 / 51.9 / 79.6, v4 66.1 / 39.9 / 67.1 (all non-leaf with GT). Fused is worse than R3 in both groups, so pinning does not explain the loss. MF3D pins 0.13% of views. Fix for any future use: drop the free-space term for items whose hull is footprint-limited, or register on the visible fit.

## Figures (held-out MF3D: 3 best and 3 worst fused, GT = green, registered SAM = red, fused = blue; grey exposed hull, amber unobservable zone)
`figs/Papaya__new_pappaya_1.png`, `figs/Salmon_Grill__new_salmon_1.png`, `figs/Bagel__bagel_2.png` (best: fused 0.2 / 0.2 / 0.4% error); `figs/Coleslaw__new_coleslaw_2.png`, `figs/Brownies__brownies_2.png`, `figs/Bagel__bagel_3.png` (worst: 56 / 57 / 66%; the worst remove real volume, e.g. bagel_3 default 0.4% -> fused 66%; cause not inspected in detail, probably the SAM mesh being much smaller than the item for those views: UNVERIFIED; figures themselves were generated but not visually reviewed by me).

## Task 4: cost
Per view (MF3D, 8 views per item): SAM 3D inference 4.9 s median on H200/H100 (p90 5.2 s; load about 1 min per process; 18 GB VRAM, Hopper only: `envs/sam3d`, B200 / Blackwell fails); SDF fill 4.1 s (p90 7.5), registration + fused volumes for all 36 (tol x deep x rule) combos 1.8 s (p90 4.2): 8.7 s CPU median per view. Per item: 8 views = about 40 s GPU + about 70 s CPU on 2 cores, plus the carve run (7 s); one view fused would be about 5 s GPU + 9 s CPU. Whole benchmark sets: MF3D 290 items about 25 min on 40 x 2 CPUs. Phone: SAM 3D would need to run on a server (large model, Hopper-class GPU, no on-device path); registration/fusion are small numpy/scipy (could be 1-2 s per view with a single fill resolution), but since the oracle shows no gain over frac the cost buys nothing.

## SAM 3D training data
Not stated in the repo README (`src/sam-3d-objects`); I found no evidence that MF3D or NV-3D are in it, but cannot exclude food-like objects in its synthetic asset pools (UNVERIFIED). A leak would flatter SAM 3D, and it does not win anyway.

## Not done / caveats
- Registration for the frozen fusion used the free-space term; the visible-only fit would give a larger prior (likely closer to the oracle) but is bounded by the oracle result. Not re-run.
- Real-scan default not reproducing 4.0%; n = 4.
- v3 extra SAM views (2 items) not generated; v3 train SAM views not used for tuning (synth knobs tuned on v3 val+test sweep, so v3 is in-sample for them, v4 one-shot).
- Synth tol grid only 0-2 mm (ivr limited); MF3D grid up to 4 mm.
- `deep` knob had almost no effect.
- Jobs: MF3D 32968650, NV-3D 32968652, real 32968809, report 32972868 / 32974855, figures 32973306, synth v3/v4 arrays 32969085 / 32969106 (+ rerun 32973264), SAM 3D extra v4 32969359, GT meshes 32965668.
