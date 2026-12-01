# GPT calorie-density assist (opt-in, off by default)

Production form of the decoupled hybrid in `HYBRID.md`: kcal = the pipeline's own mass x the kcal/g of the FNDDS entry GPT picks. **Opt-in, off by default, pending user consent; not confirmed on a fresh split.**

## What it does
- `foodscan/gpt_assist.py` holds the two-step prompt, schemas and L1 candidate retrieval of `eval/agentic_food.py` (the eval now imports them from there, so offline and production cannot drift; `tests/test_gpt_assist.py` checks the imports are the same objects).
- Per item: step 1 names the item from up to 3 crops (frames where its mask is largest) plus the scan size; step 2 gets L1 FNDDS candidates for GPT's name and the VLM name and picks one. Model `gpt-6.2-sol` (the TUNE pick), `SETTINGS["gpt_model"]`. `astra` and `-healthcare` models are refused.
- `assist()` returns only name, FNDDS code (+ per-100 g values) and confidence. It never returns or sets density or kind. GPT's density id, density adjustment and kind override are requested by the shared schema but ignored; mass, volume, density and kind stay the pipeline's (asserted in tests).
- `foodscan.main._price` (rename path) and `main.run` (scan path) replace only kcal/g and the macros from the same entry. A composite answer is the fraction-weighted mean, as scored offline.
- result.json, per item, only when assist was on and consented: `kcal_source` `"gpt"|"l1"`; for `"gpt"` also `gpt_name`, `gpt_code`, `gpt_model`, `gpt_confidence`, and `nutrition_source = "gpt_fndds:<code>"`. The shown name follows the existing F1 rules (GPT's name is only recorded). A rename drops the pick (L1 until a new scan).
- Off (the default): no new keys, pricing byte-identical, no client constructed, no network.

## Evidence and its limits
`HYBRID.md`, TEST n=151 MF3D single items, stored answers, mass identical by construction: kcal/100 g APE median 10.5 -> 5.2; e2e kcal APE mean 44.6 -> 37.2 (CI [-18.2, +2.0], not significant), median 27.1 -> 26.5 (n.s.), p90 86.0 -> 69.5 (CI [-39.9, -2.0], significant). Oracle kcal/g ceiling: median 19.6 (= mass error), mean 33.9.
Limits: post-hoc, motivated by the TEST of the full arm; TEST reused; MF3D single items only (no plated food or real photos); possible MetaFood3D contamination of the model; the guard on confidence could not be validated; the median error is mass error this route cannot touch. Production gives step 2 only the top-1 VLM name (the study also had the VLM's sampled alternatives), a small untested difference. **Not confirmed on a fresh split.**

## Privacy and consent
Enabling sends item crops (JPEG, low detail), the item's measured volume / height / footprint and chart rows to OpenAI. It runs only when ALL hold: `SETTINGS["gpt_assist"]` (or the server's request flag), per-request consent (`consent_gpt=True` / `meta.json` `consentGpt: true`), a key. The server refuses `gpt_assist=true` without an explicit `consent_gpt=true` (HTTP 400) and refuses it entirely unless started with `--allow-gpt-assist`. The key comes only from the environment / repo `.env` on the machine running `foodscan.main` (the Bouchet job needs it in its environment); it is never logged, and failures log only the exception type.

## Fallbacks (to L1, per item, `kcal_source: "l1"`)
no consent, no crops, no key, API error or timeout (60 s, 1 retry), unparsable answer, `fndds_id` "none", an id not in the candidate list. A failure never changes mass, never fails the scan.

## Cost
About $0.02 per item (two calls; $0.022 batch at the assumed prices in `RESULTS.md`; sync calls cost about double). Not re-measured; the calls run sequentially, a few tens of seconds per item. Compute nodes without internet fall back to L1 for every item.

Tests (mocked client, no network): `pipeline/tests/test_gpt_assist.py`, `server/tests/test_server.py::test_gpt_assist_needs_server_allow_and_explicit_consent`.
