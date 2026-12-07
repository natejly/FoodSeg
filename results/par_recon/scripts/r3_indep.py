#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PAR/recon stage 3, worker R3d: an independent (clean-room) recomputation of the numbers of the scoring.

Standard library only (json, csv, math, statistics, hashlib, re, shutil, sys, os).  No module of this repository is imported
(the repository paths are removed from sys.path first and the loaded modules are checked at the end).  The script was written
from the declaration (docs/RECON_MOMENT.md: D5, D6, D8, section 0.7, notes A3.1, A3.3, A3.4), the JSON schema of the cell
files and the readings listed in the status file of the scoring worker; the scorer's own code was never opened.

What it does
  1. reads the 276 cell files, MAIN's item rows (truth and the reference arms) and stage 2a's item table (T3_mm, sd_top_med_mm);
  2. recomputes every volume of items.csv (95 arms per context and sensor and item), the constants (kappa, kappa_d, delta),
     the pair choice, the medians and scores, the paired differences;
  3. compares them with items.csv, cells.csv, loco.csv and the printed tables of tables.md;
  4. recomputes every word from the stored interval, the booleans of T9;
  5. runs a tamper test on copies of the scorer's files (the script must flag the changed values) and a mutation test of
     the check itself (one deliberate formula, unit, leak or rule error at a time in this script's own recomputation: the
     comparison with the scorer's files must then report mismatches).
A mismatch is REPORTED; nothing in the scorer's files is changed.

Usage: r3_indep.py [--out-txt=PATH] [--out-json=PATH] [--scratch=DIR] [--no-tamper]
"""
import sys
sys.path[:] = [p for p in sys.path if p and '/Thesis/' not in p and 'dist-packages' not in p and 'site-packages' not in p]
import os
import csv
import json
import math
import hashlib
import re
import shutil
import statistics

# ------------------------------------------------------------------------------------------------ configuration
WT = '/home/nate/Thesis/.claude/worktrees/par-tracks'
RECON = '/home/nate/data/foodseg_par/recon'
CFG = dict(
    cells_dir=RECON + '/r3/cells',
    rows=RECON + '/r3/item_rows_505ec6de.csv',
    r2a=WT + '/results/par_recon/r2a/items.csv',
    cells_csv=WT + '/results/par_recon/r3/cells.csv',
    items_csv=WT + '/results/par_recon/r3/items.csv',
    loco_csv=WT + '/results/par_recon/r3/loco.csv',
    tables_md=WT + '/results/par_recon/r3/tables.md',
    inputs_json=WT + '/results/par_recon/r3/inputs.json',
    out_txt=WT + '/results/par_recon/r3/indep_check.txt',
    out_json=WT + '/results/par_recon/r3/indep_check.json',
    scratch=RECON + '/r3d',
)
DO_TAMPER = True
for a in sys.argv[1:]:
    if a == '--no-tamper':
        DO_TAMPER = False
    elif a.startswith('--') and '=' in a:
        k, v = a[2:].split('=', 1)
        k = k.replace('-', '_')
        if k not in CFG:
            raise SystemExit('unknown option ' + a)
        CFG[k] = v
    else:
        raise SystemExit('unknown argument ' + a)

SENS = ('ip', 'v3b')
PAIRS = ('a', 'b', 'c', 'd')
SCAN_BLOCK = {'a': 'bmax_2', 'b': 'bmax_2', 'c': 'max_2', 'd': 'mean_2'}
OPERATOR_NAME = {'a': 'TOP-BMAX', 'b': 'VIS-BMAX', 'c': 'VIS-MAX', 'd': 'VIS-MEAN'}
CONTEXTS = (('C1', 'gt', 'B'), ('C2', 'sam', 'B'), ('C3', 'gt', 'NP'))
CTX_OF = {c: (m, r) for c, m, r in CONTEXTS}
FIXED_ARMS = ('P_env', 'P_envk', 'P_rho0', 'P_rho', 'PO_rho', 'P_ext', 'P_ext3', 'PB075',
              'P_env_d', 'P_envk_d', 'P_rho_d', 'PO_rho_d', 'PB075_d', 'P_ext_d')
FUSION_ARMS = ('PF0', 'PF1', 'PF_med', 'PF_maj', 'PF_lev@a', 'PF_lev@b', 'P_rho_f@a', 'P_rho_f@b', 'PF_lev', 'P_rho_f')
SENS_ARMS = ('P_rho@a:c1.5mm', 'PO_rho@a:c1.5mm', 'P_rho@a:c3mm', 'PO_rho@a:c3mm', 'P_rho@a:nearest')
REF_ARMS = {'ref:plane': 'plane|stock', 'ref:BL': 'blend|w0.75', 'ref:carve': 'carve|stock', 'ref:S_raw': 'S_raw',
            'ref:S_ext': 'S_ext', 'ref:S_fuse': 'S_fuse', 'ref:S_hid': 'S_hid', 'ref:O_ext': 'O_ext',
            'ref:stock': 'stock|stock', 'ref:S_mid': 'S_mid'}
ALL_ARMS = tuple([a + '@' + p for p in PAIRS for a in FIXED_ARMS]) + FIXED_ARMS + FUSION_ARMS + SENS_ARMS + tuple(REF_ARMS)
MAIN_REFS = ('ref:BL', 'ref:plane', 'ref:S_ext', 'ref:S_fuse')
T9_ARMS = ('P_rho', 'P_ext', 'PB075', 'PF_lev', 'P_rho_f', 'P_rho_d', 'PB075_d')
RULE_MARGIN = 0.3       # D6 / A3.3 point 4
MIN_VIEWS = 3
PRINT_ARM = {'plane closing': 'ref:plane', 'blend BL/w0.75': 'ref:BL', 'carve': 'ref:carve', 'S_raw': 'ref:S_raw',
             'S_ext': 'ref:S_ext', 'S_fuse': 'ref:S_fuse', 'S_hid': 'ref:S_hid', 'O_ext': 'ref:O_ext',
             'stock/stock': 'ref:stock', 'S_mid': 'ref:S_mid'}
# rows and comparisons that the declaration asks for in the printed ladder tables (Q3, Q4, A3.1, the rule of 0.7) and the declared expectations
EXPECT_ROWS = {'T2': ['plane closing', 'blend BL/w0.75', 'carve', 'S_raw', 'S_ext', 'S_fuse', 'S_hid', 'O_ext', 'stock/stock', 'S_mid'] + list(FIXED_ARMS),
               'T7': ['PF0', 'PF1', 'PF_med', 'PF_maj', 'PF_lev', 'P_rho_f', 'P_rho']}
EXPECT_STEPS = {'T2': ['P_rho minus P_rho0', 'P_rho minus P_envk', 'P_rho minus PO_rho', 'P_ext minus S_ext', 'P_rho_d minus P_rho',
                       'PO_rho_d minus PO_rho', 'PB075 minus blend BL/w0.75', 'PB075_d minus blend BL/w0.75'],
                'T7': ['PF1 minus PF0', 'PF_med minus PF1', 'PF_maj minus PF1', 'PF_lev minus P_rho', 'P_rho_f minus P_rho']}
DECLARED = {'C1': {'P_envk': '8.0 to 12.0', 'P_rho0': '9.0 to 16.0', 'P_rho': '6.0 to 11.0', 'PO_rho': '4.0 to 8.0', 'P_ext': '10.0 to 16.0',
                   'PB075': 'close to P_rho (within 1.0 point)', 'PO_rho_d': '3.0 to 6.0', 'P_rho_d': '5.0 to 9.0'},
            'C3': {'PO_rho': '2.0 to 4.0'}}
VOL_ATOL_ML = 1e-6      # brief: 1e-6 mL or 1e-9 relative, whichever is larger
VOL_RTOL = 1e-9
STAT_ATOL = 1e-9        # brief: 1e-9 absolute on values as stored
MUT = None              # name of a deliberate error injected into MY recomputation; used only by mutation_tests (power of the check)


def mm_to_m():
    return 1e-2 if MUT == 'delta_unit' else 1e-3


def ml_to_m3():
    return 1e-3 if MUT == 'truth_unit' else 1e-6


# ------------------------------------------------------------------------------------------------ utilities
def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        raise ValueError('median of an empty list')
    m = n // 2
    return s[m] if n % 2 == 1 else 0.5 * (s[m - 1] + s[m])


def percentile_lin(xs, q):
    """q-th percentile (0..100), linear interpolation between order statistics (the usual 'type 7' definition)."""
    s = sorted(xs)
    n = len(s)
    k = (n - 1) * q / 100.0
    f = int(math.floor(k))
    c = min(f + 1, n - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def selftest():
    """The median and the percentile against the library on deterministic lists (a check of my own helpers)."""
    worst = 0.0
    for n in range(1, 61):
        xs = [((i * 7919 + 13 * n) % 1009) / 7.0 for i in range(n)]
        d = abs(median(xs) - statistics.median(xs))
        worst = max(worst, d)
        if n >= 2:
            qs = statistics.quantiles(xs, n=10, method='inclusive')
            if n >= 2:
                worst = max(worst, abs(percentile_lin(xs, 90) - qs[8]))
    assert median([3.0, 1.0, 2.0]) == 2.0 and median([4.0, 1.0, 3.0, 2.0]) == 2.5
    return worst


def fl(s):
    if s is None or s == '':
        return None
    return float(s)


def isfin(x):
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x)


def read_csv(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def jsafe(x):
    if isinstance(x, float) and not math.isfinite(x):
        return str(x)
    return x


class Group:
    def __init__(self, name, what, tol):
        self.name, self.what, self.tol = name, what, tol
        self.n = 0
        self.nmis = 0
        self.maxabs = 0.0
        self.maxrel = 0.0
        self.mis = []
        self.keys = set()
        self.both_undefined = 0

    def _bad(self, key, exp, got, d=None):
        self.nmis += 1
        self.keys.add(str(key))
        if len(self.mis) < 400:
            self.mis.append([str(key), jsafe(exp), jsafe(got), jsafe(d)])

    def num(self, key, exp, got, atol, rtol=0.0):
        self.n += 1
        if exp is None and got is None:
            self.both_undefined += 1
            return
        if not (isfin(exp) and isfin(got)):
            self._bad(key, exp, got)
            return
        d = abs(exp - got)
        rel = d / abs(exp) if exp != 0 else (0.0 if d == 0 else float('inf'))
        self.maxabs = max(self.maxabs, d)
        self.maxrel = max(self.maxrel, rel)
        if d > max(atol, rtol * abs(exp)):
            self._bad(key, exp, got, d)

    def eq(self, key, exp, got):
        self.n += 1
        if exp != got:
            self._bad(key, exp, got)


def new_groups():
    G = {}
    for name, what, tol in (
        ('volumes', 'every volume of items.csv (95 arms x 2 sensors x 46 items x 3 contexts; an empty volume must be empty on both sides)', 'max(1e-6 mL, 1e-9 relative)'),
        ('volume_keys', 'the other columns of every items.csv row: pair, n_views, true volume, category, celltag, masks, rung, ids', 'exact (true volume 1e-12 relative)'),
        ('medians_scores', 'median APE, signed median, score and n per arm, context, sensor (cells.csv, table score) and the T7 median changes', '1e-9 absolute'),
        ('paired_points', 'point value of every paired difference (cells.csv, table paired) = score(arm) - score(reference)', '1e-9 absolute'),
        ('p90_extra', '90th percentile of the APE (extra; linear interpolation reading)', '1e-9 absolute'),
        ('constants_pairs', 'kappa, kappa_d, delta, PO_rho score of the other categories, chosen pair (loco.csv, T0 and T1 rows of cells.csv)', '1e-9 absolute'),
        ('words', 'every word of a paired difference recomputed from its stored interval', 'exact'),
        ('interval_order', 'lower <= upper for every interval of cells.csv', 'exact'),
        ('t9', 'the booleans of T9 and statement (i), from stored scores and words (cells.csv and tables.md)', 'exact'),
        ('printed_T1', 'point values printed in T1 against the stored values rounded as printed', 'half a unit of the last printed digit'),
        ('printed_T2', 'point values, words, n, declared-range verdicts printed in T2', 'half a unit of the last printed digit'),
        ('printed_T3', 'point values, words, n printed in T3', 'half a unit of the last printed digit'),
        ('printed_T4', 'point values, words, n, declared-range verdicts printed in T4', 'half a unit of the last printed digit'),
        ('printed_T7', 'point values, words, n printed in T7 (three contexts), the median-change line', 'half a unit of the last printed digit'),
        ('coverage', 'row sets: items.csv rows, scored arms, paired rows, loco keys, T0/T1/T9 keys', 'set equality'),
        ('receipts', 'T0 receipts recomputed from the cell files (extra)', 'exact / 1e-9'),
        ('cellfile_selfcheck', 'stored rho / vol_m3 / extent_matched_ml in the cell files against the declaration (extra, about the cell files not the scorer)', '1e-9 relative'),
        ('extra_T5_T6', 'T5 (levelling), T6a (ratios), T6b (V_env scan / true shape) of cells.csv (extra; the definitions are read off the printed table headers, so a mismatch here may be my reading)', '1e-9 absolute'),
    ):
        G[name] = Group(name, what, tol)
    return G


# ------------------------------------------------------------------------------------------------ inputs
def load_inputs():
    I = {}
    rows = read_csv(CFG['rows'])
    truth, cat, ids, objs, gts = {}, {}, {}, {}, {}
    refvol = {}
    dup, dup_diff, inconsistent = 0, 0, 0
    for r in rows:
        sc = r['scene']
        t = float(r['true_vol_ml'])
        if sc in truth and truth[sc] != t:
            inconsistent += 1
        truth[sc] = t
        cat[sc] = r['category']
        ids.setdefault(sc, set()).add(r['item_id'])
        objs.setdefault(sc, r['object'])
        gts.setdefault(sc, r['gt_id'])
        k = (r['celltag'], sc, r['arm'])
        v = fl(r['volume_ml'])
        if k in refvol:
            dup += 1
            if refvol[k] != v:
                dup_diff += 1
        refvol[k] = v
    I['truth'], I['cat'], I['ids'], I['objs'], I['gts'], I['refvol'] = truth, cat, ids, objs, gts, refvol
    I['rows_dup'], I['rows_dup_diff'], I['rows_truth_inconsistent'] = dup, dup_diff, inconsistent
    I['rows_sha256'] = sha256_file(CFG['rows'])
    # the row file also holds rung P (not used); extra data of the carve column to cross-check
    vcarve, venv = {}, {}
    for r in rows:
        if r['arm'] == 'stock|stock':
            vcarve[(r['celltag'], r['scene'])] = (fl(r['v_carve']), fl(r['v_plane']))
            venv[(r['celltag'], r['scene'])] = fl(r['v_env'])
    I['vcarve'], I['venv'] = vcarve, venv
    I['scenes'] = sorted(truth)
    # stage 2a: delta = median over other categories of (T3_mm - sd_top_med_mm); non-finite items are dropped (reading M1)
    r2 = read_csv(CFG['r2a'])
    diff = {}
    n_nonfinite = 0
    for r in r2:
        if r['capture'] != 'T0':
            continue
        g = (r['sensor'], r['rung'], r['masks'])
        t3, sd = fl(r['T3_mm']), fl(r['sd_top_med_mm'])
        ok = isfin(t3) and isfin(sd)
        if not ok:
            n_nonfinite += 1
        diff.setdefault(g, {})[r['scene']] = (r['category'], (t3 - sd) if ok else None)
    I['r2a_diff'], I['r2a_nonfinite'], I['r2a_sha256'] = diff, n_nonfinite, sha256_file(CFG['r2a'])
    # cell files
    cells, missing, digests = {}, [], []
    for ctx, masks, rung in CONTEXTS:
        for s in SENS:
            tag = 'EASY_T0_%s_%s_%s_stock' % (s, rung, masks)
            for sc in I['scenes']:
                p = '%s/%s/%s.json' % (CFG['cells_dir'], tag, sc)
                if not os.path.exists(p):
                    missing.append((tag, sc))
                    continue
                with open(p) as f:
                    d = json.load(f)
                cells[(tag, sc)] = d
                dd = {k: v for k, v in d.items() if k != 'clock'}
                digests.append(hashlib.sha256(json.dumps(dd, sort_keys=True, separators=(',', ':')).encode()).hexdigest())
    I['cells'], I['cells_missing'] = cells, missing
    sd = sorted(digests)
    I['cell_digest_variants'] = {
        'join_newline': hashlib.sha256('\n'.join(sd).encode()).hexdigest(),
        'join_newline_trailing': hashlib.sha256(('\n'.join(sd) + '\n').encode()).hexdigest(),
    }
    return I


def tag_of(s, ctx):
    masks, rung = CTX_OF[ctx]
    return 'EASY_T0_%s_%s_%s_stock' % (s, rung, masks)


def usable_views(d):
    return [(vid, v) for vid, v in sorted(d['views'].items()) if 'error' not in v]


def blend(x, carve):
    """the owner's log-blend, weight 0.75 on the first volume (form checked against MAIN's blend row, see setup)."""
    if MUT == 'blend_linear':
        return 0.75 * x + 0.25 * carve
    return math.exp(0.75 * math.log(x) + 0.25 * math.log(carve))


# ------------------------------------------------------------------------------------------------ recomputation
def base_item(d, true_ml, selfcheck):
    """the quantities of one cell that do not depend on a fitted constant."""
    views = usable_views(d)
    t_m3 = true_ml * ml_to_m3()
    B = {'nv': len(views), 'pairs': {}}
    B['angles'] = [v['largest']['angle_deg'] for vid, v in views]
    B['levelled'] = [bool(v['largest']['level']['levelled']) for vid, v in views]
    for p in PAIRS:
        sc = d['scan'][SCAN_BLOCK[p]]
        rho0, rhoL, vm, Lm, Wm, hm = [], [], [], [], [], []
        for vid, v in views:
            VM = v['local_vol_m3'] * v['s0'] ** 3                 # V(M) = SAM 3D's local volume x s0^3
            raw, lev = v['raw']['stats'][p], v['largest']['stats'][p]
            r0, rl = VM / raw['V_env'], VM / lev['V_env']
            rho0.append(r0)
            rhoL.append(rl)
            vm.append(VM)
            Lm.append(lev['L'])
            Wm.append(lev['W'])
            hm.append(lev['h99'])
            selfcheck.append(('rho_raw', p, raw['rho'], r0))
            selfcheck.append(('rho_lev', p, lev['rho'], rl))
            if not v['largest']['level']['levelled']:
                selfcheck.append(('rho_unlevelled_reuses_raw', p, raw['rho'], lev['rho']))
        ot = d['oracle_true']['stats'][p]
        B['pairs'][p] = dict(VP=sc['V_env'], AP=sc['A'], h99P=sc['h99'], LP=sc['L'], WP=sc['W'],
                             med_rho0=median(rho0), med_rhoL=(sum(rhoL) / len(rhoL) if MUT == 'views_mean' else median(rhoL)), vm=vm, Lm=Lm, Wm=Wm, hm=hm,
                             rho_true=t_m3 / ot['V_env'])
    for vid, v in views:
        selfcheck.append(('vol_m3', '', v['vol_m3'], v['local_vol_m3'] * v['s0'] ** 3))
        selfcheck.append(('extent_matched_ml', '', v['extent_matched_ml'], v['vol_m3'] * 1e6))
    B['sens'] = {}
    for key, blk, tg in (('1.5', 'bmax_1.5', 'c1.5mm'), ('3', 'bmax_3', 'c3mm')):
        meds = median([v['local_vol_m3'] * v['s0'] ** 3 / v['largest']['sens'][key]['V_env'] for vid, v in views])
        rt = t_m3 / d['oracle_true']['sens'][key]['V_env']
        B['sens'][tg] = (d['scan'][blk]['V_env'], meds, rt)
    B['nearest_med'] = median([v['local_vol_m3'] * v['s0'] ** 3 / v['nearest']['stats']['a']['V_env'] for vid, v in views])
    return B


def arms_at_pair(Bp, carve_ml, kappa, kappa_d, delta_m):
    """the 14 arms of D5 / A3.1 at one operator pair; volumes in mL."""
    VP, AP, h99P, LP, WP = Bp['VP'], Bp['AP'], Bp['h99P'], Bp['LP'], Bp['WP']
    VPd = VP + delta_m * AP                                       # A3.1: V_env_d = V_env + delta x A_P
    P_rho = VP * Bp['med_rhoL'] * 1e6
    P_rho_d = VPd * Bp['med_rhoL'] * 1e6

    def ext(h99):
        return median([(((h99 / hm) * (LP / Lm)) if MUT == 'ext_no_sqrt' else math.sqrt((h99 / hm) * (LP / Lm))) ** 3 * vm
                       for vm, Lm, hm in zip(Bp['vm'], Bp['Lm'], Bp['hm'])]) * 1e6
    out = {
        'P_env': VP * 1e6,
        'P_envk': kappa * VP * 1e6,
        'P_rho0': VP * Bp['med_rho0'] * 1e6,
        'P_rho': P_rho,
        'PO_rho': VP * Bp['rho_true'] * 1e6,
        'P_ext': ext(h99P),
        'P_ext3': median([vm * (LP / Lm) * (WP / Wm) * (h99P / hm)
                          for vm, Lm, Wm, hm in zip(Bp['vm'], Bp['Lm'], Bp['Wm'], Bp['hm'])]) * 1e6,
        'PB075': blend(P_rho, carve_ml),
        'P_env_d': VPd * 1e6,
        'P_envk_d': kappa_d * VPd * 1e6,
        'P_rho_d': P_rho_d,
        'PO_rho_d': VPd * Bp['rho_true'] * 1e6,
        'PB075_d': blend(P_rho_d, carve_ml),
        'P_ext_d': ext(h99P + delta_m),
    }
    return out


def ape(v, t):
    return 100.0 * abs(v - t) / t


def sgn(v, t):
    return 100.0 * (v - t) / t


def recompute(I):
    R = {'notes': {}}
    cells, truth, cat, refvol = I['cells'], I['truth'], I['cat'], I['refvol']
    scenes = I['scenes']
    cats = sorted(set(cat.values()))
    R['cats'] = cats
    selfcheck = []
    # admissible pairs from the receipts (identical in every cell?)
    adm = set()
    for d in cells.values():
        adm.add(tuple(d['receipts']['admissible_pairs']))
    R['admissible_variants'] = [list(x) for x in adm]
    admissible = list(sorted(adm)[0]) if len(adm) == 1 else ['a', 'b']
    R['admissible'] = admissible
    # --- base quantities
    base = {}
    for ctx, masks, rung in CONTEXTS:
        for s in SENS:
            for sc in scenes:
                d = cells.get((tag_of(s, ctx), sc))
                if d is not None:
                    base[(ctx, s, sc)] = base_item(d, truth[sc], selfcheck)
    R['selfcheck'] = selfcheck
    R['base'] = base
    R['base_keys'] = len(base)
    # --- pair choice (D6, A3.3 point 4, A3.4 point 5): C1, PO_rho of the other categories, unrepaired, admissible pairs
    po_ape = {}
    for s in SENS:
        for sc in scenes:
            for p in admissible:
                Bp = base[('C1', s, sc)]['pairs'][p]
                po_ape[(s, sc, p)] = ape(Bp['VP'] * Bp['rho_true'] * 1e6, truth[sc])
    po_score, chosen, boundary_gap = {}, {}, {}
    for c in cats:
        sc_p = {}
        for p in admissible:
            meds = [median([po_ape[(s, sc, p)] for sc in scenes if cat[sc] != c]) for s in SENS]
            sc_p[p] = max(meds)
            po_score[(c, p)] = sc_p[p]
        best = min(sc_p.values())
        pick = None
        for p in admissible:
            if sc_p[p] <= best + (0.0 if MUT == 'rule_margin_0' else RULE_MARGIN):
                pick = p
                break
        chosen[c] = pick
        # margin of the decision to the 0.3 threshold: the distance of the slack (score - best score) of every pair tried up to and including the chosen one
        tried = admissible[:admissible.index(pick) + 1]
        boundary_gap[c] = min(abs((sc_p[p] - best) - RULE_MARGIN) for p in tried)
    R['po_score'], R['chosen'], R['boundary_gap'] = po_score, chosen, boundary_gap
    # --- delta (A3.1) and kappa (D5) per held-out category, context, sensor, pair
    delta, kappa, kappa_d = {}, {}, {}
    scenes_of_group_ok = True
    for ctx, masks, rung in CONTEXTS:
        for s in SENS:
            g = I['r2a_diff'][(s, rung, masks)]
            if sorted(g) != scenes:
                scenes_of_group_ok = False
            for c in cats:
                vals = [dv for sc, (cc, dv) in g.items() if cc != c and dv is not None]
                delta[(ctx, c, s)] = median(vals)                    # millimetres
                dm = delta[(ctx, c, s)] * mm_to_m()
                tr = [sc for sc in scenes if cat[sc] != c or MUT == 'kappa_leak']
                for p in PAIRS:
                    kappa[(ctx, c, s, p)] = median([truth[sc] * ml_to_m3() / base[(ctx, s, sc)]['pairs'][p]['VP'] for sc in tr])
                    kappa_d[(ctx, c, s, p)] = median([truth[sc] * ml_to_m3() / (base[(ctx, s, sc)]['pairs'][p]['VP'] + dm * base[(ctx, s, sc)]['pairs'][p]['AP'])
                                                      for sc in tr])
    R['delta'], R['kappa'], R['kappa_d'], R['r2a_scenes_ok'] = delta, kappa, kappa_d, scenes_of_group_ok
    # --- all volumes
    vol, pairof, nviews = {}, {}, {}
    undefined = {c: set() for c, _, _ in CONTEXTS}
    for ctx, masks, rung in CONTEXTS:
        for s in SENS:
            tg = tag_of(s, ctx)
            for sc in scenes:
                d = cells[(tg, sc)]
                B = base[(ctx, s, sc)]
                c = cat[sc]
                pst = chosen[c]
                carve = refvol[(tg, sc, 'carve|stock')]
                dm = delta[(ctx, c, s)] * mm_to_m()
                per = {p: arms_at_pair(B['pairs'][p], carve, kappa[(ctx, c, s, p)], kappa_d[(ctx, c, s, p)], dm) for p in PAIRS}
                V = {}
                for p in PAIRS:
                    for A in FIXED_ARMS:
                        V[A + '@' + p] = per[p][A]
                for A in FIXED_ARMS:
                    V[A] = per[pst][A]
                fu = d['fusion']
                V['PF0'] = fu['PF0']['ml']
                V['PF1'] = fu['PF1']['v1_ml']
                V['PF_med'] = fu['PF_med']['v1_ml']
                V['PF_maj'] = fu['PF_maj']['v1_ml']
                for A in ('PF_lev@a', 'PF_lev@b', 'P_rho_f@a', 'P_rho_f@b', 'PF_lev', 'P_rho_f'):
                    V[A] = None
                if 'PF_lev' in fu:
                    for p in ('a', 'b'):
                        blk = fu['PF_lev'][p]
                        V['PF_lev@' + p] = blk['v1_ml']
                        V['P_rho_f@' + p] = B['pairs'][p]['VP'] * (blk['v1_ml'] * 1e-6 / blk['column']['V_env_m3']) * 1e6
                    V['PF_lev'] = V['PF_lev@' + pst]
                    V['P_rho_f'] = V['P_rho_f@' + pst]
                for tg2, (VPs, meds, rt) in B['sens'].items():
                    V['P_rho@a:' + tg2] = VPs * meds * 1e6
                    V['PO_rho@a:' + tg2] = VPs * rt * 1e6
                V['P_rho@a:nearest'] = B['pairs']['a']['VP'] * B['nearest_med'] * 1e6
                for name, rowarm in REF_ARMS.items():
                    V[name] = refvol.get((tg, sc, rowarm))
                for A in ALL_ARMS:
                    vol[(ctx, s, sc, A)] = V[A]
                    if V[A] is None:
                        undefined[ctx].add(A)
                    # the expected value of the 'pair' column
                    if '@' in A:
                        pr = A.split('@')[1][0]
                    elif A in FIXED_ARMS or A in ('PF_lev', 'P_rho_f'):
                        pr = pst
                    else:
                        pr = ''
                    pairof[(ctx, s, sc, A)] = pr
                nviews[(ctx, s, sc)] = B['nv']
    R['vol'], R['pairof'], R['nviews'], R['undefined'] = vol, pairof, nviews, undefined
    # --- scores
    arms_scored, partial = {}, {}
    score = {}
    for ctx, masks, rung in CONTEXTS:
        arms_scored[ctx] = []
        partial[ctx] = []
        for A in ALL_ARMS:
            vals = [vol[(ctx, s, sc, A)] for s in SENS for sc in scenes]
            nnone = sum(1 for v in vals if v is None)
            if nnone == len(vals):
                continue
            if nnone > 0:
                partial[ctx].append(A)
                continue
            arms_scored[ctx].append(A)
            e = {'n': {}, 'med': {}, 'sgn': {}, 'p90': {}}
            for s in SENS:
                apes = [ape(vol[(ctx, s, sc, A)], truth[sc]) for sc in scenes]
                sg = [sgn(vol[(ctx, s, sc, A)], truth[sc]) for sc in scenes]
                e['n'][s] = len(apes)
                e['med'][s] = median(apes)
                e['sgn'][s] = median(sg)
                e['p90'][s] = percentile_lin(apes, 90)
            e['score'] = max(e['med'][s] for s in SENS)
            score[(ctx, A)] = e
    R['score'], R['arms_scored'], R['arms_partial'] = score, arms_scored, partial
    return R


# ------------------------------------------------------------------------------------------------ comparisons
def cmp_volumes(G, items_csv, R, I):
    g = G['volumes']
    gk = G['volume_keys']
    cov = G['coverage']
    rows = read_csv(items_csv)
    seen = set()
    for r in rows:
        ctx, s, sc, A = r['context'], r['sensor'], r['scene'], r['arm']
        key = (ctx, s, sc, A)
        if key in seen:
            cov.eq(('items.csv duplicate row', key), False, True)
        seen.add(key)
        if key not in R['vol']:
            cov.eq(('items.csv row unknown to the recomputation', key), False, True)
            continue
        g.num(('vol',) + key, R['vol'][key], fl(r['volume_ml']), VOL_ATOL_ML, VOL_RTOL)
        gk.eq(('pair',) + key, R['pairof'][key], r['pair'])
        gk.eq(('n_views',) + key, str(R['nviews'][(ctx, s, sc)]), r['n_views'])
        gk.num(('true_vol_ml',) + key, I['truth'][sc], fl(r['true_vol_ml']), 0.0, 1e-12)
        gk.eq(('category',) + key, I['cat'][sc], r['category'])
        masks, rung = CTX_OF[ctx]
        gk.eq(('celltag',) + key, tag_of(s, ctx), r['celltag'])
        gk.eq(('masks',) + key, masks, r['masks'])
        gk.eq(('rung',) + key, rung, r['rung'])
        gk.eq(('ids',) + key, (I['gts'][sc], I['objs'][sc], sorted(I['ids'][sc])[0]), (r['gt_id'], r['object'], r['item_id']))
    missing = sorted(set(R['vol']) - seen)
    cov.eq(('items.csv rows missing against the recomputation (count)', len(missing)), 0, len(missing))
    cov.eq(('items.csv row count', len(rows)), len(R['vol']), len(rows))
    for ctx, _, _ in CONTEXTS:
        cov.eq(('arms with an empty volume in items.csv, ' + ctx), sorted(R['undefined'][ctx]),
               sorted(set(r['arm'] for r in rows if r['context'] == ctx and r['volume_ml'] == '')))
    return len(rows)


def cmp_loco(G, loco_csv, R):
    g = G['constants_pairs']
    cov = G['coverage']
    rows = read_csv(loco_csv)
    idx = {}
    for r in rows:
        idx.setdefault((r['context'], r['category'], r['sensor'], r['quantity'], r['pair']), []).append(r)
    mine = {}
    for ctx, _, _ in CONTEXTS:
        for c in R['cats']:
            for s in SENS:
                for p in PAIRS:
                    mine[(ctx, c, s, 'kappa', p)] = R['kappa'][(ctx, c, s, p)]
                    mine[(ctx, c, s, 'kappa_d', p)] = R['kappa_d'][(ctx, c, s, p)]
                mine[(ctx, c, s, 'delta', '')] = R['delta'][(ctx, c, s)]
    for c in R['cats']:
        for p in R['admissible']:
            mine[('C1', c, '', 'po_rho_score_other_categories', p)] = R['po_score'][(c, p)]
    for k, v in mine.items():
        rr = idx.get(k)
        if not rr or len(rr) != 1:
            g.n += 1
            g._bad(('loco missing or duplicated',) + k, v, None if not rr else len(rr))
            continue
        g.num(('loco',) + k, v, fl(rr[0]['value']), STAT_ATOL)
    for c in R['cats']:
        k = ('C1', c, '', 'chosen_pair', R['chosen'][c])
        rr = [r for r in rows if (r['context'], r['category'], r['quantity']) == ('C1', c, 'chosen_pair')]
        g.eq(('loco chosen_pair', c), R['chosen'][c], rr[0]['pair'] if len(rr) == 1 else None)
    extra = sorted(k for k in idx if k not in mine and k[3] != 'chosen_pair')
    cov.eq(('loco.csv keys not in the recomputation (count)', len(extra)), 0, len(extra))
    n_chosen = sum(1 for r in rows if r['quantity'] == 'chosen_pair')
    cov.eq(('loco.csv chosen_pair rows', n_chosen), len(R['cats']), n_chosen)
    return len(rows)


def load_cells_csv(path):
    rows = read_csv(path)
    idx = {}
    for r in rows:
        idx.setdefault((r['table'], r['context'], r['arm'], r['statistic'], r['sensor'], r['ref']), []).append(r)
    return rows, idx


def one(idx, key):
    rr = idx.get(key)
    if not rr or len(rr) != 1:
        return None
    return rr[0]


def cmp_scores(G, S, R):
    rows, idx = S
    g, cov = G['medians_scores'], G['coverage']
    for ctx, _, _ in CONTEXTS:
        for A in R['arms_scored'][ctx]:
            e = R['score'][(ctx, A)]
            for s in SENS:
                for stat, mine, gg, atol in (('n', e['n'][s], g, 0.0), ('median_ape_pct', e['med'][s], g, STAT_ATOL),
                                             ('signed_median_pct', e['sgn'][s], g, STAT_ATOL),
                                             ('p90_ape_pct', e['p90'][s], G['p90_extra'], STAT_ATOL)):
                    r = one(idx, ('score', ctx, A, stat, s, ''))
                    gg.num(('score', ctx, A, stat, s), mine, fl(r['value']) if r else None, atol)
            r = one(idx, ('score', ctx, A, 'score_pct', '', ''))
            g.num(('score', ctx, A, 'score_pct'), e['score'], fl(r['value']) if r else None, STAT_ATOL)
    for ctx, _, _ in CONTEXTS:
        stored_arms = sorted(set(r['arm'] for r in rows if r['table'] == 'score' and r['context'] == ctx))
        cov.eq(('scored arms in cells.csv, ' + ctx), sorted(R['arms_scored'][ctx]), stored_arms)
        cov.eq(('T0 arms_scored, ' + ctx), len(R['arms_scored'][ctx]),
               int(float(one(idx, ('T0', ctx, '', 'arms_scored', '', ''))['value'])))


def cmp_paired(G, S, R):
    rows, idx = S
    g, cov = G['paired_points'], G['coverage']
    have = set()
    for r in rows:
        if r['table'] != 'paired':
            continue
        ctx, A, ref = r['context'], r['arm'], r['ref']
        have.add((ctx, A, ref))
        ea, er = R['score'].get((ctx, A)), R['score'].get((ctx, ref))
        if ea is None or er is None:
            g.n += 1
            g._bad(('paired row with an arm unknown to the recomputation', ctx, A, ref), None, fl(r['value']))
            continue
        g.num(('paired', ctx, A, ref), ea['score'] - er['score'], fl(r['value']), STAT_ATOL)
    miss = []
    for ctx, _, _ in CONTEXTS:
        for A in R['arms_scored'][ctx]:
            for ref in MAIN_REFS:
                if A != ref and (ctx, A, ref) not in have:
                    miss.append((ctx, A, ref))
    cov.eq(('paired rows missing for (arm x the four main references), count', len(miss)), 0, len(miss))
    return len(have), miss


def word_of(lo, hi):
    if hi < 0:
        return 'better'
    if lo > 0:
        return 'worse'
    return 'no difference'


def cmp_words_intervals(G, S):
    rows, idx = S
    g = G['words']
    info = {'n_intervals': 0, 'lo_gt_hi': 0, 'point_outside': 0, 'point_checked': 0, 'point_outside_list': []}
    for r in rows:
        lo, hi = fl(r['lo']), fl(r['hi'])
        val = fl(r['value']) if r['table'] in ('score', 'paired') else None
        if lo is not None and hi is not None:
            info['n_intervals'] += 1
            G['interval_order'].eq(('interval lower <= upper', r['table'], r['context'], r['arm'], r['statistic'], r['sensor'], r['ref']), True, lo <= hi)
            if lo > hi:
                info['lo_gt_hi'] += 1
            if val is not None and r['table'] in ('score', 'paired'):
                info['point_checked'] += 1
                if not (lo <= val <= hi):
                    info['point_outside'] += 1
                    if len(info['point_outside_list']) < 60:
                        info['point_outside_list'].append([r['table'], r['context'], r['arm'], r['statistic'], r['sensor'], r['ref'], val, lo, hi])
        if r['table'] == 'paired':
            if lo is None or hi is None:
                g.n += 1
                g._bad(('paired row without interval', r['context'], r['arm'], r['ref']), 'interval', None)
                continue
            g.eq(('word', r['context'], r['arm'], r['ref']), word_of(lo, hi), r['word'])
        elif r['word'] != '':
            g.n += 1
            g._bad(('word on a row that is not a paired difference', r['table'], r['context'], r['arm']), '', r['word'])
    return info


def cmp_t0_t1_t7(G, S, R, I):
    rows, idx = S
    g, cov, rc = G['constants_pairs'], G['coverage'], G['receipts']
    # T0 delta summaries (median, min, max over the held-out categories, per sensor / rung / mask source)
    for ctx, masks, rung in CONTEXTS:
        for s in SENS:
            vals = [R['delta'][(ctx, c, s)] for c in R['cats']]
            for stat, v in (('median_mm', median(vals)), ('min_mm', min(vals)), ('max_mm', max(vals))):
                r = one(idx, ('T0', '%s|%s|%s' % (s, rung, masks), 'delta', stat, '', ''))
                g.num(('T0 delta', s, rung, masks, stat), v, fl(r['value']) if r else None, STAT_ATOL)
    # T0 kappa summaries
    for ctx, _, _ in CONTEXTS:
        for s in SENS:
            for p in R['admissible']:
                for nm, tab in (('kappa', R['kappa']), ('kappa_d', R['kappa_d'])):
                    vals = [tab[(ctx, c, s, p)] for c in R['cats']]
                    for stat, v in (('median', median(vals)), ('min', min(vals)), ('max', max(vals))):
                        r = one(idx, ('T0', ctx, '%s@%s' % (nm, p), stat, s, ''))
                        g.num(('T0 %s' % nm, ctx, p, s, stat), v, fl(r['value']) if r else None, STAT_ATOL)
    # T1: PO_rho score of the other categories, number of categories choosing a / b
    for c in R['cats']:
        for p in R['admissible']:
            r = one(idx, ('T1', 'C1', c, 'po_score_other_categories@' + p, '', ''))
            g.num(('T1 po_score', c, p), R['po_score'][(c, p)], fl(r['value']) if r else None, STAT_ATOL)
    for p in R['admissible']:
        r = one(idx, ('T1', 'C1', 'p*', 'n_categories_chose_' + p, '', ''))
        g.num(('T1 n_categories_chose', p), sum(1 for c in R['cats'] if R['chosen'][c] == p), fl(r['value']) if r else None, 0.0)
    # T7: median change 100 (PF1 / PF0 - 1)
    for ctx, _, _ in CONTEXTS:
        per = {}
        for s in SENS:
            per[s] = [100.0 * (R['vol'][(ctx, s, sc, 'PF1')] / R['vol'][(ctx, s, sc, 'PF0')] - 1.0) for sc in I['scenes']]
            r = one(idx, ('T7', ctx, 'PF1/PF0', 'median_change_pct', s, ''))
            G['medians_scores'].num(('T7 median change', ctx, s), median(per[s]), fl(r['value']) if r else None, STAT_ATOL)
        r = one(idx, ('T7', ctx, 'PF1/PF0', 'median_change_pct_pooled', '', ''))
        G['medians_scores'].num(('T7 median change pooled', ctx), median(per['ip'] + per['v3b']), fl(r['value']) if r else None, STAT_ATOL)
    # receipts of T0 recomputed from the cell files
    cells = I['cells']
    cf = len(cells)
    usable = sum(len(usable_views(d)) for d in cells.values())
    below = sum(1 for d in cells.values() if len(usable_views(d)) < MIN_VIEWS)
    idok = sum(1 for d in cells.values() if d['identity']['ok'])
    iddiff = max(abs(x) for d in cells.values() for x in d['identity']['diff_ml'].values())
    leak = sum(1 for d in cells.values() if d['receipts']['leak']['ok'])
    dirty = sum(1 for d in cells.values() if d['receipts']['code']['dirty'])
    secs = sum(d['clock']['seconds']['total'] for d in cells.values())
    for stat, v, atol in (('cells_found', cf, 0), ('cells_missing', len(I['cells_missing']), 0), ('usable_views_total', usable, 0),
                          ('cells_below_min_views', below, 0), ('identity_ok', idok, 0), ('identity_largest_abs_diff_ml', iddiff, 1e-12),
                          ('leak_ok', leak, 0), ('cells_with_dirty_code', dirty, 0), ('run_seconds_sum', secs, 1e-6)):
        r = one(idx, ('T0', '', '', stat, '', ''))
        rc.num(('T0 receipt', stat), v, fl(r['value']) if r else None, atol)
    return {'cells_found': cf, 'usable_views_total': usable, 'identity_largest_abs_diff_ml': iddiff, 'dirty': dirty}


def cmp_t9(G, S, R, tables_text):
    rows, idx = S
    g, cov = G['t9'], G['coverage']
    exp = {}
    for ctx in ('C1', 'C2'):
        plane = one(idx, ('score', ctx, 'ref:plane', 'score_pct', '', ''))
        pl = fl(plane['value'])
        for A in T9_ARMS:
            r = one(idx, ('score', ctx, A, 'score_pct', '', ''))
            pw = one(idx, ('paired', ctx, A, 'score_difference_points', '', 'ref:BL'))
            at_most = fl(r['value']) <= pl
            not_worse = pw['word'] != 'worse'
            exp[(ctx, A)] = (at_most, not_worse, at_most and not_worse)
            # the same from MY scores and the stored word
            mine_at_most = R['score'][(ctx, A)]['score'] <= R['score'][(ctx, 'ref:plane')]['score']
            g.eq(('score at most plane: stored scores vs mine', ctx, A), at_most, mine_at_most)
            for j, nm in enumerate(('score_at_most_plane', 'difference_to_blend_not_worse', 'holds')):
                rr = one(idx, ('T9', ctx, A, nm, '', ''))
                g.eq(('T9 cells.csv', ctx, A, nm), str(exp[(ctx, A)][j]), rr['value'] if rr else None)
    stored = sorted(set((r['context'], r['arm']) for r in rows if r['table'] == 'T9'))
    cov.eq(('T9 keys in cells.csv',), sorted(exp), stored)
    # statement (i) and the printed table
    po = fl(one(idx, ('score', 'C1', 'PO_rho', 'score_pct', '', ''))['value'])
    mi = re.search(r'\(i\) the score of PO_rho in C1 is below 7\.0: (True|False)', tables_text)
    g.eq(('T9 statement (i) printed',), str(po < 7.0), mi.group(1) if mi else None)
    mine_i = R['score'][('C1', 'PO_rho')]['score'] < 7.0
    g.eq(('T9 statement (i): stored vs mine',), po < 7.0, mine_i)
    for sec in md_sections(tables_text):
        if sec['title'].startswith('T9 '):
            for cells_ in md_rows(sec['lines']):
                if len(cells_) == 7 and cells_[0] in T9_ARMS:
                    A = cells_[0]
                    want = [str(exp[('C1', A)][0]), str(exp[('C1', A)][1]), str(exp[('C1', A)][2]),
                            str(exp[('C2', A)][0]), str(exp[('C2', A)][1]), str(exp[('C2', A)][2])]
                    g.eq(('T9 printed row', A), want, cells_[1:])
    return exp


def cmp_t5_t6(G, S, R, I):
    """T5, T6a and T6b of cells.csv; definitions as printed in the headers of tables.md (extra, not in the brief's list)."""
    rows, idx = S
    g = G['extra_T5_T6']
    base, cats, chosen, truth, cat, scenes = R['base'], R['cats'], R['chosen'], I['truth'], I['cat'], I['scenes']
    for ctx, _, _ in CONTEXTS:                                   # T6b: median over the rows of V_env(scan) / V_env(true shape), at p*
        for s in SENS:
            r_env, r_envd = [], []
            for sc in scenes:
                c = cat[sc]
                p = chosen[c]
                d = I['cells'][(tag_of(s, ctx), sc)]
                Bp = base[(ctx, s, sc)]['pairs'][p]
                vt = d['oracle_true']['stats'][p]['V_env']
                dm = R['delta'][(ctx, c, s)] * 1e-3
                r_env.append(Bp['VP'] / vt)
                r_envd.append((Bp['VP'] + dm * Bp['AP']) / vt)
            for arm, vals in (('P_env', r_env), ('P_env_d', r_envd)):
                r = one(idx, ('T6b', ctx, arm, 'median_ratio_to_true_shape', s, ''))
                g.num(('T6b', ctx, arm, s), median(vals), fl(r['value']) if r else None, STAT_ATOL)
    ctx = 'C1'
    for c in cats:                                               # T6a per category: per sensor the median over the category's items
        p = chosen[c]
        items = [sc for sc in scenes if cat[sc] == c]
        for s in SENS:
            rt, sam, imp = [], [], []
            tg = tag_of(s, ctx)
            for sc in items:
                Bp = base[(ctx, s, sc)]['pairs'][p]
                rt.append(Bp['rho_true'])
                sam.append(Bp['med_rhoL'])
                imp.append(I['refvol'][(tg, sc, 'plane|stock')] / I['venv'][(tg, sc)])
            exp = {'rho_true': median(rt), 'sam_levelled_ratio_over_rho_true': median([a / b for a, b in zip(sam, rt)]),
                   'pipeline_implied_ratio': median(imp), 'implied_ratio_over_rho_true': median([a / b for a, b in zip(imp, rt)])}
            for stat, v in exp.items():
                r = one(idx, ('T6a', ctx, c, stat, s, ''))
                g.num(('T6a', c, stat, s), v, fl(r['value']) if r else None, STAT_ATOL)
    for c in cats:                                               # T5: views and rows of the category's cells, both sensors, C1
        items = [sc for sc in scenes if cat[sc] == c]
        angles, nol, nviews, apes0, apes = [], 0, 0, [], []
        for s in SENS:
            for sc in items:
                B = base[(ctx, s, sc)]
                angles += B['angles']
                nol += sum(1 for x in B['levelled'] if not x)
                nviews += len(B['angles'])
                apes0.append(ape(R['vol'][(ctx, s, sc, 'P_rho0')], truth[sc]))
                apes.append(ape(R['vol'][(ctx, s, sc, 'P_rho')], truth[sc]))
        for stat, v in (('median_angle_removed_deg', median(angles)), ('share_views_without_resting_facet', nol / float(nviews)),
                        ('median_ape_P_rho0_pct', median(apes0)), ('median_ape_P_rho_pct', median(apes))):
            r = one(idx, ('T5', ctx, c, stat, '', ''))
            g.num(('T5', c, stat), v, fl(r['value']) if r else None, STAT_ATOL)


# ------------------------------------------------------------------------------------------------ printed tables
def md_sections(text):
    secs, cur = [], None
    for ln in text.split('\n'):
        if ln.startswith('### '):
            cur = {'title': ln[4:], 'lines': []}
            secs.append(cur)
        elif cur is not None:
            cur['lines'].append(ln)
    return secs


def md_rows(lines):
    rows = []
    for ln in lines:
        if ln.startswith('|'):
            cells_ = [c.strip() for c in ln.strip().strip('|').split('|')]
            if all(re.fullmatch(r'-+', c) for c in cells_):
                continue
            rows.append(cells_)
    return rows


NUM = r'(-?\d+\.\d+)'
RE_CI = re.compile(r'^' + NUM + r' \[' + NUM + r', ' + NUM + r'\]$')
RE_CIW = re.compile(r'^' + NUM + r' \[' + NUM + r', ' + NUM + r'\] (better|worse|no difference)$')
RE_PAIR = re.compile(r'^' + NUM + r' / ' + NUM + r'$')
RE_N = re.compile(r'^(\d+) / (\d+)$')


class Printed:
    """counts of printed numbers; exact = the string equals the stored value formatted with the printed number of decimals."""
    def __init__(self, g):
        self.g = g
        self.exact = 0
        self.tie = 0

    def num(self, key, printed, stored):
        g = self.g
        d = len(printed.split('.')[1]) if '.' in printed else 0
        if stored is None:
            g.n += 1
            g._bad(key, 'a stored value', printed)
            return
        fmt = '%.*f' % (d, stored)
        p = float(printed)
        g.n += 1
        g.maxabs = max(g.maxabs, abs(p - stored))
        if fmt == printed or (float(fmt) == 0.0 and p == 0.0):
            self.exact += 1
        elif abs(p - stored) <= 0.5 * 10 ** (-d) + 1e-12:
            self.tie += 1
        else:
            g._bad(key, fmt, printed, abs(p - stored))

    def eq(self, key, exp, got):
        self.g.eq(key, exp, got)


def stored_triple(idx, ctx, A, stat, s):
    r = one(idx, ('score', ctx, A, stat, s, ''))
    if r is None:
        return None
    return fl(r['value']), fl(r['lo']), fl(r['hi'])


def check_ladder_row(P, idx, ctx, cells_, has_declared, R, stats):
    A = PRINT_ARM.get(cells_[0], cells_[0])
    key = ('row', ctx, cells_[0])
    m = RE_N.match(cells_[1])
    if not m:
        P.eq(key + ('n unparsable',), 'n / n', cells_[1])
        return
    for s, sv in zip(SENS, m.groups()):
        r = one(idx, ('score', ctx, A, 'n', s, ''))
        P.eq(key + ('n', s), str(int(float(r['value']))) if r else None, sv)
    for col, s in ((2, 'ip'), (3, 'v3b')):
        mm = RE_CI.match(cells_[col])
        t = stored_triple(idx, ctx, A, 'median_ape_pct', s)
        if not mm or t is None:
            P.eq(key + ('median', s), 'x [lo, hi]', cells_[col])
            continue
        for nm, pv, sv in zip(('value', 'lo', 'hi'), mm.groups(), t):
            P.num(key + ('median', s, nm), pv, sv)
    mm = RE_CI.match(cells_[4])
    t = stored_triple(idx, ctx, A, 'score_pct', '')
    if not mm or t is None:
        P.eq(key + ('score',), 'x [lo, hi]', cells_[4])
    else:
        for nm, pv, sv in zip(('value', 'lo', 'hi'), mm.groups(), t):
            P.num(key + ('score', nm), pv, sv)
    mm = RE_PAIR.match(cells_[5])
    if not mm:
        P.eq(key + ('signed',), 'a / b', cells_[5])
    else:
        for s, pv in zip(SENS, mm.groups()):
            r = one(idx, ('score', ctx, A, 'signed_median_pct', s, ''))
            P.num(key + ('signed', s), pv, fl(r['value']) if r else None)
    for col, ref in ((6, 'ref:BL'), (7, 'ref:plane'), (8, 'ref:S_ext'), (9, 'ref:S_fuse')):
        txt = cells_[col]
        r = one(idx, ('paired', ctx, A, 'score_difference_points', '', ref))
        if A == ref:
            P.eq(key + ('self reference', ref), '-', txt)
            continue
        if txt == '-' or r is None:
            P.eq(key + ('paired', ref), 'a value' if r is not None else '-', txt)
            continue
        mm = RE_CIW.match(txt)
        if not mm:
            P.eq(key + ('paired unparsable', ref), 'x [lo, hi] word', txt)
            continue
        for nm, pv, sv in zip(('value', 'lo', 'hi'), mm.groups()[:3], (fl(r['value']), fl(r['lo']), fl(r['hi']))):
            P.num(key + ('paired', ref, nm), pv, sv)
        P.eq(key + ('paired word', ref), r['word'], mm.group(4))
    if has_declared and len(cells_) >= 12:
        sc = fl(one(idx, ('score', ctx, A, 'score_pct', '', ''))['value'])
        decl, verdict = cells_[10], cells_[11]
        P.eq(key + ('declared text',), DECLARED.get(ctx, {}).get(A, ''), decl)
        m2 = re.match(r'^(\d+\.\d+) to (\d+\.\d+)$', decl)
        if m2:
            lo, hi = float(m2.group(1)), float(m2.group(2))
            P.eq(key + ('declared verdict', decl), 'inside' if lo <= sc <= hi else 'outside', verdict)
        elif decl.startswith('close to P_rho'):
            ps = fl(one(idx, ('score', ctx, 'P_rho', 'score_pct', '', ''))['value'])
            P.eq(key + ('declared verdict', decl), 'inside' if abs(sc - ps) <= 1.0 else 'outside', verdict)
        else:
            P.eq(key + ('declared verdict empty',), '', verdict)


def check_step_row(P, idx, ctx, cells_, R):
    key = ('step', ctx, cells_[0])
    m = re.match(r'^(.+) minus (.+)$', cells_[0])
    A, ref = PRINT_ARM.get(m.group(1), m.group(1)), PRINT_ARM.get(m.group(2), m.group(2))
    if (ctx, A) not in R['score'] or (ctx, ref) not in R['score']:
        P.eq(key + ('pair with an undefined arm',), ['-', 'not both arms scored in this context'], cells_[1:3])
        return
    r = one(idx, ('paired', ctx, A, 'score_difference_points', '', ref))
    mm = RE_CI.match(cells_[1])
    if r is None or not mm:
        P.eq(key + ('row',), 'a stored value and x [lo, hi]', (r is not None, cells_[1]))
        return
    for nm, pv, sv in zip(('value', 'lo', 'hi'), mm.groups(), (fl(r['value']), fl(r['lo']), fl(r['hi']))):
        P.num(key + (nm,), pv, sv)
    P.eq(key + ('word',), r['word'], cells_[2])


def cmp_printed(G, S, R, tables_text, I):
    rows, idx = S
    secs = md_sections(tables_text)
    info = {}
    # ---- T1
    P = Printed(G['printed_T1'])
    seen_p, seen_c = [], []
    for sec in secs:
        if not sec['title'].startswith('T1 '):
            continue
        for c_ in md_rows(sec['lines']):
            if len(c_) == 9 and c_[0] in PAIRS:
                p = c_[0]
                seen_p.append(p)
                key = ('T1 pair', p)
                P.eq(key + ('operator',), OPERATOR_NAME[p], c_[1])
                P.eq(key + ('admissible',), 'yes' if p in R['admissible'] else 'no', c_[2])
                for A, cols in (('PO_rho@' + p, (3, 4, 5)), ('P_rho@' + p, (6, 7, 8))):
                    for col, s in ((cols[0], 'ip'), (cols[1], 'v3b')):
                        t = stored_triple(idx, 'C1', A, 'median_ape_pct', s)
                        P.num(key + (A, s), c_[col], t[0] if t else None)
                    mm = RE_CI.match(c_[cols[2]])
                    t = stored_triple(idx, 'C1', A, 'score_pct', '')
                    if not mm or not t:
                        P.eq(key + (A, 'score'), 'x [lo, hi]', c_[cols[2]])
                    else:
                        for nm, pv, sv in zip(('value', 'lo', 'hi'), mm.groups(), t):
                            P.num(key + (A, 'score', nm), pv, sv)
            elif len(c_) == 5 and c_[0] in R['cats']:
                c = c_[0]
                seen_c.append(c)
                key = ('T1 category', c)
                P.eq(key + ('items per sensor',), str(sum(1 for sc in I['scenes'] if I['cat'][sc] == c)), c_[1])
                P.eq(key + ('chosen pair',), R['chosen'][c], c_[2])
                for p, col in (('a', 3), ('b', 4)):
                    r = one(idx, ('T1', 'C1', c, 'po_score_other_categories@' + p, '', ''))
                    P.num(key + ('score', p), c_[col], fl(r['value']) if r else None)
        for ln in sec['lines']:
            m = re.match(r'^Held-out categories that chose pair a: (\d+); pair b: (\d+) ', ln)
            if m:
                P.eq(('T1 chose line',), (str(sum(1 for c in R['cats'] if R['chosen'][c] == 'a')),
                                            str(sum(1 for c in R['cats'] if R['chosen'][c] == 'b'))), m.groups())
            m = re.match(r'^PO_rho at the chosen pairs \(C1\): median ip ' + NUM + r', median v3b ' + NUM + r', score ' + NUM + r' \[' + NUM + r', ' + NUM + r'\]', ln)
            if m:
                t_ip = stored_triple(idx, 'C1', 'PO_rho', 'median_ape_pct', 'ip')
                t_v3 = stored_triple(idx, 'C1', 'PO_rho', 'median_ape_pct', 'v3b')
                t_sc = stored_triple(idx, 'C1', 'PO_rho', 'score_pct', '')
                P.num(('T1 PO_rho chosen line', 'ip'), m.group(1), t_ip[0])
                P.num(('T1 PO_rho chosen line', 'v3b'), m.group(2), t_v3[0])
                for nm, pv, sv in zip(('score', 'lo', 'hi'), m.groups()[2:], t_sc):
                    P.num(('T1 PO_rho chosen line', nm), pv, sv)
    G['coverage'].eq(('printed T1 pair rows',), list(PAIRS), sorted(seen_p))
    G['coverage'].eq(('printed T1 category rows',), R['cats'], sorted(seen_c))
    info['T1'] = (P.exact, P.tie)
    # ---- T2, T3, T4 and T7
    for sec in secs:
        t = sec['title']
        m = re.match(r'^(T2|T3|T4|T7)\b', t)
        if not m:
            continue
        tab = m.group(1)
        if tab == 'T2':
            ctx = 'C1'
        elif tab == 'T3':
            ctx = 'C2'
        elif tab == 'T4':
            ctx = 'C3'
        else:
            mc = re.search(r'\b(C1|C2|C3)\b', t)
            ctx = mc.group(1)
        P = Printed(G['printed_' + tab])
        n_main = n_step = 0
        seen_rows, seen_steps = [], []
        for c_ in md_rows(sec['lines']):
            if len(c_) in (10, 12) and c_[0] != 'arm':
                if RE_N.match(c_[1]):
                    check_ladder_row(P, idx, ctx, c_, len(c_) == 12, R, info)
                elif c_[1] == 'not defined in this context':
                    A_ = PRINT_ARM.get(c_[0], c_[0])
                    P.eq(('undefined row', ctx, c_[0], 'arm is undefined in the recomputation'), True, (ctx, A_) not in R['score'])
                    P.eq(('undefined row', ctx, c_[0], 'other cells'), ['-'] * 8, c_[2:10])
                else:
                    P.eq(('row', ctx, c_[0], 'second cell'), 'n / n', c_[1])
                n_main += 1
                seen_rows.append(c_[0])
            elif len(c_) == 3 and ' minus ' in c_[0]:
                check_step_row(P, idx, ctx, c_, R)
                seen_steps.append(c_[0])
                n_step += 1
        kind = 'T7' if tab == 'T7' else 'T2'
        G['coverage'].eq(('printed rows of %s %s' % (tab, ctx),), sorted(EXPECT_ROWS[kind]), sorted(seen_rows))
        G['coverage'].eq(('printed step rows of %s %s' % (tab, ctx),), sorted(EXPECT_STEPS[kind]), sorted(seen_steps))
        if tab == 'T7':
            for ln in sec['lines']:
                m2 = re.match(r'^Median over the rows of 100 x \(PF1 / PF0 - 1\): pooled ' + NUM + r' %, ip ' + NUM + r' %, v3b ' + NUM +
                              r' %; declared: .*: (inside|outside)\.', ln)
                if m2:
                    pooled = fl(one(idx, ('T7', ctx, 'PF1/PF0', 'median_change_pct_pooled', '', ''))['value'])
                    P.num(('T7 median-change line', ctx, 'pooled'), m2.group(1), pooled)
                    for s, gv in zip(SENS, (m2.group(2), m2.group(3))):
                        P.num(('T7 median-change line', ctx, s), gv, fl(one(idx, ('T7', ctx, 'PF1/PF0', 'median_change_pct', s, ''))['value']))
                    P.eq(('T7 median-change line verdict', ctx), 'inside' if -9.0 <= pooled <= -6.0 else 'outside', m2.group(4))
        info.setdefault(tab, []).append((ctx, n_main, n_step, P.exact, P.tie))
    return info


# ------------------------------------------------------------------------------------------------ the whole comparison
def run_comparisons(paths, R, I, tables_text_override=None):
    G = new_groups()
    n_items = cmp_volumes(G, paths['items_csv'], R, I)
    n_loco = cmp_loco(G, paths['loco_csv'], R)
    S = load_cells_csv(paths['cells_csv'])
    cmp_scores(G, S, R)
    n_paired, miss = cmp_paired(G, S, R)
    iv = cmp_words_intervals(G, S)
    rc = cmp_t0_t1_t7(G, S, R, I)
    with open(paths['tables_md']) as f:
        text = f.read()
    cmp_t9(G, S, R, text)
    cmp_t5_t6(G, S, R, I)
    pinfo = cmp_printed(G, S, R, text, I)
    # self-check of the cell files against the declaration (extra)
    g = G['cellfile_selfcheck']
    for nm, p, stored, mine in R['selfcheck']:
        g.num((nm, p), mine, stored, 0.0, 1e-9)
    info = {'n_items_rows': n_items, 'n_loco_rows': n_loco, 'n_paired_rows': n_paired, 'paired_missing': miss[:20],
            'intervals': iv, 'receipts': rc, 'printed': {k: v for k, v in pinfo.items()}, 'n_cells_rows': len(S[0])}
    return G, info


# ------------------------------------------------------------------------------------------------ tamper test
def rewrite_csv(src, dst, locate, change):
    with open(src, newline='') as f:
        rows = list(csv.reader(f))
    head = rows[0]
    done = None
    for i in range(1, len(rows)):
        if locate(head, rows[i]):
            done = (i + 1, change(head, rows[i]))
            break
    if done is None:
        raise SystemExit('tamper: row not found in ' + src)
    with open(dst, 'w', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows(rows)
    return done


def tamper_tests(paths, R, I, base_keys):
    td = os.path.join(CFG['scratch'], 'tamper')
    os.makedirs(td, exist_ok=True)
    probes = []

    def run(name, official, changes, new_paths, expect_groups):
        G, _ = run_comparisons(new_paths, R, I)
        new = {}
        for gname, gr in G.items():
            add = sorted(gr.keys - base_keys[gname])
            if add:
                new[gname] = add
        n_new = sum(len(v) for v in new.values())
        detected = all(gname in new for gname in expect_groups)
        probes.append({'name': name, 'official': official, 'changes': changes, 'new_mismatches_by_group': new,
                       'n_new': n_new, 'expected_groups': list(expect_groups), 'detected': bool(detected)})

    cc, ic, lc, tc = (os.path.join(td, n) for n in ('cells_t1.csv', 'items_t1.csv', 'loco_t3.csv', 'tables_t4.md'))
    # probe 1 (the brief's tamper test): two values, one in a copy of items.csv and one in a copy of cells.csv
    def loc_items(h, r):
        return r[h.index('context')] == 'C1' and r[h.index('sensor')] == 'ip' and r[h.index('scene')] == 's998000' and r[h.index('arm')] == 'P_rho@a'

    def chg_items(h, r):
        j = h.index('volume_ml')
        old = r[j]
        r[j] = repr(float(old) * 1.0001)
        return {'file': 'items.csv', 'column': 'volume_ml', 'old': old, 'new': r[j], 'key': 'C1 ip s998000 P_rho@a'}
    li = rewrite_csv(paths['items_csv'], ic, loc_items, chg_items)

    def loc_cells(h, r):
        return r[h.index('table')] == 'score' and r[h.index('context')] == 'C1' and r[h.index('arm')] == 'P_rho' \
            and r[h.index('statistic')] == 'median_ape_pct' and r[h.index('sensor')] == 'ip'

    def chg_cells(h, r):
        j = h.index('value')
        old = r[j]
        r[j] = repr(float(old) + 0.0005)
        return {'file': 'cells.csv', 'column': 'value', 'old': old, 'new': r[j], 'key': 'score C1 P_rho median_ape_pct ip'}
    lcl = rewrite_csv(paths['cells_csv'], cc, loc_cells, chg_cells)
    p1 = dict(paths)
    p1['items_csv'], p1['cells_csv'] = ic, cc
    run('T1 two values: items.csv volume of C1 ip s998000 P_rho@a (x 1.0001) and cells.csv median APE of C1 P_rho ip (+0.0005)', True,
        [{'line_in_copy': li[0], **li[1]}, {'line_in_copy': lcl[0], **lcl[1]}], p1, ('volumes', 'medians_scores'))
    # probe 2 (extra): a word of cells.csv flipped
    cw = os.path.join(td, 'cells_t2.csv')

    def loc_word(h, r):
        return r[h.index('table')] == 'paired' and r[h.index('context')] == 'C1' and r[h.index('arm')] == 'P_rho' \
            and r[h.index('ref')] == 'ref:S_ext'

    def chg_word(h, r):
        j = h.index('word')
        old = r[j]
        r[j] = 'worse'
        return {'file': 'cells.csv', 'column': 'word', 'old': old, 'new': 'worse', 'key': 'paired C1 P_rho vs ref:S_ext'}
    lw = rewrite_csv(paths['cells_csv'], cw, loc_word, chg_word)
    p2 = dict(paths)
    p2['cells_csv'] = cw
    run('T2 (extra) one word of cells.csv flipped (better -> worse)', False, [{'line_in_copy': lw[0], **lw[1]}], p2, ('words',))
    # probe 3 (extra): a kappa of loco.csv
    def loc_loco(h, r):
        return r[h.index('context')] == 'C1' and r[h.index('category')] == 'apple' and r[h.index('sensor')] == 'ip' \
            and r[h.index('quantity')] == 'kappa' and r[h.index('pair')] == 'a'

    def chg_loco(h, r):
        j = h.index('value')
        old = r[j]
        r[j] = repr(float(old) + 1e-6)
        return {'file': 'loco.csv', 'column': 'value', 'old': old, 'new': r[j], 'key': 'C1 apple ip kappa a'}
    ll = rewrite_csv(paths['loco_csv'], lc, loc_loco, chg_loco)
    p3 = dict(paths)
    p3['loco_csv'] = lc
    run('T3 (extra) one kappa of loco.csv (+1e-6)', False, [{'line_in_copy': ll[0], **ll[1]}], p3, ('constants_pairs',))
    # probe 4 (extra): a printed number of tables.md (T2, row P_rho, median ip: last digit + 1)
    with open(paths['tables_md']) as f:
        lines = f.read().split('\n')
    in_t2, changed = False, None
    for i, ln in enumerate(lines):
        if ln.startswith('### '):
            in_t2 = ln.startswith('### T2 ')
        if in_t2 and ln.startswith('| P_rho |'):
            parts = ln.split('|')
            m = re.match(r'^ (-?\d+\.\d+)( \[.*)$', parts[3])
            old = parts[3]
            parts[3] = ' %.1f%s' % (float(m.group(1)) + 0.1, m.group(2))
            lines[i] = '|'.join(parts)
            changed = {'file': 'tables.md', 'line': i + 1, 'cell': 'T2 row P_rho, median ip', 'old': old.strip(), 'new': parts[3].strip()}
            break
    with open(tc, 'w') as f:
        f.write('\n'.join(lines))
    p4 = dict(paths)
    p4['tables_md'] = tc
    run('T4 (extra) one printed number of tables.md (T2, P_rho, median ip, +0.1)', False, [changed], p4, ('printed_T2',))
    return probes


MUTATIONS = (
    ('delta_unit', 'the repair constant delta read as 10 micrometres per unit instead of 1 mm (a unit error in the repaired arms)'),
    ('truth_unit', 'true volume converted from mL to m^3 with 1e-3 instead of 1e-6 (a unit error in kappa and the PO arms)'),
    ('blend_linear', 'PB075 as the linear blend 0.75 P_rho + 0.25 carve (the form slip of note A3.3 point 3)'),
    ('ext_no_sqrt', 'P_ext with s_i = (h99 ratio)(L ratio) instead of its square root (a formula error)'),
    ('views_mean', 'P_rho with the mean over the views of rho instead of the median (a formula error)'),
    ('kappa_leak', 'kappa and kappa_d fitted on all categories including the held-out one (a leak error)'),
    ('rule_margin_0', 'pair choice without the 0.3-point rule: the smallest score wins (a rule error)'),
)


def mutation_tests(I, paths):
    """Power of the check: inject one deliberate error at a time into MY recomputation and count what the comparison with the
    scorer's files then reports (volumes of items.csv, key columns, scores and paired points of cells.csv)."""
    global MUT
    out = []
    for name, what in MUTATIONS:
        MUT = name
        try:
            Rm = recompute(I)
            G = new_groups()
            cmp_volumes(G, paths['items_csv'], Rm, I)
            S = load_cells_csv(paths['cells_csv'])
            cmp_scores(G, S, Rm)
            cmp_paired(G, S, Rm)
            arms = set()
            for k in G['volumes'].keys:
                m = re.search(r", '([^']*)'\)$", k)
                if m:
                    arms.add(m.group(1))
            out.append({'mutation': name, 'what': what, 'volumes_compared': G['volumes'].n, 'volume_mismatches': G['volumes'].nmis,
                        'key_column_mismatches': G['volume_keys'].nmis, 'score_mismatches': G['medians_scores'].nmis,
                        'paired_mismatches': G['paired_points'].nmis, 'n_arms_with_a_volume_mismatch': len(arms),
                        'arms_with_a_volume_mismatch': sorted(arms)[:40],
                        'detected': bool(G['volumes'].nmis + G['volume_keys'].nmis + G['medians_scores'].nmis > 0)})
        finally:
            MUT = None
    return out


# ------------------------------------------------------------------------------------------------ report
READINGS = [
    'M1 delta (A3.1): the median runs over the finite values of T3_mm - sd_top_med_mm of the items of the other categories; r2a/items.csv has non-finite sd_top_med_mm in %(nonfin)d rows (a gap of the declaration, filled by dropping the item).',
    'M2 error measures (D8): APE = 100 |V - V_true| / V_true; signed error = 100 (V - V_true) / V_true; score = the larger of the two sensors\' medians; medians of an even count = mean of the two middle values; p90 (extra) = linear interpolation between order statistics.',
    'M3 PB075 (A3.3 point 3): the log-blend exp(0.75 ln V + 0.25 ln V_carve) with V_carve = the row arm carve|stock; the form is not taken from any code: setup check (c) compares it with MAIN\'s blend row.',
    'M4 pair choice (D6, A3.3 point 4, A3.4 point 5): admissible pairs (the receipts: %(adm)s), score = larger of the two sensors\' medians of the APE of PO_rho over the items of the other categories (C1), the earliest pair with score <= best + 0.3 wins (boundary taken as inclusive; smallest margin of any decision to the 0.3 threshold over the folds: %(gap)s points); the map is made once in C1 and applied in every context (status of the scoring, R4).',
    'M5 constants (D5, A3.1, R4): kappa = median of true volume (m^3) / V_env (m^3) over the items of the other categories, per sensor and pair, inside the context; kappa_d on V_env + delta x A_P with the delta of the same fold; delta in mm = median of T3_mm - sd_top_med_mm for the same sensor, rung and mask source.',
    'M6 views (D5): usable views = views without an `error` key; rho = V(M) / V_env(M) recomputed from vol = local_vol_m3 x s0^3 and the stored V_env (the stored rho is cross-checked in the self-check group); medians over the views.',
    'M7 arms not defined in a context (R2): an arm whose volume is empty in every row of the context is not scored (C3: the six arms of PF_lev and P_rho_f, no fused column at rung NP).',
    'M8 P_rho_f at a pair = V_env(P)[pair] x V1 / V_env(fused column)[pair] (D7), from fusion.PF_lev[pair].v1_ml and .column.V_env_m3; PF_lev at a pair = fusion.PF_lev[pair].v1_ml; unsuffixed fusion arms at the chosen pair.',
    'M9 ratios of the sensitivity arms: pair a only; c1.5mm and c3mm use scan bmax_1.5 / bmax_3 with the sens blocks of the largest-facet variant and of the true shape; nearest uses the nearest-facet stats of pair a.',
]


def fmt(x, nd=3):
    if x is None:
        return 'n/a'
    return ('%.' + str(nd) + 'g') % x


def write_reports(G, info, R, I, probes, muts, setup, selftest_worst, modules_outside, t_info):
    L = []
    A = L.append
    A('R3d independent check of the numbers of the stage-3 scoring (track PAR/recon)')
    A('script: results/par_recon/scripts/r3_indep.py (standard library only; no module of this repository imported; modules loaded from outside the stdlib: %s)' % (modules_outside if modules_outside else 'none'))
    A('written from: docs/RECON_MOMENT.md (D5, D6, D8, 0.7, A3.1, A3.3, A3.4), the cell-file schema, the readings in the status of the scoring worker. The scorer\'s source, tests and scratch were not opened.')
    A('')
    A('INPUTS (hashes computed by this run; the cell-file digest and the other two are compared with the scorer\'s inputs.json)')
    for k, v in setup['inputs'].items():
        A('  %-34s %s' % (k, v))
    A('')
    A('SUMMARY per group: values compared | mismatches | largest absolute difference | largest relative difference | tolerance')
    order = ['volumes', 'volume_keys', 'medians_scores', 'paired_points', 'p90_extra', 'constants_pairs', 'words', 'interval_order', 't9',
             'printed_T1', 'printed_T2', 'printed_T3', 'printed_T4', 'printed_T7', 'coverage', 'receipts', 'cellfile_selfcheck', 'extra_T5_T6']
    extras = ('p90_extra', 'receipts', 'cellfile_selfcheck', 'extra_T5_T6')
    for k in order:
        g = G[k]
        A('  %-20s %7d | %5d | %-10s | %-10s | %s   [%s]' % (k, g.n, g.nmis, fmt(g.maxabs), fmt(g.maxrel), g.tol, g.what))
    A('  the brief\'s groups: (1) volumes = volumes + volume_keys; (2) medians and scores = medians_scores + paired_points (p90_extra is an extra); (3) constants and pairs = constants_pairs;')
    A('  (4) words and T9 = words + interval_order + t9; (5) printed tables = printed_T1 + T2 + T3 + T4 + T7; coverage = row-set checks (nothing missing, nothing extra); extras = p90, receipts, cell-file self-check.')
    tot_n = sum(G[k].n for k in order if k not in extras)
    tot_m = sum(G[k].nmis for k in order if k not in extras)
    A('  total over the brief\'s groups and coverage: %d values compared, %d mismatches; extras (p90, receipts, cell-file self-check, T5/T6a/T6b): %d compared, %d mismatches'
      % (tot_n, tot_m, sum(G[k].n for k in extras), sum(G[k].nmis for k in extras)))
    A('')
    A('DETAIL')
    A('  volumes: %d rows of items.csv: %d numeric volumes compared against the recomputation, %d rows with an undefined volume on both sides; %d key-column checks (pair, n_views, true volume, category, celltag, masks, rung, ids)'
      % (info['n_items_rows'], G['volumes'].n - G['volumes'].both_undefined, G['volumes'].both_undefined, G['volume_keys'].n))
    A('  scores: %d scored (context, arm) pairs: %s' % (sum(len(v) for v in R['arms_scored'].values()), {k: len(v) for k, v in R['arms_scored'].items()}))
    A('  paired rows in cells.csv: %d; (arm x main reference) rows missing: %d' % (info['n_paired_rows'], len(info['paired_missing'])))
    iv = info['intervals']
    A('  intervals: %d intervals in cells.csv; lower > upper in %d; for the %d score / median / paired intervals the point value lies outside its bootstrap interval in %d (reported, not a mismatch)'
      % (iv['n_intervals'], iv['lo_gt_hi'], iv['point_checked'], iv['point_outside']))
    A('  chosen pairs: %s of the %d held-out categories chose a, %s chose b; smallest margin of any decision to the 0.3 threshold over the folds: %s points'
      % (sum(1 for c in R['cats'] if R['chosen'][c] == 'a'), len(R['cats']), sum(1 for c in R['cats'] if R['chosen'][c] == 'b'), fmt(min(v for v in R['boundary_gap'].values() if v is not None))))
    pr = info['printed']
    A('  printed tables, per table and context as (context, main rows, step rows, printed numbers equal to the stored value formatted as printed, numbers equal only up to a half-unit tie): %s'
      % json.dumps({k: v for k, v in pr.items() if k != 'T1'}))
    A('  printed T1 as (printed numbers equal to the stored value formatted as printed, half-unit ties): %s' % (pr.get('T1'),))
    A('')
    A('SETUP CHECKS')
    for s in setup['lines']:
        A('  ' + s)
    A('  self-test of my median / percentile helpers against the library: largest difference %s' % fmt(selftest_worst))
    A('')
    A('READINGS USED WHERE THE DECLARATION IS SILENT (each is a reading; a mismatch below is judged against the declaration, not against these readings)')
    for s in READINGS:
        A('  ' + s % {'nonfin': I['r2a_nonfinite'], 'adm': R['admissible'], 'gap': fmt(min(v for v in R['boundary_gap'].values() if v is not None))})
    A('')
    A('MISMATCHES (first 40 per group; every mismatch is listed in indep_check.json up to 400 per group)')
    any_m = False
    for k in order:
        g = G[k]
        if g.nmis:
            any_m = True
            A('  [%s] %d mismatches' % (k, g.nmis))
            for key, e, f_, d in g.mis[:40]:
                A('    %s | expected %s | found %s | diff %s' % (key, e, f_, d))
    if not any_m:
        A('  none')
    A('')
    A('TAMPER TEST (copies in %s/tamper; the originals are untouched)' % CFG['scratch'])
    for pb in probes:
        A('  %s%s' % ('[brief] ' if pb['official'] else '[extra] ', pb['name']))
        for ch in pb['changes']:
            A('      changed: %s' % json.dumps(ch))
        A('      new mismatches reported by the script: %d in groups %s; expected groups %s; detected: %s' % (pb['n_new'], sorted(pb['new_mismatches_by_group']), pb['expected_groups'], pb['detected']))
        for gname, ks in pb['new_mismatches_by_group'].items():
            for k_ in ks[:3]:
                A('        %s: %s' % (gname, k_))
    A('')
    A('MUTATION TEST OF THE CHECK (extra: one deliberate error at a time in MY recomputation; the comparison with the scorer\'s files must then report mismatches, otherwise the check could not see that class of error)')
    for mt in muts:
        A('  %-13s %s' % (mt['mutation'], mt['what']))
        A('      volume mismatches %d of %d, key-column mismatches %d, score mismatches %d, paired-point mismatches %d, arms with a volume mismatch %d; detected: %s'
          % (mt['volume_mismatches'], mt['volumes_compared'], mt['key_column_mismatches'], mt['score_mismatches'], mt['paired_mismatches'],
             mt['n_arms_with_a_volume_mismatch'], mt['detected']))
    A('')
    A('NOT CHECKED (and why)')
    for s in setup['not_checked']:
        A('  ' + s)
    with open(CFG['out_txt'], 'w') as f:
        f.write('\n'.join(L) + '\n')
    J = {
        'script': 'results/par_recon/scripts/r3_indep.py',
        'imports_outside_stdlib': modules_outside,
        'inputs': setup['inputs'],
        'groups': {k: {'what': G[k].what, 'tolerance': G[k].tol, 'compared': G[k].n, 'mismatches': G[k].nmis,
                       'both_undefined': G[k].both_undefined, 'max_abs_diff': G[k].maxabs, 'max_rel_diff': G[k].maxrel,
                       'mismatch_list': G[k].mis} for k in order},
        'intervals': {k: v for k, v in iv.items() if k != 'point_outside_list'},
        'point_outside_interval_examples': iv['point_outside_list'],
        'setup_checks': setup['lines'],
        'readings': [s % {'nonfin': I['r2a_nonfinite'], 'adm': R['admissible'], 'gap': fmt(min(v for v in R['boundary_gap'].values() if v is not None))} for s in READINGS],
        'chosen_pair': R['chosen'],
        'boundary_gap_points': {k: jsafe(v) for k, v in R['boundary_gap'].items()},
        'scored_arms': {k: len(v) for k, v in R['arms_scored'].items()},
        'tamper': probes,
        'mutation_tests': muts,
        'not_checked': setup['not_checked'],
        'printed_info': pr,
    }
    with open(CFG['out_json'], 'w') as f:
        json.dump(J, f, indent=1, sort_keys=True)
        f.write('\n')
    return L


# ------------------------------------------------------------------------------------------------ main
def main():
    worst = selftest()
    I = load_inputs()
    R = recompute(I)
    paths = {k: CFG[k] for k in ('items_csv', 'cells_csv', 'loco_csv', 'tables_md')}
    G, info = run_comparisons(paths, R, I)
    # ---- setup checks
    setup = {'lines': [], 'inputs': {}, 'not_checked': []}
    sl = setup['lines']
    with open(CFG['inputs_json']) as f:
        rec = json.load(f)
    setup['inputs']['rows file sha256 (not copied)'] = I['rows_sha256']
    setup['inputs']['r2a items.csv sha256'] = I['r2a_sha256']
    setup['inputs']['cell-file digest (my canonical-JSON reading)'] = I['cell_digest_variants']['join_newline']
    for nm in ('items_csv', 'cells_csv', 'loco_csv', 'tables_md'):
        setup['inputs']['%s sha256' % nm] = sha256_file(CFG[nm])
    sl.append('(a) cell files found: %d of %d expected; missing: %s' % (len(I['cells']), 276, I['cells_missing'][:5]))
    sl.append('(b) input digests against inputs.json: rows file %s; r2a items.csv %s; cell-file digest %s'
              % ('equal' if rec['rows_file']['sha256'] == I['rows_sha256'] else 'DIFFERENT',
                 'equal' if rec['r2a_items']['sha256'] == I['r2a_sha256'] else 'DIFFERENT',
                 'equal' if rec['cell_files_digest_sha256'] in I['cell_digest_variants'].values() else 'not reproduced (my canonicalisation of the JSON may differ from the scorer\'s)'))
    # blend form from MAIN's own blend row (the form is read off the data, not from any code)
    worst_log, worst_lin, nb = 0.0, 0.0, 0
    cmax_v = 0.0
    for (tg, sc, arm), v in I['refvol'].items():
        if arm != 'blend|w0.75' or tg.endswith('_P_gt_stock'):
            continue
        pl, cv = I['refvol'][(tg, sc, 'plane|stock')], I['refvol'][(tg, sc, 'carve|stock')]
        worst_log = max(worst_log, abs(blend(pl, cv) - v) / v)
        worst_lin = max(worst_lin, abs(0.75 * pl + 0.25 * cv - v) / v)
        nb += 1
        vc, vp = I['vcarve'][(tg, sc)]
        cmax_v = max(cmax_v, abs(vc - cv), abs(vp - pl))
    sl.append('(c) MAIN\'s blend row against the log-blend exp(0.75 ln plane + 0.25 ln carve): largest relative difference %s over %d rows (the linear form: %s); carve and plane arms against the v_carve / v_plane columns: largest difference %s mL'
              % (fmt(worst_log), nb, fmt(worst_lin), fmt(cmax_v)))
    sl.append('(d) item rows: %d duplicate (celltag, scene, arm) keys (%d with different values); %d scenes with inconsistent truth; item ids per scene: %s'
              % (I['rows_dup'], I['rows_dup_diff'], I['rows_truth_inconsistent'], sorted(set(len(v) for v in I['ids'].values()))))
    bad_scene = [sc for sc in I['scenes'] if sc.startswith('c2_') or (sc[1:].isdigit() and 996000 <= int(sc[1:]) <= 997999)]
    sl.append('(e) scenes: %d; scenes in the forbidden range s996000-s997999 or with prefix c2_: %d (the cell files and rows are DEV only); first and last scene %s %s'
              % (len(I['scenes']), len(bad_scene), I['scenes'][0], I['scenes'][-1]))
    sl.append('(f) admissible pairs in the receipts: %s (variants over the cell files: %s)' % (R['admissible'], R['admissible_variants']))
    sl.append('(g) r2a groups hold the same scenes as the cell files: %s; r2a rows with a non-finite T3 or sd_top_med: %d' % (R['r2a_scenes_ok'], I['r2a_nonfinite']))
    sl.append('(h) recomputed quantities: %d base items, %d volumes, %d scored (context, arm) pairs; arms with partial gaps (not scored): %s'
              % (R['base_keys'], len(R['vol']), sum(len(v) for v in R['arms_scored'].values()), {k: v for k, v in R['arms_partial'].items() if v}))
    sl.append('(i) views: usable views per cell min %d, max %d; cells below the minimum of %d views: %d'
              % (min(len(usable_views(d)) for d in I['cells'].values()), max(len(usable_views(d)) for d in I['cells'].values()), MIN_VIEWS,
                 sum(1 for d in I['cells'].values() if len(usable_views(d)) < MIN_VIEWS)))
    setup['not_checked'] = [
        'bootstrap intervals (lo, hi) of scores, medians and paired differences: the scorer\'s random draws are not available; only lower <= upper, the position of the point value, the words and T9 derived from the stored intervals are checked.',
        'the printed T0, T5, T6 and T8 tables (not in the brief\'s list): the stored numbers behind T0 (delta and kappa summaries, receipts, arms scored), T5, T6a and T6b are recomputed and compared as extras (group extra_T5_T6; definitions read off the printed headers), and the sensitivity ARMS of T8 are recomputed and compared as volumes and scores; the printed rounding of T0, T5, T6 and T8 is not compared.',
        'the gates G1 to G5 of the stage (identity to MAIN\'s rows, analytic shapes, leak, rerun) are the scorer\'s; here only the T0 receipts are recomputed from the cell files.',
        'the content of the cell files (geometry, meshes, visibility) is taken as given: this check recomputes everything downstream of the cell files, and cross-checks the stored rho, vol_m3 and extent_matched_ml in them.',
        'the carve volume and all reference arms are read from MAIN\'s item rows; their correctness (G3) is the scorer\'s gate.',
    ]
    # ---- tamper test
    base_keys = {k: set(g.keys) for k, g in G.items()}
    probes, muts = [], []
    if DO_TAMPER:
        probes = tamper_tests(paths, R, I, base_keys)
        muts = mutation_tests(I, paths)
    mods = sorted(n for n, m in sys.modules.items() if getattr(m, '__file__', None)
                  and not (m.__file__.startswith('/usr/lib/python3') or m.__file__.startswith('/usr/local/lib/python3.10/lib-dynload')
                           or m.__file__ == os.path.abspath(__file__)))
    write_reports(G, info, R, I, probes, muts, setup, worst, mods, info)
    tot = sum(G[k].nmis for k in G)
    print('done: %d groups, %d mismatches in total; tamper probes: %s; mutations: %s'
          % (len(G), tot, [(p['name'][:8], p['n_new'], p['detected']) for p in probes],
             [(m['mutation'], m['volume_mismatches'], m['score_mismatches'], m['detected']) for m in muts]))


if __name__ == '__main__':
    main()
