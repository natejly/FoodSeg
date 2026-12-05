## T4. Reliability

Sealed-set-derived rows are EXPLORATORY, POST HOC, NOT PRE-REGISTERED. All numbers below are reported as they came out; nothing was tuned. Sections: controls, verdict distributions, J1 repeated, J1 against J2, reversed pairs, similarity.

### Controls (42 pairs with known answers; pass rule: at least 40 right binary AND at least 36 right five-way)

| run | model id returned | binary right | five-way right | rule |
|---|---|---|---|---|
| ctl-luna | gpt-6-luna | 42 / 42 | 42 / 42 | PASS |
| ctl-sol | gpt-6.2-sol | 42 / 42 | 42 / 42 | PASS |

### Verdicts over the 1911 judged pairs (1895 non-exact)

| judge | pairs | same | narrower | broader | group | different |
|---|---|---|---|---|---|---|
| J1 | 1911 | 44 (2.3 %) | 115 (6.0 %) | 74 (3.9 %) | 42 (2.2 %) | 1636 (85.6 %) |
| J1b (repeat) | 1911 | 41 (2.1 %) | 115 (6.0 %) | 63 (3.3 %) | 45 (2.4 %) | 1647 (86.2 %) |
| J2 | 1911 | 39 (2.0 %) | 108 (5.7 %) | 42 (2.2 %) | 44 (2.3 %) | 1678 (87.8 %) |

J1 confidence: high 1756 (91.9 %), medium 144 (7.5 %), low 11 (0.6 %)

### Repeat of J1 with a different shuffle (reliability 1)

Pairs judged in both runs: 1911. Relation flips: 79 (4.1 %); judge_ok flips (ok against not ok): 62 (3.2 %); same flips (same against not same): 5 (0.3 %). Kappa between the two runs: five-way 0.839 [0.804, 0.870], binary 0.844 [0.804, 0.880].

Effect on the judge_ok rate (percent of scored items) of using the repeat run instead of J1:

| set | arm | J1 run | J1 repeat | difference, pp |
|---|---|---|---|---|
| sealed | FROZEN1 | 53.2 | 53.1 | -0.08 |
| sealed | BASE | 24.6 | 24.6 | -0.08 |
| val | FROZEN1 | 48.0 | 50.7 | +2.62 |
| val | BASE | 33.3 | 34.1 | +0.79 |
| dev | FROZEN1 | 81.8 | 81.8 | +0.00 |
| dev | BASE | 48.5 | 47.0 | -1.52 |

### J1 against J2 (reliability 2)

J1 = gpt-6-luna, J2 = gpt-6.2-sol, all 1911 pairs judged by both.

J1 against J2: n = 1911 pairs; agree five-way 95.7 %, binary 96.7 %; kappa five-way 0.823 [0.786, 0.857], binary 0.830 [0.787, 0.868] (95 % bootstrap over pairs)

five-way confusion (rows J1, columns J2):

|  | same | narrower | broader | group | different |
|---|---|---|---|---|---|
| same | 38 | 2 | 3 | 0 | 1 |
| narrower | 0 | 94 | 3 | 0 | 18 |
| broader | 0 | 5 | 34 | 3 | 32 |
| group | 0 | 0 | 0 | 39 | 3 |
| different | 1 | 7 | 2 | 2 | 1624 |

binary confusion (rows J1, columns J2; ok = same, narrower or broader):

|  | ok | not |
|---|---|---|
| ok | 179 | 54 |
| not | 10 | 1668 |

Restricted to the pairs that occur in the row files:

J1 against J2: n = 1420 pairs; agree five-way 96.2 %, binary 97.4 %; kappa five-way 0.843 [0.802, 0.883], binary 0.858 [0.811, 0.899] (95 % bootstrap over pairs)

five-way confusion (rows J1, columns J2):

|  | same | narrower | broader | group | different |
|---|---|---|---|---|---|
| same | 25 | 1 | 3 | 0 | 0 |
| narrower | 0 | 60 | 3 | 0 | 9 |
| broader | 0 | 5 | 29 | 3 | 20 |
| group | 0 | 0 | 0 | 39 | 3 |
| different | 1 | 2 | 2 | 2 | 1213 |

binary confusion (rows J1, columns J2; ok = same, narrower or broader):

|  | ok | not |
|---|---|---|
| ok | 126 | 32 |
| not | 5 | 1257 |

J1-J2 binary agreement by J1's confidence:

| J1 confidence | pairs | binary agreement % |
|---|---|---|
| high | 1756 | 99.1 |
| medium | 144 | 66.0 |
| low | 11 | 100.0 |

### Reversed pairs (reliability 3)

200 pairs, reference and predicted swapped, judged by J1's model. Required: same stays same, narrower becomes broader, broader becomes narrower.

| J1 on the original | pairs | violations | rule |
|---|---|---|---|
| same | 6 | 0 | same must give same |
| narrower | 12 | 3 | narrower must give broader |
| broader | 10 | 4 | broader must give narrower |

