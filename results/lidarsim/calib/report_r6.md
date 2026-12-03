| id | statistic | real | clean | u0 | u1 | u2 | u3 | u4 | u5 | u6 | u7 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | flat 9x9 patch RMS median (mm) | 0.1502 | 0.03606 FAIL | 0.1883 PASS | 0.1819 PASS | 0.1757 PASS | 0.1821 PASS | 0.1822 PASS | 0.1293 PASS | 0.2073 PASS | 0.186 PASS |
| P1a | patch RMS 0.2-0.3 m (mm) | 0.1892 | 0.02952 | 0.1459 | 0.1411 | 0.1363 | 0.1412 | 0.1412 | 0.1038 | 0.1588 | 0.1444 |
| P1b | patch RMS 0.3-0.4 m (mm) | 0.1443 | 0.03654 | 0.2429 | 0.2344 | 0.227 | 0.2346 | 0.2347 | 0.1826 | 0.2617 | 0.2392 |
| P1c | patch RMS 0.4-0.5 m (mm) | 0.1825 | 0.05908 | 0.3515 | 0.3377 | 0.3269 | 0.3378 | 0.338 | 0.2263 | 0.3656 | 0.3424 |
| P2 | 3 px high-pass sigma (mm) | 0.2273 | 0.06784 FAIL | 0.2545 PASS | 0.2579 PASS | 0.2616 PASS | 0.2579 PASS | 0.258 PASS | 0.2234 PASS | 0.2911 PASS | 0.2631 PASS |
| P3a | PSD slope 0.2-0.5 c/px | -2.382 | -3.144 FAIL | -6.802 FAIL | -8.151 FAIL | -8.087 FAIL | -8.147 FAIL | -8.138 FAIL | -8.023 FAIL | -8.165 FAIL | -8.158 FAIL |
| P3b | PSD at 0.3 c/px (mm^2) | 0.03925 | 0.3347 FAIL | 0.1157 FAIL | 0.05505 PASS | 0.02457 PASS | 0.05506 PASS | 0.05505 PASS | 0.05203 PASS | 0.0575 PASS | 0.05476 PASS |
| P4a | edge width median (px) | 3.378 | 1.799 FAIL | 3.12 PASS | 3.664 PASS | 4.131 FAIL | 3.665 PASS | 3.666 PASS | 3.75 PASS | 3.714 PASS | 3.675 PASS |
| P4b | share of edges <= 1.5 px | 0.002405 | 0.2976 FAIL | 9.282e-06 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS |
| P5a | edge RGB-gradient rank | 0.945 | 0.8421 FAIL | 0.8287 FAIL | 0.8294 FAIL | 0.8295 FAIL | 0.829 FAIL | 0.8287 FAIL | 0.8148 FAIL | 0.8232 FAIL | 0.8281 FAIL |
| P5b | corr(log depth grad, RGB grad) | 0.4265 | 0.3985 PASS | 0.4949 PASS | 0.4686 PASS | 0.4429 PASS | 0.4685 PASS | 0.4685 PASS | 0.4397 PASS | 0.4639 PASS | 0.468 PASS |
| P6a | conf 2 share | 0.9895 | 1 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS |
| P6b | conf 1 share | 0.008118 | 0 FAIL | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS |
| P6c | conf 0 share | 0.002421 | 0 FAIL | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS |
| P7a | low-conf px touching low-conf px | 0.9954 | n/a | 0.9723 PASS | 0.9725 PASS | 0.9724 PASS | 0.9725 PASS | 0.9725 PASS | 0.953 FAIL | 0.9728 PASS | 0.9724 PASS |
| P7b | abs residual vs 7x7 median, low-conf non-edge (mm) | 0.5368 | n/a | 0.3447 FAIL | 0.3727 PASS | 0.417 PASS | 0.4016 PASS | 0.4417 PASS | 0.5601 PASS | 0.3976 PASS | 0.4 PASS |
| P8 | temporal sigma 3-6 cm baseline, conf 2 (mm) | 1.877 | 1.881 PASS | 2.662 FAIL | 2.669 FAIL | 2.676 FAIL | 2.669 FAIL | 2.669 FAIL | 2.252 PASS | 2.733 FAIL | 2.675 FAIL |
| | targets passed | | 3/14 | 9/14 | 11/14 | 10/14 | 11/14 | 11/14 | 11/14 | 11/14 | 11/14 |
