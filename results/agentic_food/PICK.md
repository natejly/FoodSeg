# Agentic food step: TUNE results and pick (committed before any TEST call)

TUNE (139 objects) for 4 configs (variant x model, effort medium; Batch API; costs at the assumed 10/40 $ per MTok halved). Command: `python -m eval.agentic_food score CROPS --split tune --configs v2:gpt-6.2-sol,v2:gpt-6.1-terra,v1:gpt-6.2-sol,v1:gpt-6.1-terra`. Columns: n / items where the model's chart pick was usable (rest fall back to P0); name accuracy and FNDDS top-1 with P0 in brackets; APE = median / mean / p90 in %.

| config | n / C1 used | name acc % (P0) | FNDDS top-1 % (P0) | kcal/100 g APE med/mean/p90 | density APE @V med/mean/p90 | mass APE @stored V med/mean/p90 | kcal APE med/mean/p90 | diff vs P0 median mass / kcal [95% CI] | kind overrides |
|---|---|---|---|---|---|---|---|---|---|
| P0 (VLM names, L1) | 139 / - | 71.9 | 22.7 | 15.7 / 50.1 / 117.4 | 20.1 / 28.7 / 64.4 | 20.7 / 35.8 / 76.0 | 32.2 / 65.0 / 94.3 | - | - |
| v2:gpt-6.2-sol | 139 / 130 | 83.5 (71.9) | 26.6 (22.7) | 11.4 / 30.4 / 67.4 | 21.2 / 47.9 / 120.2 | 22.0 / 57.9 / 170.0 | 32.1 / 77.4 / 236.8 | +1.3 [-10.5, +13.4] / -0.1 [-11.0, +18.9] | 53 |
| v2:gpt-6.2-sol (diagnostic: GPT name + chart pick, pipeline kind, overrides ignored) | 139 / 130 | 83.5 (71.9) | 26.6 (22.7) | 11.4 / 30.4 / 67.4 | 19.3 / 27.0 / 56.4 | 19.4 / 33.0 / 60.3 | 25.9 / 50.4 / 84.6 | -1.3 [-11.5, +3.6] / -6.4 [-14.7, +0.4] | 0 |
| v2:gpt-6.2-sol (diagnostic N1: GPT name only through unchanged pipeline) | 139 / 139 | 83.5 (71.9) | 26.6 (22.7) | 11.4 / 30.4 / 67.4 | 23.5 / 30.0 / 55.3 | 26.1 / 39.8 / 76.1 | 34.1 / 66.6 / 104.2 | +5.5 [-1.6, +13.2] / +1.9 [-6.3, +9.1] | 0 |
<!-- v2:gpt-6.2-sol: tune-score (median+mean)/2 kcal APE 54.74; cost $2.82 ($0.0203/item), assumed prices -->
| v2:gpt-6.1-terra | 139 / 134 | 84.2 (71.9) | 28.1 (22.7) | 11.2 / 34.1 / 64.2 | 21.2 / 40.0 / 86.6 | 23.8 / 47.5 / 99.1 | 29.5 / 66.6 / 197.5 | +3.1 [-7.2, +11.4] / -2.7 [-11.8, +6.4] | 39 |
| v2:gpt-6.1-terra (diagnostic: GPT name + chart pick, pipeline kind, overrides ignored) | 139 / 134 | 84.2 (71.9) | 28.1 (22.7) | 11.2 / 34.1 / 64.2 | 19.5 / 25.1 / 50.7 | 19.4 / 31.9 / 56.8 | 23.4 / 49.6 / 84.9 | -1.3 [-10.2, +4.5] / -8.8 [-16.1, -1.0] | 0 |
| v2:gpt-6.1-terra (diagnostic N1: GPT name only through unchanged pipeline) | 139 / 139 | 84.2 (71.9) | 28.1 (22.7) | 11.2 / 34.1 / 64.2 | 21.6 / 29.3 / 58.6 | 24.2 / 37.1 / 66.9 | 34.4 / 57.9 / 108.1 | +3.5 [-6.1, +9.6] / +2.2 [-5.6, +9.8] | 0 |
<!-- v2:gpt-6.1-terra: tune-score (median+mean)/2 kcal APE 48.03; cost $3.02 ($0.0217/item), assumed prices -->
| v1:gpt-6.2-sol | 139 / 121 | 78.4 (71.9) | 23.7 (22.7) | 12.3 / 56.0 / 86.6 | 27.1 / 49.1 / 115.0 | 27.1 / 56.0 / 131.4 | 44.4 / 89.2 / 241.0 | +6.5 [-5.7, +14.3] / +12.2 [-1.2, +22.1] | 0 |
| v1:gpt-6.2-sol (diagnostic: GPT name + chart pick, pipeline kind, overrides ignored) | 139 / 121 | 78.4 (71.9) | 23.7 (22.7) | 12.3 / 56.0 / 86.6 | 27.1 / 49.1 / 115.0 | 27.1 / 56.0 / 131.4 | 44.4 / 89.2 / 241.0 | +6.5 [-5.7, +14.3] / +12.2 [-1.2, +22.1] | 0 |
| v1:gpt-6.2-sol (diagnostic N1: GPT name only through unchanged pipeline) | 139 / 139 | 78.4 (71.9) | 23.7 (22.7) | 12.3 / 56.0 / 86.6 | 20.3 / 29.7 / 70.7 | 24.2 / 37.9 / 76.3 | 32.9 / 66.8 / 116.3 | +3.5 [-4.7, +11.1] / +0.7 [-5.5, +8.2] | 0 |
<!-- v1:gpt-6.2-sol: tune-score (median+mean)/2 kcal APE 66.84; cost $1.79 ($0.0129/item), assumed prices -->
| v1:gpt-6.1-terra | 139 / 127 | 79.9 (71.9) | 23.7 (22.7) | 11.9 / 53.6 / 78.1 | 23.9 / 47.3 / 110.5 | 22.9 / 52.7 / 124.4 | 33.3 / 83.2 / 236.9 | +2.2 [-7.8, +10.9] / +1.1 [-7.4, +14.5] | 0 |
| v1:gpt-6.1-terra (diagnostic: GPT name + chart pick, pipeline kind, overrides ignored) | 139 / 127 | 79.9 (71.9) | 23.7 (22.7) | 11.9 / 53.6 / 78.1 | 23.9 / 47.3 / 110.5 | 22.9 / 52.7 / 124.4 | 33.3 / 83.2 / 236.9 | +2.2 [-7.8, +10.9] / +1.1 [-7.4, +14.5] | 0 |
| v1:gpt-6.1-terra (diagnostic N1: GPT name only through unchanged pipeline) | 139 / 139 | 79.9 (71.9) | 23.7 (22.7) | 11.9 / 53.6 / 78.1 | 25.2 / 30.2 / 60.9 | 31.1 / 39.1 / 74.5 | 35.4 / 77.7 / 106.3 | +10.5 [+0.0, +16.5] / +3.2 [-2.4, +12.3] | 0 |
<!-- v1:gpt-6.1-terra: tune-score (median+mean)/2 kcal APE 58.24; cost $1.94 ($0.0139/item), assumed prices -->

