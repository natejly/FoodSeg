# Amendment A5.2, development check: Z, R and G do not move when the fallback is added

* cells: 762 before, 762 now; same keys: True; the 17 old columns are all there, in the same order: True; columns added: ['ZF_item', 'ZF_outcome', 'ZF_via', 'ZF_err', 'P_item', 'P_top', 'P_second'].
* cells with any changed old column: 0 (compared as text, so a number is identical only if its exact representation is).
* quantities of `val_compare.json`: 56 added, 0 changed or removed; other files identical: {'val_scene_status.csv': True, 'val_gt_clicks.csv': True}.

**Result: PASS.**
