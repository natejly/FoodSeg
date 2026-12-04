#!/usr/bin/env python
"""PAR/claims audit of `realscans` (docs/REAL_CHECK.md): recompute the numbers of the
real-scan check from the committed row-level files and compare them with the document.

Inputs (all committed, read only):
  results/realcheck/tables_runs.csv   one row per (tag, scan, n, phase, item), 140 rows = 70 runs x 2 items
  results/realcheck/tables.json       T2, T3, T4, gravity, heat dictionaries
  results/realcheck/gravity.json      per-scan up-direction / support fits (raw and refined poses)
  results/realcheck/posearms/*.json   pose and depth arms (T7)
  results/realcheck/sfm48/*.json      COLMAP SfM runs (T8)
  results/realcheck/sizing.json       sizing inputs of section 6
  results/realcheck/naming_summary.json, heat.json, plytilt.json, inventory.json
Truth (volume, mass of kiwi and sweet potato): data/demo_truth.json is git-ignored (data/); the committed copy of its
values is results/frozen/real/real_table.json (vol_true, mass_true), which this script uses; when
/home/nate/Thesis/data/demo_truth.json is present (read only) the two are asserted equal.

Pipeline order of every REAL_CHECK number: the stored SAM 3 masks are handed to run_meal up front
("masks first"; pose refinement uses its object rule, support_local ON), oracle names kiwi / sweet potato.
Scan 20261017_212836 is the white-plate scan, 20261017_213105 is a paper towel (not a plate).

Run:  /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/realscans_01_realcheck_recompute.py
Output: results/par_claims/realscans_recompute/01_realcheck.json (+ a printed summary)
"""
import csv
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
RC = os.path.join(ROOT, 'results', 'realcheck')
OUT = os.path.join(ROOT, 'results', 'par_claims', 'realscans_recompute')
TRUTH = '/home/nate/Thesis/data/demo_truth.json'
PLATE = '20261017_212836_scan'
TOWEL = '20261017_213105_scan'
ITEMS = ['kiwi', 'sweet potato']
os.makedirs(OUT, exist_ok=True)

res = {}


def jload(p):
    with open(p) as f:
        return json.load(f)


# truth: committed copy in results/frozen/real/real_table.json (vol_true, mass_true); cross-checked against the
# git-ignored data/demo_truth.json when that file is present
_rt = jload(os.path.join(ROOT, 'results', 'frozen', 'real', 'real_table.json'))
truth = {}
for _r in _rt['rows']:
    truth.setdefault(_r['scan'], {})[_r['true']] = {'volume_ml': _r['vol_true'], 'mass_g': _r['mass_true']}
if os.path.exists(TRUTH):
    _t0 = jload(TRUTH)
    for _s in truth:
        for _i in truth[_s]:
            assert _t0[_s][_i] == truth[_s][_i], (_s, _i, _t0[_s][_i], truth[_s][_i])
rows = list(csv.DictReader(open(os.path.join(RC, 'tables_runs.csv'))))
for r in rows:
    for k in ('n', 'phase', 'n_frames'):
        r[k] = r[k] if r[k] in ('all',) else r[k]
    for k in ('raw', 'corr', 'env', 'mass_raw', 'mass_corr', 'height_mm', 'footprint_cm2', 'dish_dz_mm',
              'kcal_corr', 'density', 'tilt_deg'):
        try:
            r[k] = float(r[k])
        except (ValueError, TypeError):
            r[k] = float('nan')
res['n_rows'] = len(rows)

# ---------------------------------------------------------------- A. T2 (all frames, base)
base_all = {}
for r in rows:
    if r['tag'] == 'base' and r['n'] == 'all':
        base_all[(r['scan'], r['name'])] = r
