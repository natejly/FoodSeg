"""Freeze ONE model before any held-out scoring, then score each held-out set exactly once (marker file + look log).

freeze : fits the primary (amodal-free, class-aware `best_clean`) and the no-class ablation (`best_noclass`) specs from <sel>/selection.json on the train dirs
         (optionally + val dirs with with_val), computes the OOF width thresholds of the flag rule on strict train CV, writes
         <frozen>/model.pkl, model_noclass.pkl, FROZEN.json (specs, columns, sha256 of both pickles, code hash, train dirs, counts) and the marker frozen.ok.
score  : refuses unless frozen.ok exists; per set refuses if <out>/looks/<name>.done exists unless force; logs every look to <out>/looks.log (jsonl);
         writes <out>/<name>/{table.csv, breakdown.csv, preds.csv, summary.json}.
"""
from __future__ import annotations

import datetime
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from synth_learn import metrics as M
from synth_learn.data import load, make_folds
from synth_learn.model import Spec, cv_oof, fit_bundle, load_bundle, save_bundle

QS = (0.1, 0.5, 0.9)
SHIPPED, STACK, GEOM = "v_r0_ml", "v_stack_ml", "v_r2_ml"       # shipped default (R0), geometric full stack (R4), shell-model carve (R2)
KEEP = (1.0, 0.9, 0.8, 0.7, 0.5)


