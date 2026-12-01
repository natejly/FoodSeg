Stage test: 77 scenes, answers for 139 groups, small = GT <= 33.8 mL (all-dev tercile)

### TEST, GT masks: per-item strict median APE

| arm | n | median APE [95 % CI] | change vs G0 [CI] | % < 10 | bowl | plate | stacked | touching | isolated | small |
|---|---|---|---|---|---|---|---|---|---|---|
| G0 | 288 | **24.6** [20.8, 28.2] |  | 24 | 27.3 (110) | 21.6 (178) | 25.8 (164) | 36.8 (108) | 21.2 (88) | 30.0 (125) |
| G1 | 288 | **30.6** [27.9, 35.8] | +6.1 [+1.9, +11.6] | 18 | 36.6 (110) | 28.6 (178) | 38.8 (164) | 42.4 (108) | 28.1 (88) | 37.5 (125) |
| GT shares | 288 | **19.7** [15.3, 23.5] | -4.8 [-9.4, -0.7] | 24 | 29.4 (110) | 17.3 (178) | 19.9 (164) | 20.2 (108) | 19.8 (88) | 20.6 (125) |
| G2 (w=0.4) | 288 | **24.4** [21.3, 27.6] | -0.2 [-3.2, +2.7] | 26 | 31.1 (110) | 18.9 (178) | 27.0 (164) | 34.6 (108) | 20.7 (88) | 31.2 (125) |

By group (items in groups with >= 2 scored members; median APE, change vs G0 paired, n items):

| arm | size 2 | size 3 | size >= 4 | identical items | mixed items | size >= 3 mixed |
|---|---|---|---|---|---|---|
| G0 | 22.4 (24) | 20.0 (57) | 27.2 (190) |  | 25.7 (269) | 25.7 (247) |
| G1 | 22.5 (24) +0.2 [-50.0, +15.1] | 32.4 (57) +12.4 [-0.0, +23.6] | 34.8 (190) +7.6 [+1.5, +15.9] |  | 32.6 (269) +6.8 [+2.0, +13.4] | 34.8 (247) +9.0 [+3.2, +16.3] |
| GT shares | 10.6 (24) -11.8 [-56.0, -0.0] | 18.0 (57) -2.0 [-14.8, +2.5] | 20.6 (190) -6.6 [-12.0, +1.9] |  | 19.2 (269) -6.5 [-11.1, -1.0] | 20.0 (247) -5.8 [-10.2, -0.1] |
| G2 (w=0.4) | 21.3 (24) -1.1 [-28.0, +3.9] | 23.6 (57) +3.6 [-5.0, +10.6] | 25.2 (190) -2.0 [-5.1, +2.5] |  | 25.0 (269) -0.8 [-3.5, +3.1] | 25.0 (247) -0.8 [-3.6, +3.4] |

Share error inside groups (GT masks; G1 falls back to G0 shares where GPT output is unusable):

| arm | share error (pp, mean abs, group members) | groups |
|---|---|---|
| G0 | 7.84 | 65 |
| G1 | 5.66 | 65 |
| GT shares | 0.00 | 65 |
| G2 | 6.02 | 65 |

Groups without a usable GPT answer: 0 of 65

### TEST, SAM masks: per-item strict median APE

| arm | n | median APE [95 % CI] | change vs G0 [CI] | % < 10 | bowl | plate | stacked | touching | isolated | small |
|---|---|---|---|---|---|---|---|---|---|---|
| G0 | 288 | **32.0** [27.4, 37.4] |  | 16 | 43.1 (110) | 29.2 (178) | 36.1 (164) | 51.2 (108) | 21.6 (88) | 46.4 (125) |
| G1 | 288 | **35.2** [29.8, 41.7] | +3.2 [-3.8, +9.4] | 16 | 45.1 (110) | 28.2 (178) | 43.4 (164) | 49.1 (108) | 26.4 (88) | 43.8 (125) |
| GT shares | 288 | **19.4** [16.1, 26.9] | -12.7 [-18.9, -6.8] | 22 | 40.9 (110) | 15.0 (178) | 19.9 (164) | 28.5 (108) | 14.7 (88) | 21.9 (125) |
| G2 (w=0.4) | 288 | **27.1** [23.6, 31.1] | -4.9 [-9.5, -1.2] | 21 | 42.5 (110) | 21.8 (178) | 31.2 (164) | 51.2 (108) | 17.6 (88) | 37.7 (125) |

