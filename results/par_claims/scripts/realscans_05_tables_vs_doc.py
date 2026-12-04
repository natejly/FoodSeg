#!/usr/bin/env python
"""PAR/claims audit of `realscans`: compare every numeric cell of the REAL_CHECK tables T2, T3, T4, T5, T6, T7, T8, T9
with the values rebuilt from the committed row-level files (results/realcheck/tables_runs.csv, gravity.json,
posearms/*.json, sfm48/*.json, heat.json) and report the cells that differ by more than the last printed digit.

A cell "matches" when round(recomputed, d) == printed, where d is the number of decimals printed; "within one unit" when the
difference is at most one unit of the last printed digit (rounding of already rounded inputs); anything else is "differs".

Truth (volume) is read from results/frozen/real/real_table.json (committed).
Run: /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/realscans_05_tables_vs_doc.py
Output: results/par_claims/realscans_recompute/05_tables_vs_doc.json
"""
import csv
import json
import math
import os
import re

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
RC = os.path.join(ROOT, 'results', 'realcheck')
OUT = os.path.join(ROOT, 'results', 'par_claims', 'realscans_recompute')
PLATE, TOWEL = '20261017_212836_scan', '20261017_213105_scan'
SC = {'212836': PLATE, '213105': TOWEL}
ITEMS = ['kiwi', 'sweet potato']
doc = open(os.path.join(ROOT, 'docs', 'REAL_CHECK.md')).read().split('\n')

rt = json.load(open(os.path.join(ROOT, 'results', 'frozen', 'real', 'real_table.json')))
TV = {r['true']: r['vol_true'] for r in rt['rows']}
TM = {r['true']: r['mass_true'] for r in rt['rows']}
rows = list(csv.DictReader(open(os.path.join(RC, 'tables_runs.csv'))))
for r in rows:
    for k in ('raw', 'corr', 'env', 'mass_raw', 'mass_corr', 'height_mm', 'footprint_cm2', 'dish_dz_mm', 'kcal_corr', 'tilt_deg'):
        try:
            r[k] = float(r[k])
        except (TypeError, ValueError):
            r[k] = float('nan')
by = {(r['tag'], r['scan'], r['name'], r['n'], r['phase']): r for r in rows}

stats = dict(match=0, within_one_unit=0, differs=0)
diffs = []
unit1 = []


def cells(a, b):
    out = []
    for ln in range(a, b + 1):
        s = doc[ln - 1].strip()
        if not s.startswith('|') or set(s.replace('|', '').strip()) <= set('-: '):
            continue
        out.append((ln, [c.strip() for c in s.strip('|').split('|')]))
    return out


def num(s):
    s = s.replace('**', '').replace('%', '').strip()
    return float(s)


def dec(s):
    s = s.replace('**', '').replace('%', '').strip()
    return len(s.split('.')[1]) if '.' in s else 0


