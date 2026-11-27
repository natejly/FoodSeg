# LiDAR vs TrueDepth mass error on weighed foods

**STATUS: PENDING USER SCANS.** No numbers below yet; the table is a template. Do not cite this file until it is filled in.

## Purpose
Put a first number on the TrueDepth (front camera) mode next to LiDAR through the full app path. The app marks TrueDepth results "accuracy not yet measured"; this file is where that gets measured, in a tiny pilot.

## Protocol
1. Pick 2-3 foods and weigh each on a kitchen scale (grams, to 1 g). The scale mass is ground truth.
2. Scan each food once in LiDAR mode and once in TrueDepth mode with the iPhone app (same plate, table and lighting), and upload each through the app to the laptop server on Bouchet (`docs/demo_runbook.md`).
3. Read mass per item from the meal result (or `server/data/results/<meal>/result.json`) and the `pose_source` field.
4. Error % = (predicted - scale) / scale * 100, signed.

## Results (fill in)
| Food | Scale mass (g) | LiDAR mass (g) | LiDAR error % | TrueDepth mass (g) | TrueDepth error % | pose_source |
|---|---|---|---|---|---|---|
| | | | | | | |
| | | | | | | |
| | | | | | | |

## Caveat
n is 2-3 foods, one scan per mode each. These are numbers, not accuracy claims: no confidence intervals, no generalisation to other foods, plates or phones.
