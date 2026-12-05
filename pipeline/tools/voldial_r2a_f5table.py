"""voldial_r2a_f5table: what the margin factor and the vote fraction of family F5 do at T2 and T6, per sensor, without and with the offline hidden x shell scales on top (docs/VOL_DIAL.md A4 (b), A6).  pandas only.

    python -m tools.voldial_r2a_f5table results/voldial/round2a/tables results/voldial/round2a/tables/f5_effect.csv [--md results/voldial/round2a/tables/f5_effect.md]

Reads `grids.csv` (every configuration of family F5 x F3 x F4 with its score, per-sensor medians and signed medians; written by tools.voldial_r2a_run) and writes one row per
(masks, context, population, estimator, knob set, scales): the estimator is the shipped gate ('stock': carve path under the knob set, plane path unchanged) or the forced carve ('carve'); `scales` = 'none' (hidden scale = shell
scale = 1, the knob set alone) or 'best' (the in-sample best hidden x shell pair of that knob set and estimator over the A4 grid, ties by the distance of the pair from (1, 1)).  Every number is copied from `grids.csv`.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

from eval.voldial_score import md_table

STOCK_KNOBS = {"hs": 1.0, "ss": 1.0, "mk": 1.0, "vf": 0.05}
TOKEN = re.compile(r"^(hs|ss|mk|mf|vf)(-?[0-9.]+(?:e-?[0-9]+)?)$")


def parse(config: str) -> dict | None:
    """'carve|hs0.5_ss1.5_mk0.5_vf0' -> {est: 'carve', hs: 0.5, ss: 1.5, mk: 0.5, vf: 0.0}; None if the name is not of that form (a name without a knob part is the stock knob set)."""
    if "|" not in config:
        return None
    est, knob = config.split("|", 1)
    if est not in ("stock", "carve"):
        return None
    out = {"est": est, **STOCK_KNOBS}
    if knob == "stock":
        return out
    for tok in knob.split("_"):
        m = TOKEN.match(tok)
        if not m or m.group(1) == "mf":
            return None
        out[m.group(1)] = float(m.group(2))
    return out


def f5_effect(grids: pd.DataFrame, masks: str = "gt", contexts=("T2", "T6")) -> pd.DataFrame:
    d = grids[(grids["masks"] == masks) & (grids["family"] == "F5F34") & grids["context"].isin(contexts)].copy()
    parsed = [parse(c) for c in d["config"]]
    keep = np.array([p is not None for p in parsed])
    d = d[keep].reset_index(drop=True)
    for k in ("est", "hs", "ss", "mk", "vf"):
        d[k] = [p[k] for p, ok in zip(parsed, keep) if ok]
    rows = []
    for (ctx, pop, est, mk, vf), g in d.groupby(["context", "pop", "est", "mk", "vf"], sort=False):
        none = g[(g["hs"] == 1.0) & (g["ss"] == 1.0)]
        cand = {"none": none}
        g2 = g.assign(dist=(g["hs"] - 1.0).abs() + (g["ss"] - 1.0).abs()).sort_values(["score", "dist"], kind="stable")
        cand["best"] = g2.head(1)
        for scales, x in cand.items():
            if not len(x):
                continue
            r = x.iloc[0]
            edges = []
            if scales == "best":
                if r["hs"] in (0.0, 1.5):
                    edges.append(f"hidden scale {r['hs']:g} (grid edge)")
                if r["ss"] in (0.0, 2.0):
                    edges.append(f"shell scale {r['ss']:g} (grid edge)")
            rows.append({"masks": masks, "context": ctx, "pop": pop, "est": est, "margin_k": mk, "vote_frac": vf, "scales": scales, "hidden_scale": r["hs"], "shell_scale": r["ss"], "config": r["config"],
                         "score": r["score"], "score_lo": r["score_lo"], "score_hi": r["score_hi"], "median_ip": r["median_ip"], "median_v3b": r["median_v3b"], "signed_ip": r["signed_ip"], "signed_v3b": r["signed_v3b"],
                         "p90_ip": r["p90_ip"], "p90_v3b": r["p90_v3b"], "edges": "; ".join(edges)})
    return pd.DataFrame(rows)


def md(e: pd.DataFrame, pop: str, est: str) -> str:
    out = []
    for ctx in ("T2", "T6"):
        x = e[(e["context"] == ctx) & (e["pop"] == pop) & (e["est"] == est)]
        if not len(x):
            continue
        rows = []
        x = x.sort_values(["margin_k", "vote_frac"], ascending=[False, True], kind="stable")
        for (mk, vf), g in x.groupby(["margin_k", "vote_frac"], sort=False):
            a = g[g["scales"] == "none"]
            b = g[g["scales"] == "best"]
            r = {"margin factor": f"{mk:g}", "vote fraction": f"{vf:g}"}
            if len(a):
                a = a.iloc[0]
                r.update({"ip / v3b": f"{a['median_ip']:.1f} / {a['median_v3b']:.1f}", "signed ip / v3b": f"{a['signed_ip']:+.1f} / {a['signed_v3b']:+.1f}", "score [95 %]": f"{a['score']:.1f} [{a['score_lo']:.1f}, {a['score_hi']:.1f}]"})
            if len(b):
                b = b.iloc[0]
                r.update({"best scales (hidden, shell)": f"{b['hidden_scale']:g}, {b['shell_scale']:g}", "with scales: ip / v3b": f"{b['median_ip']:.1f} / {b['median_v3b']:.1f}", "with scales: signed ip / v3b": f"{b['signed_ip']:+.1f} / {b['signed_v3b']:+.1f}",
                          "with scales: score [95 %]": f"{b['score']:.1f} [{b['score_lo']:.1f}, {b['score_hi']:.1f}]", "scale edges": b["edges"]})
            rows.append(r)
        out.append(f"**{ctx}, {est}**\n\n" + md_table(pd.DataFrame(rows).fillna("")))
    return "\n".join(out)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tables", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--md", type=Path, default=None)
    a = ap.parse_args(argv)
    e = f5_effect(pd.read_csv(a.tables / "grids.csv"))
    e.to_csv(a.out, index=False)
    if a.md:
        parts = []
        for pop, ptxt in (("all", "all items"), ("ge20", "items of 20 mL and above")):
            for est, etxt in (("stock", "the shipped gate with the knob set"), ("carve", "the forced carve with the knob set")):
                parts.append(f"### {ptxt}, {etxt}\n\n" + md(e, pop, est))
        a.md.write_text("\n".join(parts))
    print(f"wrote {a.out}: {len(e)} rows")


if __name__ == "__main__":
    main()
