"""Opt-in post-processor: learned volume correction over a `foodscan.run_meal` result JSON.

    python -m synth_learn.apply --ckpt model_sam.pkl result.json [--scan-dir SCAN_DIR] [--out corrected.json] [--flag-keep 0.8] [--force]

Reads the run_meal result (`run_meal ... --out result.json`), adds to every item `volume_learned_ml`, `volume_learned_q10_ml` / `_q90_ml` (calibrated 80 % interval),
`learned_flag_uncertain` (interval width above the frozen threshold: the least certain ~20 % of items) and `learned_applied`; and a `learned` block with the corrected food-class-on-dish
totals and the corrected dish total with intervals.  `volume_ml` and everything derived from it (mass, kcal) are NOT touched.

Gate: only results with >= 2 kept items are corrected; a single-item scan is returned unchanged (learned == pipeline volume, applied False).
Neighbour-contact / view-coverage features need the scan's `lift.npz` (written by run_meal next to the scan): pass --scan-dir (or the JSON already carries `extras` from
eval.runmeal_learned_run).  Without it those features are missing (NaN) and the model's inputs differ from training: a warning is printed.
Pipeline version: the checkpoint records the sha256 of the foodscan sources it was trained against; the result's `pipeline_version` field (or, if absent, the foodscan package
importable now) must match, else the call refuses (exit 2) unless --force.  Retrain with one command: `python -m synth_learn.rm_pipeline retrain --runs RUNS --out DIR`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from synth_learn import rm_apply as A
from synth_learn import rm_features as F
from synth_learn import rm_model as M


class VersionMismatch(RuntimeError):
    pass


def check_version(result: dict, meta: dict, force: bool = False) -> str:
    want = meta.get("pipeline_version")
    have = result.get("pipeline_version") or F.pipeline_fingerprint()
    if want and have != want and have not in F.FINGERPRINT_ALIASES.get(want, {}) and not force:
        raise VersionMismatch(f"checkpoint trained against foodscan {want[:12]} (commit {meta.get('git_commit_of_snapshot')}), result is from {str(have)[:12]}; retrain or pass --force")
    return have


def apply_result(result: dict, ckpt: str, scan_dir: str | None = None, force: bool = False, flag_keep: str | None = None) -> dict:
    models, meta = M.load_ckpt(ckpt)
    have = check_version(result, meta, force)
    extras = {int(k): v for k, v in (result.get("extras") or {}).items()}
    lp = Path(scan_dir) / "lift.npz" if scan_dir else None
    if not extras and lp is not None and lp.exists():
        extras = F.contact_extras(result, lp)
    if not extras and len(result.get("items", [])) >= 2:
        print("[synth_learn.apply] warning: no lift.npz / extras: contact and view-coverage features are missing (NaN), the model sees inputs it was not trained on", file=sys.stderr)
    if flag_keep:
        meta = {**meta, "flag_keep_default": flag_keep}
    items = F.item_table(result, extras, scene="scan")
    out = json.loads(json.dumps(result, default=float))
    if not len(items):
        out["learned"] = {"applied": False, "reason": "no items", "ckpt": str(ckpt), "pipeline_version": have}
        return out
    io, co, so = A.predict_tables(models, meta, items)
    keep = flag_keep or A.KEEP_DEFAULT
    for it, (_, r) in zip(out["items"], io.iterrows()):
        it.update(volume_learned_ml=float(r["v_learned"]), volume_learned_q10_ml=None if np.isnan(r["v_learned_q10"]) else float(r["v_learned_q10"]),
                  volume_learned_q90_ml=None if np.isnan(r["v_learned_q90"]) else float(r["v_learned_q90"]), learned_flag_uncertain=bool(r["v_learned_flag"]), learned_applied=bool(r["v_learned_applied"]))
    s = so.iloc[0]
    out["learned"] = {"ckpt": str(ckpt), "condition": meta.get("cond"), "pipeline_version": have, "git_commit_of_snapshot": meta.get("git_commit_of_snapshot"), "gate_min_items": meta.get("gate_min_items"),
                      "applied": bool(s.get("v_scene_model_applied", False)), "flag_rule": f"calibrated interval width above the {keep}-keep quantile of the training out-of-fold widths",
                      "dish_total": {"pipeline_ml": float(s["v_sum"]), "item_sum_ml": float(s["v_item_sum"]), "model_ml": float(s.get("v_scene_model", s["v_sum"])),
                                     "q10_ml": None if "v_scene_model_q10" not in so or np.isnan(s["v_scene_model_q10"]) else float(s["v_scene_model_q10"]),
                                     "q90_ml": None if "v_scene_model_q90" not in so or np.isnan(s["v_scene_model_q90"]) else float(s["v_scene_model_q90"]),
                                     "flag_uncertain": bool(s.get("v_scene_model_flag", False))},
                      "classes": [{"name": r["name"], "pipeline_ml": float(r["v_sum"]), "item_sum_ml": float(r["v_item_sum"]), "model_ml": float(r.get("v_class_model", r["v_sum"])),
                                   "q10_ml": None if np.isnan(r.get("v_class_model_q10", np.nan)) else float(r["v_class_model_q10"]),
                                   "q90_ml": None if np.isnan(r.get("v_class_model_q90", np.nan)) else float(r["v_class_model_q90"]), "flag_uncertain": bool(r.get("v_class_model_flag", False))}
                                  for _, r in co.iterrows()]}
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("result", type=Path)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--scan-dir", default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--flag-keep", default=None, help="keep fraction of the flag rule: 0.9 | 0.8 (default) | 0.7 | 0.5")
    ap.add_argument("--force", action="store_true", help="apply even when the pipeline version differs from the checkpoint's")
    a = ap.parse_args(argv)
    res = json.loads(a.result.read_text())
    try:
        out = apply_result(res, a.ckpt, a.scan_dir, a.force, a.flag_keep)
    except VersionMismatch as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        sys.exit(2)
    if a.out:
        a.out.write_text(json.dumps(out, indent=1, default=float))
    for it in out["items"]:
        print(f"{it['name']:<24} run_meal {it['volume_ml']:8.1f} mL  learned {it.get('volume_learned_ml', float('nan')):8.1f} mL  "
              f"[{it.get('volume_learned_q10_ml') or float('nan'):.0f}, {it.get('volume_learned_q90_ml') or float('nan'):.0f}]  applied={it.get('learned_applied')} uncertain={it.get('learned_flag_uncertain')}")
    return out


if __name__ == "__main__":
    main()
