# Lost GT items, SAM 3 masks (default) vs GT masks (gt); sets ['gtrain', 'gval', 'v3train', 'v3val']

Failure = scored GT item not 'matched alone'; see eval/samlift_lost.py docstring for definitions.

Verification of the RUNMEAL_LEARNED.md section 2 columns (merged items = kept items covering >= 2 scored GT items):

| run | scenes | kept items | scored items (>= 1 scored GT) | orphan items | merged items | scored GT items | GT items with no kept item | GT items inside merged groups |
|---|---|---|---|---|---|---|---|---|
| default (all sets) | 174 | 449 | 420 | 29 | 91 | 552 | 9 (2 dropped, 7 no lifted points, 0 other) | 214 |
| gt (all sets) | 820 | 2632 | 2614 | 18 | 81 | 2729 | 34 (23 dropped, 11 no lifted points, 0 other) | 162 |
| default gtrain | 98 | 253 | 235 | 18 | 49 | 308 | 8 (2 dropped, 6 no lifted points, 0 other) | 114 |
| default gval | 7 | 19 | 16 | 3 | 4 | 24 | 0 (0 dropped, 0 no lifted points, 0 other) | 12 |
| default v3train | 39 | 109 | 108 | 1 | 22 | 138 | 0 (0 dropped, 0 no lifted points, 0 other) | 52 |
| default v3val | 30 | 68 | 61 | 7 | 16 | 82 | 1 (0 dropped, 1 no lifted points, 0 other) | 36 |

### Overall

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| ALL | 552 | 329 | 214 | 2 | 7 | 0 | 40.4 | 191 |

### By GT source (nv3d = rigid asset, procedural_* = generated soft items)

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| nv3d | 300 | 174 | 123 | 0 | 3 | 0 | 42.0 | 98 |
| procedural_piece | 193 | 133 | 58 | 1 | 1 | 0 | 31.1 | 59 |
| procedural_topping | 36 | 10 | 22 | 1 | 3 | 0 | 72.2 | 23 |
| procedural_leaves | 23 | 12 | 11 | 0 | 0 | 0 | 47.8 | 11 |

### By GT volume

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| 1-5 mL | 17 | 6 | 9 | 1 | 1 | 0 | 64.7 | 8 |
| 5-20 mL | 73 | 33 | 34 | 1 | 5 | 0 | 54.8 | 33 |
| 20-50 mL | 125 | 56 | 68 | 0 | 1 | 0 | 55.2 | 53 |
| 50-100 mL | 98 | 71 | 27 | 0 | 0 | 0 | 27.6 | 23 |
| >100 mL | 239 | 163 | 76 | 0 | 0 | 0 | 31.8 | 74 |

### By contact (GT stacked flag)

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| stacked / touching (> 2 %) | 404 | 206 | 190 | 1 | 7 | 0 | 49.0 | 166 |
| isolated (touch <= 2 %) | 148 | 123 | 24 | 1 | 0 | 0 | 16.9 | 25 |

### By container

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| plate | 344 | 221 | 118 | 2 | 3 | 0 | 35.8 | 99 |
| bowl | 208 | 108 | 96 | 0 | 4 | 0 | 48.1 | 92 |

### By status of the same item in the GT-mask run

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| matched | 520 | 329 | 188 | 2 | 1 | 0 | 36.7 | 191 |
| merged | 24 | 0 | 24 | 0 | 0 | 0 | 100.0 | 0 |
| dropped | 5 | 0 | 2 | 0 | 3 | 0 | 100.0 | 0 |
| no lifted points | 3 | 0 | 0 | 0 | 3 | 0 | 100.0 | 0 |

### Split proxy: same-name orphan kept item in the scene

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| no same-name orphan | 533 | 313 | 211 | 2 | 7 | 0 | 41.3 | 188 |
| has same-name orphan in scene | 19 | 16 | 3 | 0 | 0 | 0 | 15.8 | 3 |

### By GT name (25 names with most failures)

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| toast-with-strawberry-jam | 86 | 54 | 32 | 0 | 0 | 0 | 37.2 | 28 |
| crispy-pork-rib | 21 | 7 | 14 | 0 | 0 | 0 | 66.7 | 8 |
| chicken-wing | 17 | 5 | 12 | 0 | 0 | 0 | 70.6 | 12 |
| cucumber-piece | 43 | 34 | 9 | 0 | 0 | 0 | 20.9 | 7 |
| dal | 11 | 2 | 9 | 0 | 0 | 0 | 81.8 | 9 |
| sour cream | 9 | 2 | 5 | 1 | 1 | 0 | 77.8 | 7 |
| white rice | 32 | 25 | 7 | 0 | 0 | 0 | 21.9 | 7 |
| costco-salad-sushi-roll-2 | 6 | 0 | 6 | 0 | 0 | 0 | 100.0 | 4 |
| salad-chicken-strip | 7 | 1 | 3 | 0 | 3 | 0 | 85.7 | 3 |
| gravy | 5 | 0 | 5 | 0 | 0 | 0 | 100.0 | 5 |
| lettuce | 6 | 1 | 5 | 0 | 0 | 0 | 83.3 | 5 |
| stack-of-tofu-4pc | 10 | 5 | 5 | 0 | 0 | 0 | 50.0 | 3 |
| costco-california-sushi-roll-2 | 4 | 0 | 4 | 0 | 0 | 0 | 100.0 | 2 |
| costco-salad-sushi-roll-3 | 4 | 0 | 4 | 0 | 0 | 0 | 100.0 | 4 |
| melted cheese | 6 | 2 | 4 | 0 | 0 | 0 | 66.7 | 4 |
| veal-kebab-piece | 4 | 0 | 4 | 0 | 0 | 0 | 100.0 | 4 |
| chicken-leg | 7 | 4 | 3 | 0 | 0 | 0 | 42.9 | 3 |
| costco-shrimp-sushi-roll-2 | 6 | 3 | 3 | 0 | 0 | 0 | 50.0 | 3 |
| couscous | 8 | 5 | 3 | 0 | 0 | 0 | 37.5 | 3 |
| curry sauce | 3 | 0 | 2 | 0 | 1 | 0 | 100.0 | 1 |
| half-bread-loaf | 6 | 3 | 3 | 0 | 0 | 0 | 50.0 | 3 |
| nature-valley-granola-bar | 4 | 1 | 3 | 0 | 0 | 0 | 75.0 | 1 |
| pesto | 6 | 3 | 3 | 0 | 0 | 0 | 50.0 | 3 |
| salsa | 3 | 0 | 2 | 0 | 1 | 0 | 100.0 | 2 |
| roasted eggplant | 3 | 1 | 2 | 0 | 0 | 0 | 66.7 | 2 |

### Orphan kept items (cover no scored GT item)

29 orphans in 22 scenes; volume_ml median 4.9, p90 26.0, sum 326

By pipeline kind: leaf 15, pile 9, puree 2, pieces 1, topping 1, solid 1


By name (top 15): spinach (raw) 9, arugula 4, food 3, brown rice 2, white rice 2, radicchio 1, cucumber piece 1, mixed vegetables 1, mixed greens 1, hummus 1, corn 1, yogurt 1, melted cheese 1, meatloaf 1
