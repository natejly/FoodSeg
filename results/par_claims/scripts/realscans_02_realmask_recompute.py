#!/usr/bin/env python
"""PAR/claims audit of `realscans` (docs/REAL_MASKS.md): recompute the numbers of the real-mask
diagnosis from the committed cell files and compare them with the document.

Inputs (committed, read only): results/realmask/cells/*.json (one file per cell x scan),
results/realmask/refine_decision_real.json, dev_vp_summary.json, dumpcmp/*.json, overlay_*_info.json,
results/frozen/real/real_table.json, results/frozen/real_runs/runs/*/real/*.json (BASE, FROZEN1),
results/famm/real/**.
Truth (volume): 90.5 mL (kiwi) and 252 mL (sweet potato) from results/frozen/real/real_table.json (vol_true, committed);
the git-ignored data/demo_truth.json holds the same values (asserted equal when present, read only).

Terms (REAL_MASKS.md section 2):
  stored path = masks exist before the pose refinement ("masks first": object rule, support_local ON);
                this is the order of REAL_CHECK and of gate g1.
  live path   = what run_meal.run(segment=True) does: fuse + refine BEFORE SAM 3 -> depth-only accept rule,
                support_local skipped. This is the order of the automatic chain (BASE / FROZEN-1).
Scan 20261017_212836 = white plate; 20261017_213105 = paper towel (not a plate).

Run: /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/realscans_02_realmask_recompute.py
Output: results/par_claims/realscans_recompute/02_realmask.json
"""
import glob
import json
import os
import re

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
RM = os.path.join(ROOT, 'results', 'realmask')
OUT = os.path.join(ROOT, 'results', 'par_claims', 'realscans_recompute')
PLATE = '20261017_212836_scan'
TOWEL = '20261017_213105_scan'
# truth volumes: committed copy in results/frozen/real/real_table.json (vol_true); the git-ignored
# data/demo_truth.json (/home/nate/Thesis/data/) holds the same values (checked when present)
_rt = json.load(open(os.path.join(ROOT, 'results', 'frozen', 'real', 'real_table.json')))
TV = {}
for _r in _rt['rows']:
    TV[_r['true']] = _r['vol_true']
if os.path.exists('/home/nate/Thesis/data/demo_truth.json'):
    _t0 = json.load(open('/home/nate/Thesis/data/demo_truth.json'))
    for _s in (PLATE, TOWEL):
        for _i in TV:
            assert _t0[_s][_i]['volume_ml'] == TV[_i]
os.makedirs(OUT, exist_ok=True)
res = {}

cells = {}
for f in sorted(glob.glob(os.path.join(RM, 'cells', '*.json'))):
    d = json.load(open(f))
    cells[(d['cell']['name'], d['scan'])] = d
names = sorted(set(k[0] for k in cells))
res['cell_names'] = names
res['n_cells'] = len(names)
res['n_cell_files'] = len(cells)


def vols(cell, scan, vp):
    """kiwi, sweet potato volume (mL) of cell/scan for volume path vp (key vp_<vp>)."""
    d = cells.get((cell, scan))
    if d is None or ('vp_' + vp) not in d:
        return None
    v = d['vp_' + vp]
    if not v or v.get('status') != 'ok':
        return None
    # item ids are matched to the stored item names by the mask comparison (item_match); in cells without name
    # prompts both items are called "food" in the run, so the match (live id -> stored name) is what identifies them
    m = {}
    im = d.get('item_match') or {}
    for it in v['items']:
        nm = im.get(str(it['id']), it['name'])
        m[nm] = it['volume_ml']
    return m


# ---------------------------------------------------------------- the 2 x 2 (section 3.1)
tab = {}
for cell in names:
    row = {}
    for scan, sk in ((PLATE, 'plate'), (TOWEL, 'towel')):
        for vp in ('stored', 'live', 'norefine', 'sl_off', 'rf_off'):
            m = vols(cell, scan, vp)
            if m:
                for item in ('kiwi', 'sweet potato'):
                    if item in m:
                        row[f'{sk}|{item}|{vp}'] = m[item]
        d = cells.get((cell, scan))
        if d:
            row[f'{sk}|refine_stored'] = (d.get('vp_stored') or {}).get('refine', {}).get('mode')
            row[f'{sk}|refine_live'] = (d.get('vp_live') or {}).get('refine', {}).get('mode')
            row[f'{sk}|carve_sigma_live'] = ((d.get('vp_live') or {}).get('carve') or {}).get('sigma_mm')
            row[f'{sk}|carve_sigma_stored'] = ((d.get('vp_stored') or {}).get('carve') or {}).get('sigma_mm')
            row[f'{sk}|n_frames_used'] = d['n_frames_used']
    tab[cell] = row