def chk(tag, ln, label, printed, value):
    """printed: string cell; value: recomputed float."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return
    try:
        p = num(printed)
    except ValueError:
        return
    d = dec(printed)
    unit = 10 ** (-d)
    if round(value + 0.0, d) == round(p, d) or abs(round(value, d) - p) < unit * 0.01:
        stats['match'] += 1
    elif abs(value - p) <= unit * 1.0001 + 1e-9:
        stats['within_one_unit'] += 1
        unit1.append((tag, ln, label, printed, round(value, 4)))
    else:
        stats['differs'] += 1
        diffs.append((tag, ln, label, printed, round(value, 4)))


def signed_pct(a, b):
    return 100 * (a / b - 1)


# self-test of the classifier (negative and positive controls), then reset the counters
chk('selftest', 0, 'match', '+9.2', 9.17)
chk('selftest', 0, 'within one unit', '9.1', 9.17)
chk('selftest', 0, 'differs', '1.3', 2.38)
assert stats == dict(match=1, within_one_unit=1, differs=1), stats
stats.update(match=0, within_one_unit=0, differs=0)
diffs.clear()
unit1.clear()


# ------------------------------------------------------------------ T2 (lines 64-67)
for ln, c in cells(64, 67):
    scan, item = SC[c[0]], c[1]
    r = by[('base', scan, item, 'all', '0')]
    chk('T2', ln, 'vol raw', c[3], r['raw'])
    chk('T2', ln, 'err raw', c[4], signed_pct(r['raw'], TV[item]))
    chk('T2', ln, 'vol corr', c[5], r['corr'])
    chk('T2', ln, 'err corr', c[6], signed_pct(r['corr'], TV[item]))
    chk('T2', ln, 'mass raw', c[7], r['mass_raw'])
    chk('T2', ln, 'mass err raw', c[8], signed_pct(r['mass_raw'], TM[item]))
    chk('T2', ln, 'mass corr', c[9], r['mass_corr'])
    chk('T2', ln, 'mass err corr', c[10], signed_pct(r['mass_corr'], TM[item]))

# ------------------------------------------------------------------ T3 (lines 79-98)
full = {}
for ln, c in cells(79, 98):
    scan, item, n = SC[c[0]], c[1], c[2]
    rr = [r for r in rows if r['tag'] == 'base' and r['scan'] == scan and r['name'] == item and r['n'] == n]
    v = np.array([r['raw'] for r in rr])
    k = np.array([r['corr'] for r in rr])
    if n == 'all':
        full[(scan, item)] = v.mean()
    cv = 100 * v.std(ddof=1) / v.mean() if len(v) > 1 else 0.0
    chk('T3', ln, 'N', c[3] + '.0' if False else c[3], float(len(v)))
    chk('T3', ln, 'raw mean', c[4], v.mean())
    chk('T3', ln, 'raw SD', c[5], v.std(ddof=1) if len(v) > 1 else 0.0)
    chk('T3', ln, 'raw CV', c[6], cv)
    lo, hi = c[7].split(' - ')
    chk('T3', ln, 'range lo', lo, v.min())
    chk('T3', ln, 'range hi', hi, v.max())
    chk('T3', ln, 'corr mean', c[9], k.mean())
    chk('T3', ln, 'corr SD', c[10], k.std(ddof=1) if len(k) > 1 else 0.0)
for ln, c in cells(79, 98):
    scan, item, n = SC[c[0]], c[1], c[2]
    rr = [r for r in rows if r['tag'] == 'base' and r['scan'] == scan and r['name'] == item and r['n'] == n]
    v = np.array([r['raw'] for r in rr])
    chk('T3', ln, 'dev from full', c[8], 100 * (v.mean() / full[(scan, item)] - 1))

# pooled T3 table (lines 102-107)
pooled = {}
for n in ('12', '24', '48', '96'):
    cvs, devs = [], []
    for scan in (PLATE, TOWEL):
        for item in ITEMS:
            rr = [r for r in rows if r['tag'] == 'base' and r['scan'] == scan and r['name'] == item and r['n'] == n]
            v = np.array([r['raw'] for r in rr])
            cvs.append(100 * v.std(ddof=1) / v.mean())
            devs.append(abs(100 * (v.mean() / full[(scan, item)] - 1)))
    pooled[n] = (np.median(cvs), max(cvs), np.median(devs))
for ln, c in cells(104, 107):
    n = c[0]
    chk('T3pooled', ln, 'median CV', c[1], pooled[n][0])
    chk('T3pooled', ln, 'max CV', c[2], pooled[n][1])
    chk('T3pooled', ln, 'median abs dev', c[3], pooled[n][2])

# ------------------------------------------------------------------ T4 (lines 117-126)
for ln, c in cells(117, 126):
    item, n = c[0], c[1]
    def m(scan, fld):
        rr = [r for r in rows if r['tag'] == 'base' and r['scan'] == scan and r['name'] == item and r['n'] == n]
        return np.mean([r[fld] for r in rr])
    a, b = m(PLATE, 'raw'), m(TOWEL, 'raw')
    chk('T4', ln, 'plate vol', c[2], a)
    chk('T4', ln, 'towel vol', c[3], b)
    chk('T4', ln, 'diff %', c[4], 100 * (a - b) / ((a + b) / 2))
    a2, b2 = m(PLATE, 'corr'), m(TOWEL, 'corr')
    chk('T4', ln, 'corr diff %', c[5], 100 * (a2 - b2) / ((a2 + b2) / 2))

# ------------------------------------------------------------------ T5 (lines 380-427)
for ln, c in cells(380, 427):
    tag, scan, item, n, N = c[0], SC[c[1]], c[2], c[3], int(c[4])
    phs = sorted(set(r['phase'] for r in rows if r['tag'] == tag and r['scan'] == scan and r['name'] == item and r['n'] == n))
    vals, dl, dp, er = [], [], [], []
    for p in phs:
        a = by[(tag, scan, item, n, p)]['raw']
        b = by[('base', scan, item, n, p)]['raw']
        vals.append(a)
        dl.append(a - b)
        dp.append(100 * (a / b - 1))
        er.append(100 * (a / TV[item] - 1))
    chk('T5', ln, 'N', c[4], float(len(phs)))
    chk('T5', ln, 'mean', c[5], np.mean(vals))
    chk('T5', ln, 'delta ml', c[6], np.mean(dl))
    chk('T5', ln, 'delta %', c[7], np.mean(dp))
    chk('T5', ln, 'err vs truth', c[8], np.mean(er))

# ------------------------------------------------------------------ T6 (lines 140-143 and 149-156)
g = json.load(open(os.path.join(RC, 'gravity.json')))
G = {e['scan']: e for e in g}
for ln, c in cells(140, 143):
    scan = SC[c[0].split()[0]]
    s = G[scan]['sets'][c[1]]
    pf = s['per_frame']
    chk('T6', ln, 'fused normal', c[2], s['fit_tilt_deg'])
    med, p90 = c[4].split(' / ')
    chk('T6', ln, 'per-frame median', med, pf['tilt_median_deg'])
    chk('T6', ln, 'per-frame p90', p90, pf['tilt_p90_deg'])
    chk('T6', ln, 'trend', c[5], pf['tilt_trend_deg_per_100_frames'])
    sd, rg = c[6].split(' / ')
    chk('T6', ln, 'z SD', sd, pf['z_sd_mm'])
    chk('T6', ln, 'z range', rg, pf['z_range_mm'])
    chk('T6', ln, 'g1', c[7], s['up_estimates_deg_from_Y']['g1_table_ring'])
    if c[8] != 'n/a':
        chk('T6', ln, 'g2', c[8], s['up_estimates_deg_from_Y']['g2_dish_rim'])
for ln, c in cells(149, 156):
    scan, poses, item = SC[c[0]], c[1], c[2]
    it = G[scan]['sets'][poses]['items'][item]
    chk('T6', ln, 'gravity plane', c[3], it['gravity_plane_mm'])
    chk('T6', ln, 'ring const', c[5], it['ring_const_mm_above_used'])
    if c[7] != 'n/a':
        chk('T6', ln, 'rim shift', c[7], it['rim_shift_across_radius_mm'])
    chk('T6', ln, 'fit vs gravity', c[8], it['fit_vs_gravity_shift_across_radius_mm'])

# ------------------------------------------------------------------ T7 (lines 184-195)
P = {}
for scan in (PLATE, TOWEL):
    P[scan] = json.load(open(os.path.join(RC, 'posearms', f'{scan}__n48_p0.json')))['arms']
for ln, c in cells(184, 195):
    scan, arm = SC[c[0]], c[1]
    a = P[scan][arm]
    vol = {it['name']: it['volume_pipeline_ml'] for it in a['items']}
    r0 = {it['name']: it['volume_pipeline_ml'] for it in P[scan]['R0']['items']}
    chk('T7', ln, 'icp t', c[2], a['consist']['summary']['icp_t_mm_median'])
    chk('T7', ln, 'icp r', c[3], a['consist']['summary']['icp_r_deg_median'])
    chk('T7', ln, 'normal rms', c[4], a['consist']['plane']['normal_rms_deg'])
    chk('T7', ln, 'height sd', c[5], a['consist']['plane']['height_std_mm'])
    chk('T7', ln, 'kiwi', c[6], vol['kiwi'])
    chk('T7', ln, 'sp', c[7], vol['sweet potato'])
    chk('T7', ln, 'kiwi delta', c[8], 100 * (vol['kiwi'] / r0['kiwi'] - 1))
    chk('T7', ln, 'sp delta', c[9], 100 * (vol['sweet potato'] / r0['sweet potato'] - 1))

# ------------------------------------------------------------------ T8 (lines 205-236)
VAR = {'centres': 'centres', 'ls': 'ls', 'lsl': 'lsl', 'rotations': 'rotations'}
for ln, c in cells(205, 236):
    scan_ph = c[0].split(' / ')
    scan, ph = SC[scan_ph[0]], int(scan_ph[1][1:])
    d = json.load(open(os.path.join(RC, 'sfm48', f'{scan}__n48_p{ph}.json')))
    arm = c[1]
    var = d['variants'][f'{arm}_{c[5]}']
    chk('T8', ln, 'registered', c[2], float(d['colmap']['models'][arm]['n_registered']))
    pv, pp = c[3].split(' / ')
    chk('T8', ln, 'pairs verified', pv, float(d['colmap']['db']['pairs_verified']))
    chk('T8', ln, 'pairs possible', pp, float(d['colmap']['db']['pairs_possible']))
    if c[4] != 'degenerate':
        chk('T8', ln, 'reproj', c[4], d['colmap']['models'][arm]['mean_reproj_px'])
    cm, cp = c[6].split(' / ')
    chk('T8', ln, 'centre med', cm, var['vs_arkit']['centre_mm']['median'])
    chk('T8', ln, 'centre p90', cp, var['vs_arkit']['centre_mm']['p90'])
    rm, rp = c[7].split(' / ')
    chk('T8', ln, 'rot med', rm, var['vs_arkit']['rot_deg']['median'])
    chk('T8', ln, 'rot p90', rp, var['vs_arkit']['rot_deg']['p90'])
    vol = {it['name']: it['volume_pipeline_ml'] for it in var['items']}
    chk('T8', ln, 'kiwi', c[8], vol['kiwi'])
    chk('T8', ln, 'sp', c[9], vol['sweet potato'])
    if (c[10] == 'True') != bool(var['plane']['gravity_fallback']):
        stats['differs'] += 1
        diffs.append(('T8', ln, 'gate fired', c[10], var['plane']['gravity_fallback']))

# ------------------------------------------------------------------ T9 (lines 252-259)
H = {e['scan']: e for e in json.load(open(os.path.join(RC, 'heat.json')))}
for ln, c in cells(252, 259):
    scan, t, item = SC[c[0]], c[1], c[2]
    e = H[scan]['per_thresh'][t]
    cov = e['coverage_item_by_prompt'][item]
    chk('T9', ln, 'kiwi', c[3], cov['kiwi'])
    chk('T9', ln, 'sweet potato', c[4], cov['sweet potato'])
    chk('T9', ln, 'potato', c[5], cov['potato'])
    chk('T9', ln, 'kiwi fruit', c[6], cov['kiwi fruit'])
    fk, fs, fp = c[7].split(' / ')
    fr = e['frames_prompt_fired']
    chk('T9', ln, 'fired kiwi', fk, float(fr['kiwi']))
    chk('T9', ln, 'fired sp', fs, float(fr['sweet potato']))
    chk('T9', ln, 'fired potato', fp, float(fr['potato']))

res = dict(stats=stats, differs=diffs, within_one_unit=unit1)
with open(os.path.join(OUT, '05_tables_vs_doc.json'), 'w') as f:
    json.dump(res, f, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print(stats)
print('differs:', len(diffs))
for d in diffs[:60]:
    print(d)
print('within one unit:', len(unit1))
