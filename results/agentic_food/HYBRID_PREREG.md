# Decoupled hybrid (P0 mass x GPT kcal/g): pre-registration

Written and committed before anything is computed. No API calls: only the stored answers in `results/agentic_food/runs/` (variant 2, models gpt-6.2-sol and gpt-6.1-terra, effort medium; TUNE and TEST; the candidate lists `*_cands.json` give the id -> kcal/100 g map). Code: `pipeline/eval/agentic_hybrid.py` (new, offline, laptop CPU).

## Provenance, stated plainly
The idea was prompted by the TEST results of the full arm (`RESULTS.md`): GPT's FNDDS pick halved kcal/100 g APE (TEST median 10.5 -> 5.1, -5.4 [-11.8, -0.8]) while end-to-end kcal did not improve because GPT's density / kind choices worsened mass. So the decoupling is **post-hoc, motivated by TEST**. TEST (151 objects) is a reused held-out (E1, E1b, naming, matching, semantic, agentic_food studies); this is an **additional look at it**, and every number on it is exposed to selection of the hypothesis. All choices below (arms, guard definition, threshold grid, model pick rule) are fixed on TUNE only and TEST is scored once per arm. The adoption statement is therefore weaker than a fresh-split test; a fresh split is required before any default changes.

## Arms (per object; mass is always the pipeline's own)
- **P0**: today. VLM top-1 name -> L1 -> `mass_for` at the stored carved volume; kcal = mass x local per-100 g kcal (`N.local_per100g`, generic fallback).
- **HY**: kcal = P0 mass x GPT-pick kcal/g. GPT kcal/100 g = the chosen FNDDS entry (composite: mass-fraction-weighted over components, exactly as `agentic_food.price`). If the pick is "none", an unknown id, or the answer is unparseable: P0 kcal/g (counted as fallback).
- **HY-guard**: as HY, but GPT's kcal/g is used only if (a) GPT's final name agrees with or is more specific than the VLM top-1 name, or (b) GPT confidence >= T. Operationalisation: agree/more specific = the VLM name's token set (`e1.toks`, after `e1.eff`) intersects GPT's name token set (this covers equal, subset = GPT more specific, and partial overlap; a generic/"food" VLM name counts as agreeing, since any GPT name is more specific than nothing); otherwise GPT has renamed the item to something different and its confidence must be >= T. T is chosen on TUNE from the grid {0.5, 0.6, 0.7, 0.8, 0.9, 0.95, never (1.01)}; ties go to the lower T (more GPT use).
- **ORACLE-kcal (ceiling, not a deployable arm)**: P0 mass x true-entry kcal/g (`N.fndds_by_code(dataset FNDDS code)`); objects without a code fall back to P0 kcal/g.
- Kind overrides, adjusted densities and density rows of GPT are not used anywhere (mass path untouched).

## Selection (TUNE, 139 objects, variant 2 stored answers)
Model pick rule as before: lowest TUNE (median + mean)/2 of end-to-end kcal APE, here of HY (not HY-guard), between gpt-6.2-sol and gpt-6.1-terra (ties to terra, the cheaper). The same model is used for HY-guard; T is picked on that model's TUNE answers by the same score for HY-guard. The other model's TEST numbers are reported as a secondary row, not as a selection.

## TEST (151 objects, additional look at a reused held-out)
Each arm scored once with the picked model. Endpoints: end-to-end kcal APE (median, mean, p90) at the stored carved volume; kcal/100 g APE vs the dataset FNDDS entry (median, mean, p90); mass APE (must be bit-identical to P0 for every arm: verified by assertion). Paired category-cluster bootstrap (`fm.boot_diff`, 2000 resamples, seed 0) of arm minus P0 for the median, mean and p90. Also the ND-filtered mass (not needed; mass is identical).

## Adoption-candidate rule
An arm is an **adoption candidate** if TEST end-to-end kcal median OR mean improves vs P0 with a 95 % CI entirely below 0, and the other of the two (mean or median) does not worsen significantly (CI lower bound not above 0), and mass is unchanged. A candidate is NOT adopted: it needs the user's consent on sending photos to OpenAI, and a fresh split. Defaults stay unchanged.

## Not tested
No new API calls; no user in the loop; MF3D single items at stored volumes; kcal ground truth is the dataset's own FNDDS code, so kcal/100 g error is retrieval error, not measured calories (the ORACLE arm has zero kcal/100 g error by construction, only mass and mass-independent noise remain).
