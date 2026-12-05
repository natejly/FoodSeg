"""Stress test of the blind scorer on PERTURBED copies of the validation rows (synthetic perturbation, no official counterpart).

Why: the validation rows (like the DEV rows) hold no crash cell, no missed item, no sensor-variant root and no S9 root, so those paths of
par_blindscore.py have only been run on tiny hand-made lists.  This script builds, from the 95 real scenes and 9 arms,
  * a perturbed main root: crash cells (written as status pipeline_failure), missed items, one live cell with every item missed,
    one cell absent from the rows; the published per-scene columns are re-derived so that the rows stay consistent;
  * three ways of writing a missed row (blank fields, zeros, the string 'None'): the numbers must not depend on the writer;
  * two sensor-variant roots (v3b_nom, v3b_high: arms BASE and FROZEN1, volumes scaled, scenes left out) and an S9 root (BASE alone);
and checks the scorer's point estimates against a plain numpy computation made from the perturbation itself (never from the CSV text
and never with scorer code).  Nothing here is a result about the validation set.

usage (from the work directory):  python results/par_blindscore/scripts/stress_val_rows.py --rows <validation rows dir> --work <scratch dir>
"""
import argparse
import contextlib
import io
import json
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "pipeline", "eval"))
import par_blindscore as pb  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--rows", required=True)
ap.add_argument("--work", required=True)
ap.add_argument("--seed", type=int, default=20261204)
a = ap.parse_args()
os.makedirs(a.work, exist_ok=True)
rng = np.random.default_rng(a.seed)

IT = pd.read_csv(a.rows + "/rows_items.csv", dtype=str, keep_default_na=False)
SC = pd.read_csv(a.rows + "/rows_scenes.csv", dtype=str, keep_default_na=False)
ARMS = list(dict.fromkeys(IT.arm))
SCENES = sorted(set(IT.scene))
F = lambda s: float(s)  # noqa: E731


# ------------------------------------------------------------------------------------------------ numeric model of every cell
class Cell:
    pass


def model(it, sc):
    """cells[(arm, scene)] with the numeric truth of the cell (original, unperturbed)"""
    cells = {}
    for (arm, scene), g in it.groupby(["arm", "scene"], sort=False):
        s = sc[(sc.arm == arm) & (sc.scene == scene)].iloc[0]
        c = Cell()
        c.arm, c.scene = arm, scene
        c.rows = g.reset_index(drop=True)
        c.sc = s
        c.vg = c.rows.V_g.map(F).to_numpy()
        c.vh = c.rows.V_hat.map(F).to_numpy()
        c.tk = c.rows.true_kcal.map(F).to_numpy()
        c.pk = c.rows.pred_kcal.map(F).to_numpy()
        c.exact = c.rows.exact.map(F).to_numpy()
        c.price = np.maximum(c.rows.price.map(F).to_numpy(), c.exact)
        c.n = len(c.rows)
        # extras: what the published per-scan totals hold beyond the row items (volume and kcal)
        tv = c.vg.sum() * (1.0 + F(s.tot_v_sgn) / 100.0)
        tkk = c.tk.sum() * (1.0 + F(s.tot_k_sgn) / 100.0) if s.tot_k_sgn != "" else 0.0
        c.n_extras = int(F(s.extras))
        c.ev = tv - c.vh.sum()
        c.ek = tkk - c.pk.sum()
        c.kcal_pop = s.kcal_pop in ("1", "True")
        c.kcal_ok = s.kcal_ok in ("1", "True")
        c.crash = False
        c.missed = np.zeros(c.n, bool)
        c.vscale = 1.0
        cells[(arm, scene)] = c
    return cells


