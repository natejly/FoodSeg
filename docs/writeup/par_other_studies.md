# Earlier studies: pose realism, the blind second scoring, the claims audit and the test triage

This file describes four studies that were made next to the two main tracks of the kit (density and calories: `docs/writeup/par_calories.md`; reconstruction: `docs/writeup/par_reconstruction.md`). Each study has the same form: question, design, result with intervals, evidence label, what it means and what limits it, sources. The claims ledger (`docs/writeup/par_claims_ledger.md`) has one row for each claim that a thesis could state from them (ids O01 and following), the glossary (`docs/writeup/par_glossary.md`) explains every name, and every internal label is given once in square brackets so that the files can be found.

**What the evidence is.** Everything is simulated: renders of scanned food meshes with a simulated LiDAR and simulated camera-pose drift. The only real data are two scans of one meal; the pose study takes the size of its pose error from statistics of those two scans (no real scan has known camera poses). A result is labelled **sealed test** (declared before the data were read, scored once), **development** (the plates had been looked at before; selection may have used them) or **exploratory** (made after a look, no rule declared before). Intervals are named with their kind where they appear. The plate-only rule of the project holds: every set below consists of plate scenes.

## 1. Pose realism: is a loss seen with complete coverage real, or an artefact of the pose-noise model?

### Question

