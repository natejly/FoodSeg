| id | statistic | real | clean | n0 | n1 | n2 | n3 | n4 | n5 | n6 | n7 | sim_lidar | sim_v3p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | flat 9x9 patch RMS median (mm) | n/a | 0.03606 n/a | 0.6195 n/a | 0.5539 n/a | 0.5148 n/a | 0.5603 n/a | 0.5095 n/a | 0.5325 n/a | 0.5004 n/a | 0.5095 n/a | 0.5255 n/a | 0.6195 n/a |
| P1a | patch RMS 0.2-0.3 m (mm) | n/a | 0.02952 n/a | 0.4193 n/a | 0.3804 n/a | 0.3581 n/a | 0.3866 n/a | 0.354 n/a | 0.3671 n/a | 0.3502 n/a | 0.353 n/a | 0.3726 n/a | 0.4193 n/a |
| P1b | patch RMS 0.3-0.4 m (mm) | n/a | 0.03654 n/a | 0.7631 n/a | 0.6855 n/a | 0.6392 n/a | 0.6953 n/a | 0.6329 n/a | 0.6571 n/a | 0.6235 n/a | 0.6334 n/a | 0.6555 n/a | 0.7631 n/a |
| P1c | patch RMS 0.4-0.5 m (mm) | n/a | 0.05908 n/a | 1.295 n/a | 1.153 n/a | 1.078 n/a | 1.17 n/a | 1.066 n/a | 1.111 n/a | 1.05 n/a | 1.071 n/a | 0.8718 n/a | 1.295 n/a |
| P2 | 3 px high-pass sigma (mm) | n/a | 0.06784 n/a | 0.6774 n/a | 0.5837 n/a | 0.5141 n/a | 0.6108 n/a | 0.5063 n/a | 0.5371 n/a | 0.4686 n/a | 0.5108 n/a | 0.3549 n/a | 0.6774 n/a |
| P3a | PSD slope 0.2-0.5 c/px | n/a | -3.144 n/a | -3.26 n/a | -3.354 n/a | -3.266 n/a | -3.269 n/a | -3.28 n/a | -3.426 n/a | -3.235 n/a | -3.27 n/a | -0.4067 n/a | -3.26 n/a |
| P3b | PSD at 0.3 c/px (mm^2) | n/a | 0.3347 n/a | 0.8542 n/a | 0.6312 n/a | 0.6126 n/a | 0.6042 n/a | 0.5988 n/a | 0.6532 n/a | 0.6494 n/a | 0.6205 n/a | 0.4925 n/a | 0.8542 n/a |
| P4a | edge width median (px) | n/a | 1.799 n/a | 2.187 n/a | 2.129 n/a | 1.905 n/a | 1.991 n/a | 1.874 n/a | 2.158 n/a | 2.07 n/a | 1.904 n/a | 3.84 n/a | 2.187 n/a |
| P4b | share of edges <= 1.5 px | n/a | 0.2976 n/a | 0.3649 n/a | 0.376 n/a | 0.3908 n/a | 0.3811 n/a | 0.3923 n/a | 0.3755 n/a | 0.3821 n/a | 0.3911 n/a | 0.001083 n/a | 0.3649 n/a |
| P5a | edge RGB-gradient rank | n/a | 0.8421 n/a | 0.7634 n/a | 0.7767 n/a | 0.7955 n/a | 0.786 n/a | 0.7999 n/a | 0.7747 n/a | 0.7828 n/a | 0.7957 n/a | 0.7585 n/a | 0.7634 n/a |
| P5b | corr(log depth grad, RGB grad) | n/a | 0.3985 n/a | 0.4762 n/a | 0.478 n/a | 0.4778 n/a | 0.4784 n/a | 0.4785 n/a | 0.4777 n/a | 0.477 n/a | 0.478 n/a | 0.3253 n/a | 0.4762 n/a |
| P6a | conf 2 share | n/a | 1 n/a | 0.99 n/a | 0.99 n/a | 0.99 n/a | 0.99 n/a | 0.99 n/a | 0.99 n/a | 0.99 n/a | 0.99 n/a | 0.9659 n/a | 0.99 n/a |
| P6b | conf 1 share | n/a | 0 n/a | 0.006999 n/a | 0.006999 n/a | 0.006999 n/a | 0.006999 n/a | 0.006999 n/a | 0.006999 n/a | 0.006999 n/a | 0.006999 n/a | 0.02663 n/a | 0.006999 n/a |
| P6c | conf 0 share | n/a | 0 n/a | 0.003011 n/a | 0.003011 n/a | 0.003011 n/a | 0.003011 n/a | 0.003011 n/a | 0.003011 n/a | 0.003011 n/a | 0.003011 n/a | 0.007421 n/a | 0.003011 n/a |
| P7a | low-conf px touching low-conf px | n/a | n/a | 0.9694 n/a | 0.9694 n/a | 0.9694 n/a | 0.9694 n/a | 0.9694 n/a | 0.9694 n/a | 0.9694 n/a | 0.9692 n/a | 0.2038 n/a | 0.9694 n/a |
| P7b | abs residual vs 7x7 median, low-conf non-edge (mm) | n/a | n/a | 0.9064 n/a | 0.6901 n/a | 0.5762 n/a | 0.7399 n/a | 0.6246 n/a | 0.6367 n/a | 0.5139 n/a | 0.577 n/a | 3.022 n/a | 0.9064 n/a |
| P8 | temporal sigma 3-6 cm baseline, conf 2 (mm) | n/a | 1.881 n/a | 2.831 n/a | 2.826 n/a | 2.827 n/a | 2.914 n/a | 2.916 n/a | 2.797 n/a | 2.78 n/a | 2.801 n/a | 2.836 n/a | 2.831 n/a |
| | targets passed | | 0/14 | 0/14 | 0/14 | 0/14 | 0/14 | 0/14 | 0/14 | 0/14 | 0/14 | 0/14 | 0/14 |