By group (items in groups with >= 2 scored members; median APE, change vs G0 paired, n items):

| arm | size 2 | size 3 | size >= 4 | identical items | mixed items | size >= 3 mixed |
|---|---|---|---|---|---|---|
| G0 | 36.9 (24) | 28.6 (57) | 36.3 (190) |  | 34.7 (269) | 34.7 (247) |
| G1 | 30.3 (24) -6.6 [-43.9, +11.6] | 33.5 (57) +4.9 [-6.7, +19.1] | 38.4 (190) +2.1 [-6.7, +10.8] |  | 36.9 (269) +2.3 [-4.1, +9.4] | 38.0 (247) +3.4 [-3.4, +10.5] |
| GT shares | 14.6 (24) -22.3 [-54.0, -2.1] | 16.7 (57) -11.9 [-20.7, -3.3] | 23.1 (190) -13.2 [-24.2, -4.9] |  | 19.4 (269) -15.3 [-21.1, -7.4] | 19.9 (247) -14.7 [-20.2, -7.0] |
| G2 (w=0.4) | 30.2 (24) -6.7 [-36.9, +1.7] | 24.5 (57) -4.1 [-11.1, +7.3] | 28.8 (190) -7.5 [-13.3, -2.4] |  | 28.6 (269) -6.1 [-10.3, -1.7] | 28.6 (247) -6.1 [-10.2, -1.6] |

Share error inside groups (SAM masks; G1 falls back to G0 shares where GPT output is unusable):

| arm | share error (pp, mean abs, group members) | groups |
|---|---|---|
| G0 | 7.44 | 60 |
| G1 | 5.97 | 60 |
| GT shares | 0.00 | 60 |
| G2 | 5.69 | 60 |

Groups without a usable GPT answer: 0 of 60

GPT clarification questions (all splits): 93 of 139 groups

