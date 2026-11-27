objects: 105 rendered; closed-mesh truth n=99, ref-volume truth n=6 (flagged); types: rounded single 28, flat 14, pile 40, irregular 23

### Volume vs closed-mesh truth, orbit
| method | n | median signed % | mean signed % | median APE % | MAPE % | p90 APE % |
|---|---|---|---|---|---|---|
| 1 auto (carve, shell 0.7) | 99 | -3.3 | -1.6 | 4.4 | 6.3 | 14.4 |
| 2 auto, shell off | 99 | +7.7 | +9.1 | 7.7 | 9.3 | 16.7 |
| 3 auto + pose-correct | 99 | -3.5 | -2.3 | 4.7 | 6.5 | 13.9 |
| 4 plane + underside | 99 | -3.5 | -1.4 | 6.3 | 9.0 | 17.7 |
| 5 SAM 3D shape fit | - | - | - | - | - | - |

### Volume vs ref volume (open meshes, flagged, n=6), orbit
| method | n | median signed % | mean signed % | median APE % | MAPE % | p90 APE % |
|---|---|---|---|---|---|---|
| 1 auto (carve, shell 0.7) | 6 | -24.3 | -24.3 | 24.3 | 24.3 | 29.5 |
| 2 auto, shell off | 6 | -13.3 | -13.8 | 13.3 | 13.8 | 18.4 |
| 3 auto + pose-correct | 6 | -24.3 | -24.4 | 24.3 | 24.4 | 29.4 |
| 4 plane + underside | 6 | -20.6 | -20.1 | 20.6 | 20.1 | 22.2 |
| 5 SAM 3D shape fit | - | - | - | - | - | - |

### Volume vs closed-mesh truth, top1
| method | n | median signed % | mean signed % | median APE % | MAPE % | p90 APE % |
|---|---|---|---|---|---|---|
| 1 auto (carve, shell 0.7) | 99 | -1.1 | -1.7 | 9.4 | 12.5 | 26.0 |
| 2 auto, shell off | 99 | -1.1 | -1.7 | 9.4 | 12.5 | 26.0 |
| 4 plane + underside | 99 | -1.1 | -1.7 | 9.4 | 12.5 | 26.0 |
| 5 SAM 3D shape fit | - | - | - | - | - | - |

### Volume vs ref volume (open meshes, flagged, n=6), top1
| method | n | median signed % | mean signed % | median APE % | MAPE % | p90 APE % |
|---|---|---|---|---|---|---|
| 1 auto (carve, shell 0.7) | 6 | -23.0 | -21.9 | 23.0 | 21.9 | 26.2 |
| 2 auto, shell off | 6 | -23.0 | -21.9 | 23.0 | 21.9 | 26.2 |
| 4 plane + underside | 6 | -23.0 | -21.9 | 23.0 | 21.9 | 26.2 |
| 5 SAM 3D shape fit | - | - | - | - | - | - |

### Shape-type breakdown (closed-mesh truth), orbit: median signed % / median APE % (n)
| method | rounded single | flat | pile | irregular |
|---|---|---|---|---|
| 1 auto (carve, shell 0.7) | -4.8 / 5.0 (28) | -4.3 / 5.9 (12) | -3.0 / 3.9 (36) | -0.3 / 3.1 (23) |
| 2 auto, shell off | +4.3 / 4.3 (28) | +5.1 / 5.1 (12) | +10.0 / 10.0 (36) | +9.4 / 9.4 (23) |
| 3 auto + pose-correct | -5.1 / 5.1 (28) | -5.4 / 7.1 (12) | -3.1 / 4.9 (36) | -0.8 / 3.0 (23) |
| 4 plane + underside | -8.4 / 8.4 (28) | -3.2 / 11.4 (12) | -0.2 / 6.7 (36) | +0.3 / 3.9 (23) |
| 5 SAM 3D shape fit | - | - | - | - |

### Shape-type breakdown (closed-mesh truth), top1: median signed % / median APE % (n)
| method | rounded single | flat | pile | irregular |
|---|---|---|---|---|
| 1 auto (carve, shell 0.7) | -10.9 / 10.9 (28) | -7.6 / 13.8 (12) | +2.5 / 8.4 (36) | +5.8 / 6.9 (23) |
| 2 auto, shell off | -10.9 / 10.9 (28) | -7.6 / 13.8 (12) | +2.5 / 8.4 (36) | +5.8 / 6.9 (23) |
| 4 plane + underside | -10.9 / 10.9 (28) | -7.6 / 13.8 (12) | +2.5 / 8.4 (36) | +5.8 / 6.9 (23) |
| 5 SAM 3D shape fit | - | - | - | - |

### Secondary: pipeline mass (oracle name, foodscan density table) vs weighed mass_g, all objects (volume methods 1, 2, 4)
| method | n | median signed % | mean signed % | median APE % | MAPE % | p90 APE % |
|---|---|---|---|---|---|---|
| 1 auto (carve, shell 0.7) / orbit | 105 | -21.9 | -11.1 | 26.5 | 33.4 | 49.5 |
| 1 auto (carve, shell 0.7) / top1 | 105 | -4.0 | +9.8 | 18.8 | 31.9 | 61.4 |
| 2 auto, shell off / orbit | 105 | -13.2 | -1.3 | 23.0 | 31.7 | 47.7 |
| 2 auto, shell off / top1 | 105 | -4.0 | +9.8 | 18.8 | 31.9 | 61.4 |
| 4 plane + underside / orbit | 105 | -5.1 | +7.0 | 18.3 | 30.4 | 53.7 |
| 4 plane + underside / top1 | 105 | -4.0 | +9.8 | 18.8 | 31.9 | 61.4 |

### Drifted orbit scans (depth sigma 2.8 mm, perturb_poses drift, translation RMS 4-21 mm): 2x2 shell x pose-correct, closed-mesh truth
| method | n | median signed % | mean signed % | median APE % | MAPE % | p90 APE % |
|---|---|---|---|---|---|---|
| auto (shell 0.7) | 99 | -7.9 | -14.7 | 13.2 | 22.5 | 61.2 |
| auto, shell off | 99 | -4.5 | -12.2 | 10.6 | 21.0 | 59.3 |
| auto + pose-correct (shell 0.7) | 99 | -25.9 | -30.6 | 26.5 | 32.7 | 73.3 |
| auto + pose-correct, shell off | 99 | -17.6 | -22.7 | 18.3 | 27.2 | 68.8 |

per type (median signed / median APE, n):
| method | rounded single | flat | pile | irregular |
|---|---|---|---|---|
| auto (shell 0.7) | -10.1 / 10.8 (28) | -7.9 / 17.2 (12) | -5.4 / 17.7 (36) | -4.9 / 12.2 (23) |
| auto, shell off | -8.5 / 9.3 (28) | -2.5 / 17.1 (12) | -2.5 / 18.9 (36) | -1.1 / 11.3 (23) |
| auto + pose-correct (shell 0.7) | -24.0 / 24.0 (28) | -24.2 / 24.2 (12) | -22.5 / 24.9 (36) | -35.1 / 35.1 (23) |
| auto + pose-correct, shell off | -14.8 / 14.8 (28) | -18.5 / 18.5 (12) | -13.2 / 17.7 (36) | -27.0 / 27.0 (23) |
