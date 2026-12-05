Signed error in % of the truth, (V - V_truth) / V_truth. **Caption: scan A is the plate scan (20261017_212836) and scan B the paper-towel scan (20261017_213105) (`docs/REAL_CHECK.md`); the truth is the weighed mass over the handbook density, not a measured volume (kiwi 90.5 mL, sweet potato 252 mL); four item-scans of two foods; development data, nothing is selected from it. The S arms are the midterm's 12-frame SAM 3D outputs through the ported code (S_hid is not available on the real cells); the geometric arms are those of the volume-dial track.**

| arm | what it is | A kiwi | A sweet potato | B sweet potato | B kiwi | mean abs error | worst abs error |
|---|---|---|---|---|---|---|---|
| R0 | shipped gate (stock/stock) | +9.2 | +2.4 | -1.3 | -0.5 | 3.3 | 9.2 |
| C2 | plane closing | +5.3 | -1.7 | -12.2 | -11.3 | 7.6 | 12.2 |
| C1 | BL/w0.75 (the owner's blend) | +6.3 | -0.7 | -9.6 | -8.7 | 6.3 | 9.6 |
| S_raw | SAM 3D at its own scale, median over the frames | +47.3 | +17.6 | -11.4 | +55.1 | 32.8 | 55.1 |
| S_ext | extent-matched, median | +5.5 | -6.3 | -2.7 | -13.7 | 7.0 | 13.7 |
| S_fuse | SDF fusion of the extent-matched meshes | +13.5 | +0.1 | +0.1 | -2.6 | 4.1 | 13.5 |
| f | hull x height map (no SAM 3D) | +4.8 | +1.6 | +6.0 | +7.9 | 5.1 | 7.9 |
| S_mid | (S_fuse + f) / 2 | +9.2 | +0.8 | +3.0 | +2.7 | 3.9 | 9.2 |
| S_hid | the completion arm | not available | not available | not available | not available | not available | not available |
