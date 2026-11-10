runs: 849 (849 ok); errors: {}

median / mean APE (%), n = objects with the metric defined (vol_mesh only watertight meshes)

| group | n ok / runs | vol_mesh | vol_sheet | vols_sheet | mass_orc | mass_pipe | kcal_oraclename | kcal_predname | kcal_floor |
|---|---|---|---|---|---|---|---|---|---|
| A orbit non-bowl | 290/290 | 23.7 / 32.1 | 26.2 / 43.5 | 16.0 / 31.7 | 26.2 / 43.5 | 32.5 / 60.8 | 34.0 / 67.8 | 34.0 / 67.8 | 0.0 / 8.2 |
| A orbit bowl | 9/9 | 25.7 / 25.7 | 88.3 / 74.9 | 59.6 / 48.2 | 88.3 / 74.9 | 81.3 / 86.5 | 81.3 / 87.1 | 81.3 / 87.1 | 0.0 / 0.3 |
| A orbit all | 299/299 | 23.9 / 32.0 | 27.2 / 44.4 | 16.2 / 32.2 | 27.2 / 44.4 | 34.6 / 61.6 | 35.1 / 68.4 | 35.1 / 68.4 | 0.0 / 7.9 |
| A top1 non-bowl | 290/290 | 26.8 / 39.0 | 30.7 / 50.6 | 18.2 / 38.0 | 30.7 / 50.6 | 35.7 / 68.0 | 39.6 / 75.5 | 39.6 / 75.5 | 0.0 / 8.2 |
| A top1 bowl | 9/9 | 39.5 / 39.5 | 88.9 / 84.0 | 60.1 / 55.9 | 88.9 / 84.0 | 75.6 / 96.5 | 75.6 / 97.2 | 75.6 / 97.2 | 0.0 / 0.3 |
| A top1 all | 299/299 | 27.2 / 39.0 | 31.3 / 51.6 | 18.7 / 38.5 | 31.3 / 51.6 | 38.7 / 68.9 | 40.6 / 76.1 | 40.6 / 76.1 | 0.0 / 7.9 |
| B orbit non-bowl | 103/103 | 21.0 / 28.4 | 23.4 / 39.1 | 12.7 / 27.7 | 23.4 / 39.1 | 34.8 / 49.2 | 32.4 / 50.5 | 32.6 / 60.7 | 1.4 / 10.7 |
| B orbit all | 103/103 | 21.0 / 28.4 | 23.4 / 39.1 | 12.7 / 27.7 | 23.4 / 39.1 | 34.8 / 49.2 | 32.4 / 50.5 | 32.6 / 60.7 | 1.4 / 10.7 |
| B top1 non-bowl | 148/148 | 18.4 / 33.0 | 23.2 / 42.2 | 14.9 / 28.7 | 23.2 / 42.2 | 33.4 / 47.9 | 33.0 / 49.8 | 40.0 / 74.3 | 1.5 / 10.3 |
| B top1 all | 148/148 | 18.4 / 33.0 | 23.2 / 42.2 | 14.9 / 28.7 | 23.2 / 42.2 | 33.4 / 47.9 | 33.0 / 49.8 | 40.0 / 74.3 | 1.5 / 10.3 |

B only: naming and masks (strict = baseline matcher; syn = stem fix + synonyms; empty = pipeline name was 'food'; non-empty = match rate among runs with a real name)

| group | n ok | strict match | syn match | any prompt (syn) | exact | empty names | syn match, non-empty | mean mask IoU | pooled IoU |
|---|---|---|---|---|---|---|---|---|---|
| orbit non-bowl | 103 | 50% | 54% | 55% | 33% | 0% | 54% (n=103) | 0.82 | 0.82 |
| orbit all | 103 | 50% | 54% | 55% | 33% | 0% | 54% (n=103) | 0.82 | 0.82 |
| top1 non-bowl | 148 | 35% | 39% | 39% | 26% | 0% | 39% (n=148) | 0.89 | 0.89 |
| top1 all | 148 | 35% | 39% | 39% | 26% | 0% | 39% (n=148) | 0.89 | 0.89 |

failures (runs without a usable answer), B

| variant | runs | ok | no items | volume<=0 | implausible volume | other error |
|---|---|---|---|---|---|---|
| orbit | 103 | 103 | 0 | 0 | 0 | 0 |
| top1 | 148 | 148 | 0 | 0 | 0 | 0 |
