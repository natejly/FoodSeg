2026-12-03T09:31:29-06:00 resumed: refit 20/25 done (refit_out/refit), ident runs 0/25; relaunching chain (refit resumes, then ident)
2026-12-03T09:39:42-06:00 ident reproduces B exactly (15.0 [11.0,22.9]); score_ident/; starting grids e_dn, a_icp, b_pg
2026-12-03T10:07:34-06:00 grids e_dn a_icp b_pg done
2026-12-03T10:08:07-06:00 e_dn grid selected (tsdf); b_pg grid done (angle30 chosen, 21/25 refused); a_icp grid shards died at 9/25, resuming
2026-12-03T10:35:51-06:00 grid a_icp done
2026-12-03T10:36:20-06:00 a_icp grid selected (passes2 frac0.3, all configs ~ R0 error); committed grids; starting volume runs a_icp e_dn b_pg a_icp_E (queue1.sh)
2026-12-03T10:42:20-06:00 vol run a_icp done
2026-12-03T10:42:36-06:00 a_icp scored: 14.4 [10.1,21.6] d vs B -0.7 [-4.8,1.1] (score_a_icp/)
2026-12-03T10:43:36-06:00 vol run e_dn done
2026-12-03T10:45:00-06:00 vol run b_pg done
2026-12-03T10:55:01-06:00 vol run a_icp_E done
2026-12-03T10:55:39-06:00 scored e_dn 13.2, b_pg 13.2, a_icp_E 18.9; e_bias+c_col grids running (queue2.sh)
2026-12-03T11:53:24-06:00 grid e_bias done
2026-12-03T11:53:43-06:00 grid c_col done
2026-12-03T11:53:57-06:00 e_bias, c_col selected
2026-12-03T12:11:09-06:00 vol run e_bias done
2026-12-03T12:11:32-06:00 vol run c_col done
2026-12-03T12:12:05-06:00 e_bias scored 13.4 [8.9,19.1] d -1.6 [-7.5,0.2]; c_col crashed (read-only array bug, fixed), rerun queued in queue5 after grav; f1 f2 f4 running (queue3), then grav refit+ident/g_level (queue4)
2026-12-03T12:12:46-06:00 vol run f1 done
2026-12-03T12:13:54-06:00 vol run f2 done
2026-12-03T12:28:44-06:00 vol run f4 done
2026-12-03T12:29:45-06:00 scored f1 13.2, f2 15.7, f4 13.8; queue6 (f3, grav e_dn b_pg, rot0.5 ident b_pg e_dn f1) waiting on c_col rerun
2026-12-03T12:34:00-06:00 refit on gravity-anchored scans done
2026-12-03T12:42:49-06:00 vol run ident_grav done
2026-12-03T12:45:49-06:00 vol run g_level_grav done
2026-12-03T12:46:42-06:00 grav: B_grav 13.6 [8.9,18.3] (d vs B -1.4 [-8.4,1.7], gap closed by anchoring alone 0.35 of B->P), g_level_grav 15.6 [9.0,19.7]; score_grav/
2026-12-03T13:29:55-06:00 grid c_col (rerun) done
2026-12-03T13:58:58-06:00 vol run c_col (rerun) done
f3 pose arm (13.199078923475948, 15.9, 'b_pg')
2026-12-03T13:59:13-06:00 f3 pose arm picked (see line above)
2026-12-03T14:20:59-06:00 vol run f3 done
2026-12-03T14:22:52-06:00 vol run e_dn_grav done
2026-12-03T14:25:00-06:00 vol run b_pg_grav done
2026-12-03T14:25:21-06:00 DEV report of all arms: results/posefix/step3c/report_dev.md. Selection rule: lowest medians f1 13.15, b_pg 13.20, e_dn 13.22, e_bias 13.42 (tie set within 0.5); lowest runtime -> e_dn (14.9 s). FROZEN best arm for TEST: e_dn (tsdf). Waiting for queue6 (rot0.5) then TEST
2026-12-03T14:32:26-06:00 refit on rot0.5 scans done
2026-12-03T14:39:47-06:00 vol run ident_rot0.5 done
2026-12-03T14:42:04-06:00 vol run b_pg_rot0.5 done
2026-12-03T14:44:07-06:00 vol run e_dn_rot0.5 done
2026-12-03T14:53:20-06:00 vol run f1_rot0.5 done
2026-12-03T15:01:30-06:00 rot0.5 scored (results/posefix/step3c/report_rot05_*.md): halved B 13.4; b_pg -0.3 [-2.5,3.4], e_dn +0.6 [-3.1,3.0], f1 +1.4 [-2.8,4.3] vs halved B; TEST runs in progress; v3b step 2 on cluster in progress
2026-12-03T15:09:09-06:00 TEST refit (R0) done
2026-12-03T15:23:26-06:00 TEST vol run ident done
2026-12-03T15:25:47-06:00 TEST vol run e_dn done
2026-12-03T15:26:25-06:00 TEST (29 scenes, once): e_dn 11.1 [7.2,16.1] vs B 11.3 [7.0,15.8]; delta -0.2 [-3.3,4.6]
2026-12-03T16:12:14-06:00 ALL DONE: section 7/8 written and committed (1f80b82b + follow-ups); results/posefix/step3c/
