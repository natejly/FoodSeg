#!/usr/bin/env python
"""PAR/claims audit of `realscans`: derived numbers that the claim table quotes and that no committed file holds.

1. implied density of the truth volumes (truth mass / truth volume) against the (1.0, 1.1) g/mL REAL_CHECK.md line 5 names;
   the errors the masks-first volumes would have against mass / (1.0, 1.1).
2. spread statistics (signed-error SD, between-scan SD) for the masks-first order and for the automatic order, the same four cells.
3. plate-only restatements (scan 20261017_212836 only, N = 1 scan, 2 items).

Inputs (committed): results/frozen/real/real_table.json (truth), results/realcheck/tables.json (T2),
results/realmask/cells/{STORED,O_live}__*.json (the 2 x 2).
Run: /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/realscans_04_derived.py
Output: results/par_claims/realscans_recompute/04_derived.json
"""
import json
import math
import os

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = os.path.join(ROOT, 'results', 'par_claims', 'realscans_recompute')
PLATE = '20261017_212836_scan'
TOWEL = '20261017_213105_scan'
res = {}

rt = json.load(open(os.path.join(ROOT, 'results', 'frozen', 'real', 'real_table.json')))
truth = {}
for r in rt['rows']:
    truth[r['true']] = (r['vol_true'], r['mass_true'])
res['truth'] = truth
res['implied_density_g_per_ml'] = {k: v[1] / v[0] for k, v in truth.items()}
res['volume_if_density_1.0_and_1.1'] = {'kiwi': truth['kiwi'][1] / 1.0, 'sweet potato': truth['sweet potato'][1] / 1.1}

t2 = json.load(open(os.path.join(ROOT, 'results', 'realcheck', 'tables.json')))['T2']
pairs = [(PLATE, 'kiwi'), (PLATE, 'sweet potato'), (TOWEL, 'kiwi'), (TOWEL, 'sweet potato')]
raw = {p: t2[f'{p[0]}|{p[1]}']['raw'] for p in pairs}
err_file_truth = [100 * (raw[p] / truth[p[1]][0] - 1) for p in pairs]
alt_truth = {'kiwi': truth['kiwi'][1] / 1.0, 'sweet potato': truth['sweet potato'][1] / 1.1}
err_alt_truth = [100 * (raw[p] / alt_truth[p[1]] - 1) for p in pairs]
res['masks_first_errors_vs_file_truth'] = err_file_truth
res['masks_first_errors_vs_mass_over_1.0_1.1'] = err_alt_truth
res['median_abs_err_file_truth'] = float(np.median(np.abs(err_file_truth)))
res['median_abs_err_alt_truth'] = float(np.median(np.abs(err_alt_truth)))


def cell_vols(cell, scan, vp):
    d = json.load(open(os.path.join(ROOT, 'results', 'realmask', 'cells', f'{cell}__{scan}.json')))
    im = d['item_match']
    out = {}
    for it in d['vp_' + vp]['items']:
        out[im[str(it['id'])]] = it['volume_ml']
    return out


auto = {(s, i): cell_vols('O_live', s, 'live')[i] for s, i in pairs}
mf = {(s, i): cell_vols('STORED', s, 'stored')[i] for s, i in pairs}
auto_err = [100 * (auto[p] / truth[p[1]][0] - 1) for p in pairs]
mf_err = [100 * (mf[p] / truth[p[1]][0] - 1) for p in pairs]
res['errors_automatic_chain_BASE'] = auto_err
res['errors_masks_first_stored'] = mf_err
res['sd_signed_masks_first'] = float(np.std(mf_err, ddof=1))
res['sd_signed_automatic'] = float(np.std(auto_err, ddof=1))
res['mean_signed_masks_first'] = float(np.mean(mf_err))
res['mean_signed_automatic'] = float(np.mean(auto_err))
res['median_abs_masks_first'] = float(np.median(np.abs(mf_err)))
res['median_abs_automatic'] = float(np.median(np.abs(auto_err)))


def between(vals):
    out = []
    for item in ('kiwi', 'sweet potato'):
        a, b = vals[(PLATE, item)], vals[(TOWEL, item)]
        out.append(100 * (a - b) / ((a + b) / 2))
    sd = math.sqrt(np.mean([(x / math.sqrt(2)) ** 2 for x in out]))
    return out, sd


res['between_scan_masks_first'] = between(mf)
res['between_scan_automatic'] = between(auto)

# plate-only restatements
plate = [(PLATE, 'kiwi'), (PLATE, 'sweet potato')]
res['plate_only'] = dict(
    masks_first_err=[100 * (mf[p] / truth[p[1]][0] - 1) for p in plate],
    automatic_err=[100 * (auto[p] / truth[p[1]][0] - 1) for p in plate],
    masks_first_median_abs=float(np.median([abs(100 * (mf[p] / truth[p[1]][0] - 1)) for p in plate])),
    automatic_median_abs=float(np.median([abs(100 * (auto[p] / truth[p[1]][0] - 1)) for p in plate])),
    automatic_minus_masks_first_pct=[100 * (auto[p] / mf[p] - 1) for p in plate],
    corrected_err=[100 * (t2[f'{p[0]}|{p[1]}']['corr'] / truth[p[1]][0] - 1) for p in plate],
    corrected_median_abs=float(np.median([abs(100 * (t2[f'{p[0]}|{p[1]}']['corr'] / truth[p[1]][0] - 1)) for p in plate])))

with open(os.path.join(OUT, '04_derived.json'), 'w') as f:
    json.dump(res, f, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('written', os.path.join(OUT, '04_derived.json'))