A = {}
for (scan, item), r in sorted(base_all.items()):
    tv = truth[scan][item]['volume_ml']
    tm = truth[scan][item]['mass_g']
    A[f'{scan}|{item}'] = dict(
        n_frames=int(float(r['n_frames'])),
        raw=r['raw'], err_raw=100 * (r['raw'] / tv - 1),
        corr=r['corr'], err_corr=100 * (r['corr'] / tv - 1),
        mass_raw=r['mass_raw'], mass_err_raw=100 * (r['mass_raw'] / tm - 1),
        mass_corr=r['mass_corr'], mass_err_corr=100 * (r['mass_corr'] / tm - 1),
        mass_ratio_raw=r['mass_raw'] / tm,
        envelope=r['env'], truth_ml=tv, truth_g=tm,
        bulk_ratio=None, density=r['density'], dish_dz_mm=r['dish_dz_mm'], footprint_cm2=r['footprint_cm2'])
# T2 cross-check against tables.json
t2 = jload(os.path.join(RC, 'tables.json'))['T2']
A['_tables_json_T2_max_abs_diff'] = max(
    max(abs(t2[k]['raw'] - A[k]['raw']), abs(t2[k]['corr'] - A[k]['corr']),
        abs(t2[k]['mass_raw'] - A[k]['mass_raw']), abs(t2[k]['mass_corr'] - A[k]['mass_corr']))
    for k in t2)


def med(x):
    return float(np.median(x))


def summ(keys, field):
    v = [A[k][field] for k in keys]
    return v


allk = [k for k in A if not k.startswith('_')]
platek = [k for k in allk if k.startswith(PLATE)]
towelk = [k for k in allk if k.startswith(TOWEL)]
for name, ks in (('all4', allk), ('plate_only', platek), ('towel_only', towelk)):
    er = summ(ks, 'err_raw')
    ec = summ(ks, 'err_corr')
    A['summary_' + name] = dict(
        n=len(ks),
        signed_raw=er, abs_raw_median=med(np.abs(er)), abs_raw_mean=float(np.mean(np.abs(er))),
        signed_raw_mean=float(np.mean(er)),
        signed_raw_sd=float(np.std(er, ddof=1)) if len(er) > 1 else None,
        signed_corr=ec, abs_corr_median=med(np.abs(ec)), abs_corr_mean=float(np.mean(np.abs(ec))),
        corr_range=[min(ec), max(ec)],
        raw_within_1p3=sum(abs(e) <= 1.3 for e in er), raw_within_2p5=sum(abs(e) <= 2.5 for e in er),
        raw_within_2p4_rounded=sum(round(abs(e), 1) <= 2.4 for e in er),
        mass_ratio=[A[k]['mass_ratio_raw'] for k in ks],
    )
res['A_T2'] = A

# bulk 'pieces' table: density 0.761 (kiwi), 0.845 (sweet potato) times the ENVELOPE volume
bulk = {'kiwi': 0.761, 'sweet potato': 0.845}
bk = {}
for k in allk:
    scan, item = k.split('|')
    bk[k] = A[k]['envelope'] * bulk[item] / A[k]['truth_g']
res['A_bulk_ratio'] = dict(by_pair=bk, range=[min(bk.values()), max(bk.values())], median_all4=med(list(bk.values())),
                          plate_only=[bk[k] for k in platek], plate_only_median=med([bk[k] for k in platek]))
# kcal (3g): nutrition table rows quoted in the doc: kiwi 61, sweet potato 86 kcal / 100 g
kc = {'kiwi': 61.0, 'sweet potato': 86.0}
kcal = {}
for scan in (PLATE, TOWEL):
    tot_raw = sum(A[f'{scan}|{i}']['mass_raw'] * kc[i] / 100 for i in ITEMS)
    tot_ref = sum(truth[scan][i]['mass_g'] * kc[i] / 100 for i in ITEMS)
    tot_corr = sum(A[f'{scan}|{i}']['mass_corr'] * kc[i] / 100 for i in ITEMS)
    kcal[scan] = dict(raw=tot_raw, ref=tot_ref, corr=tot_corr, err_raw_pct=100 * (tot_raw / tot_ref - 1),
                      err_corr_pct=100 * (tot_corr / tot_ref - 1),
                      parts_raw=[A[f'{scan}|{i}']['mass_raw'] * kc[i] / 100 for i in ITEMS],
                      parts_ref=[truth[scan][i]['mass_g'] * kc[i] / 100 for i in ITEMS])
res['A_kcal_3g'] = kcal

