| id | statistic | real | clean | s0 | s1 | s2 | s3 | s4 | s5 | s6 | s7 | sim_lidar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | flat 9x9 patch RMS median (mm) | 0.1502 | 0.03606 FAIL | 0.3894 FAIL | 0.39 FAIL | 0.3937 FAIL | 0.3752 FAIL | 0.3767 FAIL | 0.3757 FAIL | 0.6584 FAIL | 0.3454 FAIL | 0.5255 FAIL |
| P1a | patch RMS 0.2-0.3 m (mm) | 0.1892 | 0.02952 | 0.2672 | 0.2711 | 0.2762 | 0.2638 | 0.2707 | 0.2605 | 0.4669 | 0.2418 | 0.3726 |
| P1b | patch RMS 0.3-0.4 m (mm) | 0.1443 | 0.03654 | 0.4716 | 0.4664 | 0.4643 | 0.4388 | 0.4351 | 0.4465 | 0.8384 | 0.3973 | 0.6555 |
| P1c | patch RMS 0.4-0.5 m (mm) | 0.1825 | 0.05908 | 0.7824 | 0.7769 | 0.7637 | 0.7322 | 0.7198 | 0.7421 | 1.437 | 0.659 | 0.8718 |
| P2 | 3 px high-pass sigma (mm) | 0.2273 | 0.06784 FAIL | 0.4527 FAIL | 0.4516 FAIL | 0.45 FAIL | 0.4249 FAIL | 0.4141 FAIL | 0.4401 FAIL | 0.719 FAIL | 0.4172 FAIL | 0.3549 FAIL |
| P3a | PSD slope 0.2-0.5 c/px | -2.382 | -3.144 FAIL | -6.555 FAIL | -6.605 FAIL | -6.482 FAIL | -6.467 FAIL | -6.233 FAIL | -6.556 FAIL | -6.861 FAIL | -6.296 FAIL | -0.4067 FAIL |
| P3b | PSD at 0.3 c/px (mm^2) | 0.03925 | 0.3347 FAIL | 0.1349 FAIL | 0.1137 FAIL | 0.08608 FAIL | 0.1006 FAIL | 0.07123 PASS | 0.1105 FAIL | 0.1225 FAIL | 0.053 PASS | 0.4925 FAIL |
| P4a | edge width median (px) | 3.378 | 1.799 FAIL | 3.521 PASS | 3.82 PASS | 4.21 FAIL | 3.996 FAIL | 4.54 FAIL | 3.831 PASS | 3.796 PASS | 4.435 FAIL | 3.84 PASS |
| P4b | share of edges <= 1.5 px | 0.002405 | 0.2976 FAIL | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0.001083 PASS |
| P5a | edge RGB-gradient rank | 0.945 | 0.8421 FAIL | 0.7708 FAIL | 0.7645 FAIL | 0.7516 FAIL | 0.7481 FAIL | 0.7186 FAIL | 0.7652 FAIL | 0.7353 FAIL | 0.7475 FAIL | 0.7585 FAIL |
| P5b | corr(log depth grad, RGB grad) | 0.4265 | 0.3985 PASS | 0.441 PASS | 0.4302 PASS | 0.3963 PASS | 0.4059 PASS | 0.3414 FAIL | 0.4321 PASS | 0.3569 PASS | 0.3856 PASS | 0.3253 FAIL |
| P6a | conf 2 share | 0.9895 | 1 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.9659 PASS |
| P6b | conf 1 share | 0.008118 | 0 FAIL | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.02663 FAIL |
| P6c | conf 0 share | 0.002421 | 0 FAIL | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.007421 FAIL |
| P7a | low-conf px touching low-conf px | 0.9954 | n/a | 0.9684 FAIL | 0.9681 FAIL | 0.9672 FAIL | 0.9665 FAIL | 0.9661 FAIL | 0.9682 FAIL | 0.9607 FAIL | 0.967 FAIL | 0.2038 FAIL |
| P7b | abs residual vs 7x7 median, low-conf non-edge (mm) | 0.5368 | n/a | 0.5276 PASS | 0.5226 PASS | 0.5349 PASS | 0.542 PASS | 0.5682 PASS | 0.5221 PASS | 0.6939 PASS | 0.5636 PASS | 3.022 FAIL |
| P8 | temporal sigma 3-6 cm baseline, conf 2 (mm) | 1.877 | 1.881 PASS | 2.69 FAIL | 2.719 FAIL | 2.799 FAIL | 2.763 FAIL | 2.938 FAIL | 2.714 FAIL | 2.946 FAIL | 2.757 FAIL | 2.836 FAIL |
| | targets passed | | 3/14 | 7/14 | 7/14 | 6/14 | 6/14 | 6/14 | 7/14 | 7/14 | 7/14 | 3/14 |
