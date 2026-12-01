# N5k kcal/g and composition lever: pre-registration

2026-12-01, branch nov-checkpoint. Written and committed before any arm below is scored. Code `pipeline/eval/n5k_kcal.py` (`items`, `decomp` committed with this file; `arms` added after). Parents: `RESULTS.md`, `SCATTER.md` (S1 local floor), `MASS_RESULTS.md`, `results/food_matching/ADOPTED_L1.md`.

Goal behind the goal: with the dish mass right, the median dish kcal error is still 30.6 % on TUNE (S1; 31.6 % at B0, 20.8 % on TEST B0). Find which part is database, naming, mass allocation, or segments that do not match ingredients, and test whether a zero-shot change to how item kcal/g is combined into a dish value removes any of it.

## Rules
- Zero-shot. No constant is fit on N5k in an adoptable arm; the constants below are fixed a priori in this file. Diagnostics may use ground truth and are labelled.
- TUNE only (the 100 dishes of `PREREG.md`). **TEST is not touched** (no TEST seg or depth is local; the cluster needs a Duo login). CPU only, stored SAM 3 label maps (arms B0 and ON, Qwen3-VL-8B names / true names), stored depth, no GPU, no OpenAI.
- Mass side fixed: S0 = the B0 ring plane, S1 = the local floor of `SCATTER_PREREG.md` (same code, `n5k_scatter.local_floor`). Per-item records come from `n5k_kcal items`.

## Exploration already done before this file (disclosed)
- The decomposition below (diagnostic, uses GT): `kcal/tune_decomp.json`. Headline numbers seen: true-mass kcal APE (= kcal/g APE) B0 30.6 %, with the unnamed "food" items dropped from the kcal/g mean 27.5 %, ON (true names as prompts) 25.7 %, true names + true masses through our L1 lookup 11.1 % (database floor; 10.6 % with L3/L4 matching, 11.0 % with L0).
- Therefore K1 below was effectively seen in the diagnostic (27.5 % O-mass at S1). It is registered anyway; its TUNE number is not independent evidence.
- Observed before registering K3: our dish kcal/g has a wider spread than the truth (SD of log: 0.84 vs 0.72, correlation of the logs 0.67).

## Arms (priced items of the stored B0 label maps; `m_i` item mass, `k_i` L1 kcal/g, `px_i` label pixels; an item is "unnamed" if its name is "food")
Dish kcal = M_pred x kcalg_arm, where M_pred = sum of all priced item masses (S0 or S1). Oracle-mass version: GT mass x kcalg_arm.
- **K0** (baseline = current pipeline): kcalg = sum m_i k_i / sum m_i; unnamed items carry the generic fallback (1.4 kcal/g).
- **K1, price unnamed fragments at the dish's own kcal/g**: kcalg = mass-weighted mean of k_i over the named items only (so the unnamed fragments, whose mass stays in M_pred, are priced at it). No named item: K0.
- **K2, K1 with confidence weights**: kcalg = sum w_i k_i / sum w_i over named items, w_i = m_i x px_i / (px_i + 500) (500 px is about 3 cm2 on this rig; small segments count less, large ones fully). Constant fixed here.
- **K3, K1 shrunk toward a generic prior in log space**: kcalg = exp(0.5 ln(kcalg_K1) + 0.5 ln 1.4), 1.4 = `nutrition.generic_per100g` kcal/g (the pipeline's own median over common foods, not from N5k); weight 0.5 fixed here.
- Sensitivity runs, labelled as such, not candidates: K2 with 250 and 1000 px; K3 with weight 0.25 and 0.75.
- Database (term a) is not an arm: it is the lookup table, not fixable zero-shot; reported as a floor. Not tried: GPT kcal/g (B2 did not help on TEST-G), name changes (ON did not help).

## Endpoints
Per arm and floor (S0, S1): median / mean dish kcal APE end to end, oracle-mass (GT mass x kcalg) median / mean, within 10 %, bias. Paired dish bootstrap (2000, seed 0) arm minus K0 for the mean and median APE (`eval.n5k_mass_report.paired`). Remaining gap to < 10 %.

## Decision
- Pick = the arm among K1-K3 with the lowest TUNE oracle-mass median kcal APE at S1. Adopt only if (gain over K0 at least 2 points on that median) AND (end-to-end S1 median not worse) AND (upper end of the paired mean-APE CI, oracle-mass, at most 0, or median gain at least 3 points).
- TEST once the cluster is back: the pick vs K0 at S1, paired, one look (needs `runs/test/seg` and the 507 TEST depth frames); not run here. `foodscan` defaults unchanged.