# ---------------------------------------------------------------- B. gate counts (70 runs)
runs = {}
for r in rows:
    key = (r['tag'], r['scan'], r['n'], r['phase'])
    runs.setdefault(key, []).append(r)
B = dict(n_runs=len(runs), n_rows=len(rows))
by_tag = {}
for (tag, scan, n, ph), rr in runs.items():
    d = by_tag.setdefault(tag, dict(runs=0, fired=0, no_gate=0, tilt=[], plate_runs=0, plate_fired=0, plate_no_gate=0,
                                    plate_tilt=[]))
    fired = any(str(x['fallback']).strip().lower() == 'true' for x in rr)
    tilt = rr[0]['tilt_deg']
    no_gate = (tilt != tilt)
    d['runs'] += 1
    d['fired'] += int(fired)
    d['no_gate'] += int(no_gate)
    if not no_gate:
        d['tilt'].append(tilt)
    if scan == PLATE:
        d['plate_runs'] += 1
        d['plate_fired'] += int(fired)
        d['plate_no_gate'] += int(no_gate)
        if not no_gate:
            d['plate_tilt'].append(tilt)
for tag, d in by_tag.items():
    d['tilt_min'] = min(d['tilt']) if d['tilt'] else None
    d['tilt_max'] = max(d['tilt']) if d['tilt'] else None
    d['plate_tilt_min'] = min(d['plate_tilt']) if d['plate_tilt'] else None
    d['plate_tilt_max'] = max(d['plate_tilt']) if d['plate_tilt'] else None
    d.pop('tilt')
    d.pop('plate_tilt')
B['by_tag'] = by_tag
B['total_fired'] = sum(d['fired'] for d in by_tag.values())
B['total_runs'] = sum(d['runs'] for d in by_tag.values())
B['total_no_gate'] = sum(d['no_gate'] for d in by_tag.values())
B['plate_runs'] = sum(d['plate_runs'] for d in by_tag.values())
B['plate_fired'] = sum(d['plate_fired'] for d in by_tag.values())
B['plate_no_gate'] = sum(d['plate_no_gate'] for d in by_tag.values())
B['fallback_values'] = sorted(set(str(r['fallback']) for r in rows))
res['B_gate'] = B

# ---------------------------------------------------------------- C. T3 frame subsets
C = {}
cells = {}
for r in rows:
    if r['tag'] != 'base':
        continue
    cells.setdefault((r['scan'], r['name'], r['n']), []).append(r)
full = {(s, i): cells[(s, i, 'all')][0]['raw'] for (s, i, n) in cells if n == 'all'}
tab = {}
for (s, i, n), rr in sorted(cells.items()):
    v = np.array([x['raw'] for x in rr])
    cv = 100 * v.std(ddof=1) / v.mean() if len(v) > 1 else 0.0
    sd_pop = v.std(ddof=0)
    dev = 100 * (v.mean() / full[(s, i)] - 1)
    tab[f'{s}|{i}|{n}'] = dict(N=len(v), mean=float(v.mean()), sd_ddof1=float(v.std(ddof=1)) if len(v) > 1 else 0.0,
                               sd_ddof0=float(sd_pop), cv_ddof1=float(cv), cv_ddof0=float(100 * sd_pop / v.mean()),
                               dev_from_full=float(dev), lo=float(v.min()), hi=float(v.max()))
C['cells'] = tab
pooled = {}
for scope, ss in (('all4', [(PLATE, 'kiwi'), (PLATE, 'sweet potato'), (TOWEL, 'kiwi'), (TOWEL, 'sweet potato')]),
                  ('plate_only', [(PLATE, 'kiwi'), (PLATE, 'sweet potato')])):
    pooled[scope] = {}
    for n in ('12', '24', '48', '96'):
        cvs = [tab[f'{s}|{i}|{n}']['cv_ddof1'] for s, i in ss]
        cv0 = [tab[f'{s}|{i}|{n}']['cv_ddof0'] for s, i in ss]
        devs = [abs(tab[f'{s}|{i}|{n}']['dev_from_full']) for s, i in ss]
        sdev = [tab[f'{s}|{i}|{n}']['dev_from_full'] for s, i in ss]
        pooled[scope][n] = dict(cv_median=med(cvs), cv_max=max(cvs), cv_min=min(cvs), cv_ddof0_median=med(cv0),
                                abs_dev_median=med(devs), signed_devs=sdev, n_pairs=len(ss),
                                all_upward=all(d > 0 for d in sdev))
