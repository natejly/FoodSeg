"""Reports of the heatmap task (local, numpy only): H1 diagnostics, H2 tuning + variants, H3 / G0 / H0 comparison.

    python -m eval.heat_report diag --field DIR [--field DIR2] --gtinfo gtinfo.json --out OUT
    python -m eval.heat_report h2   --field DIR --runs ROOT --list LIST --h0 TAG --gtinfo gtinfo.json --out OUT [--boot 2000]
    python -m eval.heat_report h3   --field DIR --runs ROOT --heat-runs ROOT2 --list LIST --h0 TAG --h3 TAG[,TAG..] ... --out OUT

`--runs` = a volseg run root (H0 / G0 run JSONs: ROOT/<tag>/B/<set>/<scene>.json), `--heat-runs` = the same layout for the H3 runs (S/heat/out).
Everything is DEV (pilot s9010xx + crowded N % 4 in (0, 1)); no TEST scene has a SAM 3 dump.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import heat_core as H
from eval import heat_diag as D
from eval import heat_score as S
from eval import heat_volume as HV
from eval import volseg_score as VS


def read_list(p: Path) -> list[tuple[str, str]]:
    return [(ln.split("\t")[0], Path(ln.split("\t")[1]).name) for ln in p.read_text().splitlines() if ln.strip()]


def md(rows: list[list[str]], header: list[str]) -> str:
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(r) + " |" for r in rows])


# ----------------------------------------------------------------------------- H1 diagnostics
def cmd_diag(a) -> None:
    out_md = []
    res = {}
    for field in a.field:
        field = Path(field)
        scenes = sorted(p.name[:-len(".gtlab.npz")] for p in field.glob("*.gtlab.npz"))
        per = {}
        for sc in scenes:
            try:
                Z, V = HV.load_scene(field, sc)
            except Exception:                                                          # noqa: BLE001
                continue
            G = dict(np.load(field / f"{sc}.gtlab.npz"))
            fg = V["t0.5__fg_roi"].astype(bool) if "t0.5__fg_roi" in V else None
            pr = HV.posterior_cfg(Z, {**HV.DEFAULT, "rescale": True}, fg)
            per[sc] = D.diag_scene(Z, G, rescaled_p=pr)
        res[str(field)] = per
        keys = ["acc_all_p", "acc_food_p", "acc_food_names_only_p", "acc_food_raw", "acc_food_names_only_raw", "acc_food_rescale", "acc_food_names_only_rescale", "acc_food_h0",
                "acc_bg_p", "acc_bg_h0", "acc_band_p", "acc_interior_p", "acc_band_h0", "acc_interior_h0", "nll_p", "brier_p", "brier_raw"]
        sc_all = sorted(per)

        def mean(k, w="n_food"):
            v = [(per[s][k], per[s].get(w, 1)) for s in sc_all if k in per[s] and np.isfinite(per[s][k])]
            return (np.mean([x for x, _ in v]), np.average([x for x, _ in v], weights=[max(y, 1) for _, y in v]), len(v)) if v else (float("nan"),) * 2 + (0,)
        out_md.append(f"## H1 diagnostics vs GT point labels: {field} ({len(sc_all)} scenes)\n")
        rows = [[k, f"{mean(k)[0]:.3f}", f"{mean(k)[1]:.3f}", str(mean(k)[2])] for k in keys]
        out_md.append(md(rows, ["metric", "scene mean", "point-weighted", "n scenes"]))
        # AUC
        au = {"a": [], "p": []}
        for s in sc_all:
            for n, d in per[s]["aucs"].items():
                au["a"].append(d["auc_a"])
                au["p"].append(d["auc_p"])
        out_md.append(f"\nPer-(scene, name) AUC of the name's evidence for 'GT point is this food' vs 'GT point is another food' ({len(au['a'])} names): "
                      f"raw a_k mean {np.nanmean(au['a']):.3f} (median {np.nanmedian(au['a']):.3f}); cross-name normalised p_k mean {np.nanmean(au['p']):.3f} (median {np.nanmedian(au['p']):.3f}); "
                      f"names with AUC_p >= 0.9: {np.mean(np.array(au['p']) >= 0.9) * 100:.0f} %, < 0.7: {np.mean(np.array(au['p']) < 0.7) * 100:.0f} %.\n")
        # confusion between touching foods (boundary band): fraction of band points predicted as the OTHER name
        conf_tot = 0
        wrong_nb = 0
        band_n = 0
        for s in sc_all:
            if "band_confusion" in per[s]:
                C = np.array(per[s]["band_confusion"])
                conf_tot += C.sum()
                wrong_nb += C.sum() - np.trace(C)
                band_n += per[s]["n_band"]
        out_md.append(f"Boundary band (labelled food points within 6 mm of another food's points, {int(band_n)} points in {sum(1 for s in sc_all if per[s].get('n_band'))} scenes): "
                      f"{100 * wrong_nb / max(conf_tot, 1):.1f} % of band points take another name (names-only argmax).\n")
        # entropy calibration
        e = np.concatenate([per[s]["ent_food"] for s in sc_all if "ent_food" in per[s]])
        c = np.concatenate([per[s]["correct_food"] for s in sc_all if "correct_food" in per[s]])
        qs = np.quantile(e, [0, 1 / 3, 2 / 3, 1.0])
        rows = []
        for i in range(3):
            m = (e >= qs[i]) & (e <= qs[i + 1])
            rows.append([f"{qs[i]:.2f}-{qs[i + 1]:.2f}", f"{100 * c[m].mean():.1f} %", str(int(m.sum()))])
        out_md.append("Entropy calibration on GT food points (names-only argmax correct vs per-point entropy tercile; every 7th point):\n")
        out_md.append(md(rows, ["entropy (nats)", "top-1 accuracy", "n"]))
        out_md.append(f"\nSpearman(entropy, correct) = {S.spearman(e, c):.3f}\n")
        # ablations of the posterior (point-weighted over labelled points): names-only top-1 on food points, 'all' accuracy incl. background, NLL
        abl = [("default (beta 1, eps .02, c_t .3)", {}), ("per-name rescale", {"rescale": True}), ("no generic-food evidence (c_t term off)", {"use_generic": False}),
               ("no background evidence (b = 0)", {"use_bg": False}), ("beta 0.5", {"beta": 0.5}), ("beta 2", {"beta": 2.0}), ("beta 3 + rescale", {"beta": 3.0, "rescale": True}),
               ("beta 5 + rescale", {"beta": 5.0, "rescale": True}), ("rescale + explain-away (POST-HOC)", {"rescale": True, "resid": True})]
        rows = []
        Zc = {sc: HV.load_scene(field, sc) for sc in scenes}
        for lab, o in abl:
            nf = ncf = na = nca = 0
            nll = 0.0
            for sc in scenes:
                Z, V = Zc[sc]
                G = dict(np.load(field / f"{sc}.gtlab.npz"))
                y, nm = D.gt_classes(Z, G)
                K = len(nm)
                fg = V["t0.5__fg_roi"].astype(bool) if "t0.5__fg_roi" in V else None
                p = HV.posterior_cfg(Z, {**HV.DEFAULT, **o}, fg)
                ok = y >= 0
                f = (y >= 0) & (y < K)
                nf += f.sum()
                ncf += (H.food_names(p).argmax(1)[f] == y[f]).sum()
                na += ok.sum()
                nca += (p.argmax(1)[ok] == y[ok]).sum()
                nll += -np.log(np.clip(p[ok][np.arange(ok.sum()), y[ok]], 1e-6, 1)).sum()
            rows.append([lab, f"{100 * ncf / nf:.1f}", f"{100 * nca / na:.1f}", f"{nll / na:.3f}"])
        out_md.append("\nH1 ablations (point-weighted over all labelled points of all scenes):\n")
        out_md.append(md(rows, ["posterior variant", "names-only top-1 on GT food points %", "top-1 over names + background, all labelled points %", "NLL (nats / point)"]))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "diag.md").write_text("\n".join(out_md))
    (a.out / "diag.json").write_text(json.dumps(res, default=float))
    print("\n".join(out_md))


# ----------------------------------------------------------------------------- H2
def allocs_for(field: Path, scenes: list[str], cfg: dict, cache: dict, Zs: dict) -> dict:
    key = json.dumps(cfg, sort_keys=True)
    if key not in cache:
        res = {}
        for sc in scenes:
            Z, V = Zs[sc]
            res[sc] = HV.scene_alloc(Z, V, None, cfg)
        cache[key] = res
    return cache[key]


def oracle_allocs(field: Path, scenes: list[str], Zs: dict, cfg: dict) -> dict:
    """H2 with the GT point labels as the heatmap (one-hot on GT food points of the oracle names, the default p elsewhere): the floor of the allocation approach."""
    out = {}
    for sc in scenes:
        Z, V = Zs[sc]
        G = dict(np.load(field / f"{sc}.gtlab.npz"))
        y, names = D.gt_classes(Z, G)
        p = HV.posterior_cfg(Z, cfg).copy()
        K = len(names)
        m = (y >= 0) & (y < K)
        p[m] = np.eye(K + 1)[y[m]]
        Z2 = {**Z, "p_override": p}
        out[sc] = HV.scene_alloc(Z2, V, None, {**cfg, "fg": "h0", "smooth": None, "method": "col"})
    return out


def oracle_hard_allocs(field: Path, scenes: list[str], Zs: dict, key: str = "h0") -> dict:
    """GT point labels (nearest GT point within 5 mm; unlabelled foreground points take the label of the nearest labelled point within 20 mm) as HARD labels and the
    adopted owner rule on the region carve: what the volume stage's allocation gives with perfect surface labels (a floor of every labelling method; uses GT, diagnostic only)."""
    from scipy.spatial import cKDTree
    out = {}
    for sc in scenes:
        Z, V = Zs[sc]
        y, names = D.gt_classes(Z, dict(np.load(field / f"{sc}.gtlab.npz")))
        K = len(names)
        L = y >= 0
        if L.any():
            d, j = cKDTree(Z["xyz"][L].astype(float)).query(Z["xyz"].astype(float))
            y = np.where(~L & (d < 0.02), y[L][j], y)
        lab = np.where((y >= 0) & (y < K), y + 1, 0).astype(np.int32)
        out[sc] = HV.alloc_labels(Z, V, key, lab, names)
    return out


