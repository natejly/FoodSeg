"""run_meal + opt-in learned per-item volume (wrapper; foodscan/run_meal.py is NOT edited).

    python -m eval.synthlearn_run_meal SCAN_DIR --learned-volume model.pkl [--masks-dir D] [--names a,b] [--amodal-ckpt model.pt]
        [--gate-contact [CM2]] [--gate-kinds kind1,kind2] [--flag-width W | --flag-keep K] [--work DIR] [--out result.json] [--run-meal-kw JSON]

Two passes over the scan, both read-only on foodscan (run it with PYTHONPATH of the frozen harness snapshot, resume_synthlearn/repo_fs, to get the
numbers the model was trained on):
  1. foodscan.run_meal.run(scan, masks_dir, nutrition=False, volume auto, all views + shell model + hidden frac [--run-meal-kw overrides]) = the geometric result.
  2. the harness feature path (eval.synthlearn_single_extract: fuse stride 1 conf >= 1, plane support, lift on the masks, carve + shell model + amodal add,
     synth_learn.features.extract_scene) -> synth_learn.learned_volume.apply -> learned volume per item.
Each run_meal item matched by id (same name) or unique name gets volume_learned_ml, learned_applied, learned_flag_uncertain, learned_q10/q90_ml; its volume_ml and
mass are UNCHANGED (mass is not recomputed from the learned volume).  The result JSON also holds the full "learned" table.  Oracles in this path: the masks / names
you pass (no GT); the support is the fitted table plane (no dish surface), so on plated scenes the features are plane-support features.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

DEFAULT_AMODAL = "data/amodal_v3/run3b/model.pt"


def match(items: list[dict], table) -> None:
    """Attach learned columns from `table` rows (harness items) to run_meal items by id+name, else by unique name."""
    by_id = {int(r["item_id"]): r for r in table.to_dict("records")}
    names: dict = {}
    for r in table.to_dict("records"):
        names.setdefault(r["name"], []).append(r)
    for it in items:
        r = by_id.get(int(it["id"]))
        if r is None or r["name"] != it.get("name"):
            c = names.get(it.get("name"), [])
            r = c[0] if len(c) == 1 else None
        if r is None:
            it["learned_match"] = "none"
            continue
        it.update(volume_learned_ml=float(r["learned_ml"]), learned_applied=bool(r["applied"]), learned_flag_uncertain=bool(r["flag_uncertain"]),
                  learned_q10_ml=float(r["q10"]), learned_q90_ml=float(r["q90"]), learned_match="id" if int(r["item_id"]) == int(it["id"]) else "name")


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scan", type=Path)
    ap.add_argument("--learned-volume", type=Path, required=True, metavar="CKPT", help="frozen model.pkl")
    ap.add_argument("--masks-dir", type=Path, default=None, help="default SCAN/masks; needs instances.json")
    ap.add_argument("--names", default="", help="comma-separated names for run_meal (only used when there are no masks)")
    ap.add_argument("--amodal-ckpt", type=Path, default=Path(DEFAULT_AMODAL), help="frozen amodal U-Net of the harness hook (its columns feed the features)")
    ap.add_argument("--gate-contact", nargs="?", const=0.0, type=float, default=None, metavar="CM2", help="apply only to items touching another item (contact_total_cm2 > CM2, default 0)")
    ap.add_argument("--gate-kinds", default=None, help="apply only to these kinds (comma list)")
    ap.add_argument("--flag-width", type=float, default=None, help="flag an item uncertain when log(q90/q10) > this")
    ap.add_argument("--flag-keep", type=float, default=None, help="flag threshold from FROZEN.json next to the checkpoint (fraction of OOF items kept: 1.0 0.9 0.8 0.7 0.5)")
    ap.add_argument("--run-meal-kw", default="{}", help="JSON kwargs for run_meal.run overriding the default new-stack kwargs")
    ap.add_argument("--work", type=Path, default=Path("synthlearn_run_meal_work"))
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--keep-work", action="store_true")
    a = ap.parse_args(argv)

    from eval import synthlearn_single_extract as S
    from eval import synthlearn_extract as X
    from foodscan.run_meal import run
    from synth_learn import learned_volume as LV
    import pandas as pd

    scan, masks = a.scan, a.masks_dir or a.scan / "masks"
    kw = {**S.RM_NEW, **json.loads(a.run_meal_kw)}
    res = run(scan, masks_dir=masks if masks.exists() else None, names=[n for n in a.names.split(",") if n] or None, nutrition=False, poses="arkit", **kw)
    a.work.mkdir(parents=True, exist_ok=True)
    S.install(a.amodal_ckpt)
    cl, sd = S.prepare(scan, masks, a.work, scan.name, None, "scan")
    hres = S.harness_res(cl)
    from eval import posecorr_split_run as P
    X._HOLD["split"] = "run_meal"
    P.shipped(cl, sd, hres)
    S.add_geo(X._HOLD["rows"])
    df = pd.DataFrame([r for r in X._HOLD["rows"] if r.get("harness_ok")])
    table = LV.apply(df, a.learned_volume, a.gate_contact, a.gate_kinds.split(",") if a.gate_kinds else None, a.flag_width, a.flag_keep)
    table["name"] = df["name"].to_numpy()
    match(res.get("items", []), table)
    res["learned"] = {"ckpt": str(a.learned_volume), "gate_contact_cm2": a.gate_contact, "gate_kinds": a.gate_kinds, "flag_width_thr": table.attrs.get("flag_width_thr"),
                      "fallback_col": table.attrs.get("fallback_col"), "items": table.to_dict("records")}
    if not a.keep_work:
        shutil.rmtree(cl, ignore_errors=True)
        shutil.rmtree(sd, ignore_errors=True)
    if a.out:
        a.out.write_text(json.dumps(res, indent=1, default=float))
    for it in res.get("items", []):
        print(f"{it['name']:<24} run_meal {it['volume_ml']:8.1f} mL   learned {it.get('volume_learned_ml', float('nan')):8.1f} mL   "
              f"applied={it.get('learned_applied')} uncertain={it.get('learned_flag_uncertain')}")
    return res


if __name__ == "__main__":
    main()
