2026-12-04T22:29:07-05:00 [ctl] targets set: TARGET_CONFIRM=270 TARGET_VAL=0 TARGET_TRAIN=0 
2026-12-05T01:43:35-05:00 [ctl] started
2026-12-05T01:43:37-05:00 [f j35787899] start code 8146aa8e variants v3b_nom
2026-12-05T01:43:37-05:00 [f j35787899] successor 35787900 submitted
2026-12-05T01:43:39-05:00 [f j35787899] reconcile: 0 rows, 0 changed; plate accepted lists {'confirm': 0, 'val': 0, 'train': 0}
2026-12-05T01:43:40-05:00 [f j35787899] progress: accepted PLATE 0 (targets count plate scenes only; bowl accepted, not counted: 0): ; rejected 0; gen_failed 0; finalize_failed 0; 0.0 GB kept; claimed 0; accepted in last hour 0; sets done ['val', 'train'] | in flight 0
2026-12-05T01:43:41-05:00 [f j35787899] reconcile: 0 rows, 0 changed; plate accepted lists {'confirm': 0, 'val': 0, 'train': 0}
2026-12-05T01:44:41-05:00 [w0 j35787909_0] start on a1127u05n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T01:44:42-05:00 [w0 j35787909_0] scratch quota 11 %
2026-12-05T01:44:46-05:00 [w0 j35787909_0] gpu NVIDIA H100 80GB HBM3
2026-12-05T01:44:46-05:00 [w0 j35787909_0] gen s996000 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T01:47:58-05:00 [w1 j35788115_1] start on a1112u21n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T01:47:59-05:00 [w1 j35788115_1] scratch quota 11 %
2026-12-05T01:48:00-05:00 [w1 j35788115_1] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T01:48:00-05:00 [w1 j35788115_1] gen s997000 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T01:51:09-05:00 [w2 j35788288_2] start on a1127u15n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T01:51:09-05:00 [w3 j35788289_3] start on a1127u19n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T01:51:10-05:00 [w3 j35788289_3] scratch quota 11 %
2026-12-05T01:51:10-05:00 [w2 j35788288_2] scratch quota 11 %
2026-12-05T01:51:13-05:00 [w3 j35788289_3] gpu NVIDIA H100 80GB HBM3
2026-12-05T01:51:13-05:00 [w3 j35788289_3] gen s996001 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T01:51:14-05:00 [w2 j35788288_2] gpu NVIDIA H100 80GB HBM3
2026-12-05T01:51:14-05:00 [w2 j35788288_2] gen s997001 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T01:55:07-05:00 [w1 j35788115_1] s997000 a0 generated in 427s
2026-12-05T01:55:07-05:00 [w1 j35788115_1] gen s996002 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T01:55:20-05:00 [w0 j35787909_0] s996000 a0 generated in 634s
2026-12-05T01:55:20-05:00 [w0 j35787909_0] gen s997002 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T01:55:45-05:00 [f j35787899] qa gate on 2 scenes: s996000.a0 s997000.a0
2026-12-05T01:56:43-05:00 [f j35787899] s996000 a0 accepted (qa pass, variants v3b_nom 42s for 2 scenes)
2026-12-05T01:56:44-05:00 [f j35787899] s997000 a0 accepted (qa pass, variants v3b_nom 42s for 2 scenes)
2026-12-05T01:59:00-05:00 [f j35787899] progress: accepted PLATE 2 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 2/270 (v1 1 v2 1); rejected 0; gen_failed 0; finalize_failed 0; 0.7 GB kept; claimed 6; accepted in last hour 2; sets done ['val', 'train'] | in flight 4
2026-12-05T01:59:01-05:00 [f j35787899] reconcile: 2 rows, 0 changed; plate accepted lists {'confirm': 2, 'val': 0, 'train': 0}
2026-12-05T02:02:33-05:00 [w2 j35788288_2] s997001 a0 generated in 679s
2026-12-05T02:02:33-05:00 [w2 j35788288_2] gen s996003 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T02:02:46-05:00 [f j35787899] qa gate on 1 scenes: s997001.a0
2026-12-05T02:03:38-05:00 [f j35787899] s997001 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T02:04:04-05:00 [w1 j35788115_1] s996002 a0 generated in 536s
2026-12-05T02:04:04-05:00 [w1 j35788115_1] gen s997003 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T02:04:24-05:00 [f j35787899] qa gate on 1 scenes: s996002.a0
2026-12-05T02:05:09-05:00 [f j35787899] s996002 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T02:05:39-05:00 [w0 j35787909_0] s997002 a0 generated in 619s
2026-12-05T02:05:39-05:00 [w0 j35787909_0] gen s996004 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T02:05:55-05:00 [f j35787899] qa gate on 1 scenes: s997002.a0
2026-12-05T02:06:48-05:00 [f j35787899] s997002 a0 accepted (qa pass, variants v3b_nom 42s for 1 scenes)
2026-12-05T02:10:44-05:00 [w1 j35788115_1] s997003 a0 generated in 400s
2026-12-05T02:10:44-05:00 [w1 j35788115_1] gen s997004 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T02:11:20-05:00 [f j35787899] qa gate on 1 scenes: s997003.a0
2026-12-05T02:12:08-05:00 [f j35787899] s997003 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T02:13:35-05:00 [w2 j35788288_2] s996003 a0 generated in 661s
2026-12-05T02:13:35-05:00 [w2 j35788288_2] gen s996005 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T02:13:41-05:00 [f j35787899] qa gate on 1 scenes: s996003.a0
2026-12-05T02:14:39-05:00 [f j35787899] s996003 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T02:14:40-05:00 [f j35787899] progress: accepted PLATE 7 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 7/270 (v1 3 v2 4); rejected 0; gen_failed 0; finalize_failed 0; 2.4 GB kept; claimed 11; accepted in last hour 7; sets done ['val', 'train'] | in flight 4
2026-12-05T02:14:40-05:00 [f j35787899] reconcile: 7 rows, 0 changed; plate accepted lists {'confirm': 7, 'val': 0, 'train': 0}
2026-12-05T02:17:32-05:00 [w0 j35787909_0] s996004 a0 generated in 713s
2026-12-05T02:17:32-05:00 [w0 j35787909_0] gen s997005 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T02:17:41-05:00 [f j35787899] qa gate on 1 scenes: s996004.a0
2026-12-05T02:18:32-05:00 [f j35787899] s996004 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T02:18:45-05:00 [w1 j35788115_1] s997004 a0 generated in 481s
2026-12-05T02:18:45-05:00 [w1 j35788115_1] gen s996006 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T02:19:17-05:00 [f j35787899] qa gate on 1 scenes: s997004.a0
2026-12-05T02:20:09-05:00 [f j35787899] s997004 a0 accepted (qa pass, variants v3b_nom 40s for 1 scenes)
2026-12-05T02:25:03-05:00 [w2 j35788288_2] s996005 a0 generated in 688s
2026-12-05T02:25:03-05:00 [w2 j35788288_2] gen s997006 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T02:25:25-05:00 [f j35787899] qa gate on 1 scenes: s996005.a0
2026-12-05T02:26:13-05:00 [f j35787899] s996005 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T02:27:11-05:00 [w1 j35788115_1] s996006 a0 generated in 506s
2026-12-05T02:27:11-05:00 [w1 j35788115_1] gen s996007 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T02:27:43-05:00 [f j35787899] qa gate on 1 scenes: s996006.a0
2026-12-05T02:28:35-05:00 [f j35787899] s996006 a0 accepted (qa pass, variants v3b_nom 40s for 1 scenes)
2026-12-05T02:28:56-05:00 [w0 j35787909_0] s997005 a0 generated in 684s
2026-12-05T02:28:56-05:00 [w0 j35787909_0] gen s997007 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T02:29:20-05:00 [f j35787899] qa gate on 1 scenes: s997005.a0
2026-12-05T02:30:13-05:00 [f j35787899] s997005 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T02:30:13-05:00 [f j35787899] progress: accepted PLATE 12 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 12/270 (v1 6 v2 6); rejected 0; gen_failed 0; finalize_failed 0; 4.2 GB kept; claimed 16; accepted in last hour 12; sets done ['val', 'train'] | in flight 4
2026-12-05T02:30:14-05:00 [f j35787899] reconcile: 12 rows, 0 changed; plate accepted lists {'confirm': 12, 'val': 0, 'train': 0}
2026-12-05T02:31:13-05:00 [w3 j35788289_3] s996001 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996001.a0.log)
2026-12-05T02:31:13-05:00 [w3 j35788289_3] gen s996001 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T02:33:42-05:00 [w1 j35788115_1] s996007 a0 generated in 391s
2026-12-05T02:33:43-05:00 [w1 j35788115_1] gen s996008 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T02:33:59-05:00 [f j35787899] qa gate on 1 scenes: s996007.a0
2026-12-05T02:34:45-05:00 [f j35787899] s996007 a0 accepted (qa pass, variants v3b_nom 37s for 1 scenes)
2026-12-05T02:36:52-05:00 [w2 j35788288_2] s997006 a0 generated in 709s
2026-12-05T02:36:52-05:00 [w2 j35788288_2] gen s997008 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T02:37:01-05:00 [f j35787899] qa gate on 1 scenes: s997006.a0
2026-12-05T02:37:52-05:00 [f j35787899] s997006 a0 accepted (qa pass, variants v3b_nom 41s for 1 scenes)
2026-12-05T02:38:54-05:00 [w0 j35787909_0] s997007 a0 generated in 598s
2026-12-05T02:38:54-05:00 [w0 j35787909_0] gen s996009 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T02:39:23-05:00 [f j35787899] qa gate on 1 scenes: s997007.a0
2026-12-05T02:40:11-05:00 [f j35787899] s997007 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T02:40:58-05:00 [w1 j35788115_1] s996008 a0 generated in 435s
2026-12-05T02:40:58-05:00 [w1 j35788115_1] gen s997009 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T02:41:41-05:00 [f j35787899] qa gate on 1 scenes: s996008.a0
2026-12-05T02:42:29-05:00 [f j35787899] s996008 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T02:45:31-05:00 [f j35787899] progress: accepted PLATE 16 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 16/270 (v1 8 v2 8); rejected 0; gen_failed 0; finalize_failed 0; 5.5 GB kept; claimed 20; accepted in last hour 16; sets done ['val', 'train'] | in flight 4
2026-12-05T02:45:31-05:00 [f j35787899] reconcile: 16 rows, 0 changed; plate accepted lists {'confirm': 16, 'val': 0, 'train': 0}
2026-12-05T02:48:28-05:00 [w2 j35788288_2] s997008 a0 generated in 695s
2026-12-05T02:48:28-05:00 [w2 j35788288_2] gen s996010 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T02:48:32-05:00 [f j35787899] qa gate on 1 scenes: s997008.a0
2026-12-05T02:49:22-05:00 [f j35787899] s997008 a0 accepted (qa pass, variants v3b_nom 38s for 1 scenes)
2026-12-05T02:49:32-05:00 [w1 j35788115_1] s997009 a0 generated in 514s
2026-12-05T02:49:32-05:00 [w1 j35788115_1] gen s997010 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T02:50:08-05:00 [f j35787899] qa gate on 1 scenes: s997009.a0
2026-12-05T02:51:04-05:00 [f j35787899] s997009 a0 accepted (qa pass, variants v3b_nom 38s for 1 scenes)
2026-12-05T02:54:11-05:00 [w0 j35787909_0] s996009 a0 generated in 917s
2026-12-05T02:54:11-05:00 [w0 j35787909_0] gen s996011 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T02:54:50-05:00 [f j35787899] qa gate on 1 scenes: s996009.a0
2026-12-05T02:55:39-05:00 [f j35787899] s996009 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T02:58:50-05:00 [w1 j35788115_1] s997010 a0 generated in 558s
2026-12-05T02:58:50-05:00 [w1 j35788115_1] gen s997011 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T02:59:12-05:00 [w2 j35788288_2] s996010 a0 generated in 644s
2026-12-05T02:59:13-05:00 [w2 j35788288_2] gen s996012 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T02:59:26-05:00 [f j35787899] qa gate on 2 scenes: s996010.a0 s997010.a0
2026-12-05T03:00:21-05:00 [f j35787899] s996010 a0 accepted (qa pass, variants v3b_nom 41s for 2 scenes)
2026-12-05T03:00:22-05:00 [f j35787899] s997010 a0 accepted (qa pass, variants v3b_nom 41s for 2 scenes)
2026-12-05T03:01:08-05:00 [f j35787899] progress: accepted PLATE 21 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 21/270 (v1 10 v2 11); rejected 0; gen_failed 0; finalize_failed 0; 7.3 GB kept; claimed 25; accepted in last hour 19; sets done ['val', 'train'] | in flight 4
2026-12-05T03:01:09-05:00 [f j35787899] reconcile: 21 rows, 0 changed; plate accepted lists {'confirm': 21, 'val': 0, 'train': 0}
2026-12-05T03:04:38-05:00 [w0 j35787909_0] s996011 a0 generated in 627s
2026-12-05T03:04:38-05:00 [w0 j35787909_0] gen s997012 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T03:04:56-05:00 [f j35787899] qa gate on 1 scenes: s996011.a0
2026-12-05T03:05:30-05:00 [w1 j35788115_1] s997011 a0 generated in 400s
2026-12-05T03:05:30-05:00 [w1 j35788115_1] gen s996013 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T03:05:41-05:00 [f j35787899] s996011 a0 accepted (qa pass, variants v3b_nom 38s for 1 scenes)
2026-12-05T03:05:42-05:00 [f j35787899] qa gate on 1 scenes: s997011.a0
2026-12-05T03:06:27-05:00 [f j35787899] s997011 a0 accepted (qa pass, variants v3b_nom 38s for 1 scenes)
2026-12-05T03:12:12-05:00 [w2 j35788288_2] s996012 a0 generated in 779s
2026-12-05T03:12:12-05:00 [w2 j35788288_2] gen s997013 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T03:12:29-05:00 [f j35787899] qa gate on 1 scenes: s996012.a0
2026-12-05T03:13:16-05:00 [f j35787899] s996012 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T03:14:33-05:00 [w0 j35787909_0] s997012 a0 generated in 595s
2026-12-05T03:14:33-05:00 [w0 j35787909_0] gen s996014 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T03:14:47-05:00 [f j35787899] qa gate on 1 scenes: s997012.a0
2026-12-05T03:15:33-05:00 [f j35787899] s997012 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T03:16:18-05:00 [f j35787899] progress: accepted PLATE 25 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 25/270 (v1 12 v2 13); rejected 0; gen_failed 0; finalize_failed 0; 8.7 GB kept; claimed 29; accepted in last hour 18; sets done ['val', 'train'] | in flight 4
2026-12-05T03:16:19-05:00 [f j35787899] reconcile: 25 rows, 0 changed; plate accepted lists {'confirm': 25, 'val': 0, 'train': 0}
2026-12-05T03:21:19-05:00 [w1 j35788115_1] s996013 a0 generated in 949s
2026-12-05T03:21:20-05:00 [w1 j35788115_1] gen s997014 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T03:21:35-05:00 [f j35787899] qa gate on 1 scenes: s996013.a0
2026-12-05T03:22:23-05:00 [f j35787899] s996013 a0 accepted (qa pass, variants v3b_nom 40s for 1 scenes)
2026-12-05T03:24:40-05:00 [w0 j35787909_0] s996014 a0 generated in 606s
2026-12-05T03:24:40-05:00 [w0 j35787909_0] gen s996015 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T03:25:24-05:00 [f j35787899] qa gate on 1 scenes: s996014.a0
2026-12-05T03:26:10-05:00 [f j35787899] s996014 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T03:28:13-05:00 [w1 j35788115_1] s997014 a0 generated in 413s
2026-12-05T03:28:13-05:00 [w1 j35788115_1] gen s997015 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T03:28:26-05:00 [f j35787899] qa gate on 1 scenes: s997014.a0
2026-12-05T03:29:14-05:00 [f j35787899] s997014 a0 accepted (qa pass, variants v3b_nom 40s for 1 scenes)
2026-12-05T03:30:33-05:00 [w2 j35788288_2] s997013 a0 generated in 1100s
2026-12-05T03:30:33-05:00 [w2 j35788288_2] gen s996016 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T03:30:45-05:00 [f j35787899] qa gate on 1 scenes: s997013.a0
2026-12-05T03:32:52-05:00 [f j35787899] s997013 a0 accepted (qa pass, variants v3b_nom 118s for 1 scenes)
2026-12-05T03:32:52-05:00 [f j35787899] progress: accepted PLATE 29 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 29/270 (v1 14 v2 15); rejected 0; gen_failed 0; finalize_failed 0; 10.1 GB kept; claimed 33; accepted in last hour 17; sets done ['val', 'train'] | in flight 4
2026-12-05T03:32:53-05:00 [f j35787899] reconcile: 29 rows, 0 changed; plate accepted lists {'confirm': 29, 'val': 0, 'train': 0}
2026-12-05T03:34:37-05:00 [w0 j35787909_0] s996015 a0 generated in 597s
2026-12-05T03:34:37-05:00 [w0 j35787909_0] gen s997016 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T03:34:44-05:00 [w1 j35788115_1] s997015 a0 generated in 391s
2026-12-05T03:34:45-05:00 [w1 j35788115_1] gen s996017 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T03:35:09-05:00 [f j35787899] qa gate on 2 scenes: s996015.a0 s997015.a0
2026-12-05T03:37:00-05:00 [f j35787899] s996015 a0 accepted (qa pass, variants v3b_nom 91s for 2 scenes)
2026-12-05T03:37:01-05:00 [f j35787899] s997015 a0 accepted (qa pass, variants v3b_nom 91s for 2 scenes)
2026-12-05T03:42:54-05:00 [w2 j35788288_2] s996016 a0 generated in 741s
2026-12-05T03:42:54-05:00 [w2 j35788288_2] gen s997017 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T03:43:04-05:00 [f j35787899] qa gate on 1 scenes: s996016.a0
2026-12-05T03:43:53-05:00 [f j35787899] s996016 a0 accepted (qa pass, variants v3b_nom 40s for 1 scenes)
2026-12-05T03:43:57-05:00 [w1 j35788115_1] s996017 a0 generated in 552s
2026-12-05T03:43:57-05:00 [w1 j35788115_1] gen s996018 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T03:44:38-05:00 [f j35787899] qa gate on 1 scenes: s996017.a0
2026-12-05T03:45:28-05:00 [f j35787899] s996017 a0 accepted (qa pass, variants v3b_nom 38s for 1 scenes)
2026-12-05T03:47:22-05:00 [w0 j35787909_0] s997016 a0 generated in 765s
2026-12-05T03:47:22-05:00 [w0 j35787909_0] gen s997018 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T03:47:45-05:00 [f j35787899] qa gate on 1 scenes: s997016.a0
2026-12-05T03:48:35-05:00 [f j35787899] s997016 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T03:48:36-05:00 [f j35787899] progress: accepted PLATE 34 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 34/270 (v1 17 v2 17); rejected 0; gen_failed 0; finalize_failed 0; 11.8 GB kept; claimed 38; accepted in last hour 18; sets done ['val', 'train'] | in flight 4
2026-12-05T03:48:36-05:00 [f j35787899] reconcile: 34 rows, 0 changed; plate accepted lists {'confirm': 34, 'val': 0, 'train': 0}
2026-12-05T03:52:52-05:00 [w1 j35788115_1] s996018 a0 generated in 535s
2026-12-05T03:52:52-05:00 [w1 j35788115_1] gen s996019 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T03:53:09-05:00 [f j35787899] qa gate on 1 scenes: s996018.a0
2026-12-05T03:53:55-05:00 [f j35787899] s996018 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T03:56:04-05:00 [w2 j35788288_2] s997017 a0 generated in 790s
2026-12-05T03:56:04-05:00 [w2 j35788288_2] gen s997019 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T03:56:12-05:00 [f j35787899] qa gate on 1 scenes: s997017.a0
2026-12-05T03:57:01-05:00 [f j35787899] s997017 a0 accepted (qa pass, variants v3b_nom 40s for 1 scenes)
2026-12-05T03:57:49-05:00 [w0 j35787909_0] s997018 a0 generated in 627s
2026-12-05T03:57:49-05:00 [w0 j35787909_0] gen s996020 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T03:58:32-05:00 [f j35787899] qa gate on 1 scenes: s997018.a0
2026-12-05T03:59:22-05:00 [w1 j35788115_1] s996019 a0 generated in 390s
2026-12-05T03:59:22-05:00 [w1 j35788115_1] gen s997020 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T03:59:22-05:00 [f j35787899] s997018 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T03:59:23-05:00 [f j35787899] qa gate on 1 scenes: s996019.a0
2026-12-05T03:59:28-05:00 [f j35787899] s996019 a0 QA fail E2_near_plane
2026-12-05T03:59:28-05:00 [f j35787899] s996019 queued for one retry with a new seed
2026-12-05T04:03:59-05:00 [f j35787899] progress: accepted PLATE 37 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 37/270 (v1 18 v2 19); rejected 1; gen_failed 0; finalize_failed 0; 12.8 GB kept; claimed 42; accepted in last hour 16; sets done ['val', 'train'] | in flight 5
2026-12-05T04:04:00-05:00 [f j35787899] reconcile: 38 rows, 0 changed; plate accepted lists {'confirm': 37, 'val': 0, 'train': 0}
2026-12-05T04:05:47-05:00 [w2 j35788288_2] s997019 a0 generated in 583s
2026-12-05T04:05:47-05:00 [w2 j35788288_2] gen s996019 a1 set confirm split test layout sparse seed 1997 recipe v1 (timeout 40m)
2026-12-05T04:06:16-05:00 [f j35787899] qa gate on 1 scenes: s997019.a0
2026-12-05T04:07:02-05:00 [f j35787899] s997019 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T04:08:48-05:00 [w1 j35788115_1] s997020 a0 generated in 566s
2026-12-05T04:08:49-05:00 [w1 j35788115_1] gen s996021 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 38m)
2026-12-05T04:09:19-05:00 [f j35787899] qa gate on 1 scenes: s997020.a0
2026-12-05T04:09:27-05:00 [f j35787899] s997020 a0 QA fail B1_item_item_depth
2026-12-05T04:09:28-05:00 [f j35787899] s997020 queued for one retry with a new seed
2026-12-05T04:10:10-05:00 [w0 j35787909_0] s996020 a0 generated in 741s
2026-12-05T04:10:10-05:00 [w0 j35787909_0] gen s997020 a1 set confirm split test layout crowded seed 1998 recipe v2 (timeout 33m)
2026-12-05T04:10:13-05:00 [f j35787899] qa gate on 1 scenes: s996020.a0
2026-12-05T04:11:04-05:00 [f j35787899] s996020 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T04:16:27-05:00 [w2 j35788288_2] s996019 a1 generated in 640s
2026-12-05T04:16:28-05:00 [w2 j35788288_2] gen s997021 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 33m)
2026-12-05T04:16:29-05:00 [w1 j35788115_1] s996021 a0 generated in 460s
2026-12-05T04:16:29-05:00 [w1 j35788115_1] gen s996022 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 30m)
2026-12-05T04:17:05-05:00 [f j35787899] qa gate on 2 scenes: s996019.a1 s996021.a0
2026-12-05T04:17:58-05:00 [f j35787899] s996019 a1 accepted (qa pass, variants v3b_nom 40s for 2 scenes)
2026-12-05T04:17:59-05:00 [f j35787899] s996021 a0 accepted (qa pass, variants v3b_nom 40s for 2 scenes)
2026-12-05T04:19:30-05:00 [f j35787899] progress: accepted PLATE 41 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 41/270 (v1 21 v2 20); rejected 2; gen_failed 0; finalize_failed 0; 14.2 GB kept; claimed 45; accepted in last hour 16; sets done ['val', 'train'] | in flight 4
2026-12-05T04:19:31-05:00 [f j35787899] reconcile: 43 rows, 0 changed; plate accepted lists {'confirm': 41, 'val': 0, 'train': 0}
2026-12-05T04:21:35-05:00 [w0 j35787909_0] s997020 a1 generated in 685s
2026-12-05T04:21:35-05:00 [w0 j35787909_0] time budget used (1266s left)
2026-12-05T04:21:35-05:00 [w0 j35787909_0] exit rc=0 made=14
2026-12-05T04:21:46-05:00 [f j35787899] qa gate on 1 scenes: s997020.a1
2026-12-05T04:22:33-05:00 [f j35787899] s997020 a1 accepted (qa pass, variants v3b_nom 38s for 1 scenes)
2026-12-05T04:24:55-05:00 [w1 j35788115_1] s996022 a0 generated in 506s
2026-12-05T04:24:55-05:00 [w1 j35788115_1] time budget used (1263s left)
2026-12-05T04:24:55-05:00 [w1 j35788115_1] exit rc=0 made=19
2026-12-05T04:25:34-05:00 [f j35787899] qa gate on 1 scenes: s996022.a0
2026-12-05T04:26:19-05:00 [f j35787899] s996022 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T04:31:17-05:00 [w2 j35788288_2] s997021 a0 generated in 889s
2026-12-05T04:31:17-05:00 [w2 j35788288_2] time budget used (1072s left)
2026-12-05T04:31:17-05:00 [w2 j35788288_2] exit rc=0 made=13
2026-12-05T04:31:35-05:00 [f j35787899] qa gate on 1 scenes: s997021.a0
2026-12-05T04:32:20-05:00 [f j35787899] s997021 a0 accepted (qa pass, variants v3b_nom 38s for 1 scenes)
2026-12-05T04:34:36-05:00 [f j35787899] progress: accepted PLATE 44 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 44/270 (v1 22 v2 22); rejected 2; gen_failed 0; finalize_failed 0; 15.2 GB kept; claimed 45; accepted in last hour 15; sets done ['val', 'train'] | in flight 1
2026-12-05T04:34:37-05:00 [f j35787899] reconcile: 46 rows, 0 changed; plate accepted lists {'confirm': 44, 'val': 0, 'train': 0}
2026-12-05T04:49:45-05:00 [f j35787899] progress: accepted PLATE 44 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 44/270 (v1 22 v2 22); rejected 2; gen_failed 0; finalize_failed 0; 15.2 GB kept; claimed 45; accepted in last hour 10; sets done ['val', 'train'] | in flight 1
2026-12-05T04:49:45-05:00 [f j35787899] reconcile: 46 rows, 0 changed; plate accepted lists {'confirm': 44, 'val': 0, 'train': 0}
2026-12-05T04:55:51-05:00 [w4 j35803918_4] start on a1112u13n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T04:55:51-05:00 [w5 j35803919_5] start on a1112u29n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T04:55:51-05:00 [w4 j35803918_4] scratch quota 11 %
2026-12-05T04:55:51-05:00 [w5 j35803919_5] scratch quota 11 %
2026-12-05T04:55:52-05:00 [w4 j35803918_4] reap stale claim s996001.a0 (job 35787898_3 gone)
2026-12-05T04:55:52-05:00 [w5 j35803919_5] reap stale claim s996001.a0 (job 35787898_3 gone)
2026-12-05T04:55:52-05:00 [w4 j35803918_4] reap stale claim s996001.a1 (job 35787898_3 gone)
2026-12-05T04:55:52-05:00 [w5 j35803919_5] reap stale claim s996001.a1 (job 35787898_3 gone)
2026-12-05T04:55:53-05:00 [w4 j35803918_4] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T04:55:53-05:00 [w4 j35803918_4] gen s996001 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T04:55:54-05:00 [w5 j35803919_5] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T04:55:54-05:00 [w5 j35803919_5] gen s997022 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T04:58:58-05:00 [w6 j35804107_6] start on a1112u29n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T04:58:58-05:00 [w6 j35804107_6] scratch quota 11 %
2026-12-05T04:59:00-05:00 [w6 j35804107_6] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T04:59:00-05:00 [w6 j35804107_6] gen s996023 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T05:03:13-05:00 [w5 j35803919_5] s997022 a0 generated in 439s
2026-12-05T05:03:13-05:00 [w5 j35803919_5] gen s997023 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T05:03:18-05:00 [f j35787899] qa gate on 1 scenes: s997022.a0
2026-12-05T05:04:06-05:00 [f j35787899] s997022 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T05:04:52-05:00 [f j35787899] progress: accepted PLATE 45 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 45/270 (v1 22 v2 23); rejected 2; gen_failed 0; finalize_failed 0; 15.5 GB kept; claimed 48; accepted in last hour 8; sets done ['val', 'train'] | in flight 2
2026-12-05T05:04:53-05:00 [f j35787899] reconcile: 47 rows, 0 changed; plate accepted lists {'confirm': 45, 'val': 0, 'train': 0}
2026-12-05T05:06:18-05:00 [w6 j35804107_6] s996023 a0 generated in 438s
2026-12-05T05:06:19-05:00 [w6 j35804107_6] gen s996024 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T05:06:23-05:00 [f j35787899] qa gate on 1 scenes: s996023.a0
2026-12-05T05:07:11-05:00 [f j35787899] s996023 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T05:10:58-05:00 [w5 j35803919_5] s997023 a0 generated in 465s
2026-12-05T05:10:58-05:00 [w5 j35803919_5] gen s997024 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T05:11:00-05:00 [f j35787899] qa gate on 1 scenes: s997023.a0
2026-12-05T05:11:47-05:00 [f j35787899] s997023 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T05:14:05-05:00 [w6 j35804107_6] s996024 a0 generated in 466s
2026-12-05T05:14:06-05:00 [w6 j35804107_6] gen s996025 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T05:14:49-05:00 [f j35787899] qa gate on 1 scenes: s996024.a0
2026-12-05T05:15:40-05:00 [f j35787899] s996024 a0 accepted (qa pass, variants v3b_nom 41s for 1 scenes)
2026-12-05T05:17:25-05:00 [w7 j35805145_7] start on a1127u05n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T05:17:25-05:00 [w9 j35805147_9] start on a1127u33n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T05:17:25-05:00 [w8 j35805146_8] start on a1127u09n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T05:17:26-05:00 [w9 j35805147_9] scratch quota 11 %
2026-12-05T05:17:26-05:00 [w7 j35805145_7] scratch quota 11 %
2026-12-05T05:17:26-05:00 [w8 j35805146_8] scratch quota 11 %
2026-12-05T05:17:28-05:00 [w9 j35805147_9] gpu NVIDIA H100 80GB HBM3
2026-12-05T05:17:29-05:00 [w9 j35805147_9] gen s997025 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T05:17:29-05:00 [w8 j35805146_8] gpu NVIDIA H100 80GB HBM3
2026-12-05T05:17:29-05:00 [w8 j35805146_8] gen s996026 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T05:17:30-05:00 [w7 j35805145_7] gpu NVIDIA H100 80GB HBM3
2026-12-05T05:17:30-05:00 [w7 j35805145_7] gen s997026 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T05:20:14-05:00 [f j35787899] progress: accepted PLATE 48 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 48/270 (v1 24 v2 24); rejected 2; gen_failed 0; finalize_failed 0; 16.5 GB kept; claimed 54; accepted in last hour 7; sets done ['val', 'train'] | in flight 5
2026-12-05T05:20:15-05:00 [f j35787899] reconcile: 50 rows, 0 changed; plate accepted lists {'confirm': 48, 'val': 0, 'train': 0}
2026-12-05T05:21:39-05:00 [w5 j35803919_5] s997024 a0 generated in 641s
2026-12-05T05:21:40-05:00 [w5 j35803919_5] gen s996027 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T05:21:45-05:00 [f j35787899] qa gate on 1 scenes: s997024.a0
2026-12-05T05:22:34-05:00 [f j35787899] s997024 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T05:27:35-05:00 [w8 j35805146_8] s996026 a0 generated in 606s
2026-12-05T05:27:35-05:00 [w8 j35805146_8] gen s997027 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T05:27:50-05:00 [f j35787899] qa gate on 1 scenes: s996026.a0
2026-12-05T05:28:37-05:00 [f j35787899] s996026 a0 accepted (qa pass, variants v3b_nom 39s for 1 scenes)
2026-12-05T05:28:58-05:00 [w5 j35803919_5] s996027 a0 generated in 438s
2026-12-05T05:28:58-05:00 [w5 j35803919_5] gen s996028 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T05:29:12-05:00 [w7 j35805145_7] s997026 a0 generated in 702s
2026-12-05T05:29:12-05:00 [w7 j35805145_7] gen s997028 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T05:29:18-05:00 [w9 j35805147_9] s997025 a0 generated in 709s
2026-12-05T05:29:18-05:00 [w9 j35805147_9] gen s996029 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T05:29:22-05:00 [f j35787899] qa gate on 3 scenes: s996027.a0 s997025.a0 s997026.a0
2026-12-05T05:30:29-05:00 [f j35787899] s996027 a0 accepted (qa pass, variants v3b_nom 42s for 3 scenes)
2026-12-05T05:30:30-05:00 [f j35787899] s997025 a0 accepted (qa pass, variants v3b_nom 42s for 3 scenes)
2026-12-05T05:30:31-05:00 [f j35787899] s997026 a0 accepted (qa pass, variants v3b_nom 42s for 3 scenes)
2026-12-05T05:34:17-05:00 [f j35787899] wall time used; successor continues
2026-12-05T05:34:17-05:00 [f j35787899] exit rc=0
2026-12-05T05:34:19-05:00 [f j35787900] start code 8146aa8e variants v3b_nom
2026-12-05T05:34:19-05:00 [f j35787900] successor 35806027 submitted
2026-12-05T05:34:23-05:00 [f j35787900] reconcile: 55 rows, 0 changed; plate accepted lists {'confirm': 53, 'val': 0, 'train': 0}
2026-12-05T05:34:23-05:00 [f j35787900] progress: accepted PLATE 53 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 53/270 (v1 26 v2 27); rejected 2; gen_failed 0; finalize_failed 0; 18.2 GB kept; claimed 59; accepted in last hour 9; sets done ['val', 'train'] | in flight 5
2026-12-05T05:34:24-05:00 [f j35787900] reconcile: 55 rows, 0 changed; plate accepted lists {'confirm': 53, 'val': 0, 'train': 0}
2026-12-05T05:35:53-05:00 [w4 j35803918_4] s996001 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996001.a0.log)
2026-12-05T05:35:54-05:00 [w4 j35803918_4] gen s996001 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T05:37:18-05:00 [w5 j35803919_5] s996028 a0 generated in 500s
2026-12-05T05:37:18-05:00 [w5 j35803919_5] gen s997029 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T05:37:25-05:00 [f j35787900] qa gate on 1 scenes: s996028.a0
2026-12-05T05:38:27-05:00 [f j35787900] s996028 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T05:39:15-05:00 [w8 j35805146_8] s997027 a0 generated in 700s
2026-12-05T05:39:15-05:00 [w8 j35805146_8] gen s996030 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T05:39:58-05:00 [f j35787900] qa gate on 1 scenes: s997027.a0
2026-12-05T05:40:56-05:00 [f j35787900] s997027 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T05:40:59-05:00 [w9 j35805147_9] s996029 a0 generated in 700s
2026-12-05T05:40:59-05:00 [w9 j35805147_9] gen s997030 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T05:41:42-05:00 [f j35787900] qa gate on 1 scenes: s996029.a0
2026-12-05T05:42:44-05:00 [f j35787900] s996029 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T05:43:27-05:00 [w6 j35804107_6] s996025 a0 generated in 1761s
2026-12-05T05:43:27-05:00 [w6 j35804107_6] gen s996031 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T05:43:29-05:00 [f j35787900] qa gate on 1 scenes: s996025.a0
2026-12-05T05:44:35-05:00 [f j35787900] s996025 a0 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T05:45:22-05:00 [w7 j35805145_7] s997028 a0 generated in 970s
2026-12-05T05:45:22-05:00 [w7 j35805145_7] gen s997031 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T05:46:06-05:00 [f j35787900] qa gate on 1 scenes: s997028.a0
2026-12-05T05:46:42-05:00 [w5 j35803919_5] s997029 a0 generated in 564s
2026-12-05T05:46:42-05:00 [w5 j35803919_5] gen s996032 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T05:47:03-05:00 [f j35787900] s997028 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T05:47:03-05:00 [f j35787900] qa gate on 1 scenes: s997029.a0
2026-12-05T05:48:03-05:00 [f j35787900] s997029 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T05:49:34-05:00 [f j35787900] progress: accepted PLATE 59 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 59/270 (v1 29 v2 30); rejected 2; gen_failed 0; finalize_failed 0; 20.2 GB kept; claimed 65; accepted in last hour 15; sets done ['val', 'train'] | in flight 6
2026-12-05T05:49:35-05:00 [f j35787900] reconcile: 61 rows, 0 changed; plate accepted lists {'confirm': 59, 'val': 0, 'train': 0}
2026-12-05T05:51:18-05:00 [w8 j35805146_8] s996030 a0 generated in 723s
2026-12-05T05:51:19-05:00 [w8 j35805146_8] gen s997032 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T05:51:25-05:00 [w6 j35804107_6] s996031 a0 generated in 478s
2026-12-05T05:51:25-05:00 [w6 j35804107_6] gen s996033 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T05:51:51-05:00 [f j35787900] qa gate on 2 scenes: s996030.a0 s996031.a0
2026-12-05T05:53:01-05:00 [f j35787900] s996030 a0 accepted (qa pass, variants v3b_nom 51s for 2 scenes)
2026-12-05T05:53:02-05:00 [f j35787900] s996031 a0 accepted (qa pass, variants v3b_nom 51s for 2 scenes)
2026-12-05T05:53:14-05:00 [w9 j35805147_9] s997030 a0 generated in 735s
2026-12-05T05:53:14-05:00 [w9 j35805147_9] gen s997033 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T05:53:47-05:00 [f j35787900] qa gate on 1 scenes: s997030.a0
2026-12-05T05:54:47-05:00 [f j35787900] s997030 a0 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T05:58:35-05:00 [w7 j35805145_7] s997031 a0 generated in 793s
2026-12-05T05:58:35-05:00 [w7 j35805145_7] gen s996034 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T05:59:19-05:00 [f j35787900] qa gate on 1 scenes: s997031.a0
2026-12-05T06:00:22-05:00 [f j35787900] s997031 a0 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T06:04:35-05:00 [w9 j35805147_9] s997033 a0 generated in 680s
2026-12-05T06:04:35-05:00 [w9 j35805147_9] gen s997034 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T06:04:37-05:00 [w10 j35808710_10] start on a1112u13n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T06:04:37-05:00 [w10 j35808710_10] scratch quota 11 %
2026-12-05T06:04:39-05:00 [w10 j35808710_10] reap stale claim s996001.a0 (job 35787898_4 gone)
2026-12-05T06:04:39-05:00 [w10 j35808710_10] reap stale claim s996001.a1 (job 35787898_4 gone)
2026-12-05T06:04:40-05:00 [w10 j35808710_10] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T06:04:40-05:00 [w10 j35808710_10] gen s996001 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T06:04:53-05:00 [f j35787900] qa gate on 1 scenes: s997033.a0
2026-12-05T06:05:58-05:00 [f j35787900] s997033 a0 accepted (qa pass, variants v3b_nom 53s for 1 scenes)
2026-12-05T06:05:59-05:00 [f j35787900] progress: accepted PLATE 64 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 64/270 (v1 31 v2 33); rejected 2; gen_failed 0; finalize_failed 0; 21.9 GB kept; claimed 70; accepted in last hour 19; sets done ['val', 'train'] | in flight 5
2026-12-05T06:05:59-05:00 [f j35787900] reconcile: 66 rows, 0 changed; plate accepted lists {'confirm': 64, 'val': 0, 'train': 0}
2026-12-05T06:07:42-05:00 [w8 j35805146_8] s997032 a0 generated in 983s
2026-12-05T06:07:42-05:00 [w8 j35805146_8] gen s996035 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T06:08:15-05:00 [f j35787900] qa gate on 1 scenes: s997032.a0
2026-12-05T06:09:15-05:00 [f j35787900] s997032 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T06:12:11-05:00 [w7 j35805145_7] s996034 a0 generated in 816s
2026-12-05T06:12:11-05:00 [w7 j35805145_7] gen s997035 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T06:12:17-05:00 [f j35787900] qa gate on 1 scenes: s996034.a0
2026-12-05T06:13:23-05:00 [f j35787900] s996034 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T06:15:09-05:00 [w5 j35803919_5] s996032 a0 generated in 1707s
2026-12-05T06:15:09-05:00 [w5 j35803919_5] gen s996036 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T06:15:38-05:00 [f j35787900] qa gate on 1 scenes: s996032.a0
2026-12-05T06:16:17-05:00 [w9 j35805147_9] s997034 a0 generated in 702s
2026-12-05T06:16:17-05:00 [w9 j35805147_9] gen s997036 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T06:16:41-05:00 [w6 j35804107_6] s996033 a0 generated in 1516s
2026-12-05T06:16:41-05:00 [w6 j35804107_6] gen s996037 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T06:16:45-05:00 [f j35787900] s996032 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T06:16:46-05:00 [f j35787900] qa gate on 2 scenes: s996033.a0 s997034.a0
2026-12-05T06:17:53-05:00 [f j35787900] s996033 a0 accepted (qa pass, variants v3b_nom 49s for 2 scenes)
2026-12-05T06:17:54-05:00 [f j35787900] s997034 a0 accepted (qa pass, variants v3b_nom 49s for 2 scenes)
2026-12-05T06:18:27-05:00 [w8 j35805146_8] s996035 a0 generated in 645s
2026-12-05T06:18:27-05:00 [w8 j35805146_8] gen s997037 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T06:18:39-05:00 [f j35787900] qa gate on 1 scenes: s996035.a0
2026-12-05T06:19:41-05:00 [f j35787900] s996035 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T06:21:14-05:00 [f j35787900] progress: accepted PLATE 70 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 70/270 (v1 35 v2 35); rejected 2; gen_failed 0; finalize_failed 0; 23.9 GB kept; claimed 76; accepted in last hour 22; sets done ['val', 'train'] | in flight 5
2026-12-05T06:21:15-05:00 [f j35787900] reconcile: 72 rows, 0 changed; plate accepted lists {'confirm': 70, 'val': 0, 'train': 0}
2026-12-05T06:24:26-05:00 [w5 j35803919_5] s996036 a0 generated in 557s
2026-12-05T06:24:27-05:00 [w5 j35803919_5] gen s996038 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T06:25:02-05:00 [f j35787900] qa gate on 1 scenes: s996036.a0
2026-12-05T06:26:03-05:00 [f j35787900] s996036 a0 accepted (qa pass, variants v3b_nom 53s for 1 scenes)
2026-12-05T06:26:16-05:00 [w7 j35805145_7] s997035 a0 generated in 845s
2026-12-05T06:26:16-05:00 [w7 j35805145_7] gen s997038 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T06:26:22-05:00 [w6 j35804107_6] s996037 a0 generated in 580s
2026-12-05T06:26:22-05:00 [w6 j35804107_6] gen s996039 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T06:26:42-05:00 [w9 j35805147_9] s997036 a0 generated in 625s
2026-12-05T06:26:42-05:00 [w9 j35805147_9] gen s997039 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T06:26:50-05:00 [f j35787900] qa gate on 3 scenes: s996037.a0 s997035.a0 s997036.a0
2026-12-05T06:28:10-05:00 [f j35787900] s996037 a0 accepted (qa pass, variants v3b_nom 56s for 3 scenes)
2026-12-05T06:28:11-05:00 [f j35787900] s997035 a0 accepted (qa pass, variants v3b_nom 56s for 3 scenes)
2026-12-05T06:28:12-05:00 [f j35787900] s997036 a0 accepted (qa pass, variants v3b_nom 56s for 3 scenes)
2026-12-05T06:29:29-05:00 [w8 j35805146_8] s997037 a0 generated in 662s
2026-12-05T06:29:29-05:00 [w8 j35805146_8] gen s996040 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T06:29:43-05:00 [f j35787900] qa gate on 1 scenes: s997037.a0
2026-12-05T06:30:47-05:00 [f j35787900] s997037 a0 accepted (qa pass, variants v3b_nom 55s for 1 scenes)
2026-12-05T06:32:10-05:00 [w5 j35803919_5] s996038 a0 generated in 463s
2026-12-05T06:32:10-05:00 [w5 j35803919_5] gen s997040 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T06:32:18-05:00 [f j35787900] qa gate on 1 scenes: s996038.a0
2026-12-05T06:33:17-05:00 [w6 j35804107_6] s996039 a0 generated in 415s
2026-12-05T06:33:18-05:00 [w6 j35804107_6] gen s996041 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T06:33:18-05:00 [f j35787900] s996038 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T06:33:19-05:00 [f j35787900] qa gate on 1 scenes: s996039.a0
2026-12-05T06:34:18-05:00 [f j35787900] s996039 a0 accepted (qa pass, variants v3b_nom 53s for 1 scenes)
2026-12-05T06:36:35-05:00 [f j35787900] progress: accepted PLATE 77 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 77/270 (v1 39 v2 38); rejected 2; gen_failed 0; finalize_failed 0; 26.3 GB kept; claimed 83; accepted in last hour 24; sets done ['val', 'train'] | in flight 5
2026-12-05T06:36:36-05:00 [f j35787900] reconcile: 79 rows, 0 changed; plate accepted lists {'confirm': 77, 'val': 0, 'train': 0}
2026-12-05T06:38:06-05:00 [w9 j35805147_9] s997039 a0 generated in 683s
2026-12-05T06:38:06-05:00 [w9 j35805147_9] gen s997041 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T06:38:06-05:00 [f j35787900] qa gate on 1 scenes: s997039.a0
2026-12-05T06:39:02-05:00 [f j35787900] s997039 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T06:40:46-05:00 [w7 j35805145_7] s997038 a0 generated in 870s
2026-12-05T06:40:46-05:00 [w7 j35805145_7] gen s996042 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T06:41:19-05:00 [f j35787900] qa gate on 1 scenes: s997038.a0
2026-12-05T06:41:54-05:00 [w5 j35803919_5] s997040 a0 generated in 584s
2026-12-05T06:41:54-05:00 [w5 j35803919_5] gen s997042 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T06:42:13-05:00 [f j35787900] s997038 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T06:42:13-05:00 [w6 j35804107_6] s996041 a0 generated in 535s
2026-12-05T06:42:13-05:00 [w6 j35804107_6] gen s996043 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T06:42:14-05:00 [f j35787900] qa gate on 2 scenes: s996041.a0 s997040.a0
2026-12-05T06:43:27-05:00 [f j35787900] s996041 a0 accepted (qa pass, variants v3b_nom 53s for 2 scenes)
2026-12-05T06:43:28-05:00 [f j35787900] s997040 a0 accepted (qa pass, variants v3b_nom 53s for 2 scenes)
2026-12-05T06:44:40-05:00 [w10 j35808710_10] s996001 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996001.a0.log)
2026-12-05T06:44:40-05:00 [w10 j35808710_10] gen s996001 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T06:47:36-05:00 [w8 j35805146_8] s996040 a0 generated in 1087s
2026-12-05T06:47:36-05:00 [w8 j35805146_8] gen s997043 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T06:48:01-05:00 [f j35787900] qa gate on 1 scenes: s996040.a0
2026-12-05T06:48:51-05:00 [w5 j35803919_5] s997042 a0 generated in 417s
2026-12-05T06:48:51-05:00 [w5 j35803919_5] gen s996044 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T06:49:03-05:00 [f j35787900] s996040 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T06:49:04-05:00 [f j35787900] qa gate on 1 scenes: s997042.a0
2026-12-05T06:50:08-05:00 [f j35787900] s997042 a0 accepted (qa pass, variants v3b_nom 53s for 1 scenes)
2026-12-05T06:50:57-05:00 [w6 j35804107_6] s996043 a0 generated in 524s
2026-12-05T06:50:57-05:00 [w6 j35804107_6] gen s997044 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T06:51:38-05:00 [f j35787900] qa gate on 1 scenes: s996043.a0
2026-12-05T06:52:41-05:00 [f j35787900] s996043 a0 accepted (qa pass, variants v3b_nom 53s for 1 scenes)
2026-12-05T06:52:42-05:00 [f j35787900] progress: accepted PLATE 84 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 84/270 (v1 42 v2 42); rejected 2; gen_failed 0; finalize_failed 0; 28.5 GB kept; claimed 90; accepted in last hour 25; sets done ['val', 'train'] | in flight 6
2026-12-05T06:52:43-05:00 [f j35787900] reconcile: 86 rows, 0 changed; plate accepted lists {'confirm': 84, 'val': 0, 'train': 0}
2026-12-05T06:53:10-05:00 [w7 j35805145_7] s996042 a0 generated in 744s
2026-12-05T06:53:10-05:00 [w7 j35805145_7] gen s996045 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T06:53:29-05:00 [f j35787900] qa gate on 1 scenes: s996042.a0
2026-12-05T06:53:43-05:00 [w9 j35805147_9] s997041 a0 generated in 937s
2026-12-05T06:53:43-05:00 [w9 j35805147_9] gen s997045 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T06:54:32-05:00 [f j35787900] s996042 a0 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T06:54:32-05:00 [f j35787900] qa gate on 1 scenes: s997041.a0
2026-12-05T06:54:40-05:00 [f j35787900] s997041 a0 QA fail B1_item_item_depth
2026-12-05T06:54:41-05:00 [f j35787900] s997041 queued for one retry with a new seed
2026-12-05T06:57:31-05:00 [w8 j35805146_8] s997043 a0 generated in 595s
2026-12-05T06:57:31-05:00 [w8 j35805146_8] gen s997041 a1 set confirm split test layout crowded seed 1998 recipe v2 (timeout 40m)
2026-12-05T06:57:42-05:00 [f j35787900] qa gate on 1 scenes: s997043.a0
2026-12-05T06:58:35-05:00 [f j35787900] s997043 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T06:59:18-05:00 [w6 j35804107_6] s997044 a0 generated in 501s
2026-12-05T06:59:18-05:00 [w6 j35804107_6] gen s996046 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T06:59:20-05:00 [f j35787900] qa gate on 1 scenes: s997044.a0
2026-12-05T07:00:29-05:00 [f j35787900] s997044 a0 accepted (qa pass, variants v3b_nom 55s for 1 scenes)
2026-12-05T07:04:31-05:00 [w7 j35805145_7] s996045 a0 generated in 681s
2026-12-05T07:04:31-05:00 [w7 j35805145_7] gen s997046 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T07:05:00-05:00 [f j35787900] qa gate on 1 scenes: s996045.a0
2026-12-05T07:06:11-05:00 [f j35787900] s996045 a0 accepted (qa pass, variants v3b_nom 62s for 1 scenes)
2026-12-05T07:06:24-05:00 [w6 j35804107_6] s996046 a0 generated in 426s
2026-12-05T07:06:24-05:00 [w6 j35804107_6] gen s996047 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T07:06:57-05:00 [f j35787900] qa gate on 1 scenes: s996046.a0
2026-12-05T07:07:50-05:00 [f j35787900] s996046 a0 accepted (qa pass, variants v3b_nom 45s for 1 scenes)
2026-12-05T07:07:51-05:00 [f j35787900] progress: accepted PLATE 89 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 89/270 (v1 45 v2 44); rejected 3; gen_failed 0; finalize_failed 0; 30.2 GB kept; claimed 95; accepted in last hour 25; sets done ['val', 'train'] | in flight 6
2026-12-05T07:07:52-05:00 [f j35787900] reconcile: 92 rows, 0 changed; plate accepted lists {'confirm': 89, 'val': 0, 'train': 0}
2026-12-05T07:10:57-05:00 [w8 j35805146_8] s997041 a1 generated in 806s
2026-12-05T07:10:57-05:00 [w8 j35805146_8] gen s997047 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T07:11:38-05:00 [f j35787900] qa gate on 1 scenes: s997041.a1
2026-12-05T07:11:47-05:00 [f j35787900] s997041 a1 QA fail B1_item_item_depth
2026-12-05T07:13:28-05:00 [w6 j35804107_6] s996047 a0 generated in 423s
2026-12-05T07:13:28-05:00 [w6 j35804107_6] gen s996048 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T07:14:05-05:00 [f j35787900] qa gate on 1 scenes: s996047.a0
2026-12-05T07:14:59-05:00 [w7 j35805145_7] s997046 a0 generated in 628s
2026-12-05T07:14:59-05:00 [w7 j35805145_7] gen s997048 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T07:15:09-05:00 [f j35787900] s996047 a0 accepted (qa pass, variants v3b_nom 55s for 1 scenes)
2026-12-05T07:15:11-05:00 [f j35787900] qa gate on 1 scenes: s997046.a0
2026-12-05T07:16:22-05:00 [f j35787900] s997046 a0 accepted (qa pass, variants v3b_nom 61s for 1 scenes)
2026-12-05T07:18:14-05:00 [w11 j35814691_11] start on a1112u13n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T07:18:15-05:00 [w11 j35814691_11] scratch quota 11 %
2026-12-05T07:18:15-05:00 [w11 j35814691_11] reap stale claim s996001.a0 (job 35787898_10 gone)
2026-12-05T07:18:15-05:00 [w11 j35814691_11] reap stale claim s996001.a1 (job 35787898_10 gone)
2026-12-05T07:18:17-05:00 [w11 j35814691_11] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T07:18:17-05:00 [w11 j35814691_11] gen s996001 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T07:20:28-05:00 [w8 j35805146_8] s997047 a0 generated in 571s
2026-12-05T07:20:28-05:00 [w8 j35805146_8] gen s996049 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T07:20:55-05:00 [f j35787900] qa gate on 1 scenes: s997047.a0
2026-12-05T07:20:56-05:00 [w9 j35805147_9] s997045 a0 generated in 1633s
2026-12-05T07:20:56-05:00 [w9 j35805147_9] gen s997049 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T07:22:17-05:00 [f j35787900] s997047 a0 accepted (qa pass, variants v3b_nom 74s for 1 scenes)
2026-12-05T07:22:18-05:00 [f j35787900] qa gate on 1 scenes: s997045.a0
2026-12-05T07:23:42-05:00 [f j35787900] s997045 a0 accepted (qa pass, variants v3b_nom 74s for 1 scenes)
2026-12-05T07:23:43-05:00 [f j35787900] progress: accepted PLATE 93 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 93/270 (v1 46 v2 47); rejected 4; gen_failed 0; finalize_failed 0; 31.5 GB kept; claimed 100; accepted in last hour 23; sets done ['val', 'train'] | in flight 5
2026-12-05T07:23:44-05:00 [f j35787900] reconcile: 97 rows, 0 changed; plate accepted lists {'confirm': 93, 'val': 0, 'train': 0}
2026-12-05T07:26:34-05:00 [w7 j35805145_7] s997048 a0 generated in 695s
2026-12-05T07:26:34-05:00 [w7 j35805145_7] gen s996050 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T07:26:45-05:00 [f j35787900] qa gate on 1 scenes: s997048.a0
2026-12-05T07:28:13-05:00 [f j35787900] s997048 a0 accepted (qa pass, variants v3b_nom 74s for 1 scenes)
2026-12-05T07:28:51-05:00 [w5 j35803919_5] s996044 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996044.a0.log)
2026-12-05T07:28:52-05:00 [w5 j35803919_5] gen s996044 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 25m)
2026-12-05T07:33:27-05:00 [w6 j35804107_6] s996048 a0 generated in 1199s
2026-12-05T07:33:27-05:00 [w6 j35804107_6] gen s997050 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 24m)
2026-12-05T07:33:29-05:00 [f j35787900] qa gate on 1 scenes: s996048.a0
2026-12-05T07:34:23-05:00 [w9 j35805147_9] s997049 a0 generated in 807s
2026-12-05T07:34:23-05:00 [w9 j35805147_9] gen s996051 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T07:34:38-05:00 [f j35787900] s996048 a0 accepted (qa pass, variants v3b_nom 59s for 1 scenes)
2026-12-05T07:34:38-05:00 [f j35787900] qa gate on 1 scenes: s997049.a0
2026-12-05T07:35:43-05:00 [w8 j35805146_8] s996049 a0 generated in 915s
2026-12-05T07:35:43-05:00 [w8 j35805146_8] gen s997051 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T07:35:57-05:00 [f j35787900] s997049 a0 accepted (qa pass, variants v3b_nom 71s for 1 scenes)
2026-12-05T07:35:57-05:00 [f j35787900] qa gate on 1 scenes: s996049.a0
2026-12-05T07:36:47-05:00 [w7 j35805145_7] s996050 a0 generated in 613s
2026-12-05T07:36:47-05:00 [w7 j35805145_7] gen s996052 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 39m)
2026-12-05T07:36:56-05:00 [f j35787900] s996049 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T07:36:56-05:00 [f j35787900] qa gate on 1 scenes: s996050.a0
2026-12-05T07:38:15-05:00 [f j35787900] s996050 a0 accepted (qa pass, variants v3b_nom 69s for 1 scenes)
2026-12-05T07:39:01-05:00 [f j35787900] progress: accepted PLATE 98 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 98/270 (v1 49 v2 49); rejected 4; gen_failed 0; finalize_failed 0; 33.3 GB kept; claimed 105; accepted in last hour 21; sets done ['val', 'train'] | in flight 5
2026-12-05T07:39:02-05:00 [f j35787900] reconcile: 102 rows, 0 changed; plate accepted lists {'confirm': 98, 'val': 0, 'train': 0}
2026-12-05T07:41:17-05:00 [w6 j35804107_6] s997050 a0 generated in 470s
2026-12-05T07:41:17-05:00 [w6 j35804107_6] time budget used (941s left)
2026-12-05T07:41:17-05:00 [w6 j35804107_6] exit rc=0 made=14
2026-12-05T07:41:18-05:00 [f j35787900] qa gate on 1 scenes: s997050.a0
2026-12-05T07:42:36-05:00 [f j35787900] s997050 a0 accepted (qa pass, variants v3b_nom 69s for 1 scenes)
2026-12-05T07:43:54-05:00 [w12 j35816341_12] start on a1112u29n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T07:43:55-05:00 [w12 j35816341_12] scratch quota 11 %
2026-12-05T07:43:56-05:00 [w12 j35816341_12] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T07:43:56-05:00 [w12 j35816341_12] gen s997052 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T07:46:29-05:00 [w8 j35805146_8] s997051 a0 generated in 646s
2026-12-05T07:46:30-05:00 [w8 j35805146_8] gen s996053 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 29m)
2026-12-05T07:47:08-05:00 [f j35787900] qa gate on 1 scenes: s997051.a0
2026-12-05T07:47:20-05:00 [w7 j35805145_7] s996052 a0 generated in 633s
2026-12-05T07:47:20-05:00 [w7 j35805145_7] gen s997053 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 29m)
2026-12-05T07:47:44-05:00 [w9 j35805147_9] s996051 a0 generated in 801s
2026-12-05T07:47:44-05:00 [w9 j35805147_9] gen s996054 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 28m)
2026-12-05T07:48:00-05:00 [f j35787900] s997051 a0 accepted (qa pass, variants v3b_nom 44s for 1 scenes)
2026-12-05T07:48:00-05:00 [f j35787900] qa gate on 2 scenes: s996051.a0 s996052.a0
2026-12-05T07:49:29-05:00 [f j35787900] s996051 a0 accepted (qa pass, variants v3b_nom 73s for 2 scenes)
2026-12-05T07:49:30-05:00 [f j35787900] s996052 a0 accepted (qa pass, variants v3b_nom 73s for 2 scenes)
2026-12-05T07:50:30-05:00 [w12 j35816341_12] s997052 a0 generated in 394s
2026-12-05T07:50:30-05:00 [w12 j35816341_12] gen s997054 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T07:51:00-05:00 [f j35787900] qa gate on 1 scenes: s997052.a0
2026-12-05T07:51:51-05:00 [f j35787900] s997052 a0 accepted (qa pass, variants v3b_nom 42s for 1 scenes)
2026-12-05T07:53:52-05:00 [w5 j35803919_5] s996044 a1 FAILED rc=124 after 1500s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996044.a1.log)
2026-12-05T07:53:52-05:00 [w5 j35803919_5] time budget used (-1s left)
2026-12-05T07:53:52-05:00 [w5 j35803919_5] exit rc=0 made=11
2026-12-05T07:54:07-05:00 [f j35787900] s996044 generation failed twice (manifest row gen_failed)
2026-12-05T07:54:07-05:00 [f j35787900] progress: accepted PLATE 103 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 103/270 (v1 51 v2 52); rejected 4; gen_failed 1; finalize_failed 0; 35.1 GB kept; claimed 110; accepted in last hour 19; sets done ['val', 'train'] | in flight 5
2026-12-05T07:54:08-05:00 [f j35787900] reconcile: 108 rows, 0 changed; plate accepted lists {'confirm': 103, 'val': 0, 'train': 0}
2026-12-05T07:56:47-05:00 [w8 j35805146_8] s996053 a0 generated in 617s
2026-12-05T07:56:47-05:00 [w8 j35805146_8] time budget used (1118s left)
2026-12-05T07:56:47-05:00 [w8 j35805146_8] exit rc=0 made=13
2026-12-05T07:56:52-05:00 [w13 j35817249_13] start on a1127u09n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T07:56:52-05:00 [w14 j35817250_14] start on a1127u44n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T07:56:53-05:00 [w14 j35817250_14] scratch quota 11 %
2026-12-05T07:56:53-05:00 [w13 j35817249_13] scratch quota 11 %
2026-12-05T07:56:54-05:00 [w14 j35817250_14] reap stale claim s996044.a0 (job 35787898_5 gone)
2026-12-05T07:56:54-05:00 [w13 j35817249_13] reap stale claim s996044.a0 (job 35787898_5 gone)
2026-12-05T07:56:57-05:00 [w13 j35817249_13] gpu NVIDIA H100 80GB HBM3
2026-12-05T07:56:57-05:00 [w13 j35817249_13] gen s996044 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T07:56:57-05:00 [w14 j35817250_14] gpu NVIDIA H100 80GB HBM3
2026-12-05T07:56:57-05:00 [w14 j35817250_14] gen s996055 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T07:57:09-05:00 [f j35787900] qa gate on 1 scenes: s996053.a0
2026-12-05T07:57:22-05:00 [w12 j35816341_12] s997054 a0 generated in 412s
2026-12-05T07:57:22-05:00 [w12 j35816341_12] gen s997055 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T07:58:05-05:00 [f j35787900] s996053 a0 accepted (qa pass, variants v3b_nom 45s for 1 scenes)
2026-12-05T07:58:05-05:00 [f j35787900] qa gate on 1 scenes: s997054.a0
2026-12-05T07:58:17-05:00 [w11 j35814691_11] s996001 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996001.a0.log)
2026-12-05T07:58:17-05:00 [w11 j35814691_11] gen s996001 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T07:58:59-05:00 [f j35787900] s997054 a0 accepted (qa pass, variants v3b_nom 45s for 1 scenes)
2026-12-05T08:01:02-05:00 [w9 j35805147_9] s996054 a0 generated in 798s
2026-12-05T08:01:02-05:00 [w9 j35805147_9] time budget used (863s left)
2026-12-05T08:01:02-05:00 [w9 j35805147_9] exit rc=0 made=12
2026-12-05T08:01:15-05:00 [f j35787900] qa gate on 1 scenes: s996054.a0
2026-12-05T08:02:33-05:00 [f j35787900] s996054 a0 accepted (qa pass, variants v3b_nom 66s for 1 scenes)
2026-12-05T08:03:11-05:00 [w15 j35817660_15] start on a1127u33n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T08:03:12-05:00 [w15 j35817660_15] scratch quota 13 %
2026-12-05T08:03:16-05:00 [w15 j35817660_15] gpu NVIDIA H100 80GB HBM3
2026-12-05T08:03:16-05:00 [w15 j35817660_15] gen s996056 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T08:04:01-05:00 [w12 j35816341_12] s997055 a0 generated in 399s
2026-12-05T08:04:01-05:00 [w12 j35816341_12] gen s997056 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T08:04:04-05:00 [f j35787900] qa gate on 1 scenes: s997055.a0
2026-12-05T08:05:18-05:00 [f j35787900] s997055 a0 accepted (qa pass, variants v3b_nom 65s for 1 scenes)
2026-12-05T08:06:24-05:00 [w14 j35817250_14] s996055 a0 generated in 567s
2026-12-05T08:06:24-05:00 [w14 j35817250_14] gen s996057 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T08:06:50-05:00 [f j35787900] qa gate on 1 scenes: s996055.a0
2026-12-05T08:08:03-05:00 [f j35787900] s996055 a0 accepted (qa pass, variants v3b_nom 65s for 1 scenes)
2026-12-05T08:09:36-05:00 [f j35787900] progress: accepted PLATE 108 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 108/270 (v1 54 v2 54); rejected 4; gen_failed 1; finalize_failed 0; 36.7 GB kept; claimed 115; accepted in last hour 19; sets done ['val', 'train'] | in flight 5
2026-12-05T08:09:36-05:00 [f j35787900] reconcile: 113 rows, 0 changed; plate accepted lists {'confirm': 108, 'val': 0, 'train': 0}
2026-12-05T08:12:40-05:00 [w12 j35816341_12] s997056 a0 generated in 519s
2026-12-05T08:12:40-05:00 [w12 j35816341_12] gen s997057 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T08:13:24-05:00 [f j35787900] qa gate on 1 scenes: s997056.a0
2026-12-05T08:14:34-05:00 [f j35787900] s997056 a0 accepted (qa pass, variants v3b_nom 59s for 1 scenes)
2026-12-05T08:16:06-05:00 [w7 j35805145_7] s997053 a0 generated in 1726s
2026-12-05T08:16:06-05:00 [w7 j35805145_7] time budget used (-41s left)
2026-12-05T08:16:06-05:00 [w7 j35805145_7] exit rc=0 made=13
2026-12-05T08:16:31-05:00 [w14 j35817250_14] s996057 a0 generated in 607s
2026-12-05T08:16:31-05:00 [w14 j35817250_14] gen s996058 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T08:16:50-05:00 [f j35787900] qa gate on 2 scenes: s996057.a0 s997053.a0
2026-12-05T08:17:02-05:00 [w15 j35817660_15] s996056 a0 generated in 825s
2026-12-05T08:17:02-05:00 [w15 j35817660_15] gen s997058 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T08:18:22-05:00 [f j35787900] s996057 a0 accepted (qa pass, variants v3b_nom 73s for 1 scenes)
2026-12-05T08:18:22-05:00 [f j35787900] s997053 a0 QA fail B1_item_item_depth
2026-12-05T08:18:24-05:00 [f j35787900] s997053 queued for one retry with a new seed
2026-12-05T08:18:25-05:00 [f j35787900] qa gate on 1 scenes: s996056.a0
2026-12-05T08:18:36-05:00 [f j35787900] s996056 a0 QA fail B1_item_item_depth
2026-12-05T08:18:38-05:00 [f j35787900] s996056 queued for one retry with a new seed
2026-12-05T08:18:45-05:00 [w16 j35818973_16] start on a1112u29n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T08:18:45-05:00 [w16 j35818973_16] scratch quota 13 %
2026-12-05T08:18:47-05:00 [w16 j35818973_16] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T08:18:47-05:00 [w16 j35818973_16] gen s996056 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T08:19:27-05:00 [w12 j35816341_12] s997057 a0 generated in 407s
2026-12-05T08:19:27-05:00 [w12 j35816341_12] gen s997053 a1 set confirm split test layout crowded seed 1998 recipe v2 (timeout 40m)
2026-12-05T08:20:09-05:00 [f j35787900] qa gate on 1 scenes: s997057.a0
2026-12-05T08:21:19-05:00 [f j35787900] s997057 a0 accepted (qa pass, variants v3b_nom 61s for 1 scenes)
2026-12-05T08:25:07-05:00 [f j35787900] progress: accepted PLATE 111 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 111/270 (v1 55 v2 56); rejected 6; gen_failed 1; finalize_failed 0; 37.7 GB kept; claimed 118; accepted in last hour 18; sets done ['val', 'train'] | in flight 5
2026-12-05T08:25:08-05:00 [f j35787900] reconcile: 118 rows, 0 changed; plate accepted lists {'confirm': 111, 'val': 0, 'train': 0}
2026-12-05T08:25:42-05:00 [w16 j35818973_16] s996056 a1 generated in 415s
2026-12-05T08:25:42-05:00 [w16 j35818973_16] gen s996059 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T08:25:53-05:00 [f j35787900] qa gate on 1 scenes: s996056.a1
2026-12-05T08:27:07-05:00 [w14 j35817250_14] s996058 a0 generated in 636s
2026-12-05T08:27:08-05:00 [w14 j35817250_14] gen s997059 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T08:27:23-05:00 [f j35787900] s996056 a1 accepted (qa pass, variants v3b_nom 77s for 1 scenes)
2026-12-05T08:27:23-05:00 [f j35787900] qa gate on 1 scenes: s996058.a0
2026-12-05T08:27:36-05:00 [w15 j35817660_15] s997058 a0 generated in 634s
2026-12-05T08:27:36-05:00 [w15 j35817660_15] gen s996060 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T08:28:33-05:00 [f j35787900] s996058 a0 accepted (qa pass, variants v3b_nom 60s for 1 scenes)
2026-12-05T08:28:34-05:00 [f j35787900] qa gate on 1 scenes: s997058.a0
2026-12-05T08:29:43-05:00 [f j35787900] s997058 a0 accepted (qa pass, variants v3b_nom 58s for 1 scenes)
2026-12-05T08:32:12-05:00 [w16 j35818973_16] s996059 a0 generated in 390s
2026-12-05T08:32:12-05:00 [w16 j35818973_16] gen s997060 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T08:32:44-05:00 [f j35787900] qa gate on 1 scenes: s996059.a0
2026-12-05T08:33:37-05:00 [f j35787900] s996059 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T08:33:55-05:00 [w12 j35816341_12] s997053 a1 generated in 868s
2026-12-05T08:33:55-05:00 [w12 j35816341_12] gen s996061 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T08:34:23-05:00 [f j35787900] qa gate on 1 scenes: s997053.a1
2026-12-05T08:34:29-05:00 [w17 j35819830_17] start on a1112u13n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T08:34:30-05:00 [w17 j35819830_17] scratch quota 13 %
2026-12-05T08:34:30-05:00 [w17 j35819830_17] reap stale claim s996001.a0 (job 35787898_11 gone)
2026-12-05T08:34:30-05:00 [w17 j35819830_17] reap stale claim s996001.a1 (job 35787898_11 gone)
2026-12-05T08:34:32-05:00 [w17 j35819830_17] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T08:34:32-05:00 [w17 j35819830_17] gen s996001 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T08:35:25-05:00 [f j35787900] s997053 a1 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T08:36:56-05:00 [w14 j35817250_14] s997059 a0 generated in 588s
2026-12-05T08:36:56-05:00 [w14 j35817250_14] gen s997061 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T08:36:57-05:00 [w13 j35817249_13] s996044 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996044.a0.log)
2026-12-05T08:36:57-05:00 [w13 j35817249_13] gen s996062 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T08:37:42-05:00 [f j35787900] qa gate on 1 scenes: s997059.a0
2026-12-05T08:38:40-05:00 [f j35787900] s997059 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T08:39:51-05:00 [w16 j35818973_16] s997060 a0 generated in 459s
2026-12-05T08:39:51-05:00 [w16 j35818973_16] gen s997062 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T08:40:10-05:00 [f j35787900] qa gate on 1 scenes: s997060.a0
2026-12-05T08:41:18-05:00 [f j35787900] s997060 a0 accepted (qa pass, variants v3b_nom 58s for 1 scenes)
2026-12-05T08:41:19-05:00 [f j35787900] progress: accepted PLATE 118 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 118/270 (v1 58 v2 60); rejected 6; gen_failed 1; finalize_failed 0; 40.2 GB kept; claimed 126; accepted in last hour 20; sets done ['val', 'train'] | in flight 6
2026-12-05T08:41:20-05:00 [f j35787900] reconcile: 125 rows, 0 changed; plate accepted lists {'confirm': 118, 'val': 0, 'train': 0}
2026-12-05T08:42:33-05:00 [w15 j35817660_15] s996060 a0 generated in 897s
2026-12-05T08:42:33-05:00 [w15 j35817660_15] gen s996063 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T08:42:50-05:00 [f j35787900] qa gate on 1 scenes: s996060.a0
2026-12-05T08:43:59-05:00 [f j35787900] s996060 a0 accepted (qa pass, variants v3b_nom 58s for 1 scenes)
2026-12-05T08:46:07-05:00 [w12 j35816341_12] s996061 a0 generated in 732s
2026-12-05T08:46:07-05:00 [w12 j35816341_12] gen s997063 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T08:46:15-05:00 [f j35787900] qa gate on 1 scenes: s996061.a0
2026-12-05T08:47:16-05:00 [w16 j35818973_16] s997062 a0 generated in 445s
2026-12-05T08:47:16-05:00 [w16 j35818973_16] gen s996064 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T08:47:21-05:00 [f j35787900] s996061 a0 accepted (qa pass, variants v3b_nom 55s for 1 scenes)
2026-12-05T08:47:22-05:00 [f j35787900] qa gate on 1 scenes: s997062.a0
2026-12-05T08:47:32-05:00 [w14 j35817250_14] s997061 a0 generated in 636s
2026-12-05T08:47:32-05:00 [w14 j35817250_14] gen s997064 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T08:48:24-05:00 [f j35787900] s997062 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T08:48:25-05:00 [f j35787900] qa gate on 1 scenes: s997061.a0
2026-12-05T08:49:18-05:00 [f j35787900] s997061 a0 accepted (qa pass, variants v3b_nom 45s for 1 scenes)
2026-12-05T08:49:19-05:00 [w13 j35817249_13] s996062 a0 generated in 742s
2026-12-05T08:49:19-05:00 [w13 j35817249_13] gen s996065 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T08:50:03-05:00 [f j35787900] qa gate on 1 scenes: s996062.a0
2026-12-05T08:51:10-05:00 [f j35787900] s996062 a0 accepted (qa pass, variants v3b_nom 55s for 1 scenes)
2026-12-05T08:53:13-05:00 [w12 j35816341_12] s997063 a0 generated in 426s
2026-12-05T08:53:13-05:00 [w12 j35816341_12] gen s997065 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T08:53:26-05:00 [f j35787900] qa gate on 1 scenes: s997063.a0
2026-12-05T08:53:46-05:00 [w15 j35817660_15] s996063 a0 generated in 673s
2026-12-05T08:53:46-05:00 [w15 j35817660_15] gen s996066 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T08:54:24-05:00 [w16 j35818973_16] s996064 a0 generated in 428s
2026-12-05T08:54:24-05:00 [w16 j35818973_16] gen s997066 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T08:54:33-05:00 [f j35787900] s997063 a0 accepted (qa pass, variants v3b_nom 56s for 1 scenes)
2026-12-05T08:54:33-05:00 [f j35787900] qa gate on 2 scenes: s996063.a0 s996064.a0
2026-12-05T08:55:52-05:00 [f j35787900] s996063 a0 accepted (qa pass, variants v3b_nom 60s for 2 scenes)
2026-12-05T08:55:53-05:00 [f j35787900] s996064 a0 accepted (qa pass, variants v3b_nom 60s for 2 scenes)
2026-12-05T08:56:39-05:00 [f j35787900] progress: accepted PLATE 126 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 126/270 (v1 63 v2 63); rejected 6; gen_failed 1; finalize_failed 0; 42.9 GB kept; claimed 134; accepted in last hour 23; sets done ['val', 'train'] | in flight 6
2026-12-05T08:56:40-05:00 [f j35787900] reconcile: 133 rows, 0 changed; plate accepted lists {'confirm': 126, 'val': 0, 'train': 0}
2026-12-05T08:58:34-05:00 [w14 j35817250_14] s997064 a0 generated in 662s
2026-12-05T08:58:34-05:00 [w14 j35817250_14] gen s996067 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T08:58:56-05:00 [f j35787900] qa gate on 1 scenes: s997064.a0
2026-12-05T08:59:11-05:00 [w13 j35817249_13] s996065 a0 generated in 592s
2026-12-05T08:59:11-05:00 [w13 j35817249_13] gen s997067 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T09:00:04-05:00 [f j35787900] s997064 a0 accepted (qa pass, variants v3b_nom 59s for 1 scenes)
2026-12-05T09:00:05-05:00 [f j35787900] qa gate on 1 scenes: s996065.a0
2026-12-05T09:00:51-05:00 [w12 j35816341_12] s997065 a0 generated in 458s
2026-12-05T09:00:51-05:00 [w12 j35816341_12] gen s996068 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:01:10-05:00 [f j35787900] s996065 a0 accepted (qa pass, variants v3b_nom 58s for 1 scenes)
2026-12-05T09:01:10-05:00 [f j35787900] qa gate on 1 scenes: s997065.a0
2026-12-05T09:02:22-05:00 [f j35787900] s997065 a0 accepted (qa pass, variants v3b_nom 58s for 1 scenes)
2026-12-05T09:02:52-05:00 [w16 j35818973_16] s997066 a0 generated in 507s
2026-12-05T09:02:52-05:00 [w16 j35818973_16] gen s997068 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:03:07-05:00 [f j35787900] qa gate on 1 scenes: s997066.a0
2026-12-05T09:03:58-05:00 [f j35787900] s997066 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T09:06:52-05:00 [w15 j35817660_15] s996066 a0 generated in 786s
2026-12-05T09:06:52-05:00 [w15 j35817660_15] gen s996069 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:06:59-05:00 [f j35787900] qa gate on 1 scenes: s996066.a0
2026-12-05T09:08:03-05:00 [f j35787900] s996066 a0 accepted (qa pass, variants v3b_nom 57s for 1 scenes)
2026-12-05T09:08:28-05:00 [w12 j35816341_12] s996068 a0 generated in 457s
2026-12-05T09:08:28-05:00 [w12 j35816341_12] gen s997069 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:08:48-05:00 [f j35787900] qa gate on 1 scenes: s996068.a0
2026-12-05T09:08:54-05:00 [w13 j35817249_13] s997067 a0 generated in 583s
2026-12-05T09:08:54-05:00 [w13 j35817249_13] gen s996070 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:08:54-05:00 [w14 j35817250_14] s996067 a0 generated in 620s
2026-12-05T09:08:55-05:00 [w14 j35817250_14] gen s997070 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:09:56-05:00 [f j35787900] s996068 a0 accepted (qa pass, variants v3b_nom 58s for 1 scenes)
2026-12-05T09:09:57-05:00 [f j35787900] qa gate on 2 scenes: s996067.a0 s997067.a0
2026-12-05T09:11:06-05:00 [f j35787900] s996067 a0 accepted (qa pass, variants v3b_nom 55s for 2 scenes)
2026-12-05T09:11:07-05:00 [f j35787900] s997067 a0 accepted (qa pass, variants v3b_nom 55s for 2 scenes)
2026-12-05T09:11:28-05:00 [w16 j35818973_16] s997068 a0 generated in 516s
2026-12-05T09:11:28-05:00 [w16 j35818973_16] gen s996071 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T09:11:54-05:00 [f j35787900] qa gate on 1 scenes: s997068.a0
2026-12-05T09:13:12-05:00 [f j35787900] s997068 a0 accepted (qa pass, variants v3b_nom 68s for 1 scenes)
2026-12-05T09:13:13-05:00 [f j35787900] progress: accepted PLATE 135 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 135/270 (v1 67 v2 68); rejected 6; gen_failed 1; finalize_failed 0; 45.9 GB kept; claimed 143; accepted in last hour 27; sets done ['val', 'train'] | in flight 6
2026-12-05T09:13:14-05:00 [f j35787900] reconcile: 142 rows, 0 changed; plate accepted lists {'confirm': 135, 'val': 0, 'train': 0}
2026-12-05T09:14:32-05:00 [w17 j35819830_17] s996001 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996001.a0.log)
2026-12-05T09:14:32-05:00 [w17 j35819830_17] gen s996001 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T09:15:50-05:00 [w12 j35816341_12] s997069 a0 generated in 442s
2026-12-05T09:15:50-05:00 [w12 j35816341_12] gen s997071 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T09:16:15-05:00 [f j35787900] qa gate on 1 scenes: s997069.a0
2026-12-05T09:17:15-05:00 [f j35787900] s997069 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T09:18:58-05:00 [w16 j35818973_16] s996071 a0 generated in 450s
2026-12-05T09:18:58-05:00 [w16 j35818973_16] gen s996072 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:19:30-05:00 [f j35787900] qa gate on 1 scenes: s996071.a0
2026-12-05T09:20:28-05:00 [f j35787900] s996071 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T09:20:40-05:00 [w14 j35817250_14] s997070 a0 generated in 705s
2026-12-05T09:20:40-05:00 [w14 j35817250_14] gen s997072 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:21:12-05:00 [w15 j35817660_15] s996069 a0 generated in 860s
2026-12-05T09:21:12-05:00 [w15 j35817660_15] gen s996073 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:21:14-05:00 [f j35787900] qa gate on 2 scenes: s996069.a0 s997070.a0
2026-12-05T09:22:28-05:00 [w12 j35816341_12] s997071 a0 generated in 398s
2026-12-05T09:22:28-05:00 [w12 j35816341_12] gen s997073 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:22:32-05:00 [f j35787900] s996069 a0 accepted (qa pass, variants v3b_nom 58s for 2 scenes)
2026-12-05T09:22:33-05:00 [f j35787900] s997070 a0 accepted (qa pass, variants v3b_nom 58s for 2 scenes)
2026-12-05T09:22:33-05:00 [f j35787900] qa gate on 1 scenes: s997071.a0
2026-12-05T09:23:32-05:00 [w13 j35817249_13] s996070 a0 generated in 878s
2026-12-05T09:23:33-05:00 [w13 j35817249_13] gen s996074 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:23:36-05:00 [f j35787900] s997071 a0 accepted (qa pass, variants v3b_nom 57s for 1 scenes)
2026-12-05T09:23:36-05:00 [f j35787900] qa gate on 1 scenes: s996070.a0
2026-12-05T09:24:41-05:00 [f j35787900] s996070 a0 accepted (qa pass, variants v3b_nom 56s for 1 scenes)
2026-12-05T09:24:43-05:00 [f j35787900] wall time used; successor continues
2026-12-05T09:24:43-05:00 [f j35787900] exit rc=0
2026-12-05T09:24:45-05:00 [f j35806027] start code 8146aa8e variants v3b_nom
2026-12-05T09:24:45-05:00 [f j35806027] successor 35824300 submitted
2026-12-05T09:24:48-05:00 [f j35806027] reconcile: 148 rows, 0 changed; plate accepted lists {'confirm': 141, 'val': 0, 'train': 0}
2026-12-05T09:24:49-05:00 [f j35806027] progress: accepted PLATE 141 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 141/270 (v1 70 v2 71); rejected 6; gen_failed 1; finalize_failed 0; 48.0 GB kept; claimed 149; accepted in last hour 30; sets done ['val', 'train'] | in flight 7
2026-12-05T09:24:50-05:00 [f j35806027] reconcile: 148 rows, 0 changed; plate accepted lists {'confirm': 141, 'val': 0, 'train': 0}
2026-12-05T09:27:32-05:00 [w16 j35818973_16] s996072 a0 generated in 514s
2026-12-05T09:27:32-05:00 [w16 j35818973_16] gen s997074 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:27:51-05:00 [f j35806027] qa gate on 1 scenes: s996072.a0
2026-12-05T09:28:57-05:00 [f j35806027] s996072 a0 accepted (qa pass, variants v3b_nom 56s for 1 scenes)
2026-12-05T09:31:36-05:00 [w14 j35817250_14] s997072 a0 generated in 656s
2026-12-05T09:31:36-05:00 [w14 j35817250_14] gen s996075 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T09:31:58-05:00 [f j35806027] qa gate on 1 scenes: s997072.a0
2026-12-05T09:32:57-05:00 [f j35806027] s997072 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T09:33:01-05:00 [w15 j35817660_15] s996073 a0 generated in 709s
2026-12-05T09:33:01-05:00 [w15 j35817660_15] gen s997075 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T09:33:43-05:00 [f j35806027] qa gate on 1 scenes: s996073.a0
2026-12-05T09:33:49-05:00 [w12 j35816341_12] s997073 a0 generated in 681s
2026-12-05T09:33:49-05:00 [w12 j35816341_12] gen s996076 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:34:26-05:00 [w16 j35818973_16] s997074 a0 generated in 414s
2026-12-05T09:34:26-05:00 [w16 j35818973_16] gen s997076 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:34:49-05:00 [f j35806027] s996073 a0 accepted (qa pass, variants v3b_nom 55s for 1 scenes)
2026-12-05T09:34:49-05:00 [f j35806027] qa gate on 2 scenes: s997073.a0 s997074.a0
2026-12-05T09:35:10-05:00 [w13 j35817249_13] s996074 a0 generated in 697s
2026-12-05T09:35:11-05:00 [w13 j35817249_13] gen s996077 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:36:05-05:00 [f j35806027] s997073 a0 accepted (qa pass, variants v3b_nom 56s for 2 scenes)
2026-12-05T09:36:06-05:00 [f j35806027] s997074 a0 accepted (qa pass, variants v3b_nom 56s for 2 scenes)
2026-12-05T09:36:06-05:00 [f j35806027] qa gate on 1 scenes: s996074.a0
2026-12-05T09:37:14-05:00 [f j35806027] s996074 a0 accepted (qa pass, variants v3b_nom 56s for 1 scenes)
2026-12-05T09:40:16-05:00 [f j35806027] progress: accepted PLATE 147 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 147/270 (v1 73 v2 74); rejected 6; gen_failed 1; finalize_failed 0; 50.0 GB kept; claimed 155; accepted in last hour 30; sets done ['val', 'train'] | in flight 7
2026-12-05T09:40:18-05:00 [f j35806027] reconcile: 154 rows, 0 changed; plate accepted lists {'confirm': 147, 'val': 0, 'train': 0}
2026-12-05T09:42:54-05:00 [w12 j35816341_12] s996076 a0 generated in 545s
2026-12-05T09:42:54-05:00 [w12 j35816341_12] gen s997077 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:43:19-05:00 [f j35806027] qa gate on 1 scenes: s996076.a0
2026-12-05T09:43:28-05:00 [w16 j35818973_16] s997076 a0 generated in 542s
2026-12-05T09:43:28-05:00 [w16 j35818973_16] gen s996078 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:44:00-05:00 [w15 j35817660_15] s997075 a0 generated in 659s
2026-12-05T09:44:00-05:00 [w15 j35817660_15] gen s997078 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:44:29-05:00 [f j35806027] s996076 a0 accepted (qa pass, variants v3b_nom 56s for 1 scenes)
2026-12-05T09:44:29-05:00 [f j35806027] qa gate on 2 scenes: s997075.a0 s997076.a0
2026-12-05T09:45:42-05:00 [f j35806027] s997075 a0 accepted (qa pass, variants v3b_nom 55s for 2 scenes)
2026-12-05T09:45:43-05:00 [f j35806027] s997076 a0 accepted (qa pass, variants v3b_nom 55s for 2 scenes)
2026-12-05T09:45:50-05:00 [w14 j35817250_14] s996075 a0 generated in 854s
2026-12-05T09:45:50-05:00 [w14 j35817250_14] gen s996079 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T09:46:06-05:00 [w13 j35817249_13] s996077 a0 generated in 655s
2026-12-05T09:46:07-05:00 [w13 j35817249_13] gen s997079 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T09:46:29-05:00 [f j35806027] qa gate on 2 scenes: s996075.a0 s996077.a0
2026-12-05T09:47:37-05:00 [f j35806027] s996075 a0 accepted (qa pass, variants v3b_nom 55s for 2 scenes)
2026-12-05T09:47:38-05:00 [f j35806027] s996077 a0 accepted (qa pass, variants v3b_nom 55s for 2 scenes)
2026-12-05T09:48:39-05:00 [w18 j35825471_18] start on a1112u13n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T09:48:40-05:00 [w18 j35825471_18] scratch quota 13 %
2026-12-05T09:48:40-05:00 [w18 j35825471_18] reap stale claim s996001.a0 (job 35787898_17 gone)
2026-12-05T09:48:40-05:00 [w18 j35825471_18] reap stale claim s996001.a1 (job 35787898_17 gone)
2026-12-05T09:48:42-05:00 [w18 j35825471_18] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T09:48:42-05:00 [w18 j35825471_18] gen s996001 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:50:28-05:00 [w16 j35818973_16] s996078 a0 generated in 420s
2026-12-05T09:50:28-05:00 [w16 j35818973_16] gen s996080 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:50:39-05:00 [f j35806027] qa gate on 1 scenes: s996078.a0
2026-12-05T09:51:31-05:00 [f j35806027] s996078 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T09:51:56-05:00 [w12 j35816341_12] s997077 a0 generated in 542s
2026-12-05T09:51:56-05:00 [w12 j35816341_12] gen s997080 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:52:17-05:00 [f j35806027] qa gate on 1 scenes: s997077.a0
2026-12-05T09:53:27-05:00 [f j35806027] s997077 a0 accepted (qa pass, variants v3b_nom 55s for 1 scenes)
2026-12-05T09:54:12-05:00 [w15 j35817660_15] s997078 a0 generated in 612s
2026-12-05T09:54:13-05:00 [w15 j35817660_15] gen s996081 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:54:57-05:00 [f j35806027] qa gate on 1 scenes: s997078.a0
2026-12-05T09:56:00-05:00 [f j35806027] s997078 a0 accepted (qa pass, variants v3b_nom 53s for 1 scenes)
2026-12-05T09:56:01-05:00 [f j35806027] progress: accepted PLATE 155 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 155/270 (v1 77 v2 78); rejected 6; gen_failed 1; finalize_failed 0; 52.8 GB kept; claimed 163; accepted in last hour 29; sets done ['val', 'train'] | in flight 6
2026-12-05T09:56:02-05:00 [f j35806027] reconcile: 162 rows, 0 changed; plate accepted lists {'confirm': 155, 'val': 0, 'train': 0}
2026-12-05T09:56:36-05:00 [w13 j35817249_13] s997079 a0 generated in 629s
2026-12-05T09:56:37-05:00 [w13 j35817249_13] gen s997081 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T09:56:47-05:00 [f j35806027] qa gate on 1 scenes: s997079.a0
2026-12-05T09:57:49-05:00 [f j35806027] s997079 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T09:58:52-05:00 [w16 j35818973_16] s996080 a0 generated in 503s
2026-12-05T09:58:52-05:00 [w16 j35818973_16] gen s996082 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T09:59:20-05:00 [f j35806027] qa gate on 1 scenes: s996080.a0
2026-12-05T09:59:56-05:00 [w12 j35816341_12] s997080 a0 generated in 480s
2026-12-05T09:59:56-05:00 [w12 j35816341_12] gen s997082 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T10:00:21-05:00 [f j35806027] s996080 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T10:00:21-05:00 [f j35806027] qa gate on 1 scenes: s997080.a0
2026-12-05T10:00:22-05:00 [w14 j35817250_14] s996079 a0 generated in 872s
2026-12-05T10:00:22-05:00 [w14 j35817250_14] gen s996083 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T10:01:27-05:00 [f j35806027] s997080 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T10:01:27-05:00 [f j35806027] qa gate on 1 scenes: s996079.a0
2026-12-05T10:02:25-05:00 [f j35806027] s996079 a0 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T10:04:36-05:00 [w15 j35817660_15] s996081 a0 generated in 623s
2026-12-05T10:04:36-05:00 [w15 j35817660_15] gen s997083 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T10:04:41-05:00 [f j35806027] qa gate on 1 scenes: s996081.a0
2026-12-05T10:05:41-05:00 [f j35806027] s996081 a0 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T10:06:04-05:00 [w16 j35818973_16] s996082 a0 generated in 432s
2026-12-05T10:06:04-05:00 [w16 j35818973_16] gen s996084 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T10:06:26-05:00 [f j35806027] qa gate on 1 scenes: s996082.a0
2026-12-05T10:07:25-05:00 [f j35806027] s996082 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T10:07:26-05:00 [w12 j35816341_12] s997082 a0 generated in 450s
2026-12-05T10:07:26-05:00 [w12 j35816341_12] gen s997084 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 35m)
2026-12-05T10:08:04-05:00 [w13 j35817249_13] s997081 a0 generated in 687s
2026-12-05T10:08:04-05:00 [w13 j35817249_13] gen s996085 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T10:08:10-05:00 [f j35806027] qa gate on 2 scenes: s997081.a0 s997082.a0
2026-12-05T10:09:26-05:00 [f j35806027] s997081 a0 accepted (qa pass, variants v3b_nom 48s for 2 scenes)
2026-12-05T10:09:27-05:00 [f j35806027] s997082 a0 accepted (qa pass, variants v3b_nom 48s for 2 scenes)
2026-12-05T10:09:35-05:00 [w14 j35817250_14] s996083 a0 generated in 553s
2026-12-05T10:09:36-05:00 [w14 j35817250_14] gen s997085 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T10:10:12-05:00 [f j35806027] qa gate on 1 scenes: s996083.a0
2026-12-05T10:11:10-05:00 [f j35806027] s996083 a0 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T10:11:11-05:00 [f j35806027] progress: accepted PLATE 164 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 164/270 (v1 82 v2 82); rejected 6; gen_failed 1; finalize_failed 0; 55.9 GB kept; claimed 172; accepted in last hour 30; sets done ['val', 'train'] | in flight 6
2026-12-05T10:11:12-05:00 [f j35806027] reconcile: 171 rows, 0 changed; plate accepted lists {'confirm': 164, 'val': 0, 'train': 0}
2026-12-05T10:14:44-05:00 [w16 j35818973_16] s996084 a0 generated in 520s
2026-12-05T10:14:44-05:00 [w16 j35818973_16] gen s996086 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T10:14:59-05:00 [f j35806027] qa gate on 1 scenes: s996084.a0
2026-12-05T10:16:07-05:00 [w15 j35817660_15] s997083 a0 generated in 691s
2026-12-05T10:16:08-05:00 [w15 j35817660_15] gen s997086 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T10:16:09-05:00 [f j35806027] s996084 a0 accepted (qa pass, variants v3b_nom 58s for 1 scenes)
2026-12-05T10:16:09-05:00 [f j35806027] qa gate on 1 scenes: s997083.a0
2026-12-05T10:17:02-05:00 [f j35806027] s997083 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T10:19:28-05:00 [w14 j35817250_14] s997085 a0 generated in 592s
2026-12-05T10:19:29-05:00 [w14 j35817250_14] gen s996087 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 36m)
2026-12-05T10:19:40-05:00 [w13 j35817249_13] s996085 a0 generated in 696s
2026-12-05T10:19:40-05:00 [w13 j35817249_13] gen s997087 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 36m)
2026-12-05T10:20:04-05:00 [f j35806027] qa gate on 2 scenes: s996085.a0 s997085.a0
2026-12-05T10:20:51-05:00 [w12 j35816341_12] s997084 a0 generated in 805s
2026-12-05T10:20:51-05:00 [w12 j35816341_12] time budget used (1263s left)
2026-12-05T10:20:51-05:00 [w12 j35816341_12] exit rc=0 made=18
2026-12-05T10:21:19-05:00 [f j35806027] s996085 a0 accepted (qa pass, variants v3b_nom 48s for 2 scenes)
2026-12-05T10:21:19-05:00 [f j35806027] s997085 a0 accepted (qa pass, variants v3b_nom 48s for 2 scenes)
2026-12-05T10:21:20-05:00 [f j35806027] qa gate on 1 scenes: s997084.a0
2026-12-05T10:21:41-05:00 [w16 j35818973_16] s996086 a0 generated in 417s
2026-12-05T10:21:41-05:00 [w16 j35818973_16] gen s996088 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T10:22:20-05:00 [f j35806027] s997084 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T10:22:20-05:00 [f j35806027] qa gate on 1 scenes: s996086.a0
2026-12-05T10:22:30-05:00 [w19 j35827708_19] start on a1112u29n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T10:22:31-05:00 [w19 j35827708_19] scratch quota 13 %
2026-12-05T10:22:33-05:00 [w19 j35827708_19] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T10:22:33-05:00 [w19 j35827708_19] gen s997088 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T10:23:16-05:00 [f j35806027] s996086 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T10:25:48-05:00 [w15 j35817660_15] s997086 a0 generated in 580s
2026-12-05T10:25:48-05:00 [w15 j35817660_15] gen s996089 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 36m)
2026-12-05T10:26:18-05:00 [f j35806027] qa gate on 1 scenes: s997086.a0
2026-12-05T10:27:09-05:00 [f j35806027] s997086 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T10:27:09-05:00 [f j35806027] progress: accepted PLATE 171 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 171/270 (v1 85 v2 86); rejected 6; gen_failed 1; finalize_failed 0; 58.1 GB kept; claimed 179; accepted in last hour 30; sets done ['val', 'train'] | in flight 6
2026-12-05T10:27:11-05:00 [f j35806027] reconcile: 178 rows, 0 changed; plate accepted lists {'confirm': 171, 'val': 0, 'train': 0}
2026-12-05T10:28:42-05:00 [w18 j35825471_18] s996001 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996001.a0.log)
2026-12-05T10:28:42-05:00 [w18 j35825471_18] gen s996001 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T10:29:23-05:00 [w16 j35818973_16] s996088 a0 generated in 462s
2026-12-05T10:29:23-05:00 [w16 j35818973_16] gen s997089 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T10:29:26-05:00 [f j35806027] qa gate on 1 scenes: s996088.a0
2026-12-05T10:29:41-05:00 [w14 j35817250_14] s996087 a0 generated in 612s
2026-12-05T10:29:41-05:00 [w14 j35817250_14] gen s996090 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 26m)
2026-12-05T10:29:48-05:00 [w13 j35817249_13] s997087 a0 generated in 608s
2026-12-05T10:29:48-05:00 [w13 j35817249_13] gen s997090 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 26m)
2026-12-05T10:30:22-05:00 [f j35806027] s996088 a0 accepted (qa pass, variants v3b_nom 44s for 1 scenes)
2026-12-05T10:30:22-05:00 [f j35806027] qa gate on 2 scenes: s996087.a0 s997087.a0
2026-12-05T10:30:26-05:00 [w19 j35827708_19] s997088 a0 generated in 473s
2026-12-05T10:30:26-05:00 [w19 j35827708_19] gen s996091 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T10:31:26-05:00 [f j35806027] s996087 a0 accepted (qa pass, variants v3b_nom 49s for 2 scenes)
2026-12-05T10:31:27-05:00 [f j35806027] s997087 a0 accepted (qa pass, variants v3b_nom 49s for 2 scenes)
2026-12-05T10:31:28-05:00 [f j35806027] qa gate on 1 scenes: s997088.a0
2026-12-05T10:32:25-05:00 [f j35806027] s997088 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T10:37:59-05:00 [w19 j35827708_19] s996091 a0 generated in 453s
2026-12-05T10:37:59-05:00 [w19 j35827708_19] gen s997091 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T10:38:07-05:00 [w15 j35817660_15] s996089 a0 generated in 739s
2026-12-05T10:38:07-05:00 [w15 j35817660_15] gen s996092 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 24m)
2026-12-05T10:38:27-05:00 [f j35806027] qa gate on 2 scenes: s996089.a0 s996091.a0
2026-12-05T10:38:54-05:00 [w13 j35817249_13] s997090 a0 generated in 546s
2026-12-05T10:38:54-05:00 [w13 j35817249_13] time budget used (958s left)
2026-12-05T10:38:54-05:00 [w13 j35817249_13] exit rc=0 made=11
2026-12-05T10:39:29-05:00 [w20 j35828529_20] start on a1112u09n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T10:39:29-05:00 [w20 j35828529_20] scratch quota 13 %
2026-12-05T10:39:30-05:00 [w20 j35828529_20] reap stale claim s996044.a0 (job 35787898_13 gone)
2026-12-05T10:39:30-05:00 [f j35806027] s996089 a0 accepted (qa pass, variants v3b_nom 47s for 2 scenes)
2026-12-05T10:39:31-05:00 [f j35806027] s996091 a0 accepted (qa pass, variants v3b_nom 47s for 2 scenes)
2026-12-05T10:39:31-05:00 [w20 j35828529_20] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T10:39:31-05:00 [w20 j35828529_20] gen s996044 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T10:39:32-05:00 [f j35806027] qa gate on 1 scenes: s997090.a0
2026-12-05T10:40:22-05:00 [f j35806027] s997090 a0 accepted (qa pass, variants v3b_nom 45s for 1 scenes)
2026-12-05T10:42:39-05:00 [f j35806027] progress: accepted PLATE 178 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 178/270 (v1 89 v2 89); rejected 6; gen_failed 1; finalize_failed 0; 60.5 GB kept; claimed 185; accepted in last hour 31; sets done ['val', 'train'] | in flight 6
2026-12-05T10:42:40-05:00 [f j35806027] reconcile: 185 rows, 0 changed; plate accepted lists {'confirm': 178, 'val': 0, 'train': 0}
2026-12-05T10:43:22-05:00 [w14 j35817250_14] s996090 a0 generated in 821s
2026-12-05T10:43:22-05:00 [w14 j35817250_14] time budget used (690s left)
2026-12-05T10:43:22-05:00 [w14 j35817250_14] exit rc=0 made=15
2026-12-05T10:43:25-05:00 [f j35806027] qa gate on 1 scenes: s996090.a0
2026-12-05T10:43:59-05:00 [w16 j35818973_16] s997089 a0 generated in 876s
2026-12-05T10:43:59-05:00 [w16 j35818973_16] gen s997092 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 33m)
2026-12-05T10:44:18-05:00 [f j35806027] s996090 a0 accepted (qa pass, variants v3b_nom 44s for 1 scenes)
2026-12-05T10:44:18-05:00 [f j35806027] qa gate on 1 scenes: s997089.a0
2026-12-05T10:45:06-05:00 [w21 j35828845_21] start on a1127u07n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T10:45:07-05:00 [w21 j35828845_21] scratch quota 13 %
2026-12-05T10:45:10-05:00 [w21 j35828845_21] gpu NVIDIA H100 80GB HBM3
2026-12-05T10:45:10-05:00 [w21 j35828845_21] gen s996093 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T10:45:15-05:00 [f j35806027] s997089 a0 accepted (qa pass, variants v3b_nom 45s for 1 scenes)
2026-12-05T10:45:25-05:00 [w19 j35827708_19] s997091 a0 generated in 446s
2026-12-05T10:45:25-05:00 [w19 j35827708_19] gen s997093 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T10:46:02-05:00 [f j35806027] qa gate on 1 scenes: s997091.a0
2026-12-05T10:46:55-05:00 [f j35806027] s997091 a0 accepted (qa pass, variants v3b_nom 45s for 1 scenes)
2026-12-05T10:48:52-05:00 [w15 j35817660_15] s996092 a0 generated in 645s
2026-12-05T10:48:52-05:00 [w15 j35817660_15] time budget used (739s left)
2026-12-05T10:48:52-05:00 [w15 j35817660_15] exit rc=0 made=14
2026-12-05T10:49:10-05:00 [f j35806027] qa gate on 1 scenes: s996092.a0
2026-12-05T10:50:06-05:00 [f j35806027] s996092 a0 accepted (qa pass, variants v3b_nom 44s for 1 scenes)
2026-12-05T10:50:42-05:00 [w22 j35829154_22] start on a1112u13n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T10:50:43-05:00 [w22 j35829154_22] scratch quota 13 %
2026-12-05T10:50:45-05:00 [w22 j35829154_22] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T10:50:45-05:00 [w22 j35829154_22] gen s996094 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T10:52:39-05:00 [w16 j35818973_16] s997092 a0 generated in 520s
2026-12-05T10:52:39-05:00 [w16 j35818973_16] gen s997094 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 25m)
2026-12-05T10:53:07-05:00 [f j35806027] qa gate on 1 scenes: s997092.a0
2026-12-05T10:53:58-05:00 [f j35806027] s997092 a0 accepted (qa pass, variants v3b_nom 44s for 1 scenes)
2026-12-05T10:56:25-05:00 [w21 j35828845_21] s996093 a0 generated in 675s
2026-12-05T10:56:25-05:00 [w21 j35828845_21] gen s996095 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T10:56:59-05:00 [f j35806027] qa gate on 1 scenes: s996093.a0
2026-12-05T10:57:56-05:00 [w22 j35829154_22] s996094 a0 generated in 431s
2026-12-05T10:57:56-05:00 [w22 j35829154_22] gen s997095 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T10:58:04-05:00 [f j35806027] s996093 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T10:58:04-05:00 [f j35806027] qa gate on 1 scenes: s996094.a0
2026-12-05T10:58:59-05:00 [f j35806027] s996094 a0 accepted (qa pass, variants v3b_nom 43s for 1 scenes)
2026-12-05T10:59:00-05:00 [f j35806027] progress: accepted PLATE 185 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 185/270 (v1 93 v2 92); rejected 6; gen_failed 1; finalize_failed 0; 62.9 GB kept; claimed 192; accepted in last hour 29; sets done ['val', 'train'] | in flight 6
2026-12-05T10:59:01-05:00 [f j35806027] reconcile: 192 rows, 0 changed; plate accepted lists {'confirm': 185, 'val': 0, 'train': 0}
2026-12-05T11:01:26-05:00 [w16 j35818973_16] s997094 a0 generated in 527s
2026-12-05T11:01:26-05:00 [w16 j35818973_16] time budget used (919s left)
2026-12-05T11:01:26-05:00 [w16 j35818973_16] exit rc=0 made=20
2026-12-05T11:02:02-05:00 [f j35806027] qa gate on 1 scenes: s997094.a0
2026-12-05T11:02:25-05:00 [w19 j35827708_19] s997093 a0 generated in 1020s
2026-12-05T11:02:25-05:00 [w19 j35827708_19] gen s996096 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:03:02-05:00 [f j35806027] s997094 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T11:03:02-05:00 [f j35806027] qa gate on 1 scenes: s997093.a0
2026-12-05T11:04:02-05:00 [f j35806027] s997093 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T11:04:48-05:00 [w23 j35829881_23] start on a1112u29n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T11:04:48-05:00 [w23 j35829881_23] scratch quota 13 %
2026-12-05T11:04:49-05:00 [w23 j35829881_23] reap stale claim s996001.a0 (job 35787898_18 gone)
2026-12-05T11:04:49-05:00 [w23 j35829881_23] reap stale claim s996001.a1 (job 35787898_18 gone)
2026-12-05T11:04:50-05:00 [w23 j35829881_23] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T11:04:50-05:00 [w23 j35829881_23] gen s996001 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:04:51-05:00 [w22 j35829154_22] s997095 a0 generated in 415s
2026-12-05T11:04:51-05:00 [w22 j35829154_22] gen s997096 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:05:34-05:00 [f j35806027] qa gate on 1 scenes: s997095.a0
2026-12-05T11:06:33-05:00 [f j35806027] s997095 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T11:07:35-05:00 [w24 j35830021_24] start on a1127u15n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T11:07:35-05:00 [w24 j35830021_24] scratch quota 13 %
2026-12-05T11:07:38-05:00 [w24 j35830021_24] gpu NVIDIA H100 80GB HBM3
2026-12-05T11:07:38-05:00 [w24 j35830021_24] gen s996097 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:09:59-05:00 [w19 j35827708_19] s996096 a0 generated in 454s
2026-12-05T11:09:59-05:00 [w19 j35827708_19] gen s997097 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:10:19-05:00 [f j35806027] qa gate on 1 scenes: s996096.a0
2026-12-05T11:11:17-05:00 [w21 j35828845_21] s996095 a0 generated in 892s
2026-12-05T11:11:17-05:00 [w21 j35828845_21] gen s996098 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:11:23-05:00 [f j35806027] s996096 a0 accepted (qa pass, variants v3b_nom 53s for 1 scenes)
2026-12-05T11:11:23-05:00 [f j35806027] qa gate on 1 scenes: s996095.a0
2026-12-05T11:11:49-05:00 [w22 j35829154_22] s997096 a0 generated in 418s
2026-12-05T11:11:49-05:00 [w22 j35829154_22] gen s997098 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:12:18-05:00 [f j35806027] s996095 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T11:12:18-05:00 [f j35806027] qa gate on 1 scenes: s997096.a0
2026-12-05T11:13:14-05:00 [f j35806027] s997096 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T11:14:45-05:00 [f j35806027] progress: accepted PLATE 191 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 191/270 (v1 95 v2 96); rejected 6; gen_failed 1; finalize_failed 0; 65.0 GB kept; claimed 198; accepted in last hour 27; sets done ['val', 'train'] | in flight 5
2026-12-05T11:14:46-05:00 [f j35806027] reconcile: 198 rows, 0 changed; plate accepted lists {'confirm': 191, 'val': 0, 'train': 0}
2026-12-05T11:17:56-05:00 [w19 j35827708_19] s997097 a0 generated in 477s
2026-12-05T11:17:57-05:00 [w19 j35827708_19] gen s996099 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T11:18:32-05:00 [f j35806027] qa gate on 1 scenes: s997097.a0
2026-12-05T11:19:30-05:00 [f j35806027] s997097 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T11:19:31-05:00 [w20 j35828529_20] s996044 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996044.a0.log)
2026-12-05T11:19:32-05:00 [w20 j35828529_20] gen s997099 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T11:19:57-05:00 [w22 j35829154_22] s997098 a0 generated in 488s
2026-12-05T11:19:57-05:00 [w22 j35829154_22] gen s996100 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:20:16-05:00 [f j35806027] qa gate on 1 scenes: s997098.a0
2026-12-05T11:21:11-05:00 [w21 j35828845_21] s996098 a0 generated in 594s
2026-12-05T11:21:11-05:00 [w21 j35828845_21] gen s997100 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:21:14-05:00 [f j35806027] s997098 a0 accepted (qa pass, variants v3b_nom 53s for 1 scenes)
2026-12-05T11:21:14-05:00 [f j35806027] qa gate on 1 scenes: s996098.a0
2026-12-05T11:21:29-05:00 [w24 j35830021_24] s996097 a0 generated in 831s
2026-12-05T11:21:29-05:00 [w24 j35830021_24] gen s996101 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:22:17-05:00 [f j35806027] s996098 a0 accepted (qa pass, variants v3b_nom 57s for 1 scenes)
2026-12-05T11:22:17-05:00 [f j35806027] qa gate on 1 scenes: s996097.a0
2026-12-05T11:23:14-05:00 [f j35806027] s996097 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T11:26:02-05:00 [w19 j35827708_19] s996099 a0 generated in 485s
2026-12-05T11:26:02-05:00 [w19 j35827708_19] gen s997101 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:26:15-05:00 [f j35806027] qa gate on 1 scenes: s996099.a0
2026-12-05T11:26:37-05:00 [w20 j35828529_20] s997099 a0 generated in 425s
2026-12-05T11:26:37-05:00 [w20 j35828529_20] gen s996102 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:27:11-05:00 [f j35806027] s996099 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T11:27:11-05:00 [f j35806027] qa gate on 1 scenes: s997099.a0
2026-12-05T11:28:00-05:00 [f j35806027] s997099 a0 accepted (qa pass, variants v3b_nom 44s for 1 scenes)
2026-12-05T11:30:04-05:00 [w22 j35829154_22] s996100 a0 generated in 607s
2026-12-05T11:30:04-05:00 [w22 j35829154_22] gen s997102 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:30:16-05:00 [f j35806027] qa gate on 1 scenes: s996100.a0
2026-12-05T11:31:19-05:00 [f j35806027] s996100 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T11:31:20-05:00 [f j35806027] progress: accepted PLATE 198 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 198/270 (v1 99 v2 99); rejected 6; gen_failed 1; finalize_failed 0; 67.3 GB kept; claimed 206; accepted in last hour 26; sets done ['val', 'train'] | in flight 6
2026-12-05T11:31:21-05:00 [f j35806027] reconcile: 205 rows, 0 changed; plate accepted lists {'confirm': 198, 'val': 0, 'train': 0}
2026-12-05T11:33:20-05:00 [w20 j35828529_20] s996102 a0 generated in 403s
2026-12-05T11:33:20-05:00 [w20 j35828529_20] gen s996103 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T11:33:25-05:00 [w19 j35827708_19] s997101 a0 generated in 443s
2026-12-05T11:33:25-05:00 [w19 j35827708_19] gen s997103 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T11:33:37-05:00 [f j35806027] qa gate on 2 scenes: s996102.a0 s997101.a0
2026-12-05T11:33:56-05:00 [w24 j35830021_24] s996101 a0 generated in 747s
2026-12-05T11:33:56-05:00 [w24 j35830021_24] gen s996104 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:34:41-05:00 [f j35806027] s996102 a0 accepted (qa pass, variants v3b_nom 50s for 2 scenes)
2026-12-05T11:34:42-05:00 [f j35806027] s997101 a0 accepted (qa pass, variants v3b_nom 50s for 2 scenes)
2026-12-05T11:34:43-05:00 [f j35806027] qa gate on 1 scenes: s996101.a0
2026-12-05T11:34:55-05:00 [w21 j35828845_21] s997100 a0 generated in 824s
2026-12-05T11:34:55-05:00 [w21 j35828845_21] gen s997104 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:35:47-05:00 [f j35806027] s996101 a0 accepted (qa pass, variants v3b_nom 55s for 1 scenes)
2026-12-05T11:35:47-05:00 [f j35806027] qa gate on 1 scenes: s997100.a0
2026-12-05T11:36:38-05:00 [w22 j35829154_22] s997102 a0 generated in 394s
2026-12-05T11:36:39-05:00 [w22 j35829154_22] gen s996105 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:36:49-05:00 [f j35806027] s997100 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T11:36:50-05:00 [f j35806027] qa gate on 1 scenes: s997102.a0
2026-12-05T11:37:56-05:00 [f j35806027] s997102 a0 accepted (qa pass, variants v3b_nom 57s for 1 scenes)
2026-12-05T11:40:05-05:00 [w20 j35828529_20] s996103 a0 generated in 405s
2026-12-05T11:40:05-05:00 [w20 j35828529_20] gen s997105 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:40:11-05:00 [f j35806027] qa gate on 1 scenes: s996103.a0
2026-12-05T11:40:12-05:00 [w19 j35827708_19] s997103 a0 generated in 407s
2026-12-05T11:40:12-05:00 [w19 j35827708_19] gen s996106 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:41:07-05:00 [f j35806027] s996103 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T11:41:08-05:00 [f j35806027] qa gate on 1 scenes: s997103.a0
2026-12-05T11:42:07-05:00 [f j35806027] s997103 a0 accepted (qa pass, variants v3b_nom 53s for 1 scenes)
2026-12-05T11:44:22-05:00 [w22 j35829154_22] s996105 a0 generated in 463s
2026-12-05T11:44:22-05:00 [w22 j35829154_22] gen s997106 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:44:24-05:00 [f j35806027] qa gate on 1 scenes: s996105.a0
2026-12-05T11:44:50-05:00 [w23 j35829881_23] s996001 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996001.a0.log)
2026-12-05T11:44:51-05:00 [w23 j35829881_23] gen s996001 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T11:45:26-05:00 [f j35806027] s996105 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T11:46:16-05:00 [w21 j35828845_21] s997104 a0 generated in 680s
2026-12-05T11:46:16-05:00 [w21 j35828845_21] gen s996107 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T11:46:56-05:00 [f j35806027] qa gate on 1 scenes: s997104.a0
2026-12-05T11:47:00-05:00 [w24 j35830021_24] s996104 a0 generated in 784s
2026-12-05T11:47:00-05:00 [w24 j35830021_24] gen s997107 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T11:47:27-05:00 [w20 j35828529_20] s997105 a0 generated in 442s
2026-12-05T11:47:27-05:00 [w20 j35828529_20] gen s996108 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:48:01-05:00 [f j35806027] s997104 a0 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T11:48:01-05:00 [f j35806027] qa gate on 2 scenes: s996104.a0 s997105.a0
2026-12-05T11:48:29-05:00 [w19 j35827708_19] s996106 a0 generated in 497s
2026-12-05T11:48:29-05:00 [w19 j35827708_19] gen s997108 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:49:19-05:00 [f j35806027] s996104 a0 accepted (qa pass, variants v3b_nom 54s for 2 scenes)
2026-12-05T11:49:21-05:00 [f j35806027] s997105 a0 accepted (qa pass, variants v3b_nom 54s for 2 scenes)
2026-12-05T11:49:22-05:00 [f j35806027] qa gate on 1 scenes: s996106.a0
2026-12-05T11:50:26-05:00 [f j35806027] s996106 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T11:50:27-05:00 [f j35806027] progress: accepted PLATE 210 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 210/270 (v1 105 v2 105); rejected 6; gen_failed 1; finalize_failed 0; 71.5 GB kept; claimed 218; accepted in last hour 28; sets done ['val', 'train'] | in flight 7
2026-12-05T11:50:28-05:00 [f j35806027] reconcile: 217 rows, 0 changed; plate accepted lists {'confirm': 210, 'val': 0, 'train': 0}
2026-12-05T11:51:39-05:00 [w22 j35829154_22] s997106 a0 generated in 437s
2026-12-05T11:51:39-05:00 [w22 j35829154_22] gen s996109 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:51:59-05:00 [f j35806027] qa gate on 1 scenes: s997106.a0
2026-12-05T11:52:58-05:00 [f j35806027] s997106 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T11:54:46-05:00 [w20 j35828529_20] s996108 a0 generated in 439s
2026-12-05T11:54:46-05:00 [w20 j35828529_20] gen s997109 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:55:14-05:00 [f j35806027] qa gate on 1 scenes: s996108.a0
2026-12-05T11:55:54-05:00 [w21 j35828845_21] s996107 a0 generated in 578s
2026-12-05T11:55:54-05:00 [w21 j35828845_21] gen s996110 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T11:56:16-05:00 [f j35806027] s996108 a0 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T11:56:16-05:00 [f j35806027] qa gate on 1 scenes: s996107.a0
2026-12-05T11:57:00-05:00 [w24 j35830021_24] s997107 a0 generated in 600s
2026-12-05T11:57:00-05:00 [w24 j35830021_24] gen s997110 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T11:57:10-05:00 [f j35806027] s996107 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T11:57:10-05:00 [f j35806027] qa gate on 1 scenes: s997107.a0
2026-12-05T11:58:06-05:00 [f j35806027] s997107 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T12:00:23-05:00 [w22 j35829154_22] s996109 a0 generated in 524s
2026-12-05T12:00:23-05:00 [w22 j35829154_22] gen s996111 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T12:01:08-05:00 [f j35806027] qa gate on 1 scenes: s996109.a0
2026-12-05T12:01:34-05:00 [w20 j35828529_20] s997109 a0 generated in 408s
2026-12-05T12:01:34-05:00 [w20 j35828529_20] gen s997111 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T12:02:07-05:00 [f j35806027] s996109 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T12:02:07-05:00 [f j35806027] qa gate on 1 scenes: s997109.a0
2026-12-05T12:02:50-05:00 [w19 j35827708_19] s997108 a0 generated in 861s
2026-12-05T12:02:51-05:00 [w19 j35827708_19] gen s996112 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T12:03:01-05:00 [f j35806027] s997109 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T12:03:02-05:00 [f j35806027] qa gate on 1 scenes: s997108.a0
2026-12-05T12:03:10-05:00 [f j35806027] s997108 a0 QA fail B1_item_item_depth,B1_item_item_overlap
2026-12-05T12:03:11-05:00 [f j35806027] s997108 queued for one retry with a new seed
2026-12-05T12:05:29-05:00 [f j35806027] progress: accepted PLATE 216 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 216/270 (v1 108 v2 108); rejected 7; gen_failed 1; finalize_failed 0; 73.6 GB kept; claimed 225; accepted in last hour 29; sets done ['val', 'train'] | in flight 8
2026-12-05T12:05:30-05:00 [f j35806027] reconcile: 224 rows, 0 changed; plate accepted lists {'confirm': 216, 'val': 0, 'train': 0}
2026-12-05T12:06:35-05:00 [w21 j35828845_21] s996110 a0 generated in 641s
2026-12-05T12:06:35-05:00 [w21 j35828845_21] gen s997108 a1 set confirm split test layout crowded seed 1998 recipe v2 (timeout 40m)
2026-12-05T12:07:00-05:00 [f j35806027] qa gate on 1 scenes: s996110.a0
2026-12-05T12:07:23-05:00 [w22 j35829154_22] s996111 a0 generated in 420s
2026-12-05T12:07:23-05:00 [w22 j35829154_22] gen s997112 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T12:08:10-05:00 [f j35806027] s996110 a0 accepted (qa pass, variants v3b_nom 56s for 1 scenes)
2026-12-05T12:08:10-05:00 [f j35806027] qa gate on 1 scenes: s996111.a0
2026-12-05T12:08:24-05:00 [w20 j35828529_20] s997111 a0 generated in 410s
2026-12-05T12:08:24-05:00 [w20 j35828529_20] gen s996113 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T12:09:04-05:00 [f j35806027] s996111 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T12:09:05-05:00 [f j35806027] qa gate on 1 scenes: s997111.a0
2026-12-05T12:09:21-05:00 [w24 j35830021_24] s997110 a0 generated in 741s
2026-12-05T12:09:21-05:00 [w24 j35830021_24] gen s997113 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T12:10:04-05:00 [f j35806027] s997111 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T12:10:04-05:00 [f j35806027] qa gate on 1 scenes: s997110.a0
2026-12-05T12:11:00-05:00 [f j35806027] s997110 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T12:15:30-05:00 [w20 j35828529_20] s996113 a0 generated in 426s
2026-12-05T12:15:30-05:00 [w20 j35828529_20] gen s996114 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T12:15:33-05:00 [f j35806027] qa gate on 1 scenes: s996113.a0
2026-12-05T12:16:21-05:00 [w22 j35829154_22] s997112 a0 generated in 538s
2026-12-05T12:16:21-05:00 [w22 j35829154_22] gen s997114 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T12:16:31-05:00 [f j35806027] s996113 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T12:16:31-05:00 [f j35806027] qa gate on 1 scenes: s997112.a0
2026-12-05T12:17:29-05:00 [f j35806027] s997112 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T12:18:52-05:00 [w25 j35833325_25] start on a1112u29n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T12:18:53-05:00 [w25 j35833325_25] scratch quota 15 %
2026-12-05T12:18:54-05:00 [w25 j35833325_25] reap stale claim s996001.a0 (job 35787898_23 gone)
2026-12-05T12:18:54-05:00 [w25 j35833325_25] reap stale claim s996001.a1 (job 35787898_23 gone)
2026-12-05T12:18:56-05:00 [w25 j35833325_25] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T12:18:56-05:00 [w25 j35833325_25] gen s996001 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T12:20:31-05:00 [f j35806027] progress: accepted PLATE 222 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 222/270 (v1 111 v2 111); rejected 7; gen_failed 1; finalize_failed 0; 75.6 GB kept; claimed 230; accepted in last hour 30; sets done ['val', 'train'] | in flight 6
2026-12-05T12:20:32-05:00 [f j35806027] reconcile: 230 rows, 0 changed; plate accepted lists {'confirm': 222, 'val': 0, 'train': 0}
2026-12-05T12:21:49-05:00 [w24 j35830021_24] s997113 a0 generated in 748s
2026-12-05T12:21:50-05:00 [w24 j35830021_24] gen s996115 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T12:22:03-05:00 [f j35806027] qa gate on 1 scenes: s997113.a0
2026-12-05T12:22:12-05:00 [w20 j35828529_20] s996114 a0 generated in 402s
2026-12-05T12:22:12-05:00 [w20 j35828529_20] gen s997115 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T12:23:22-05:00 [f j35806027] s997113 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T12:23:23-05:00 [f j35806027] qa gate on 1 scenes: s996114.a0
2026-12-05T12:24:05-05:00 [w22 j35829154_22] s997114 a0 generated in 464s
2026-12-05T12:24:05-05:00 [w22 j35829154_22] gen s996116 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T12:24:15-05:00 [f j35806027] s996114 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T12:24:15-05:00 [f j35806027] qa gate on 1 scenes: s997114.a0
2026-12-05T12:25:11-05:00 [f j35806027] s997114 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T12:28:04-05:00 [w21 j35828845_21] s997108 a1 generated in 1289s
2026-12-05T12:28:04-05:00 [w21 j35828845_21] gen s997116 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T12:28:13-05:00 [f j35806027] qa gate on 1 scenes: s997108.a1
2026-12-05T12:28:38-05:00 [w20 j35828529_20] s997115 a0 generated in 386s
2026-12-05T12:28:38-05:00 [w20 j35828529_20] gen s996117 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T12:29:11-05:00 [f j35806027] s997108 a1 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T12:29:11-05:00 [f j35806027] qa gate on 1 scenes: s997115.a0
2026-12-05T12:30:03-05:00 [f j35806027] s997115 a0 accepted (qa pass, variants v3b_nom 45s for 1 scenes)
2026-12-05T12:30:21-05:00 [w19 j35827708_19] s996112 a0 generated in 1650s
2026-12-05T12:30:21-05:00 [w19 j35827708_19] gen s997117 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T12:30:48-05:00 [f j35806027] qa gate on 1 scenes: s996112.a0
2026-12-05T12:31:43-05:00 [f j35806027] s996112 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T12:31:57-05:00 [w24 j35830021_24] s996115 a0 generated in 607s
2026-12-05T12:31:57-05:00 [w24 j35830021_24] gen s996118 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T12:32:28-05:00 [f j35806027] qa gate on 1 scenes: s996115.a0
2026-12-05T12:33:22-05:00 [f j35806027] s996115 a0 accepted (qa pass, variants v3b_nom 46s for 1 scenes)
2026-12-05T12:35:14-05:00 [w22 j35829154_22] s996116 a0 generated in 669s
2026-12-05T12:35:14-05:00 [w22 j35829154_22] gen s997118 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T12:35:39-05:00 [f j35806027] qa gate on 1 scenes: s996116.a0
2026-12-05T12:35:45-05:00 [w20 j35828529_20] s996117 a0 generated in 427s
2026-12-05T12:35:45-05:00 [w20 j35828529_20] gen s996119 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T12:35:47-05:00 [f j35806027] s996116 a0 QA fail C4_stability
2026-12-05T12:35:48-05:00 [f j35806027] s996116 queued for one retry with a new seed
2026-12-05T12:35:48-05:00 [f j35806027] qa gate on 1 scenes: s996117.a0
2026-12-05T12:36:46-05:00 [f j35806027] s996117 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T12:36:48-05:00 [f j35806027] progress: accepted PLATE 230 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 230/270 (v1 115 v2 115); rejected 8; gen_failed 1; finalize_failed 0; 78.3 GB kept; claimed 239; accepted in last hour 29; sets done ['val', 'train'] | in flight 7
2026-12-05T12:36:49-05:00 [f j35806027] reconcile: 239 rows, 0 changed; plate accepted lists {'confirm': 230, 'val': 0, 'train': 0}
2026-12-05T12:38:08-05:00 [w19 j35827708_19] s997117 a0 generated in 467s
2026-12-05T12:38:08-05:00 [w19 j35827708_19] gen s996116 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T12:38:20-05:00 [f j35806027] qa gate on 1 scenes: s997117.a0
2026-12-05T12:39:25-05:00 [f j35806027] s997117 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T12:42:05-05:00 [w24 j35830021_24] s996118 a0 generated in 608s
2026-12-05T12:42:05-05:00 [w24 j35830021_24] gen s997119 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T12:42:27-05:00 [f j35806027] qa gate on 1 scenes: s996118.a0
2026-12-05T12:43:23-05:00 [f j35806027] s996118 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T12:43:29-05:00 [w22 j35829154_22] s997118 a0 generated in 495s
2026-12-05T12:43:30-05:00 [w22 j35829154_22] gen s996120 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T12:44:01-05:00 [w21 j35828845_21] s997116 a0 generated in 957s
2026-12-05T12:44:01-05:00 [w21 j35828845_21] gen s997120 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T12:44:08-05:00 [f j35806027] qa gate on 2 scenes: s997116.a0 s997118.a0
2026-12-05T12:45:18-05:00 [f j35806027] s997116 a0 accepted (qa pass, variants v3b_nom 49s for 2 scenes)
2026-12-05T12:45:19-05:00 [f j35806027] s997118 a0 accepted (qa pass, variants v3b_nom 49s for 2 scenes)
2026-12-05T12:47:12-05:00 [w20 j35828529_20] s996119 a0 generated in 687s
2026-12-05T12:47:12-05:00 [w20 j35828529_20] gen s996121 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T12:47:36-05:00 [f j35806027] qa gate on 1 scenes: s996119.a0
2026-12-05T12:48:34-05:00 [f j35806027] s996119 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T12:49:56-05:00 [w19 j35827708_19] s996116 a1 generated in 708s
2026-12-05T12:49:56-05:00 [w19 j35827708_19] gen s997121 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 31m)
2026-12-05T12:50:05-05:00 [f j35806027] qa gate on 1 scenes: s996116.a1
2026-12-05T12:51:05-05:00 [f j35806027] s996116 a1 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T12:51:51-05:00 [f j35806027] progress: accepted PLATE 236 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 236/270 (v1 118 v2 118); rejected 8; gen_failed 1; finalize_failed 0; 80.3 GB kept; claimed 244; accepted in last hour 26; sets done ['val', 'train'] | in flight 6
2026-12-05T12:51:52-05:00 [f j35806027] reconcile: 245 rows, 0 changed; plate accepted lists {'confirm': 236, 'val': 0, 'train': 0}
2026-12-05T12:54:02-05:00 [w22 j35829154_22] s996120 a0 generated in 632s
2026-12-05T12:54:02-05:00 [w22 j35829154_22] gen s996122 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T12:54:07-05:00 [f j35806027] qa gate on 1 scenes: s996120.a0
2026-12-05T12:54:31-05:00 [w20 j35828529_20] s996121 a0 generated in 439s
2026-12-05T12:54:31-05:00 [w20 j35828529_20] gen s997122 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T12:55:09-05:00 [f j35806027] s996120 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T12:55:09-05:00 [f j35806027] qa gate on 1 scenes: s996121.a0
2026-12-05T12:55:48-05:00 [w24 j35830021_24] s997119 a0 generated in 823s
2026-12-05T12:55:48-05:00 [w24 j35830021_24] gen s996123 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T12:56:09-05:00 [f j35806027] s996121 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T12:56:09-05:00 [f j35806027] qa gate on 1 scenes: s997119.a0
2026-12-05T12:57:12-05:00 [f j35806027] s997119 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T12:58:08-05:00 [w21 j35828845_21] s997120 a0 generated in 847s
2026-12-05T12:58:08-05:00 [w21 j35828845_21] gen s997123 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T12:58:43-05:00 [f j35806027] qa gate on 1 scenes: s997120.a0
2026-12-05T12:58:56-05:00 [w25 j35833325_25] s996001 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996001.a0.log)
2026-12-05T12:58:56-05:00 [w25 j35833325_25] gen s996001 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T12:59:46-05:00 [f j35806027] s997120 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T13:01:14-05:00 [w22 j35829154_22] s996122 a0 generated in 432s
2026-12-05T13:01:14-05:00 [w22 j35829154_22] gen s996124 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T13:01:16-05:00 [f j35806027] qa gate on 1 scenes: s996122.a0
2026-12-05T13:01:23-05:00 [w20 j35828529_20] s997122 a0 generated in 412s
2026-12-05T13:01:23-05:00 [w20 j35828529_20] gen s997124 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 37m)
2026-12-05T13:01:54-05:00 [w19 j35827708_19] s997121 a0 generated in 718s
2026-12-05T13:01:54-05:00 [w19 j35827708_19] time budget used (1116s left)
2026-12-05T13:01:54-05:00 [w19 j35827708_19] exit rc=0 made=15
2026-12-05T13:02:14-05:00 [f j35806027] s996122 a0 accepted (qa pass, variants v3b_nom 47s for 1 scenes)
2026-12-05T13:02:14-05:00 [f j35806027] qa gate on 2 scenes: s997121.a0 s997122.a0
2026-12-05T13:02:59-05:00 [w26 j35835554_26] start on a1112u17n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T13:03:00-05:00 [w26 j35835554_26] scratch quota 15 %
2026-12-05T13:03:01-05:00 [w26 j35835554_26] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T13:03:01-05:00 [w26 j35835554_26] gen s996125 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T13:03:26-05:00 [f j35806027] s997121 a0 accepted (qa pass, variants v3b_nom 51s for 2 scenes)
2026-12-05T13:03:27-05:00 [f j35806027] s997122 a0 accepted (qa pass, variants v3b_nom 51s for 2 scenes)
2026-12-05T13:06:28-05:00 [w24 j35830021_24] s996123 a0 generated in 640s
2026-12-05T13:06:28-05:00 [w24 j35830021_24] gen s997125 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T13:06:30-05:00 [f j35806027] qa gate on 1 scenes: s996123.a0
2026-12-05T13:07:29-05:00 [f j35806027] s996123 a0 accepted (qa pass, variants v3b_nom 50s for 1 scenes)
2026-12-05T13:07:30-05:00 [f j35806027] progress: accepted PLATE 244 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 244/270 (v1 122 v2 122); rejected 8; gen_failed 1; finalize_failed 0; 83.0 GB kept; claimed 252; accepted in last hour 28; sets done ['val', 'train'] | in flight 7
2026-12-05T13:07:31-05:00 [f j35806027] reconcile: 253 rows, 0 changed; plate accepted lists {'confirm': 244, 'val': 0, 'train': 0}
2026-12-05T13:08:51-05:00 [w22 j35829154_22] s996124 a0 generated in 457s
2026-12-05T13:08:51-05:00 [w22 j35829154_22] gen s996126 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T13:09:02-05:00 [f j35806027] qa gate on 1 scenes: s996124.a0
2026-12-05T13:09:43-05:00 [w21 j35828845_21] s997123 a0 generated in 695s
2026-12-05T13:09:43-05:00 [w21 j35828845_21] gen s997126 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 34m)
2026-12-05T13:10:03-05:00 [f j35806027] s996124 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T13:10:03-05:00 [f j35806027] qa gate on 1 scenes: s997123.a0
2026-12-05T13:11:03-05:00 [w26 j35835554_26] s996125 a0 generated in 482s
2026-12-05T13:11:03-05:00 [w26 j35835554_26] gen s996127 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T13:11:05-05:00 [f j35806027] s997123 a0 accepted (qa pass, variants v3b_nom 52s for 1 scenes)
2026-12-05T13:11:05-05:00 [f j35806027] qa gate on 1 scenes: s996125.a0
2026-12-05T13:11:39-05:00 [w20 j35828529_20] s997124 a0 generated in 616s
2026-12-05T13:11:39-05:00 [w20 j35828529_20] gen s997127 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 26m)
2026-12-05T13:12:05-05:00 [f j35806027] s996125 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T13:12:05-05:00 [f j35806027] qa gate on 1 scenes: s997124.a0
2026-12-05T13:13:06-05:00 [f j35806027] s997124 a0 accepted (qa pass, variants v3b_nom 51s for 1 scenes)
2026-12-05T13:15:21-05:00 [f j35806027] wall time used; successor continues
2026-12-05T13:15:21-05:00 [f j35806027] exit rc=0
2026-12-05T13:15:25-05:00 [f j35824300] start code 8146aa8e variants v3b_nom
2026-12-05T13:15:25-05:00 [f j35824300] successor 35836323 submitted
2026-12-05T13:15:28-05:00 [f j35824300] reconcile: 257 rows, 0 changed; plate accepted lists {'confirm': 248, 'val': 0, 'train': 0}
2026-12-05T13:15:29-05:00 [f j35824300] progress: accepted PLATE 248 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 248/270 (v1 124 v2 124); rejected 8; gen_failed 1; finalize_failed 0; 84.3 GB kept; claimed 256; accepted in last hour 28; sets done ['val', 'train'] | in flight 7
2026-12-05T13:15:30-05:00 [f j35824300] reconcile: 257 rows, 0 changed; plate accepted lists {'confirm': 248, 'val': 0, 'train': 0}
2026-12-05T13:17:12-05:00 [w24 j35830021_24] s997125 a0 generated in 644s
2026-12-05T13:17:12-05:00 [w24 j35830021_24] gen s996128 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T13:17:21-05:00 [w22 j35829154_22] s996126 a0 generated in 510s
2026-12-05T13:17:21-05:00 [w22 j35829154_22] gen s997128 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 32m)
2026-12-05T13:17:46-05:00 [f j35824300] qa gate on 2 scenes: s996126.a0 s997125.a0
2026-12-05T13:18:12-05:00 [w20 j35828529_20] s997127 a0 generated in 393s
2026-12-05T13:18:12-05:00 [w20 j35828529_20] time budget used (1157s left)
2026-12-05T13:18:12-05:00 [w20 j35828529_20] exit rc=0 made=16
2026-12-05T13:18:31-05:00 [w26 j35835554_26] s996127 a0 generated in 448s
2026-12-05T13:18:31-05:00 [w26 j35835554_26] gen s996129 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T13:18:48-05:00 [f j35824300] s996126 a0 accepted (qa pass, variants v3b_nom 45s for 2 scenes)
2026-12-05T13:18:50-05:00 [f j35824300] s997125 a0 accepted (qa pass, variants v3b_nom 45s for 2 scenes)
2026-12-05T13:18:50-05:00 [f j35824300] qa gate on 2 scenes: s996127.a0 s997127.a0
2026-12-05T13:18:59-05:00 [w27 j35836549_27] start on a1127u27n01.mghpcc.ycrc.yale.edu (gpu_h100) code 8146aa8e wall 180m
2026-12-05T13:19:00-05:00 [w27 j35836549_27] scratch quota 15 %
2026-12-05T13:19:01-05:00 [w27 j35836549_27] reap stale claim s996044.a0 (job 35787898_20 gone)
2026-12-05T13:19:04-05:00 [w27 j35836549_27] gpu NVIDIA H100 80GB HBM3
2026-12-05T13:19:04-05:00 [w27 j35836549_27] gen s996044 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T13:19:49-05:00 [f j35824300] s996127 a0 accepted (qa pass, variants v3b_nom 44s for 2 scenes)
2026-12-05T13:19:50-05:00 [f j35824300] s997127 a0 accepted (qa pass, variants v3b_nom 44s for 2 scenes)
2026-12-05T13:21:35-05:00 [w21 j35828845_21] s997126 a0 generated in 712s
2026-12-05T13:21:35-05:00 [w21 j35828845_21] time budget used (1291s left)
2026-12-05T13:21:35-05:00 [w21 j35828845_21] exit rc=0 made=12
2026-12-05T13:22:06-05:00 [f j35824300] qa gate on 1 scenes: s997126.a0
2026-12-05T13:22:07-05:00 [w28 j35836819_28] start on a1112u29n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T13:22:07-05:00 [w28 j35836819_28] scratch quota 15 %
2026-12-05T13:22:09-05:00 [w28 j35836819_28] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T13:22:09-05:00 [w28 j35836819_28] gen s997129 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T13:23:01-05:00 [f j35824300] s997126 a0 accepted (qa pass, variants v3b_nom 42s for 1 scenes)
2026-12-05T13:25:05-05:00 [w22 j35829154_22] s997128 a0 generated in 464s
2026-12-05T13:25:05-05:00 [w22 j35829154_22] gen s996130 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 24m)
2026-12-05T13:25:17-05:00 [f j35824300] qa gate on 1 scenes: s997128.a0
2026-12-05T13:25:48-05:00 [w26 j35835554_26] s996129 a0 generated in 437s
2026-12-05T13:25:48-05:00 [w26 j35835554_26] gen s997130 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T13:26:12-05:00 [f j35824300] s997128 a0 accepted (qa pass, variants v3b_nom 43s for 1 scenes)
2026-12-05T13:26:12-05:00 [f j35824300] qa gate on 1 scenes: s996129.a0
2026-12-05T13:27:02-05:00 [f j35824300] s996129 a0 accepted (qa pass, variants v3b_nom 42s for 1 scenes)
2026-12-05T13:30:12-05:00 [w24 j35830021_24] s996128 a0 generated in 780s
2026-12-05T13:30:12-05:00 [w24 j35830021_24] gen s996131 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 36m)
2026-12-05T13:30:47-05:00 [f j35824300] qa gate on 1 scenes: s996128.a0
2026-12-05T13:31:22-05:00 [w29 j35787898_29] start on a1112u05n01.mghpcc.ycrc.yale.edu (gpu_rtx6000) code 8146aa8e wall 180m
2026-12-05T13:31:23-05:00 [w29 j35787898_29] scratch quota 15 %
2026-12-05T13:31:23-05:00 [w29 j35787898_29] reap stale claim s996001.a0 (job 35787898_25 gone)
2026-12-05T13:31:23-05:00 [w29 j35787898_29] reap stale claim s996001.a1 (job 35787898_25 gone)
2026-12-05T13:31:25-05:00 [w29 j35787898_29] gpu NVIDIA RTX PRO 6000 Blackwell Server Edition
2026-12-05T13:31:25-05:00 [w29 j35787898_29] gen s996001 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T13:31:41-05:00 [f j35824300] s996128 a0 accepted (qa pass, variants v3b_nom 43s for 1 scenes)
2026-12-05T13:31:43-05:00 [f j35824300] progress: accepted PLATE 256 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 256/270 (v1 128 v2 128); rejected 8; gen_failed 1; finalize_failed 0; 87.2 GB kept; claimed 263; accepted in last hour 28; sets done ['val', 'train'] | in flight 5
2026-12-05T13:31:44-05:00 [f j35824300] reconcile: 265 rows, 0 changed; plate accepted lists {'confirm': 256, 'val': 0, 'train': 0}
2026-12-05T13:32:19-05:00 [w22 j35829154_22] s996130 a0 generated in 434s
2026-12-05T13:32:19-05:00 [w22 j35829154_22] time budget used (983s left)
2026-12-05T13:32:19-05:00 [w22 j35829154_22] exit rc=0 made=20
2026-12-05T13:32:29-05:00 [f j35824300] qa gate on 1 scenes: s996130.a0
2026-12-05T13:32:37-05:00 [f j35824300] s996130 a0 QA fail C4_stability
2026-12-05T13:32:38-05:00 [f j35824300] s996130 queued for one retry with a new seed
2026-12-05T13:32:45-05:00 [w26 j35835554_26] s997130 a0 generated in 417s
2026-12-05T13:32:45-05:00 [w26 j35835554_26] gen s996130 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T13:33:23-05:00 [f j35824300] qa gate on 1 scenes: s997130.a0
2026-12-05T13:34:15-05:00 [f j35824300] s997130 a0 accepted (qa pass, variants v3b_nom 43s for 1 scenes)
2026-12-05T13:37:18-05:00 [w28 j35836819_28] s997129 a0 generated in 909s
2026-12-05T13:37:18-05:00 [w28 j35836819_28] gen s997131 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T13:37:20-05:00 [f j35824300] qa gate on 1 scenes: s997129.a0
2026-12-05T13:38:10-05:00 [f j35824300] s997129 a0 accepted (qa pass, variants v3b_nom 42s for 1 scenes)
2026-12-05T13:39:57-05:00 [w26 j35835554_26] s996130 a1 generated in 432s
2026-12-05T13:39:57-05:00 [w26 j35835554_26] gen s996132 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T13:40:26-05:00 [f j35824300] qa gate on 1 scenes: s996130.a1
2026-12-05T13:41:07-05:00 [w24 j35830021_24] s996131 a0 generated in 655s
2026-12-05T13:41:08-05:00 [w24 j35830021_24] gen s997132 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 25m)
2026-12-05T13:41:16-05:00 [f j35824300] s996130 a1 accepted (qa pass, variants v3b_nom 42s for 1 scenes)
2026-12-05T13:41:17-05:00 [f j35824300] qa gate on 1 scenes: s996131.a0
2026-12-05T13:42:11-05:00 [f j35824300] s996131 a0 accepted (qa pass, variants v3b_nom 45s for 1 scenes)
2026-12-05T13:44:08-05:00 [w28 j35836819_28] s997131 a0 generated in 410s
2026-12-05T13:44:08-05:00 [w28 j35836819_28] gen s996133 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T13:44:28-05:00 [f j35824300] qa gate on 1 scenes: s997131.a0
2026-12-05T13:45:18-05:00 [f j35824300] s997131 a0 accepted (qa pass, variants v3b_nom 41s for 1 scenes)
2026-12-05T13:46:49-05:00 [f j35824300] progress: accepted PLATE 261 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 261/270 (v1 130 v2 131); rejected 9; gen_failed 1; finalize_failed 0; 89.0 GB kept; claimed 267; accepted in last hour 27; sets done ['val', 'train'] | in flight 4
2026-12-05T13:46:50-05:00 [f j35824300] reconcile: 271 rows, 0 changed; plate accepted lists {'confirm': 261, 'val': 0, 'train': 0}
2026-12-05T13:50:52-05:00 [w26 j35835554_26] s996132 a0 generated in 655s
2026-12-05T13:50:53-05:00 [w26 j35835554_26] gen s997133 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T13:51:20-05:00 [w28 j35836819_28] s996133 a0 generated in 432s
2026-12-05T13:51:20-05:00 [w28 j35836819_28] gen s996134 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T13:51:21-05:00 [f j35824300] qa gate on 2 scenes: s996132.a0 s996133.a0
2026-12-05T13:52:18-05:00 [f j35824300] s996132 a0 accepted (qa pass, variants v3b_nom 43s for 2 scenes)
2026-12-05T13:52:19-05:00 [f j35824300] s996133 a0 accepted (qa pass, variants v3b_nom 43s for 2 scenes)
2026-12-05T13:58:35-05:00 [w26 j35835554_26] s997133 a0 generated in 462s
2026-12-05T13:58:35-05:00 [w26 j35835554_26] gen s997134 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T13:58:43-05:00 [w28 j35836819_28] s996134 a0 generated in 443s
2026-12-05T13:58:43-05:00 [w28 j35836819_28] gen s996135 a0 set confirm split test layout sparse seed 997 recipe v1 (timeout 40m)
2026-12-05T13:59:04-05:00 [w27 j35836549_27] s996044 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996044.a0.log)
2026-12-05T13:59:04-05:00 [w27 j35836549_27] gen s997135 a0 set confirm split test layout sparse seed 998 recipe v2 (timeout 40m)
2026-12-05T13:59:07-05:00 [f j35824300] qa gate on 2 scenes: s996134.a0 s997133.a0
2026-12-05T14:00:20-05:00 [f j35824300] s996134 a0 accepted (qa pass, variants v3b_nom 49s for 2 scenes)
2026-12-05T14:00:21-05:00 [f j35824300] s997133 a0 accepted (qa pass, variants v3b_nom 49s for 2 scenes)
2026-12-05T14:01:52-05:00 [f j35824300] progress: accepted PLATE 265 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 265/270 (v1 133 v2 132); rejected 9; gen_failed 1; finalize_failed 0; 90.4 GB kept; claimed 272; accepted in last hour 25; sets done ['val', 'train'] | in flight 5
2026-12-05T14:01:53-05:00 [f j35824300] reconcile: 275 rows, 0 changed; plate accepted lists {'confirm': 265, 'val': 0, 'train': 0}
2026-12-05T14:03:28-05:00 [w24 j35830021_24] s997132 a0 generated in 1340s
2026-12-05T14:03:28-05:00 [w24 j35830021_24] time budget used (127s left)
2026-12-05T14:03:28-05:00 [w24 j35830021_24] exit rc=0 made=14
2026-12-05T14:04:09-05:00 [f j35824300] qa gate on 1 scenes: s997132.a0
2026-12-05T14:05:01-05:00 [f j35824300] s997132 a0 accepted (qa pass, variants v3b_nom 41s for 1 scenes)
2026-12-05T14:05:59-05:00 [w28 j35836819_28] s996135 a0 generated in 436s
2026-12-05T14:05:59-05:00 [w28 j35836819_28] gen s996136 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T14:06:29-05:00 [w26 j35835554_26] s997134 a0 generated in 474s
2026-12-05T14:06:29-05:00 [w26 j35835554_26] gen s997136 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T14:06:33-05:00 [f j35824300] qa gate on 2 scenes: s996135.a0 s997134.a0
2026-12-05T14:07:42-05:00 [f j35824300] s996135 a0 accepted (qa pass, variants v3b_nom 48s for 2 scenes)
2026-12-05T14:07:43-05:00 [f j35824300] s997134 a0 accepted (qa pass, variants v3b_nom 48s for 2 scenes)
2026-12-05T14:08:50-05:00 [w27 j35836549_27] s997135 a0 generated in 586s
2026-12-05T14:08:50-05:00 [w27 j35836549_27] gen s996137 a0 set confirm split test layout crowded seed 997 recipe v1 (timeout 40m)
2026-12-05T14:09:15-05:00 [f j35824300] qa gate on 1 scenes: s997135.a0
2026-12-05T14:10:10-05:00 [f j35824300] s997135 a0 accepted (qa pass, variants v3b_nom 48s for 1 scenes)
2026-12-05T14:11:25-05:00 [w29 j35787898_29] s996001 a0 FAILED rc=124 after 2400s (log /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/gen_s996001.a0.log)
2026-12-05T14:11:25-05:00 [w29 j35787898_29] gen s996001 a1 set confirm split test layout crowded seed 1997 recipe v1 (timeout 40m)
2026-12-05T14:16:13-05:00 [w28 j35836819_28] s996136 a0 generated in 614s
2026-12-05T14:16:13-05:00 [w28 j35836819_28] gen s997137 a0 set confirm split test layout crowded seed 998 recipe v2 (timeout 40m)
2026-12-05T14:16:57-05:00 [f j35824300] qa gate on 1 scenes: s996136.a0
2026-12-05T14:17:49-05:00 [f j35824300] s996136 a0 accepted (qa pass, variants v3b_nom 43s for 1 scenes)
2026-12-05T14:17:50-05:00 [f j35824300] stop condition: all targets reached; draining
2026-12-05T14:17:51-05:00 [f j35824300] progress: accepted PLATE 270 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 270/270 (v1 135 v2 135); rejected 9; gen_failed 1; finalize_failed 0; 92.1 GB kept; claimed 276; accepted in last hour 22; sets done ['confirm', 'val', 'train'] | in flight 5
2026-12-05T14:17:52-05:00 [f j35824300] reconcile: 280 rows, 0 changed; plate accepted lists {'confirm': 270, 'val': 0, 'train': 0}
2026-12-05T14:19:35-05:00 [w27 j35836549_27] s996137 a0 generated in 645s
2026-12-05T14:19:35-05:00 [w27 j35836549_27] stop: all targets reached
2026-12-05T14:19:35-05:00 [w27 j35836549_27] exit rc=0 made=2
2026-12-05T14:20:08-05:00 [f j35824300] qa gate on 1 scenes: s996137.a0
2026-12-05T14:20:59-05:00 [f j35824300] s996137 a0 accepted (qa pass, variants v3b_nom 43s for 1 scenes)
2026-12-05T14:24:52-05:00 [w28 j35836819_28] s997137 a0 generated in 519s
2026-12-05T14:24:52-05:00 [w28 j35836819_28] stop: all targets reached
2026-12-05T14:24:52-05:00 [w28 j35836819_28] exit rc=0 made=7
2026-12-05T14:25:32-05:00 [f j35824300] qa gate on 1 scenes: s997137.a0
2026-12-05T14:26:28-05:00 [f j35824300] s997137 a0 accepted (qa pass, variants v3b_nom 44s for 1 scenes)
2026-12-05T14:29:23-05:00 [w26 j35835554_26] s997136 a0 generated in 1374s
2026-12-05T14:29:23-05:00 [w26 j35835554_26] stop: all targets reached
2026-12-05T14:29:23-05:00 [w26 j35835554_26] exit rc=0 made=9
2026-12-05T14:29:31-05:00 [f j35824300] qa gate on 1 scenes: s997136.a0
2026-12-05T14:30:30-05:00 [f j35824300] s997136 a0 accepted (qa pass, variants v3b_nom 49s for 1 scenes)
2026-12-05T14:33:34-05:00 [f j35824300] progress: accepted PLATE 273 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 273/270 (v1 136 v2 137); rejected 9; gen_failed 1; finalize_failed 0; 93.0 GB kept; claimed 276; accepted in last hour 17; sets done ['confirm', 'val', 'train'] | in flight 2
2026-12-05T14:33:36-05:00 [f j35824300] reconcile: 283 rows, 0 changed; plate accepted lists {'confirm': 273, 'val': 0, 'train': 0}
2026-12-05T14:48:49-05:00 [f j35824300] progress: accepted PLATE 273 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 273/270 (v1 136 v2 137); rejected 9; gen_failed 1; finalize_failed 0; 93.0 GB kept; claimed 276; accepted in last hour 12; sets done ['confirm', 'val', 'train'] | in flight 2
2026-12-05T14:48:50-05:00 [f j35824300] reconcile: 283 rows, 0 changed; plate accepted lists {'confirm': 273, 'val': 0, 'train': 0}
2026-12-05T14:57:57-05:00 [f j35824300] FINAL: accepted PLATE 273 (targets count plate scenes only; bowl accepted, not counted: 0): confirm 273/270 (v1 136 v2 137); rejected 9; gen_failed 1; finalize_failed 0; 93.0 GB kept; claimed 276; accepted in last hour 10; sets done ['confirm', 'val', 'train']
2026-12-05T14:57:58-05:00 [f j35824300] chain ended (successor 35836323 cancelled, array cancelled)
2026-12-05T14:57:58-05:00 [f j35824300] exit rc=0