C['pooled'] = pooled
# tables.json T3 cross-check
t3 = jload(os.path.join(RC, 'tables.json'))['T3']
C['tables_json_T3'] = {n: dict(cv=[round(x, 2) for x in t3[n]['cv']], dev=[round(x, 2) for x in t3[n]['dev']]) for n in t3}
res['C_T3'] = C

# ---------------------------------------------------------------- D. T4 repeat scans
D = {}
t4 = jload(os.path.join(RC, 'tables.json'))['T4']
D['tables_json_T4'] = t4
dd = {}
for item in ITEMS:
    for n in ('12', '24', '48', '96', 'all'):
        a = tab[f'{PLATE}|{item}|{n}']['mean']
        b = tab[f'{TOWEL}|{item}|{n}']['mean']
        dd[f'{item}|{n}'] = 100 * (a - b) / ((a + b) / 2)
D['diff_pct_of_mean'] = dd
d_all = [dd['kiwi|all'], dd['sweet potato|all']]
D['between_scan_sd_all_frames'] = float(math.sqrt(np.mean([(x / math.sqrt(2)) ** 2 for x in d_all])))
D['between_scan_sd_formula_note'] = 'RMS over the two items of |difference| / sqrt(2), difference as % of the mean of the two scans'
res['D_T4'] = D

# ---------------------------------------------------------------- E. T5 ablations
E = {}
bykey = {}
for r in rows:
    bykey[(r['tag'], r['scan'], r['name'], r['n'], r['phase'])] = r
arms = sorted(set(r['tag'] for r in rows) - {'base'})
for tag in arms:
    for scan in (PLATE, TOWEL):
        for item in ITEMS:
            for n in ('48', 'all'):
                phs = sorted(set(r['phase'] for r in rows if r['tag'] == tag and r['scan'] == scan and r['n'] == n
                                 and r['name'] == item))
                dl, dp, vals, errs = [], [], [], []
                for ph in phs:
                    a = bykey[(tag, scan, item, n, ph)]['raw']
                    b = bykey[('base', scan, item, n, ph)]['raw']
                    dl.append(a - b)
                    dp.append(100 * (a / b - 1))
                    vals.append(a)
                    errs.append(100 * (a / truth[scan][item]['volume_ml'] - 1))
                E[f'{tag}|{scan[-12:-5]}|{item}|{n}'] = dict(N=len(phs), mean=float(np.mean(vals)),
                                                           delta_ml=float(np.mean(dl)), delta_pct=float(np.mean(dp)),
                                                           err_vs_truth=float(np.mean(errs)))
res['E_T5'] = E
# paired deltas pooled (N = 12 matched rows per tag: 2 scans x 2 items x (2 phases at 48 + all))
EP = {}
for tag in arms:
    deltas = []
    for scan in (PLATE, TOWEL):
        for item in ITEMS:
            for n in ('48', 'all'):
                for ph in sorted(set(r['phase'] for r in rows if r['tag'] == tag and r['scan'] == scan
                                     and r['n'] == n and r['name'] == item)):
                    a = bykey[(tag, scan, item, n, ph)]['raw']
                    b = bykey[('base', scan, item, n, ph)]['raw']
                    deltas.append(100 * (a / b - 1))
    EP[tag] = dict(n=len(deltas), mean=float(np.mean(deltas)), sd=float(np.std(deltas, ddof=1)),
                   max_abs=float(np.max(np.abs(deltas))))
    pl = []
    for item in ITEMS:
        for n in ('48', 'all'):
            for ph in sorted(set(r['phase'] for r in rows if r['tag'] == tag and r['scan'] == PLATE
                                 and r['n'] == n and r['name'] == item)):
                a = bykey[(tag, PLATE, item, n, ph)]['raw']
                b = bykey[('base', PLATE, item, n, ph)]['raw']
                pl.append(100 * (a / b - 1))
    EP[tag]['plate_only'] = dict(n=len(pl), mean=float(np.mean(pl)), sd=float(np.std(pl, ddof=1)),
                                 max_abs=float(np.max(np.abs(pl))))
