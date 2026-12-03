"""Part A tuning (DEV) and reporting: heatmap-driven name assignment on kept SAM instances.  Local, numpy + scipy.

    python -m eval.heat_name_report dev  --root /tmp/heat --out results/heat/names            tune A1 / A2 on the 25 DEV single-dump scenes (LOSO), replicate on the food dump, write frozen.json
    python -m eval.heat_name_report test --root /tmp/heat --out results/heat/names            run the FROZEN arms once on the 29 TEST scenes

Layout under --root (rsync of the cluster outputs, as in docs/HEATMAP_CONSENSUS.md section 7): single/ food/ test/field (heat npz), volseg/out/{sam,seg_G0,food_none}/B/segbench,
test/out/{sam,seg_G0}/B/segbench, volseg/gtinfo.json, test/gtinfo.json, manifest.json, truth.json, volseg/c1.txt, volseg/all.txt, test/list.txt.
"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from eval import heat_name as N
from eval import volseg_score as VS

B_DEF = 2000


def read_list(p: Path) -> list[tuple[str, str]]:
    return [(ln.split("\t")[0], Path(ln.split("\t")[1].strip()).name) for ln in p.read_text().splitlines() if ln.strip()]


def datasets(root: Path, which: str) -> dict:
    gi_dev = json.loads((root / "volseg/gtinfo.json").read_text())
    man = json.loads((root / "manifest.json").read_text())["scenes"]
    truth = json.loads((root / "truth.json").read_text())
    if which == "dev":
        specs = {"single": (root / "single", read_list(root / "volseg/c1.txt"), {"H0": root / "volseg/out/sam/B/segbench", "G0": root / "volseg/out/seg_G0/B/segbench"}, gi_dev),
                 "food": (root / "food", read_list(root / "volseg/all.txt"), {"H0": root / "volseg/out/food_none/B/segbench"}, gi_dev)}
    else:
        gi_t = json.loads((root / "test/gtinfo.json").read_text())
        specs = {"test": (root / "test/field", read_list(root / "test/list.txt"), {"H0": root / "test/out/sam/B/segbench", "G0": root / "test/out/seg_G0/B/segbench"}, gi_t)}
    out = {}
    for ds, (field, lst, arms, gi) in specs.items():
        out[ds] = {}
        for arm, rr in arms.items():
            sds = {}
            for sset, sc in lst:
                sd = N.load_scene(field, rr, sc, sset, gi, man, truth.get(sc))
                if sd is not None and sd.items:
                    sds[sc] = sd
            out[ds][arm] = sds
    return out


# ----------------------------------------------------------------------------- running configs
class Runner:
    def __init__(self, sds: dict):
        self.sds = sds
        self.stats: dict = {}
        self.cache: dict = {}

    def stat(self, sc: str, cfg: dict):
        k = (sc, cfg.get("beta", 1.0), cfg.get("d0", 0.0))
        if k not in self.stats:
            self.stats[k] = N.instance_stats(self.sds[sc], cfg)
        return self.stats[k]

    def assign(self, cfg: dict) -> dict:
        key = json.dumps(cfg, sort_keys=True)
        if key not in self.cache:
            res = {}
            for sc, sd in self.sds.items():
                st = self.stat(sc, cfg)
                S, st = N.evidence_matrix(sd, cfg, st)
                a, dg = N.solve(sd, S, st, cfg)
                res[sc] = (a, dg)
            self.cache[key] = res
        return self.cache[key]

    def evals(self, cfg: dict, kcal: bool = False) -> dict:
        res = self.assign(cfg)
        return {sc: N.evaluate(self.sds[sc], a, kcal=kcal) for sc, (a, dg) in res.items()}


def capped_mean(evs: dict, scenes=None) -> tuple[float, float]:
    """pooled mean per-name APE capped at 100, and name accuracy %, over the scenes."""
    scenes = list(evs) if scenes is None else scenes
    u = N.units({s: evs[s] for s in scenes}, "name")
    a = N.units({s: evs[s] for s in scenes}, "acc")
    v = np.concatenate([np.minimum(x, 100.0) for x in u.values()]) if u else np.zeros(0)
    w = np.concatenate(list(a.values())) if a else np.zeros(0)
    return (float(v.mean()) if len(v) else float("nan"), float(w.mean()) if len(w) else float("nan"))


def key_of(ev_by_cfg: dict, scenes: list[str]) -> dict:
    return {c: capped_mean(e, scenes) for c, e in ev_by_cfg.items()}


def pick_best(scores: dict) -> str:
    return min(scores, key=lambda c: (round(scores[c][0], 9), -scores[c][1]))


def loso_pick(ev_by_cfg: dict, scenes: list[str]) -> tuple[dict, dict]:
    """per scene: the config chosen on the OTHER scenes -> that scene's evals under it."""
    out, picks = {}, {}
    for s in scenes:
        rest = [x for x in scenes if x != s]
        sc = {c: capped_mean(e, rest) for c, e in ev_by_cfg.items()}
        b = pick_best(sc)
        out[s] = ev_by_cfg[b][s]
        picks[s] = b
    return out, picks