The simulator that renders the scans also invents the camera-pose error: a random drift of each frame's position and angle. In earlier simulated studies a capture with complete coverage of the plate (64 frames) gave a higher volume error than the low-ring capture that ships (32 frames): the median error on 66 items was 19.7 [11.5, 31.7] for complete coverage and 11.3 [6.8, 16.2] for the low ring, a loss of 8.4 [0.7, 19.4] points. Was that loss a property of capturing, or a property of the simulator's pose-noise model? Two connected questions followed: how much of the simulated error at the standard and the low-ring captures is pose error, and, in a later size study, does the over-estimate of space carving on small items (and plane closing's advantage there) remain when poses are realistic or true?

### Design

- **Data.** The 21 older development plates (21 plate scenes, 66 scored items), each captured four ways: standard capture [T0, 24 frames], low-ring capture [T2, 32 frames], complete coverage [T6, 64 frames] and its 48-frame subset [T6s]; 84 scans in all. Simulated iPhone LiDAR model [`iphone_v2`], true masks, true names, learned volume correction switched off, the pipeline's own pose refinement on. The volume stage is run at shipped poses [rung B] with different pose files; depth, colour and masks are byte-identical to the source scan.
- **Pose conditions.** The simulator's own poses [C0], which must reproduce the published rows exactly (a gate); the true poses through the same path [G], the floor that no pose model can undercut inside this pipeline; the matched model [RF]: the rotation steps of the simulator's drift halved, translation steps kept, drift independent of the number of frames, and the whole pose set re-levelled by the true up direction; the same with drift growing with capture time [RT]; a dose-response between G and C0 [K25, K50]; replicates and two other rotation scales [RFk1, RFk2, RFlo, RFhi]; twins with the refinement switched off.
- **Where the size of the pose error came from.** Consistency statistics of the two real scans (the correction that a point-to-plane registration of each frame onto the others needs, the spread of the table normal, the gap between first and last frame). The error was inferred, never measured; the model is a hypothesis set from these statistics and was never tuned on an outcome.
- **Declared before any number existed.** The pre-declaration was committed on 2026-12-04 (commit `6bd8393d`); dated amendments were each written before the numbers they concern. The reading rule: Gap_A (the pose-attributable error inside the shipped path) is the median error under C0 minus the median error under G; an arm is resolvable only if Gap_A is at least 5.0 points and the upper end of its interval is below 0. Claim A (T0, T2) is graded MOST, PARTIAL, LITTLE or INCONCLUSIVE by the share of the arm's median error that the matched model removes; claim B (T6, T6s) by the share of Gap_A it removes; the loss of T6 against T2 is called GONE, PERSISTS or PARTLY.
- **Score and interval.** Absolute percentage error of the item's volume, median over matched items; scene-clustered percentile bootstrap, 95 %, 2000 resamples, seed 0; paired differences against C0 on the same items.
- **Gates.** Generator identity on 84 of 84 scans, C0 equal to the published rows to 1e-6 mL on every scene, the true-pose runs equal to the published true-pose rows, forced-carve twins equal to the untwinned runs, the dual-estimator job equal to the published rows: all passed. The jobs took 46.41 task-hours; one first submission stopped at the identity gate because 19 of the 21 standard-capture scans were not where the job looked, before any task started.

### Result

The four primary readings (label as printed; D_RF is the error removed by the matched model, in points):

| arm | claim | label | median error under C0 | Gap_A | resolvable | D_RF |
|---|---|---|---|---|---|---|
| standard capture [T0] | A | LITTLE | 13.6 [9.6, 19.2] | 3.3 [-0.1, 8.8] | no | 1.1 [-3.3, 6.5] |
| low-ring capture [T2] | A | INCONCLUSIVE | 11.3 [6.8, 16.2] | 3.7 [-1.2, 7.9] | no | 2.7 [-1.8, 7.9] |
| complete coverage, 48 frames [T6s] | B | MOST | 19.2 [11.7, 31.6] | 12.1 [4.4, 25.3] | yes | 12.3 [3.9, 25.3] |
| complete coverage, 64 frames [T6] | B | MOST | 19.7 [11.5, 31.7] | 12.4 [3.7, 24.4] | yes | 12.2 [2.6, 24.6] |

The loss of complete coverage against the low ring (L = median error at T6 minus median error at T2, 66 paired items):

| pose condition | T6 | T2 | L | status against the C0 loss |
|---|---|---|---|---|
| simulator's own poses [C0] | 19.7 [11.5, 31.7] | 11.3 [6.8, 16.2] | 8.4 [0.7, 19.4] | reference |
| true poses [G] | 7.3 [5.4, 9.8] | 7.7 [5.9, 10.1] | -0.3 [-2.2, 1.2] | GONE |
| matched model [RF] | 7.5 [4.8, 9.8] | 8.7 [5.6, 11.1] | -1.1 [-3.1, 1.4] | GONE |
| matched model, drift growing with time [RT] | 8.8 [7.2, 15.7] | 8.4 [5.8, 10.9] | 0.4 [-1.5, 7.3] | GONE |

Further readings as printed. No arm is non-monotone along the dose-response: for G, K25, K50 and C0 the median error is 7.3, 8.4, 11.0 and 19.7 at T6. With the refinement switched off the matched poses are worse than with it on (15.8 against 7.5 at T6, 66 items), and at C0 the refinement did not accept the simulator's poses in 52 % of the T6 scenes and 43 % of the T6s scenes, so every label is about the shipped pipeline with its refinement. A median error below 10.0 with its upper bound below 10.0 occurs only at T6s and T6 under true or matched poses (and one replicate), at no condition of T0 or T2. Against the real scans' statistics the matched poses move the rotation correction (T0 0.469 to 0.343 degrees, real 0.224) and the table-normal spread (1.94 to 1.28 degrees, real 0.789) towards the real values without reaching them, and do not reproduce the translation correction (2.74 mm against 3.41) or the first-versus-last gaps (6.63 mm and 0.685 degrees against 4.91 and 0.847); this was expected before the check and nothing was tuned after it.

### Size study (a supplement to the pose study)

The first sealed run's anatomy had found that space carving over-estimates small items (a signed error of about +32 % below 10 mL, about +4 % at 80 mL and above, under the simulator's poses), and a rule that chooses the estimator by item size was being considered. The supplement asks whether that over-estimate and the advantage of plane closing on small items remain under the matched model and under true poses. Data: the 285 plates of the first sealed set [CONFIRM-1; development data since it was scored], the 95 validation plates and the 21 older development plates, standard and low-ring captures; conditions RF and G; true masks; the unmodified-pose rows came from the main evaluation track's rows (aggregates only are committed). Reading words fixed before the rows existed: the over-estimate of carving PERSISTS if the lower end of the interval of the median signed error is above +10 %; the premise of a size rule (plane closing for small items) is called supported at a capture only if plane closing is resolvably better than forced carving in the bin below 10 mL. The supplement issues no label of the pose study's reading rule. Jobs: 28.70 task-hours.

