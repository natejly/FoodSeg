# GPT as the naming stage (zero-shot): plated naming and an MF3D descriptive arm

2026-11-30, branch nov-checkpoint. Pre-registration `PREREG.md` (commit 8d02cc8e), `PICK.md` (committed before TEST). Code `pipeline/eval/gpt_naming.py`; raw model outputs `runs/`, names per scene `{tune,test}/names/{Q0,G-sol,G-terra}/`, judge verdicts `judged.json`, scores `tune_scores.json`, `test_scores.json`, `replay_*.json`. Models gpt-6.2-sol and gpt-6.1-terra only; Batch API, effort medium, strict JSON schema, image detail high. Only synthetic plated dev crops and MF3D crops were sent. Judge = the existing Qwen3-VL-8B text judge on Bouchet (jobs 35271202 TUNE 2:05, 35271959 TEST 1:33, about 0.06 GPU-h); no GPT judge.

## Verdict

**On plated scenes zero-shot GPT naming is a large, significant improvement over the local VLM, in naming only.** The TUNE pick was gpt-6.2-sol; on TEST (87 scenes, run once) micro item recall (judge-yes) rose 0.179 -> 0.330 (+0.152 [+0.092, +0.208]) with precision 0.241 -> 0.326 (+0.085 [+0.017, +0.151]); the pre-registered signal rule is met. Whether this changes masks, volume or kcal is not measured (no SAM or volume run). On MF3D single items names also improve, but end-to-end mass and kcal do not (Part B, same as terra).

## Part A: plated naming

TUNE (87 scenes; the pick was made here). Micro recall / precision; Q0 = stored Qwen3-VL-8B names.

| arm | recall yes | prec yes | recall yes+partial | prec yes+partial | recall token | recall prefix | top name yes | top name token | single-item top (yes / lenient), n=21 | names per scene (GT 2.60) | abs count err | exact count |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q0 | 0.208 | 0.277 | 0.372 | 0.524 | 0.265 | 0.323 | 0.333 | 0.368 | 0.143 / 0.619 | 1.91 | 0.83 | 0.54 |
| G-sol | **0.358** | 0.345 | 0.540 | 0.549 | 0.531 | 0.535 | 0.356 | 0.586 | 0.381 / 0.571 | 2.70 | 0.40 | 0.69 |
| G-terra | 0.327 | 0.308 | 0.566 | 0.571 | 0.531 | 0.535 | 0.310 | 0.563 | 0.238 / 0.619 | 2.76 | 0.44 | 0.67 |

Both pass the precision rule (>= Q0 - 0.03); highest recall = G-sol (sol minus Q0 +0.150 [+0.090, +0.214]; terra +0.119 [+0.061, +0.178]). Cost, TUNE batch: sol $1.21, terra $1.34.

TEST (87 scenes, once, G-sol vs Q0, scene-cluster paired bootstrap, 2000 draws):

| metric | Q0 | G-sol | G-sol minus Q0 [95% CI] |
|---|---|---|---|
| recall judge-yes (micro) | 0.179 | 0.330 | +0.152 [+0.092, +0.208] |
| precision judge-yes | 0.241 | 0.326 | +0.085 [+0.017, +0.151] |
| recall yes+partial | 0.348 | 0.500 | +0.152 [+0.083, +0.220] |
| precision yes+partial | 0.465 | 0.535 | n/a |
| recall token / prefix | 0.219 / 0.299 | 0.513 / 0.513 | +0.295 [+0.221, +0.369] / +0.214 [+0.147, +0.283] |
| precision token / prefix | 0.294 / 0.406 | 0.535 / 0.543 | n/a |
| top name, judge-yes (all 87) | 0.287 | 0.402 | +0.115 [0.000, +0.218] |
| top name, yes+partial | 0.563 | 0.621 | +0.057 [-0.069, +0.184] |
| top name, token | 0.368 | 0.690 | n/a |
| single-item scenes (n=27), top name yes / lenient | 0.148 / 0.519 | 0.259 / 0.630 | n/a |
| names per scene (GT 2.58) | 1.95 | 2.64 | |
| abs count error (names minus unique GT) | 0.78 | 0.41 | -0.368 [-0.563, -0.161] |
| exact count | 0.47 | 0.68 | |

Signal rule (recall CI lower bound > 0, precision diff >= -0.03, top-name not negative): **met**. Per scene, 34 scenes gained judge-yes items and 5 lost items (items 40 -> 74). Gains are not only vocabulary: token recall doubles and the judge-yes recall (the stricter scorer, which favours Q0 if anything, same model family) still rises by 0.15. The yes+partial top name gain is not significant, and the single-item top name is 0.26 (yes), still low: the scenes that remain hard are the blob-like procedural dishes.

### SAM replayability (exact string match to the dev SAM prompts, which were the oracle generator labels)

| arm (TEST, 87 scenes) | names | in the scene's own prompts | in any dev prompt (87 distinct strings) | scenes with all prompts reproduced |
|---|---|---|---|---|
| Q0 | 170 | 14.1 % | 25.3 % | 3.4 % |
| G-sol | 230 | 11.7 % | 15.2 % | 4.6 % |

(TUNE: Q0 17.5 / 27.1 %, sol 15.3 / 18.7 %, terra 18.3 / 22.5 %.) GPT names are slightly less likely to equal a generator label ("Toast with strawberry jam" matches; "Brown rice", "Grilled beef strip" do not match "salad-beef-strip"). Exact matching against generator labels is a very strict test and a lower bound; it does not say whether the GPT names would prompt SAM 3 worse or better. That needs a SAM run with these names (not done).

