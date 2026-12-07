# Amendment A4 (iii): the identity checks of docs/NAMER2.md 0.7 re-run with the shim

Made by `pipeline/eval/namer2_a4_evidence.py identity` (CPython 3.10.12, the 3.12 sum shim installed).  Overall: **PASS**.  The reports with the shim are `a4_iii_with_shim/identity_<set>.md`; the committed reports of A1 (`identity_<set>.json`, made without the shim) are the 'before'.  Files (sha256, first 16 hex): tool c2abe5d325f33442, `namer2_sum312.py` a1c802df1ebd038e, `namer2_price.py` 44d5415cbade9c8e.

| set | (a) | (b) | (c) status | fallback rows equal to the stored value before / after | rows priced from the fallback | A1-tolerated before / after | failing | fixed by the shim | equal before, changed by the shim | changed, still different | (d) report |
|---|---|---|---|---|---|---|---|---|---|---|---|
| val | PASS, identical to the committed report: True | PASS, identical: True | PASS -> PASS | 0 / 0 | 0 | 0 / 0 | 0 / 0 | 0 | 0 | 0 | REPORT: comparable 376 -> 376, agree 368 -> 368, disagree 8 -> 8; counts identical: True |
| dev | PASS, identical to the committed report: True | PASS, identical: True | PASS -> PASS | 1 / 3 | 3 | 2 / 0 | 0 / 0 | 2 | 0 | 0 | REPORT: comparable 59 -> 59, agree 59 -> 59, disagree 0 -> 0; counts identical: True |
| sealed | PASS, identical to the committed report: True | PASS, identical: True | PASS -> PASS | 27 / 36 | 36 | 9 / 0 | 0 / 0 | 9 | 0 | 0 | REPORT: comparable 1053 -> 1053, agree 997 -> 997, disagree 56 -> 56; counts identical: True |

## val

* every one of the 391 rows of (c) was re-priced under its own name twice, with and without the shim: equal to the stored value before and after 388; different from the stored value (table rows within 1e-9) and not changed by the shim 0; fixed by the shim (different before, equal after) 0; equal before and changed by the shim 0; changed by the shim and still different 0; rows without a stored kcal 3
* the rows the shim fixed are exactly the A1-tolerated rows of the committed report: True; other fields of (c) identical to the committed report: {'rows_checked': True, 'rows_priced_from_table': True, 'rows_priced_from_fallback': True, 'rows_without_pred_kcal': True, 'rows_without_pred_kcal_but_priced': True, 'carve_plane': True, 'failing_rows': True}
* (b) median [95 % interval] before [26.2865367618893, 22.676506488905712, 32.425010671869934] after [26.2865367618893, 22.676506488905712, 32.425010671869934]; largest plate difference before 4.263256414560601e-14 after 4.263256414560601e-14
* cache entries before 29 (sha256 2ed3ec1476457ab5) after 77 (sha256 a8d9e8c52e1ea438); names without a table row and without a cached answer after: none


## dev

* every one of the 70 rows of (c) was re-priced under its own name twice, with and without the shim: equal to the stored value before and after 66; different from the stored value (table rows within 1e-9) and not changed by the shim 0; fixed by the shim (different before, equal after) 2; equal before and changed by the shim 0; changed by the shim and still different 0; rows without a stored kcal 2
* the rows the shim fixed are exactly the A1-tolerated rows of the committed report: True; other fields of (c) identical to the committed report: {'rows_checked': True, 'rows_priced_from_table': True, 'rows_priced_from_fallback': True, 'rows_without_pred_kcal': True, 'rows_without_pred_kcal_but_priced': True, 'carve_plane': True, 'failing_rows': True}
* (b) median [95 % interval] before [21.79705269643498, 5.700853381695881, 31.533572530014208] after [21.79705269643498, 5.700853381695881, 31.533572530014208]; largest plate difference before 2.220446049250313e-14 after 2.220446049250313e-14
* cache entries before 29 (sha256 2ed3ec1476457ab5) after 77 (sha256 a8d9e8c52e1ea438); names without a table row and without a cached answer after: none

  * fixed: s902016 gid 1 scored `potstickers`: stored 42.222557464239536, before 42.22255746423953, after 42.222557464239536
  * fixed: s902016 gid 2 scored `potstickers`: stored 50.62211448144298, before 50.62211448144297, after 50.62211448144298

## sealed

* every one of the 1320 rows of (c) was re-priced under its own name twice, with and without the shim: equal to the stored value before and after 1300; different from the stored value (table rows within 1e-9) and not changed by the shim 0; fixed by the shim (different before, equal after) 9; equal before and changed by the shim 0; changed by the shim and still different 0; rows without a stored kcal 11
* the rows the shim fixed are exactly the A1-tolerated rows of the committed report: True; other fields of (c) identical to the committed report: {'rows_checked': True, 'rows_priced_from_table': True, 'rows_priced_from_fallback': True, 'rows_without_pred_kcal': True, 'rows_without_pred_kcal_but_priced': True, 'carve_plane': True, 'failing_rows': True}
* (b) median [95 % interval] before [23.349851105167335, 20.723260419960642, 28.63039757249267] after [23.349851105167335, 20.723260419960642, 28.63039757249267]; largest plate difference before 4.263256414560601e-14 after 4.263256414560601e-14
* cache entries before 29 (sha256 2ed3ec1476457ab5) after 77 (sha256 a8d9e8c52e1ea438); names without a table row and without a cached answer after: none

  * fixed: s990031 gid 3 scored `potstickers`: stored 36.80682505100088, before 36.80682505100087, after 36.80682505100088
  * fixed: s990439 gid 2 scored `potstickers`: stored 43.43748222167677, before 43.43748222167676, after 43.43748222167677
  * fixed: s990439 gid 3 scored `potstickers`: stored 33.82366299113834, before 33.823662991138335, after 33.82366299113834
  * fixed: s990444 gid 1 scored `potstickers`: stored 30.102513832748844, before 30.10251383274884, after 30.102513832748844
  * fixed: s990456 gid 3 scored `potstickers`: stored 38.8502222867581, before 38.85022228675809, after 38.8502222867581
  * fixed: s990499 gid 3 scored `potstickers`: stored 58.67779451102781, before 58.677794511027805, after 58.67779451102781
  * fixed: s991408 gid 3 scored `potstickers`: stored 42.147882863620914, before 42.14788286362091, after 42.147882863620914
  * fixed: s991435 gid 4 scored `potstickers`: stored 29.31346353126177, before 29.313463531261768, after 29.31346353126177
  * fixed: s991467 gid 2 scored `potstickers`: stored 31.806185474010952, before 31.80618547401095, after 31.806185474010952
