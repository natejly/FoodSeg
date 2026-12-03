| id | statistic | real | clean | f_low | f_nom | f_high | f_nom_g36 | sim_lidar | sim_v3 | sim_v3p |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | flat 9x9 patch RMS median (mm) | 0.1502 | 0.03606 FAIL | 0.1822 PASS | 0.1861 PASS | 0.2075 PASS | 0.1337 PASS | 0.5255 FAIL | 0.5636 FAIL | 0.6195 FAIL |
| P1a | patch RMS 0.2-0.3 m (mm) | 0.1892 | 0.02952 | 0.1412 | 0.1444 | 0.1588 | 0.106 | 0.3726 | 0.3851 | 0.4193 |
| P1b | patch RMS 0.3-0.4 m (mm) | 0.1443 | 0.03654 | 0.2347 | 0.2392 | 0.2618 | 0.1851 | 0.6555 | 0.6728 | 0.7631 |
| P1c | patch RMS 0.4-0.5 m (mm) | 0.1825 | 0.05908 | 0.338 | 0.3428 | 0.366 | 0.2344 | 0.8718 | 1.141 | 1.295 |
| P2 | 3 px high-pass sigma (mm) | 0.2273 | 0.06784 FAIL | 0.258 PASS | 0.2631 PASS | 0.2911 PASS | 0.2307 PASS | 0.3549 FAIL | 0.6422 FAIL | 0.6774 FAIL |
| P3a | PSD slope 0.2-0.5 c/px | -2.382 | -3.144 FAIL | -8.138 FAIL | -8.149 FAIL | -8.154 FAIL | -8.01 FAIL | -0.4067 FAIL | -3.867 FAIL | -3.26 FAIL |
| P3b | PSD at 0.3 c/px (mm^2) | 0.03925 | 0.3347 FAIL | 0.05505 PASS | 0.05478 PASS | 0.05751 PASS | 0.05168 PASS | 0.4925 FAIL | 0.4647 FAIL | 0.8542 FAIL |
| P4a | edge width median (px) | 3.378 | 1.799 FAIL | 3.666 PASS | 3.676 PASS | 3.714 PASS | 3.764 PASS | 3.84 PASS | 3.471 PASS | 2.187 FAIL |
| P4b | share of edges <= 1.5 px | 0.002405 | 0.2976 FAIL | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0.001083 PASS | 0.05863 FAIL | 0.3649 FAIL |
| P5a | edge RGB-gradient rank | 0.945 | 0.8421 FAIL | 0.8287 FAIL | 0.8278 FAIL | 0.8229 FAIL | 0.8129 FAIL | 0.7585 FAIL | 0.7221 FAIL | 0.7634 FAIL |
| P5b | corr(log depth grad, RGB grad) | 0.4265 | 0.3985 PASS | 0.4685 PASS | 0.4679 PASS | 0.4639 PASS | 0.4392 PASS | 0.3253 FAIL | 0.3821 PASS | 0.4762 PASS |
| P6a | conf 2 share | 0.9895 | 1 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.9659 PASS | 0.993 PASS | 0.99 PASS |
| P6b | conf 1 share | 0.008118 | 0 FAIL | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.02663 FAIL | 0.003038 FAIL | 0.006999 PASS |
| P6c | conf 0 share | 0.002421 | 0 FAIL | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.007421 FAIL | 0.004006 FAIL | 0.003011 PASS |
| P7a | low-conf px touching low-conf px | 0.9954 | n/a | 0.9725 PASS | 0.9724 PASS | 0.9728 PASS | 0.9531 FAIL | 0.2038 FAIL | 0.9728 PASS | 0.9694 FAIL |
| P7b | abs residual vs 7x7 median, low-conf non-edge (mm) | 0.5368 | n/a | 0.4417 PASS | 0.4395 PASS | 0.4372 PASS | 0.5941 PASS | 3.022 FAIL | 1.108 FAIL | 0.9064 FAIL |
| P8 | temporal sigma 3-6 cm baseline, conf 2 (mm) | 1.877 | 1.881 PASS | 2.669 FAIL | 2.675 FAIL | 2.733 FAIL | 2.259 PASS | 2.836 FAIL | 2.876 FAIL | 2.831 FAIL |
| | targets passed | | 3/14 | 11/14 | 11/14 | 11/14 | 11/14 | 3/14 | 4/14 | 4/14 |
