# Pre-registration: GPT zero-shot split of a touching group's volume (written and committed before any paid call)

Question: can a frontier VLM (OpenAI `gpt-6.2-sol`, zero-shot, no fine-tuning) split a touching group's measured volume among its items better than the current geometric split? This targets the largest remaining plated-volume term (`results/plated_volume/LADDER.md`: GT partition of the group total, 16.3 -> 10.3 % on the all-oracle point; SAM 3D allocation failed, `results/sam3d_plated/RESULTS.md`, share error about 9 pp).

## Data
* The 174 dev scenes of `results/sam3_lora/splits/dev.txt` (synthetic only). v5, v6, v7, `server/data` untouched.
* Baseline runs = ladder rung **B** (shipped `run_meal` defaults, ARKit poses, `volume=auto`, oracle names, merge none): GT-mask arm and C1 SAM-mask arm (`$PROJ/resume_ladder/out/main/{gt,sam}/B`, replayed exactly as in LADDER.md). **G0 = B**. The learned-correction stack is NOT in G0 (it re-fits item volumes after the split; combining is a follow-up).
* TUNE / TEST: reuse `results/plated_volume/stack/split.json` (scene lists), restricted to the dev scenes: 97 TUNE scenes, 77 TEST scenes. Select on TUNE, TEST scored once.
* Groups: the ladder's GT groups (`plated_ladder_gt.py`, items whose GT surfaces lie within 4 mm), scored GT members, groups with >= 2 scored members: 139 groups (74 TUNE, 65 TEST). Singletons are unchanged in every arm.

## What is sent to OpenAI
Only synthetic dev-scene RGB frames: for each group, views 0, 8, 16 of the 24-frame orbit (fixed, not chosen by visibility), downscaled to 1024 px wide, with the group's items tinted/outlined and labelled by their GT instance id, plus a text list `id k: <oracle name>`. No volumes, no other metadata, no container type. One call per GT group (not per arm): the C1 SAM arm reuses the same shares (below). The key is read from the git-ignored `.env` and never printed. Model `gpt-6.2-sol` only (never any "astra" or "-healthcare" model), Responses API, strict JSON-schema structured output, reasoning effort `medium`, `detail: high`, Batch API for the full run (synchronous only for the 3-scene cost check).

Output schema per group: `shares` (one fraction per item id), `confidence` (0-1), `relation` (on_top | beside | mixed), `question` (at most one clarification question for the user, or empty). Shares are renormalised to sum 1 over the members used. A missing/invalid answer leaves the group at G0.

## Arms (group totals unchanged in all arms)
For each group with >= 2 members that have a kept estimate (GT arm: all members; SAM arm: GT members that own a kept C1 item, strict pick with the ladder's overlap files; members without a kept item stay missed = 100 % APE and are excluded from the split), T = sum of the members' G0 estimates, s0_i = G0 share = e_i / T.
* **G0**: current split (B as shipped).
* **G1**: e_i = T * s1_i, s1 = GPT shares renormalised over the members.
* **G2**: e_i = T * ((1-w) s0_i + w s1_i). Weight chosen on TUNE only, GT-mask arm, from {0, 0.1, ..., 1.0} (11 values) minimising TUNE per-item strict median APE (ties: smaller w); variant **G2c** uses w * confidence instead of w (same grid). The better of G2 / G2c on TUNE (ties: G2) is the one G2 reported on TEST; the pick and w are written to `FROZEN.json` and committed before any TEST row is scored. The same w is applied to the SAM arm.
* **GT shares** (oracle ceiling): e_i = T * vol_i / sum vol (the ladder's `+Part`), over the same members.

## Endpoints
1. Primary: per-item strict median APE (`eval.honest_metric` convention: a scored GT item without its own kept item = 100 %), scene-clustered bootstrap CI (10 000, seed 0); change vs G0 = paired scene-clustered bootstrap of the median difference. TEST, GT masks (primary arm) and C1 SAM masks.
2. Share error inside groups: mean absolute difference (pp) between the arm's share and the GT share, over group members.
3. Strata bowl / plate / stacked / touching / isolated / small (the ladder's definitions; touching and isolated from the scored GT touch fractions, small = 33.8 mL cutoff recomputed as the lowest tercile of scored GT volumes).
4. Cost (tokens from the API usage, priced at an ASSUMED $10 / $40 per MTok in/out, half for Batch; the real price of `gpt-6.2-sol` is unknown to the author), the questions GPT proposed, example groups.

## Adoption rule
The arm picked on TUNE (G1 or G2) is an **adoption candidate only if its TEST per-item strict median APE improves on G0 with the 95 % CI of the paired change excluding 0, in both mask arms**. Otherwise documented negative. Even then, v7 is spent: the final confirmation needs a fresh sealed set, and nothing here changes a pipeline default.

## Budget and cost guard
Hard budget $20 for this task (assumed prices), spend log `results/pile_split/spend_log.jsonl` (another agent spends from the same key on a density pilot; this log counts only this task). Cost check first: 3 TUNE scenes = the first three TUNE dev scene keys in sorted order that have a group (gtrain:s002000, gtrain:s002007, gtrain:s002009), synchronous. Projection = mean assumed cost per group x 139 groups x 0.5 (batch) x 1.3 safety margin + pilot spend. If the projection exceeds $20 the run stops and is reported. The pilot only checks format and cost; no prompt or model choice is made from scores. If the prompt is changed after the pilot it is recorded in RESULTS.md.

## Known limitations declared up front
Synthetic renders (clean lighting, perfect textures), oracle names, GT masks as the highlighted groups for both arms (the C1 arm applies the GT-group shares to the matched C1 items), 3 fixed views, one sample per group (GPT sampling noise not averaged), TUNE/TEST share assets across the 174 scenes (stack split is scene-disjoint, not asset-disjoint), a TUNE set of 74 groups to fit one weight.