### Examples (TEST, judge-yes, Q0 names then GPT names)
Fixed (38 scenes gained at least one judge-yes item that Q0 missed, e.g.): toast-with-strawberry-jam: Q0 "toasted sandwich" -> "Toast with strawberry jam"; green curry + white rice: Q0 "white rice, avocado sauce" -> "White rice, Green curry"; couscous scene: Q0 "quinoa, chocolate" -> "Couscous, Grilled eggplant, Grilled beef strip, Raisins"; brown rice scene: "rice, onion, carrot, sauce" -> "Brown rice, Grilled fish, Fried chicken piece, Brown gravy, ...".
Broken (9 scenes where Q0 had a judge-yes item that GPT lost): white rice -> "Oatmeal"; mac and cheese: Q0 "macaroni and cheese" -> "Elbow macaroni, Cheese sauce" (split into components, scored no); meatloaf scene -> "Whole-grain bread roll, Seeded nut bar"; lettuce -> "Basil leaves" / "Green leaf lettuce" (judge: related, not the same entry); corn scene -> "Corn on the cob" lost against Q0's "corn" (apple/corn scene). Hallucinated extras: GPT lists 2.64 names for 2.58 GT items but only about one third are judged right, so extra names (e.g. "Potato salad", "Mustard", "Omelet") pay for the recall.

## Part B: MF3D single items, gpt-6.2-sol, v2 config, **second model on a reused TEST, not a selection** (151 objects)

The agentic_food v2 prompts and code unchanged; TUNE pick stays terra. Paired category-cluster bootstrap. Overrides ignored = Amendment-2 pick policy; as answered = kind overrides honored.

| arm | name acc % | FNDDS top-1 % | kcal/100 g APE med | mass APE med (ignored / as answered) | kcal APE med (ignored / as answered) |
|---|---|---|---|---|---|
| P0 | 66.2 | 29.9 | 10.5 | 19.6 | 27.1 |
| terra (TUNE pick) | 76.2 | 35.1 | 5.1 | 21.7 / 25.3 | 31.7 / 35.9 |
| sol | 76.8 | 36.4 | 5.2 | 22.1 / 35.4 | 31.8 / 38.2 |

Differences (arm minus P0 [95 % CI]): name acc sol +10.6 [+2.7, +19.5], terra +9.9 [+3.3, +17.8]; FNDDS top-1 sol +7.5 [+0.7, +15.3], terra +6.1 [+0.7, +12.8]; kcal/100 g sol -5.3 [-12.0, -0.0], terra -5.4 [-11.8, -0.8]; mass (ignored) sol +2.5 [-3.6, +13.3], terra +2.2 [-2.3, +11.5]; kcal (ignored) sol +4.6 [-4.1, +14.0], terra +4.6 [-5.6, +14.2]; as answered sol mass +15.8 [+2.1, +27.8] and kcal +11.1 [+0.8, +25.5] (62 kind overrides; terra 43: mass +5.7 [+1.0, +21.3]). Sol minus terra (paired): name +0.7 [-4.1, +5.8], mass ignored +0.4 [-3.8, +6.9], kcal ignored +0.1 [-5.2, +7.0], mass as answered +10.1 [-0.6, +14.9]; the two models gave the same name for 52 % of objects. Sol is no better than terra on MF3D, and, like terra, it names better but does not improve end-to-end mass or kcal. Files `mf3d_sol/`.

## Cost (assumed $10 in / $40 out per MTok, halved for batch; true prices unknown)
3-scene estimate $0.18 (sync, counted); plated TUNE sol $1.21 (177k in, 14k out) and terra $1.34 (175k in, 21k out); plated TEST sol $1.15 (174k in, 14k out); MF3D sol $3.07 (471k in, 36k out; two calls per item). About $7.0 plus a small waste (under $1, estimate): the first launch lost its batch polling to a network error and `run_requests` fell back to synchronous calls for about a minute before I killed it; the batches were recovered with `collect()`. Under $8 of the $25 cap. Plated cost per scene about $0.014 (batch), roughly $0.0014 per item.

## What this does NOT show
- Not masks, volume, mass or kcal on plated scenes: no SAM run, names only. Better names could still be worse SAM prompts or yield no volume gain (on MF3D they did not improve end-to-end error).
- The plated labels are generator labels on synthetic renders; the judge shares a model family with Q0 (that favours Q0) and its "yes" definition is my text. The same judge as before (kappa 0.91 on a 60-pair sample).
- One prompt, zero-shot, once; GPT sees the 3 views jointly while Q0 asked per view and voted over 4 views, so it is not the same procedure, only the same images. No prompt iteration, no effort other than medium, TEST run for the picked model only (terra was not run on TEST).
- Possible contamination (gpt-6.x may know public datasets); plated scenes are synthetic composites of NVIDIA/other meshes, so less exposed, but not controlled.
- Not real photos, not a user study; MF3D arm is a reused TEST (descriptive); costs at assumed prices.

## Recommendation
Make GPT naming an **opt-in naming backend** in `foodscan.main` (flag, off by default; needs a server-side key and an explicit user consent for sending crops), for plated scans, where the local VLM is weakest. Evidence: pre-registered TEST recall +0.15 (CI excludes 0) and count error halved. Before any default change: (1) a SAM replay with GPT names as prompts on the dev set, checking mask quality and plated volume (the exact-match rate to generator labels is lower, 12 % vs 14 %); (2) keep kind and density logic in our code (on MF3D the model's kind overrides hurt mass); (3) a privacy decision, since crops leave the device. Nothing in the pipeline was changed by this task.