def code_hash() -> str:
    h = hashlib.sha256()
    for p in sorted(Path(__file__).parent.glob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()


def _spec(sel, name):
    return Spec(**{k: sel[name][k] for k in asdict(Spec())})


def freeze(train_dirs, sel_json, out, val_dirs=(), with_val=False, seed=0):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    assert not (out / "frozen.ok").exists(), "already frozen: use a new directory"
    sel = json.loads(Path(sel_json).read_text())
    df, _ = load(list(train_dirs) + (list(val_dirs) if with_val else []))
    info = {"created": datetime.datetime.now().isoformat(timespec="seconds"), "code_sha256": code_hash(), "train_dirs": [str(d) for d in train_dirs],
            "val_dirs_added": [str(d) for d in val_dirs] if with_val else [], "n_items": len(df), "n_scenes": int(df.scene.nunique()), "selection_json": str(sel_json), "models": {}}
    fs = make_folds(df, 5, seed, "strict")
    for tag, name in (("model", "best_clean"), ("model_noclass", "best_noclass")):
        if name not in sel:
            continue
        sp = _spec(sel, name)
        b = fit_bundle(sp, df, seed=seed, quantiles=QS, n_bag=10)
        sha = save_bundle(b, str(out / f"{tag}.pkl"))
        w = cv_oof(df, fs, sp, quantiles=QS, seed=seed)["width"]
        info["models"][tag] = {"selection_name": name, "spec": asdict(sp), "n_cols": len(b.cols), "sha256": sha,
                               "width_thr": {str(k): float(np.quantile(w, k)) for k in KEEP}}
    (out / "FROZEN.json").write_text(json.dumps(info, indent=1))
    (out / "frozen.ok").write_text(hashlib.sha256((out / "FROZEN.json").read_bytes()).hexdigest() + "\n")
    print("frozen", {k: v["sha256"] for k, v in info["models"].items()})


def claim_look(frozen, name, d, out, force=False) -> bool:
    """Log one look at a held-out set; False (and a 'refused' log line) if the set was already scored and force is off."""
    frozen, out = Path(frozen), Path(out)
    if not (frozen / "frozen.ok").exists():
        raise SystemExit("no frozen.ok: freeze a model before scoring held-out sets")
    info = json.loads((frozen / "FROZEN.json").read_text())
    (out / "looks").mkdir(parents=True, exist_ok=True)
    mark = out / "looks" / f"{name}.done"
    n_prev = len(mark.read_text().splitlines()) if mark.exists() else 0
    entry = {"time": datetime.datetime.now().isoformat(timespec="seconds"), "set": name, "dir": str(d), "look_number": n_prev + 1, "force": bool(force),
             "model_sha256": {k: v["sha256"] for k, v in info["models"].items()}}
    if n_prev and not force:
        print(f"REFUSED {name}: already scored {n_prev} time(s) (marker {mark}); pass force to count a further look")
        with open(out / "looks.log", "a") as f:
            f.write(json.dumps({**entry, "refused": True}) + "\n")
        return False
    with open(out / "looks.log", "a") as f:
        f.write(json.dumps(entry) + "\n")
    with open(mark, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return True


def score(frozen, sets: dict, out, force=False, B=10000):
    frozen, out = Path(frozen), Path(out)
    if not (frozen / "frozen.ok").exists():
        raise SystemExit("no frozen.ok: freeze a model before scoring held-out sets")
    info = json.loads((frozen / "FROZEN.json").read_text())
    for name, d in sets.items():
        if claim_look(frozen, name, d, out, force):
            _score_one(frozen, info, name, d, out / name, B)


def cnn_decision(out, margin=0.01):
    """Rule fixed in advance: the CNN replaces the tabular model only if its median APE beats the tabular one by >= margin (absolute, 1 point) on val AND on
    the strict train OOF.  Deployment of a CNN checkpoint is not implemented in the frozen-model path: a win is logged as cnn_wins_NOT_DEPLOYED and the tabular model is frozen."""
    out = Path(out)
    d = {"rule": f"cnn_val <= tab_val - {margin} and cnn_oof <= tab_oof - {margin} (median APE, best_clean spec)"}
    p = out / "cnn.json"
    if not p.exists():
        d["decision"] = "tabular (no cnn.json: CNN stage skipped / failed)"
    else:
        r = json.loads(p.read_text())["best_clean"]
        v = {k: r[k]["val"]["med_ape"] for k in ("cnn", "gbm", "blend")}
        o = {k: r[k]["oof_strict"]["med_ape"] for k in ("cnn", "gbm", "blend")}
        wins = v["cnn"] <= v["gbm"] - margin and o["cnn"] <= o["gbm"] - margin
        d.update(val=v, oof=o, decision="cnn_wins_NOT_DEPLOYED (tabular frozen)" if wins else "tabular")
    (out / "decision.json").write_text(json.dumps(d, indent=1))
    print(json.dumps(d, indent=1))
    return d


def _score_one(frozen, info, name, d, o, B):
    o.mkdir(parents=True, exist_ok=True)
    dv, _ = load([d])
    g, groups = dv["lbl_gt_ml"].to_numpy(float), dv["scene"]
    est = {"shipped_default_R0": dv[SHIPPED].to_numpy(float), "geom_shell_R2": dv[GEOM].to_numpy(float), "geom_full_stack_R4": dv[STACK].to_numpy(float)}
    preds = dv[["scene", "item_id", "kind", "lbl_gt_ml", "lbl_env_ml", "lbl_source", "n_neighbours"]].copy()
    extra = {}
    for tag, m in info["models"].items():
        p = load_bundle(str(frozen / f"{tag}.pkl")).predict(dv)
        est[f"learned_{tag}"], est[f"learned_{tag}_bag"] = p["vol"], p["vol_bag"]
        for q in ("q10", "q50", "q90", "width"):
            preds[f"{q}_{tag}"] = p[q]
        extra[tag] = {"cover_q10_q90": float(((g >= p["q10"]) & (g <= p["q90"])).mean()), "below_q10": float((g < p["q10"]).mean()), "below_q90": float((g < p["q90"]).mean()),
                      "flag_rule": [{"keep_frac_train_oof": float(k), "kept": float((p["width"] <= t).mean()),
                                     **(M.summarize(p["vol"][p["width"] <= t], g[p["width"] <= t]) if (p["width"] <= t).any() else {})} for k, t in
                                    ((float(k), v) for k, v in m["width_thr"].items())]}
    alt = M.alt_gt(dv)
    rows = []
    for en, e in est.items():
        s = M.summarize(e, g)
        _, lo, hi = M.med_ape_ci(e, g, groups, B)
        s_alt = M.summarize(e, alt)
        r = {"estimator": en, **s, "med_ape_lo": lo, "med_ape_hi": hi, "med_ape_altGT": s_alt["med_ape"], "bias_altGT": s_alt["bias"]}
        for bn, bc in (("shipped", SHIPPED), ("full_stack", STACK)):
            for stat in ("med_ape", "mean_ape"):
                dd, dl, dh = M.paired_delta(e, dv[bc], g, groups, B, 0, stat)
                r.update({f"d_{stat}_vs_{bn}": dd, f"d_{stat}_vs_{bn}_lo": dl, f"d_{stat}_vs_{bn}_hi": dh})
        rows.append(r)
    pd.DataFrame(rows).to_csv(o / "table.csv", index=False)
    pd.concat([M.breakdown(dv, e, en) for en, e in est.items()]).to_csv(o / "breakdown.csv", index=False)
    for en, e in est.items():
        preds[f"vol_{en}"] = e
    preds.to_csv(o / "preds.csv", index=False)
    (o / "summary.json").write_text(json.dumps({"set": name, "n_items": len(dv), "n_scenes": int(groups.nunique()), "frozen_code_sha256": info["code_sha256"], "uncertainty": extra,
                                                "baselines": {"shipped_default_R0": SHIPPED, "geom_shell_R2": GEOM, "geom_full_stack_R4": STACK}}, indent=1))
    print(name, pd.DataFrame(rows)[["estimator", "n", "med_ape", "med_ape_lo", "med_ape_hi", "bias", "mean_ape", "p90_ape", "f5", "f10", "f20"]].round(3).to_string(index=False))
