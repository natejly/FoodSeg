#!/usr/bin/env python
"""PAR/claims audit of `realscans`: compare every numeric cell of the REAL_MASKS tables (3.1, 3.2, 3.3, 3.4, 4, 5) with the
values rebuilt from results/realmask/cells/*.json, refine_decision_real.json, dev_vp_summary.json, dumpcmp/*.json and the
overlay info files. Same classification as realscans_05 (match / within one unit of the last printed digit / differs).

Truth: results/frozen/real/real_table.json (committed): kiwi 90.5 mL, sweet potato 252 mL.
Run: /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/realscans_06_realmask_tables_vs_doc.py
Output: results/par_claims/realscans_recompute/06_realmask_tables_vs_doc.json
"""
import glob
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
RM = os.path.join(ROOT, 'results', 'realmask')
OUT = os.path.join(ROOT, 'results', 'par_claims', 'realscans_recompute')
PLATE, TOWEL = '20261017_212836_scan', '20261017_213105_scan'
doc = open(os.path.join(ROOT, 'docs', 'REAL_MASKS.md')).read().split('\n')
rt = json.load(open(os.path.join(ROOT, 'results', 'frozen', 'real', 'real_table.json')))
TV = {r['true']: r['vol_true'] for r in rt['rows']}

cells = {}
for f in glob.glob(os.path.join(RM, 'cells', '*.json')):
    d = json.load(open(f))
    cells[(d['cell']['name'], d['scan'])] = d

stats = dict(match=0, within_one_unit=0, differs=0, skipped=0)
diffs, unit1 = [], []


def vol(cell, scan, vp, item):
    d = cells[(cell, scan)]
    im = d['item_match']
    for it in d['vp_' + vp]['items']:
        if im[str(it['id'])] == item:
            return it['volume_ml']


def err(v, item):
    return 100 * (v / TV[item] - 1)


def mm(cell, scan, item):
    d = cells[(cell, scan)]
    for live_id, nm in d['item_match'].items():
        if nm == item:
            return d['mask_metrics'][f'{live_id}|{nm}']


def chk(tag, ln, label, printed, value):
    if value is None:
        stats['skipped'] += 1
        return
    p = float(printed)
    d = len(printed.split('.')[1]) if '.' in printed else 0
    unit = 10 ** (-d)
    if round(value, d) == round(p, d) or abs(round(value, d) - p) < unit * 0.01:
        stats['match'] += 1
    elif abs(value - p) <= unit * 1.0001 + 1e-9:
        stats['within_one_unit'] += 1
        unit1.append((tag, ln, label, printed, round(value, 4)))
    else:
        stats['differs'] += 1
        diffs.append((tag, ln, label, printed, round(value, 4)))


# self-test of the classifier (positive and negative controls), then reset the counters
chk('selftest', 0, 'match', '9.2', 9.17)
chk('selftest', 0, 'within one unit', '9.1', 9.17)
chk('selftest', 0, 'differs', '1.3', 2.38)
assert (stats['match'], stats['within_one_unit'], stats['differs']) == (1, 1, 1), stats
stats.update(match=0, within_one_unit=0, differs=0, skipped=0)
diffs.clear()
unit1.clear()


def toks(s):
    return re.findall(r'-?\d+(?:\.\d+)?', s.replace('**', ''))


def chk_list(tag, ln, label, s, expected):
    t = toks(s)
    if len(t) != len(expected):
        stats['differs'] += 1
        diffs.append((tag, ln, label + ' (token count)', s, expected))
        return
    for a, b in zip(t, expected):
        chk(tag, ln, label, a, b)


def rows_of(a, b):
    out = []
    for ln in range(a, b + 1):
        s = doc[ln - 1].strip()
        if not s.startswith('|') or set(s.replace('|', '').strip()) <= set('-: '):
            continue
        out.append((ln, [c.strip() for c in s.strip('|').split('|')]))
    return out


ITEMS = ('kiwi', 'sweet potato')

