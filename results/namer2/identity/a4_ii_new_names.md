# Amendment A4 (ii): the new names priced locally against the cluster job's report

Made by `pipeline/eval/namer2_a4_evidence.py names32` (CPython 3.10.12, the 3.12 sum shim installed).  Overall: **PASS**.  Files (sha256, first 16 hex): tool c2abe5d325f33442, `namer2_sum312.py` a1c802df1ebd038e, `namer2_price.py` 44d5415cbade9c8e.

* 32 names of the job (`/home/nate/data/foodseg_main/namer2/caches/kcal_cache_new.report.json`, sha256 f19cc0608adc8696); priced locally from the merged cache `/home/nate/data/foodseg_main/namer2/caches/kcal_cache_all.json` (sha256 a8d9e8c52e1ea438) by `kcal_fallback.price_per100`, cache only, matching level L1b, as `eval.namer2_fallback` does; names without a cached answer: none
* job kinds {'generic': 5, 'llm_ingredients': 27}; same kind on 32 of 32; same rounds asked (first, or first and repair; the job's rounds from the repair keys the job added to its cache) on 32; same fallback reason text on 32
* price per 100 g bit for bit equal to the job's report on **32** of 32; values that differ: none (a difference must be within 1e-12 relative)
* without the shim (the builtin sum() of CPython 3.10.12): bit for bit equal on 29, same kind on 31; names whose repair answer is asked for and is not in the cache: ['macaron']; names that differ without the shim:

  * `jalapeño popper`: job llm_ingredients 252.50000000000003; without the shim llm_ingredients 252.49999999999997; with the shim 252.50000000000003
  * `macaron`: job llm_ingredients 362.99999999999994; without the shim generic 143.0; with the shim 362.99999999999994
  * `matcha mille-feuille`: job llm_ingredients 393.8190476190476; without the shim llm_ingredients 393.8190476190477; with the shim 393.8190476190476

| name | job kind | local kind | rounds job / local | job kcal per 100 g | local kcal per 100 g | bit equal |
|---|---|---|---|---|---|---|
| beetroot | llm_ingredients | llm_ingredients | first+repair / first+repair | 53.0 | 53.0 | True |
| blondie | llm_ingredients | llm_ingredients | first / first | 405.0 | 405.0 | True |
| capers | generic | generic | first+repair / first+repair | 143.0 | 143.0 | True |
| cork | llm_ingredients | llm_ingredients | first+repair / first+repair | 125.85 | 125.85 | True |
| financier | llm_ingredients | llm_ingredients | first / first | 286.0 | 286.0 | True |
| frittata bite | llm_ingredients | llm_ingredients | first+repair / first+repair | 189.6 | 189.6 | True |
| gherkin | llm_ingredients | llm_ingredients | first / first | 15.0 | 15.0 | True |
| golden kiwifruit | generic | generic | first+repair / first+repair | 143.0 | 143.0 | True |
| grilled polenta | llm_ingredients | llm_ingredients | first+repair / first+repair | 86.0 | 86.0 | True |
| habanero | llm_ingredients | llm_ingredients | first / first | 22.0 | 22.0 | True |
| hushpuppy | llm_ingredients | llm_ingredients | first / first | 86.0 | 86.0 | True |
| jalapeño | llm_ingredients | llm_ingredients | first+repair / first+repair | 45.8 | 45.8 | True |
| jalapeño popper | llm_ingredients | llm_ingredients | first / first | 252.50000000000003 | 252.50000000000003 | True |
| jujube | generic | generic | first+repair / first+repair | 143.0 | 143.0 | True |
| kit kat | llm_ingredients | llm_ingredients | first / first | 131.0 | 131.0 | True |
| kiwifruit slice | generic | generic | first+repair / first+repair | 143.0 | 143.0 | True |
| macaron | llm_ingredients | llm_ingredients | first / first | 362.99999999999994 | 362.99999999999994 | True |
| matcha kit kat | llm_ingredients | llm_ingredients | first / first | 153.20000000000002 | 153.20000000000002 | True |
| matcha mille-feuille | llm_ingredients | llm_ingredients | first / first | 393.8190476190476 | 393.8190476190476 | True |
| mini snickers | llm_ingredients | llm_ingredients | first / first | 131.0 | 131.0 | True |
| napoleon | llm_ingredients | llm_ingredients | first / first | 329.0 | 329.0 | True |
| nutmeg | generic | generic | first+repair / first+repair | 143.0 | 143.0 | True |
| peppercorn | llm_ingredients | llm_ingredients | first / first | 22.0 | 22.0 | True |
| polenta | llm_ingredients | llm_ingredients | first+repair / first+repair | 86.0 | 86.0 | True |
| sapodilla | llm_ingredients | llm_ingredients | first+repair / first+repair | 49.8 | 49.8 | True |
| sea snail | llm_ingredients | llm_ingredients | first+repair / first+repair | 129.4 | 129.4 | True |
| snickers mini | llm_ingredients | llm_ingredients | first / first | 131.0 | 131.0 | True |
| tamagoyaki | llm_ingredients | llm_ingredients | first / first | 155.0 | 155.0 | True |
| tamarillo | llm_ingredients | llm_ingredients | first+repair / first+repair | 28.2 | 28.2 | True |
| turban snail | llm_ingredients | llm_ingredients | first+repair / first+repair | 125.85 | 125.85 | True |
| two-finger kit kat | llm_ingredients | llm_ingredients | first / first | 131.0 | 131.0 | True |
| whelk | llm_ingredients | llm_ingredients | first+repair / first+repair | 129.4 | 129.4 | True |