def derived(c):
    """published per-scene numbers of a (possibly perturbed) cell, from the numeric truth"""
    sum_vg = c.vg.sum()
    if c.crash:
        return dict(n_items=0, extras=0, tot_v_sgn=-100.0, tot_k_sgn=-100.0, missed_share=1.0, evs=None, found=np.zeros(c.n, bool))
    found = ~c.missed
    vh = c.vh * c.vscale
    tv = (vh[found].sum() + c.ev) / sum_vg
    tkk = (c.pk[found].sum() + c.ek) / c.tk.sum()
    evs = (c.ev / (vh[found].sum() + c.ev)) if (vh[found].sum() + c.ev) > 0 else None
    return dict(n_items=int(found.sum()) + c.n_extras, extras=c.n_extras, tot_v_sgn=100.0 * (tv - 1.0), tot_k_sgn=100.0 * (tkk - 1.0),
                missed_share=float(c.missed.sum()) / c.n, evs=evs, found=found)


def expected(cells, arm, scenes=None):
    """point estimates of the headline statistics of one arm, computed with plain numpy"""
    ape, ex_ok, pr_ok, scan, kscan, extras, msh = [], [], [], [], [], [], []
    crashed = 0
    for scene in (scenes or SCENES):
        c = cells.get((arm, scene))
        if c is None:                                   # absent cell: a crash cell (A19)
            raise KeyError((arm, scene))
        d = derived(c)
        if c.crash:
            crashed += 1
        vh = c.vh * c.vscale
        for i in range(c.n):
            if d["found"][i]:
                ape.append(100.0 * abs(vh[i] / c.vg[i] - 1.0))
                ex_ok.append(c.exact[i] == 1)
                pr_ok.append(c.price[i] == 1)
            else:
                ape.append(100.0)
                ex_ok.append(False)
                pr_ok.append(False)
        scan.append(100.0 if c.crash else abs(d["tot_v_sgn"]))
        if c.kcal_pop:
            kscan.append(100.0 if c.crash else abs(d["tot_k_sgn"]))
        extras.append(0 if c.crash else c.n_extras)
        msh.append(d["missed_share"])
    ape = np.array(ape)
    n_missed = sum(int((~derived(cells[(arm, s)])["found"]).sum()) for s in (scenes or SCENES))
    return {("all", "vol_ape_median"): float(np.median(ape)),
            ("all", "missed_share_items"): n_missed / len(ape),
            ("all", "missed_share_scenes"): float(np.mean(msh)),
            ("all", "crashed_scenes"): float(crashed),
            ("all", "extras_per_scene"): float(np.mean(extras)),
            ("all", "scan_vol_ape_median"): float(np.median(scan)),
            ("all", "rnri_exact"): float(np.mean(ex_ok)),
            ("all", "rnri_price"): float(np.mean(pr_ok)),
            ("kcal_pop", "kcal_scan_ape_median"): float(np.median(kscan))}


