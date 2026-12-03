"""corrfit dual-estimator stage 1 (docs/CORRECTION_REFIT.md section D): for every item the stock volume, the carve-forced volume and the plane-closing volume.

    python -m eval.corrfit_dual_run [SCENE ...] --out DIR [--list FILE] [--masks gt|sam --dump ROOT --sset NAME] [--poses pipeline|gt] [--depth pipeline|clean]
        [--dish adopted|<make_arm name>] [--force-all] [--paths] [--claim] [--deadline-min N] [--retry-errors]

Per scene (no edit to foodscan/): run 1 = the stock stage (`volume=auto`; for the N rungs (clean depth) `volume=carve` is forced by the rung itself, so stock = carve there and only one run is made).
`foodscan.run_meal.item_volume_result` is wrapped from here (as eval.surfbias_run does) so that every item also records `volume_plane_ml`, the plane-closing volume with the underside
correction, whichever path the scan took (carved scans: the same function applied to the envelope, `carved_ml=None`).  Run 2 = `volume=carve` forced, made when the stock gate chose plane
closing (or always with --force-all, used on DEV-40 to verify that the forced volume equals the stock volume on gate-on scenes).  Learned correction OFF in every run.
Output OUT/<tag>/<scene>.json, tag = dual_p<poses>_d<depth>_<dish>[_m<masks>]: {"gate": {used, why, sigma_mm, margin_mm}, "rows_stock", "rows_carve" (None when no 2nd run), "scene_row", ...};
a row is corrfit_run.build_rows' row plus v_final (item volume_ml of that run), v_plane, v_env, v_carved (volume_carved_ml or None).
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from pathlib import Path

import numpy as np

from eval import corrfit_run as R


def install_plane_capture():
    """Wrap run_meal.item_volume_result: every returned item dict gets volume_plane_ml.  Returns the restore function."""
    import foodscan.run_meal as RM
    orig = RM.item_volume_result

    def ivr(volume_envelope_ml, item_pts, ref, name, kind=None, carved_ml=None):
        out = orig(volume_envelope_ml, item_pts, ref, name, kind, carved_ml)
        if carved_ml is None:
            out["volume_plane_ml"] = float(out["volume_ml"])
        elif volume_envelope_ml > 0:
            try:
                out["volume_plane_ml"] = float(orig(volume_envelope_ml, item_pts, ref, name, kind, None)["volume_ml"])
            except Exception:                                                                   # noqa: BLE001
                out["volume_plane_ml"] = float("nan")
        else:
            out["volume_plane_ml"] = float("nan")
        return out

    RM.item_volume_result = ivr

    def restore():
        RM.item_volume_result = orig
    return restore


def tag_of(poses: str, depth: str, dish: str, masks: str = "gt") -> str:
    return "dual_" + R.tag_of(poses, depth, dish, masks)


def _rows(r: dict, scene: str, meta: dict, split_tab: dict):
    rows, srow = R.build_rows(r, scene, meta, split_tab)
    by_id = {int(it["id"]): it for it in r.get("items", [])}
    for row in rows:
        it = by_id.get(int(row["item_id"]), {})
        row.update(v_final=it.get("volume_ml"), v_plane=it.get("volume_plane_ml"), v_env=it.get("volume_envelope_ml"), v_carved=it.get("volume_carved_ml"))
    return rows, srow


def run_scene(scene: str, out_dir, manifest: dict, split_tab: dict, scans_root, poses="pipeline", depth="pipeline", dish="adopted", scan_dir=None, masks="gt", dump=None, sset=None,
              force_all: bool = False) -> dict:
    out_dir = Path(out_dir)
    tag = tag_of(poses, depth, dish, masks)
    f = out_dir / tag / f"{scene}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    mrow = manifest.get(scene)
    meta = R.scene_meta(scene, mrow)
    if scan_dir:
        meta["split"] = "ext"
    sd = Path(scan_dir) if scan_dir else R.resolve_scan(scene, mrow, scans_root)
    rung = R.rung_of(poses, depth)
    forced_rung = "N" in rung
    restore = install_plane_capture()
    try:
        if masks == "gt" and (not (sd / "gt/masks/instances.json").exists() or not any((sd / "gt/masks").glob("*.png"))):
            raise FileNotFoundError(f"no GT masks under {sd}/gt/masks")
        from eval.volseg_run import run_one
        ss = sset or meta["split"] or "nightgen"
        (out_dir / "_work" / tag / rung / ss).mkdir(parents=True, exist_ok=True)

        def one(volume):
            rec: dict = {}
            kw: dict = {"volume": volume}
            if dish != "adopted":
                from eval.dishfit_arms import make_arm
                kw["dish_fn"] = make_arm(dish, rec)
            r = run_one(sd, ss, rung, masks, Path(dump) if dump else None, out_dir / "_work", tag, kw, None, None, "sam", 3.0)
            r.pop("kw", None)
            return r, rec

        r1, rec1 = one("carve" if forced_rung else "auto")
        cinfo = ((r1.get("support") or {}).get("carve")) or {}
        gate = {"used": bool(cinfo.get("used")) if cinfo else False, "why": cinfo.get("why"), "sigma_mm": cinfo.get("sigma_mm"), "margin_mm": cinfo.get("margin_mm"), "has_carve_info": bool(cinfo),
                "forced_rung": forced_rung}
        rows1, srow1 = _rows(r1, scene, meta, split_tab)
        rows2 = srow2 = None
        if not forced_rung and (force_all or not gate["used"]):
            r2, _ = one("carve")
            rows2, srow2 = _rows(r2, scene, meta, split_tab)
            gate["carve2_why"] = (((r2.get("support") or {}).get("carve")) or {}).get("why")
        srow1.update(poses=poses, depth=depth, dish_arm=dish, masks=masks, rung=rung, scan_dir=str(sd), fingerprint_ok=R.fingerprint_ok(r1.get("pipeline_version")),
                     dish_info=rec1.get("arm_info"))
        res = {"scene": scene, "tag": tag, "gate": gate, "scene_row": srow1, "scene_row_carve": srow2, "rows_stock": rows1, "rows_carve": rows2}
    except Exception as e:                                                                    # noqa: BLE001
        res = {"scene": scene, "tag": tag, "error": repr(e), "tb": traceback.format_exc()[-1500:], "scene_row": {"scene": scene, **{k: v for k, v in meta.items() if k != "mesh_of"}}}
    finally:
        restore()
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, default=R._jd))
    os.replace(tmp, f)
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--list", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--manifest", default=R.DEF_MANIFEST)
    ap.add_argument("--split-json", default=R.DEF_SPLIT)
    ap.add_argument("--scans-root", default=R.DEF_SCANS)
    ap.add_argument("--poses", default="pipeline", choices=["pipeline", "gt"])
    ap.add_argument("--depth", default="pipeline", choices=["pipeline", "clean"])
    ap.add_argument("--dish", default="adopted")
    ap.add_argument("--masks", default="gt", choices=["gt", "sam"])
    ap.add_argument("--dump", default=None)
    ap.add_argument("--sset", default=None, help="set name used for the SAM dump path <dump>/<sset>/<scene>.npz (nightgen heat dumps: ngen)")
    ap.add_argument("--force-all", action="store_true")
    ap.add_argument("--paths", action="store_true", help="--list lines are '<set>\\t<scan dir>' (external scenes, e.g. segbench DEV-40)")
    ap.add_argument("--claim", action="store_true")
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--deadline-min", type=float, default=None)
    ap.add_argument("--shuffle-seed", type=int, default=None)
    a = ap.parse_args(argv)
    scenes = list(a.scenes)
    ext: dict = {}
    ssets: dict = {}
    if a.list and a.paths:
        for ln in a.list.read_text().splitlines():
            if ln.strip():
                p = ln.split("\t")[-1].strip()
                ext[Path(p).name] = p
                ssets[Path(p).name] = ln.split("\t")[0].strip()
        scenes += list(ext)
    elif a.list:
        scenes += [ln.split("\t")[0].strip() for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.shuffle_seed is not None:
        np.random.default_rng(a.shuffle_seed).shuffle(scenes)
    manifest, split_tab = R.load_manifest(a.manifest), R.load_split(a.split_json)
    tag, t0 = tag_of(a.poses, a.depth, a.dish, a.masks), time.time()
    for sc in scenes:
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached, stopping", flush=True)
            break
        if sc not in manifest and sc not in ext:
            print(sc, "not an accepted scene in the manifest: skipped", flush=True)
            continue
        if R.done(a.out, tag, sc, a.retry_errors):
            continue
        if a.claim and not R.claim(a.out, tag, sc):
            continue
        t = time.time()
        res = run_scene(sc, a.out, manifest, split_tab, a.scans_root, a.poses, a.depth, a.dish, ext.get(sc), a.masks, a.dump, a.sset or ssets.get(sc), a.force_all)
        print(sc, tag, "ERROR " + res["error"] if "error" in res else f"ok {time.time() - t:.0f}s gate_used={res['gate']['used']} rows={len(res['rows_stock'])} carve2={res['rows_carve'] is not None}", flush=True)


if __name__ == "__main__":
    main()