A1_GRID = {"beta": [1.0, 3.0], "agg": ["logp", "p"], "d0": [0.0, 0.006, 0.012], "tau_bg": [None, 0.5, 0.7], "f_bi": [None, 0.35]}
A2_GRID = {"lam_v": [0.0, 0.25, 0.5, 1.0], "lam_o": [0.0, 0.25, 0.5], "lam_c": [0.0, 0.25, 0.5], "lam_s": [0.0, 0.5, 1.0]}


def grid(g: dict, base: dict | None = None) -> list[dict]:
    ks = list(g)
    return [{**(base or {}), **dict(zip(ks, v))} for v in itertools.product(*[g[k] for k in ks])]


def tune(R: Runner, scenes: list[str], log) -> dict:
    """Two-stage selection on `scenes`; returns frozen configs, the grids' in-sample table and the LOSO of the whole two-stage procedure."""
    c1 = grid(A1_GRID)
    ev1 = {json.dumps(c, sort_keys=True): R.evals(c) for c in c1}
    sc1 = key_of(ev1, scenes)
    b1 = pick_best(sc1)
    log(f"A1 grid: {len(c1)} configs, best in-sample {b1} -> capped mean per-name APE {sc1[b1][0]:.2f} acc {sc1[b1][1]:.1f}")
    # LOSO of the two-stage procedure: for every held-out scene choose A1 then A2 on the others
    cache2: dict = {}

    def stage2(a1_key: str):
        if a1_key not in cache2:
            base = json.loads(a1_key)
            c2 = grid(A2_GRID, base)
            cache2[a1_key] = {json.dumps(c, sort_keys=True): R.evals(c) for c in c2}
        return cache2[a1_key]
    ev2 = stage2(b1)
    sc2 = key_of(ev2, scenes)
    b2 = pick_best(sc2)
    log(f"A2 grid on frozen A1: best in-sample {b2} -> {sc2[b2][0]:.2f} acc {sc2[b2][1]:.1f}")
    lo1, lo2, picks1, picks2 = {}, {}, {}, {}
    for s in scenes:
        rest = [x for x in scenes if x != s]
        sc = {c: capped_mean(e, rest) for c, e in ev1.items()}
        k1 = pick_best(sc)
        lo1[s], picks1[s] = ev1[k1][s], k1
        e2 = stage2(k1)
        k2 = pick_best({c: capped_mean(e, rest) for c, e in e2.items()})
        lo2[s], picks2[s] = e2[k2][s], k2
    return {"A1": json.loads(b1), "A2": json.loads(b2), "sc1": sc1, "sc2": sc2, "loso_A1": lo1, "loso_A2": lo2, "picks1": picks1, "picks2": picks2, "ev1": ev1, "ev2": ev2}


# ----------------------------------------------------------------------------- tables
def fmt_stat(U, scenes, B, fn=np.median, d=1):
    return VS.fmt(VS.boot_stat(U, [s for s in scenes if s in U], B, fn=fn), d)


def paired_mean(a: dict, b: dict, scenes: list[str], B: int, seed: int = 0) -> tuple[float, float, float, int]:
    """mean(a) - mean(b) over the same units, scene-clustered bootstrap (used for accuracy, where the median of 0/100 units is meaningless)."""
    sc = [s for s in scenes if s in a and s in b and len(a[s]) == len(b[s])]
    A, Bv = [a[s] for s in sc], [b[s] for s in sc]
    n = sum(len(x) for x in A)
    if not n:
        return (float("nan"),) * 3 + (0,)
    rng = np.random.default_rng(seed)
    d = np.empty(B)
    for k in range(B):
        ix = rng.integers(0, len(sc), len(sc))
        xa, xb = np.concatenate([A[i] for i in ix]), np.concatenate([Bv[i] for i in ix])
        d[k] = xa.mean() - xb.mean() if len(xa) else np.nan
    return float(np.concatenate(A).mean() - np.concatenate(Bv).mean()), float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5)), n