# ------------------------------------------------------------------------------------------------ writing a perturbed root
def write_root(path, cells, arms, scenes_by_arm, rep, variant="iphone_v2", crash_blank_totals=False):
    os.makedirs(path, exist_ok=True)
    irows, srows, crows = [], [], []
    for arm in arms:
        for scene in scenes_by_arm[arm]:
            c = cells.get((arm, scene))
            if c is None:
                continue                                  # absent cell: no row at all
            d = derived(c)
            for i in range(c.n):
                r = c.rows.iloc[i].to_dict()
                r["variant"] = variant
                if c.vscale != 1.0 and d["found"][i]:
                    vh = c.vh[i] * c.vscale
                    r["V_hat"] = repr(vh)
                    r["ape"] = repr(100.0 * abs(vh / c.vg[i] - 1.0))
                    r["signed"] = repr(100.0 * (vh / c.vg[i] - 1.0))
                if not d["found"][i]:
                    blank = dict(found="0", row_item="", V_hat="", ape="100.0", signed="-100.0", pred_name="", exact="0", price="0",
                                 pred_kcal="", k_ape="100.0")
                    zero = dict(blank, V_hat="0.0", pred_kcal="0.0")
                    none = dict(blank, row_item="None", V_hat="None", pred_name="None", pred_kcal="None", exact="False", price="False")
                    r.update({"blank": blank, "zero": zero, "none": none}[rep])
                irows.append(r)
            s = c.sc.to_dict()
            s["recipe"] = s["recipe"]
            if c.crash:
                s.update(status="pipeline_failure", failure_reason="timeout", n_items="0", extras="0", absorbed="0", extra_vol_share="",
                         tot_v_ape="100.0", tot_v_sgn="-100.0", tot_k_ape="100.0" if c.kcal_ok else "", tot_k_sgn="-100.0" if c.kcal_ok else "",
                         missed_share="1.0", runtime_s="3600.0", refine_mode="", refine_gain_all="", refine_gain_obj="", carve_used="")
                if crash_blank_totals:
                    s.update(tot_v_ape="", tot_v_sgn="", tot_k_ape="", tot_k_sgn="")
                crows.append(dict(arm=arm, scene=scene, status="pipeline_failure", failure_reason="timeout", log=f"x/{arm}/{scene}.log"))
            else:
                s.update(n_items=str(d["n_items"]), extras=str(d["extras"]), tot_v_sgn=repr(d["tot_v_sgn"]), tot_v_ape=repr(abs(d["tot_v_sgn"])),
                         tot_k_sgn=repr(d["tot_k_sgn"]), tot_k_ape=repr(abs(d["tot_k_sgn"])), missed_share=repr(d["missed_share"]),
                         extra_vol_share="" if d["evs"] is None else repr(d["evs"]))
            srows.append(s)
    pd.DataFrame(irows, columns=list(IT.columns)).to_csv(path + "/rows_items.csv", index=False)
    pd.DataFrame(srows, columns=list(SC.columns)).to_csv(path + "/rows_scenes.csv", index=False)
    pd.DataFrame(crows, columns=["arm", "scene", "status", "failure_reason", "log"]).to_csv(path + "/crash_rows.csv", index=False)
    return path


def score(rows, out, extra=(), family=False):
    with contextlib.redirect_stdout(io.StringIO()):
        rc = pb.main(["--rows", rows, "--out", out, "--boot", "400"] + ([] if family else ["--no-family"]) + list(extra))
    with open(out + "/blind.json") as fh:
        return rc, json.load(fh)


def value(js, arm, subset, stat, section=None):
    hit = [r for r in js["records"] if r["arm_or_contrast"] == arm and r["subset"] == subset and r["statistic"] == stat
           and (section is None or r["section"].startswith(section))]
    assert len(hit) == 1, (arm, subset, stat, section, len(hit))
    return hit[0]["value"]


def check(js, exp_by_arm, tag):
    worst, n = 0.0, 0
    for arm, exp in exp_by_arm.items():
        for (sub, stat), v in exp.items():
            got = value(js, arm, sub, stat)
            d = abs(got - v)
            worst = max(worst, d)
            n += 1
            assert d <= 1e-9 * max(1.0, abs(v)), (tag, arm, sub, stat, got, v)
    print(f"  {tag}: {n} point estimates agree with the numpy recomputation (largest difference {worst:.3g})")


# ------------------------------------------------------------------------------------------------ the perturbation
cells = model(IT, SC)
pick = lambda k: [SCENES[i] for i in rng.choice(len(SCENES), size=k, replace=False)]  # noqa: E731
crash_spec = {"BASE": pick(2), "FROZEN1": pick(1), "CAP": pick(1), "SEG": pick(1), "GTM_T0": pick(1), "ORN_T2": pick(1)}
for arm, scs in crash_spec.items():
    for s in scs:
        cells[(arm, s)].crash = True
n_missed = 0
for arm in ARMS:
    for s in SCENES:
        c = cells[(arm, s)]
        if not c.crash:
            c.missed = rng.random(c.n) < 0.07
            n_missed += int(c.missed.sum())
live_all_missed = ("NAM8", [s for s in SCENES if cells[("NAM8", s)].n == 3][0])
cells[live_all_missed].missed[:] = True                      # a live cell (not a crash) with every item missed
absent_cell = ("GTM_T2", [s for s in SCENES if not cells[("GTM_T2", s)].crash][3])
print(f"perturbation: crash cells {sum(len(v) for v in crash_spec.values())}, missed items {n_missed} (+ all items of {live_all_missed}), "
      f"absent cell {absent_cell}")

