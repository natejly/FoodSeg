"""Assemble final_run/RESULTS_TABLES.md from the files the chain wrote (missing pieces are listed, never invented).  python -m eval.synthlearn_train report --run DIR"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def md(df: pd.DataFrame, floatfmt="{:.3f}") -> str:
    if df is None or not len(df):
        return "_(empty)_\n"
    cols = list(df.columns)
    f = lambda v: floatfmt.format(v) if isinstance(v, float) else str(v)
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False)]) + "\n"


def _j(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def _csv(p):
    p = Path(p)
    return pd.read_csv(p) if p.exists() else None


def pct(df, cols):
    df = df.copy()
    for c in cols:
        if c in df:
            df[c] = (100 * df[c]).round(1)
    return df


def build(run: str) -> str:
    R = Path(run)
    o, miss = [], []

    def sec(t):
        o.append(f"\n## {t}\n")

    o.append("# RESULTS_TABLES (auto-assembled by synth_learn.report; percentages are median APE etc. in %)\n")
    fz = _j(R / "frozen" / "FROZEN.json")
    sec("0. Data, frozen model, decisions")
    c1 = R / "stage1_counts.txt"
    o.append("```\n" + (c1.read_text() if c1.exists() else "(stage1_counts.txt missing)") + "\n```\n")
    if fz:
        o.append(f"Frozen {fz['created']}: train items {fz['n_items']} / scenes {fz['n_scenes']}; train dirs {fz['train_dirs']}; code sha256 {fz['code_sha256'][:16]}\n\n")
        o.append(md(pd.DataFrame([{"model": k, "selection": v["selection_name"], "base": v["spec"]["base"], "use_class": v["spec"]["use_class"], "drop_amodal": v["spec"]["drop_amodal"],
                                   "loss": v["spec"]["loss"], "depth": v["spec"]["depth"], "n_iter": v["spec"]["n_iter"], "sha256": v["sha256"][:16]} for k, v in fz["models"].items()])))
    else:
        miss.append("frozen/FROZEN.json")
    d = _j(R / "decision.json")
    o.append("\nCNN decision: " + (json.dumps(d) if d else "decision.json missing") + "\n")

    sec("1. Selection on train-pool folds (strict scene+asset CV; val shown, never used)")
    s = _csv(R / "selection.csv")
    if s is not None:
        o.append(md(pct(s.sort_values("strict_med_ape").head(15), [c for c in s.columns if c.endswith(("med_ape", "bias", "mean_ape"))]).round(3)))
        o.append("\nRaw bases:\n" + md(pct(_csv(R / "selection_raw_bases.csv"), ["train_med_ape", "val_med_ape"])))
    else:
        miss.append("selection.csv")
    h = _csv(R / "headline.csv")
    sec("2. Headline: primary (best_clean), no-class ablation, others (OOF strict CV and val), CI = scene bootstrap 10000")
    if h is not None:
        h = h[h["estimator"] == "vol"]
        keep = ["spec", "tag", "set", "n", "med_ape", "med_ape_lo", "med_ape_hi", "bias", "mean_ape", "p90_ape", "f5", "f10", "f20", "d_vs_v_stack_ml", "d_vs_v_stack_ml_lo", "d_vs_v_stack_ml_hi",
                "d_vs_v_r0_ml", "d_vs_v_r0_ml_lo", "d_vs_v_r0_ml_hi"]
        o.append(md(pct(h[[c for c in keep if c in h]], [c for c in keep if c not in ("spec", "tag", "set", "n")]).round(2)))
    else:
        miss.append("headline.csv")
    b = _csv(R / "breakdown.csv")
    sec("3. Breakdown (train-pool OOF strict and val; learned best_clean / best_noclass vs geometric bases)")
    if b is not None:
        b = b[b["name"].isin(["best_clean", "best_noclass", "BASE:v_stack_ml", "BASE:v_r0_ml", "BASE:v_r2_ml"])]
        for st in ("oof_strict", "val"):
            t = b[b["set"] == st].pivot_table(index="subset", columns="name", values=["med_ape", "n"], aggfunc="first")
            t.columns = [f"{a}:{c}" for a, c in t.columns]
            o.append(f"\n{st}\n" + md(pct(t.reset_index(), [c for c in t.columns if c.startswith("med_ape")]).round(1)))
    sec("4. Uncertainty: calibration and flag rule")
    cal = _j(R / "calibration.json")
    if cal:
        for m, v in cal.items():
            o.append(f"{m}: OOF cover q10-q90 {v['oof']['cover_q10_q90']:.3f}, val {v['val']['cover_q10_q90']:.3f} (nominal 0.8); below q10 {v['oof']['below_q10']:.3f} / {v['val']['below_q10']:.3f}\n\n")
        for m in ("best_clean", "best_noclass"):
            f = _csv(R / f"flag_{m}.csv")
            if f is not None:
                o.append(f"flag rule {m}\n" + md(pct(f, [c for c in f.columns if "med_ape" in c or "kept" in c or "f10" in c or "f5" in c]).round(1)))
    else:
        miss.append("calibration.json")
    sec("5. Learning curve vs number of training scenes and power-law fit")
    lc = _csv(R / "lc.csv")
    if lc is not None:
        g = lc.groupby(["spec", "N_req"])[["N_cv_used", "cv_med_ape", "cv_log_mse", "val_med_ape", "val_log_mse"]].mean().reset_index()
        o.append(md(pct(g, ["cv_med_ape", "val_med_ape"]).round(3)))
        o.append("\nPower-law fits (a = asymptote at the lower bound 0 means NOT identified):\n```\n" + json.dumps(_j(R / "lc_fit.json"), indent=0)[:3000] + "\n```\n")
    else:
        miss.append("lc.csv")
    sec("6. kNN ambiguity floor")
    nn = _j(R / "nn_floor.json")
    if nn:
        o.append(md(pd.DataFrame(nn).T.reset_index().rename(columns={"index": "cfg"}).round(3)))
    else:
        miss.append("nn_floor.json")
    sec("7. CNN (train-pool OOF and val)")
    cn = _j(R / "cnn.json")
    o.append(("```\n" + json.dumps(cn, indent=0)[:2500] + "\n```\n") if cn else "(cnn.json missing: stage skipped or failed)\n")
    sec("8. Low-elevation capture test (train pool only)")
    lo = _j(R / "lowcmp" / "lowcmp.json")
    o.append(("```\n" + json.dumps(lo, indent=1)[:5000] + "\n```\n") if lo else "(lowcmp.json missing)\n")
    sec("9. Held-out looks (frozen model; each set one look; see looks.log)")
    ho = R / "heldout"
    for sd in sorted(p for p in ho.glob("*") if p.is_dir() and p.name != "looks") if ho.exists() else []:
        t = _csv(sd / "table.csv")
        o.append(f"\n### {sd.name}\n")
        sm = _j(sd / "summary.json")
        if sm:
            o.append(f"n items {sm['n_items']}, scenes {sm['n_scenes']}; baselines: {sm['baselines']}\n\n")
        if t is not None:
            keep = [c for c in t.columns if not c.endswith(("_lo", "_hi")) or "med_ape" in c]
            o.append(md(pct(t[keep], [c for c in keep if c != "estimator" and c != "n"]).round(2)))
        bd = _csv(sd / "breakdown.csv")
        if bd is not None:
            bd = bd[bd["name"].isin(["learned_model", "learned_model_noclass", "geom_full_stack_R4", "shipped_default_R0"])]
            tt = bd.pivot_table(index="subset", columns="name", values="med_ape", aggfunc="first")
            o.append("\nBreakdown (median APE %):\n" + md((100 * tt).round(1).reset_index()))
        if sm:
            o.append("\nUncertainty / flag rule:\n```\n" + json.dumps(sm["uncertainty"], indent=0)[:2000] + "\n```\n")
    for sj in sorted(ho.glob("single_*.json")) if ho.exists() else []:
        j = _j(sj)
        o.append(f"\n### {sj.stem} (single-item set)\n" + md(pct(pd.DataFrame(j["rows"])[["name", "n", "med_ape", "bias", "mean_ape", "p90_ape", "f5"]], ["med_ape", "bias", "mean_ape", "p90_ape", "f5"]).round(2)))
    lk = ho / "looks.log"
    o.append("\n### looks.log\n```\n" + (lk.read_text() if lk.exists() else "(no looks logged)") + "\n```\n")
    if miss:
        o.append("\n## Missing inputs\n" + "\n".join(f"- {m}" for m in miss) + "\n")
    return "".join(o)


def main(run: str):
    t = build(run)
    (Path(run) / "RESULTS_TABLES.md").write_text(t)
    print(f"wrote {run}/RESULTS_TABLES.md ({len(t)} chars)")
