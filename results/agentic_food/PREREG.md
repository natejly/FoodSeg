# Agentic food step, zero-shot (GPT via OpenAI API): pre-registration

Written and committed before any paid run. Code: `pipeline/eval/agentic_food.py`. Provider changed from Anthropic to OpenAI mid-task (the user supplied an OpenAI key); model family restricted by the user to gpt-6.x, no "astra", no "-healthcare" variants. Candidates on the key: gpt-6.2-sol, gpt-6.1-sol, gpt-6.1-terra. Per-token prices of these models are unknown to the author: the cost guard assumes a conservative $10 / $40 per MTok (in / out) at standard rate and half of that via the Batch API; actual cost is computed from the returned token usage with the same assumed prices and flagged as assumed.

## Arms
- **P0**: the current pipeline: stored VLM top-1 name (`e1.load` name_v), L1 matching, `mass_for` (kind rules, `BULK_KIND_SCALE`, envelope ratios) at the stored carved volume, kcal = mass x local per-100 g.
- **C1**: one request per item (2-3 crop views at 512 px, detail low; measured volume, height, footprint, fill ratio, VLM container guess; chart candidates = top-3 FNDDS entries and top-3 density rows for each of the stored VLM name plus up to 3 sampled alternatives from `results/user_hints/naming/signals_*` `cands`, capped 10 / 8). Strict JSON-schema output: name, differs_from_vlm, is_composite + components with mass fractions and FNDDS ids, FNDDS id, density row id, optional adjusted density with a one-line reason, kind, confidence, up to 2 clarification questions. Mass = our `estimate_mass(density row, model kind, volume)` times the model's adjustment ratio (clipped x0.5..2); the model never computes mass. Kind enum solid / pile / piece / single / topping / leaf ("single" is a sixth option beyond the brief: the pipeline's whole-item rule would otherwise be unreachable). kcal/100 g = chosen FNDDS entry (composite: fraction-weighted over components). Unusable answers (bad ids, refusal, parse failure) fall back to P0 for that item and are counted.
- Secondary diagnostic (free, offline): C1 with the pipeline's own kind instead of the model's.

## Endpoints (same harness and splits: `eval.food_matching` records, TUNE 139 / TEST 151 objects, `ND` plausibility filter for density)
name accuracy (`e1.name_ok`, the existing token scorer), FNDDS top-1 vs the dataset code, kcal/100 g APE, density APE vs measured (mass at measured volume), end-to-end mass APE and kcal APE at the stored pipeline volume (median, mean, p90). Paired category-cluster bootstrap (`fm.boot_diff`), arm minus P0.

## Selection and test
- TUNE only for choices: at most 2 prompt variants x 2 efforts (medium / high). The pick rule is fixed before any score: lowest TUNE (median + mean) / 2 of end-to-end kcal APE, ties to the cheaper config.
- **Pilot** (before TUNE): the first 6 TUNE keys by sorted id (Applesauce x3, Avocado x3), models gpt-6.2-sol and gpt-6.1-terra, effort medium, synchronous API, to inspect outputs. These 6 items are part of TUNE; the pilot makes no model choice by score (only a viability and cost check).
- TEST (151 objects, a **reused held-out**: used by E1, E1b, naming and matching studies) scored once with the picked config.
- Batch API for the full runs, keyed by custom_id.
- Cost guard: hard budget $40 total at the assumed prices; projection from token estimates (offline: chars / 3.8 plus 280 tokens per image, 1800 output tokens): ~$0.045 / item batch, ~$5.7 per TUNE pass, ~$6.2 for TEST; 4 TUNE configs + TEST ~ $29. Stop if the live-token projection exceeds the budget.

## Adoption rule
Adopt C1 into the pipeline only if the TEST end-to-end mass OR kcal median APE improves vs P0 with a CI excluding 0, the other does not worsen significantly (CI of the difference not above 0), and cost per item is reported. Otherwise report only.

## Contamination note
The GPT model may have seen MetaFood3D (public dataset, category names, FNDDS codes); the crops are renders of MF3D objects. Any gain may reflect memorisation of the dataset; MF3D category strings never enter the prompt. Reported, not controlled.

## Data sent
Only MF3D crops, scan numbers and chart rows (approved by the user). No ground truth (category, weight, kcal, FNDDS code, GT volume) is in any prompt.

## Amendment 1 (2026-11-30, committed before any TUNE call): prompt variant 2, run plan

Pilot lessons (`pilot.json`, 6 TUNE items): the model's kind ("solid" for avocado halves) overrode the pipeline's whole-item rule and cost 13-37 points of mass APE; the adjusted-density field was read as a material density. Variant 1 (single call, as piloted, frozen as run in the pilot: kind chosen by the model, caps 10 FNDDS / 8 density rows) is kept as the comparison prompt. Variant 2, fixed here:
1. **Kind**: the pipeline's own `infer_kind(final name)` is the default ("single" for whole or halved produce). The model may only set `kind_override` with `kind_override_reason`; every override is logged and counted in RESULTS.
2. **Density**: the chart shows the BULK g/mL column only. The model picks a row (bulk used as is) or gives `adjusted_bulk_g_ml` with a reason; the ratio to the chosen row's bulk is clipped to x0.5..2. Material density is never shown or choosable (the solid-rule kinds still use the row's material density inside `estimate_mass`, our code).
3. **Two calls per item** (not a tool round trip): step 1, images + scan geometry only (no VLM name, no chart): the model's own short generic name. Retrieval: L1 FNDDS top-3 and density top-3 for the model's name first, then the VLM top-1 and sampled alternatives (caps 12 / 9). Step 2: images, geometry, own name, VLM names, candidates; strict JSON answer (name, differs_from_vlm, composite + components, FNDDS id, density id, adjusted bulk, reason, kind override + reason, confidence, up to 2 questions).
Run plan: effort medium; models gpt-6.2-sol and gpt-6.1-terra (no astra, no healthcare); Batch API (half price) with synchronous fallback after 50 min; configs on TUNE: variant 2 x 2 models, then variant 1 x 2 models if the running total stays under the cap; pick = lowest TUNE (median + mean) / 2 of end-to-end kcal APE (committed as `PICK.md` before the TEST run), TEST once with the pick. The pilot is not part of the budget-free accounting: its ~$0.31 (assumed prices) counts against the $40 cap. Real cost is computed from logged token usage at the assumed prices ($10 / $40 per MTok, halved for batch) because the true prices are unknown. Offline diagnostics reported for every config: (a) GPT name + chart pick with the pipeline's kind (overrides ignored), (b) N1 = the model's name through the unchanged pipeline (no chart pick). Prompt tweak made during pre-run testing, still before any TUNE call: both variant-2 prompts ask for a generic name without portion words (half, slice, piece), because `infer_kind("avocado half")` is "pile".