Median signed error of forced carving (S, in percent) and the paired difference D (median over items of the error of plane closing minus the error of forced carving, in points; negative favours plane closing), recipe-v1 scenes of the first sealed set, low-ring capture; the intervals are scene-clustered, 95 %, 2000 resamples:

| conditions | true volume | items | S | over-estimate of carving | D | plane closing against carving |
|---|---|---|---|---|---|---|
| matched model [RF] | below 10 mL | 143 | 41.3 [32.0, 56.4] | PERSISTS | -1.0 [-3.3, 2.3] | NO RESOLVABLE DIFFERENCE |
| matched model [RF] | 10 to 20 mL | 188 | 27.4 [22.3, 31.1] | PERSISTS | -8.6 [-11.2, -6.8] | PLANE BETTER |
| true poses [G], bound | below 10 mL | 143 | 30.0 [19.7, 40.1] | PERSISTS | 0.6 [-1.8, 3.5] | NO RESOLVABLE DIFFERENCE |
| true poses [G], bound | 10 to 20 mL | 188 | 22.3 [18.6, 26.9] | PERSISTS | -7.0 [-10.2, -5.1] | PLANE BETTER |

At the standard capture the matched model gives S = 44.0 [34.9, 61.9] below 10 mL and 34.8 [31.3, 38.8] for 10 to 20 mL, and D = -7.7 [-10.8, -3.0] and -13.7 [-15.9, -11.3]; in the bin below 10 mL the two readings of D disagree (the difference of the two medians is -6.1 [-13.2, 6.0], no resolvable difference), so the premise is not called supported there either. The size-study readings of the premise: at the low-ring capture "not supported under matched poses" (D in the bin below 10 mL: no resolvable difference); at the standard capture "not supported under matched poses" (DISAGREE). An independent script recomputed the point estimates from the item tables: 112 cells compared for the first sealed set, 0 failures.

### Label

**Development.** The 21 plates had been used by earlier studies; the reading rule was declared before the numbers of this study existed, so the labels are declared readings on development data. The size study is a supplement on a set that had been scored and issues no label; nothing found there can be confirmed on those sets.

### What it means and what limits it

- In these simulated plate scenes the loss of complete coverage against the low ring is a property of the simulator's pose drift, not evidence that coverage hurts: it disappears under true poses (-0.3 [-2.2, 1.2]) and under the matched model (-1.1 [-3.1, 1.4]); under the variant with drift growing with time the interval still reaches 7.3 points, so a loss is not excluded there. It cannot be turned into scan guidance without real scans, because the real law of pose drift against capture duration is not measured (RF and RT bracket it and give the same label for T6 and T6s).
- At the standard and low-ring captures the pose effect cannot be separated from sensing noise at 21 scenes (Gap_A 3.3 [-0.1, 8.8] and 3.7 [-1.2, 7.9], both arms not resolvable); the study cannot say how much of their simulated error is pose error.
- The over-estimate of space carving on small items is not a pose effect: it persists under true poses (30.0 [19.7, 40.1] below 10 mL at the low-ring capture). The case for plane closing on the smallest items is not supported at either capture; for 10 to 20 mL plane closing is better at both (D -8.6 [-11.2, -6.8] under the matched model at the low ring).
- Limits. Simulated iPhone LiDAR depth, which is rougher than the real depth (flat-patch RMS 0.15 mm real against 0.62 and 0.29 mm for the simulator); true masks and names; 21 plates in the pose study; the shipped refinement absorbs part of the injected error (flag ABSORBED: the label answers "the shipped pipeline is insensitive to this pose model after its refinement", not "real poses would give the same volume"); the matched model is a hypothesis built from two real scans of one meal and reproduces their statistics only in part; the second sensor model [`lidar_v3b`], bowls, the live automatic order (where the refinement runs before any mask exists) and real scans were not tested. Under the second sensor model nearly all of the signed over-estimate is pose-driven (as stated in the pre-declaration), so the pose model could weigh more there.

## 2. The blind second scoring of the first sealed run

### Question

