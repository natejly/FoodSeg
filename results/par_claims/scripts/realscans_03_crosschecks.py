#!/usr/bin/env python
"""PAR/claims audit of `realscans`: cross-checks between REAL_CHECK, REAL_MASKS, the frozen real run and
family M, and plate-only restatements of the stage-order numbers.

Inputs (committed, read only): results/realmask/cells/*.json, results/realcheck/tables_runs.csv,
results/frozen/real/real_table.json, results/frozen/gates.json, results/frozen/real_runs/runs/*/real/*.json,
results/famm/real/famm_real.json (if present), results/corrfit_real/real_cells.csv.
Truth from results/frozen/real/real_table.json (vol_true, mass_true), which is committed.

Run: /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/realscans_03_crosschecks.py
Output: results/par_claims/realscans_recompute/03_crosschecks.json
"""
import csv
import glob
import json
import os

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = os.path.join(ROOT, 'results', 'par_claims', 'realscans_recompute')
PLATE = '20261017_212836_scan'
TOWEL = '20261017_213105_scan'
res = {}

# ---- truth, committed
rt = json.load(open(os.path.join(ROOT, 'results', 'frozen', 'real', 'real_table.json')))
truth = {}
for r in rt['rows']:
    truth[(r['scan'], r['true'])] = (r['vol_true'], r['mass_true'])
res['truth_from_frozen_real_table'] = {f'{k[0]}|{k[1]}': v for k, v in truth.items()}

cells = {}
for f in glob.glob(os.path.join(ROOT, 'results', 'realmask', 'cells', '*.json')):
    d = json.load(open(f))
    cells[(d['cell']['name'], d['scan'])] = d


def vol(cell, scan, vp, item):
    d = cells[(cell, scan)]
    im = d.get('item_match') or {}
    for it in d['vp_' + vp]['items']:
        if im.get(str(it['id']), it['name']) == item:
            return it['volume_ml']


# ---- (a) support_local inert, refinement-off equals live path
a = {}
for cell in ('STORED', 'O_live', 'STORED_x', 'O_live_x'):
    for scan in (PLATE, TOWEL):
        for item in ('kiwi', 'sweet potato'):
            a[f'{cell}|{scan[-12:-5]}|{item}'] = dict(
                sl_off_minus_stored=vol(cell, scan, 'sl_off', item) - vol(cell, scan, 'stored', item),
                rf_off_minus_live=vol(cell, scan, 'rf_off', item) - vol(cell, scan, 'live', item))
res['a_inert_checks'] = a
res['a_max_abs'] = dict(sl_off=max(abs(v['sl_off_minus_stored']) for v in a.values()),
                        rf_off=max(abs(v['rf_off_minus_live']) for v in a.values()))

# ---- (b) live path on the towel scan equals REAL_CHECK T5 norefine (all frames)
rows = list(csv.DictReader(open(os.path.join(ROOT, 'results', 'realcheck', 'tables_runs.csv'))))
nr = {(r['scan'], r['name']): float(r['raw']) for r in rows if r['tag'] == 'norefine' and r['n'] == 'all'}
b = {}
for scan in (PLATE, TOWEL):
    for item in ('kiwi', 'sweet potato'):
        b[f'{scan[-12:-5]}|{item}'] = dict(norefine_T5=nr[(scan, item)], live_path_O_live_x_norefine=vol('O_live_x', scan, 'norefine', item),
                                           live_path_with_refine_logic=vol('O_live', scan, 'live', item),
                                           towel_live_minus_norefine=vol('O_live', scan, 'live', item) - nr[(scan, item)])
res['b_norefine_vs_live'] = b

# ---- (c) frozen real runs (BASE, FROZEN1) vs O_live live path
c = {}
for arm in ('BASE', 'FROZEN1'):
    for scan in (PLATE, TOWEL):
        f = os.path.join(ROOT, 'results', 'frozen', 'real_runs', 'runs', arm, 'real', scan + '.json')
        d = json.load(open(f))
        its = {}
        for it in d['items']:
            its[it['name']] = it.get('volume_pipeline_ml', it['volume_ml'])
        refine = ((d.get('support') or {}).get('pose_correct') or {}).get('refine') or {}
        c[f'{arm}|{scan[-12:-5]}'] = dict(items=its, refine_mode=refine.get('mode'), refine_reason=refine.get('reason'),
                                          mask_note=refine.get('mask_note'),
                                          mask_evidence=(d.get('support') or {}).get('mask_evidence'),
                                          learned_applied=[it.get('learned_applied') for it in d['items']],
                                          volume_ml=[it['volume_ml'] for it in d['items']],
                                          volume_pipeline_ml=[it.get('volume_pipeline_ml') for it in d['items']])
res['c_frozen_real_runs'] = c

# ---- (d) real_table.json: automatic-chain errors against truth, plate-only and all
errs = {}
for r in rt['rows']:
    if r.get('vol') is None or r['arm'] != 'BASE' or r['pred'].startswith('TOTAL'):
        continue
    errs[f"{r['scan'][-12:-5]}|{r['true']}"] = dict(vol=r['vol'], err=100 * (r['vol'] / r['vol_true'] - 1),
                                                      mass_err=100 * (r['mass'] / r['mass_true'] - 1),
                                                      kcal_err=100 * (r['kcal'] / r['kcal_ref'] - 1))