judge_ok flips under reversal (ok against not ok): 11 of 200. Transitions (rows: original, columns: reversed):

|  | same | narrower | broader | group | different |
|---|---|---|---|---|---|
| same | 6 | 0 | 0 | 0 | 0 |
| narrower | 0 | 1 | 9 | 0 | 2 |
| broader | 0 | 6 | 1 | 0 | 3 |
| group | 0 | 6 | 0 | 0 | 0 |
| different | 0 | 0 | 0 | 0 | 166 |

### Similarity as a classifier of J1's verdicts

Population: the 1895 unique non-exact pairs with a J1 verdict (exact pairs are decided by the exact rule and left out). Halves: seeded random split, half A 948 pairs, half B 947 pairs; the threshold (predict positive when cosine >= threshold) is the one with the best F1 on half A; precision, recall and F1 are on half B; the last three columns repeat it with the halves swapped.

| embedding | population | target | pairs | positives | ROC AUC | threshold (A) | precision (B) | recall (B) | F1 (B) | threshold (B) | F1 (A) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| openai | all pairs | judge_ok | 1895 | 217 | 0.870 | 0.507 | 0.560 | 0.667 | 0.609 | 0.540 | 0.610 |
| openai | all pairs | judge_same | 1895 | 28 | 0.890 | 0.709 | 0.259 | 0.467 | 0.333 | 0.798 | 0.222 |
| openai | pairs seen in the row files | judge_ok | 1409 | 147 | 0.873 | 0.524 | 0.630 | 0.708 | 0.667 | 0.615 | 0.530 |
| openai | pairs seen in the row files | judge_same | 1409 | 18 | 0.874 | 0.639 | 0.178 | 0.727 | 0.286 | 0.798 | 0.000 |
| openai | shortlist-only pairs | judge_ok | 486 | 70 | 0.866 | 0.546 | 0.533 | 0.485 | 0.508 | 0.474 | 0.651 |
| openai | shortlist-only pairs | judge_same | 486 | 10 | 0.914 | 0.751 | 0.333 | 0.250 | 0.286 | 0.888 | 0.000 |
| local | all pairs | judge_ok | 1895 | 217 | 0.828 | 0.599 | 0.739 | 0.619 | 0.674 | 0.610 | 0.560 |
| local | all pairs | judge_same | 1895 | 28 | 0.836 | 0.858 | 0.250 | 0.133 | 0.174 | 0.786 | 0.150 |
| local | pairs seen in the row files | judge_ok | 1409 | 147 | 0.823 | 0.650 | 0.826 | 0.528 | 0.644 | 0.610 | 0.550 |
| local | pairs seen in the row files | judge_same | 1409 | 18 | 0.794 | 0.533 | 0.098 | 0.727 | 0.172 | 0.786 | 0.000 |
| local | shortlist-only pairs | judge_ok | 486 | 70 | 0.841 | 0.584 | 0.645 | 0.606 | 0.625 | 0.544 | 0.587 |
| local | shortlist-only pairs | judge_same | 486 | 10 | 0.912 | 0.858 | 0.500 | 0.250 | 0.333 | 0.874 | 0.444 |

Replacement rule (declared in section 0.7): similarity could replace the judge only if (b) its binary kappa with J1 on half B is at least the J2-J1 kappa on the same pairs minus 0.05 and (c) the judge_ok rate it implies (exact OR cosine >= threshold of half A) is within 2.0 percentage points of J1's for FROZEN1 and BASE on each of the three sets.

| embedding | threshold (A, judge_ok) | kappa sim vs J1 (B) | kappa J2 vs J1 (B) | (b) met | worst |sim - J1| in the 6 cells, pp | (c) met | cells |
|---|---|---|---|---|---|---|---|
| openai | 0.5071 | 0.555 | 0.849 | no | 10.6 | no | sealed/FROZEN1: sim 50.1 vs J1 53.2; sealed/BASE: sim 28.7 vs J1 24.6; val/FROZEN1: sim 39.1 vs J1 48.0; val/BASE: sim 32.8 vs J1 33.3; dev/FROZEN1: sim 71.2 vs J1 81.8; dev/BASE: sim 50.0 vs J1 48.5 |
| local | 0.5990 | 0.637 | 0.849 | no | 12.1 | no | sealed/FROZEN1: sim 42.2 vs J1 53.2; sealed/BASE: sim 21.8 vs J1 24.6; val/FROZEN1: sim 41.7 vs J1 48.0; val/BASE: sim 32.5 vs J1 33.3; dev/FROZEN1: sim 69.7 vs J1 81.8; dev/BASE: sim 45.5 vs J1 48.5 |

**openai: DOES NOT MEET the declared replacement rule (kappa condition not met, metric condition not met)**
**local: DOES NOT MEET the declared replacement rule (kappa condition not met, metric condition not met)**