The scoring of the first sealed run was pre-registered in a long text (`docs/CONFIRM_PREREG.md`) and carried out by one scorer. Does that scorer contain an implementation error, or does it depend on a reading of the text that an independent reader would not share?

### Design

A second scorer (`pipeline/eval/par_blindscore.py`) was written from the registered text and from the column layout of the published rows only; it shares no code with the official scorer, whose code was never opened. It scored three row sets in turn, each time frozen by a commit before any official summary of that data was opened: the development rows (21 plates, 66 items; freeze `aa714ed8`), the validation rows (95 plates, 381 items; freeze `9805fb61`) and the sealed rows (285 plates, 1209 scored items; freeze `a6d4d3d2`, committed on 2026-12-04). Every leaf of the official summary (number, interval end, p-value, label, flag) is compared: EXACT if the difference is within 1e-9 of the number, MC (within bootstrap noise) if it lies within the spread of the same blind value over 21 bootstrap seeds, DIFFERENT otherwise. Every DIFFERENT is classified: (a) a bug of the blind code, (b) the text allows two readings, (c) no reading of the text gives the official number. Where the text is ambiguous the scorer carries a switch for each alternative reading (an ambiguity register, entries A01 to A28), and every switch was run on the same rows.

### Result

| rows compared | EXACT | MC | DIFFERENT | note |
|---|---|---|---|---|
| development rows (21 plates) | 939 | 0 | 0 | 939 of 939 after two post-freeze reading switches; the frozen code alone gave 925 exact and 1 different |
| validation rows (95 plates) | 1214 | 0 | 0 | 1185 numbers and 29 labels or flags; every leaf of the official summary compared |
| sealed rows, main summary (285 plates) | 1227 | 0 | 0 | 1198 numbers and 29 labels or flags; largest absolute difference 1.56e-17 |
| sealed rows, published tables of the sensor variants and of the subset study | 65 | not available | 2 | the two interval ends of one difference: the text fixes no draw order for two disjoint scene sets (class b) |
| sealed rows, subset of 22 scenes with 91 items (exploratory) | 1221 | not available | 6 | all in one arm, all one reading of the text (clusters of a found-only statistic); with that switch 1227 of 1227 |

On the main summary the labels of the registered hypotheses are the official ones (H1, H2, H3a, H4 and H5 supported, H3b no harm, no harm flag, ship decision FROZEN1). Because every interval end and p-value equals the official one, the official bootstrap draws the same resamples. The scorer itself was tested: 89 tests pass (84 + 5); 104 deliberate bugs were put into a copy one at a time and the tests killed 100, the 4 survivors being equivalent mutants; on the final scorer 107 mutants, 103 killed. Alternative readings: no switch changes a hypothesis label, a harm flag or the ship decision; the sealed rows decide the reading of the 90th percentile (the official one is the linear one, in all 9 arms) and, on the subset root, the cluster reading.

### Label

The numbers re-computed are those of the first sealed run, a **sealed test** (pre-registered, scored once); the second scoring adds no new test and does not change it. The development and validation rehearsals are **development** rows; the 22-scene subset is **exploratory**, as the official summary labels it.

### What it means and what limits it

An independent reader of the registered text reproduces every number, label and flag of the sealed scoring of the main summary; no bug of the official scorer was found, and every difference met on the way was either a reading of the text or a bug of the blind scorer's own switch code (one, fixed after the freeze with the frozen outputs kept). Limits. The scorer reads the published row files and trusts their per-scan totals and flags; it does not check the design of the pre-registration or the rows themselves. Not implemented or not tested: the verification of the seal hashes and of the scene-list hash, the trigger of the subset study, the identity of the sensor parameters of the variant roots, the official summaries of the two sensor variants and of the subset study leaf by leaf, and seeds other than 0. The rows of the masks-first sensitivity family were not published when it ran and were not scored.

## 3. The claims-against-evidence audit of closed studies

### Question

A thesis will quote earlier studies. Which of the statements in their documents are backed by committed files, which are stronger than the evidence, which were corrected or replaced later, and what do they say for plates alone?

### Design

