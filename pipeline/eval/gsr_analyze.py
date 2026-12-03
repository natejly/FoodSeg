"""gsrecon: stratified comparison of arms (container plate / bowl, item size tertile, thin items) with scene-clustered paired bootstrap, on top of eval.volseg_score.

    python -m eval.gsr_analyze --arm LABEL=DIR[:RUNG[:VAR]] ... --base LABEL --scenes LIST --gtinfo F --stored $S/volseg/out --out DIR [--boot N]

Prints / writes DIR/strata.md and DIR/strata.json: per stratum n items / scenes, per-item strict median APE of every arm, signed median error (bias), paired delta of medians vs --base with CI.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import posefix_harness as H
from eval import volseg_score as VS


def stratified(arms: dict[str, str], scenes, gtinfo, base: str, stored=None, B: int = 2000, var: str = "raw") -> dict:
    specs = dict(arms)
    if stored is not None:
        specs.setdefault("B", f"{Path(stored) / 'sam'}:B:{var}")
        specs.setdefault("NP", f"{Path(stored) / 'sam'}:NP:{var}")
    loaded = {k: H.load_runs(s, scenes, gtinfo) for k, s in specs.items()}
    common = sorted(set.intersection(*[set(v["scenes"]) for v in loaded.values()]))
    sub = {k: {"scenes": {s: v["scenes"][s] for s in common}} for k, v in loaded.items()}
    key = {sc: f"{ss}:{sc}" for ss, sc in scenes}
    allv = [x["vol"] for s in common for x in gtinfo[key[s]]["items"].values() if x["scored"]]
    t1, t2 = (float(np.percentile(allv, 100 / 3)), float(np.percentile(allv, 200 / 3))) if allv else (0, 0)

    def filt_factory(pred):
        return lambda x: pred(x)

    strata = {
        "all": None,
        "plate": lambda sc, g, x: gtinfo[key[sc]].get("container") == "plate",
        "bowl": lambda sc, g, x: gtinfo[key[sc]].get("container") != "plate",
        "small": lambda sc, g, x: x["vol"] <= t1,
        "medium": lambda sc, g, x: t1 < x["vol"] <= t2,
        "large": lambda sc, g, x: x["vol"] > t2,
        "touching": lambda sc, g, x: bool(x.get("touching")),
        "isolated": lambda sc, g, x: not bool(x.get("touching")),
    }
    out = {"scenes": common, "tertiles_ml": [t1, t2], "strata": {}}
    for sname, pred in strata.items():
        per: dict[str, dict[str, np.ndarray]] = {}
        sig: dict[str, dict[str, np.ndarray]] = {}
        for k, arm in sub.items():
            per[k], sig[k] = {}, {}
            for sc, d in arm["scenes"].items():
                items = [(g, x) for g, x in sorted(d["gt"].items()) if pred is None or pred(sc, g, {**gtinfo[key[sc]]["items"].get(str(g), {}), **x})]
                e = np.array([(x["est"] / x["vol"] - 1) * 100 for g, x in items])
                per[k][sc], sig[k][sc] = np.abs(e), e
        row = {"n_items": int(sum(len(v) for v in per[base].values())), "n_scenes": int(sum(1 for v in per[base].values() if len(v)))}
        if row["n_items"] < 3:
            out["strata"][sname] = row
            continue
        sc_ok = [s for s in common if len(per[base][s])]
        for k in sub:
            row[k] = {"ape": VS.boot_stat(per[k], sc_ok, B), "bias": VS.boot_stat(sig[k], sc_ok, B),
                      "d_vs_base": None if k == base else VS.paired(per[k], per[base], sc_ok, B)}
        out["strata"][sname] = row
    return out


def render(res: dict, base: str) -> str:
    f = lambda t: "n/a" if t is None or not np.isfinite(t[0]) else f"{t[0]:.1f} [{t[1]:.1f}, {t[2]:.1f}]"
    labels = [k for k in next(iter(r for r in res["strata"].values() if "B" in r or len(r) > 2)).keys() if k not in ("n_items", "n_scenes")]
    L = [f"Strata of the per-item strict APE (%), median [95 % scene-clustered CI]; d = paired median difference to `{base}` (negative = better). Size tertiles of GT item volume: {res['tertiles_ml'][0]:.0f} / {res['tertiles_ml'][1]:.0f} mL.\n",
         "| stratum | items / scenes | " + " | ".join(f"{k} APE | {k} bias | {k} d" for k in labels) + " |", "|---|---|" + "---|" * (3 * len(labels))]
    for s, r in res["strata"].items():
        if len(r) <= 2:
            L.append(f"| {s} | {r['n_items']} / {r['n_scenes']} | (too few) |")
            continue
        L.append(f"| {s} | {r['n_items']} / {r['n_scenes']} | " + " | ".join(f"{f(r[k]['ape'])} | {f(r[k]['bias'])} | {f(r[k]['d_vs_base'])}" for k in labels) + " |")
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", action="append", required=True)
    ap.add_argument("--base", default="B")
    ap.add_argument("--scenes", type=Path, required=True)
    ap.add_argument("--gtinfo", type=Path, required=True)
    ap.add_argument("--stored", default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    gtinfo = json.loads(a.gtinfo.read_text())
    scenes = [(s, Path(d).name) for s, d in (ln.split("\t") for ln in a.scenes.read_text().splitlines() if ln.strip())]
    res = stratified(dict(sp.split("=", 1) for sp in a.arm), scenes, gtinfo, a.base, a.stored, a.boot)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "strata.json").write_text(json.dumps(res, default=float, indent=1))
    md = render(res, a.base)
    (a.out / "strata.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
