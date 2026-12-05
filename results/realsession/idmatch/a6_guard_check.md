# Amendment A6, development check: the registered matcher with the guard against the unguarded matcher

Old = the development comparison made with the unguarded matcher (the committed files), new = the same comparison with the guard of A6 (`realsession_guard`). Compared as text, so a number is identical only if its exact representation is.

* Scenes per order: {'automatic': 95, 'masks-first': 95}; the unguarded matcher raised on 2: automatic / s992241 (math domain error); masks-first / s992228 (math domain error).
* **(i)** previously scoring scenes: 188 (scene x order); their cells: 753 of 753 identical in every column. Scenes with any changed cell: ['automatic / s992241', 'masks-first / s992228']; columns that changed: ['R_err', 'R_item', 'route_R_vs_G']; the changed scenes are exactly the ones that raised: True.
* Statistics of populations A and B and every other summary quantity outside population C: 0 difference(s); population C (all scenes): 69 quantities changed (R gives items on the scenes that raised). Files identical: {'val_scene_status.csv': True, 'val_gt_clicks.csv': True}.
* **(ii)** the scenes that raised now score:

  * automatic / s992241: 13 items in the run; registered item for 4 of 4 scored foods now (before: 0); flagged items: 13 (cookie, -0.4257 mL, extra); 12 (toast, -0.6655 mL, extra); 11 (toast, -1.2864 mL, extra).
  * masks-first / s992228: 12 items in the run; registered item for 5 of 5 scored foods now (before: 0); flagged items: 16 (dark chocolate candy with nuts, -0.0929 mL, extra).

All flagged items of the run files (both orders): 5.

| order | scene | in A / B | items in the run | item | name | volume mL | R | G | Z |
|---|---|---|---|---|---|---|---|---|---|
| masks-first | s992223 | no / no | 11 | 4 | tomato slice | 0.0000 | matched by name | G's item of a food | matched by region |
| masks-first | s992228 | no / no | 12 | 16 | dark chocolate candy with nuts | -0.0929 | extra | extra | extra |
| automatic | s992241 | no / no | 13 | 13 | cookie | -0.4257 | extra | extra | extra |
| automatic | s992241 | no / no | 13 | 12 | toast | -0.6655 | extra | extra | extra |
| automatic | s992241 | no / no | 13 | 11 | toast | -1.2864 | extra | extra | extra |

**Result: PASS.**
