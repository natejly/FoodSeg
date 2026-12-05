# compare: published sensitivity tables (S1 / S2: variants.json, S9: s9.json) against the frozen blind run

Blind: `/home/nate/Thesis/.claude/worktrees/par-tracks/results/par_blindscore/sealed/blind.json`. **Counts: EXACT 65, DIFFERENT 2** over 67 compared numbers.

Coverage: variants.json has 54 leaves and s9.json 13; 67 compared, 0 listed as not computed; 67 - 67 - 0 = 0 (0: no leaf dropped silently).

| quantity | official | blind | abs diff | verdict |
|---|---|---|---|---|
| S1 v3b_nom variant n_items | 1209 | 1209 | 0 | EXACT |
| S1 v3b_nom variant BASE median_ape point | 23.2768846169 | 23.2768846169 | 0 | EXACT |
| S1 v3b_nom variant BASE median_ape lo | 20.8825400762 | 20.8825400762 | 0 | EXACT |
| S1 v3b_nom variant BASE median_ape hi | 25.401981611 | 25.401981611 | 0 | EXACT |
| S1 v3b_nom variant FROZEN1 median_ape point | 21.6953106195 | 21.6953106195 | 0 | EXACT |
| S1 v3b_nom variant FROZEN1 median_ape lo | 19.9213768737 | 19.9213768737 | 0 | EXACT |
| S1 v3b_nom variant FROZEN1 median_ape hi | 23.6588263203 | 23.6588263203 | 0 | EXACT |
| S1 v3b_nom variant paired point | -1.58157399733 | -1.58157399733 | 0 | EXACT |
| S1 v3b_nom variant paired lo | -3.26748762919 | -3.26748762919 | 0 | EXACT |
| S1 v3b_nom variant paired hi | 0.57788013458 | 0.57788013458 | 0 | EXACT |
| S1 v3b_nom variant paired p | 0.166183381662 | 0.166183381662 | 0 | EXACT |
| S1 v3b_nom variant paired n | 1209 | 1209 | 0 | EXACT |
| S1 v3b_nom variant paired n_scenes | 285 | 285 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes n_items | 1209 | 1209 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes BASE median_ape point | 24.6752975609 | 24.6752975609 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes BASE median_ape lo | 22.6387000591 | 22.6387000591 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes BASE median_ape hi | 26.4651574034 | 26.4651574034 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes FROZEN1 median_ape point | 19.5964240962 | 19.5964240962 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes FROZEN1 median_ape lo | 17.8159126937 | 17.8159126937 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes FROZEN1 median_ape hi | 21.8105700604 | 21.8105700604 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes paired point | -5.07887346463 | -5.07887346463 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes paired lo | -6.69492491959 | -6.69492491959 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes paired hi | -3.19468676727 | -3.19468676727 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes paired p | 0.000199980002 | 0.000199980002 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes paired n | 1209 | 1209 | 0 | EXACT |
| S1 v3b_nom iphone_v2_same_scenes paired n_scenes | 285 | 285 | 0 | EXACT |
| S1 v3b_nom n_scenes | 285 | 285 | 0 | EXACT |
| S2 v3b_high variant n_items | 1209 | 1209 | 0 | EXACT |
| S2 v3b_high variant BASE median_ape point | 26.4848597332 | 26.4848597332 | 0 | EXACT |
| S2 v3b_high variant BASE median_ape lo | 24.4772612578 | 24.4772612578 | 0 | EXACT |
| S2 v3b_high variant BASE median_ape hi | 29.1237327969 | 29.1237327969 | 0 | EXACT |
| S2 v3b_high variant FROZEN1 median_ape point | 25.9647445325 | 25.9647445325 | 0 | EXACT |
| S2 v3b_high variant FROZEN1 median_ape lo | 24.2614560448 | 24.2614560448 | 0 | EXACT |
| S2 v3b_high variant FROZEN1 median_ape hi | 28.4908950483 | 28.4908950483 | 0 | EXACT |
| S2 v3b_high variant paired point | -0.520115200618 | -0.520115200618 | 0 | EXACT |
| S2 v3b_high variant paired lo | -2.67905230859 | -2.67905230859 | 0 | EXACT |
| S2 v3b_high variant paired hi | 1.72685398358 | 1.72685398358 | 0 | EXACT |
| S2 v3b_high variant paired p | 0.687131286871 | 0.687131286871 | 0 | EXACT |
| S2 v3b_high variant paired n | 1209 | 1209 | 0 | EXACT |
| S2 v3b_high variant paired n_scenes | 285 | 285 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes n_items | 1209 | 1209 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes BASE median_ape point | 24.6752975609 | 24.6752975609 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes BASE median_ape lo | 22.6387000591 | 22.6387000591 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes BASE median_ape hi | 26.4651574034 | 26.4651574034 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes FROZEN1 median_ape point | 19.5964240962 | 19.5964240962 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes FROZEN1 median_ape lo | 17.8159126937 | 17.8159126937 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes FROZEN1 median_ape hi | 21.8105700604 | 21.8105700604 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes paired point | -5.07887346463 | -5.07887346463 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes paired lo | -6.69492491959 | -6.69492491959 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes paired hi | -3.19468676727 | -3.19468676727 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes paired p | 0.000199980002 | 0.000199980002 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes paired n | 1209 | 1209 | 0 | EXACT |
| S2 v3b_high iphone_v2_same_scenes paired n_scenes | 285 | 285 | 0 | EXACT |
| S2 v3b_high n_scenes | 285 | 285 | 0 | EXACT |
| S9 included n_items | 1209 | 1209 | 0 | EXACT |
| S9 included n_scenes | 285 | 285 | 0 | EXACT |
| S9 included median_ape point | 24.6752975609 | 24.6752975609 | 0 | EXACT |
| S9 included median_ape lo | 22.6387000591 | 22.6387000591 | 0 | EXACT |
| S9 included median_ape hi | 26.4651574034 | 26.4651574034 | 0 | EXACT |
| S9 excluded_t2_failed n_items | 95 | 95 | 0 | EXACT |
| S9 excluded_t2_failed n_scenes | 23 | 23 | 0 | EXACT |
| S9 excluded_t2_failed median_ape point | 27.9361739719 | 27.9361739719 | 0 | EXACT |
| S9 excluded_t2_failed median_ape lo | 21.652556051 | 21.652556051 | 0 | EXACT |
| S9 excluded_t2_failed median_ape hi | 31.221043879 | 31.221043879 | 0 | EXACT |
| S9 difference point | 3.26087641101 | 3.26087641101 | 0 | EXACT |
| S9 difference lo | -3.75214908446 | -3.8600074176 | 0.108 | DIFFERENT |
| S9 difference hi | 8.13918267065 | 7.84795771483 | 0.291 | DIFFERENT |
