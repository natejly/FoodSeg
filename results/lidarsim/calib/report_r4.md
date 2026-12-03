| id | statistic | real | clean | d0 | d1 | d2 | d3 | d4 | d5 | d6 | d7 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | flat 9x9 patch RMS median (mm) | 0.1502 | 0.03606 FAIL | 0.3894 FAIL | 0.3894 FAIL | 0.308 FAIL | 0.3895 FAIL | 0.3755 FAIL | 0.3745 FAIL | 0.3737 FAIL | 0.3894 FAIL |
| P1a | patch RMS 0.2-0.3 m (mm) | 0.1892 | 0.02952 | 0.2711 | 0.2705 | 0.2128 | 0.2701 | 0.2568 | 0.2558 | 0.2552 | 0.2705 |
| P1b | patch RMS 0.3-0.4 m (mm) | 0.1443 | 0.03654 | 0.467 | 0.4646 | 0.3596 | 0.466 | 0.4507 | 0.45 | 0.4494 | 0.4646 |
| P1c | patch RMS 0.4-0.5 m (mm) | 0.1825 | 0.05908 | 0.776 | 0.7776 | 0.579 | 0.777 | 0.76 | 0.7589 | 0.7589 | 0.7776 |
| P2 | 3 px high-pass sigma (mm) | 0.2273 | 0.06784 FAIL | 0.4519 FAIL | 0.4514 FAIL | 0.3785 FAIL | 0.4516 FAIL | 0.424 FAIL | 0.4235 FAIL | 0.4232 FAIL | 0.4514 FAIL |
| P3a | PSD slope 0.2-0.5 c/px | -2.382 | -3.144 FAIL | -6.616 FAIL | -6.61 FAIL | -6.364 FAIL | -6.599 FAIL | -8.007 FAIL | -8.044 FAIL | -8.041 FAIL | -6.61 FAIL |
| P3b | PSD at 0.3 c/px (mm^2) | 0.03925 | 0.3347 FAIL | 0.1142 FAIL | 0.1147 FAIL | 0.105 FAIL | 0.1128 FAIL | 0.09846 FAIL | 0.1018 FAIL | 0.102 FAIL | 0.1147 FAIL |
| P4a | edge width median (px) | 3.378 | 1.799 FAIL | 3.818 PASS | 3.811 PASS | 3.837 PASS | 3.82 PASS | 3.738 PASS | 3.729 PASS | 3.726 PASS | 3.811 PASS |
| P4b | share of edges <= 1.5 px | 0.002405 | 0.2976 FAIL | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS | 0 PASS |
| P5a | edge RGB-gradient rank | 0.945 | 0.8421 FAIL | 0.7647 FAIL | 0.7658 FAIL | 0.7768 FAIL | 0.7645 FAIL | 0.7803 FAIL | 0.7819 FAIL | 0.7819 FAIL | 0.7658 FAIL |
| P5b | corr(log depth grad, RGB grad) | 0.4265 | 0.3985 PASS | 0.4304 PASS | 0.4326 PASS | 0.4533 PASS | 0.4302 PASS | 0.4308 PASS | 0.4334 PASS | 0.4331 PASS | 0.4326 PASS |
| P6a | conf 2 share | 0.9895 | 1 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS | 0.99 PASS |
| P6b | conf 1 share | 0.008118 | 0 FAIL | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS | 0.006999 PASS |
| P6c | conf 0 share | 0.002421 | 0 FAIL | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS | 0.003011 PASS |
| P7a | low-conf px touching low-conf px | 0.9954 | n/a | 0.9678 FAIL | 0.9684 FAIL | 0.9702 PASS | 0.9682 FAIL | 0.9681 FAIL | 0.9681 FAIL | 0.9678 FAIL | 0.9684 FAIL |
| P7b | abs residual vs 7x7 median, low-conf non-edge (mm) | 0.5368 | n/a | 0.5237 PASS | 0.5177 PASS | 0.4662 PASS | 0.5227 PASS | 0.4787 PASS | 0.4724 PASS | 0.4841 PASS | 0.5177 PASS |
| P8 | temporal sigma 3-6 cm baseline, conf 2 (mm) | 1.877 | 1.881 PASS | 2.719 FAIL | 2.717 FAIL | 2.675 FAIL | 2.715 FAIL | 2.714 FAIL | 2.708 FAIL | 2.704 FAIL | 2.717 FAIL |
| | targets passed | | 3/14 | 7/14 | 7/14 | 8/14 | 7/14 | 7/14 | 7/14 | 7/14 | 7/14 |