def n_units(U):
    return sum(len(v) for v in U.values())


def arm_table(arms: dict[str, dict], scenes: list[str], B: int, ref_own: str, ref_hung: str, kcal: bool = True) -> str:
    hdr = ["arm", "n items", "name-to-instance accuracy %", "n names", "per-name APE median % [CI]", "per-name APE mean % (capped 100)", "d name vs " + ref_own, "d name vs " + ref_hung,
           "per-item APE, name-conditioned %", "per-scan total APE %"] + (["n kcal names", "per-name kcal APE %", "per-item kcal APE %", "per-scan kcal APE %"] if kcal else [])
    L = ["| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
    U = {a: {w: N.units(e, w) for w in ("name", "acc", "item_named", "scan", "kname", "kitem", "kscan")} for a, e in arms.items()}
    for a in arms:
        u = U[a]
        row = [a, str(n_units(u["acc"])), fmt_stat(u["acc"], scenes, B, np.mean), str(n_units(u["name"])), fmt_stat(u["name"], scenes, B),
               f"{np.concatenate([np.minimum(x, 100) for x in u['name'].values()]).mean():.1f}",
               "ref" if a == ref_own else VS.fmt(VS.paired(u["name"], U[ref_own]["name"], scenes, B)),
               "ref" if a == ref_hung else VS.fmt(VS.paired(u["name"], U[ref_hung]["name"], scenes, B)),
               fmt_stat(u["item_named"], scenes, B), fmt_stat(u["scan"], scenes, B)]
        if kcal:
            row += [str(n_units(u["kname"])), fmt_stat(u["kname"], scenes, B), fmt_stat(u["kitem"], scenes, B), fmt_stat(u["kscan"], scenes, B)]
        L.append("| " + " | ".join(row) + " |")
    return "\n".join(L)


def strata_table(arms: dict[str, dict], sds: dict, scenes: list[str], B: int, what: str, fn) -> str:
    def groups():
        sm = {s: sds[s].meta for s in scenes}
        g = {"all": lambda s: True}
        for st in ("lookalike", "duplicates", "mixed"):
            g[st] = (lambda st: lambda s: sm[s]["stratum"] == st)(st)
        g["sparse + pilot"] = lambda s: sm[s]["stratum"] in ("sparse", "pilot")
        g["plate"] = lambda s: sm[s]["container"] == "plate"
        g["bowl"] = lambda s: sm[s]["container"] != "plate"
        return g
    G = groups()
    L = ["| arm | " + " | ".join(G) + " |", "|" + "---|" * (len(G) + 1)]
    for a, e in arms.items():
        U = N.units(e, what)
        cells = []
        for gname, f in G.items():
            sc = [s for s in scenes if f(s)]
            cells.append(f"{fmt_stat(U, sc, B, fn)} (n={n_units({s: U[s] for s in sc if s in U})})" if sc else "n/a")
        L.append("| " + a + " | " + " | ".join(cells) + " |")
    return "\n".join(L)


def counts_table(R: Runner, cfgs: dict[str, dict], sds: dict) -> str:
    L = ["| arm | scenes with n_inst = n_slots / more / fewer | extra instances (same-name join) | non-food marked | bimodal two-name instances |", "|---|---|---|---|---|"]
    for a, cfg in cfgs.items():
        res = R.assign(cfg)
        eq = sum(d["n_inst"] == d["n_slots"] for _, d in res.values())
        mo = sum(d["n_inst"] > d["n_slots"] for _, d in res.values())
        fe = sum(d["n_inst"] < d["n_slots"] for _, d in res.values())
        ex = sum(len(d["extra"]) - len(d["nonfood"]) for _, d in res.values())
        nf = sum(len(d["nonfood"]) for _, d in res.values())
        bm = sum(len(d["bimodal"]) for _, d in res.values())
        L.append(f"| {a} | {eq} / {mo} / {fe} | {ex} | {nf} | {bm} |")
    return "\n".join(L)


def bimodal_list(R: Runner, cfg: dict, sds: dict) -> list[str]:
    out = []
    for sc, (a, dg) in R.assign(cfg).items():
        for b in dg["bimodal"]:
            sd = sds[sc]
            it = sd.items[b["item"]]
            out.append(f"{sc} item {b['item']} names {b['names']} shares {[round(x, 2) for x in b['shares']]}; GT owner name of the item: {it['own_name']}")
    return out


def comparators(sds_h0: dict, sds_g0: dict | None) -> dict:
    arms = {"H0 own names": {sc: N.evaluate(sd, N.own_names_assignment(sd)) for sc, sd in sds_h0.items()},
            "H0 geometric Hungarian renaming (count stage alone)": {sc: N.evaluate(sd, N.hungarian_count_assignment(sd)) for sc, sd in sds_h0.items()},
            "H0 oracle identity (CEILING, uses GT)": {sc: N.evaluate(sd, N.oracle_identity_assignment(sd)) for sc, sd in sds_h0.items()}}
    if sds_g0 is not None:
        arms["G0 own names"] = {sc: N.evaluate(sd, N.own_names_assignment(sd)) for sc, sd in sds_g0.items()}
        arms["G0 oracle identity (CEILING, uses GT)"] = {sc: N.evaluate(sd, N.oracle_identity_assignment(sd)) for sc, sd in sds_g0.items()}
    return arms


def jclean(o):
    if isinstance(o, dict):
        return {str(k): jclean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jclean(x) for x in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return o


# ----------------------------------------------------------------------------- commands
def full_evals(R: Runner, cfg: dict) -> dict:
    return R.evals(cfg, kcal=True)


def cmd_dev(a) -> None:
    D = datasets(Path(a.root), "dev")
    out, L = Path(a.out), []
    out.mkdir(parents=True, exist_ok=True)
    log = lambda s: (print(s, flush=True), L.append(s))              # noqa: E731
    sg = D["single"]
    R0, R3 = Runner(sg["H0"]), Runner(sg["G0"])
    scenes = sorted(sg["H0"])
    log(f"DEV single: {len(scenes)} scenes, H0 instances; G0 scenes {len(sg['G0'])}")
    T = tune(R0, scenes, log)
    cfg1, cfg2 = T["A1"], T["A2"]
    frozen = {"A1": cfg1, "A2": cfg2, "A3": cfg1}
    (out / "frozen.json").write_text(json.dumps(frozen, indent=1))
    log("FROZEN: " + json.dumps(frozen))
    B = a.boot
    for ds in ("single", "food"):
        sds = D[ds]["H0"]
        sc_list = sorted(sds)
        R = R0 if ds == "single" else Runner(sds)
        arms = comparators(sds, D[ds].get("G0"))
        arms["A1 (heatmap evidence, frozen)"] = full_evals(R, cfg1)
        arms["A2 (A1 + priors, frozen)"] = full_evals(R, cfg2)
        if ds == "single":
            arms["A1 LOSO (config chosen without the scene)"] = {s: N.evaluate(sds[s], R.assign(json.loads(T["picks1"][s]))[s][0]) for s in sc_list}
            arms["A2 LOSO (two-stage selection without the scene)"] = {s: N.evaluate(sds[s], R.assign(json.loads(T["picks2"][s]))[s][0]) for s in sc_list}
            R3_arms = full_evals(R3, cfg1)
            arms["A3 (A1 on G0 instances, frozen)"] = R3_arms
        L.append(f"\n## DEV {ds} dump ({len(sc_list)} scenes)\n")
        sc_common = sc_list if ds == "food" else [s for s in sc_list if s in D[ds]["G0"]]
        L.append(arm_table(arms, sc_common, B, "H0 own names", "H0 geometric Hungarian renaming (count stage alone)"))
        key = ["H0 own names", "H0 geometric Hungarian renaming (count stage alone)", "A1 (heatmap evidence, frozen)", "A2 (A1 + priors, frozen)", "H0 oracle identity (CEILING, uses GT)"]
        L.append("\n### name-to-instance accuracy % by stratum\n")
        L.append(strata_table({k: arms[k] for k in key}, sds, sc_common, B, "acc", np.mean))
        L.append("\n### per-name volume APE median % by stratum\n")
        L.append(strata_table({k: arms[k] for k in key}, sds, sc_common, B, "name", np.median))
        L.append("\n### assignment bookkeeping (frozen configurations)\n")
        cf = {"A1": cfg1, "A2": cfg2}
        L.append(counts_table(R, cf, sds))
        bl = bimodal_list(R, cfg1, sds)
        L.append("\nbimodal two-name cases of A1: " + ("none" if not bl else "\n- " + "\n- ".join(bl)))
        if ds == "single":
            L.append("\n### tuning\n")
            L.append(f"A1 in-sample best: `{json.dumps(cfg1)}` capped-mean per-name APE {T['sc1'][json.dumps(cfg1, sort_keys=True)][0]:.2f}, accuracy {T['sc1'][json.dumps(cfg1, sort_keys=True)][1]:.1f}")
            L.append(f"A2 in-sample best: `{json.dumps(cfg2)}` capped-mean per-name APE {T['sc2'][json.dumps(cfg2, sort_keys=True)][0]:.2f}, accuracy {T['sc2'][json.dumps(cfg2, sort_keys=True)][1]:.1f}")
            top = sorted(T["sc1"].items(), key=lambda kv: kv[1][0])[:8]
            L.append("\nA1 grid, 8 best / (capped-mean APE, accuracy): " + "; ".join(f"{json.loads(k) and {kk: vv for kk, vv in json.loads(k).items()}} -> {v[0]:.1f}/{v[1]:.1f}" for k, v in top))
            allv = np.array([v[0] for v in T["sc1"].values()])
            L.append(f"\nA1 grid spread: capped-mean per-name APE min {allv.min():.1f}, median {np.median(allv):.1f}, max {allv.max():.1f}")
            top2 = sorted(T["sc2"].items(), key=lambda kv: kv[1][0])[:6]
            L.append("\nA2 grid (on frozen A1), 6 best: " + "; ".join(f"{ {kk: vv for kk, vv in json.loads(k).items() if kk.startswith('lam')} } -> {v[0]:.1f}/{v[1]:.1f}" for k, v in top2))
            allv2 = np.array([v[0] for v in T["sc2"].values()])
            L.append(f"\nA2 grid spread: min {allv2.min():.1f}, median {np.median(allv2):.1f}, max {allv2.max():.1f}; zero-prior corner (all lam 0): " +
                     f"{T['sc2'][json.dumps({**cfg1, 'lam_v': 0.0, 'lam_o': 0.0, 'lam_c': 0.0, 'lam_s': 0.0}, sort_keys=True)][0]:.1f}")
            L.append("\nLOSO picks of A1 (config -> number of held-out scenes): " + str({k: sum(1 for v in T['picks1'].values() if v == k) for k in set(T['picks1'].values())}))
    (out / "dev.md").write_text("\n".join(L) + "\n")
    print("written", out / "dev.md")


def cmd_test(a) -> None:
    out = Path(a.out)
    frozen = json.loads((out / "frozen.json").read_text())
    D = datasets(Path(a.root), "test")["test"]
    sds = D["H0"]
    scenes = sorted(sds)
    R0, R3 = Runner(sds), Runner(D["G0"])
    B = a.boot
    arms = comparators(sds, D["G0"])
    arms["A1 (heatmap evidence, frozen)"] = full_evals(R0, frozen["A1"])
    arms["A2 (A1 + priors, frozen)"] = full_evals(R0, frozen["A2"])
    arms["A3 (A1 on G0 instances, frozen)"] = full_evals(R3, frozen["A3"])
    L = [f"# Part A, TEST, frozen configurations (run once): {len(scenes)} scenes\n", "frozen: " + json.dumps(frozen), ""]
    common = [s for s in scenes if s in D["G0"]]
    L.append(arm_table(arms, common, B, "H0 own names", "H0 geometric Hungarian renaming (count stage alone)"))
    key = ["H0 own names", "H0 geometric Hungarian renaming (count stage alone)", "A1 (heatmap evidence, frozen)", "A2 (A1 + priors, frozen)", "A3 (A1 on G0 instances, frozen)", "H0 oracle identity (CEILING, uses GT)"]
    L.append("\n### name-to-instance accuracy % by stratum\n")
    L.append(strata_table({k: arms[k] for k in key}, sds, common, B, "acc", np.mean))
    L.append("\n### per-name volume APE median % by stratum\n")
    L.append(strata_table({k: arms[k] for k in key}, sds, common, B, "name", np.median))
    L.append("\n### assignment bookkeeping\n")
    L.append(counts_table(R0, {"A1": frozen["A1"], "A2": frozen["A2"]}, sds))
    bl = bimodal_list(R0, frozen["A1"], sds)
    L.append("\nbimodal two-name cases of A1: " + ("none" if not bl else "\n- " + "\n- ".join(bl)))
    # adoption rule
    U = {k: {w: N.units(arms[k], w) for w in ("name", "acc")} for k in key}
    hung = "H0 geometric Hungarian renaming (count stage alone)"
    L.append("\n### adoption rule (pre-declared): paired delta vs the geometric Hungarian renaming\n")
    for k in ("A1 (heatmap evidence, frozen)", "A2 (A1 + priors, frozen)"):
        dn = VS.paired(U[k]["name"], U[hung]["name"], common, B)
        da = paired_mean(U[k]["acc"], U[hung]["acc"], common, B)
        L.append(f"- {k}: per-name APE paired delta of medians {VS.fmt(dn)}; name accuracy paired delta of means (percentage points over GT items) {VS.fmt(da)}")
    (out / "test.md").write_text("\n".join(L) + "\n")
    (out / "test.json").write_text(json.dumps(jclean({k: {w: {s: v.tolist() for s, v in N.units(arms[k], w).items()} for w in ("name", "acc", "scan", "kname", "kscan")} for k in arms})))
    print("\n".join(L))


def cmd_ng(a) -> None:
    """Part A frozen configurations on the nightgen scenes (val s92xxxx, held-out s93xxxx; fresh data never used for any selection).  Cluster paths."""
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    frozen = json.loads(Path(a.frozen).read_text())
    ng = Path(a.ng)
    gtinfo = json.loads((ng / "gtinfo.json").read_text())
    man = json.loads((Path(a.lists) / "manifest.json").read_text())["scenes"]
    B = a.boot
    L = ["# Part A (frozen) on nightgen scenes\n", "frozen: " + json.dumps(frozen), ""]
    res = {}
    for split in ("val", "test"):
        lst = read_list(Path(a.lists) / f"{split}.txt")
        sds = {}
        for sset, sc in lst:
            if not (ng / "field" / f"{sc}.heat.npz").exists():
                continue
            sd = N.load_scene(ng / "field", ng / "out/sam/B/ngen", sc, sset, gtinfo, man, None)
            if sd is not None and sd.items:
                sds[sc] = sd
        R = Runner(sds)
        for rec in ("all", "v1", "v2"):
            sub = {sc: sd for sc, sd in sds.items() if rec == "all" or (sd.meta.get("recipe") or "v1") == rec}
            if not sub:
                continue
            arms = comparators(sub, None)
            arms["A1 (heatmap evidence, frozen)"] = {s_: e for s_, e in R.evals(frozen["A1"]).items() if s_ in sub}
            arms["A2 (A1 + priors, frozen)"] = {s_: e for s_, e in R.evals(frozen["A2"]).items() if s_ in sub}
            scenes = sorted(sub)
            name = {"val": "nightgen val", "test": "nightgen held-out"}[split] + f", recipe {rec}"
            L.append(f"\n## {name}: {len(scenes)} scenes\n")
            L.append(arm_table(arms, scenes, B, "H0 own names", "H0 geometric Hungarian renaming (count stage alone)", kcal=False))
            key = ["H0 own names", "H0 geometric Hungarian renaming (count stage alone)", "A1 (heatmap evidence, frozen)", "A2 (A1 + priors, frozen)", "H0 oracle identity (CEILING, uses GT)"]
            if rec == "all":
                L.append("\n### name-to-instance accuracy % by stratum\n")
                L.append(strata_table({k: arms[k] for k in key}, sub, scenes, B, "acc", np.mean))
                L.append("\n### per-name volume APE median % by stratum\n")
                L.append(strata_table({k: arms[k] for k in key}, sub, scenes, B, "name", np.median))
            U = {k: {w: N.units(arms[k], w) for w in ("name", "acc")} for k in key}
            hung = "H0 geometric Hungarian renaming (count stage alone)"
            for k in ("A1 (heatmap evidence, frozen)", "A2 (A1 + priors, frozen)"):
                L.append(f"\n- {k} vs Hungarian renaming: per-name APE paired delta {VS.fmt(VS.paired(U[k]['name'], U[hung]['name'], scenes, B))}; name accuracy paired delta of means (pp) {VS.fmt(paired_mean(U[k]['acc'], U[hung]['acc'], scenes, B))}")
    (out / "ng.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dev", "test", "ng"])
    ap.add_argument("--ng", default=None)
    ap.add_argument("--lists", default=None)
    ap.add_argument("--frozen", default=None)
    ap.add_argument("--root", default="/tmp/heat")
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=B_DEF)
    a = ap.parse_args(argv)
    {"dev": cmd_dev, "test": cmd_test, "ng": cmd_ng}[a.cmd](a)


if __name__ == "__main__":
    main()
