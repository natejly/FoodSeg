"""Generalization-safe grid, CPU replays only. Implements results/grid/GRID_PREREG.md (read it first).

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.grid.run_grid tune     # selection on TUNE, writes results/grid/tune_results.json
    cd pipeline && OMP_NUM_THREADS=4 python -m eval.grid.run_grid test      # TEST scored ONCE (refuses to run twice), writes results/grid/test_scored.json
"""
from __future__ import annotations

import csv
import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
R = ROOT / "results"
G = R / "grid"
HE = R / "error_budget" / "hull_excess"
SEGP = R / "seg_upgrade" / "cluster_pull_2026-11-29" / "dev06ff8224"
B = 2000


def keys(name):
    return {r["key"]: r for r in csv.DictReader(open(G / "keys" / f"{name}.csv"))}


def mkdata(ape, key, kt, extra=None):
    """ape {cfg: array}; key list aligned; kt = key table rows (split, group, heavy)."""
    d = dict(ape={c: np.asarray(v, float) for c, v in ape.items()}, key=list(key))
    d["split"] = np.array([kt[k]["split"] for k in key])
    d["group"] = np.array([kt[k]["group"] for k in key], object)
    d["heavy"] = np.array([int(kt[k]["heavy"]) for k in key])
    d["wt"] = np.array([int(kt[k].get("wt", 1)) for k in key])
    return d


# ---------------------------------------------------------------- stage data
V1_COLS = {"clean": {"L0": "est_default", "C-d": "est_dC", "C-f": "est_fC", "AC-d": "est_dAC", "AC-f": "est_fAC", "AC-r": "est_rAC"},
           "drift": {"L0": "est_pr_default", "C-d": "est_pr_C", "C-f": "est_pr_fC", "AC-d": "est_pr_AC", "AC-f": "est_pr_fAC", "AC-r": "est_pr_rAC"}}


def _hull(fn, cols, kt):
    rows = {r["key"]: r for r in csv.DictReader(open(HE / fn))}
    ks = [k for k in kt if k in rows]
    ape = {c: [100 * abs(float(rows[k][col]) / float(rows[k]["truth"]) - 1) for k in ks] for c, col in cols.items()}
    return mkdata(ape, ks, kt)


def stage_v1():
    mf, nv = keys("mf3d"), keys("nv3d")
    data = {"D1 MF3D clean": _hull("mf3d.csv", V1_COLS["clean"], mf), "D2 NV3D clean": _hull("nvc.csv", V1_COLS["clean"], nv),
            "D3 MF3D drift+refine": _hull("mf3dd.csv", V1_COLS["drift"], mf), "D4 NV3D drift+refine": _hull("nvd.csv", V1_COLS["drift"], nv)}
    fac = {"L0": ("legacy", "2", "none"), "C-d": ("derived", "2", "none"), "C-f": ("derived", "2", "frac"), "AC-d": ("derived", "all", "none"),
           "AC-f": ("derived", "all", "frac"), "AC-r": ("derived", "all", "reg")}
    return dict(name="V1 carve", data=data, default="AC-f", factors={"shell": 0, "views": 1, "hidden": 2}, fac=fac)


def stage_v2():
    mf, nv = keys("mf3d"), keys("nv3d")
    cols = {"off": "est_default", "on": "est_pr_default"}
    data = {"D3 MF3D drift": _hull("mf3dd.csv", cols, mf), "D4 NV3D drift": _hull("nvd.csv", cols, nv)}
    return dict(name="V2 pose_refine", data=data, default="on", factors={"pose_refine": 0}, fac={"off": ("off",), "on": ("on",)})


def stage_fusion():
    from eval.user_hints import e1, e1b
    kt = keys("fusion")
    dev, held = e1b.split()
    recs = e1b.add_signals(dev + held)
    data = {}
    for prof, s in e1.PROFILES.items():
        ape = {f: [] for f in e1b.FUSIONS}
        ks = []
        for rec in recs:
            for seed in range(e1.N_SEEDS):
                ans = e1b.answers(rec, seed, s)
                ks.append(rec["key"])
                for f in e1b.FUSIONS:
                    ape[f].append(e1b.outcome(rec, frozenset({"name"}), ans, f)["kcal"])
        data[f"{prof} noise"] = mkdata(ape, ks, kt)
    return dict(name="F fusion", data=data, default="F1", factors={"rule": 0}, fac={f: (f,) for f in e1b.FUSIONS})


