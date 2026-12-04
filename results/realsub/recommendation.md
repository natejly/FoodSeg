# Recommendation by the rule fixed before the measurement (docs/REAL_SUBSAMPLE.md section 0)

smallest N in [48, 96, 128] whose worst |deviation| from the all-frame run (items x orders x pipelines x scans x phases) is below 1.5 %, else all frames.

| N | cells | worst abs deviation % | missing items | qualifies |
|---|---|---|---|---|
| 48 | 48 | 3.510 | 0 | no |
| 96 | 48 | 3.041 | 0 | no |
| 128 | 48 | 6.289 | 0 | no |

**Recommended: all frames.**
