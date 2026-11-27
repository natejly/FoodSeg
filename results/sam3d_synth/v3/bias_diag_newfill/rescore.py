import json, glob, numpy as np
V3 = '/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/sam3d_synth/v3/'
T = '/Users/natejly/.claude/jobs/d83f7522/tmp/fill/'
rows = json.load(open(V3 + 'sam3d_bias.rows.json'))
mv = {}
for f in glob.glob(T + 'mv2/mv_[0-9].json'):
    for r in json.load(open(f)):
        mv[r['view']] = r
old_prov = {}
for f in glob.glob(V3 + 'bias_diag_out2/mv_[0-9].json'):
    for r in json.load(open(f)):
        old_prov[r['view']] = r
print('mv new views', len(mv), 'out2 views', len(old_prov))
# consistency: loc in both
d = [abs(mv[k]['loc'] / old_prov[k]['loc'] - 1) for k in mv if k in old_prov]
print('loc consistency max', max(d))
hol = np.array([mv[k]['loc'] / mv[k]['nf'] < 0.5 for k in mv])
print('hollow views (loc/nf<0.5): %d of %d' % (hol.sum(), len(mv)))
rr = np.array([mv[k]['nf'] / mv[k]['loc'] for k in mv]); print('nf/loc quantiles', np.percentile(rr, [5, 25, 50, 75, 95]).round(3))
nh = ~hol
print('non-hollow nf/loc median %.4f ; ref/loc median %.4f ; nf/ref median %.4f' % (np.median(rr[nh]), np.median([mv[k]['ref'] / mv[k]['loc'] for k in np.array(list(mv))[nh]]), np.median([mv[k]['nf'] / mv[k]['ref'] for k in np.array(list(mv))[nh]])))
VAR = {
    'old fill (reported)': lambda m: m['loc'],
    'first fill_voxels (div 100/64/40, raw count; provisional, +5-8% high)': None,
    'new fill_voxels': lambda m: m['nf'],
    'hollow-only (new where loc/nf<0.5, else old)': lambda m: m['nf'] if m['loc'] / m['nf'] < 0.5 else m['loc'],
    'old fill, dilation-corrected only (hollow stays hollow)': lambda m: m['ref'],
}
VAR['first fill_voxels (div 100/64/40, raw count; provisional, +5-8% high)'] = lambda m: old_prov[m['view']]['fv']


def vid(r, v):
    return 'm%s' % ''  # unused


def est(item, fn, key):
    xs = []
    for v in item['views']:
        k = '%s__i%d__f%06d' % (item['scene'], item['item'], v['frame'])
        m = mv.get(k)
        if m is None or k not in old_prov:
            continue
        xs.append(v[key] * fn(m) / m['loc'])
    return float(np.median(xs)) if xs else np.nan


groups = {
    'all': lambda r: True, 'rigid': lambda r: not r['soft'], 'soft/topping': lambda r: r['soft'],
    'stacked >=10%': lambda r: r['stk_cell_frac'] >= 0.10, 'not stacked': lambda r: r['stk_cell_frac'] < 0.10,
    'rigid, not stacked': lambda r: (not r['soft']) and r['stk_cell_frac'] < 0.10,
    'soft, not stacked': lambda r: r['soft'] and r['stk_cell_frac'] < 0.10,
}
out = {}
for key, lab in (('ext_ml', 'ext (a, reported)'), ('raw_ml', 'raw (pm scale)'), ('gt_ext2_ml', 'ext, GT extents (gt2)'), ('gthull_ml', 'pm scaled to GT hull'), ('gt_ext3_ml', 'ext3, GT extents (gt3)')):
    print('\n###', lab)
    print('| variant | group | n | median signed % | median APE % | mean signed % | total bias % |\n|---|---|---|---|---|---|---|')
    for vn, fn in VAR.items():
        e = [(est(r, fn, key), r['gt_ml']) for r in rows]
        for gn, g in groups.items():
            ii = [i for i, r in enumerate(rows) if g(r) and np.isfinite(e[i][0])]
            s = np.array([(e[i][0] - e[i][1]) / e[i][1] * 100 for i in ii])
            tot = (sum(e[i][0] for i in ii) / sum(e[i][1] for i in ii) - 1) * 100
            print('| %s | %s | %d | %+.1f | %.1f | %+.1f | %+.1f |' % (vn, gn, len(ii), np.median(s), np.median(np.abs(s)), s.mean(), tot))
            out[(key, vn, gn)] = (len(ii), float(np.median(s)), float(np.median(np.abs(s))), float(s.mean()), float(tot))
# also the mesh-volume/hull relation: box-fill of GT & mesh not recomputed (needs the per-view mesh box; not in the rows' new data)
# real-more (mv_real)
real = json.load(open(T + 'mv2/mv_real.json'))
print('\nreal-scan meshes (sam3d_real_more pm): n=%d, hollow (loc/nf<0.5) %d, median nf/loc %.4f' % (len(real), sum(r['loc'] / r['nf'] < .5 for r in real), np.median([r['nf'] / r['loc'] for r in real])))

# mesh solidity (solid / own convex hull) and box-fill ratio, old vs new fill, per item median over views
for fn_name in ('old fill (reported)', 'new fill_voxels'):
    fn = VAR[fn_name]
    sol, fr = [], []
    for r in rows:
        xs = []
        for v in r['views']:
            k = '%s__i%d__f%06d' % (r['scene'], r['item'], v['frame'])
            if k in mv: xs.append(fn(mv[k]) / mv[k]['loc'])
        if xs:
            f = float(np.median(xs)); sol.append(r['med_mesh_solidity'] * f if r.get('med_mesh_solidity') else np.nan); fr.append(r['fill_ratio'] * f)
    print(fn_name, 'median mesh solidity (item, scaled by fill ratio): %.3f ; median box-fill ratio mesh/GT: %.3f' % (np.nanmedian(sol), np.median(fr)))
# also direct, per view: solid / hull
for nm, f in (('old', lambda m: m['loc']), ('new', lambda m: m['nf'])):
    pv = []
    for r in rows:
        for v in r['views']:
            k = '%s__i%d__f%06d' % (r['scene'], r['item'], v['frame'])
            if k in mv: pv.append(f(mv[k]) / (v['mesh_hull_raw_ml']))
    print(nm, 'per-view solid/hull median %.3f' % np.median(pv))
# stats on hollow views by group
hv = {}
for r in rows:
    for v in r['views']:
        k = '%s__i%d__f%06d' % (r['scene'], r['item'], v['frame'])
        if k in mv:
            hv.setdefault('soft' if r['soft'] else 'rigid', []).append(mv[k]['loc'] / mv[k]['nf'] < .5)
print({k: (sum(x), len(x)) for k, x in hv.items()})