def stage_mass():
    import eval.mass_budget as mb
    from foodscan import density_table as dt
    kt = keys("mf3d")
    orig_lookup, orig_scale, orig_cmv = dt.DensityTable.lookup, dict(dt.BULK_KIND_SCALE), mb.carved_mass_volume
    cfgs = {f"{fb}|{sc}|{sm}": (fb, sc, sm) for fb in ("kind", "global") for sc in ("0.87", "1.0") for sm in ("1.28", "1.0")}
    ape, kc, ape_o, ape_nonoise = {}, {}, {}, {}
    rows0 = None
    for cid, (fb, sc, sm) in cfgs.items():
        def lookup(self, name, kind=None, _fb=fb, _o=orig_lookup):
            row, method, conf = self.match(name, kind)
            if row is None and _fb == "global":
                return self.global_median, "global median of table", conf
            return _o(self, name, kind)
        dt.DensityTable.lookup = lookup
        dt.BULK_KIND_SCALE["solid"] = float(sc)
        mult = float(sm)
        mb.carved_mass_volume = lambda carved, kind, _m=mult: carved * _m if kind == "single" else carved
        rows = [r for r in mb.build(R / "error_budget/mass/items_F.json", R / "metafood3d/e2e/gt", R / "metafood3d/e2e/runs/naming_v2/exp/q8/crop_vote/names/orbit",
                                    R / "error_budget/mass/heldout_keys.txt") if r["key"] in kt]
        if rows0 is None:
            rows0 = rows
            ks = [r["key"] for r in rows]
        ape[cid] = [100 * abs(r["m_pipe_p"] / r["w"] - 1) for r in rows]
        ape_o[cid] = [100 * abs(r["m_pipe_o"] / r["w"] - 1) for r in rows]
        kc[cid] = [100 * abs(r["m_pipe_p"] * r["kcal_pg_p"] / r["kcal_gt"] - 1) if r["kcal_pg_p"] != "" and r["kcal_gt"] else np.nan for r in rows]
        ape_nonoise[cid] = [a if not r["noise"] else np.nan for a, r in zip(ape[cid], rows)]
    dt.DensityTable.lookup = orig_lookup
    dt.BULK_KIND_SCALE.clear(); dt.BULK_KIND_SCALE.update(orig_scale)
    mb.carved_mass_volume = orig_cmv
    d = mkdata(ape, ks, kt)
    alt = {"kcal APE (predicted name)": kc, "mass APE, oracle names": ape_o, "mass APE, noisy-GT objects dropped": ape_nonoise}
    d["alt"] = {k: {c: np.asarray(v, float) for c, v in a.items()} for k, a in alt.items()}
    wt, nwt = dict(d), dict(d)
    mk = lambda m: {**d, "ape": {c: v[m] for c, v in d["ape"].items()}, "key": [k for k, x in zip(d["key"], m) if x], "split": d["split"][m], "group": d["group"][m],
                    "heavy": d["heavy"][m], "wt": d["wt"][m], "alt": {k: {c: v[m] for c, v in a.items()} for k, a in d["alt"].items()}}
    data = {"MF3D watertight": mk(d["wt"] == 1), "MF3D non-watertight": mk(d["wt"] == 0)}
    return dict(name="M mass", data=data, default="kind|0.87|1.28", factors={"fallback": 0, "solid_scale": 1, "single_mult": 2}, fac=cfgs)


