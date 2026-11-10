# MF3D density / kcal re-score (1122 runs, non-bowl, median / mean APE %)

Sheet-noise flagged objects (rule in mf3d_density_audit): 19 of 290. Calibrated kinds: ['pile', 'solid']; scale fitted on all categories (the value shipped in density_table.BULK_KIND_SCALE if it is set there): {'pile': 1.25, 'solid': 0.87}.

### Mass: baseline (per_object.csv) vs current code, NO calibration scale (bug fixes only; in-sample)

| run | n | ape_mass_old | ape_mass_new |
|---|---|---|---|
| A orbit | 290 | 32.5 / 60.8 (n=290) | 29.1 / 53.1 (n=290) |
| A top1 | 290 | 35.7 / 68.0 (n=290) | 33.0 / 60.0 (n=290) |
| B orbit | 284 | 31.1 / 49.7 (n=284) | 30.6 / 46.6 (n=284) |
| B top1 | 258 | 29.6 / 48.8 (n=258) | 29.0 / 47.2 (n=258) |

### Mass: baseline vs bug fixes + LOO-category scale (held-out for the scale)

| run | n | ape_mass_old | ape_mass_new |
|---|---|---|---|
| A orbit | 290 | 32.5 / 60.8 (n=290) | 23.9 / 53.6 (n=290) |
| A top1 | 290 | 35.7 / 68.0 (n=290) | 29.8 / 61.1 (n=290) |
| B orbit | 284 | 31.1 / 49.7 (n=284) | 29.0 / 49.9 (n=284) |
| B top1 | 258 | 29.6 / 48.8 (n=258) | 29.8 / 52.8 (n=258) |

### Same, sheet-noise objects dropped

| run | n | ape_mass_old | ape_mass_new |
|---|---|---|---|
| A orbit | 271 | 32.2 / 57.6 (n=271) | 22.8 / 48.6 (n=271) |
| A top1 | 271 | 35.8 / 65.3 (n=271) | 29.4 / 56.5 (n=271) |
| B orbit | 266 | 30.6 / 46.0 (n=266) | 27.2 / 45.5 (n=266) |
| B top1 | 240 | 29.1 / 44.4 (n=240) | 28.6 / 49.2 (n=240) |

### Oracle-volume floor (true volume x chosen density = density APE)

| run | n | ape_dens |
|---|---|---|
| A orbit (oracle name): density APE, oracle volume | 290 | 19.2 / 28.2 (n=290) |
| A orbit + held-out scale | 290 | 17.3 / 28.8 (n=290) |

### Oracle-volume floor, noise dropped

| run | n | ape_dens |
|---|---|---|
| A orbit (oracle name): density APE, oracle volume | 271 | 17.6 / 24.3 (n=271) |
| A orbit + held-out scale | 271 | 16.6 / 24.2 (n=271) |

### kcal, oracle name: sheet-stand-in (old) vs real offline FNDDS by name; by the sheet's own FNDDS code; floor = true weight x FNDDS(name)

| run | n | ape_kcal_old_oracle | ape_kcal_oracle | ape_kcal_gtcode | ape_kcal_floor |
|---|---|---|---|---|---|
| A orbit | 290 | 34.0 / 67.8 (n=290) | 29.0 / 60.6 (n=281) | 24.2 / 53.6 (n=279) | 2.6 / 12.1 (n=281) |
| A top1 | 290 | 39.6 / 75.5 (n=290) | 31.5 / 68.4 (n=281) | 29.4 / 61.1 (n=279) | 2.6 / 12.1 (n=281) |
| B orbit | 284 | 29.6 / 54.4 (n=284) | 32.4 / 54.6 (n=275) | 28.4 / 49.2 (n=274) | 2.6 / 11.9 (n=275) |
| B top1 | 258 | 30.8 / 53.0 (n=258) | 32.6 / 56.5 (n=249) | 29.6 / 51.7 (n=249) | 2.6 / 11.9 (n=249) |

### kcal, predicted names: stand-in (old) vs offline FNDDS (rows with a non-generic name only)

| run | n | ape_kcal_old_pred | ape_kcal_pred |
|---|---|---|---|
| B orbit | 284 | 34.6 / 81.5 (n=284) | 33.7 / 79.9 (n=193) |
| B top1 | 258 | 33.5 / 80.7 (n=258) | 33.8 / 74.1 (n=136) |

### A orbit oracle-volume density APE by baseline kind: baseline vs fixes + held-out scale

| run | n | ape_dens_old | ape_dens |
|---|---|---|---|
| leaf (n=3) | 3 | 67.6 / 57.2 (n=3) | 67.6 / 57.2 (n=3) |
| liquid (n=3) | 3 | 12.0 / 16.6 (n=3) | 12.0 / 16.6 (n=3) |
| pieces (n=106) | 106 | 24.3 / 31.9 (n=106) | 23.6 / 25.3 (n=106) |
| pile (n=59) | 59 | 33.5 / 50.4 (n=59) | 25.4 / 56.8 (n=59) |
| puree (n=24) | 24 | 13.1 / 16.2 (n=24) | 13.1 / 16.2 (n=24) |
| single (n=51) | 51 | 5.8 / 42.0 (n=51) | 5.8 / 14.9 (n=51) |
| solid (n=44) | 44 | 22.5 / 34.1 (n=44) | 18.9 / 21.3 (n=44) |

### FNDDS name -> code match (object level, non-bowl)

- oracle name (sheet category): exact food code 33 %, kcal/100 g within 25 % of the sheet's code 77 % (n=290)
- predicted name (B orbit, VLM+SAM item name, non-generic): exact code 24 %, kcal within 25 % 65 % (n=196); 88 B-orbit runs had a generic name ('food') and get no kcal

