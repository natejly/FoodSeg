| id | statistic | real | clean | r0 | r1 | r2 | r3 | r4 | r5 | r6 | r7 | sim_lidar | sim_v3p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | flat 9x9 patch RMS median (mm) | 0.1502 | 0.03606 FAIL | 0.3273 FAIL | 0.3125 FAIL | 0.3864 FAIL | 0.2794 FAIL | 0.3203 FAIL | 0.333 FAIL | 0.3274 FAIL | 0.3403 FAIL | 0.5255 FAIL | 0.6195 FAIL |
| P1a | patch RMS 0.2-0.3 m (mm) | 0.1892 | 0.02952 | 0.2168 | 0.2149 | 0.259 | 0.1833 | 0.2144 | 0.2203 | 0.2168 | 0.2311 | 0.3726 | 0.4193 |
| P1b | patch RMS 0.3-0.4 m (mm) | 0.1443 | 0.03654 | 0.3869 | 0.3542 | 0.4688 | 0.3251 | 0.3788 | 0.3936 | 0.3869 | 0.4038 | 0.6555 | 0.7631 |
| P1c | patch RMS 0.4-0.5 m (mm) | 0.1825 | 0.05908 | 0.6423 | 0.5913 | 0.7866 | 0.533 | 0.6241 | 0.6555 | 0.6425 | 0.6568 | 0.8718 | 1.295 |
| P2 | 3 px high-pass sigma (mm) | 0.2273 | 0.06784 FAIL | 0.4247 FAIL | 0.3923 FAIL | 0.4478 FAIL | 0.3956 FAIL | 0.4124 FAIL | 0.4356 FAIL | 0.4248 FAIL | 0.4411 FAIL | 0.3549 FAIL | 0.6774 FAIL |
| P3a | PSD slope 0.2-0.5 c/px | -2.382 | -3.144 FAIL | -12 FAIL | -11.42 FAIL | -7.773 FAIL | -10.93 FAIL | -10.7 FAIL | -11.52 FAIL | -11.86 FAIL | -11.88 FAIL | -0.4067 FAIL | -3.26 FAIL |
| P3b | PSD at 0.3 c/px (mm^2) | 0.03925 | 0.3347 FAIL | 0.0241 PASS | 0.01492 FAIL | 0.1214 FAIL | 0.005017 FAIL | 0.02529 PASS | 0.02307 PASS | 0.02412 PASS | 0.02484 PASS | 0.4925 FAIL | 0.8542 FAIL |
| P4a | edge width median (px) | 3.378 | 1.799 FAIL | 4.455 FAIL | 5.092 FAIL | 3.502 PASS | 5.141 FAIL | 4.453 FAIL | 4.442 FAIL | 4.456 FAIL | 4.475 FAIL | 3.84 PASS | 2.187 FAIL |
| P4b | share of edges <= 1.5 px | 0.002405 | 0.2976 FAIL | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0.001083 PASS | 0.3649 FAIL |
| P5a | edge RGB-gradient rank | 0.945 | 0.8421 FAIL | 0.7726 FAIL | 0.7289 FAIL | 0.7746 FAIL | 0.7711 FAIL | 0.7737 FAIL | 0.7748 FAIL | 0.7726 FAIL | 0.7692 FAIL | 0.7585 FAIL | 0.7634 FAIL |
| P5b | corr(log depth grad, RGB grad) | 0.4265 | 0.3985 PASS | 0.3992 PASS | 0.3268 FAIL | 0.441 PASS | 0.3603 PASS | 0.3994 PASS | 0.3991 PASS | 0.3992 PASS | 0.3945 PASS | 0.3253 FAIL | 0.4762 PASS |
| P6a | conf 2 share | 0.9895 | 1 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.9659 PASS | 0.99 PASS |
| P6b | conf 1 share | 0.008118 | 0 FAIL | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.02663 FAIL | 0.006999 PASS |
| P6c | conf 0 share | 0.002421 | 0 FAIL | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.007421 FAIL | 0.003011 PASS |
| P7a | low-conf px touching low-conf px | 0.9954 | n/a | 0.9687 FAIL | 0.9664 FAIL | 0.9684 FAIL | 0.9687 FAIL | 0.9686 FAIL | 0.9687 FAIL | 0.9595 FAIL | 0.968 FAIL | 0.2038 FAIL | 0.9694 FAIL |
| P7b | abs residual vs 7x7 median, low-conf non-edge (mm) | 0.5368 | n/a | 0.6078 PASS | 0.5965 PASS | 0.523 PASS | 0.6608 PASS | 0.5876 PASS | 0.6213 PASS | 0.5432 PASS | 0.6031 PASS | 3.022 FAIL | 0.9064 FAIL |
| P8 | temporal sigma 3-6 cm baseline, conf 2 (mm) | 1.877 | 1.881 PASS | 2.686 FAIL | 2.875 FAIL | 2.691 FAIL | 2.693 FAIL | 2.691 FAIL | 2.694 FAIL | 2.686 FAIL | 2.748 FAIL | 2.836 FAIL | 2.831 FAIL |
| | targets passed | | 3/14 | 7/14 | 5/14 | 7/14 | 6/14 | 7/14 | 7/14 | 7/14 | 7/14 | 3/14 | 4/14 |