For each of nine audits (covering 11 of the 60 studies of the study index) an auditor took the 12 to 15 most consequential claims of the documents (status line, headline results, recommendations and the numbers that carry them), traced every number to the committed file and key that holds it, recomputed only where needed (a plate-only value, or a number no committed summary holds), checked the scope (plates only; was anything selected on the set it is reported on; is the wording stronger than the interval allows; are denominator and error definition what the sentence implies) and the later fate of the claim, and gave exactly one verdict: HOLDS, HOLDS_PLATES_DIFFER (true on the mixed plate-and-bowl set, but the plate-only value differs materially), OVERSTATED, WRONG, WITHDRAWN, SUPERSEDED or UNTRACEABLE. No document was edited: every banner proposed is a proposal. The first sealed run was not audited ("sealed, not audited").

### Result

Counts as printed (claims per verdict):

| study (internal label) | audit status | claims | HOLDS | HOLDS_PLATES_DIFFER | OVERSTATED | WRONG | WITHDRAWN | SUPERSEDED | UNTRACEABLE |
|---|---|---|---|---|---|---|---|---|---|
| learned volume correction refit [corrfit] | null result | 23 | 7 | 5 | 4 | 1 | 1 | 5 | 0 |
| heatmap name assignment [heat] | adopted | 15 | 5 | 4 | 2 | 0 | 0 | 3 | 1 |
| LiDAR sensor model [lidarsim] | report-only | 44 | 18 | 7 | 12 | 4 | 0 | 3 | 0 |
| low-ring capture [lowring] | adopted | 15 | 10 | 1 | 4 | 0 | 0 | 0 | 0 |
| crop naming and 3D naming [naming] | adopted | 15 | 4 | 1 | 7 | 1 | 0 | 2 | 0 |
| pose and depth refinement [posefix] | null result | 15 | 7 | 2 | 2 | 1 | 0 | 3 | 0 |
| real-scan checks [realscans] | report-only | 15 | 7 | 3 | 2 | 3 | 0 | 0 | 0 |
| SAM prompting [samprompt2] | adopted | 15 | 4 | 3 | 3 | 1 | 0 | 2 | 2 |
| surface-bias error budget [surfbias] | report-only | 15 | 7 | 2 | 3 | 0 | 0 | 3 | 0 |
| total, 9 audits | | 172 | 69 | 28 | 39 | 11 | 1 | 21 | 3 |

Three examples as the audit prints them. The learned-correction refit's 9.7 % held-out headline is WITHDRAWN: it is a post hoc best-of-six value on 9 categories, and leave-one-category-out gives 14.2 against 15.3 for a global bias. The statement that the two real scans of the sensor model are two plate scans is WRONG: only one is a plate, the other is a paper towel at a larger camera height. The heatmap study's statement that the heatmap idea does not beat the baseline HOLDS_PLATES_DIFFER: it holds on plates, but the quoted paired differences lose their statistics there (test plates, +6.3 [-5.4, 29.9] and +14.2 [-5.4, 43.7]) because the mixed-set gaps were carried by bowls.

### Label

**Exploratory.** The audits are post hoc checks of results already reported, and their recomputed plate-only values are post hoc; the rules of the verdicts were fixed in the method file before the audits began. Nothing sealed was audited.

### What it means and what limits it

Of 172 audited claims, 69 hold as written; 28 are true on the mixed set but differ for plates; 39 are stronger than their evidence. For a thesis this means that a number of the audited studies must be quoted with the audit's plate-only value or banner, and the list of every claim that is not HOLDS, by document and line, is in `results/par_claims/SUMMARY.md`. Limits. The method asks for the 12 to 15 most consequential claims of a study (the audits of two studies hold 23 and 44), chosen by one auditor per study; 11 of the 60 studies of the index are audited; the later fate of a claim was read partly from the project's coordination log, which is not in the repository; the banners proposed were not placed in the documents when the summary was generated.

## 4. The test triage

### Question

Six tests of the repository fail and four test files cannot be collected. Does any of the ten cases touch code that the frozen run executes, and could any of them move a number of the sealed result?

### Design

