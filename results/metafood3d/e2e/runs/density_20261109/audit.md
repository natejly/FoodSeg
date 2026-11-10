# Density audit, A orbit, non-bowl: 290 objects, 19 sheet-noise flagged

all: density APE median 22.8, mean 36.6; without flagged: median 20.3, mean 33.2

| kind | n | n noisy | density APE med/mean | mass APE med/mean | d_used/d_true median |
|---|---|---|---|---|---|
| pieces | 106 | 3 | 24.3 / 31.9 | 31.6 / 52.1 | 0.96 |
| pile | 59 | 10 | 33.5 / 50.4 | 34.2 / 92.8 | 0.74 |
| single | 51 | 3 | 5.8 / 42.0 | 13.1 / 39.3 | 1.03 |
| solid | 44 | 2 | 22.5 / 34.1 | 65.2 / 80.1 | 1.22 |
| puree | 24 | 1 | 13.1 / 16.2 | 18.2 / 29.6 | 0.96 |
| leaf | 3 | 0 | 67.6 / 57.2 | 85.3 / 85.4 | 1.68 |
| liquid | 3 | 0 | 12.0 / 16.6 | 52.6 / 48.6 | 1.12 |

| method | n | n noisy | density APE med/mean | mass APE med/mean | d_used/d_true median |
|---|---|---|---|---|---|
| synonym | 177 | 11 | 18.7 / 26.6 | 27.0 / 47.1 | 1.01 |
| exact | 76 | 8 | 21.4 / 51.1 | 31.1 / 83.9 | 0.99 |
| fuzzy | 26 | 0 | 43.0 / 64.6 | 65.2 / 97.1 | 1.32 |
| kind | 11 | 0 | 33.5 / 29.5 | 22.0 / 35.3 | 0.67 |

| kind_source | n | n noisy | density APE med/mean | mass APE med/mean | d_used/d_true median |
|---|---|---|---|---|---|
| table:synonym | 138 | 8 | 25.6 / 30.6 | 42.0 / 55.7 | 1.01 |
| table:exact | 67 | 8 | 20.1 / 42.3 | 22.3 / 82.6 | 0.96 |
| name | 51 | 3 | 5.8 / 42.0 | 13.1 / 39.3 | 1.03 |
| table:fuzzy | 23 | 0 | 38.9 / 46.5 | 59.1 / 87.7 | 1.17 |
| default | 11 | 0 | 33.5 / 29.5 | 22.0 / 35.3 | 0.67 |

| rule | n | n noisy | density APE med/mean | mass APE med/mean | d_used/d_true median |
|---|---|---|---|---|---|
| envelope_bulk | 236 | 16 | 25.6 / 35.1 | 38.9 / 65.1 | 0.98 |
| solid_material | 54 | 3 | 6.6 / 42.9 | 13.7 / 41.8 | 1.04 |

## worst 25 categories by median density APE (n>=1, noise-flagged objects dropped)

| category | n | name -> row (method) | kind | d_used | d_true med | APE med |
|---|---|---|---|---|---|---|
| Bagel | 3 | bagel -> bagel (exact) | single | 1.20 | 0.36 | 235 |
| Cinnamon_Roll | 3 | cinnamon roll -> cornbread (fuzzy) | single | 1.20 | 0.40 | 199 |
| Peanut butter and jelly sandwiches | 3 | peanut butter and jelly sandwiches -> burrito (fuzzy) | pieces | 0.80 | 0.36 | 122 |
| Chocolate | 2 | chocolate -> chocolate (exact) | solid | 1.30 | 0.64 | 104 |
| Muffin | 3 | muffin -> muffin (exact) | single | 1.25 | 0.62 | 101 |
| Bacon | 2 | bacon -> bacon (exact) | pieces | 0.80 | 0.41 | 94 |
| Edamame | 1 | edamame -> green peas (synonym) | pile | 0.68 | 0.35 | 92 |
| Tortilla_Chips | 1 | tortilla chips -> tortilla chips (exact) | pile | 0.11 | 0.80 | 86 |
| Nachos | 2 | nachos -> tortilla chips (synonym) | pile | 0.11 | 0.68 | 84 |
| Sandwich | 3 | sandwich -> burrito (synonym) | pieces | 0.80 | 0.44 | 83 |
| Tuna_salad | 2 | tuna salad -> tuna salad (exact) | pile | 0.87 | 0.48 | 81 |
| Hashbrown | 1 | hashbrown -> french fries (synonym) | pile | 0.35 | 1.50 | 77 |
| Peanuts | 2 | peanuts -> peanuts (exact) | pile | 0.62 | 0.38 | 69 |
| Cabbage | 3 | cabbage -> cabbage shredded (synonym) | leaf | 1.00 | 0.60 | 68 |
| Cookies | 3 | cookies -> chocolate (synonym) | solid | 1.30 | 0.81 | 60 |
| Chicken_Nugget | 3 | chicken nugget -> chicken piece (synonym) | solid | 1.05 | 0.67 | 58 |
| Brownies | 3 | brownies -> cake (synonym) | pieces | 0.50 | 1.15 | 57 |
| Chicken_breast | 3 | chicken breast -> chicken piece (synonym) | solid | 1.05 | 0.67 | 57 |
| Breaded_Fish | 3 | breaded fish -> fish fillet (fuzzy) | solid | 1.05 | 0.67 | 56 |
| Meatloaf | 2 | meatloaf -> cornbread (synonym) | pieces | 0.50 | 1.14 | 56 |
| Chicken_wings | 3 | chicken wings -> chicken piece (synonym) | solid | 1.05 | 0.72 | 46 |
| Cake | 3 | cake -> cake (exact) | pieces | 0.50 | 0.93 | 46 |
| French_toast | 2 | french toast -> cornbread (synonym) | pieces | 0.50 | 0.34 | 46 |
| Frankfurter_Sandwich | 3 | frankfurter sandwich -> burrito (fuzzy) | pieces | 0.80 | 0.56 | 44 |
| Crab cake | 3 | crab cake -> cake (fuzzy) | pieces | 0.50 | 0.87 | 43 |