- `gtrain:s002005|g5` (mixed, conf 0.72): How deep was the layer of baked beans under the beef strip?
- `gtrain:s002051|g3` (mixed, conf 0.72): How deep is the congee beneath the tofu?
- `gtrain:s002054|g3` (on_top, conf 0.62): About how thick was the polenta at the center?
- `gtrain:s002085|g2` (on_top, conf 0.86): Is there more spinach buried under the noodles?
- `gtrain:s002090|g6` (mixed, conf 0.64): How deep was the miso soup at its deepest point?
- `gtrain:s002092|g2` (on_top, conf 0.71): About how many spoonfuls of granola did you add?
- `gtrain:s002123|g3` (on_top, conf 0.68): About how deep is the oatmeal beneath the toast?
- `gtrain:s002129|g3` (mixed, conf 0.72): About how thick was the hummus at the center?
- `gtrain:s002148|g4` (mixed, conf 0.65): How thick is each piece of toast?
- `gtrain:s002164|g6` (mixed, conf 0.68): How thick was the polenta under the granola bar?
- `gtrain:s002172|g7` (mixed, conf 0.65): How long is the chicken strip when fully uncovered?
- `gtrain:s002182|g6` (mixed, conf 0.68): How far do the two chicken strips extend under the other items?
- `gtrain:s002194|g2` (beside, conf 0.75): Does the curry extend underneath the rice?
- `gtrain:s002196|g2` (on_top, conf 0.74): Does the rice form a continuous layer under the curry?
- `gtrain:s002219|g2` (on_top, conf 0.73): How thick was the layer of dal at the center?
- `gtrain:s002247|g6` (mixed, conf 0.70): Are both sushi pieces whole underneath the lasagna?
- `gtrain:s002262|g5` (mixed, conf 0.63): About how many tablespoons of salsa were in the serving?
- `gtrain:s002267|g6` (on_top, conf 0.55): About how thick was the polenta layer?
- `gtrain:s002269|g3` (mixed, conf 0.68): How much rice is hidden under the toast?
- `gtrain:s002271|g2` (beside, conf 0.76): Did any of the curry pool underneath the rice?
- `gtrain:s002279|g4` (mixed, conf 0.68): How thick is the toast slice?
- `gtrain:s002354|g3` (mixed, conf 0.68): How thick was the steak at its thickest point?
- `gtrain:s002360|g3` (beside, conf 0.72): Which mound was taller at its center?
- `gtrain:s002370|g5` (mixed, conf 0.64): How far does the fried rice extend under the risotto and spaghetti?
- `gtrain:s002386|g2` (on_top, conf 0.70): How much yogurt was in the bowl before you added the granola?
- `gtrain:s002401|g3` (beside, conf 0.72): How thick was the toast compared with the kebab pieces?
- `gtrain:s002428|g2` (on_top, conf 0.74): About how many ladles of green curry were poured over the rice?
- `gtrain:s002438|g2` (on_top, conf 0.65): How thick was the steak at its thickest point?
- `gtrain:s002439|g7` (mixed, conf 0.68): Roughly how deep was the congee at its thickest point?
- `gtrain:s002454|g5` (mixed, conf 0.68): Were the cucumber pieces whole segments or cut in half lengthwise?
- `gtrain:s002455|g4` (mixed, conf 0.67): About how thick were the two pieces of toast?
- `gtrain:s002458|g2` (on_top, conf 0.72): How thick was the curry layer over the rice?
- `gtrain:s002480|g5` (mixed, conf 0.71): How deep was the dal beneath the meatloaf and rib?
- `gtrain:s002481|g2` (on_top, conf 0.87): Was the cheese a thin layer or a thick dollop?
- `gtrain:s002492|g3` (on_top, conf 0.68): How thick is the layer of eggs directly under the cucumber pieces?
- `gtrain:s002502|g5` (mixed, conf 0.74): Was there a layer of rice underneath the beans and corn?
- `gtrain:s002507|g3` (mixed, conf 0.77): Was any of the dal underneath the rice?
- `gtrain:s002509|g3` (mixed, conf 0.68): Were there more beans underneath the rice, or were they mostly beside it?
- `gtrain:s002516|g3` (mixed, conf 0.68): How far does the eggplant extend under the spinach?
- `gtrain:s002533|g5` (mixed, conf 0.72): How much couscous is hidden under the chicken?
- `gtrain:s002537|g2` (on_top, conf 0.75): Was there any curry underneath the rice?
- `gtrain:s002545|g5` (mixed, conf 0.63): How much of the chicken wing is hidden behind or beneath the toast?
- `gtrain:s002548|g2` (on_top, conf 0.80): About how many teaspoons of pesto were added?
- `gtrain:s002549|g4` (mixed, conf 0.65): Were the two pieces of toast about the same thickness?
- `gtrain:s002552|g2` (on_top, conf 0.76): Is there a layer of rice under the entire curry topping?
- `gtrain:s002554|g4` (mixed, conf 0.66): How far does the dal extend underneath the ramen?
- `gtrain:s002564|g3` (mixed, conf 0.76): Does the rice extend underneath the dal?
- `gtrain:s002575|g5` (mixed, conf 0.65): How thick was the layer of refried beans under the toast?
- `gtrain:s002577|g4` (mixed, conf 0.73): Were the two pieces of toast roughly the same size and thickness?
- `gtrain:s002578|g8` (mixed, conf 0.65): How deep was the stew at the center of the plate?
- `gtrain:s002591|g5` (mixed, conf 0.72): About how deep was the mound of beans at its thickest point?
- `gtrain:s002594|g6` (mixed, conf 0.62): How deep was the couscous beneath the toppings?
- `gtrain:s002599|g3` (mixed, conf 0.75): Does the corn extend under the mashed potato, or is it mostly beside it?
- `gval:s002049|g5` (mixed, conf 0.71): About how deep was the lentil stew at the center?
- `gval:s002101|g6` (mixed, conf 0.66): About how deep was the yogurt at the center of the plate?
- `gval:s002441|g2` (on_top, conf 0.89): Were there any greens mixed into the rice, or just the leaves on top?
- `gval:s002445|g4` (mixed, conf 0.66): Was there more rice or more couscous under the sandwich?
- `v3train:s000006|g6` (mixed, conf 0.65): How many tablespoons of couscous were served?
- `v3train:s000015|g3` (on_top, conf 0.74): How big is the steak piece when lifted out of the ramen?
- `v3train:s000016|g6` (mixed, conf 0.65): How thick was the layer of egg whites under the meatloaf?
- `v3train:s000019|g3` (mixed, conf 0.68): Does the brown rice extend underneath both the beans and the corn?
- `v3train:s000024|g3` (mixed, conf 0.66): How thick is the egg-white layer under the cucumber?
- `v3train:s000033|g4` (mixed, conf 0.74): Were the two pieces of toast about the same size and thickness?
- `v3train:s000052|g3` (on_top, conf 0.74): About how deep was the layer of scrambled eggs?
- `v3train:s000065|g2` (on_top, conf 0.87): About how much gravy was added?
- `v3train:s000078|g2` (beside, conf 0.87): Were these two halves of the same slice?
- `v3train:s000081|g8` (mixed, conf 0.58): About how many milliliters of pumpkin soup were poured onto the plate?
- `v3train:s000089|g4` (mixed, conf 0.65): How much of the chicken wing is hidden under the sushi?
- `v3train:s000090|g3` (on_top, conf 0.73): About how many cups of oatmeal were in the bowl?
- `v3train:s000143|g6` (mixed, conf 0.61): Were the two pieces of toast about the same thickness?
- `v3train:s000153|g4` (mixed, conf 0.65): How much of the wing and rib is hidden under the toast?
- `v3train:s000188|g6` (mixed, conf 0.62): About how much pumpkin soup was ladled into the bowl?
- `v3train:s000190|g2` (on_top, conf 0.74): Were the two pieces cut from the same slice of toast?
- `v3train:s000191|g4` (mixed, conf 0.72): How deep is the mac and cheese under the granola bar?
- `v3train:s000193|g5` (mixed, conf 0.72): About how tall was the pasta mound at its center?
- `v3train:s000211|g8` (mixed, conf 0.62): About how thick is the polenta layer?
- `v3train:s000218|g3` (on_top, conf 0.72): How deep was the congee in the bowl?
- `v3train:s000222|g4` (mixed, conf 0.68): Were the two pieces of toast about the same thickness?
- `v3val:s000241|g2` (beside, conf 0.75): Is there any rice underneath the dal?
- `v3val:s000242|g2` (mixed, conf 0.58): Does the rice extend under most of the curry or just along the edge?
- `v3val:s000244|g5` (mixed, conf 0.75): How thick are the rib pieces compared with the cucumber pieces?
- `v3val:s000246|g2` (on_top, conf 0.76): About how many tablespoons of sour cream were added?
- `v3val:s000250|g4` (mixed, conf 0.63): How much of the meatloaf extends beyond the edge of the photos?
- `v3val:s000253|g2` (on_top, conf 0.72): Is the rice layer beneath the curry about as thick as the rice around it?
- `v3val:s000256|g3` (mixed, conf 0.72): Does the corn extend underneath the rice or beans?
- `v3val:s000257|g4` (mixed, conf 0.66): Was the yogurt layer about as deep as the chili beneath the toppings?
- `v3val:s000258|g3` (mixed, conf 0.73): Does the rice extend underneath the corn?
- `v3val:s000260|g6` (mixed, conf 0.58): How deep were the bean portions under the other items?
- `v3val:s000262|g6` (mixed, conf 0.72): How much curry is hidden under the bread?
- `v3val:s000263|g3` (mixed, conf 0.71): How far do the scrambled eggs extend under the unhighlighted item?
- `v3val:s000265|g3` (beside, conf 0.78): How much of rib #2 is hidden behind the meatloaf or rib #3?
- `v3val:s000268|g4` (mixed, conf 0.68): How far does the hummus extend under the kale?
- `v3val:s000269|g2` (on_top, conf 0.68): Which greens make up most of the bottom layer?
