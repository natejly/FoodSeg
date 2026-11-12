# Partition error by contact type (GT geometry), v3 val

Pair type from GT voxels: pile = plan-view column overlap >= 20 % of the smaller item; side = no shared columns (< 5 %) and < 50 % vertical contact faces; mixed = rest.

| run | pair type | n pairs | n item-sides | misassigned to partner, % of own GT volume: median | p90 | mean |
|---|---|---|---|---|---|---|
| a | pile | 28 | 56 | 6.4 | 28.5 | 10.9 |
| a | side | 15 | 30 | 0.2 | 6.0 | 2.0 |
| a | mixed | 7 | 14 | 2.5 | 8.1 | 3.2 |
| c | pile | 28 | 56 | 3.9 | 14.4 | 6.6 |
| c | side | 15 | 30 | 2.5 | 9.7 | 4.1 |
| c | mixed | 7 | 14 | 1.1 | 5.9 | 2.2 |
| s_learned | pile | 28 | 56 | 3.3 | 13.6 | 5.5 |
| s_learned | side | 15 | 30 | 1.9 | 8.6 | 3.4 |
| s_learned | mixed | 7 | 14 | 1.3 | 7.3 | 2.6 |
| b_SAMcons | pile | 28 | 56 | 3.4 | 13.2 | 5.2 |
| b_SAMcons | side | 15 | 30 | 2.7 | 19.7 | 6.8 |
| b_SAMcons | mixed | 7 | 14 | 0.6 | 4.7 | 3.7 |
| b_GTpose | pile | 28 | 56 | 0.1 | 0.5 | 0.4 |
| b_GTpose | side | 15 | 30 | 0.0 | 0.6 | 0.3 |
| b_GTpose | mixed | 7 | 14 | 0.0 | 0.3 | 0.1 |
| b_GT_L1 | pile | 28 | 56 | 2.0 | 6.0 | 2.5 |
| b_GT_L1 | side | 15 | 30 | 0.7 | 7.5 | 2.6 |
| b_GT_L1 | mixed | 7 | 14 | 0.4 | 2.4 | 1.2 |