Code state: the branch at commit `0ea45f16`; its pipeline differs from the sealed commit `c07844f3` by 16 added files and no modified or deleted one, and none of the nine test modules or the code they test changed. Four independent looks decided whether the code under test is used by the frozen run: the repository's knowledge graph (paths from the frozen run's entry point), an import closure of its five entry points (8 modules at import time, 82 counting every call-time import), a reading of the gates that switch the code on, and a dynamic probe that ran the frozen run's supplied-mask entry point on a synthetic scan with the loader of the learned checkpoint replaced by a function that raises. The nine modules were run in one process: 5 failed, 50 passed and 4 errors in 200.9 s. The sixth failing test, the density test, passes alone and fails only after a test that leaves a process-global matching level changed; it was found in a run of the 20 modules that precede it (3 failed, 121 passed, 2 skipped). The whole suite was not run, because one test opens a file of the sealed run.

### Result

| case | what fails | cause | code the frozen run executes | a frozen number can change |
|---|---|---|---|---|
| 1, 2 | two tests that load the learned correction's checkpoint | the checkpoint was written with numpy 2; the pinned environment has numpy 1.26.4; the tests lack a skip guard | no | no |
| 3 | density-table lookup test (a food name resolves to another row) | test bug: depends on a global matching level that an earlier test leaves set | yes | no |
| 4 | a golden hash of a rendered depth scan | the toolchain does not reproduce the stored hash, also not with the older code | no | no |
| 5, 6 | two pose-refinement anchoring tests | test bug: the assertion asks for a rotation below the resolution of its own measuring formula (1.7075472925031877e-06 degrees against a threshold of 1e-06) | yes (case 6: only an opt-in path) | no |
| 7, 8, 9 | three test files cannot be collected | the library torch is not installed | partly (case 7), no (cases 8 and 9) | no |
| 10 | one test file cannot be collected | the library trimesh is not installed (not torch, as an earlier note said) | no | no |

Three of the ten cases cover code that the frozen run executes (the density table and the pose refinement); in none of them is the product code defective. Side findings outside the ten: a report-only table of the sealed scorer can price its first real scan's reference kcal at another matching level than all others (the size of the effect was not quantified; it does not touch the plate scoring); the adopted correction checkpoint cannot be loaded in the pinned environment, and the frozen run is immune only because it switches the learned correction off; one test fails only in this checkout because the nutrition tables are absent.

### Label

Not a scoring result: an engineering check made by reading code and running probes. Nothing sealed was opened.

### What it means and what limits it

No failing or uncollectable test changes a frozen number: the three cases that touch frozen code are faults of the tests (an order dependence and a threshold below the formula's resolution), not of the pipeline. Limits. The whole suite was not run, so the failing set of the whole repository may differ from these ten; the versions in the cluster environment that ran the sealed run were not readable, so whether any of the ten passes there is not recorded; whether the toolchain or the processor is the cause of case 4 was not determined; cases 7 to 10 were run only in hybrid environments; the date of the first failure of case 3 before 2026-12-03 was not checked.

## Sources

- `docs/POSE_REALISTIC.md` (commit `bb01155a`)
- `results/par_posereal/summary.md` (commit `6dd5a709`)
- `results/par_posereal/jobs_gates.md` (commit `6dd5a709`)
- `results/par_posereal/match_check.md` (commit `6dd5a709`)
- `results/par_posereal/size/tables.md` (commit `fcd247d5`)
- `results/par_posereal/size/jobs.txt` (commit `fcd247d5`)
- `results/par_posereal/size/indep_check_final.txt` (commit `fcd247d5`)
- `docs/BLIND_SCORE.md` (commit `912a268a`)
- `results/par_blindscore/sealed/par_section.md` (commit `912a268a`)
- `results/par_blindscore/dev/compare.md` (commit `9c7af55c`)
- `results/par_blindscore/val/compare.md` (commit `9c7af55c`)
- `results/par_blindscore/sealed/compare.md` (commit `978f758d`)
- `results/par_claims/README.md` (commit `5aad7c01`)
- `results/par_claims/SUMMARY.md` (commit `d7470cd5`)
- `docs/INDEX.md` (commit `d7470cd5`)
- `docs/TEST_TRIAGE.md` (commit `cc448220`)
