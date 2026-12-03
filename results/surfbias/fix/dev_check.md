### Frozen: H = Hb theta = [2.6165, 3.2674], shell = keep None
(fit on nightgen train: 319 carve items in 35 scenes, rungs ['B', 'P', 'NP'] pooled; stock train APE 9.8 %; CV out-of-fold median APE by H model: H0 9.4, Hc 9.4, Hw 9.4, Hs 9.7, Hk 10.8, Hb 9.1, Hcw 9.4, Hcs 9.4; shell CV keep 9.1, Soff 9.4, Sscale 9.4, Ssig 8.9)

#### DEV-40 rung B: 121 items (83 carve-path, fixed; the rest unchanged)
| arm | per-item APE | signed % | paired change | per-name APE | per-scan APE |
|---|---|---|---|---|---|
| stock | 16.6 [12.6, 22.6] | 12.0 [5.2, 18.8] | ref | 15.8 | 12.9 |
| fixed | 13.1 [9.4, 16.4] | 3.6 [-3.0, 11.3] | -5.5 [-7.0, 0.0] | 12.7 | 8.4 |

component before -> after (median % of V_true): top -0.7 -> -0.7; side 3.2 -> 3.2; hidden 7.5 -> 7.5; far 5.1 -> 5.1; shell 2.8 -> 2.8; hidden_model -8.8 -> -17.3; groups: surface 9.5 -> 9.5; hidden -0.2 -> -8.3; contamination 5.1 -> 5.1; support -0.0 -> -0.0; mesh_closing+residual -0.2 -> -0.2; total 12.0 -> 3.6

| stratum | n | stock APE | fixed APE | stock signed | fixed signed |
|---|---|---|---|---|---|
| plate | 66 | 13.6 | 10.9 | 10.6 | 3.7 |
| bowl | 55 | 19.2 | 15.2 | 13.1 | 3.6 |
| carve path | 83 | 18.8 | 11.6 | 18.8 | 8.5 |
| plane-closing path (carve gate off) | 38 | 14.1 | 14.1 | -8.4 | -8.4 |
| small (<= 32 mL) | 41 | 20.4 | 13.1 | 18.8 | 10.8 |
| mid (32-51 mL) | 40 | 16.9 | 14.6 | 0.9 | -4.4 |
| large (> 51 mL) | 40 | 12.0 | 9.0 | 8.8 | 2.3 |
| thick | 118 | 16.7 | 13.0 | 12.0 | 3.2 |
| convex (convexity >= 0.84) | 61 | 12.0 | 9.6 | 4.3 | -5.0 |
| concave / irregular | 60 | 23.3 | 18.8 | 21.8 | 14.8 |

#### DEV-40 rung P: 122 items (122 carve-path, fixed; the rest unchanged)
| arm | per-item APE | signed % | paired change | per-name APE | per-scan APE |
|---|---|---|---|---|---|
| stock | 10.9 [9.2, 16.7] | 9.6 [5.1, 16.6] | ref | 10.9 | 11.1 |
| fixed | 10.8 [7.8, 14.4] | 0.7 [-4.2, 5.2] | -5.9 [-8.4, 1.4] | 10.3 | 7.4 |

component before -> after (median % of V_true): top -2.7 -> -2.7; side -2.2 -> -2.2; hidden 9.3 -> 9.3; far 2.9 -> 2.9; shell 3.9 -> 3.9; hidden_model -5.9 -> -15.6; groups: surface -1.1 -> -1.1; hidden 2.5 -> -6.1; contamination 2.7 -> 2.7; support 0.0 -> 0.0; mesh_closing+residual -0.0 -> -0.0; total 9.6 -> 0.7

| stratum | n | stock APE | fixed APE | stock signed | fixed signed |
|---|---|---|---|---|---|
| plate | 66 | 10.3 | 7.2 | 9.3 | 2.3 |
| bowl | 56 | 15.3 | 14.4 | 9.9 | -1.5 |
| carve path | 122 | 10.9 | 10.8 | 9.6 | 0.7 |
| small (<= 32 mL) | 41 | 16.7 | 16.9 | 16.7 | 4.0 |
| mid (32-51 mL) | 40 | 10.0 | 13.3 | 6.4 | -1.5 |
| large (> 51 mL) | 41 | 10.0 | 6.9 | 8.9 | 1.2 |
| thick | 119 | 11.1 | 10.8 | 9.8 | 1.2 |
| convex (convexity >= 0.84) | 61 | 7.8 | 7.6 | 3.0 | -4.3 |
| concave / irregular | 61 | 22.4 | 14.7 | 22.4 | 11.6 |

#### DEV-40 rung NP: 122 items (122 carve-path, fixed; the rest unchanged)
| arm | per-item APE | signed % | paired change | per-name APE | per-scan APE |
|---|---|---|---|---|---|
| stock | 7.1 [5.3, 9.3] | 3.0 [-0.6, 8.5] | ref | 6.8 | 7.3 |
| fixed | 9.8 [7.4, 11.0] | -6.2 [-9.6, -1.0] | 3.0 [-5.8, 5.9] | 10.0 | 6.0 |

component before -> after (median % of V_true): top -0.9 -> -0.9; side -1.9 -> -1.9; hidden 7.1 -> 7.1; far 1.0 -> 1.0; shell 0.7 -> 0.7; hidden_model -5.7 -> -14.3; groups: surface -1.9 -> -1.9; hidden 0.9 -> -7.5; contamination 0.9 -> 0.9; support 0.1 -> 0.1; mesh_closing+residual 0.0 -> 0.0; total 3.0 -> -6.2

| stratum | n | stock APE | fixed APE | stock signed | fixed signed |
|---|---|---|---|---|---|
| plate | 66 | 5.6 | 8.3 | 2.3 | -5.1 |
| bowl | 56 | 9.5 | 11.6 | 6.2 | -6.5 |
| carve path | 122 | 7.1 | 9.8 | 3.0 | -6.2 |
| small (<= 32 mL) | 41 | 10.3 | 10.5 | 9.3 | -5.5 |
| mid (32-51 mL) | 40 | 6.6 | 10.2 | -2.6 | -9.5 |
| large (> 51 mL) | 41 | 5.8 | 6.9 | 2.8 | -3.3 |
| thick | 119 | 7.1 | 9.7 | 3.0 | -5.5 |
| convex (convexity >= 0.84) | 61 | 5.3 | 10.1 | -2.3 | -9.7 |
| concave / irregular | 61 | 9.4 | 8.2 | 9.1 | 0.1 |