res['cell_volumes'] = tab


def err(v, item):
    return 100 * (v / TV[item] - 1)


def r(cell, scan, item, vp):
    sk = 'plate' if scan == PLATE else 'towel'
    return tab[cell].get(f'{sk}|{item}|{vp}')


two = {}
for label, cell in (('stored_masks', 'STORED'), ('live_masks', 'O_live')):
    for vp in ('stored', 'live'):
        pk, ps = r(cell, PLATE, 'kiwi', vp), r(cell, PLATE, 'sweet potato', vp)
        tk, ts = r(cell, TOWEL, 'kiwi', vp), r(cell, TOWEL, 'sweet potato', vp)
        two[f'{label}|{vp}_path'] = dict(
            plate_kiwi=pk, plate_sp=ps, towel_kiwi=tk, towel_sp=ts,
            err=[err(pk, 'kiwi'), err(ps, 'sweet potato'), err(tk, 'kiwi'), err(ts, 'sweet potato')],
            ratio_kiwi=pk / tk, ratio_sp=ps / ts,
            refine_plate=tab[cell][f'plate|refine_{vp}'], refine_towel=tab[cell][f'towel|refine_{vp}'])
# norefine from the *_x cells
for label, cell in (('stored_masks', 'STORED_x'), ('live_masks', 'O_live_x')):
    pk, ps = r(cell, PLATE, 'kiwi', 'norefine'), r(cell, PLATE, 'sweet potato', 'norefine')
    tk, ts = r(cell, TOWEL, 'kiwi', 'norefine'), r(cell, TOWEL, 'sweet potato', 'norefine')
    two[f'{label}|norefine'] = dict(plate_kiwi=pk, plate_sp=ps, towel_kiwi=tk, towel_sp=ts,
                                    err=[err(pk, 'kiwi'), err(ps, 'sweet potato'), err(tk, 'kiwi'), err(ts, 'sweet potato')],
                                    ratio_kiwi=pk / tk, ratio_sp=ps / ts)
res['two_by_two'] = two
# path effect on the towel scan, masks held fixed
pe = {}
for label, cell in (('stored_masks', 'STORED'), ('live_masks', 'O_live')):
    for item in ('kiwi', 'sweet potato'):
        pe[f'{label}|towel|{item}|live_vs_stored_path_pct'] = 100 * (r(cell, TOWEL, item, 'live') / r(cell, TOWEL, item, 'stored') - 1)
        pe[f'{label}|plate|{item}|live_vs_stored_path_pct'] = 100 * (r(cell, PLATE, item, 'live') / r(cell, PLATE, item, 'stored') - 1)
for vp in ('stored', 'live'):
    for item in ('kiwi', 'sweet potato'):
        for scan in (TOWEL, PLATE):
            sk = 'towel' if scan == TOWEL else 'plate'
            pe[f'{vp}_path|{sk}|{item}|live_masks_vs_stored_masks_pct'] = 100 * (r('O_live', scan, item, vp) / r('STORED', scan, item, vp) - 1)
res['path_and_mask_effects'] = pe

# ---------------------------------------------------------------- mask cells: how far do they move the volumes?
mask_cells = [c for c in names if c.startswith('N_') or c in ('O_live', 'STORED', 'O_live_mname', 'O_gen_only', 'O_p8',
                                                               'O_a5', 'O_food02', 'O_food04', 'O_food05')]
morph_cells = ['O_erode1', 'O_dilate1']
stride_cells = ['O_stride2', 'O_stride4']
move = {}
for cell in names:
    if cell.endswith('_x'):
        continue
    ref_cell = 'STORED' if cell.startswith('N_') or cell == 'STORED' else 'O_live'
    for vp in ('stored', 'live'):
        devs = []
        for scan in (PLATE, TOWEL):
            for item in ('kiwi', 'sweet potato'):
                a = r(cell, scan, item, vp)
                b = r(ref_cell, scan, item, vp)
                if a is not None and b is not None:
                    devs.append(100 * (a / b - 1))
        move[f'{cell}|{vp}'] = dict(ref=ref_cell, devs=devs, max_abs=max(abs(x) for x in devs), min=min(devs), max=max(devs))