def strata(scenes, gm, gi_scene):
    cont = {s: gi_scene[s]["container"] for s in scenes}
    sparse = lambda s: s.startswith("s9010")           # noqa: E731
    return [("all", lambda s: True, None), ("sparse (pilot)", sparse, None), ("crowded", lambda s: not sparse(s), None),
            ("plate", lambda s: cont[s] == "plate", None), ("bowl", lambda s: cont[s] != "plate", None),
            ("touches other food", lambda s: True, lambda m: m["touch"] == "touch_diff"), ("touches same-name only", lambda s: True, lambda m: m["touch"] == "touch_same"),
            ("isolated", lambda s: True, lambda m: m["touch"] == "isolated"),
            ("name has >= 2 instances", lambda s: True, lambda m: m["dup"]), ("single-instance name", lambda s: True, lambda m: not m["dup"])]


def arm_table(arms: dict, ref: str, scenes: list[str], gm: dict, B: int, ref2=None) -> str:
    """ref = primary reference arm label, ref2 = one more label or a list of labels (paired deltas of the per-name APE, same scenes, scene-clustered bootstrap)."""
    refs = [ref] + ([ref2] if isinstance(ref2, str) else list(ref2 or []))
    rows = []
    U = {k: S.name_units(v, scenes, gm) for k, v in arms.items()}
    for k, v in arms.items():
        r = [k, str(sum(len(x) for x in U[k].values())), S.summarize(U[k], scenes, B), S.summarize(U[k], scenes, B, fn=np.mean)]
        r += ["ref" if k == rf else S.delta(U[k], U[rf], scenes, B) for rf in refs]
        r += [S.summarize(S.scan_units(v, scenes), scenes, B), S.summarize(S.name_units(v, scenes, gm, signed=True), scenes, B),
              S.summarize(S.misalloc(v, scenes), scenes, B), S.summarize(S.misalloc(v, scenes, True), scenes, B)]
        rows.append(r)
    hdr = ["arm", "n names", "per-name median APE %", "per-name mean APE %"] + [f"paired delta vs {rf}" for rf in refs] + \
          ["per-scan total median APE %", "name bias (median signed %)", "mis-allocated % of plate vol", "of which pure allocation (total rescaled)"]
    return md(rows, hdr)


