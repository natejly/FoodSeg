# samprompt2 checks

dish checks: {"dev_counts": {"plate": 21, "bowl": 19}, "test_counts": {"plate": 15, "bowl": 14}, "dev_matches_LOW_RING_list": true, "dev_parity_rule_mismatches": [], "test_parity_rule_mismatches": [], "plan_json_mismatches": [], "plan_json_covers": 42}

report.md reproduction (all scenes, committed branch files): 307 of 308 cells identical; mismatches: [{"split": "dev", "table": "vol", "arm": "p6", "col": "scan", "recomputed": "7.8", "vol_json": "8.9", "report": "8.9 [5.0, 15.9]"}]
(the one mismatch is the p6 per-scan cell: this script proxies per-scan by the oracle unit of names.json, which leaves unassigned items out of the total; the report's 8.9 counts every kept item; no claim uses it)

TEST-arm files in dev/ vs test/: {"identical": 33, "of": 33}

Ca vs P8a (own-name correctness rows differ in how many items): {"dev_all": {"own_acc_items_differing": 1, "A1_acc_items_differing": 1, "items": 122, "d_own_acc_Ca_minus_P8a": [0.8196721311475414, 0.0, 2.608695652173907], "d_item_strict_Ca_minus_P8a": [0.4034706749300945, -0.36596600683570557, 1.7809081612122521]}, "dev_plate": {"own_acc_items_differing": 0, "A1_acc_items_differing": 0, "items": 66, "d_own_acc_Ca_minus_P8a": [0.0, 0.0, 0.0], "d_item_strict_Ca_minus_P8a": [-0.011699359434569345, -0.26010743797910507, 0.4913343789658917]}, "test_all": {"own_acc_items_differing": 2, "A1_acc_items_differing": 3, "items": 101, "d_own_acc_Ca_minus_P8a": [0.0, -2.9702970297029765, 2.941176470588232], "d_item_strict_Ca_minus_P8a": [0.42224694926460415, -0.1976747265228571, 1.8330177403058716]}, "test_plate": {"own_acc_items_differing": 2, "A1_acc_items_differing": 1, "items": 57, "d_own_acc_Ca_minus_P8a": [0.0, -5.357142857142847, 5.263157894736835], "d_item_strict_Ca_minus_P8a": [1.0115014459604712, -0.29679481964990373, 3.3211865210456164]}}

m2d.json summary vs recompute: max abs diff 0.00e+00

doc table cells (docs/SAM_PROMPTING.md lines 65-75) vs recompute at B = 2000: 69 cells, 0 off: []

p5seg: {"mIoU": [0.6925120956925709, 0.6516473325610547, 0.7293552442288013], "paired": [-0.15362590340048254, -0.19653523243398446, -0.1190483612327149], "plate_mIoU": [0.7042240007152616, 0.6644865115018579, 0.7418517202035382]}

p7 sweep: {"n_configs": 65, "criterion_max": 0.9984631147540983, "criterion_min": 0.9955601092896175, "scenes_per_config": [40], "top5": [{"cfg": "{\"gmin\": 0.3, \"nmin\": 0.2, \"nms\": null, \"supp\": true}", "criterion": 0.9985, "clean": 0.999, "fp": 0.001, "wrong_area": 0.348}, {"cfg": "{\"gmin\": 0.3, \"nmin\": 0.2, \"nms\": null}", "criterion": 0.9983, "clean": 0.999, "fp": 0.0014, "wrong_area": 0.348}, {"cfg": "{\"gmin\": 0.3, \"nmin\": 0.2, \"nms\": 0.9}", "criterion": 0.9983, "clean": 0.999, "fp": 0.0014, "wrong_area": 0.348}, {"cfg": "{\"gmin\": 0.3, \"nmin\": 0.3, \"nms\": null}", "criterion": 0.9983, "clean": 0.999, "fp": 0.0014, "wrong_area": 0.271}, {"cfg": "{\"gmin\": 0.3, \"nmin\": 0.3, \"nms\": 0.9}", "criterion": 0.9983, "clean": 0.999, "fp": 0.0014, "wrong_area": 0.271}], "n_configs_above_0.998": 9, "n_configs_tied_with_rank2_exactly": 8, "note": "eval.sp2_sweep_report sorts (criterion, config string) in reverse: among exactly tied configs the lexicographically largest string ranks first"}

p3 round1 vs round2: {"names": false, "m2d": false, "segb_overall_equal_to_3dp": 1.5503721139564774e-05}

p0r vs P0: {"max_abs_diff_acc_rows": 0.0, "max_abs_diff_oracle_item_rows": 3.5831197020913805, "m2d_per_scene_equal": false, "mIoU": [0.8461379990930534, 0.8461139140622758]}

adoption rule, literal reading:

- p0r: all False (none; guards item True, extras True; paired mIoU -0.0000 [-0.0000, -0.0000]; own acc +0.0 [+0.0, +0.0]; item volume +0.0 [+0.0, +1.1]) | plates False (none; own acc +0.0 [+0.0, +0.0])
- p8a: all True (2D name wrong-area down, own-name acc up, aligned mIoU up; guards item True, extras True; paired mIoU +0.0192 [+0.0097, +0.0304]; own acc +17.2 [+9.5, +25.8]; item volume -1.6 [-3.6, +0.3]) | plates True (2D name wrong-area down, own-name acc up; own acc +18.2 [+7.8, +29.9])
- p8b: all True (2D name wrong-area down, own-name acc up, aligned mIoU up; guards item True, extras True; paired mIoU +0.0192 [+0.0097, +0.0304]; own acc +15.6 [+6.6, +25.0]; item volume -1.6 [-3.6, +0.3]) | plates True (2D name wrong-area down, own-name acc up; own acc +18.2 [+7.8, +29.9])
- p8c: all True (2D name wrong-area down, own-name acc up, aligned mIoU up; guards item True, extras True; paired mIoU +0.0192 [+0.0097, +0.0304]; own acc +17.2 [+9.5, +25.8]; item volume -1.6 [-3.6, +0.3]) | plates True (2D name wrong-area down, own-name acc up; own acc +18.2 [+7.8, +29.9])
- ca: all True (2D name wrong-area down, own-name acc up, aligned mIoU up; guards item True, extras True; paired mIoU +0.0199 [+0.0099, +0.0317]; own acc +18.0 [+10.3, +26.4]; item volume -1.2 [-3.2, +1.2]) | plates True (2D name wrong-area down, own-name acc up; own acc +18.2 [+7.8, +29.9])
- cb: all True (2D name wrong-area down, own-name acc up, aligned mIoU up; guards item True, extras True; paired mIoU +0.0199 [+0.0099, +0.0317]; own acc +13.9 [+6.9, +22.2]; item volume -1.2 [-3.2, +1.2]) | plates True (2D name wrong-area down, own-name acc up; own acc +15.2 [+5.9, +26.6])
- p3: all True (2D name wrong-area down, aligned mIoU up; guards item True, extras True; paired mIoU +0.0173 [+0.0077, +0.0285]; own acc +3.3 [-3.7, +9.7]; item volume -1.2 [-3.2, +1.8]) | plates True (2D name wrong-area down; own acc +4.5 [-8.1, +15.9])
- p3p: all True (2D name wrong-area down, aligned mIoU up; guards item True, extras True; paired mIoU +0.0170 [+0.0076, +0.0282]; own acc -0.8 [-8.3, +5.9]; item volume -1.2 [-3.2, +1.7]) | plates True (2D name wrong-area down; own acc +0.0 [-11.6, +10.6])
- p3r1: all True (2D name wrong-area down, aligned mIoU up; guards item True, extras True; paired mIoU +0.0173 [+0.0076, +0.0285]; own acc +3.3 [-3.7, +9.7]; item volume -1.2 [-3.2, +1.8]) | plates True (2D name wrong-area down; own acc +4.5 [-8.1, +15.9])
- p3g: all True (2D name wrong-area down, aligned mIoU up; guards item True, extras True; paired mIoU +0.0180 [+0.0083, +0.0300]; own acc +7.4 [+0.0, +15.1]; item volume -1.1 [-2.9, +1.9]) | plates True (2D name wrong-area down; own acc +7.6 [-2.9, +18.3])
- p3f: all True (2D name wrong-area down, aligned mIoU up; guards item True, extras True; paired mIoU +0.0188 [+0.0094, +0.0299]; own acc +4.1 [-1.7, +10.4]; item volume -1.6 [-3.6, +0.3]) | plates True (2D name wrong-area down; own acc +7.6 [-2.9, +18.3])
- p3fg: all True (2D name wrong-area down, aligned mIoU up; guards item True, extras True; paired mIoU +0.0187 [+0.0091, +0.0298]; own acc +7.4 [-0.8, +15.1]; item volume -1.5 [-3.6, +0.4]) | plates True (2D name wrong-area down; own acc +7.6 [-6.0, +21.2])
- p7a: all True (2D name wrong-area down, aligned mIoU up; guards item True, extras True; paired mIoU +0.0192 [+0.0097, +0.0304]; own acc +4.9 [-2.4, +12.8]; item volume -1.6 [-3.6, +0.3]) | plates True (2D name wrong-area down; own acc +3.0 [-6.6, +14.0])
- p7b: all True (2D name wrong-area down, aligned mIoU up; guards item True, extras True; paired mIoU +0.0192 [+0.0097, +0.0304]; own acc +4.9 [-2.4, +12.8]; item volume -1.6 [-3.6, +0.3]) | plates True (2D name wrong-area down; own acc +3.0 [-6.6, +14.0])
- p7x3: all True (2D name wrong-area down, aligned mIoU up; guards item True, extras True; paired mIoU +0.0162 [+0.0072, +0.0266]; own acc +4.1 [-1.7, +10.6]; item volume -1.8 [-3.9, +0.0]) | plates True (2D name wrong-area down; own acc +3.0 [-6.0, +12.9])
- p7x4: all True (2D name wrong-area down, aligned mIoU up; guards item True, extras True; paired mIoU +0.0192 [+0.0097, +0.0304]; own acc +4.1 [-2.4, +10.9]; item volume -1.6 [-3.6, +0.4]) | plates True (2D name wrong-area down; own acc +4.5 [-4.7, +14.8])
- p1: all True (aligned mIoU up; guards item True, extras True; paired mIoU +0.0073 [+0.0003, +0.0163]; own acc -0.8 [-2.6, +0.0]; item volume -0.6 [-2.7, +2.0]) | plates False (none; own acc -1.5 [-4.9, +0.0])
- p2: all True (own-name acc up; guards item True, extras True; paired mIoU -0.0436 [-0.0666, -0.0232]; own acc +5.7 [+0.8, +11.7]; item volume +1.2 [-0.8, +4.1]) | plates False (none; own acc +7.6 [-1.4, +18.2])
- p4: all False (none; guards item True, extras True; paired mIoU -0.0530 [-0.0951, -0.0207]; own acc +3.3 [-0.9, +9.2]; item volume +0.6 [-1.0, +4.0]) | plates False (none; own acc +1.5 [-4.1, +9.2])
- p4c: all False (none; guards item True, extras True; paired mIoU -0.0441 [-0.0891, -0.0094]; own acc -3.3 [-10.2, +3.3]; item volume -0.1 [-2.7, +4.0]) | plates False (none; own acc -9.1 [-19.7, +0.0])
- p4b: all False (none; guards item True, extras True; paired mIoU +0.0000 [+0.0000, +0.0000]; own acc +0.0 [+0.0, +0.0]; item volume +0.0 [+0.0, +0.0]) | plates False (none; own acc +0.0 [+0.0, +0.0])
- p5: all False (none; guards item False, extras True; paired mIoU +0.0000 [+0.0000, +0.0000]; own acc -21.3 [-33.9, -9.2]; item volume +26.0 [+9.6, +37.1]) | plates False (none; own acc -24.2 [-41.6, -6.8])
- p6: all True (own-name acc up; guards item True, extras True; paired mIoU -0.0764 [-0.0977, -0.0586]; own acc +7.4 [+0.8, +14.5]; item volume -1.3 [-4.0, +1.2]) | plates False (none; own acc +7.6 [-2.9, +18.3])
- p6p: all False (none; guards item True, extras True; paired mIoU -0.0631 [-0.0812, -0.0473]; own acc +5.7 [-0.8, +12.4]; item volume -0.9 [-3.1, +1.3]) | plates False (none; own acc +3.0 [-5.3, +11.1])
