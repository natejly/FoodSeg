import csv, collections
rows = list(csv.DictReader(open('/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/metafood3d/e2e/runs/integrated_v1/per_object.csv')))
print(len(rows))
print({k: rows[0][k] for k in ('cfg', 'mode', 'variant', 'key', 'mesh_vol_ml', 'name_match_syn', 'mask_iou_pooled')})
print(collections.Counter((r['cfg'], r['mode'], r['variant']) for r in rows))
print(collections.Counter(r['name_match_syn'] for r in rows))