## Pick

1. **Rule as registered** (lowest TUNE (median+mean)/2 kcal APE of the configs as answered, overrides honored): v1 sol 66.8, v1 terra 58.2, v2 sol 54.7, **v2 terra 48.0** (P0 for reference: 48.6). Pick = **variant 2, gpt-6.1-terra**.
2. **Observation after seeing TUNE, and Amendment 2 (below)**: the kind overrides are the damage. v2 terra's 39 overrides (sol 53) have median mass APE 50 (terra) vs 21 when ignored: the models reasonably say "one whole bagel / pepper / burger, not pieces" and pick "single", but the pipeline's whole-item rule (material density x envelope ratio) is wrong for porous bakery and assembled foods (bagel 236-267 % mass APE), a documented limit of `infer_kind` / WHOLE_HEADS. With overrides ignored, v2 terra scores 36.5 and v2 sol 38.2 on the same score, both better than P0 (48.6).
3. **Amendment 2** (committed before the TEST call): the pick rule's search space is extended, on TUNE only, over the override policy {honored, ignored}; the policy is a scoring choice on identical API answers (no new calls). Pick = **variant 2, gpt-6.1-terra, overrides ignored (primary C1 on TEST)**. TEST makes one API run of v2 terra; its as-answered (overrides honored) scoring is reported alongside as the registered-rule arm, from the same answers. This policy choice was made after viewing TUNE kind-override outcomes, so it is TUNE-selected but not pre-registered before TUNE; flagged in RESULTS.
4. Adoption rule unchanged (TEST mass OR kcal median improves vs P0 with CI excluding 0, other not significantly worse, cost per item reported).

Spend to this point (assumed prices): pilot $0.31, variant 2 TUNE $5.84, variant 1 TUNE $3.73, total about $9.9 of the $40 cap; projected TEST about $3.