arms_scenes = {arm: SCENES for arm in ARMS}
exp = {}
for arm in ARMS:
    absent = {s for (ar, s) in [absent_cell] if ar == arm}
    # an absent cell is a crash cell: expectation computed with that cell marked as crash
    saved = None
    if absent:
        c = cells[absent_cell]
        saved = c.crash
        c.crash = True
    exp[arm] = expected(cells, arm)
    if absent:
        c.crash = saved

reps = {}
for rep in ("blank", "zero", "none"):
    root = write_root(f"{a.work}/main_{rep}", {k: v for k, v in cells.items() if k != absent_cell}, ARMS, arms_scenes, rep)
    rc, js = score(root, f"{a.work}/out_main_{rep}")
    assert rc == 0, (rep, rc)
    check(js, exp, f"main root, missed rows written '{rep}'")
    reps[rep] = js
    chk = {c_["id"]: c_ for c_ in js["meta"]["checks"]}
    print("    data checks with disagreements:", {k: v["n_disagree"] for k, v in chk.items() if v["n_disagree"]},
          "| crash cells:", len(js["meta"]["crash_cells"]), "| absent:", len(js["meta"]["cells_absent"]))
# the three writers give the same numbers everywhere
base = {r["quantity_id"]: (r["value"], r["ci_low"], r["ci_high"]) for r in reps["blank"]["records"]}
for rep in ("zero", "none"):
    other = {r["quantity_id"]: (r["value"], r["ci_low"], r["ci_high"]) for r in reps[rep]["records"]}
    assert base.keys() == other.keys() and all(base[k] == other[k] for k in base), rep
print(f"  the three writers of a missed row give identical records ({len(base)} records)")

# the family-clustered intervals (B2) and every section 5 row on the perturbed rows: the run completes and the headline numbers do not move
rc, js = score(f"{a.work}/main_blank", f"{a.work}/out_main_blank_family", family=True)
assert rc == 0
check(js, exp, "main root with the family-clustered intervals switched on")
assert any(r["section"] == "B2" for r in js["records"]) and any(r["section"].startswith("5 S11") for r in js["records"])

# crash totals left blank by the writer: the definition (8.4) overrides, the published blank is only a data-check item
root = write_root(f"{a.work}/main_blanktot", {k: v for k, v in cells.items() if k != absent_cell}, ARMS, arms_scenes, "blank",
                  crash_blank_totals=True)
rc, js = score(root, f"{a.work}/out_main_blanktot")
assert rc == 0
check(js, exp, "main root, crash totals blank in rows_scenes")

# ------------------------------------------------------------------------------------------------ S1 / S2 variant roots
clean = model(IT, SC)                                          # unperturbed truth for the variants and S9
v_arms = ("BASE", "FROZEN1")
variants = {}
for vname, scale in (("v3b_nom", 1.04), ("v3b_high", 0.93)):
    vcells = {}
    for arm in v_arms:
        for s in SCENES:
            c = clean[(arm, s)]
            c2 = Cell()
            c2.__dict__.update(c.__dict__)
            c2.vscale = scale
            c2.missed = np.zeros(c.n, bool)
            vcells[(arm, s)] = c2
    gone_both = pick(2)
    gone_froz = [s for s in pick(5) if s not in gone_both][:3]
    scenes_by_arm = {"BASE": [s for s in SCENES if s not in gone_both],
                     "FROZEN1": [s for s in SCENES if s not in gone_both and s not in gone_froz]}
    root = write_root(f"{a.work}/{vname}", vcells, v_arms, scenes_by_arm, "blank", variant=vname)
    variants[vname] = (root, vcells, sorted(set(scenes_by_arm["BASE"]) & set(scenes_by_arm["FROZEN1"])))
print(f"variant roots written; scenes with both arms: {[len(v[2]) for v in variants.values()]}")

