runs: 598 (586 ok); errors: {'no items': 10, 'volume<=0': 2}

median / mean APE (%), n = objects with the metric defined (vol_mesh only watertight meshes)

| group | n ok / runs | vol_mesh | vol_sheet | vols_sheet | mass_orc | mass_pipe | kcal_oraclename | kcal_predname | kcal_floor |
|---|---|---|---|---|---|---|---|---|---|
| B orbit non-bowl | 286/290 | 20.0 / 27.2 | 22.0 / 34.6 | 13.2 / 24.4 | 22.0 / 34.6 | 26.6 / 41.7 | 27.1 / 46.5 | 33.6 / 63.5 | 0.0 / 8.1 |
| B orbit bowl | 9/9 | 4.3 / 4.3 | 8.6 / 11.3 | 9.6 / 9.1 | 8.6 / 11.3 | 21.4 / 21.7 | 22.6 / 22.0 | 22.6 / 22.0 | 0.0 / 0.3 |
| B orbit all | 295/299 | 19.6 / 27.0 | 21.5 / 33.9 | 13.2 / 24.0 | 21.5 / 33.9 | 26.3 / 41.1 | 27.1 / 45.8 | 32.4 / 62.2 | 0.0 / 7.9 |
| B top1 non-bowl | 282/290 | 21.6 / 30.9 | 24.1 / 38.6 | 13.6 / 25.5 | 24.1 / 38.6 | 27.0 / 41.5 | 28.3 / 45.7 | 33.1 / 64.4 | 0.0 / 8.1 |
| B top1 bowl | 9/9 | 1.9 / 1.9 | 10.8 / 11.9 | 10.9 / 9.3 | 10.8 / 11.9 | 20.3 / 22.5 | 20.3 / 22.8 | 20.3 / 22.8 | 0.0 / 0.3 |
| B top1 all | 291/299 | 21.5 / 30.7 | 23.6 / 37.8 | 13.4 / 25.0 | 23.6 / 37.8 | 26.8 / 40.9 | 27.7 / 45.0 | 31.8 / 63.1 | 0.0 / 7.8 |

B only: naming and masks (strict = baseline matcher; syn = stem fix + synonyms; empty = pipeline name was 'food'; non-empty = match rate among runs with a real name)

| group | n ok | strict match | syn match | any prompt (syn) | exact | empty names | syn match, non-empty | mean mask IoU | pooled IoU |
|---|---|---|---|---|---|---|---|---|---|
| orbit non-bowl | 286 | 52% | 59% | 59% | 37% | 10% | 66% (n=256) | 0.87 | 0.87 |
| orbit bowl | 9 | 100% | 100% | 100% | 100% | 0% | 100% (n=9) | 0.53 | 0.54 |
| orbit all | 295 | 54% | 60% | 60% | 39% | 10% | 67% (n=265) | 0.86 | 0.86 |
| top1 non-bowl | 282 | 38% | 43% | 43% | 30% | 27% | 58% (n=206) | 0.91 | 0.91 |
| top1 bowl | 9 | 100% | 100% | 100% | 100% | 0% | 100% (n=9) | 0.57 | 0.57 |
| top1 all | 291 | 40% | 44% | 44% | 32% | 26% | 60% (n=215) | 0.90 | 0.90 |

failures (runs without a usable answer), B

| variant | runs | ok | no items | volume<=0 | implausible volume | other error |
|---|---|---|---|---|---|---|
| orbit | 299 | 295 | 2 | 2 | 0 | 0 |
| top1 | 299 | 291 | 8 | 0 | 0 | 0 |
