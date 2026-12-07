"""Step 1(a) of bench/BRIEF_single_replay.md: do committed rows already hold the three volumes with footprint, height and name per kept item of the chain's own masks on the 51 DEV single-food scenes?
Run from the worktree root:  python3 step1_committed_rows_check.py   (reads only committed files; ids, volumes, column names; no truth column is used or computed)"""
import pandas as pd, numpy as np
model = list(pd.read_csv('results/fullplates/stage2/tv_rows_val.csv', nrows=1).columns)
dev = [l.strip() for l in open('results/mf3d/arms/dev_sids.txt') if l.strip()]
print('DEV scenes (dev_sids.txt):', len(dev), '| model columns (plates replay rows):', len(model))
# 1. the benchmark's committed per-item table
p = pd.read_csv('results/mf3d/arms/dev_items_for_par.csv')
print('\n[1] results/mf3d/arms/dev_items_for_par.csv:', p.shape, '| volume-like columns:', [c for c in p.columns if 'vol' in c or 'envelope' in c or 'carve' in c or 'plane' in c])
for arm in ('FROZEN1', 'BASE'):
    q = p[p.arm == arm]
    print(f'    {arm}: {len(q)} kept items in {q.scene.nunique()} scenes; gate path counts {q.gate_used.value_counts().to_dict()}; has a forced-carve column: {"v_carve" in p.columns}; has a plane-closing column: {"v_plane" in p.columns}')
# 2. the volume-dial study's rows with the SAM masks
d = pd.read_csv('results/voldial/round2b/r2b_sam_items.csv')
print('\n[2] results/voldial/round2b/r2b_sam_items.csv:', d.shape, '| set', d.set.unique().tolist(), '| rung', d.rung.unique().tolist(), '| masks', d.masks.unique().tolist(), '| captures', sorted(d.capture.unique()), '| sensors', sorted(d.sensor.unique()))
sc = sorted(d.scene.unique())
print('    scenes with rows:', len(sc), '| DEV scenes WITHOUT any row:', [s for s in dev if s not in sc], '| scenes outside DEV list:', [s for s in sc if s not in dev])
print('    of the', len(model), 'columns of the plates replay rows this file has', len([c for c in model if c in d.columns]), ':', [c for c in model if c in d.columns], '| missing:', [c for c in model if c not in d.columns])
print('    footprint-like columns present:', [c for c in d.columns if 'foot' in c or 'area' in c], '| chain name column present:', [c for c in d.columns if c in ('item_name', 'pred_name', 'chain_name')])
# 3. are those masks the chain's own? compare v_stock (iPhone model) with the benchmark's published chain volumes per scene, 1e-6 relative
print('\n[3] v_stock of the voldial SAM rows (sensor ip) against the published chain volume (pred_volume_ml) of an item of the same scene, 1e-6 relative:')
for cap, arms in (('T0', ['BASE', 'SEG', 'GTM_T0', 'ORN_T0']), ('T2', ['CAP', 'FROZEN1', 'NAM8', 'GTM_T2', 'ORN_T2'])):
    sub = d[(d.capture == cap) & (d.sensor == 'ip')]
    for arm in arms:
        q = p[(p.arm == arm) & (p.cap == cap) & (p.pred_volume_ml.notna())]
        hit = sum(1 for _, r in sub.iterrows() if np.any(np.abs(q[q.scene == r.scene].pred_volume_ml.values - r.v_stock) <= 1e-6 * max(1.0, abs(r.v_stock))))
        print(f'    {cap} vs {arm}: {hit} of {len(sub)} voldial SAM rows equal a published item of the same scene')
print('\nConclusion: no committed file holds the three volumes with footprint, height and name per kept item of the chain\'s own masks on all 51 DEV scenes (see the counts above).')