def stage_seg():
    from eval.honest_metric import metrics, scene_rows
    from eval.seg_upgrade.extras import apply_rule
    kt = keys("seg_dev")
    rules = {"none": None, "vf02": {"vol_frac": 0.02}, "vt05": {"vol_frac": 0.05, "touching": 0.1}, "mg05": {"merge": {"ratio": 0.5, "contact": 0.1}}}
    cfgs = {f"{a}|{r}": (a, r) for a in ("C0", "C1", "C2") for r in rules}
    sets = {"D_g (gtrain+gval)": ("gtrain", "gval"), "D_v3 (v3train+v3val)": ("v3train", "v3val")}
    per = {c: {} for c in cfgs}
    gsum = {c: {} for c in cfgs}
    extra = {c: {} for c in cfgs}
    for arm in ("C0", "C1", "C2"):
        for f in sorted((SEGP / "runs" / arm).glob("*/*.json")):
            j0 = json.loads(f.read_text())
            scn = f"{j0['set']}:{j0['scene']}"
            ov = {tuple(map(int, k.split(","))): n for k, n in json.loads((SEGP / "ov" / arm / j0["set"] / f"{j0['scene']}.json").read_text())["cnt"].items()}
            for rn, rule in rules.items():
                j = j0 if rule is None else apply_rule(j0, rule)
                rows, grows = scene_rows(j, scn, ov=ov)
                m = metrics(rows, grows)
                per[f"{arm}|{rn}"][scn] = m["strict"][0]
                gsum[f"{arm}|{rn}"][scn] = m["group"][0]
                owners = {g.get("owner") for g in j["gt_match"]["gt_items"]}
                extra[f"{arm}|{rn}"][scn] = float(sum(int(i["id"]) not in owners for i in j["items"]))
    scenes = sorted(per["C0|none"])
    data = {}
    for dn, ss in sets.items():
        sc = [s for s in scenes if s.split(":")[0] in ss]
        ks, ape = [], {c: [] for c in cfgs}
        ga = {c: [] for c in cfgs}
        for s in sc:
            n = len(per["C0|none"][s])
            ks += [s] * n
            for c in cfgs:
                if len(per[c][s]) != n:
                    raise ValueError(f"strict rows differ in length for {c} {s}")
                ape[c] += list(per[c][s])
        d = mkdata(ape, ks, kt)
        d["alt"] = {"extras per scene (mean, not criterion)": {c: np.array([np.mean([extra[c][s] for s in sc])]) for c in cfgs}}
        data[dn] = d
    return dict(name="S seg", data=data, default="C0|none", factors={"arm": 0, "rule": 1}, fac=cfgs, check=(per, gsum))


# ---------------------------------------------------------------- statistics
def boot_medians(d, cfgs, mask, seed):
    """(B, ncfg) group-bootstrap medians (one resample shared by all configs: paired)."""
    ape = np.stack([d["ape"][c][mask] for c in cfgs])
    g = d["group"][mask]
    u, inv = np.unique(g.astype(str), return_inverse=True)
    members = [np.flatnonzero(inv == i) for i in range(len(u))]
    rng = np.random.default_rng(seed)
    out = np.empty((B, len(cfgs)))
    for b in range(B):
        idx = np.concatenate([members[i] for i in rng.integers(0, len(u), len(u))])
        out[b] = np.nanmedian(ape[:, idx], axis=1)
    return out


def point(d, cfgs, mask):
    return np.array([np.nanmedian(d["ape"][c][mask]) for c in cfgs])


