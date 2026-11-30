# Plated naming improvement: result (null, nothing adopted)

2026-11-30. Pre-registration: `NAMING_IMPROVE_PREREG.md` (commit 57fa516b). Qwen3-VL-8B-Instruct, judge = unchanged `plated_validate.PROMPT`. TUNE = 87 dev scenes, scored once. Selection rule: among variants with micro judge-yes precision >= base - 0.03, take the highest judge-yes recall, and only if it beats base. **No variant beat base, so no pick, no TEST run, no MF3D check, no adoption.** `foodscan.main` is unchanged.

## TUNE table (base re-run in the same job as the variants)

| variant | recall yes | prec yes | recall lenient | recall token | recall prefix | top name yes | count err (mean signed) | paired recall-yes diff vs base [95% CI] |
|---|---|---|---|---|---|---|---|---|
| base | 0.204 | 0.269 | 0.363 | 0.257 | 0.314 | 0.287 | -0.68 | - |
| dish | 0.137 | 0.241 | 0.301 | 0.248 | 0.283 | 0.195 | -1.07 | -0.066 [-0.113, -0.018] |
| sv | 0.186 | 0.275 | 0.341 | 0.235 | 0.288 | 0.322 | -0.89 | -0.018 [-0.046, +0.009] |
| desc | 0.035 | 0.075 | 0.235 | 0.208 | 0.270 | 0.080 | -1.38 | -0.168 [-0.224, -0.116] |
| top3 | 0.199 | 0.271 | 0.363 | 0.265 | 0.323 | 0.287 | -0.64 | -0.004 [-0.038, +0.026] |
| gcrop | 0.018 | 0.036 | 0.177 | 0.235 | 0.270 | 0.023 | -1.00 | -0.186 [-0.244, -0.133] |

Eligible by the precision rule: dish, sv, top3 (desc and gcrop fail it). Best eligible primary is top3 at 0.199 < base 0.204. top3 additionally gives top-3 recall (yes) 0.252 vs 0.204 for its top-1, i.e. the alternatives hold some extra correct names, secondary and not a selection criterion. Paired CIs are for information only.

## What happened

- Prompting for more specific dish names (dish, desc) lowered judge recall and the count of names (more under-counting: -1.07 and -1.38 vs -0.68). desc and gcrop collapse on the judge-yes metric while token and prefix recall drop only a little, so those variants produce names the judge rejects as too specific or different in wording from the generator label; this is a judge/label-vocabulary effect as much as a naming-quality one.
- sv (more samples) and top3 are indistinguishable from base (CIs straddle 0).
- The judge-yes win the prereg warned about (self-preference) did not appear; the failures are the opposite direction.

## What this does NOT show

- It does not show naming cannot be improved: only 5 cheap prompt/structure variants of one 8B model on 3 fixed crops were tried, once each, with no prompt iteration.
- It does not show the variants are wrong: the GT vocabulary is generator labels (for example "chicken-leg", "costco-salad-sushi-roll-6") and the judge is the same model family as the namer, so specific correct names can be scored "no".
- TEST (87 scenes) was never run, so there is no held-out estimate; the TUNE numbers are the only evidence and are negative.
- Nothing about masks, volume or kcal. The MF3D regression check was not run (it only gates an adoption that did not happen).
- top3 alternatives were not tested in the clarification layer.

## Process notes and deviations

- The first TUNE job (35190742) ran base only and the judge: `sbatch --export` splits on commas, so `VARIANTS=base,dish,...` became `base`. A rerun (35192757, 1:38) hit the same bug. Fixed by passing `+`-joined lists and converting in `scripts/bouchet/naming_improve.sbatch`; the TUNE rerun 35195926 (11:24) is the result above. The base output is identical across reruns (skipped as existing); judged pairs 2273.
- Compute: 0.105 + 0.027 + 0.190 = about 0.32 GPU-h of the 1.0 h cap (first job 6:17, two reruns). v5 and v6 untouched; no external API.
- Outputs: `naming_improve/tune/` (names per variant, judged.json, pairs.json), `tune_scores.json`.
