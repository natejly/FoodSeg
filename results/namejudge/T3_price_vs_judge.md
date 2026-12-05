## T3. FROZEN1: price against judge_ok (J1)

Items = scored items of arm FROZEN1; judge_ok = exact OR relation in same / narrower / broader. Sealed-set rows: EXPLORATORY, POST HOC, NOT PRE-REGISTERED.

### sealed set, 285 plates (EXPLORATORY, POST HOC, NOT PRE-REGISTERED) (1209 items)

|  | judge_ok = 1 | judge_ok = 0 | total |
|---|---|---|---|
| price = 1 | 445 (36.8 %) | 26 (2.2 %) | 471 |
| price = 0 | 198 (16.4 %) | 540 (44.7 %) | 738 |
| total | 643 | 566 | 1209 |

accepted by the judge but priced wrong (price = 0, judge_ok = 1): 198 items in 42 distinct pairs; top 25 by count

| reference | predicted | items | J1 relation | J1 confidence |
|---|---|---|---|---|
| fried mushrooms | fritter | 38 | broader | medium |
| chocolate | candy | 26 | broader | medium |
| gyoza | dumpling | 20 | broader | high |
| gyoza | potstickers | 11 | same | high |
| tortilla chips | chips | 11 | broader | high |
| french fry | chips | 9 | same | medium |
| frankfurter sandwich | hot dog | 7 | same | high |
| gyoza | dumplings | 6 | broader | high |
| edamame | bean seed | 5 | broader | medium |
| french toast | bread slice | 5 | broader | medium |
| sushi | roll | 5 | broader | medium |
| quickbread | bread | 4 | broader | high |
| biscuits | bread | 3 | broader | medium |
| burrito | chimichangas | 3 | narrower | medium |
| cabbage | cooked cabbage | 3 | narrower | high |
| cereal bars | energy bar | 3 | broader | medium |
| green bean | string beans | 3 | same | high |
| peanut butter and jelly sandwiches | bread slice | 3 | broader | high |
| shrimp | prawns | 3 | same | high |
| bell pepper | stuffed green pepper | 2 | narrower | high |
| burrito | wrap | 2 | broader | high |
| chicken wings | chicken piece | 2 | broader | high |
| green bean | snap beans | 2 | same | high |
| gyoza | turnover or hot pocket | 2 | broader | medium |
| peanut butter and jelly sandwiches | sandwich bread | 2 | broader | high |

priced right but judged a different food (price = 1, judge_ok = 0): 26 items in 7 distinct pairs; top 7 by count

| reference | predicted | items | J1 relation | J1 confidence |
|---|---|---|---|---|
| peach | orange | 11 | different | high |
| biscuits | scone | 4 | different | medium |
| chicken tender | chicken nugget | 4 | different | high |
| shrimp | pakora | 4 | different | high |
| chicken wings | chicken nugget | 1 | different | high |
| quesadilla | knish | 1 | different | high |
| quesadilla | queso asadero | 1 | different | high |

### validation, 95 plates (381 items)

|  | judge_ok = 1 | judge_ok = 0 | total |
|---|---|---|---|
| price = 1 | 160 (42.0 %) | 0 (0.0 %) | 160 |
| price = 0 | 23 (6.0 %) | 198 (52.0 %) | 221 |
| total | 183 | 198 | 381 |

accepted by the judge but priced wrong (price = 0, judge_ok = 1): 23 items in 2 distinct pairs; top 2 by count

| reference | predicted | items | J1 relation | J1 confidence |
|---|---|---|---|---|
| falafel | fritter | 22 | broader | medium |
| kiwi | kiwifruit | 1 | same | high |

priced right but judged a different food (price = 1, judge_ok = 0): 0 items in 0 distinct pairs; top 0 by count

(none)

### development, 21 plates (66 items)

|  | judge_ok = 1 | judge_ok = 0 | total |
|---|---|---|---|
| price = 1 | 46 (69.7 %) | 1 (1.5 %) | 47 |
| price = 0 | 8 (12.1 %) | 11 (16.7 %) | 19 |
| total | 54 | 12 | 66 |

accepted by the judge but priced wrong (price = 0, judge_ok = 1): 8 items in 6 distinct pairs; top 6 by count

| reference | predicted | items | J1 relation | J1 confidence |
|---|---|---|---|---|
| falafel | fritter | 2 | broader | medium |
| gyoza | potstickers | 2 | same | high |
| cinnamon roll | pastry | 1 | broader | high |
| gyoza | dumpling | 1 | broader | high |
| gyoza | dumplings | 1 | broader | high |
| sausages | hot dog sandwich | 1 | narrower | medium |

priced right but judged a different food (price = 1, judge_ok = 0): 1 items in 1 distinct pairs; top 1 by count

| reference | predicted | items | J1 relation | J1 confidence |
|---|---|---|---|---|
| muffin | cupcake | 1 | different | medium |

