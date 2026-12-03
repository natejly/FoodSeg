"""Test bed 2: plated MF3D scenes, offline re-pricing of another agent's stored end-to-end run (kcalgoal). CPU only. Registered in docs/KCAL_PATHS.md.

    cd pipeline
    # fetch (read-only, once; see docs/KCAL_PATHS.md): runs/<arm>/kcalgoal/*.json + *.lift.npz and truth.json from $S/kcalgoal/e2e and $P/kcalgoal into /tmp/kcalpath/kcalgoal_data
    PYTHONPATH=. python -m eval.kcalpath_plated run [--data /tmp/kcalpath/kcalgoal_data] [--frozen ../results/kcalpath/FROZEN.json] [--p6 FILE ...]

Truth per scene = sum of kcal of the scored GT items (volume > 1 mL, not off_container) from truth.json (sheet energy x scale^3). Conditions:
  vlm       pipeline items of the VLM-name run (names = VLM, volumes = stored carved volumes)
  gtnames   pipeline items of the GT-names run (SAM masks, oracle names)
  gtmasks   pipeline items of the GT-names + GT-masks run
  truthvol  the truth items themselves (true volume, oracle name): the conversion alone
Per-scan total APE = 100 |sum of predicted kcal over EVERY kept item - truth| / truth (extras and fragments are in the total, a missed item is simply absent, as in eval.kcal_e2e_plated).
Paths (parameters frozen from bed 1 TUNE, nothing is tuned here): P1 per item; P1n = P1 per name (P3: volumes summed per effective name, then priced); P2 / P2n; P5 (count = 1 per instance); P7;
P4 top-down: total volume x sum_n f_n e_n with e_n the P1 energy density of name n and fractions f_n from (a) pipeline per-name volumes (identity with P1n up to rule non-linearity), (b) visible lifted
point shares (points per instance in <scene>.lift.npz, a proxy for visible surface area), (c) equal shares over distinct names, (d) oracle fractions (true volume share per oracle name; only in oracle-name conditions).
Energy-weighted error view (oracle-name conditions): misplaced-volume kcal = sum_n |V_pred,n - V_true,n| x e_n / true kcal, and boundary cancellation = 1 - |sum_n err_n| / sum_n |err_n| (err_n = per-name kcal error).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import kcalpath_core as K  # noqa: E402
from eval.kcalpath_run import comp_for  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "kcalpath"
ARMS = {"vlm": "vlm", "gtnames": "gtnames", "gtmasks": "gtmasks"}


def truth_scene(t):
    items = [i for i in t["items"] if i["volume_ml"] > 1.0 and not i.get("off_container")]
    return items, sum(i["kcal"] for i in items)


def split_of(scene: str) -> str:
    return "dev" if int(scene[1:]) % 4 in (0, 1) else "test"


def load(data: Path):
    truth = json.loads((data / "truth.json").read_text())
    runs = {}
    for arm in ARMS:
        d = data / "runs" / arm / "kcalgoal"
        for f in sorted(d.glob("s*.json")):
            if f.name.endswith(".lift.json"):
                continue
            runs.setdefault(f.stem, {})[arm] = json.loads(f.read_text())
    return truth, runs


def item_points(run_json, npz: Path):
    """points per item from lift labels (mask_ids -> item); {} when the npz is absent."""
    if not npz.exists():
        return {}
    lab = np.load(npz, allow_pickle=True)["lift_label"]
    cnt = {int(v): int(c) for v, c in zip(*np.unique(lab, return_counts=True))}
    return {it["id"]: sum(cnt.get(m, 0) for m in it.get("mask_ids", [])) for it in run_json["items"]}


class Item:
    __slots__ = ("name", "v", "fp", "hh", "pts", "ctx", "stored_kcal")

    def __init__(self, name, v, fp, hh, pts, ctx, stored_kcal=None):
        self.name, self.v, self.fp, self.hh, self.pts, self.ctx, self.stored_kcal = name, v, fp, hh, pts, ctx, stored_kcal


def pipeline_items(run, pts, F):
    out = []
    for it in run["items"]:
        if it.get("volume_ml") is None or not it.get("name"):
            continue
        c = F.get(it["name"], it.get("footprint_cm2"), it.get("height_mm"))
        v = float(it["volume_ml"])
        m1 = c.p1_mass(v)
        if it.get("mass_g") and m1 > 0 and not c.thin(v):
            v *= it["mass_g"] / m1          # the stored run applied a learned scene correction after the volume stage: folded into the volume so that P1 reproduces the stored mass exactly
        out.append(Item(c.name, v, it.get("footprint_cm2"), it.get("height_mm"), pts.get(it["id"], 0), c, it.get("kcal")))
    return out


def truth_items(items, F):
    out = []
    for it in items:
        c = F.get(it["name"])
        out.append(Item(c.name, float(it["volume_ml"]), None, None, 0, c, it["kcal"]))
    return out


def price_scene(items, conv, p6, cfg, F, per_name=False, prior=False, variant="l1b"):
    """(total kcal, {name: kcal}); per_name sums volumes (and footprints) of one name before pricing (P3)."""
    kw = dict(alpha=cfg["alpha"], lam=cfg["lam"] if prior else 0.0, tau=cfg["tau"])
    names: dict = {}
    if per_name:
        g: dict = {}
        for it in items:
            d = g.setdefault(it.name, dict(v=0.0, fp=0.0, hh=0.0, has=False))
            d["v"] += it.v
            d["fp"] += it.fp or 0.0
            d["hh"] = max(d["hh"], it.hh or 0.0)
            d["has"] = d["has"] or it.fp is not None
        for nm, d in g.items():
            c = F.get(nm, d["fp"] if d["has"] else None, d["hh"] if d["has"] else None)
            names[nm] = K.price(c, d["v"], conv, comp=comp_for(c, p6, variant), **kw)["kcal"]
    else:
        for it in items:
            names[it.name] = names.get(it.name, 0.0) + K.price(it.ctx, it.v, conv, comp=comp_for(it.ctx, p6, variant), **kw)["kcal"]
    return sum(names.values()), names


def energy_density(F, name):
    c = F.get(name)
    return K.price(c, 100.0, "P1")["kcal"] / c.vol_eff(100.0)


def topdown(items, frac, F, truth_share=None):
    """total effective volume x sum_n f_n e_n; frac a (pipeline volumes) | b (lifted points) | c (equal) | d (oracle true shares). nan when no fractions exist."""
    if not items:
        return 0.0
    vol, pts = {}, {}
    for it in items:
        vol[it.name] = vol.get(it.name, 0.0) + it.ctx.vol_eff(it.v)
        pts[it.name] = pts.get(it.name, 0) + it.pts
    vtot = sum(vol.values())
    f = {"a": vol, "b": pts if sum(pts.values()) > 0 else None, "c": {n: 1.0 for n in vol}, "d": truth_share}[frac]
    if not f or sum(f.values()) <= 0:
        return float("nan")
    tot = sum(f.values())
    return vtot * sum(f[n] / tot * energy_density(F, n) for n in f)


def energy_view(items, tix):
    """oracle-name conditions: V-only kcal error per name with TRUE energy density e_n = true kcal / true volume. gross = sum|err|, net = sum err,
    misalloc = net error after rescaling the pipeline total volume to the true total (pure boundary / allocation error); all as share of true kcal."""
    tv, tk = {}, {}
    for it in tix:
        tv[it.name] = tv.get(it.name, 0.0) + it.v
        tk[it.name] = tk.get(it.name, 0.0) + it.stored_kcal
    pv = {}
    for it in items:
        pv[it.name] = pv.get(it.name, 0.0) + it.v
    kt = sum(tk.values())
    if kt <= 0 or sum(pv.values()) <= 0:
        return None
    s = sum(tv.values()) / sum(pv.values())
    errs, mis = [], []
    for n in set(tv) | set(pv):
        e = tk[n] / tv[n] if n in tv and tv[n] > 0 else None
        if e is None:
            continue
        errs.append((pv.get(n, 0.0) - tv[n]) * e)
        mis.append((pv.get(n, 0.0) * s - tv[n]) * e)
    gross = sum(abs(x) for x in errs)
    return dict(gross=100 * gross / kt, net=100 * abs(sum(errs)) / kt, misalloc=100 * abs(sum(mis)) / kt, cancel=(1 - abs(sum(errs)) / gross) if gross > 0 else float("nan"))


def run_rows(a):
    from eval import densagent_score as ds
    from eval.kcalpath_run import load_p6
    fm, e1, N, M, dt = ds.setup("L1b")
    cfg = json.loads(Path(a.frozen).read_text()) if Path(a.frozen).exists() else None
    if cfg is None:
        raise SystemExit("FROZEN.json missing: run kcalpath_run tune + freeze first (bed-2 parameters are the bed-1 TUNE selection)")
    cfg = cfg.get("selected", cfg)
    p6 = load_p6(a.p6)
    truth, runs = load(Path(a.data))
    F = K.CtxFactory(e1, N, M, dt)
    rows = []
    for sc, arms in sorted(runs.items()):
        if sc not in truth or not all(arm in arms for arm in ARMS):
            continue                                          # only scenes finished in all three arms (paired)
        titems, ktrue = truth_scene(truth[sc])
        if ktrue <= 0:
            continue
        tix = truth_items(titems, F)
        tshare = {}
        for it in tix:
            tshare[it.name] = tshare.get(it.name, 0.0) + it.ctx.vol_eff(it.v)
        conds = {"truthvol": tix}
        for arm in ARMS:
            pts = item_points(arms[arm], Path(a.data) / "runs" / arm / "kcalgoal" / f"{sc}.lift.npz")
            conds[arm] = pipeline_items(arms[arm], pts, F)
        r = dict(scene=sc, split=split_of(sc), ktrue=ktrue, n_true=len(titems), container=truth[sc].get("container"))
        for cn, items in conds.items():
            r[f"{cn}|n_items"] = len(items)
            if cn != "truthvol":
                r[f"{cn}|STORED"] = sum(it.stored_kcal or 0.0 for it in items)
            for conv in ("P1", "P2", "P5"):
                for prior in (False, True):
                    r[f"{cn}|{conv}|item|{'prior' if prior else 'noprior'}"] = price_scene(items, conv, p6, cfg, F, False, prior)[0]
                if conv != "P5":                                  # P5 is per instance by definition (count x unit portion); a per-name P5 has no count
                    r[f"{cn}|{conv}|name|noprior"] = price_scene(items, conv, p6, cfg, F, True)[0]
            if p6:
                for var in ("p6_nonstrict", "p6_always", "p6_composite"):
                    r[f"{cn}|P1|item|noprior|{var}"] = price_scene(items, "P1", p6, cfg, F, False, False, var)[0]
                    r[f"{cn}|P1|name|noprior|{var}"] = price_scene(items, "P1", p6, cfg, F, True, False, var)[0]
            for fr in ("a", "b", "c") + (("d",) if cn != "vlm" else ()):
                r[f"{cn}|P4{fr}"] = topdown(items, fr, F, tshare)
            if cn in ("gtnames", "gtmasks"):
                ev = energy_view(items, tix)
                if ev:
                    r.update({f"{cn}|energy|{k}": v for k, v in ev.items()})
        rows.append(r)
    return rows, cfg


def report(rows, a, cfg):
    keys = [k for k in rows[0] if k.count("|") >= 1 and not k.endswith("n_items") and "|energy|" not in k and True]
    L = [f"# kcal paths, test bed 2 (plated MF3D scenes, offline re-pricing of the kcalgoal run): {len(rows)} scenes finished in all arms "
         f"({sum(r['split'] == 'dev' for r in rows)} dev / {sum(r['split'] == 'test' for r in rows)} test by scene-number rule)", "",
         f"frozen parameters (bed-1 TUNE): alpha {cfg['alpha']}, lam {cfg['lam']}, tau {cfg['tau']}; P6 names available: {len(a.p6)} files", "",
         "per-scan total kcal APE, median [95% CI, scene bootstrap]; delta = paired difference of medians vs P1 per item (no prior) in the same condition", ""]
    for sub, name in (("all", "all finished scenes"), ("test", "TEST-numbered scenes only")):
        rs = [r for r in rows if sub == "all" or r["split"] == "test"]
        if len(rs) < 3:
            continue
        cats = [r["scene"] for r in rs]
        L += [f"## {name} (n={len(rs)})", "", "| condition | path | median [CI] | mean | delta vs P1 item [CI] | n |", "|---|---|---|---|---|---|"]
        for k in keys:
            cond = k.split("|")[0]
            ref = f"{cond}|P1|item|noprior"
            if k not in rs[0] or ref not in rs[0]:
                continue
            ape = [K.ape(r[k], r["ktrue"]) for r in rs]
            ar = [K.ape(r[ref], r["ktrue"]) for r in rs]
            m = K.boot_median(ape, cats, n=a.boot)
            d = K.paired_diff(ape, ar, cats, n=a.boot)
            L.append(f"| {cond} | {'|'.join(k.split('|')[1:])} | {m[0]:.1f} [{m[1]:.1f}, {m[2]:.1f}] | {np.nanmean(ape):.1f} | {d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}] | {d[3]} |")
        L.append("")
    chk = [abs(r[f"{c}|P1|item|noprior"] / r[f"{c}|STORED"] - 1) < 0.01 for r in rows for c in ARMS if r.get(f"{c}|STORED")]
    L += [f"reprice check: our P1 per-item total equals the stored run total within 1 % for {sum(chk)} of {len(chk)} (scene, arm) pairs "
          "(differences = stored LLM kcal fallback / name fusion / generic items the offline re-pricer does not reproduce)", ""]
    L += ["## energy-weighted error view (oracle names; share of true scan kcal)", ""]
    for cn in ("gtnames", "gtmasks"):
        g = [r[f"{cn}|energy|gross"] for r in rows if f"{cn}|energy|gross" in r]
        if g:
            n_ = [r[f"{cn}|energy|net"] for r in rows if f"{cn}|energy|net" in r]
            m_ = [r[f"{cn}|energy|misalloc"] for r in rows if f"{cn}|energy|misalloc" in r]
            c_ = [r[f"{cn}|energy|cancel"] for r in rows if f"{cn}|energy|cancel" in r]
            L.append(f"- {cn}: median gross {np.median(g):.1f} %, net {np.median(n_):.1f} %, pure misallocation {np.median(m_):.1f} %, cancellation fraction median {np.nanmedian(c_):.2f} (n={len(g)} scenes)")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run"])
    ap.add_argument("--data", default="/tmp/kcalpath/kcalgoal_data")
    ap.add_argument("--frozen", default=str(OUT / "FROZEN.json"))
    ap.add_argument("--p6", nargs="*", default=[])
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    rows, cfg = run_rows(a)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"plated{a.tag}.json").write_text(json.dumps(rows, default=float))
    L = report(rows, a, cfg)
    (OUT / f"PLATED{a.tag}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
