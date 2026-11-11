### all, all non-bowl objects (n=290)

| configuration | median / mean / p90 APE % | median signed % |
|---|---|---|
| pipeline (pipeline volume, predicted name, table) | 19.9 / 33.0 / 70 | +0.3 |
| oracle name only | 19.3 / 30.3 / 63 | +2.1 |
| oracle volume only (pred name) | 17.7 / 29.4 / 64 | -2.6 |
| oracle volume + oracle name = density-table error | 14.6 / 24.7 / 53 | -1.8 |
| oracle density only (pipeline volume x true density) = volume error | 4.1 / 16.1 / 33 | +2.8 |
| all three oracles | 0 | 0 |

### all, GT-density-plausible objects (0.15 <= weight/volume <= 1.6) (n=282)

| configuration | median / mean / p90 APE % | median signed % |
|---|---|---|
| pipeline (pipeline volume, predicted name, table) | 19.4 / 30.1 / 64 | +0.4 |
| oracle name only | 18.6 / 27.1 / 56 | +2.5 |
| oracle volume only (pred name) | 16.7 / 26.2 / 59 | -2.3 |
| oracle volume + oracle name = density-table error | 14.2 / 21.4 / 47 | -0.9 |
| oracle density only (pipeline volume x true density) = volume error | 3.9 / 13.2 / 31 | +2.5 |
| all three oracles | 0 | 0 |

### all: share of Var[ln(m_pipe / m_GT)] (Cov(component, total) / Var(total); sums to 1)

| component | std of ln | share |
|---|---|---|
| pipeline volume | 0.228 | 5 % |
| pipeline name -> density | 0.331 | 40 % |
| density table at oracle name/volume | 0.399 | 55 % |
| total | 0.477 | 100 % |

### all plausible: share of Var[ln(m_pipe / m_GT)] (Cov(component, total) / Var(total); sums to 1)

| component | std of ln | share |
|---|---|---|
| pipeline volume | 0.190 | 8 % |
| pipeline name -> density | 0.334 | 51 % |
| density table at oracle name/volume | 0.311 | 42 % |
| total | 0.423 | 100 % |

[all] table error: between-category share of SS 62 % (bias, fixable by an entry), within 38 % (spread); RMS table error 40 %; pooled within-category sd(ln d_true) 0.305 (n=290, k=101); floor LOO-category-mean density APE median/mean 10.4/26.7, in-sample 6.8/17.5
[plausible] table error: between-category share of SS 70 % (bias, fixable by an entry), within 30 % (spread); RMS table error 31 %; pooled within-category sd(ln d_true) 0.212 (n=282, k=101); floor LOO-category-mean density APE median/mean 9.9/18.9, in-sample 6.4/11.9

### kcal, all

| configuration | n | median / mean / p90 kcal APE % | median signed % |
|---|---|---|---|
| pipeline: predicted name, pipeline volume | 284 | 29.7 / 55.4 / 88 | -1.7 |
| oracle name, pipeline volume | 281 | 25.9 / 36.6 / 69 | +0.1 |
| oracle name, oracle mass (true weight x FNDDS(name)) = nutrient-lookup floor | 281 | 2.6 / 12.1 / 34 | +0.0 |
| oracle name, density table only (oracle volume) | 281 | 19.3 / 31.6 / 64 | -2.6 |

