"""SAM 3D x carve fusion on the plated multi-item synthetic scenes v3 (val+test, 50 scenes) and v4 (50 scenes). One JSON row per ITEM, restartable, shardable.

    python -u pipeline/eval/s3dfuse_synth.py --ds v3|v4 --out DIR [--scenes s000240 ...] [--shard K --nshards N] [--no-sam] [--no-gt]

Code versions (cluster): foodscan / eval.* come from the FROZEN harness snapshot $S3D_SYNTHSTACK (resume_synthstack/pipeline, commit fecafac1: the code of
the stored R2 = ship_model_ml numbers), sam3d_fuse from this snapshot (resume_s3dfuse/code/pipeline). The per-item carve is rebuilt exactly as
eval.carvefix_synth.shipped does it (GT dish support, refined poses, 24 views stride 1 conf >= 1, dish-lowered plane pi, carve_plan auto margin,
interface=True) from the stored harness root out/refine_<ds>/scans/<scene> (lift.npz, result.json, refined frames.jsonl). The carve call is captured like
sam3d_fuse.hook (item_pts, plane, views, margin, min_votes, grid, iface_args keep0, v_raw) and handed to sam3d_fuse.analyze.analyze together with the
saved SAM 3D views of the item whose T_cw is replaced by the refined pose of the same frame index (one pose frame for mesh and carve).
Row: stored rung estimates (R1, R2, add, layer), recomputed carve shell-model volume (check_model_ml), analyze() output, and `ivr`: every fused variant
passed through foodscan.volume.item_volume_result(..., carved_ml=v)["volume_ml"] (the harness' rung transform). Amodal add stays out of the fused values.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
S3 = HERE.parents[0]                                                     # pipeline dir of this snapshot (sam3d_fuse lives here)
PROJ = Path(os.environ.get("S3D_PROJ", "/nfs/roberts/project/cpsc4900/cpsc4900_njl36"))
SS = Path(os.environ.get("S3D_SYNTHSTACK", str(PROJ / "resume_synthstack/pipeline")))
if SS.is_dir():                                                          # harness code first (foodscan, eval.*), my sam3d_fuse after it
    sys.path[:] = [str(SS), str(S3)] + [p for p in sys.path if p not in ("", str(HERE), str(S3), str(SS))]
else:
    sys.path[:] = [str(S3)] + [p for p in sys.path if p not in ("", str(HERE))]

import numpy as np  # noqa: E402

T_CM = 8.189281643514171 / 10.0          # sauce layer thickness (cm), eval.synthstack_report.T_CM
SKIP = ("leaf", "topping")               # foodscan.amodal_fill.SKIP_KINDS
R2ROOT = PROJ / "resume_synthstack/out"
MINE = PROJ / "resume_s3dfuse"


def paths(ds: str, scene: str) -> dict:
    n = int(scene[1:])
    if ds == "v3":
        raw = PROJ / "data/synth/nvpilot_v3" / ("val" if n < 270 else "test")
        sam = [PROJ / "data/sam3d_synth_v3", MINE / "sam3d_extra_v3"]
    else:
        raw = PROJ / "data/synth/nvpilot_v4_test/test"
        sam = [PROJ / "resume_synth/sam3d_v4", MINE / "sam3d_extra_v4"]
    return dict(raw=raw / "scans" / scene, spec=raw / "specs" / scene, cl=R2ROOT / f"refine_{ds}/scans/{scene}", sam=sam)


def scenes_of(ds: str) -> list[str]:
    return [f"s{n:06d}" for n in (range(240, 290) if ds == "v3" else range(1000, 1050))]


@contextmanager
def capture_keep0():
    from foodscan import volume as V
    orig, st = V.carve_interface, {}

    def wrap(keep, keep0, cand, shape2, ii, jj, nh, uv0, plane, vox, *a, **k):
        st["iface_args"] = {"keep0": keep0.copy()}
        return orig(keep, keep0, cand, shape2, ii, jj, nh, uv0, plane, vox, *a, **k)
    V.carve_interface = wrap
    try:
        yield st
    finally:
        V.carve_interface = orig


def sam_frames(sam_roots, scene, iid, Tcw):
    from common import Frame
    for root in sam_roots:
        vfs = sorted((root / "views").glob(f"{scene}__i{iid}__f*.npz"))
        fr = []
        for v in vfs:
            if not (root / "sam3d_out" / f"{v.stem}__pm.npz").exists() or int(v.stem.split("__f")[-1]) not in Tcw:
                continue
            f = Frame(v.stem.split("__f")[-1], v, root / "sam3d_out")
            f.d["T_cw"] = Tcw[int(f.id)]                                 # refined harness pose in place of the exported / G one
            fr.append(f)
        if fr:
            return fr, str(root)
    return [], None


def one_item(it, ctx, a) -> dict:
    from foodscan.volume import Plane, carve_item_volume, carve_plan, carve_shell_model_ml, item_volume_result
    from sam3d_fuse import analyze as AN
    t0 = time.time()
    scene, iid = ctx["scene"], int(it["id"])
    plane, sup, views, owner, pts, food = ctx["plane"], ctx["sup"], ctx["views"], ctx["owner"], ctx["pts"], ctx["food"]
    kind = it.get("kind")
    r1 = it["ship_auto_ml"]
    r2 = it["ship_model_ml"] if it.get("ship_model_ml") is not None else r1
    add = float(it.get("amodal_add_ml") or 0.0) * (0.0 if kind in SKIP else 1.0)
    layer = None if it.get("a_obs_cm2") is None else float(it["a_obs_cm2"]) * T_CM
    row = dict(key=f"{scene}__i{iid}", scene=scene, id=iid, name=it["name"], kind=kind, source=it.get("source"), gt_ml=it.get("gt_ml"),
               off_container=it.get("off_container"), stack_frac_any=it.get("stack_frac_any"), topping=(kind == "topping"), leaf=(kind == "leaf"),
               env_ml=it["volume_envelope_ml"], stored=dict(r1=r1, r2=r2, add=add, layer=layer, r3=r2 + add,
                                                            r4=(layer if kind == "topping" and layer is not None else r2 + add),
                                                            ship_model_ml=it.get("ship_model_ml"), ship_raw_ml=it.get("ship_raw_ml")))
    ip = sup.points_above(pts[food == iid], min_height=0.001)
    pi = Plane(plane.normal, plane.d - float(np.median(sup.height_at(ip))))
    ipi = pi.height(ip) > 0.001
    use, margin, info = carve_plan("auto", views, plane, ip.mean(0))
    row["carve_used"] = bool(use)
    if not use:
        row["note"] = "carve gate off: R2 falls back to ship_auto_ml"
        return row

    def proc(v):
        return None if v is None else float(item_volume_result(it["volume_envelope_ml"], ip, sup, it["name"], None, carved_ml=float(v))["volume_ml"])
    sigma = info["sigma_mm"] / 1000
    with capture_keep0() as st:
        v_raw, ci = carve_item_volume(ip[ipi], pi, views, owner, iid, margin=margin, interface=True)
    model = carve_shell_model_ml(v_raw, ci.get("interface"), views, sigma, margin, ci["min_votes"])
    row.update(check_model_ml=proc(model), margin_mm=margin * 1e3, sigma_mm=info["sigma_mm"], min_votes=ci["min_votes"], carve_raw_ml=float(v_raw))
    if a.no_sam or ci.get("grid") is None or st.get("iface_args") is None:
        row["note"] = row.get("note") or ("no carve grid" if ci.get("grid") is None else "no-sam run")
        return row
    cap = dict(item_pts=np.asarray(ip[ipi]), plane=pi, views=views, margin=margin, item_id=iid, min_votes=ci["min_votes"], grid=ci["grid"],
               iface_args=st["iface_args"], v_raw=v_raw)
    gt = None
    if not a.no_gt and not row["leaf"]:
        from sam3d_fuse.synth_gt import build_gt, check
        try:
            gt, gi = build_gt(ctx["raw"], ctx["spec"], iid, ctx["reg"][0], ctx["reg"][1], it.get("gt_ml"), allow_open=a.open_gt)
            if gt is not None:
                gi.update(check(gt))
            row["gt_info"] = gi
        except Exception:                                                # noqa: BLE001
            row["gt_info"] = dict(error=traceback.format_exc()[-600:])
            gt = None
    frames, root = sam_frames(ctx["sam"], scene, iid, ctx["Tcw"])
    row.update(n_sam=len(frames), sam_root=root, oracle_used=gt is not None)
    out = AN.analyze(cap, sigma, frames, gt, log=lambda s: print(f"{scene} i{iid}", s, flush=True))
    row.update(out)
    keys = [AN._key(t, d) for t in AN.TOLS for d in AN.DEEPS]
    ivr = {"shell_only": proc(row["shell_only_ml"]), "harmonic": proc(row["harmonic_ml"]), "carve_raw": proc(row["carve_raw_ml"])}
    if out["views"]:
        for k in keys:
            ivr[f"median:{k}"] = proc(np.median([v["fused"][k] for v in out["views"]]))
            ivr[f"vote:{k}"] = proc(out["vote"][k])
        ivr["sam_full"] = proc(np.median([v["sam_full_ml"] for v in out["views"]]))
    if "oracle" in out:
        for k in keys:
            ivr[f"oracle:{k}"] = proc(out["oracle"][k])
    row["ivr"] = ivr
    row["seconds_item"] = round(time.time() - t0, 1)
    return row


def one_scene(ds, scene, a) -> None:
    from eval import sam3d_synth_prep as prep
    from foodscan.loader import Scan
    from foodscan.volume import Plane, depth_views, make_owner
    P = paths(ds, scene)
    out = a.out / ds
    out.mkdir(parents=True, exist_ok=True)
    res = json.loads((P["cl"] / "result.json").read_text())
    todo = [it for it in res["items"] if (a.items is None or int(it["id"]) in a.items) and not (out / f"{scene}__i{it['id']}.json").exists()]
    if not todo:
        return
    t0 = time.time()
    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
    reg = (np.array(res["reg_R"]), np.array(res["reg_t"]))
    sup = prep.gt_support(P["raw"], plane, reg)
    z = np.load(P["cl"] / "lift.npz")
    pts, lab = z["xyz"].astype(float), z["lift_label"]
    food = np.where(lab >= 252, 0, lab)
    scan = Scan(P["cl"], poses="arkit")
    ctx = dict(scene=scene, plane=plane, reg=reg, sup=sup, pts=pts, food=food, views=depth_views(scan, stride=1, min_conf=1), owner=make_owner(pts, food),
               Tcw={f.index: f.T_cw for f in scan.frames}, raw=P["raw"], spec=P["spec"], sam=P["sam"])
    print(f"== {ds} {scene}: {len(todo)} items, setup {time.time() - t0:.0f}s", flush=True)
    for it in todo:
        dst = out / f"{scene}__i{it['id']}.json"
        try:
            row = one_item(it, ctx, a)
        except Exception:                                                # noqa: BLE001
            row = dict(key=f"{scene}__i{it['id']}", error=traceback.format_exc()[-1500:])
            print("FAIL", scene, it["id"], row["error"], flush=True)
            (out / f"{scene}__i{it['id']}.error.json").write_text(json.dumps(row))
            continue
        dst.write_text(json.dumps(row, default=float))
        print("done", row["key"], dict(n_sam=row.get("n_sam"), check=row.get("check_model_ml"), stored=row["stored"]["ship_model_ml"], sec=row.get("seconds_item")), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ds", required=True, choices=["v3", "v4"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scenes", nargs="*", default=None)
    ap.add_argument("--items", nargs="*", type=int, default=None, help="restrict to these item ids (all given scenes)")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--no-sam", action="store_true", help="carve rebuild + R2 check only (no analyze)")
    ap.add_argument("--no-gt", action="store_true", help="skip the oracle / diagnosis GT mesh")
    ap.add_argument("--open-gt", action="store_true", help="also build oracle meshes for non-watertight GT meshes (nv3d scans); default skips them")
    a = ap.parse_args()
    sc = a.scenes or scenes_of(a.ds)
    for i, s in enumerate(sc):
        if i % a.nshards != a.shard:
            continue
        try:
            one_scene(a.ds, s, a)
        except Exception:                                                # noqa: BLE001
            print("FAIL scene", s, traceback.format_exc()[-1500:], flush=True)


if __name__ == "__main__":
    main()