def cmd_h2(a) -> None:
    field = Path(a.field)
    gi = json.loads(Path(a.gtinfo).read_text())
    lst = read_list(Path(a.list))
    avail = [sc for sset, sc in lst if (field / f"{sc}.vol.npz").exists() and (field / f"{sc}.heat.npz").exists()]
    gi_scene = {sc: gi[f"{sset}:{sc}"] for sset, sc in lst}
    Zs = {sc: HV.load_scene(field, sc) for sc in avail}
    # scenes where the default region carve worked
    scenes = [sc for sc in avail if int(Zs[sc][1]["t0.5__used"]) == 1 and int(Zs[sc][1]["h0__used"]) == 1]
    gm = {sc: S.gt_names(gi_scene[sc])[1] for sc in scenes}
    root = Path(a.runs)
    B = a.boot
    arms: dict = {}
    for nk, lab in (("names", "H0 (owner-named items)"), ("namesP", "H0 (pipeline item names)")):
        arms[lab] = S.from_runs(root, a.h0, "B", "raw", [(s, c) for s, c in lst if c in scenes], gi, nk)
    if a.g0:
        for nk, lab in (("names", "G0 (owner-named)"), ("namesP", "G0 (pipeline names)")):
            arms[lab] = S.from_runs(root, a.g0, "B", "raw", [(s, c) for s, c in lst if c in scenes], gi, nk)
    cache: dict = {}
    L = [f"# H2 report: {field}\n", f"scenes with a region carve: {len(scenes)} of {len(lst)} listed ({len(avail)} with heat files); baseline tag {a.h0}; bootstrap {B} scene-clustered draws; DEV only.\n"]
    # --- emulation check
    hard = S.from_alloc(allocs_for(field, scenes, {"fg": "h0", "method": "hard"}, cache, Zs), gi_scene)
    # --- tuning: beta, then fg, then smoothing, selection by pooled median per-name APE (DEV, in-sample) with LOSO next to it
    def units_of(cfg):
        return S.name_units(S.from_alloc(allocs_for(field, scenes, cfg, cache, Zs), gi_scene), scenes, gm)
    steps = []
    base = dict(HV.DEFAULT)
    grids = [("rescale", [{"rescale": r} for r in (False, True)]), ("beta", [{"beta": b} for b in (0.5, 1.0, 2.0, 3.0, 5.0)]), ("fg", [{"fg": f} for f in ("h0", "t0.3", "t0.5", "t0.7")]),
             ("smooth", [{"smooth": s} for s in (None, {"iters": 5}, {"iters": 15}, {"iters": 40})]), ("method", [{"method": m} for m in ("col", "vox")])]
    chosen = dict(base)
    tune_rows = []
    for name, opts in grids:
        ub = {}
        for o in opts:
            cfg = {**chosen, **o}
            lab = f"{name}={json.dumps(list(o.values())[0])}"
            ub[lab] = (cfg, units_of(cfg))
        pm = {lab: S.pooled_median(u, scenes) for lab, (cfg, u) in ub.items()}
        best = min(pm, key=pm.get)
        lo, pick = S.loso({lab: u for lab, (cfg, u) in ub.items()}, scenes)
        for lab, (cfg, u) in ub.items():
            tune_rows.append([lab, f"{pm[lab]:.2f}", "<- chosen" if lab == best else ""])
        tune_rows.append([f"{name}: LOSO (selection without the scene)", f"{S.pooled_median(lo, scenes):.2f}", f"picks: " + ", ".join(f"{k}x{v}" for k, v in sorted({p: list(pick.values()).count(p) for p in set(pick.values())}.items()))])
        chosen = ub[best][0]
    L.append("## Tuning path (DEV, pooled median per-name APE %, in-sample; chosen config feeds the next step)\n")
    L.append(md(tune_rows, ["step", "pooled median APE %", ""]))
    L.append(f"\nChosen: `{json.dumps(chosen)}`\n")
    # --- named arms
    named = {"H2-hard (owner rule on H0 labels; emulation check)": hard,
             "H2-raw (beta 1, column, tau 0.5)": S.from_alloc(allocs_for(field, scenes, base, cache, Zs), gi_scene),
             "H2-vox (beta 1, voxel kNN)": S.from_alloc(allocs_for(field, scenes, {**base, "method": "vox"}, cache, Zs), gi_scene),
             "H2-raw, H0 foreground": S.from_alloc(allocs_for(field, scenes, {**base, "fg": "h0"}, cache, Zs), gi_scene),
             "H2-sharp (tuned beta)": S.from_alloc(allocs_for(field, scenes, {**base, "beta": chosen["beta"]}, cache, Zs), gi_scene),
             "H2-smooth (iters 15, beta 1)": S.from_alloc(allocs_for(field, scenes, {**base, "smooth": {"iters": 15}}, cache, Zs), gi_scene),
             "H2-best (chosen path)": S.from_alloc(allocs_for(field, scenes, chosen, cache, Zs), gi_scene),
             "H2-best, H0 foreground": S.from_alloc(allocs_for(field, scenes, {**chosen, "fg": "h0"}, cache, Zs), gi_scene)}
    named["H2-best + explain-away (POST-HOC)"] = S.from_alloc(allocs_for(field, scenes, {**chosen, "resid": True}, cache, Zs), gi_scene)
    named["H2-oracle: GT point labels as p (DIAGNOSTIC, uses GT)"] = S.from_alloc(oracle_allocs(field, scenes, Zs, chosen), gi_scene)
    named["H2-oracle-hard: GT labels + owner rule on the H0 region (DIAGNOSTIC, uses GT)"] = S.from_alloc(oracle_hard_allocs(field, scenes, Zs), gi_scene)
    arms.update(named)
    ref = "H0 (owner-named items)"
    L.append("## Per-name volume APE, all scenes\n")
    L.append("Reference arms: **H0 (owner-named items)** credits every kept baseline item with the name of the GT item it overlaps most (an oracle on item identity: an upper bound for the baseline); "
             "**H0 / G0 (pipeline item names)** credit items by the name the pipeline itself gave them (names missing -> volume unassigned).  H2 never uses GT for naming.\n")
    L.append(arm_table(arms, ref, scenes, gm, B, [k for k in ("G0 (pipeline names)", "H0 (pipeline item names)") if k in arms]))
    L.append("\nLOSO estimate of the chosen path is in the tuning table above; the arm rows are in-sample on the same DEV scenes (no TEST exists).\n")
    # --- strata for a few arms
    sel = {k: arms[k] for k in ("H0 (owner-named items)", "H0 (pipeline item names)", "H2-hard (owner rule on H0 labels; emulation check)", "H2-raw (beta 1, column, tau 0.5)", "H2-best (chosen path)")}
    for tname, scf, itf in [(s[0], s[1], s[2]) for s in strata(scenes, gm, gi_scene)]:
        pass
    rows = []
    for sname, scf, itf in strata(scenes, gm, gi_scene):
        scs = [s for s in scenes if scf(s)]
        row = [sname]
        for k, v in sel.items():
            u = S.name_units(v, scs, gm, itf)
            row.append(S.summarize(u, scs, B) + f" (n={sum(len(x) for x in u.values())})" if scs else "n/a")
        rows.append(row)
    L.append("\n## Per-name median APE by stratum (names without a stratum member are skipped)\n")
    L.append(md(rows, ["stratum"] + list(sel)))
    # --- calibration of the best arm
    est = allocs_for(field, scenes, chosen, cache, Zs)
    ent, amb, err = [], [], []
    for sc in scenes:
        al = est[sc]
        gv, _ = S.gt_names(gi_scene[sc])
        for n, g in gv.items():
            if g > 0 and n in al["feats"]:
                ent.append(al["feats"][n]["ent"])
                amb.append(al["feats"][n]["amb"])
                err.append(abs(al["est"].get(n, 0.0) / g - 1) * 100)
    ent, amb, err = map(np.array, (ent, amb, err))
    qs = np.quantile(ent, [0, 0.25, 0.5, 0.75, 1.0])
    rows = []
    for i in range(4):
        m = (ent >= qs[i]) & (ent <= qs[i + 1])
        rows.append([f"{qs[i]:.2f}-{qs[i + 1]:.2f}", str(int(m.sum())), f"{np.median(err[m]):.1f}", f"{np.mean(err[m]):.1f}"])
    L.append("\n## Calibration: does the entropy of a food's points predict its volume error? (H2-best, n = %d (scene, name) units)\n" % len(err))
    L.append(md(rows, ["quartile of mean point entropy of the food's allocation", "n", "median APE %", "mean APE %"]))
    L.append(f"\nSpearman(mean entropy, APE) = {S.spearman(ent, err):.3f}; Spearman(ambiguous volume share, APE) = {S.spearman(amb, err):.3f}.\n")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "h2.md").write_text("\n".join(L))
    (a.out / "h2.json").write_text(json.dumps({"chosen": chosen, "scenes": scenes}, default=float))
    print("\n".join(L))


