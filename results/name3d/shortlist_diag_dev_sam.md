Frozen shortlist (Qwen3-VL-8B C-dim-a30, SAM instances, dev, 122 GT items): recall of the true name on the list

- exact@5 0.434, @10 0.525, @30 0.541; price-equivalent@5 0.623, @10 0.623, @30 0.705
- exact misses 56; truth present in the table vocabulary for 55 of them; causes {'guess wrong, none on list': 36, 'guess price-equivalent': 8, 'guess wrong, equivalent on list': 12}

| true | n | open guesses (joint) when not on list | exact@30 | price@30 |
|---|---|---|---|---|
| apple | 1 | [] | 1.00 | 1.00 |
| avocado | 3 | [] | 1.00 | 1.00 |
| broccoli | 11 | [] | 1.00 | 1.00 |
| cauliflower | 5 | [] | 1.00 | 1.00 |
| chicken nugget | 13 | [('kiwi', 1)] | 0.92 | 0.92 |
| chicken tender | 1 | [] | 1.00 | 1.00 |
| chicken wings | 3 | [] | 1.00 | 1.00 |
| cinnamon roll | 1 | [('cinnamon roll', 1)] | 0.00 | 1.00 |
| cookies | 5 | [('chicken nugget', 2)] | 0.60 | 0.60 |
| crab cake | 4 | [('chicken nugget', 4)] | 0.00 | 1.00 |
| doughnut | 1 | [] | 1.00 | 1.00 |
| egg | 7 | [('kiwi', 4), ('candy', 2)] | 0.14 | 0.14 |
| falafel | 7 | [('chicken nugget', 6), ('black pepper', 1)] | 0.00 | 0.00 |
| gyoza | 13 | [('chicken nugget', 6), ('potato chip', 2), ('pistachio', 2)] | 0.00 | 0.00 |
| kiwi | 1 | [] | 1.00 | 1.00 |
| meatloaf | 2 | [('sweet potato', 2)] | 0.00 | 0.00 |
| melons | 3 | [('sweet potato', 2), ('chicken nugget', 1)] | 0.00 | 1.00 |
| muffin | 11 | [] | 1.00 | 1.00 |
| peach | 1 | [] | 1.00 | 1.00 |
| pizza | 1 | [] | 1.00 | 1.00 |
| quickbread | 3 | [('sweet potato', 2), ('chicken nugget', 1)] | 0.00 | 0.00 |
| sausages | 3 | [('chicken nugget', 2)] | 0.33 | 1.00 |
| strawberry | 7 | [] | 1.00 | 1.00 |
| tofu | 5 | [('chicken nugget', 3)] | 0.40 | 1.00 |
| tomato | 1 | [('peach', 1)] | 0.00 | 0.00 |
| tomato slice | 8 | [('tomato', 7), ('peach', 1)] | 0.00 | 0.88 |
| waffle | 1 | [] | 1.00 | 1.00 |

| scene | true | open guess (joint / vote) | frozen choice | list head | price rank |
|---|---|---|---|---|---|
| s902021 | chicken nugget | kiwi / kiwi | kiwifruit | kiwi, kiwifruit, kiwi fruit, kiwi sliced, pecan | None |
| s902028 | cinnamon roll | cinnamon roll / cinnamon roll | sweet rolls | sweet rolls, egg roll, pizza rolls, sushi roll, egg rolls | 0 |
| s901004 | cookies | chicken nugget / chicken nugget | sweet potato tots | sweet potato, chicken nugget, chicken nuggets, potato, chicken fillet | None |
| s901005 | crab cake | chicken nugget / chicken nugget | chicken patty | chicken nugget, chicken nuggets, chicken fillet, chicken, chicken breast | 13 |
| s901006 | egg | kiwi / kiwi | kiwifruit | kiwi, kiwifruit, kiwi fruit, kiwi sliced, pecan | None |
| s902000 | falafel | black pepper / black pepper | chicken nugget | chicken nugget, chicken nuggets, red pepper, chili pepper, hot pepper | None |
| s901009 | gyoza | chicken nugget / chicken nugget | chicken tender | chicken nugget, chicken nuggets, chicken fillet, chicken, chicken breast | None |
| s902024 | meatloaf | sweet potato / sweet potato | sweet potato | sweet potato, potato, potatoes, sweet potato tots, sweet potato baked | None |
| s901005 | melons | chicken nugget / chicken nugget | sweet potato tots | sweet potato, chicken nugget, chicken nuggets, potato, chicken fillet | 25 |
| s901001 | quickbread | sweet potato / sweet potato | sweet potato | sweet potato, potato, potatoes, sweet potato tots, sweet potato baked | None |
| s902036 | sausages | chicken nugget / chicken nugget | chicken tender | chicken nugget, chicken nuggets, chicken fillet, chicken, chicken breast | 3 |
| s901010 | tofu | chicken nugget / chicken nugget | chicken nugget | chicken nugget, chicken nuggets, chicken fillet, chicken, chicken breast | 27 |
| s902008 | tomato | peach / peach | apricot | apricot, peach, peaches, plum, apricot nectar | None |
| s901001 | tomato slice | tomato / tomato | cherry tomato | tomato, tomatoes, cherry tomato, cherry tomatoes, pineapple | 0 |
