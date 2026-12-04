# Frame subsampling: how much the three grid phases of one (scan, N) share (from the subsample.json of the derived folders)

Jaccard = frames kept by both phases / frames kept by either, mean over the pairs of phases; 'in every phase' = frames kept by all phases; 'distinct' = frames kept by at least one phase. A low overlap means the phases are close to independent draws of N frames from the scan.

| scan | N | phases | kept per phase | Jaccard (mean over pairs) | in every phase | distinct frames over the phases |
|---|---|---|---|---|---|---|
| 212836 | 48 | 3 | 48 | 0.01 | 1 | 142 |
| 212836 | 96 | 3 | 96 | 0.01 | 1 | 286 |
| 212836 | 128 | 3 | 128 | 0.14 | 1 | 292 |
| 213105 | 48 | 3 | 48 | 0.01 | 1 | 142 |
| 213105 | 96 | 3 | 96 | 0.17 | 1 | 207 |
| 213105 | 128 | 3 | 128 | 0.30 | 1 | 207 |