# ---- 3.1 (lines 61-65): masks | path | plate kiwi | plate SP | towel kiwi | towel SP | ratio kiwi | ratio SP | refinement
spec31 = {61: ('STORED', 'stored'), 62: ('O_live', 'stored'), 63: ('STORED', 'live'), 64: ('O_live', 'live'), 65: ('STORED_x', 'norefine')}
for ln, c in rows_of(61, 65):
    cell, vp = spec31[ln]
    vals = {}
    for k, (scan, item) in enumerate(((PLATE, 'kiwi'), (PLATE, 'sweet potato'), (TOWEL, 'kiwi'), (TOWEL, 'sweet potato'))):
        v = vol(cell, scan, vp, item)
        vals[(scan, item)] = v
        col = c[2 + k] if ln != 65 else c[2 + k]
        chk_list('3.1', ln, f'{scan[-12:-5]} {item}', col, [v, err(v, item)])
    chk('3.1', ln, 'ratio kiwi', c[6], vals[(PLATE, 'kiwi')] / vals[(TOWEL, 'kiwi')])
    chk('3.1', ln, 'ratio SP', c[7], vals[(PLATE, 'sweet potato')] / vals[(TOWEL, 'sweet potato')])

# ---- 3.2 (lines 73-76)
dec = json.load(open(os.path.join(RM, 'refine_decision_real.json')))
spec32 = {73: 'BASE/' + PLATE, 74: 'STM_R/' + PLATE, 75: 'BASE/' + TOWEL, 76: 'STM_R/' + TOWEL}
for ln, c in rows_of(73, 76):
    r = dec[spec32[ln]]['refine']
    chk('3.2', ln, 'gain_all', toks(c[3])[0], r['gain_all'])
    if 'obj' in c[4] and r['gain_obj'] is not None and 'food' not in c[4]:
        chk('3.2', ln, 'gain_obj', toks(c[4])[0], r['gain_obj'])
    if 'food' in c[4]:
        t = toks(c[4])
        chk('3.2', ln, 'food', t[0], r['gain_food'])
        chk('3.2', ln, 'sil', t[1], r['gain_sil'])
    if r['move_mm_med'] is not None:
        t = toks(c[6])
        chk('3.2', ln, 'move med', t[0], r['move_mm_med'])
        chk('3.2', ln, 'move max', t[1], r['move_mm_max'])
        chk('3.2', ln, 'rot max', t[2], r['rot_deg_max'])

# ---- 3.3 (lines 87-110): change | cell | stored plate | towel | ratio | live plate | towel | ratio | area | IoU | gate
for ln, c in rows_of(87, 110):
    if len(c) < 11 or not c[1] or c[1].startswith('**'):
        continue
    cell = c[1]
    if (cell, PLATE) not in cells:
        stats['skipped'] += 1
        continue
    for vp, off in (('stored', 2), ('live', 5)):
        pk, ps = vol(cell, PLATE, vp, 'kiwi'), vol(cell, PLATE, vp, 'sweet potato')
        tk, ts = vol(cell, TOWEL, vp, 'kiwi'), vol(cell, TOWEL, vp, 'sweet potato')
        chk_list('3.3', ln, f'{vp} plate', c[off], [pk, ps, err(pk, 'kiwi'), err(ps, 'sweet potato')])
        chk_list('3.3', ln, f'{vp} towel', c[off + 1], [tk, ts, err(tk, 'kiwi'), err(ts, 'sweet potato')])
        chk_list('3.3', ln, f'{vp} ratio', c[off + 2], [pk / tk, ps / ts])
    a = [mm(cell, PLATE, 'kiwi')['mean_area_ratio'], mm(cell, PLATE, 'sweet potato')['mean_area_ratio'],
         mm(cell, TOWEL, 'kiwi')['mean_area_ratio'], mm(cell, TOWEL, 'sweet potato')['mean_area_ratio']]
    chk_list('3.3', ln, 'area', c[8], a)
    i = [mm(cell, PLATE, 'kiwi')['mean_iou'], mm(cell, PLATE, 'sweet potato')['mean_iou'],
         mm(cell, TOWEL, 'kiwi')['mean_iou'], mm(cell, TOWEL, 'sweet potato')['mean_iou']]
    chk_list('3.3', ln, 'iou', c[9], i)
    gp = cells[(cell, PLATE)]['vp_live']['carve']['sigma_mm']
    gt = cells[(cell, TOWEL)]['vp_live']['carve']['sigma_mm']
    chk_list('3.3', ln, 'gate sigma', c[10], [gp, gt])

