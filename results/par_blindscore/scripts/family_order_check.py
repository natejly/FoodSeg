"""Which orders of the family clusters reproduce ALL official family-clustered numbers of a summary (B2)?

The family-clustered bootstrap draws cluster indices; the order in which the clusters are numbered decides which cluster a draw refers to.  The
scorer numbers the clusters in the sorted order of the family names.  This script tries every order of the clusters (5! = 120 for the five
validation families) and counts, for each, how many of the draw-dependent official values (interval ends and p-values: 9 absolute medians,
8 contrasts x 3 metrics) it reproduces to 1e-9.

usage (from the work directory):
  python results/par_blindscore/scripts/family_order_check.py --rows <validation rows dir> --official results/par_blindscore/val/official_summary.json
"""
import argparse
import importlib.util
import itertools
import json
import os
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--rows", required=True)
ap.add_argument("--official", default=REPO + "/results/par_blindscore/val/official_summary.json")
a = ap.parse_args()

spec = importlib.util.spec_from_file_location("par_blindscore", REPO + "/pipeline/eval/par_blindscore.py")
pb = importlib.util.module_from_spec(spec)
sys.modules["par_blindscore"] = pb
spec.loader.exec_module(pb)
off = json.load(open(a.official))
cfg = pb.Cfg()
T = pb.build_tables(pb.Root(a.rows), cfg)
eng = pb.Engine(cfg.boot, cfg.seed)
MI = pb.metric_table(pb.Cfg(rnri_basis="items"))
V_all = pb.make_view(T, "all")
base = pb.make_family_view(T, V_all)
fam = T.master.family.to_numpy(object)[V_all.items]
names = sorted(set(fam))
if len(names) > 7:
    sys.exit(f"{len(names)} family clusters: {len(names)}! orders are too many to try; this check is for the five validation families")
CON = {"C1": ("FROZEN1", "BASE"), "C2": ("CAP", "BASE"), "C3": ("SEG", "BASE"), "C4": ("FROZEN1", "CAP"), "C5": ("FROZEN1", "SEG"),
       "C6": ("GTM_T2", "GTM_T0"), "C7": ("FROZEN1", "NAM8"), "C9": ("NAM8", "BASE")}
KEYS = {"median_ape_family_clustered": "vol_ape_median", "rnri_exact_family_clustered": "rnri_exact", "rnri_price_family_clustered": "rnri_price"}
arms = off["arms"]


def check(perm):
    code = {nm: perm[i] for i, nm in enumerate(names)}
    cl = np.array([code[f] for f in fam], dtype=np.int64)
    v = pb.View(base.name + "/perm", None, base.items, cl, len(names))
    n_ok = n_all = 0
    for arm in arms:
        r = pb.single(eng, T, v, "vol_ape_median", arm, cfg, MI)
        o = off["absolute"][arm]["median_ape_family_clustered"]
        n_all += 2
        n_ok += int(abs(r.lo - o[1]) < 1e-9) + int(abs(r.hi - o[2]) < 1e-9)
    for cid, (b, a_) in CON.items():
        for okey, m in KEYS.items():
            r = pb.contrast(eng, T, v, m, b, a_, cfg, MI)
            o = off["contrasts"][cid][okey]
            n_all += 3
            n_ok += int(abs(r.lo - o["lo"]) < 1e-9) + int(abs(r.hi - o["hi"]) < 1e-9) + int(abs(r.p - o["p"]) < 1e-9)
    return n_ok, n_all


sorted_perm = tuple(range(len(names)))
res = {perm: check(perm) for perm in itertools.permutations(range(len(names)))}
full = [perm for perm, (k, n) in res.items() if k == n]
print("clusters (sorted order):", names)
print("orders tried", len(res), "| draw-dependent values compared per order", res[sorted_perm][1])
print("orders reproducing every value:", len(full), "| the sorted order reproduces", res[sorted_perm][0], "of", res[sorted_perm][1])
others = sorted(k for perm, (k, n) in res.items() if perm != sorted_perm)
print("best other order reproduces", others[-1], "of", res[sorted_perm][1], "| median over the other orders", int(np.median(others)))
