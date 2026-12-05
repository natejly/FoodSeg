# Render statistics of the DEV scenes (EASY-single, array mf3_scene 35788244; DEV scenes only; files render_tasks_dev.tsv, render_times_dev.tsv)

DEV tasks 51 (one task = one scene), scenes done 46, dead 5, scenes that needed a second attempt 9 (the dead ones included). Task wall hours in all: 30.99. First DEV task start 2026-12-05T01:51:09 (cluster time), last DEV task end 2026-12-05T05:08:00; span 3.28 h.

| partition | GPU | tasks | scenes done | dead | median task wall (min) | mean (min) | task wall hours |
|---|---|---|---|---|---|---|---|
| education_gpu | a5000 | 2 | 2 | 0 | 50.3 | 50.3 | 1.68 |
| gpu_h100 | h100 | 25 | 24 | 1 | 39.8 | 44.9 | 18.72 |
| gpu_rtx6000 | rtx_pro_6000_blackwell | 24 | 20 | 4 | 22.5 | 26.5 | 10.59 |

Median seconds per stage and attempt by GPU model (render_times_dev.tsv; stage rows of every attempt):

| GPU | rows (gen) | gen | T2 | T6 | qa | variants |
|---|---|---|---|---|---|---|
| NVIDIA_H100_80GB_HBM3 | 31 | 464 | 574 | 1056 | 15 | 68 |
| NVIDIA_RTX_A5000 | 2 | 618 | 784 | 1504 | 13 | 84 |
| NVIDIA_RTX_PRO_6000_Blackwell_Server_Edition | 27 | 303 | 358 | 620 | 10 | 41 |