res['d_automatic_chain_errors'] = errs
allv = [v['err'] for v in errs.values()]
res['d_automatic_summary'] = dict(
    all4_signed=allv, all4_abs_median=float(np.median(np.abs(allv))), all4_abs_mean=float(np.mean(np.abs(allv))),
    plate_signed=[v['err'] for k, v in errs.items() if k.startswith('_212836')],
    plate_abs_median=float(np.median([abs(v['err']) for k, v in errs.items() if k.startswith('_212836')])),
    towel_signed=[v['err'] for k, v in errs.items() if k.startswith('_213105')])

# ---- (e) refined versus unrefined closeness (REAL_MASKS section 6) per item, plate-only
tv = {'kiwi': 90.5, 'sweet potato': 252.0}
e = {}
for scan in (PLATE, TOWEL):
    for item in ('kiwi', 'sweet potato'):
        ref = 100 * (vol('STORED', scan, 'stored', item) / tv[item] - 1)
        unr = 100 * (vol('STORED_x', scan, 'norefine', item) / tv[item] - 1)
        live = 100 * (vol('STORED', scan, 'live', item) / tv[item] - 1)
        e[f'{scan[-12:-5]}|{item}'] = dict(refined_masks_first=ref, unrefined=unr, live_path_stored_masks=live,
                                           refined_closer=abs(ref) < abs(unr))
res['e_refined_vs_unrefined'] = e
res['e_summary'] = dict(
    n_refined_closer_all4=sum(v['refined_closer'] for v in e.values()),
    plate_refined_closer=[(k, v['refined_closer']) for k, v in e.items() if k.startswith('_212836')],
    plate_mean_abs_refined=float(np.mean([abs(v['refined_masks_first']) for k, v in e.items() if k.startswith('_212836')])),
    plate_mean_abs_unrefined=float(np.mean([abs(v['unrefined']) for k, v in e.items() if k.startswith('_212836')])),
    all4_mean_abs_refined=float(np.mean([abs(v['refined_masks_first']) for v in e.values()])),
    all4_mean_abs_unrefined=float(np.mean([abs(v['unrefined']) for v in e.values()])))

# ---- (f) learned correction: applied in every run? and frame-count dependence (kiwi, plate scan)
applied = [float(r['corr']) < float(r['raw']) for r in rows]
res['f_corr_lower_than_raw_rows'] = dict(n=len(rows), n_lower=int(sum(applied)))
k12 = [float(r['corr']) for r in rows if r['tag'] == 'base' and r['scan'] == PLATE and r['name'] == 'kiwi' and r['n'] == '12']
kall = [float(r['corr']) for r in rows if r['tag'] == 'base' and r['scan'] == PLATE and r['name'] == 'kiwi' and r['n'] == 'all']
res['f_corr_kiwi_plate_12_vs_all'] = dict(mean_12=float(np.mean(k12)), all=kall)
ratio = [float(r['corr']) / float(r['raw']) for r in rows if r['tag'] == 'base' and r['n'] == 'all']
res['f_corr_over_raw_all_frames'] = ratio

# ---- (g) independent reproduction of T2 / T3 by corrfit_real (stock = masks-first volume stage, loader shared)
cr = list(csv.DictReader(open(os.path.join(ROOT, 'results', 'corrfit_real', 'real_cells.csv'))))
g = {}
for r in cr:
    if r['n'] in ('all', '') or r['n'] == '292' or r['n'] == '207':
        pass
res['g_corrfit_real_columns'] = list(cr[0].keys())
allrows = [r for r in cr if r['n'] not in ('48',)]
res['g_corrfit_real_nonsubset_rows'] = [(r['scan'][-12:-5], r['n'], r['item'], round(float(r['stock_ml']), 3), round(float(r['stock_err_pct']), 2)) for r in allrows]

# ---- (h) plane tilt (the 2-degree gravity gate's quantity) over every cell and both stage orders of REAL_MASKS
tilts = []
for (cell, scan), d in cells.items():
    for k, v in d.items():
        if k.startswith('vp_') and isinstance(v, dict) and v.get('plane_tilt_deg') is not None:
            tilts.append((v['plane_tilt_deg'], cell, scan[-12:-5], k))
tilts.sort()
res['h_plane_tilt_all_cells'] = dict(
    n=len(tilts), min=tilts[0], max=tilts[-1], n_ge_2deg=sum(1 for t in tilts if t[0] >= 2.0),
    plate_range=[min(t[0] for t in tilts if t[2] == '_212836'), max(t[0] for t in tilts if t[2] == '_212836')],
    towel_range=[min(t[0] for t in tilts if t[2] == '_213105'), max(t[0] for t in tilts if t[2] == '_213105')],
    live_path_range=[min(t[0] for t in tilts if t[3] == 'vp_live'), max(t[0] for t in tilts if t[3] == 'vp_live')])

# ---- (i) overlap of the frame subsets with the full-frame run (REAL_CHECK 3d / T3): 96 evenly spaced frames out of N
res['i_subset_overlap_note'] = dict(plate_N=292, towel_N=207, share_96_of_N=[96 / 292, 96 / 207], share_48_of_N=[48 / 292, 48 / 207])

with open(os.path.join(OUT, '03_crosschecks.json'), 'w') as f:
    json.dump(res, f, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('written', os.path.join(OUT, '03_crosschecks.json'))