| category | n | kind | table row | d table | d true (geo mean) | within-cat sd ln d | table bias % | spread % | implausible GT |
|---|---|---|---|---|---|---|---|---|---|
| Apple | 3 | single | USDA FoodData Central SR | 0.85 | 0.82 | 0.05 | +4 | 5 | 0 |
| Applesauce | 3 | puree | USDA FoodData Central SR | 1.03 | 0.99 | 0.10 | +4 | 10 | 0 |
| Asparagus | 2 | pieces | USDA FoodData Central SR | 0.53 | 0.51 | 0.16 | +4 | 18 | 0 |
| Avocado | 3 | single | USDA FoodData Central SR | 1.00 | 0.99 | 0.02 | +1 | 2 | 0 |
| Bacon | 3 | pieces | Author estimate from foo | 0.80 | 0.49 | 0.29 | +64 | 34 | 0 |
| Bagel | 3 | pieces | Author estimate from foo | 0.45 | 0.35 | 0.05 | +29 | 6 | 0 |
| Baked_Potato | 3 | single | USDA FoodData Central SR | 1.08 | 0.95 | 0.04 | +14 | 4 | 0 |
| Banana | 3 | single | USDA FoodData Central SR | 0.98 | 0.93 | 0.01 | +6 | 1 | 0 |
| Beans | 3 | pile | USDA FoodData Central SR | 0.73 | 0.83 | 0.24 | -13 | 27 | 0 |
| Bell Pepper | 3 | pieces | USDA FoodData Central SR | 0.63 | 0.58 | 0.11 | +9 | 12 | 0 |
| Biscuits | 3 | pieces | Author estimate from foo | 0.40 | 0.42 | 0.05 | -4 | 5 | 0 |
| Breaded_Fish | 3 | solid | Author estimate: breaded | 0.74 | 0.69 | 0.08 | +7 | 8 | 0 |
| Broccoli | 3 | pieces | USDA FoodData Central SR | 0.66 | 0.62 | 0.02 | +6 | 2 | 0 |
| Brownies | 3 | pieces | FSANZ AUSNUT 2023 Food m | 0.74 | 1.08 | 0.13 | -31 | 14 | 0 |
| Burger | 3 | pieces | USDA FoodData Central SR | 0.57 | 0.51 | 0.11 | +13 | 12 | 0 |
| Burrito | 3 | pieces | Author estimate from foo | 0.80 | 0.93 | 0.06 | -14 | 6 | 0 |
| Cabbage | 3 | pieces | USDA FoodData Central SR | 0.63 | 0.64 | 0.13 | -1 | 14 | 0 |
| Cake | 3 | pieces | FAO/INFOODS Density Data | 0.41 | 0.92 | 0.12 | -55 | 12 | 0 |
| Carrot | 3 | single | USDA FoodData Central SR | 1.05 | 1.12 | 0.32 | -6 | 38 | 0 |
| Cauliflower | 3 | pieces | USDA FoodData Central SR | 0.52 | 0.74 | 0.19 | -29 | 20 | 0 |
| Cereal bars | 3 | pile | USDA FoodData Central SR | 0.52 | 0.66 | 0.43 | -22 | 54 | 0 |
| Chicken_Nugget | 3 | solid | Author estimate: breaded | 0.74 | 0.70 | 0.16 | +5 | 17 | 0 |
| Chicken_breast | 3 | solid | Author estimate from foo | 0.91 | 0.65 | 0.30 | +41 | 35 | 0 |
| Chicken_tender | 3 | solid | Author estimate: breaded | 0.74 | 0.91 | 0.04 | -19 | 5 | 0 |
| Chicken_thighs | 3 | solid | Author estimate from foo | 0.91 | 0.83 | 0.03 | +10 | 3 | 0 |
| Chicken_wings | 3 | solid | Author estimate: breaded | 0.74 | 0.70 | 0.06 | +6 | 6 | 0 |
| Chocolate | 3 | solid | Author estimate from foo | 1.13 | 0.76 | 0.30 | +50 | 35 | 0 |
| Cinnamon_Roll | 3 | pieces | FAO/INFOODS Density Data | 0.43 | 0.40 | 0.03 | +9 | 3 | 0 |
| Coleslaw | 3 | pile | USDA FoodData Central SR | 0.81 | 0.87 | 0.45 | -8 | 57 | 0 |
| Cookies | 3 | pieces | Apparent densities of ba | 0.60 | 0.79 | 0.06 | -24 | 6 | 0 |
| Corn dog | 3 | pieces | Author estimate from foo | 0.80 | 0.69 | 0.10 | +16 | 10 | 0 |
| Corn_Stick | 3 | pieces | FAO/INFOODS Density Data | 0.43 | 0.92 | 0.00 | -53 | 0 | 0 |
| Cottage cheese | 3 | puree | USDA FoodData Central SR | 0.89 | 1.00 | 0.05 | -11 | 5 | 0 |
| Crab | 2 | pile | USDA FoodData Central SR | 0.57 | 0.65 | 0.35 | -12 | 42 | 0 |
| Crab cake | 3 | pieces | FSANZ AUSNUT 2023 Food m | 1.00 | 0.82 | 0.14 | +22 | 15 | 0 |
| Croissant | 3 | pieces | Author estimate from foo | 0.25 | 0.27 | 0.05 | -8 | 5 | 0 |
| Cucumber | 3 | single | USDA FoodData Central SR | 1.00 | 1.02 | 0.02 | -1 | 2 | 0 |
| Doughnut | 3 | pieces | FAO/INFOODS Density Data | 0.43 | 0.40 | 0.18 | +8 | 20 | 0 |
| Edamame | 1 | pile | USDA FoodData Central SR | 0.68 | 0.35 | nan | +92 | nan | 0 |
| Egg | 3 | single | Author estimate from foo | 1.03 | 0.83 | 0.30 | +24 | 35 | 0 |
| Falafel | 3 | pieces | Author estimate from foo | 0.80 | 0.89 | 0.02 | -10 | 2 | 0 |
| Frankfurter_Sandwich | 3 | pieces | Author estimate from foo | 0.50 | 0.46 | 0.31 | +8 | 37 | 0 |
| French_Fry | 3 | pile | Author estimate from foo | 0.35 | 0.27 | 0.15 | +30 | 16 | 0 |
| French_toast | 3 | pieces | FAO/INFOODS Density Data | 0.43 | 0.40 | 0.28 | +7 | 32 | 0 |
| Fried_egg | 3 | single | Author estimate from foo | 1.03 | 4.27 | 1.24 | -76 | 247 | 2 |
| Fried_rice | 3 | pile | Author estimate from foo | 0.68 | 0.45 | 0.59 | +52 | 80 | 0 |
| Grapes | 3 | pile | USDA FoodData Central SR | 0.64 | 0.89 | 0.16 | -28 | 17 | 0 |
| Green_beans | 3 | pieces | USDA FoodData Central SR | 0.53 | 0.38 | 0.37 | +40 | 44 | 0 |
| Guacamole | 3 | puree | USDA FoodData Central SR | 0.97 | 0.91 | 0.15 | +6 | 16 | 0 |
| Gyoza | 3 | pieces | Author estimate from foo | 0.80 | 0.63 | 0.24 | +26 | 27 | 0 |
| Hashbrown | 3 | pieces | USDA FoodData Central SR | 0.61 | 1.29 | 0.96 | -52 | 160 | 1 |
| Ice_cream | 3 | puree | https://fdc.nal.usda.gov | 0.56 | 0.69 | 0.03 | -19 | 3 | 0 |
| Kiwi | 3 | single | USDA FoodData Central SR | 1.00 | 1.01 | 0.01 | -1 | 1 | 0 |
| Lasagna | 3 | pile | USDA FoodData Central SR | 0.96 | 0.55 | 1.25 | +74 | 248 | 1 |
| Lobster | 2 | pile | USDA FoodData Central SR | 0.57 | 0.61 | 0.15 | -7 | 16 | 0 |
| Mac | 3 | pile | USDA FoodData Central SR | 0.58 | 0.90 | 0.33 | -36 | 39 | 0 |
| Mango | 3 | single | USDA FoodData Central SR | 1.00 | 0.98 | 0.03 | +2 | 3 | 0 |
| Mashed_Potato | 3 | puree | USDA FoodData Central SR | 0.89 | 1.06 | 0.04 | -16 | 4 | 0 |
| Meatloaf | 3 | solid | Author estimate from foo | 0.92 | 1.59 | 0.57 | -42 | 77 | 1 |
| Melons | 3 | pieces | USDA FoodData Central SR | 0.68 | 0.89 | 0.22 | -24 | 24 | 0 |
| Muffin | 3 | pieces | Author estimate from foo | 0.40 | 0.62 | 0.05 | -35 | 5 | 0 |
| Nachos | 3 | pile | FAO/INFOODS Density Data | 0.60 | 0.81 | 0.33 | -26 | 39 | 0 |
| Nutrition bars | 3 | solid | Author estimate from foo | 1.13 | 1.17 | 0.01 | -3 | 1 | 0 |
| Omelet | 3 | puree | USDA FoodData Central SR | 0.93 | 0.84 | 0.05 | +11 | 5 | 0 |
| Onion | 3 | pieces | USDA FoodData Central SR | 0.68 | 0.80 | 0.24 | -15 | 27 | 0 |
| Pancake | 3 | pieces | FAO/INFOODS Density Data | 0.43 | 0.51 | 0.22 | -15 | 25 | 0 |
| Papaya | 3 | pieces | USDA FoodData Central SR | 0.65 | 0.91 | 0.02 | -29 | 2 | 0 |
| Pasta_mixed_dishes | 3 | pile | FAO/INFOODS Density Data | 0.68 | 0.81 | 0.08 | -16 | 8 | 0 |
| Peach | 3 | single | USDA FoodData Central SR | 1.00 | 0.97 | 0.05 | +3 | 5 | 0 |
| Peanut butter and jelly sandwiches | 3 | pieces | Author estimate from foo | 0.50 | 0.35 | 0.07 | +41 | 8 | 0 |
| Peanuts | 3 | pile | USDA FoodData Central SR | 0.62 | 0.54 | 0.66 | +15 | 93 | 0 |
| Pie | 3 | pieces | FSANZ AUSNUT 2023 Food m | 0.79 | 0.73 | 0.14 | +8 | 15 | 0 |
| Pineapple | 3 | pieces | USDA FoodData Central SR | 0.70 | 0.99 | 0.15 | -30 | 17 | 0 |
| Pizza | 3 | pieces | Author estimate from foo | 0.55 | 0.63 | 0.40 | -13 | 49 | 0 |
| Pork_Chop | 3 | solid | Author estimate from foo | 0.92 | 1.05 | 0.03 | -12 | 3 | 0 |
| Pork_Rib | 2 | solid | Author estimate from foo | 0.92 | 1.21 | 0.13 | -24 | 14 | 0 |
| Pudding | 3 | puree | USDA FoodData Central SR | 1.04 | 1.05 | 0.52 | -1 | 68 | 1 |
| Quesadilla | 3 | pieces | FSANZ AUSNUT 2023 Food m | 0.60 | 0.77 | 0.02 | -22 | 2 | 0 |
| Quickbread | 3 | pieces | FSANZ AUSNUT 2023 Food m | 0.61 | 0.56 | 0.03 | +9 | 3 | 0 |
| Rice | 3 | pile | USDA FoodData Central SR | 0.67 | 1.10 | 0.50 | -39 | 64 | 1 |
| Salmon_Grill | 3 | solid | Author estimate from foo | 0.91 | 1.10 | 0.01 | -17 | 1 | 0 |
| Sandwich | 3 | pieces | Author estimate from foo | 0.50 | 0.40 | 0.31 | +24 | 37 | 0 |
| Sausages | 3 | single | Author estimate from foo | 1.00 | 1.01 | 0.06 | -1 | 6 | 0 |
| Shrimp | 1 | pieces | USDA FoodData Central SR | 0.54 | 0.40 | nan | +36 | nan | 0 |
| Soup | 3 | liquid | USDA FoodData Central SR | 1.02 | 0.88 | 0.10 | +16 | 10 | 0 |
| Steak | 3 | solid | Author estimate from foo | 0.92 | 1.42 | 0.61 | -35 | 84 | 1 |
| Stew_Beef | 3 | solid | Author estimate from foo | 0.92 | 0.97 | 0.29 | -5 | 33 | 0 |
| Strawberry | 3 | pile | USDA FoodData Central SR | 0.61 | 0.86 | 0.03 | -29 | 3 | 0 |
| Sushi | 3 | pieces | Author estimate from foo | 0.95 | 0.86 | 0.01 | +11 | 1 | 0 |
| Sweet Potato | 3 | single | USDA FoodData Central SR | 1.10 | 1.06 | 0.02 | +4 | 2 | 0 |
| Taco | 3 | pieces | Author estimate from foo | 0.80 | 0.80 | 0.13 | -0 | 14 | 0 |
| Tofu | 2 | pieces | USDA FoodData Central SR | 1.05 | 0.95 | 0.04 | +10 | 4 | 0 |
| Tomato | 3 | single | USDA FoodData Central SR | 1.00 | 1.10 | 0.02 | -9 | 2 | 0 |
| Tomato_slice | 2 | pieces | USDA FoodData Central SR | 0.76 | 0.98 | 0.10 | -22 | 10 | 0 |
| Tortilla | 2 | pieces | Author estimate from foo | 0.50 | 0.44 | 0.16 | +13 | 18 | 0 |
| Tortilla_Chips | 1 | pile | USDA FoodData Central SR | 0.11 | 0.80 | nan | -86 | nan | 0 |
| Tuna_salad | 3 | pile | USDA FoodData Central SR | 0.87 | 0.59 | 0.37 | +47 | 45 | 0 |
| Waffle | 3 | pieces | FAO/INFOODS Density Data | 0.43 | 0.54 | 0.29 | -19 | 34 | 0 |
| Whole_Chicken | 3 | solid | Author estimate from foo | 0.91 | 0.89 | 0.04 | +3 | 4 | 0 |
| Yeast_bread | 3 | pieces | Author estimate from foo | 0.28 | 0.28 | 0.12 | +1 | 13 | 0 |
| Yogurt | 3 | puree | USDA FoodData Central SR | 1.04 | 0.93 | 0.24 | +11 | 27 | 0 |
