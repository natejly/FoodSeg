# Lost GT items, SAM 3 masks (fs) vs GT masks (gt); sets ['gtrain', 'gval', 'v3train', 'v3val']

Failure = scored GT item not 'matched alone'; see eval/samlift_lost.py docstring for definitions.

Verification of the RUNMEAL_LEARNED.md section 2 columns (merged items = kept items covering >= 2 scored GT items):

| run | scenes | kept items | scored items (>= 1 scored GT) | orphan items | merged items | scored GT items | GT items with no kept item | GT items inside merged groups |
|---|---|---|---|---|---|---|---|---|
| fs (all sets) | 174 | 470 | 429 | 41 | 80 | 552 | 7 (1 dropped, 6 no lifted points, 0 other) | 196 |
| gt (all sets) | 820 | 2632 | 2614 | 18 | 81 | 2729 | 34 (23 dropped, 11 no lifted points, 0 other) | 162 |
| fs gtrain | 98 | 270 | 246 | 24 | 42 | 308 | 6 (1 dropped, 5 no lifted points, 0 other) | 98 |
| fs gval | 7 | 19 | 15 | 4 | 4 | 24 | 0 (0 dropped, 0 no lifted points, 0 other) | 13 |
| fs v3train | 39 | 106 | 103 | 3 | 22 | 138 | 0 (0 dropped, 0 no lifted points, 0 other) | 57 |
| fs v3val | 30 | 75 | 65 | 10 | 12 | 82 | 1 (0 dropped, 1 no lifted points, 0 other) | 28 |

### Overall

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| ALL | 552 | 349 | 196 | 1 | 6 | 0 | 36.8 | 173 |

### By GT source (nv3d = rigid asset, procedural_* = generated soft items)

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| nv3d | 300 | 185 | 112 | 0 | 3 | 0 | 38.3 | 89 |
| procedural_piece | 193 | 139 | 53 | 0 | 1 | 0 | 28.0 | 53 |
| procedural_topping | 36 | 13 | 20 | 1 | 2 | 0 | 63.9 | 20 |
| procedural_leaves | 23 | 12 | 11 | 0 | 0 | 0 | 47.8 | 11 |

### By GT volume

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| 1-5 mL | 17 | 8 | 8 | 0 | 1 | 0 | 52.9 | 6 |
| 5-20 mL | 73 | 39 | 29 | 1 | 4 | 0 | 46.6 | 29 |
| 20-50 mL | 125 | 62 | 62 | 0 | 1 | 0 | 50.4 | 47 |
| 50-100 mL | 98 | 74 | 24 | 0 | 0 | 0 | 24.5 | 20 |
| >100 mL | 239 | 166 | 73 | 0 | 0 | 0 | 30.5 | 71 |

### By contact (GT stacked flag)

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| stacked / touching (> 2 %) | 404 | 226 | 171 | 1 | 6 | 0 | 44.1 | 148 |
| isolated (touch <= 2 %) | 148 | 123 | 25 | 0 | 0 | 0 | 16.9 | 25 |

### By container

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| plate | 344 | 230 | 111 | 0 | 3 | 0 | 33.1 | 92 |
| bowl | 208 | 119 | 85 | 1 | 3 | 0 | 42.8 | 81 |

### By status of the same item in the GT-mask run

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| matched | 520 | 347 | 172 | 1 | 0 | 0 | 33.3 | 173 |
| merged | 24 | 2 | 22 | 0 | 0 | 0 | 91.7 | 0 |
| dropped | 5 | 0 | 2 | 0 | 3 | 0 | 100.0 | 0 |
| no lifted points | 3 | 0 | 0 | 0 | 3 | 0 | 100.0 | 0 |

### Split proxy: same-name orphan kept item in the scene

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| no same-name orphan | 526 | 328 | 191 | 1 | 6 | 0 | 37.6 | 170 |
| has same-name orphan in scene | 26 | 21 | 5 | 0 | 0 | 0 | 19.2 | 3 |

### By GT name (25 names with most failures)

| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |
|---|---|---|---|---|---|---|---|---|
| toast-with-strawberry-jam | 86 | 55 | 31 | 0 | 0 | 0 | 36.0 | 27 |
| crispy-pork-rib | 21 | 9 | 12 | 0 | 0 | 0 | 57.1 | 6 |
| chicken-wing | 17 | 8 | 9 | 0 | 0 | 0 | 52.9 | 9 |
| dal | 11 | 2 | 9 | 0 | 0 | 0 | 81.8 | 9 |
| costco-salad-sushi-roll-2 | 6 | 0 | 6 | 0 | 0 | 0 | 100.0 | 4 |
| cucumber-piece | 43 | 37 | 6 | 0 | 0 | 0 | 14.0 | 6 |
| stack-of-tofu-4pc | 10 | 4 | 6 | 0 | 0 | 0 | 60.0 | 4 |
| white rice | 32 | 26 | 6 | 0 | 0 | 0 | 18.8 | 6 |
| gravy | 5 | 0 | 5 | 0 | 0 | 0 | 100.0 | 5 |
| salad-chicken-strip | 7 | 2 | 2 | 0 | 3 | 0 | 71.4 | 2 |
| sour cream | 9 | 4 | 4 | 1 | 0 | 0 | 55.6 | 5 |
| costco-california-sushi-roll-2 | 4 | 0 | 4 | 0 | 0 | 0 | 100.0 | 2 |
| costco-salad-sushi-roll-3 | 4 | 0 | 4 | 0 | 0 | 0 | 100.0 | 4 |
| lettuce | 6 | 2 | 4 | 0 | 0 | 0 | 66.7 | 4 |
| veal-kebab-piece | 4 | 0 | 4 | 0 | 0 | 0 | 100.0 | 4 |
| chicken-leg | 7 | 4 | 3 | 0 | 0 | 0 | 42.9 | 3 |
| couscous | 8 | 5 | 3 | 0 | 0 | 0 | 37.5 | 3 |
| kale | 4 | 1 | 3 | 0 | 0 | 0 | 75.0 | 3 |
| melted cheese | 6 | 3 | 3 | 0 | 0 | 0 | 50.0 | 3 |
| nature-valley-granola-bar | 4 | 1 | 3 | 0 | 0 | 0 | 75.0 | 1 |
| pesto | 6 | 3 | 3 | 0 | 0 | 0 | 50.0 | 3 |
| roasted eggplant | 3 | 0 | 3 | 0 | 0 | 0 | 100.0 | 3 |
| salsa | 3 | 0 | 2 | 0 | 1 | 0 | 100.0 | 2 |
| chicken curry | 3 | 1 | 2 | 0 | 0 | 0 | 66.7 | 2 |
| costco-salad-sushi-roll-5 | 2 | 0 | 2 | 0 | 0 | 0 | 100.0 | 1 |

### Orphan kept items (cover no scored GT item)

41 orphans in 27 scenes; volume_ml median 6.5, p90 24.0, sum 452

By pipeline kind: leaf 21, pile 11, topping 5, solid 2, puree 2


By name (top 15): spinach (raw) 11, arugula 5, melted cheese 4, mixed greens 4, brown rice 3, food 3, corn 2, radicchio 1, white rice 1, penne in tomato sauce 1, costco california sushi roll 2 1, crispy pork rib 1, mac and cheese 1, yogurt 1, scrambled eggs 1