# S9 root: BASE alone on scenes that are not in the list
s9cells, s9scenes = {}, []
for k, s in enumerate(pick(20)):
    new = f"s995{k:03d}"
    c = clean[("BASE", s)]
    c2 = Cell()
    c2.__dict__.update(c.__dict__)
    c2.scene = new
    c2.rows = c.rows.assign(scene=new)
    c2.sc = c.sc.copy()
    c2.sc["scene"] = new
    c2.vscale = 1.03
    s9cells[("BASE", new)] = c2
    s9scenes.append(new)
s9root = write_root(f"{a.work}/s9", s9cells, ("BASE",), {"BASE": s9scenes}, "blank")

# main root for the variant / S9 run: the unperturbed VAL rows
rc, js = score(a.rows, f"{a.work}/out_sens", ["--variant-rows", variants["v3b_nom"][0], "--variant-rows", variants["v3b_high"][0],
                                              "--s9-rows", s9root])
assert rc == 0, rc
exp_main = {arm: expected(clean, arm) for arm in ARMS}
for vname, sec, (root, vcells, both) in (("v3b_nom", "5 S1", variants["v3b_nom"]), ("v3b_high", "5 S2", variants["v3b_high"])):
    code = "S1" if vname == "v3b_nom" else "S2"
    eb, ef = expected(vcells, "BASE", both)[("all", "vol_ape_median")], expected(vcells, "FROZEN1", both)[("all", "vol_ape_median")]
    sub = f"{code}_{vname}_scenes_with_both_arms"
    gb = value(js, f"BASE [{vname}]", sub, "vol_ape_median", sec)
    gf = value(js, f"FROZEN1 [{vname}]", sub, "vol_ape_median", sec)
    gd = value(js, f"C1: FROZEN1 - BASE [{vname}]", sub, "vol_ape_median_delta", sec)
    assert abs(gb - eb) < 1e-9 and abs(gf - ef) < 1e-9 and abs(gd - (ef - eb)) < 1e-9, (vname, gb, eb, gf, ef, gd)
    mb, mf = (expected(clean, "BASE", both)[("all", "vol_ape_median")], expected(clean, "FROZEN1", both)[("all", "vol_ape_median")])
    same = f"{code}_iphone_v2_numbers_of_the_same_scenes"
    assert abs(value(js, "BASE [iphone_v2]", same, "vol_ape_median", sec) - mb) < 1e-9
    assert abs(value(js, "FROZEN1 [iphone_v2]", same, "vol_ape_median", sec) - mf) < 1e-9
    n_sc = [r for r in js["records"] if r["section"] == sec and r["arm_or_contrast"] == f"BASE [{vname}]"][0]["n_scenes"]
    assert n_sc == len(both), (n_sc, len(both))
    print(f"  {code} ({vname}): {len(both)} scenes with both arms; BASE {gb:.4f} FROZEN1 {gf:.4f} delta {gd:.4f} and the iphone_v2 numbers of the "
          f"same scenes agree with numpy")
notes = " | ".join(js["summary"].get("notes", []))
print("  notes:", notes[:400])
x1 = np.array([100.0 * abs(c.vh[i] * c.vscale / c.vg[i] - 1.0) for c in s9cells.values() for i in range(c.n)])
x2 = np.array([100.0 * abs(clean[("BASE", s)].vh[i] / clean[("BASE", s)].vg[i] - 1.0) for s in SCENES for i in range(clean[("BASE", s)].n)])
g1 = value(js, "BASE", "S9_excluded_scenes", "vol_ape_median", "5 S9")
g2 = value(js, "BASE", "included_scenes", "vol_ape_median", "5 S9")
gd = value(js, "S9 - included: BASE", "S9_excluded_vs_included", "vol_ape_median_delta", "5 S9")
assert abs(g1 - np.median(x1)) < 1e-9 and abs(g2 - np.median(x2)) < 1e-9 and abs(gd - (np.median(x1) - np.median(x2))) < 1e-9
print(f"  S9: {len(s9scenes)} scenes, {x1.size} items; medians {g1:.4f} vs {g2:.4f}, delta {gd:.4f} agree with numpy")
print("OK")