def cmd_h3(a) -> None:
    from eval import heat_h3 as H3
    field = Path(a.field)
    gi = json.loads(Path(a.gtinfo).read_text())
    lst = read_list(Path(a.list))
    gi_scene = {sc: gi[f"{sset}:{sc}"] for sset, sc in lst}
    tags = a.h3.split(",")
    root, hroot = Path(a.runs), Path(a.heat_runs)
    B = a.boot
    # scenes where every arm has a result
    ok = []
    for sset, sc in lst:
        fs = [root / a.h0 / "B" / sset / f"{sc}.json"] + [hroot / t / "B" / sset / f"{sc}.json" for t in tags]
        if a.g0:
            fs.append(root / a.g0 / "B" / sset / f"{sc}.json")
        if all(f.exists() and "error" not in json.loads(f.read_text()) and json.loads(f.read_text()).get("gt_match") for f in fs) and (field / f"{sc}.heat.npz").exists():
            ok.append((sset, sc))
    scenes = [sc for _, sc in ok]
    gm = {sc: S.gt_names(gi_scene[sc])[1] for sc in scenes}
    arms = {}
    for nk, lab in (("names", "H0 (owner-named items)"), ("namesP", "H0 (pipeline item names)")):
        arms[lab] = S.from_runs(root, a.h0, "B", "raw", ok, gi, nk)
    if a.g0:
        for nk, lab in (("names", "G0 (owner-named)"), ("namesP", "G0 (pipeline names)")):
            arms[lab] = S.from_runs(root, a.g0, "B", "raw", ok, gi, nk)
    if a.h2cfg:
        cfg = {**HV.DEFAULT, **json.loads(a.h2cfg)}
        al = {}
        for sc in scenes:
            Z, V = HV.load_scene(field, sc)
            al[sc] = HV.scene_alloc(Z, V, None, cfg)
        arms["H2-best (region allocation, soft)"] = S.from_alloc(al, gi_scene)
    for t in tags:
        arms[f"{t} (owner-named items)"] = S.from_runs(hroot, t, "B", "raw", ok, gi, "names")
        arms[f"{t} (pipeline item names = H3 names)"] = S.from_runs(hroot, t, "B", "raw", ok, gi, "namesP")
    L = [f"# H3 report: {field}\n", f"{len(scenes)} scenes with every arm (of {len(lst)} listed); H3 labels fed to the real run_meal volume stage (volseg_run --masks seg); split: {a.split}; bootstrap {B} scene-clustered draws.\n"]
    refs = ["H0 (owner-named items)"] + ([k for k in ("G0 (pipeline names)",) if k in arms]) + ["H0 (pipeline item names)"]
    L.append(arm_table(arms, refs[0], scenes, gm, B, refs[1:]))
    # calibration for the first H3 tag: per-name mean entropy of the points H3 gave that name vs the real-run APE
    ent, err = [], []
    t = tags[0]
    for sc in scenes:
        Z, V = HV.load_scene(field, sc)
        kwf = hroot.parent.parent / "segs" / field.name / t / "kw.json"
        kw = {**H3.DEFAULTS, **(json.loads(a.h3kw) if a.h3kw else json.loads(kwf.read_text()) if kwf.exists() else {})}
        lab, inst_names, info = H3.solve_scene(Z, kw)
        gv, _ = S.gt_names(gi_scene[sc])
        am = arms[f"{t} (pipeline item names = H3 names)"][sc]["names"]
        for n, g in gv.items():
            idx = [i + 1 for i, nm in enumerate(inst_names) if nm == n]
            m = np.isin(lab, idx)
            if g > 0 and m.sum() > 20:
                ent.append(float(Z["entropy"][m].mean()))
                err.append(abs(am[n][1] / g - 1) * 100)
    ent, err = np.array(ent), np.array(err)
    if len(err) > 5:
        L.append(f"\nCalibration ({t}): Spearman(mean entropy of the points labelled with the name, per-name APE) = {S.spearman(ent, err):.3f} over {len(err)} (scene, name) units; "
                 f"median APE of the lowest-entropy half {np.median(err[ent <= np.median(ent)]):.1f} % vs the highest {np.median(err[ent > np.median(ent)]):.1f} %.\n")
    rows = []
    sel = {k: arms[k] for k in arms if k.startswith(("H0 (owner", "G0 (pipeline", "H2-best", tags[0]))}
    for sname, scf, itf in strata(scenes, gm, gi_scene):
        scs = [s for s in scenes if scf(s)]
        row = [sname]
        for k, v in sel.items():
            u = S.name_units(v, scs, gm, itf)
            row.append(S.summarize(u, scs, B) + f" (n={sum(len(x) for x in u.values())})" if scs else "n/a")
        rows.append(row)
    L.append("\n## Per-name median APE by stratum\n")
    L.append(md(rows, ["stratum"] + list(sel)))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "h3.md").write_text("\n".join(L))
    print("\n".join(L))