res['move_vs_reference_cell'] = move
# all cells relative to STORED (what the doc's "at most 1.8 %" most plausibly means) for the 19 non-subset cells at stored path
rel_to_stored = {}
for cell in names:
    if cell.endswith('_x'):
        continue
    for vp in ('stored', 'live'):
        ref_cell = 'STORED'
        devs = []
        for scan in (PLATE, TOWEL):
            for item in ('kiwi', 'sweet potato'):
                a, b = r(cell, scan, item, vp), r(ref_cell, scan, item, vp)
                if a is not None and b is not None:
                    devs.append(100 * (a / b - 1))
        rel_to_stored[f'{cell}|{vp}'] = dict(max_abs=max(abs(x) for x in devs), devs=devs)
res['move_vs_STORED'] = rel_to_stored
nonsubset = [c for c in names if not c.endswith('_x') and c not in stride_cells]
res['n_cells_without_x_variants'] = len([c for c in names if not c.endswith('_x')])
res['cells_without_x_variants'] = [c for c in names if not c.endswith('_x')]
res['max_move_nonsubset_nonmorph_stored_path_vs_O_live_or_STORED'] = max(
    move[f'{c}|stored']['max_abs'] for c in names if not c.endswith('_x') and c not in stride_cells + morph_cells)
res['max_move_nonsubset_nonmorph_live_path'] = max(
    move[f'{c}|live']['max_abs'] for c in names if not c.endswith('_x') and c not in stride_cells + morph_cells)
res['max_move_morph_stored_live'] = {vp: max(move[f'{c}|{vp}']['max_abs'] for c in morph_cells) for vp in ('stored', 'live')}
res['stride_range_vs_O_live'] = {vp: [min(min(move[f'{c}|{vp}']['devs']) for c in stride_cells),
                                       max(max(move[f'{c}|{vp}']['devs']) for c in stride_cells)] for vp in ('stored', 'live')}
# the N_ cells vs STORED and O_ cells vs O_live (as the doc's table does)
res['phrase_effect_food_to_single_food_item'] = {
    vp: [100 * (r('N_Sf_name', scan, item, vp) / r('N_Ff_name', scan, item, vp) - 1)
         for scan in (PLATE, TOWEL) for item in ('kiwi', 'sweet potato')] for vp in ('stored', 'live')}

# ---------------------------------------------------------------- mask metrics of the matched items (area ratio, IoU)
mm = {}
for cell in ('O_live', 'N_Ff_name', 'N_Sf_name', 'O_erode1', 'O_dilate1', 'STORED'):
    for scan in (PLATE, TOWEL):
        d = cells[(cell, scan)]
        im = d['item_match']
        out = {}
        for live_id, nm in im.items():
            m = d['mask_metrics'].get(f'{live_id}|{nm}')
            if m:
                out[nm] = dict(area=m['mean_area_ratio'], iou=m['mean_iou'], frames=(m['frames_live'], m['frames_stored']))
        mm[f'{cell}|{scan[-12:-5]}'] = out
res['mask_metrics_matched'] = mm

# ---------------------------------------------------------------- refinement decisions
dec = json.load(open(os.path.join(RM, 'refine_decision_real.json')))
res['refine_decision_real'] = dec

# ---------------------------------------------------------------- DEV path test
dv = json.load(open(os.path.join(RM, 'dev_vp_summary.json')))
res['dev_vp_summary'] = dv

# ---------------------------------------------------------------- dump comparison
dc = {}
for scan in (PLATE, TOWEL):
    d = json.load(open(os.path.join(RM, 'dumpcmp', scan + '.json')))
    tab_ = {}
    for p in ('food', 'single food item', 'fruit', 'kiwi', 'sweet potato', 'mango'):
        e = d['prompts'][p]['0.3']
        tab_[p] = dict(n_det=e['n_det'], recall_kiwi=e['recall_kiwi'], recall_sp=e['recall_sweet_potato'],
                       excess=e['excess'], frames=e['frames'])
    dc[scan] = dict(frames=d['frames'], prompts=tab_, repro={k: d['repro'][k] for k in ('single food item', 'kiwi', 'sweet potato')})
res['dumpcmp'] = dc

# ---------------------------------------------------------------- overlays
ov = {}
for f in sorted(glob.glob(os.path.join(RM, 'overlay_live_vs_stored_*_info.json'))):
    d = json.load(open(f))
    ov[os.path.basename(f)] = dict(mean_iou=d['mean_iou'], worst=[(x['stem'], x['iou']['kiwi']) for x in d['frames']][:1],
                                   frames=[(x['stem'], x['iou']) for x in d['frames']])
res['overlays'] = ov

with open(os.path.join(OUT, '02_realmask.json'), 'w') as f:
    json.dump(res, f, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('written', os.path.join(OUT, '02_realmask.json'))