res['E_paired'] = EP
# MATCHED-FRAME check. The variants were run with --phases 2 and the base with --phases 4 (REAL_CHECK.md section 7 commands);
# subset_positions (pipeline/eval/realcheck_run.py) shifts phase p by p / phases of a step, so phase 0 and the all-frame runs
# use the same frames in base and variant, phase 1 does NOT (half step vs quarter step).
# Rows compared: phase 0 at 48 frames + all frames = 2 scans x 2 items x 2 = 8 matched rows per tag; the other 4 rows
# (phase 1 at 48 frames) compare different frame subsets.
EPM = {}
for tag in arms:
    mat, mat_pl, unm = [], [], []
    for scan in (PLATE, TOWEL):
        for item in ITEMS:
            for n in ('48', 'all'):
                a = bykey[(tag, scan, item, n, '0')]['raw']
                b = bykey[('base', scan, item, n, '0')]['raw']
                d = 100 * (a / b - 1)
                mat.append(d)
                if scan == PLATE:
                    mat_pl.append(d)
            a = bykey[(tag, scan, item, '48', '1')]['raw']
            b = bykey[('base', scan, item, '48', '1')]['raw']
            unm.append(100 * (a / b - 1))
    EPM[tag] = dict(
        matched_n=len(mat), matched_mean=float(np.mean(mat)), matched_sd=float(np.std(mat, ddof=1)),
        matched_max_abs=float(np.max(np.abs(mat))),
        plate_matched_n=len(mat_pl), plate_matched_mean=float(np.mean(mat_pl)), plate_matched_sd=float(np.std(mat_pl, ddof=1)),
        unmatched_phase1_n=len(unm), unmatched_phase1_mean=float(np.mean(unm)), unmatched_phase1_sd=float(np.std(unm, ddof=1)),
        unmatched_phase1_max_abs=float(np.max(np.abs(unm))))
res['E_paired_matched_only'] = EPM
res['E_paired_sd_used_recomputed'] = dict(
    all12_rows=0.5 * (EP['maskev']['sd'] + EP['dish_a_p70']['sd']),
    matched8_rows=0.5 * (EPM['maskev']['matched_sd'] + EPM['dish_a_p70']['matched_sd']),
    file_value=jload(os.path.join(RC, 'sizing.json'))['paired_sd_used_pct'])
# dish arm on the towel scan at 48 frames: phase 0 (matched) vs phase 1 (unmatched)
dd48 = {}
for item in ITEMS:
    for ph in ('0', '1'):
        a = bykey[('dish_a_p70', TOWEL, item, '48', ph)]['raw']
        b = bykey[('base', TOWEL, item, '48', ph)]['raw']
        dd48[f'{item}|phase{ph}'] = 100 * (a / b - 1)
res['E_dish_arm_towel_48'] = dd48
# nosl and noup deltas on the matched rows
res['E_nosl_noup_matched_max_abs_ml'] = {
    t: max(abs(bykey[(t, s, i, n, '0')]['raw'] - bykey[('base', s, i, n, '0')]['raw'])
           for s in (PLATE, TOWEL) for i in ITEMS for n in ('48', 'all')) for t in ('nosl', 'noup')}
# nosl and noup deltas on the plate scan only, unmatched rows
res['E_nosl_noup_note'] = 'nosl and noup deltas are exactly 0.0 mL on matched rows; every nonzero delta is a phase-1 row at 48 frames'
# nosl vs base at all frames (delta ml) and noup vs base at all frames
res['E_nosl_noup_all_frames_delta_ml'] = {
    t: [bykey[(t, s, i, 'all', '0')]['raw'] - bykey[('base', s, i, 'all', '0')]['raw'] for s in (PLATE, TOWEL) for i in ITEMS]
    for t in ('nosl', 'noup')}
res['E_phase_keys_example'] = sorted(set((r['tag'], r['phase']) for r in rows if r['n'] == 'all'))[:12]

