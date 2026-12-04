"""MAIN/realmask: does the live-vs-stored volume-path difference (masks exist before pose refinement: object rule + support_local, or not: depth rule, no support_local)
also move volumes on the SIMULATED DEV plate scenes?  Same GT masks and GT names in both runs (the GTM_* arms of FROZEN-1), the shipped main path (plated stack, learned correction OFF).

    python -m eval.rmask_dev run --list LIST.txt --index K --out OUT_DIR       # LIST lines "<set><TAB><scan dir>", one task = line K
Writes OUT_DIR/<capture>__<scene>.json = {"stored": run A (= GTM arm, masks exist), "live": run B (support_local False + maskless refinement)}, per item: gid, volume_ml, plus the
refinement mode / reason and the carve gate of both.  DEV only (the lists of docs/FROZEN_CONFIG.md 8.2); no CONFIRM / nightgen2 / confirmcap path is read.
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

MASKLESS_REFINE = {"raw": True, "stride": 2, "win": 5, "w_sil": 0.0, "rule": "depth"}


def summ(res: dict, raw: dict) -> dict:
    sup = (raw or {}).get("support") or {}
    pr = ((sup.get("pose_correct") or {}).get("refine")) or {}
    car = sup.get("carve") or {}
    return {"items": [{"gid": (it.get("mask_ids") or [None])[0], "n_mask_ids": len(it.get("mask_ids") or []), "name": it.get("name"), "volume_ml": it.get("volume_ml")} for it in res.get("items", [])],
            "refine_mode": pr.get("mode"), "refine_reason": pr.get("reason"), "gain_all": pr.get("gain_all"), "sigma_hat_mm": pr.get("sigma_hat_mm"),
            "carve_used": car.get("used"), "carve_sigma_mm": car.get("sigma_mm"), "mask_evidence": (sup.get("mask_evidence") or {})}


def run_one(sd: Path, work: Path, live: bool | str) -> dict:
    """live False / "stored": masks exist before refinement (the GTM arm); True / "live": support_local off + maskless refinement; "sl_off": only support_local off;
    "rf_off": only the maskless refinement."""
    from eval.errbudget_synth_runmeal import setup
    from eval.frozen_run import patched_shipped
    from foodscan import main as M
    cl, out = work / "cl", work / "out"
    shutil.rmtree(work, ignore_errors=True)
    setup(sd, cl)
    names = sorted({v["name"] for k, v in json.loads((sd / "gt/masks/instances.json").read_text()).items() if int(k) < 252})
    saved = dict(M.SETTINGS)
    try:
        if live is True or live == "live":
            M.SETTINGS.update(support_local=False, pose_refine_kw=dict(MASKLESS_REFINE))
        elif live == "sl_off":
            M.SETTINGS.update(support_local=False)
        elif live == "rf_off":
            M.SETTINGS.update(pose_refine_kw=dict(MASKLESS_REFINE))
        with patched_shipped(None, None) as cap:
            res = M.run(cl, out, names=names, masks_dir=cl / "masks", poses="arkit", plated_stack=True)
    finally:
        M.SETTINGS.clear()
        M.SETTINGS.update(saved)
    import json as _j
    res = _j.loads(_j.dumps(res, default=str))
    return summ(res, cap.get("raw") or {})


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run"])
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--index", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tmp", type=Path, default=Path("/tmp"))
    ap.add_argument("--variants", default="stored,live", help="comma list of stored | live | sl_off | rf_off")
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    sset, sd = lines[a.index][0], Path(lines[a.index][1].strip())
    cap = "T2" if "/lowring/arms/T2/" in str(sd) else "T0"
    f = a.out / f"{cap}__{sd.name}.json"
    a.out.mkdir(parents=True, exist_ok=True)
    t = time.time()
    rec = {"scene": sd.name, "cap": cap, "scan_dir": str(sd)}
    work = a.tmp / f"rmask_dev_{sd.name}_{cap}"
    try:
        for v in a.variants.split(","):
            rec[v] = run_one(sd, work / v, v)
        rec["ok"] = True
    except Exception as e:                                                # noqa: BLE001
        import traceback
        rec.update(ok=False, error=f"{type(e).__name__}: {e}", traceback=traceback.format_exc()[-2500:])
    finally:
        shutil.rmtree(work, ignore_errors=True)
    rec["seconds"] = round(time.time() - t, 1)
    f.write_text(json.dumps(rec, indent=1, default=str))
    print(cap, sd.name, rec.get("ok"), rec["seconds"], "s")


if __name__ == "__main__":
    main()
