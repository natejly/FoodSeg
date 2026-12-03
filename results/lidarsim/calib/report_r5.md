| id | statistic | real | clean | t0 | t1 | t2 | t3 | t4 | t5 | t6 | t7 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | flat 9x9 patch RMS median (mm) | 0.1502 | 0.03606 FAIL | 0.181 PASS | 0.1818 PASS | 0.1835 PASS | 0.219 FAIL | 0.269 FAIL | 0.2196 FAIL | 0.2199 FAIL | 0.2413 FAIL |
| P1a | patch RMS 0.2-0.3 m (mm) | 0.1892 | 0.02952 | 0.1399 | 0.1406 | 0.1428 | 0.1672 | 0.2011 | 0.1676 | 0.168 | 0.1839 |
| P1b | patch RMS 0.3-0.4 m (mm) | 0.1443 | 0.03654 | 0.2364 | 0.236 | 0.2396 | 0.2715 | 0.3171 | 0.2722 | 0.2717 | 0.2954 |
| P1c | patch RMS 0.4-0.5 m (mm) | 0.1825 | 0.05908 | 0.3442 | 0.3444 | 0.3441 | 0.3861 | 0.4437 | 0.3856 | 0.3847 | 0.41 |
| P2 | 3 px high-pass sigma (mm) | 0.2273 | 0.06784 FAIL | 0.2409 PASS | 0.2415 PASS | 0.2445 PASS | 0.3083 PASS | 0.3768 FAIL | 0.309 PASS | 0.309 PASS | 0.3333 FAIL |
| P3a | PSD slope 0.2-0.5 c/px | -2.382 | -3.144 FAIL | -7.107 FAIL | -7.102 FAIL | -7.099 FAIL | -6.07 FAIL | -3.578 FAIL | -6.052 FAIL | -6.086 FAIL | -6.153 FAIL |
| P3b | PSD at 0.3 c/px (mm^2) | 0.03925 | 0.3347 FAIL | 0.1131 FAIL | 0.1138 FAIL | 0.114 FAIL | 0.1264 FAIL | 0.1421 FAIL | 0.1261 FAIL | 0.1274 FAIL | 0.1324 FAIL |
| P4a | edge width median (px) | 3.378 | 1.799 FAIL | 3.05 PASS | 3.051 PASS | 3.051 PASS | 3.268 PASS | 3.357 PASS | 3.269 PASS | 3.272 PASS | 3.319 PASS |
| P4b | share of edges <= 1.5 px | 0.002405 | 0.2976 FAIL | 2.807e-06 PASS | 6.194e-06 PASS | 2.805e-06 PASS | 9.636e-06 PASS | 9.099e-06 PASS | 9.638e-06 PASS | 9.66e-06 PASS | 0 PASS |
| P5a | edge RGB-gradient rank | 0.945 | 0.8421 FAIL | 0.8466 FAIL | 0.8464 FAIL | 0.8462 FAIL | 0.802 FAIL | 0.7904 FAIL | 0.802 FAIL | 0.8019 FAIL | 0.7985 FAIL |
| P5b | corr(log depth grad, RGB grad) | 0.4265 | 0.3985 PASS | 0.4951 PASS | 0.4951 PASS | 0.4951 PASS | 0.4948 PASS | 0.4941 PASS | 0.4948 PASS | 0.4946 PASS | 0.49 PASS |
| P6a | conf 2 share | 0.9895 | 1 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS |
| P6b | conf 1 share | 0.008118 | 0 FAIL | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS |
| P6c | conf 0 share | 0.002421 | 0 FAIL | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS |
| P7a | low-conf px touching low-conf px | 0.9954 | n/a | 0.9726 PASS | 0.9726 PASS | 0.9725 PASS | 0.9726 PASS | 0.9726 PASS | 0.9726 PASS | 0.9723 PASS | 0.9728 PASS |
| P7b | abs residual vs 7x7 median, low-conf non-edge (mm) | 0.5368 | n/a | 0.3329 FAIL | 0.3329 FAIL | 0.333 FAIL | 0.3949 PASS | 0.4906 PASS | 0.3951 PASS | 0.3946 PASS | 0.383 PASS |
| P8 | temporal sigma 3-6 cm baseline, conf 2 (mm) | 1.877 | 1.881 PASS | 2.657 FAIL | 2.661 FAIL | 2.668 FAIL | 2.664 FAIL | 2.67 FAIL | 2.667 FAIL | 2.668 FAIL | 2.732 FAIL |
| | targets passed | | 3/14 | 9/14 | 9/14 | 9/14 | 9/14 | 8/14 | 9/14 | 9/14 | 8/14 |