# ---------------------------------------------------------------- F. T6 gravity.json
g = jload(os.path.join(RC, 'gravity.json'))
F = {}
for e in g:
    sc = e['scan']
    F[sc] = dict(n_frames=e['n_frames'], refine=dict(
        gain_all=e['refine_info']['gain_all'], gain_obj=e['refine_info']['gain_obj'],
        gain_food=e['refine_info'].get('gain_food'), gain_sil=e['refine_info'].get('gain_sil'),
        mode=e['refine_info']['mode'], move_mm_med=e['refine_info']['move_mm_med'],
        move_mm_max=e['refine_info']['move_mm_max'], rot_deg_max=e['refine_info']['rot_deg_max']))
    for poses in ('raw', 'refined'):
        s = e['sets'][poses]
        pf = s['per_frame']
        up = s['up_estimates_deg_from_Y']
        items = {}
        for it, v in s['items'].items():
            items[it] = dict(gravity_plane_mm=v['gravity_plane_mm'], used_plane_mm=v['used_plane_mm'],
                             ring_const_mm=v['ring_const_mm_above_used'], ring_status=v['ring_status'],
                             rim_shift=v['rim_shift_across_radius_mm'],
                             fit_vs_grav_shift=v['fit_vs_gravity_shift_across_radius_mm'])
        F[sc][poses] = dict(fit_tilt=s['fit_tilt_deg'], used_tilt=s['used_tilt_deg'],
                            gate_fires=s['gate_fallback_fires'], per_frame_median=pf['tilt_median_deg'],
                            per_frame_p90=pf['tilt_p90_deg'], trend=pf['tilt_trend_deg_per_100_frames'],
                            z_sd=pf['z_sd_mm'], z_range=pf['z_range_mm'], g1=up['g1_table_ring'],
                            g2=up['g2_dish_rim'], items=items)
res['F_T6'] = F
# support-height maxima quoted in row 2 of section 0
gm = {'raw': [], 'refined': []}
rim = {'raw': [], 'refined': []}
for sc in F:
    for poses in ('raw', 'refined'):
        for it, v in F[sc][poses]['items'].items():
            gm[poses].append(abs(v['gravity_plane_mm']))
            if v['rim_shift'] is not None:
                rim[poses].append(abs(v['rim_shift']))
res['F_support_maxima'] = dict(gravity_plane_max_abs_mm=dict((k, max(v)) for k, v in gm.items()),
                               rim_shift_max_mm=dict((k, max(v)) for k, v in rim.items()),
                               rim_shift_n=dict((k, len(v)) for k, v in rim.items()),
                               gravity_plane_n=dict((k, len(v)) for k, v in gm.items()))
# volume effect of a 1.2 mm offset on the plate kiwi: 1.2 mm x footprint (cm2)
fp = A[f'{PLATE}|kiwi']['footprint_cm2']
res['F_gate_volume_effect_kiwi_ml'] = 0.12 * fp  # 1.2 mm = 0.12 cm
res['F_gate_volume_effect_kiwi_pct_of_raw'] = 100 * 0.12 * fp / A[f'{PLATE}|kiwi']['raw']

# ---------------------------------------------------------------- G. T7 posearms
G = {}
for scan in (PLATE, TOWEL):
    d = jload(os.path.join(RC, 'posearms', f'{scan}__n48_p0.json'))
    G[scan] = {}
    r0 = {it['name']: it['volume_pipeline_ml'] for it in d['arms']['R0']['items']}
    for arm, a in d['arms'].items():
        vol = {it['name']: it['volume_pipeline_ml'] for it in a['items']}
        G[scan][arm] = dict(icp_t=a['consist']['summary']['icp_t_mm_median'],
                            icp_r=a['consist']['summary']['icp_r_deg_median'],
                            normal_rms=a['consist']['plane']['normal_rms_deg'],
                            height_sd=a['consist']['plane']['height_std_mm'],
                            kiwi=vol['kiwi'], sp=vol['sweet potato'],
                            kiwi_delta=100 * (vol['kiwi'] / r0['kiwi'] - 1),
                            sp_delta=100 * (vol['sweet potato'] / r0['sweet potato'] - 1))