# ---- 3.4 (lines 118-123)
for ln, c in rows_of(118, 123):
    prompt = c[0]
    dd = {sc: json.load(open(os.path.join(RM, 'dumpcmp', sc + '.json')))['prompts'][prompt]['0.3'] for sc in (PLATE, TOWEL)}
    chk_list('3.4', ln, 'n_det', c[1], [dd[PLATE]['n_det'], dd[TOWEL]['n_det']])
    chk_list('3.4', ln, 'covers kiwi', c[2], [dd[PLATE]['recall_kiwi'], dd[TOWEL]['recall_kiwi']])
    chk_list('3.4', ln, 'covers SP', c[3], [dd[PLATE]['recall_sweet_potato'], dd[TOWEL]['recall_sweet_potato']])
    ex = [dd[PLATE]['excess'], dd[TOWEL]['excess']]
    chk_list('3.4', ln, 'outside', c[4], [100 * ex[0], 100 * ex[1]] if ex[0] is not None else [])
    chk_list('3.4', ln, 'frames', c[5], [float(dd[PLATE]['frames']), float(dd[TOWEL]['frames'])])

# ---- 4 (lines 134-137): the first column of values per scan: area, IoU, worst frame
ov = {sc: json.load(open(os.path.join(RM, f'overlay_live_vs_stored_{sc[9:15]}_info.json'))) for sc in (PLATE, TOWEL)}
for ln, c in rows_of(135, 137):
    label = c[0]
    if label.startswith('mean per-frame area'):
        chk_list('4', ln, 'area plate', c[1], [mm('O_live', PLATE, 'kiwi')['mean_area_ratio'], mm('O_live', PLATE, 'sweet potato')['mean_area_ratio']])
        chk_list('4', ln, 'area towel', c[2], [mm('O_live', TOWEL, 'kiwi')['mean_area_ratio'], mm('O_live', TOWEL, 'sweet potato')['mean_area_ratio']])
    elif label.startswith('mean per-frame IoU'):
        chk_list('4', ln, 'iou plate', c[1], [mm('O_live', PLATE, 'kiwi')['mean_iou'], mm('O_live', PLATE, 'sweet potato')['mean_iou']])
        chk_list('4', ln, 'iou towel', c[2], [mm('O_live', TOWEL, 'kiwi')['mean_iou'], mm('O_live', TOWEL, 'sweet potato')['mean_iou']])
    elif label.startswith('worst frame'):
        for k, sc in enumerate((PLATE, TOWEL)):
            w = ov[sc]['frames'][0]
            chk_list('4', ln, 'worst frame', c[1 + k], [w['iou']['kiwi'], float(int(w['stem']))])

# ---- 5 (lines 149-156): DEV
dv = json.load(open(os.path.join(RM, 'dev_vp_summary.json')))
spec5 = {149: ('T0', 'stored'), 150: ('T0', 'live'), 151: ('T0', 'sl_off'), 152: ('T0', 'rf_off'),
         153: ('T2', 'stored'), 154: ('T2', 'live'), 155: ('T2', 'sl_off'), 156: ('T2', 'rf_off')}
for ln, c in rows_of(149, 156):
    cap, arm = spec5[ln]
    e = dv[cap][arm]
    rm = e['refine_modes']
    chk_list('5', ln, 'accepted/refused', c[2], [float(rm.get('refine', 0)), float(rm.get('refused', 0))])
    chk('5', ln, 'signed median', toks(c[3])[0], e['signed_median'])
    chk('5', ln, 'APE median', toks(c[4])[0], e['ape_median'])
    if arm != 'stored':
        chk_list('5', ln, 'paired', c[5], [e['rel_change_median'], e['rel_change_q25'], e['rel_change_q75'], e['rel_change_p10'],
                                            e['rel_change_p90'], e['rel_change_min'], e['rel_change_max']])
        chk('5', ln, 'share >2%', toks(c[6])[0], 100 * e['share_abs_change_gt_2pct'])

res = dict(stats=stats, differs=diffs, within_one_unit=unit1)
with open(os.path.join(OUT, '06_realmask_tables_vs_doc.json'), 'w') as f:
    json.dump(res, f, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print(stats)
print('differs:', len(diffs))
for d in diffs[:60]:
    print(d)
print('within one unit:', len(unit1))
for d in unit1[:40]:
    print(d)