def cmd_extras(a) -> None:
    """(a) instance-level fidelity of the region emulation (owner rule on the baseline labels vs the baseline's own item volumes);
    (b) the H3 lambda / min_share grid with the fast owner-rule stand-in (name level, volumes by heat_volume.alloc_labels)."""
    from eval import heat_h3 as H3
    field = Path(a.field)
    gi = json.loads(Path(a.gtinfo).read_text())
    lst = read_list(Path(a.list))
    gi_scene = {sc: gi[f"{sset}:{sc}"] for sset, sc in lst}
    scenes = [sc for _, sc in lst]
    Zs = {sc: HV.load_scene(field, sc) for sc in scenes}
    gm = {sc: S.gt_names(gi_scene[sc])[1] for sc in scenes}
    L = ["# Extras\n"]
    dev = {"carve": [], "plane": []}
    for sset, sc in lst:
        Z, V = Zs[sc]
        key = "h0"
        b = json.loads((Path(a.runs) / a.h0 / "B" / sset / f"{sc}.json").read_text())
        ref = {int(i["id"]): float(i.get("volume_pipeline_ml") if i.get("volume_pipeline_ml") is not None else i["volume_ml"]) for i in b["items"]}
        lab = Z["h0_label"]
        ids = sorted(set(int(i) for i in lab[(lab > 0) & (lab < 252)]))
        # every baseline instance is its own class (names = instance ids)
        names = [str(i) for i in ids]
        Z2 = {**Z, "names": names}
        r = HV.alloc_labels(Z2, V, key, np.array([ids.index(int(i)) + 1 if (0 < i < 252) else 0 for i in lab], np.int32), names)
        for i in ids:
            if i in ref and ref[i] > 5:
                dev[str(V[f"{key}__mode"])].append(abs(r["est"][str(i)] / ref[i] - 1) * 100)
    allv = np.array(dev["carve"] + dev["plane"])
    L.append(f"## Region emulation vs the baseline's own per-item volumes ({a.h0}, items > 5 mL)\n\nn = {len(allv)} items; median |deviation| {np.median(allv):.1f} %, p90 {np.percentile(allv, 90):.1f} %; "
             f"carved scenes n = {len(dev['carve'])} median {np.median(dev['carve']):.1f} %, plane-closing scenes n = {len(dev['plane'])} median {np.median(dev['plane']):.1f} %.\n")
    rows = []
    for lam in (0.5, 1, 2, 4):
        for ms in (0.0, 0.15):
            kw = {**H3.DEFAULTS, **json.loads(a.h3kw), "lam": lam, "min_share": ms}
            al = {}
            for sc in scenes:
                Z, V = Zs[sc]
                lab, nm, info = H3.solve_scene(Z, kw)
                al[sc] = HV.alloc_labels(Z, V, "h0", lab, nm)
            U = S.name_units(S.from_alloc(al, gi_scene), scenes, gm)
            rows.append([str(lam), str(ms), f"{S.pooled_median(U, scenes):.1f}", f"{np.mean(np.concatenate(list(U.values()))):.1f}"])
    L.append("## H3 grid with the fast stand-in (pooled per-name APE %, DEV, in-sample)\n")
    L.append(md(rows, ["lambda", "min_share", "median", "mean"]))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "extras.md").write_text("\n".join(L))
    print("\n".join(L))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("diag")
    d.add_argument("--field", action="append", required=True)
    d.add_argument("--gtinfo")
    d.add_argument("--out", type=Path, required=True)
    h = sub.add_parser("h2")
    h.add_argument("--field", required=True)
    h.add_argument("--runs", required=True)
    h.add_argument("--list", required=True)
    h.add_argument("--h0", required=True)
    h.add_argument("--g0")
    h.add_argument("--gtinfo", required=True)
    h.add_argument("--out", type=Path, required=True)
    h.add_argument("--boot", type=int, default=2000)
    t = sub.add_parser("h3")
    t.add_argument("--field", required=True)
    t.add_argument("--runs", required=True)
    t.add_argument("--heat-runs", required=True)
    t.add_argument("--list", required=True)
    t.add_argument("--h0", required=True)
    t.add_argument("--g0")
    t.add_argument("--h3", required=True)
    t.add_argument("--split", default="DEV", help="label printed in the report (DEV | TEST)")
    t.add_argument("--h2cfg")
    t.add_argument("--h3kw", help="JSON kw of the first H3 tag (default: kw.json next to the segs, else the module defaults)")
    t.add_argument("--gtinfo", required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--boot", type=int, default=2000)
    x = sub.add_parser("extras")
    x.add_argument("--field", required=True)
    x.add_argument("--runs", required=True)
    x.add_argument("--list", required=True)
    x.add_argument("--h0", required=True)
    x.add_argument("--h3kw", default='{"rescale":true,"beta":3.0,"count":true}')
    x.add_argument("--gtinfo", required=True)
    x.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    {"diag": cmd_diag, "h2": cmd_h2, "h3": cmd_h3, "extras": cmd_extras}[a.cmd](a)


if __name__ == "__main__":
    main()