res['G_T7'] = G
arm_names = ['a_icp', 'e_dn', 'b_pg', 'g1']
res['G_summary'] = dict(
    kiwi_delta_range=[min(G[s][a]['kiwi_delta'] for s in G for a in arm_names),
                      max(G[s][a]['kiwi_delta'] for s in G for a in arm_names)],
    sp_delta_range=[min(G[s][a]['sp_delta'] for s in G for a in arm_names),
                    max(G[s][a]['sp_delta'] for s in G for a in arm_names)],
    plate_kiwi_delta_range=[min(G[PLATE][a]['kiwi_delta'] for a in arm_names), max(G[PLATE][a]['kiwi_delta'] for a in arm_names)],
    plate_sp_delta_range=[min(G[PLATE][a]['sp_delta'] for a in arm_names), max(G[PLATE][a]['sp_delta'] for a in arm_names)],
    icp_reduction_E_to_R0_pct={s: 100 * (1 - G[s]['R0']['icp_t'] / G[s]['E']['icp_t']) for s in G},
    E_to_R0_volume_pct={s: [100 * (G[s]['R0']['kiwi'] / G[s]['E']['kiwi'] - 1), 100 * (G[s]['R0']['sp'] / G[s]['E']['sp'] - 1)] for s in G},
)

# ---------------------------------------------------------------- H. T8 SfM
H = {}
for scan in (PLATE, TOWEL):
    for ph in (0, 1):
        d = jload(os.path.join(RC, 'sfm48', f'{scan}__n48_p{ph}.json'))
        c = d['colmap']
        ent = dict(registered=dict((k, v['n_registered']) for k, v in c['models'].items()),
                   reproj=dict((k, v['mean_reproj_px']) for k, v in c['models'].items()),
                   pairs=[c['db']['pairs_verified'], c['db']['pairs_possible']], variants={})
        for vn, v in d['variants'].items():
            vol = {it['name']: it['volume_pipeline_ml'] for it in v['items']}
            ent['variants'][vn] = dict(centre_med=v['vs_arkit']['centre_mm']['median'],
                                       centre_p90=v['vs_arkit']['centre_mm']['p90'],
                                       rot_med=v['vs_arkit']['rot_deg']['median'],
                                       kiwi=vol['kiwi'], sp=vol['sweet potato'],
                                       gate_fired=v['plane']['gravity_fallback'], tilt=v['plane']['tilt_deg'])
        ent['scales'] = {k: v for k, v in c.get('align', {}).items()}
        H[f'{scan}|p{ph}'] = ent
res['H_T8'] = H
fired = [(k, vn) for k, e in H.items() for vn, v in e['variants'].items() if v['gate_fired']]
res['H_summary'] = dict(
    n_variant_runs=sum(len(e['variants']) for e in H.values()),
    gate_fired=fired,
    n_registered_all_48=all(v == 48 for e in H.values() for v in e['registered'].values()),
)
# SfM volume vs R0 (phase 0 only, from T7's R0 of the same 48-frame subset)
dev0 = []
dev0_nongate = []
for scan in (PLATE, TOWEL):
    r0k, r0s = G[scan]['R0']['kiwi'], G[scan]['R0']['sp']
    for vn, v in H[f'{scan}|p0']['variants'].items():
        for val, ref in ((v['kiwi'], r0k), (v['sp'], r0s)):
            dev0.append((scan, vn, 100 * (val / ref - 1), v['gate_fired']))
res['H_vol_vs_R0_phase0'] = dict(
    all_n=len(dev0), nongate_n=sum(1 for x in dev0 if not x[3]),
    nongate_min=min(x[2] for x in dev0 if not x[3]), nongate_max=max(x[2] for x in dev0 if not x[3]),
    nongate_min_excl_towel_prior=min(x[2] for x in dev0 if not x[3] and not (x[0] == TOWEL and x[1].startswith('prior'))),
    nongate_n_excl_towel_prior=sum(1 for x in dev0 if not x[3] and not (x[0] == TOWEL and x[1].startswith('prior'))),
    gate_rows=[x for x in dev0 if x[3]],
    detail=[(x[0][-12:-5], x[1], round(x[2], 2), x[3]) for x in dev0])