def avg_rank(v):
    v = np.round(v, 2)
    o = np.argsort(v, kind="stable")
    r = np.empty(len(v))
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[o[j + 1]] == v[o[i]]:
            j += 1
        r[o[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return r


def select(stage, split="TUNE", heavy_excl=False, wt_only=False):
    cfgs = list(stage["fac"])
    di = cfgs.index(stage["default"])
    P, Bt, names = [], [], []
    for k, (dn, d) in enumerate(stage["data"].items()):
        m = d["split"] == split
        if heavy_excl:
            m &= d["heavy"] == 0
        if wt_only:
            m &= d["wt"] == 1
        if m.sum() == 0:
            continue
        names.append(dn)
        P.append(point(d, cfgs, m))
        Bt.append(boot_medians(d, cfgs, m, seed=100 + k))
    P, Bt = np.array(P), np.array(Bt)                            # (D, C), (D, B, C)
    ranks = np.array([avg_rank(p) for p in P])
    delta = P - P[:, [di]]
    J = delta.max(0)
    Jb = (Bt - Bt[:, :, [di]]).max(0)                            # (B, C)
    SE = Jb.std(0)
    elig = [c for c in range(len(cfgs)) if c != di and J[c] < -SE[c] and J[c] < -0.05 and (delta[:, c] < 0).all()]
    order = sorted(range(len(cfgs)), key=lambda c: (ranks[:, c].max(), ranks[:, c].mean(), J[c]))
    pick = min(elig, key=lambda c: (ranks[:, c].max(), ranks[:, c].mean(), J[c])) if elig else di
    return dict(datasets=names, configs=cfgs, default=stage["default"], median=P.tolist(), rank_worst=ranks.max(0).tolist(), rank_mean=ranks.mean(0).tolist(),
                delta=delta.tolist(), J=J.tolist(), SE=SE.tolist(), eligible=[cfgs[c] for c in elig], pick=cfgs[pick], top5=[cfgs[c] for c in order[:5]],
                order=[cfgs[c] for c in order])


def sensitivity(stage, sel):
    """per knob value: mean over configs holding it of the worst-dataset TUNE median; range across the knob's values."""
    cfgs = sel["configs"]
    worst = np.array(sel["median"]).max(0)
    out = {}
    for kn, pos in stage["factors"].items():
        vals = sorted({stage["fac"][c][pos] for c in cfgs})
        means = {v: float(np.mean([worst[i] for i, c in enumerate(cfgs) if stage["fac"][c][pos] == v])) for v in vals}
        out[kn] = dict(means=means, range=max(means.values()) - min(means.values()))
    return out


def test_stage(stage, sel):
    cfgs = sel["configs"]
    di = cfgs.index(sel["default"])
    res = {"datasets": {}}
    for k, (dn, d) in enumerate(stage["data"].items()):
        m = d["split"] == "TEST"
        P = point(d, cfgs, m)
        Bt = boot_medians(d, cfgs, m, seed=900 + k)
        dl = Bt - Bt[:, [di]]
        res["datasets"][dn] = dict(median=P.tolist(), delta=(P - P[di]).tolist(), lo=np.percentile(dl, 2.5, 0).tolist(), hi=np.percentile(dl, 97.5, 0).tolist(), n=int(m.sum()))
    D = np.array([res["datasets"][dn]["delta"] for dn in res["datasets"]])
    res["J_test"] = D.max(0).tolist()
    return res


def alt_points(stage, split):
    """Secondary endpoints (not criterion): median per config per dataset on `split`."""
    out = {}
    for dn, d in stage["data"].items():
        m = d["split"] == split
        for a, v in d.get("alt", {}).items():
            out.setdefault(a, {})[dn] = {c: (float(np.nanmedian(x[m])) if len(x) == len(m) else float(x[0])) for c, x in v.items()}
    return out


def run_stage(stage, extra=False):
    sel = select(stage)
    out = dict(selection=sel, sensitivity=sensitivity(stage, sel), alt=alt_points(stage, "TUNE"))
    if stage["name"].startswith("V1"):
        out["excl_heavy"] = select(stage, heavy_excl=True)
        out["wt_only"] = select(stage, wt_only=True)
    return out


STAGES = {"v1": stage_v1, "v2": stage_v2, "s": stage_seg, "m": stage_mass, "f": stage_fusion}


def main(argv):
    cmd = argv[0]
    if cmd == "tune":
        res = {}
        for k, fn in STAGES.items():
            st = fn()
            if k == "s":                                   # reproduction check against DEV.md / EXTRAS.md on all 174 scenes
                per = st.pop("check")[0]
                chk = {c: float(np.median(np.concatenate(list(per[c].values())))) for c in ("C0|none", "C1|none", "C1|vt05", "C1|mg05")}
                print("seg reproduction (expect 45.04, 31.34, 33.91, 35.03):", {k_: round(v, 2) for k_, v in chk.items()})
                res["seg_repro"] = chk
            res[k] = run_stage(st)
            print(k, "pick", res[k]["selection"]["pick"], "eligible", res[k]["selection"]["eligible"])
        (G / "tune_results.json").write_text(json.dumps(res, indent=1))
    elif cmd == "test":
        done = G / "test_scored.json"
        if done.exists():
            sys.exit("TEST was already scored once; refusing to run again")
        tune = json.loads((G / "tune_results.json").read_text())
        out = {}
        for k, fn in STAGES.items():
            st = fn()
            st.pop("check", None)
            out[k] = test_stage(st, tune[k]["selection"])
            out[k]["alt"] = alt_points(st, "TEST")
        done.write_text(json.dumps(out, indent=1))
        print("test scored once ->", done)


if __name__ == "__main__":
    main(sys.argv[1:])
