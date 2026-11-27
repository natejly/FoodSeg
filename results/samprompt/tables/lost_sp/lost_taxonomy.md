# Lost GT items, SAM 3 masks (sp) vs GT masks (gt); sets ['gtrain', 'gval', 'v3train', 'v3val']

Failure = scored GT item not 'matched alone'; see eval/samlift_lost.py docstring for definitions.

Verification of the RUNMEAL_LEARNED.md section 2 columns (merged items = kept items covering >= 2 scored GT items):

| run | scenes | kept items | scored items (>= 1 scored GT) | orphan items | merged items | scored GT items | GT items with no kept item | GT items inside merged groups |
|---|---|---|---|---|---|---|---|---|
| sp (all sets) | 174 | 469 | 427 | 42 | 83 | 552 | 9 (1 dropped, 8 no lifted points, 0 other) | 199 |
| gt (all sets) | 820 | 2632 | 2614 | 18 | 81 | 2729 | 34 (23 dropped, 11 no lifted points, 0 other) | 162 |
| sp gtrain | 98 | 264 | 240 | 24 | 45 | 308 | 8 (1 dropped, 7 no lifted points, 0 other) | 105 |
| sp gval | 7 | 19 | 15 | 4 | 4 | 24 | 0 (0 dropped, 0 no lifted points, 0 other) | 13 |
| sp v3train | 39 | 112 | 108 | 4 | 20 | 138 | 0 (0 dropped, 0 no lifted points, 0 other) | 50 |
| sp v3val | 30 | 74 | 64 | 10 | 14 | 82 | 1 (0 dropped, 1 no lifted points, 0 other) | 31 |

### Overall

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| ALL | 552 | 344 | 199 | 1 | 8 | 0 | 37.7 | 176 |

### By GT source (nv3d = rigid asset, procedural_* = generated soft items)

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| nv3d | 300 | 188 | 109 | 0 | 3 | 0 | 37.3 | 84 |
| procedural_piece | 193 | 132 | 59 | 0 | 2 | 0 | 31.6 | 60 |
| procedural_topping | 36 | 11 | 21 | 1 | 3 | 0 | 69.4 | 22 |
| procedural_leaves | 23 | 13 | 10 | 0 | 0 | 0 | 43.5 | 10 |

### By GT volume

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| 1-5 mL | 17 | 8 | 7 | 0 | 2 | 0 | 52.9 | 6 |
| 5-20 mL | 73 | 35 | 32 | 1 | 5 | 0 | 52.1 | 31 |
| 20-50 mL | 125 | 63 | 61 | 0 | 1 | 0 | 49.6 | 46 |
| 50-100 mL | 98 | 70 | 28 | 0 | 0 | 0 | 28.6 | 24 |
| >100 mL | 239 | 168 | 71 | 0 | 0 | 0 | 29.7 | 69 |

### By contact (GT stacked flag)

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| stacked / touching (> 2 %) | 404 | 219 | 176 | 1 | 8 | 0 | 45.8 | 153 |
| isolated (touch <= 2 %) | 148 | 125 | 23 | 0 | 0 | 0 | 15.5 | 23 |

### By container

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| plate | 344 | 226 | 113 | 0 | 5 | 0 | 34.3 | 94 |
| bowl | 208 | 118 | 86 | 1 | 3 | 0 | 43.3 | 82 |

### By status of the same item in the GT-mask run

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| matched | 520 | 344 | 173 | 1 | 2 | 0 | 33.8 | 176 |
| merged | 24 | 0 | 24 | 0 | 0 | 0 | 100.0 | 0 |
| dropped | 5 | 0 | 2 | 0 | 3 | 0 | 100.0 | 0 |
| no lifted points | 3 | 0 | 0 | 0 | 3 | 0 | 100.0 | 0 |

### Split proxy: same-name orphan kept item in the scene

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| no same-name orphan | 527 | 322 | 196 | 1 | 8 | 0 | 38.9 | 173 |
| has same-name orphan in scene | 25 | 22 | 3 | 0 | 0 | 0 | 12.0 | 3 |

### By GT name (25 names with most failures)

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| toast-with-strawberry-jam | 86 | 59 | 27 | 0 | 0 | 0 | 31.4 | 23 |
| crispy-pork-rib | 21 | 8 | 13 | 0 | 0 | 0 | 61.9 | 7 |
| chicken-wing | 17 | 8 | 9 | 0 | 0 | 0 | 52.9 | 9 |
| cucumber-piece | 43 | 34 | 9 | 0 | 0 | 0 | 20.9 | 7 |
| dal | 11 | 2 | 9 | 0 | 0 | 0 | 81.8 | 9 |
| white rice | 32 | 24 | 8 | 0 | 0 | 0 | 25.0 | 8 |
| costco-salad-sushi-roll-2 | 6 | 0 | 6 | 0 | 0 | 0 | 100.0 | 4 |
| sour cream | 9 | 3 | 4 | 1 | 1 | 0 | 66.7 | 6 |
| stack-of-tofu-4pc | 10 | 4 | 6 | 0 | 0 | 0 | 60.0 | 4 |
| gravy | 5 | 0 | 5 | 0 | 0 | 0 | 100.0 | 5 |
| salad-chicken-strip | 7 | 2 | 2 | 0 | 3 | 0 | 71.4 | 2 |
| corn | 12 | 8 | 4 | 0 | 0 | 0 | 33.3 | 4 |
| costco-california-sushi-roll-2 | 4 | 0 | 4 | 0 | 0 | 0 | 100.0 | 2 |
| costco-salad-sushi-roll-3 | 4 | 0 | 4 | 0 | 0 | 0 | 100.0 | 4 |
| lettuce | 6 | 2 | 4 | 0 | 0 | 0 | 66.7 | 4 |
| veal-kebab-piece | 4 | 0 | 4 | 0 | 0 | 0 | 100.0 | 4 |
| congee | 5 | 2 | 3 | 0 | 0 | 0 | 60.0 | 3 |
| couscous | 8 | 5 | 3 | 0 | 0 | 0 | 37.5 | 3 |
| curry sauce | 3 | 0 | 2 | 0 | 1 | 0 | 100.0 | 1 |
| lentil stew | 4 | 1 | 3 | 0 | 0 | 0 | 75.0 | 3 |
| melted cheese | 6 | 3 | 3 | 0 | 0 | 0 | 50.0 | 3 |
| nature-valley-granola-bar | 4 | 1 | 3 | 0 | 0 | 0 | 75.0 | 1 |
| refried beans | 5 | 2 | 2 | 0 | 1 | 0 | 60.0 | 3 |
| roasted eggplant | 3 | 0 | 3 | 0 | 0 | 0 | 100.0 | 3 |
| salsa | 3 | 0 | 2 | 0 | 1 | 0 | 100.0 | 2 |

### Orphan kept items (cover no scored GT item)

42 orphans in 28 scenes; volume_ml median 6.5, p90 23.6, sum 453

By pipeline kind: leaf 22, pile 13, topping 4, solid 2, puree 1


By name (top 15): spinach (raw) 12, arugula 5, mixed greens 5, food 4, brown rice 3, melted cheese 3, corn 2, cucumber piece 1, white rice 1, penne in tomato sauce 1, crispy pork rib 1, black beans 1, mac and cheese 1, yogurt 1, meatloaf 1