# plate gate-fired volumes vs R0 at phase 0 and phase 1 (R0 of phase 1 = base n=48 phase 1 run, tables_runs.csv)
pf = {}
for ph in (0, 1):
    for vn in ('free_centres', 'free_ls'):
        v = H[f'{PLATE}|p{ph}']['variants'][vn]
        r0 = {i: bykey[('base', PLATE, i, '48', str(ph))]['raw'] for i in ITEMS}
        pf[f'p{ph}|{vn}'] = dict(kiwi=v['kiwi'], sp=v['sp'], r0_base_run=r0,
                                 kiwi_pct=100 * (v['kiwi'] / r0['kiwi'] - 1), sp_pct=100 * (v['sp'] / r0['sweet potato'] - 1))
res['H_plate_gate_volumes'] = pf

# ---------------------------------------------------------------- I. sizing re-derivation
sz = jload(os.path.join(RC, 'sizing.json'))
from math import ceil
try:
    from scipy import stats
    have_scipy = True
except Exception:  # pragma: no cover
    have_scipy = False
I = dict(signed_err_pct=sz['signed_err_pct'], sd_file=sz['signed_err_sd'], mean_file=sz['signed_err_mean'],
         sd_recomputed_ddof1=float(np.std(sz['signed_err_pct'], ddof=1)),
         mean_recomputed=float(np.mean(sz['signed_err_pct'])),
         between_scan_sd_file=sz['between_scan_sd_pct'], have_scipy=have_scipy)
# signed errors in sizing.json vs recomputed per pair (as sets)
I['signed_err_match_set'] = sorted(round(x, 6) for x in sz['signed_err_pct']) == sorted(round(A[k]['err_raw'], 6) for k in allk)
if have_scipy:
    def n_ci(s, h):
        n = 3
        while True:
            n += 1
            if stats.t.ppf(0.975, n - 1) * s / math.sqrt(n) <= h:
                return n
    I['n_for_halfwidth_recomputed'] = {h: [n_ci(sz['signed_err_sd'], h), n_ci(1.5 * sz['signed_err_sd'], h)] for h in (5.0, 3.0, 2.0, 1.0)}
    I['n_for_halfwidth_file'] = {h: [sz['n_for_mean_bias_ci'][f'halfwidth_{h:.1f}pct']['s'], sz['n_for_mean_bias_ci'][f'halfwidth_{h:.1f}pct']['s_x1.5']] for h in (5.0, 3.0, 2.0, 1.0)}
I['plate_only_signed'] = [A[k]['err_raw'] for k in platek]
I['plate_only_sd_ddof1'] = float(np.std([A[k]['err_raw'] for k in platek], ddof=1))
res['I_sizing'] = I

# ---------------------------------------------------------------- J. naming
nm = jload(os.path.join(RC, 'naming_summary.json'))
J = dict(scan_level={k: v for k, v in nm['scan_level'].items()},
         instance={k: dict(N=v['N'], right=v['right'], acc=v['accuracy_pct']) for k, v in nm['instance'].items()},
         shortlist={k: v for k, v in nm['shortlist_contains_truth'].items()})
rows_a30 = nm['instance']['crops_dim:C-dim-a30']['rows']
J['C-dim-a30_rows'] = rows_a30
rows_o = nm['instance']['crops_dim:O-dim-j']['rows']
J['O-dim-j_rows'] = rows_o
res['J_naming'] = J

# ---------------------------------------------------------------- K. heat (T9) and L. plytilt, M. inventory
ht = jload(os.path.join(RC, 'heat.json'))
res['K_heat'] = ht
res['L_plytilt'] = jload(os.path.join(RC, 'plytilt.json'))
inv = jload(os.path.join(RC, 'inventory.json'))
res['M_inventory'] = [dict(scan=e['scan'], frames=e['frames'], n_rgb=e['n_rgb'], n_depth=e['n_depth'],
                            tracking=e['tracking'], dist_m=e['dist_m'], elev_deg=e['elev_deg'],
                            keys=[k for k in e.keys()]) for e in inv]

with open(os.path.join(OUT, '01_realcheck.json'), 'w') as f:
    json.dump(res, f, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('written', os.path.join(OUT, '01_realcheck.json'))
