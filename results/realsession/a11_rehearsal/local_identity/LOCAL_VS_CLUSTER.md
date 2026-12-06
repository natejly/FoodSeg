# Rehearsal (i) repeated on the Linux machine: the local values against the cluster's values of rehearsal (i) (development scans; nothing is selected from it)

Pass mark 0.5 % or 0.2 mL (the tolerance of rehearsal (i)); difference = local minus cluster; the largest difference of every arm is printed whatever it is.  **ALL ROWS WITHIN THE PASS MARK** (52 comparisons, 39 of them exactly equal).

| arm | comparisons | exactly equal | within the pass mark | largest absolute difference, mL | largest absolute relative difference, % |
|---|---|---|---|---|---|
| S_raw (diagnostic) | 4 | 4 | 4 | 0 | 0 |
| S_ext | 4 | 3 | 4 | 5.68e-14 | 7.27e-14 |
| S_fuse | 4 | 4 | 4 | 0 | 0 |
| F_old | 4 | 4 | 4 | 0 | 0 |
| S_mid_old | 4 | 4 | 4 | 0 | 0 |
| F | 4 | 4 | 4 | 0 | 0 |
| S_mid | 4 | 4 | 4 | 0 | 0 |
| H5 | 4 | 4 | 4 | 0 | 0 |
| H6 | 4 | 4 | 4 | 0 | 0 |
| E5 | 4 | 2 | 4 | 4.26e-13 | 1.88e-13 |
| E6 | 4 | 2 | 4 | 3.98e-13 | 1.76e-13 |
| E1 (plane closing of the auto run) | 4 | 0 | 4 | 2.84e-13 | 1.15e-13 |
| E2 (forced carve of the carve run) | 4 | 0 | 4 | 8.14e-07 | 5.86e-07 |

Rows with the cell, the local value and the cluster's value are in `local_vs_cluster.csv`.
