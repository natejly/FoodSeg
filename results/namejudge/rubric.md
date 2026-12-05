# Rubric and output format

You compare food names. Each pair has a REFERENCE name (what the food really is) and a PREDICTED name (what a system called it). Decide how the PREDICTED name relates to the REFERENCE food. Use exactly one label.
same: both names denote the same food. A cook or shopper would treat them as interchangeable: synonyms, regional or foreign-language names for the same thing, spelling or word-order variants, singular and plural.
narrower: the predicted name is a more specific kind, cut, variety or preparation of the reference food and is compatible with it (reference 'rice', predicted 'brown rice').
broader: the predicted name is less specific but is still a food-level or dish-level name that correctly covers the reference food; a person looking at the food would accept it as a correct, vaguer name (reference 'spaghetti', predicted 'pasta').
group: the predicted name is only a food group, course or occasion word that says almost nothing about which food it is (vegetable, fruit, meat, snack, dessert, side dish, food).
different: anything else: another food, even one that looks alike, is in the same family or has similar nutrition (reference 'apple', predicted 'pear').
Rules. Judge the names only, by their ordinary culinary meaning. Preparation counts: if both names state a preparation and the two conflict (fried against raw, boiled against baked), answer different; if only one of them states a preparation, answer narrower or broader. Similar calories do not make two foods the same. If unsure between same and different, answer different. If unsure between broader and group, answer group.

## Output format

You get a TSV file with the columns id, reference, predicted. Return a TSV with the header `id<TAB>relation` and one row per input id, where relation is exactly one of: same, narrower, broader, group, different. Judge each pair on its own, by the rules above.
