# PROMPT_SPECIFIC: N5K recall vs MF3D empty answers

Qwen3-VL-8B (vLLM), Nutrition5k overhead plates (depth_test split, 507 plates, 1125 ingredients holding >=10% of dish mass), recall as in
`eval/mf3d_robust_n5k_check.py`. Paired bootstrap over plates (10000 resamples, seed 0). Harness: `eval/prompt_n5k_ablate.py`,
job `scripts/bouchet/prompt_n5k.sbatch`. Variants = pre-robust prompt (OLD) plus switchable robust-fix edits:
c1 "photo of food" / "item visible in the image"; c2 "food may be on a plate/bowl/table/board" sentence; c3 'table' container option;
c4 "the table or any surface" in the do-not-list; c5 "never return an empty list" clause.

- `n5k/`, `boot.md`, `mf3d/` (outside v2): first ablation, naming.py with the single-stage empty retry (old code). Includes `crop_vote` on the 151.
- `v2/`: final code (two-stage empty retry, parse errors count as empty). `v2/boot.md` is the canonical N5K table.

## Is the drop real?
old 0.596 vs robust-fix prompt ("new") 0.587 on 507 plates: delta -0.009, 95% CI [-0.020, +0.002]. Not significant.
First 150 plates (the original check): -0.028 [-0.051, -0.006]; the other 357 plates: -0.001 [-0.014, +0.011]. So the original
gap is mostly a first-150 subset effect, with a residual small negative lean.
## Ablation (v1 table, delta vs old; every CI includes 0)
Never-empty clause is the costliest piece (it cuts items per dish 2.73 -> 2.64-2.65): c5 alone -0.003, c1c5 -0.011 [-0.021, 0.000]; new minus c5 = +0.006 vs new.
c3 ('table' container option) on top of the full prompt costs about -0.003 (new-c3 0.582 vs new 0.585 in v1). No single clause is individually significant.
MF3D empties (598 scans, base config, no retry / with retry): old 151/20 (v1 code), new 5/0, c5 alone 31/1, c1 73/6, c1c4 86/0 (v2), c3 228/7.
The never-empty clause was the part that fixed MF3D without a retry; the retry ladder makes it unnecessary.

## Final prompt: old + c1 + c4, no never-empty clause; the clause moves into the empty-answer retries
| | N5K recall (507) | delta vs old [CI] | MF3D empties on the 151, first pass / after retries | crop_vote empties on the 151 |
|---|---|---|---|---|
| old | 0.596 | | 147 / 2 | 3 |
| robust fix (new) | 0.587 | -0.009 [-0.020, +0.002] | 5 / 0 | 1 |
| final (c1c4) | 0.596 | +0.001 [-0.008, +0.010] | 73 / 0 | 1 |
First 150: final 0.604 vs old 0.604 (+0.000 [-0.015, +0.015]); other 357: +0.001 [-0.010, +0.012].
The 1 remaining crop_vote empty (Steak__steak_3 top1) is empty under every prompt, including new.
Side finding: Qwen occasionally emits a runaway (~60k char) unparseable JSON on N5K plates (1-3 of 507 depending on prompt); name_scan used to raise
there, now it counts as empty and retries.
