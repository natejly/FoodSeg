"""FROZEN-1 runner: scan directory -> per-item name, volume (mL), mass (g), kcal (docs/FROZEN_CONFIG.md).  CPU stages; the GPU stages are eval.frozen_gpu.

    python -m eval.frozen_run prep    --root ROOT --caps T0,T2 [--shard i --nshards n]      shipped-namer crops of every scan (stops the shipped main path right before naming)
    python -m eval.frozen_run lift-a  --root ROOT --caps T0,T2                              pass A: instances of the "single food item" dump (no names), the instance set A5 names
    python -m eval.frozen_run bundle  --root ROOT --caps T0,T2                              A5 views / crops / geometry of the pass-A instances (eval.name3d_prep.build_scene3d)
    python -m eval.frozen_run run     --root ROOT --arms BASE,CAP,SEG,FROZEN1[,GTM_T0,...] [--cap R]   one result JSON per (arm, scan): ROOT/runs/<arm>/<set>/<scene>.json (+ .lift.npz)
    python -m eval.frozen_run price   --root ROOT --arms ...                                kcal fallback (LLM ingredient breakdown) for items the table cannot price (needs OPENAI_BASE_URL)
    python -m eval.frozen_run show --root ROOT --arm FROZEN1 [--scene S]                     print name / volume / mass / kcal of every item (the answer for one scan)
  single entry point for ONE scan directory (simulated or real): bash scripts/bouchet/frz_scan.sh SCAN_DIR OUT_ROOT  (all stages on one GPU node, then `show`)

The arms (eval.frozen_config.ARM_SPEC): BASE = shipped pipeline on the stock scan; CAP = shipped pipeline on the T2 scan; SEG = stock scan + P8 + A1 + A5; FROZEN1 = T2 scan + P8 + A1 + A5;
diagnostics GTM_* (GT masks + GT names, volume ceiling, the shipped main path with oracle masks) and ORN_* (the FROZEN1 chain with the oracle name list and counts instead of A5).
"Shipped" = foodscan.main.run with plated_stack forced on (SAM 3 "single food item", merge none; the capture app writes scanMode plated for plate scans), the learned correction OFF
(PLATED_STACK["learned_correction"] := None; items carry the pipeline volume in volume_ml and volume_pipeline_ml), the VLM namer = Qwen3-VL-8B.  SAM 3 and the namers run on the GPU stages
and are replayed here from their stored outputs (foodscan.sam_replay): the replay is the shipped code path with the detections served from disk (no foodscan file is edited).
No stage reads gt/ except the diagnostic arms (GTM_*, ORN_*) and `frozen_score`.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

import numpy as np

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")                      # bit-reproducibility condition of the volume budget (docs/SURFACE_BIAS.md section 8)

from eval import frozen_config as C                      # noqa: E402
from eval.frozen_gpu import _atomic_json, oracle_names, read_units  # noqa: E402


# ------------------------------------------------------------------------------------------------------------------------------ shipped path under patches
class _Offline(RuntimeError):
    pass


def blind_workdir(sd: Path, cl: Path) -> None:
    """Scan inputs only: rgb / depth / conf / smooth_depth symlinks + frames.jsonl + meta.json (no gt.json, no gt/, no masks)."""
    cl.mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth", "depth_hr"):
        if (sd / sub).exists() and not (cl / sub).exists():
            (cl / sub).symlink_to(sd / sub)
    if (sd / "frames.jsonl").exists():
        (cl / "frames.jsonl").write_bytes((sd / "frames.jsonl").read_bytes())
    if (sd / "meta.json").exists():                                                              # the generator's physics bookkeeping (settle_*: one entry per rigid body = the item count) is not scan input
        meta = json.loads((sd / "meta.json").read_text())
        (cl / "meta.json").write_text(json.dumps({k: v for k, v in meta.items() if not str(k).startswith("settle")}))


def shipped_kw(plated: bool = True) -> dict:
    """The keyword arguments foodscan.main.run passes to run_meal.run (SETTINGS with the plated stack laid over them), WITHOUT the learned correction."""
    from foodscan import main as M
    eff = M.effective_settings(plated_stack=plated)
    kw = {k: v for k, v in eff.items() if k not in ("seg_mode", "linker", "simplify_names", "rename_fusion", "matching", "plated_stack", "gpt_assist", "gpt_model", "kcal_fallback")}
    kw["learned_correction"] = None
    return kw


@contextlib.contextmanager
def patched_shipped(names_fn=None, dump: Path | None = None):
    """foodscan.main.run with (a) naming.name_scan := names_fn (the stored names / a capture), (b) segment.Sam3ImageBackend := a replay of `dump`, (c) the learned correction OFF,
    (d) the online FDC lookup disabled (compute nodes have no internet; the local nutrition table and the LLM fallback are the only price sources).  Yields a dict that receives
    {"raw": run_meal.run's result} of the last call."""
    from foodscan import main as M
    from foodscan import naming, nutrition, run_meal, segment
    from foodscan.sam_replay import ReplayBackend
    saved = (run_meal.run, naming.name_scan, segment.Sam3ImageBackend, M.PLATED_STACK, M._learned_record, nutrition.Nutrition.lookup)
    cap: dict = {}

    def spy(*a, **kw):
        r = saved[0](*a, **kw)
        cap["raw"] = r
        return r

    def offline(*a, **kw):
        raise _Offline("FDC online lookup disabled")

    try:
        run_meal.run = spy
        if names_fn is not None:
            naming.name_scan = names_fn
        if dump is not None:
            segment.Sam3ImageBackend = lambda *a, **k: ReplayBackend(dump)
        M.PLATED_STACK = {**M.PLATED_STACK, "learned_correction": None}
        M._learned_record = lambda res, decision, ckpt: {"applied": False, "reason": "FROZEN-1: learned correction OFF (volume_ml == volume_pipeline_ml)"}
        nutrition.Nutrition.lookup = offline
        yield cap
    finally:
        run_meal.run, naming.name_scan, segment.Sam3ImageBackend, M.PLATED_STACK, M._learned_record, nutrition.Nutrition.lookup = saved


def keep_masks(root: Path, arm: str, sset: str, sd: Path, masks: Path) -> Path | None:
    """SAVE (not compute) the per-frame label masks and instances.json the run actually used, next to its result file: runs/<arm>/<set>/<scene>.masks/ (the raw detections `raw/` are left out; they are in
    the dump).  Sensitivity family M of docs/CONFIRM_PREREG.md (appendix B) gives these masks to run_meal FIRST (the supplied-mask entry point) so that the pose refinement sees them; keeping them means
    it can be computed later on CPU without re-running SAM 3 or a namer (about 0.3 MB per cell)."""
    if not Path(masks).is_dir():
        return None
    dst = root / "runs" / arm / sset / f"{sd.name}.masks"
    tmp = dst.with_name(dst.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(masks, tmp, ignore=shutil.ignore_patterns("raw"))
    shutil.rmtree(dst, ignore_errors=True)
    os.replace(tmp, dst)
    return dst


def _items_pipeline_volume(items: list[dict]) -> None:
    for it in items:
        if it.get("volume_ml") is not None:
            it["volume_pipeline_ml"] = it["volume_ml"]


def _save_run(root: Path, arm: str, sset: str, sd: Path, res: dict, lift: Path | None, extra_lift: dict | None = None) -> Path:
    f = root / "runs" / arm / sset / f"{sd.name}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    if lift is not None and lift.exists():
        z = np.load(lift, allow_pickle=True)
        tmp = f.with_suffix(".lift.tmp.npz")
        np.savez_compressed(tmp, lift_label=z["lift_label"], xyz=z["xyz"], **(extra_lift or {}))
        os.replace(tmp, f.with_suffix(".lift.npz"))
    _atomic_json(f, res)
    return f


def _run_main(sd: Path, cl: Path, out: Path, poses: str, names_fn, dump: Path | None) -> tuple[dict, dict]:
    """foodscan.main.run (plated stack, learned OFF) on a blind work dir with the stored names / dump.  -> (converted result, raw run_meal result)."""
    from foodscan import main as M
    shutil.rmtree(cl, ignore_errors=True)
    shutil.rmtree(out, ignore_errors=True)
    blind_workdir(sd, cl)
    with patched_shipped(names_fn, dump) as cap:
        res = M.run(cl, out, poses=poses, plated_stack=True)
    raw = cap.get("raw") or {}
    res = json.loads(json.dumps(res, default=str))
    _items_pipeline_volume(res.get("items", []))
    res.update(support=raw.get("support"), dropped_items=raw.get("dropped_items"), prompt_names=raw.get("prompt_names"))
    return res, raw


def _names_fn(items: list[dict]):
    """name_scan replacement returning the stored items (dicts with 'name')."""
    def ns(frames, *a, **kw):
        return [dict(i) for i in items]
    return ns


# ------------------------------------------------------------------------------------------------------------------------------ prep (shipped-namer crops)
def stage_prep(root: Path, caps: list[str], poses: str, shard: int, nshards: int) -> None:
    from foodscan import main as M
    from foodscan import naming
    units = read_units(root, caps)[shard::nshards]
    for cap, sset, sd in units:
        z = root / "prep" / cap / sd.name / "crops.npz"
        if z.exists():
            continue
        cl = root / "work" / "prep" / cap / sd.name
        shutil.rmtree(cl, ignore_errors=True)
        blind_workdir(sd, cl)
        got: dict = {}

        def ns(frames, *a, **kw):
            got["frames"] = [np.asarray(f) for f in frames]
            raise naming.NamingFailed("prep: crops captured")

        t = time.time()
        try:
            with C.scene_limit(C.SCENE_LIMIT_S["cpu"]), patched_shipped(ns, None):
                M.run(cl, root / "work" / "prep_out" / cap / sd.name, poses=poses, plated_stack=True)
        except Exception:                                                                       # noqa: BLE001
            traceback.print_exc()
        if got.get("frames"):
            z.parent.mkdir(parents=True, exist_ok=True)
            tmp = z.with_name(z.name + ".tmp.npz")
            np.savez_compressed(tmp, **{f"c{i}": f for i, f in enumerate(got["frames"])})
            os.replace(tmp, z)
            print("prep", cap, sd.name, [f.shape for f in got["frames"]], f"{time.time() - t:.0f}s", flush=True)
        else:
            print("FAIL prep", cap, sd.name, flush=True)
        shutil.rmtree(cl, ignore_errors=True)
        shutil.rmtree(root / "work" / "prep_out" / cap / sd.name, ignore_errors=True)


# ------------------------------------------------------------------------------------------------------------------------------ pass A (instances) and the A5 bundle
def replay_dump_a(root: Path, cap: str, scene: str) -> Path:
    """The first dump as the replay file of pass A: it already holds the keys "food" and GENERIC_PHRASE (identical detections), so the generic wrapper of the shipped path finds its key."""
    return root / "dump" / cap / f"{scene}.npz"


def stage_lift_a(root: Path, caps: list[str], poses: str, shard: int, nshards: int) -> None:
    """Pass A: the shipped segmentation + lift on the generic prompt alone (names = []), through run_meal.  Its kept items are the instance set that A5 names."""
    from foodscan import main as M
    from foodscan import run_meal, segment
    from foodscan.sam_replay import ReplayBackend
    for cap, sset, sd in read_units(root, caps)[shard::nshards]:
        fo = root / "a" / cap / sd.name / "pass_a.json"
        dump = replay_dump_a(root, cap, sd.name)
        if fo.exists() or not dump.exists():
            continue
        cl = root / "work" / "a" / cap / sd.name
        shutil.rmtree(cl, ignore_errors=True)
        blind_workdir(sd, cl)
        t = time.time()
        saved = segment.Sam3ImageBackend
        try:
            segment.Sam3ImageBackend = lambda *a, **k: ReplayBackend(dump)
            kw = shipped_kw(True)
            with C.scene_limit(C.SCENE_LIMIT_S["cpu"]):
                res = run_meal.run(cl, masks_dir=cl / "masks", segment=True, vlm_names=False, seg_mode="image", linker="covote", poses=poses, nutrition=False, **kw)
            ids = [int(k) for k in json.loads((cl / "masks" / "instances.json").read_text())]
            idmap = M._mask_id_map(ids, res)
            inst: dict[str, list[int]] = {}
            for m, i in idmap.items():
                inst.setdefault(str(i), []).append(int(m))
            keep = {str(it["id"]) for it in res["items"]}
            rec = {"scene": sd.name, "cap": cap, "n_items": len(res["items"]), "inst": {k: sorted(v) for k, v in inst.items() if k in keep},
                   "items": [{k: it.get(k) for k in ("id", "n_points", "volume_ml", "footprint_cm2", "height_mm")} for it in res["items"]], "seconds": round(time.time() - t, 1)}
            md = root / "a" / cap / sd.name / "masks"
            shutil.rmtree(md, ignore_errors=True)
            shutil.copytree(cl / "masks", md, ignore=shutil.ignore_patterns("raw"))
            _atomic_json(fo, rec)
            print("lift-a", cap, sd.name, rec["n_items"], "items", f"{rec['seconds']}s", flush=True)
        except Exception:                                                                       # noqa: BLE001
            print("FAIL lift-a", cap, sd.name, flush=True)
            traceback.print_exc()
        finally:
            segment.Sam3ImageBackend = saved
            shutil.rmtree(cl, ignore_errors=True)


def stage_bundle(root: Path, caps: list[str], shard: int, nshards: int) -> None:
    """The A5 bundle of the pass-A instances: 5 visibility-chosen views (dim crops, 896 px) + geometry per instance (eval.name3d_prep.build_scene3d with the override layout of the real scans)."""
    from eval import name3d_prep as P
    for cap, sset, sd in read_units(root, caps)[shard::nshards]:
        fa = root / "a" / cap / sd.name / "pass_a.json"
        out = root / "bundle" / cap
        if not fa.exists() or (out / "sam" / sd.name / "meta.json").exists():
            continue
        rec = json.loads(fa.read_text())
        inst = {int(k): v for k, v in rec["inst"].items()}
        if not inst:
            continue
        t = time.time()
        try:
            with C.scene_limit(C.SCENE_LIMIT_S["cpu"]):
                P.build_scene3d(Path("."), Path("."), out, sd.name, "sam", C.A5["views"], C.A5["view_side"], True, override=(sd, inst, root / "a" / cap / sd.name / "masks"))
            print("bundle", cap, sd.name, len(inst), "instances", f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                       # noqa: BLE001
            print("FAIL bundle", cap, sd.name, flush=True)
            traceback.print_exc()


# ------------------------------------------------------------------------------------------------------------------------------ P8 replay dump
def merge_prompts(dumps: list[Path]):
    """{prompt: (reader, dump index)} over the dumps given (first holder wins) and the number of frames."""
    from foodscan.sam_replay import ReplayBackend
    rbs = [ReplayBackend(p) for p in dumps if p is not None and Path(p).exists()]
    where: dict = {}
    for rb in rbs:
        for p in rb.idx["prompts"]:
            where.setdefault(p, rb)
    return where, rbs


def build_p8_dump(dump_a: Path, dump_b: Path | None, out: Path, names: list[str], counts: dict[str, int], cfg: dict | None = None) -> dict:
    """The replay dump of one frozen-chain scene: keys "food" / GENERIC_PHRASE (generic detections), the name prompts with P8 applied (eval.sp2_filter.filter_dets, cfg P8_CFG: the k best
    detections per frame and name, k = the count of the name), and the aux prompts unchanged.  Name prompts come from the first dump, or from the pass-B dump when the first one lacks them."""
    from eval import sp2_filter as SF
    from foodscan.sam_replay import save_dump
    cfg = dict(C.P8_CFG if cfg is None else cfg)
    where, rbs = merge_prompts([dump_a, dump_b])
    want = C.sam_prompts(names)
    missing = [p for p in want if p not in where]
    if missing:
        raise KeyError(f"prompts missing from the dumps: {missing}")
    n_frames = len(rbs[0].idx["frames"])
    frames = []
    for fi in range(n_frames):
        dets = {p: where[p].detect(fi, p) for p in want}
        frames.append(SF.filter_dets(dets, [n for n in names if n in dets], cfg, {n: int(counts.get(n, 1)) for n in names}))
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = {k: v for k, v in rbs[0].idx.items() if k not in ("prompts", "frames")}
    tmp = out.with_name(out.name + ".tmp.npz")
    save_dump(tmp, want, frames, {**meta, "p8": cfg, "mask_source": "sam3", "names": names, "counts": counts})
    os.replace(tmp, out)
    return {"prompts": want, "frames": n_frames}


# ------------------------------------------------------------------------------------------------------------------------------ naming inputs of the arms
def a5_name_list(root: Path, cap: str, scene: str) -> tuple[list[str], dict[str, int], dict]:
    """(distinct names in first-seen order, count per name, per-instance names) from A5 (one name per pass-A instance; an instance without an answer adds nothing)."""
    nf = root / "a5" / cap / "names.json"
    per = json.loads(nf.read_text()).get(scene, {}) if nf.exists() else {}
    per = {k: v for k, v in per.items() if not k.startswith("_")}
    names: list[str] = []
    counts: dict[str, int] = {}
    for k in sorted(per, key=lambda s: int(s)):
        n = per[k]
        if n:
            n = C.norm_name(n)
            counts[n] = counts.get(n, 0) + 1
            if n not in names:
                names.append(n)
    return names, counts, per


def oracle_name_list(sd: Path) -> tuple[list[str], dict[str, int]]:
    oc = oracle_names(sd)
    return [n for n, _ in oc], {n: c for n, c in oc}


# ------------------------------------------------------------------------------------------------------------------------------ arms
def run_shipped(arm: str, cap: str, sset: str, sd: Path, root: Path, poses: str) -> dict:
    """BASE / CAP: the shipped pipeline (Qwen3-VL-8B names, SAM 3 "single food item" + the names, lift, volume, mass, kcal) on the stored names and dump, learned correction OFF."""
    nf = root / "names8b" / cap / f"{sd.name}.json"
    names_rec = json.loads(nf.read_text())
    cl, out = root / "work" / "run" / arm / sd.name, root / "work" / "run_out" / arm / sd.name
    t = time.time()
    res, raw = _run_main(sd, cl, out, poses, _names_fn(names_rec["items"]), root / "dump" / cap / f"{sd.name}.npz")
    res.update(arm=arm, cap=cap, set=sset, scene=sd.name, scene_dir=str(sd), chain="shipped", names_source="qwen3-vl-8b name_scan", vlm_names=names_rec["names"], seconds=round(time.time() - t, 1))
    _save_run(root, arm, sset, sd, res, cl / "lift.npz", {"instances": np.array((out / "masks" / "instances.json").read_text()) if (out / "masks" / "instances.json").exists() else np.array("{}")})
    keep_masks(root, arm, sset, sd, out / "masks")
    shutil.rmtree(cl, ignore_errors=True)
    shutil.rmtree(out, ignore_errors=True)
    return res


def _reprice(res: dict, raw: dict, assign: dict) -> None:
    """Rename the items by the A1 assignment and re-price them with the shipped mass / nutrition code: kind from the new name, the carved mass volume of that kind
    (volume.carved_mass_volume on the item's carved volume; plane-closed items keep their envelope), density_table.estimate_mass, the nutrition table (main._price)."""
    from foodscan import main as M
    from foodscan.density_table import infer_kind
    from foodscan.volume import carved_mass_volume
    from eval.frozen_a1 import first_name
    raw_by = {int(r["id"]): r for r in raw.get("items", [])}
    for it in res.get("items", []):
        i = int(it["id"])
        new = first_name(assign.get(i))
        it["name_shipped"] = it["name"]
        if new is None:
            it["name_source"] = "shipped (no A1 assignment)"
            continue
        r = raw_by.get(i, {})
        kind, _ = infer_kind(new, None)
        if r.get("volume_carved_ml") is not None:
            it["mass_volume_ml"] = float(carved_mass_volume(float(r["volume_carved_ml"]), kind))
        it["name"], it["name_source"], it["kind"] = new, "A1", kind
        it.pop("lookup_name", None)
        M._price(it)
    res["totals"], tw = M._totals(res["items"])
    res["nutrition_summary"] = M._nutrition_summary(res["items"])
    res["status"] = M._status(res["items"], "ok" if res["items"] else "failed")


def n8b_name_list(root: Path, cap: str, scene: str) -> tuple[list[str], dict[str, int]]:
    """NAM8: the name set of the shipped 8B namer (foodscan.naming.name_scan, the SAM prompts the shipped chain uses: segment.prompt_names) with count 1 for every name: the namer returns
    a SET of items, it gives no multiplicities (docs/CONFIRM_PREREG.md 2.1: 'the A5 name set and counts replaced by those of the shipped 8B namer')."""
    from foodscan.segment import prompt_names
    f = root / "names8b" / cap / f"{scene}.json"
    names = prompt_names(json.loads(f.read_text()).get("names", []), 12, False) if f.exists() else []
    return names, {n: 1 for n in names}


def run_frozen(arm: str, cap: str, sset: str, sd: Path, root: Path, poses: str, oracle: bool = False, n8b: bool = False) -> dict:
    """SEG / FROZEN1 (and NAM8, the ORN_* diagnostics): P8 filter on the dump, the shipped main path on the filtered dump with the name list as SAM prompts, A1 assignment of the names to the
    kept instances, re-pricing with the assigned names.  The name list and its counts come from A5 (one name per pass-A instance), from the shipped 8B namer (NAM8) or from GT (ORN_*, DIAGNOSTIC)."""
    from eval import frozen_a1 as A1
    t = time.time()
    if oracle:
        names, counts = oracle_name_list(sd)
        per, src = {}, "oracle (GT) names and counts: DIAGNOSTIC"
    elif n8b:
        names, counts = n8b_name_list(root, cap, sd.name)
        per, src = {}, "shipped Qwen3-VL-8B name_scan (set, count 1 each)"
    else:
        names, counts, per = a5_name_list(root, cap, sd.name)
        src = "A5: MiniCPM-V 4.6 + SigLIP 2 top-10 over the pass-A instances"
    work = root / "work" / "run" / arm / sd.name
    cl, out = work / "scan", work / "out"
    if not names:
        res = {"schema_version": 1, "scan": sd.name, "status": "naming_failed", "items": [], "totals": {}, "warnings": ["no A5 names"], "arm": arm, "cap": cap, "set": sset, "scene": sd.name,
               "chain": "frozen", "names_source": src}
        _save_run(root, arm, sset, sd, res, None)
        return res
    dump_p8 = work / "dump_p8.npz"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    build_p8_dump(root / "dump" / cap / f"{sd.name}.npz", root / "dumpb" / cap / f"{sd.name}.npz", dump_p8, names, counts)
    res, raw = _run_main(sd, cl, out, poses, _names_fn([{"name": n} for n in names]), dump_p8)
    info: dict = {}
    assign: dict = {}
    if res.get("items") and (cl / "lift.npz").exists():
        # an exception in A1 is a PIPELINE FAILURE of the cell (docs/CONFIRM_PREREG.md 8.4: error row -> crash row), never a silent fall-back to the SAM co-vote names
        assign, info = A1.assign_names(sd, dump_p8, raw.get("items", res["items"]), cl / "lift.npz", names, [counts[n] for n in names], root / "cache" / cap / f"{sd.name}.npz")
    if assign:
        _reprice(res, raw, assign)
    res.update(arm=arm, cap=cap, set=sset, scene=sd.name, scene_dir=str(sd), chain="frozen", names_source=src, name_list=names, name_counts=counts, a5_instance_names=per, p8=dict(C.P8_CFG),
               a1={k: v for k, v in info.items()}, a1_assign={str(k): v for k, v in assign.items()}, seconds=round(time.time() - t, 1))
    inst_p = out / "masks" / "instances.json"
    _save_run(root, arm, sset, sd, res, cl / "lift.npz", {"instances": np.array(inst_p.read_text() if inst_p.exists() else "{}")})
    keep_masks(root, arm, sset, sd, out / "masks")
    shutil.rmtree(work, ignore_errors=True)
    return res


def run_gt(arm: str, cap: str, sset: str, sd: Path, root: Path, poses: str) -> dict:
    """GTM_*: ground-truth instance masks + ground-truth names through the shipped main path (kcal_e2e_run's `gtmasks` arm; learned OFF): the volume / kcal ceiling of the segmentation."""
    from foodscan import main as M
    from eval.errbudget_synth_runmeal import setup
    cl, out = root / "work" / "run" / arm / sd.name, root / "work" / "run_out" / arm / sd.name
    shutil.rmtree(cl, ignore_errors=True)
    shutil.rmtree(out, ignore_errors=True)
    t = time.time()
    setup(sd, cl)
    names = sorted({v["name"] for k, v in json.loads((sd / "gt/masks/instances.json").read_text()).items() if int(k) < 252})
    with patched_shipped(None, None) as cap_:
        res = M.run(cl, out, names=names, masks_dir=cl / "masks", poses=poses, plated_stack=True)
    raw = cap_.get("raw") or {}
    res = json.loads(json.dumps(res, default=str))
    _items_pipeline_volume(res.get("items", []))
    res.update(support=raw.get("support"), dropped_items=raw.get("dropped_items"), prompt_names=raw.get("prompt_names"), arm=arm, cap=cap, set=sset, scene=sd.name, scene_dir=str(sd),
               chain="gt", names_source="GT masks + GT names: DIAGNOSTIC", seconds=round(time.time() - t, 1))
    _save_run(root, arm, sset, sd, res, cl / "lift.npz")
    for d in (cl, out):
        shutil.rmtree(d, ignore_errors=True)
    return res


def run_stored(arm: str, cap: str, sset: str, sd: Path, root: Path, poses: str, masks_from: Path) -> dict:
    """STM_R (gate g1): the stored SAM 3 masks of a real scan with oracle names, `run_meal` defaults (merge by name, volume auto, no nutrition), all frames: the call of
    eval.realcheck_run.run_job for n = all, learned correction OFF (docs/REAL_CHECK.md table T2)."""
    from eval import realcheck_run as RC
    from foodscan.run_meal import run
    work = root / "work" / "run" / arm / sd.name
    msrc = Path(masks_from) / sd.name
    msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
    N = sum(1 for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip())
    t = time.time()
    RC.make_work(sd, msrc, work, list(range(N)))
    res = run(work, masks_dir=work / "masks", nutrition=False, poses=poses, merge="name", volume="auto")
    res = json.loads(json.dumps(res, default=str))
    _items_pipeline_volume(res.get("items", []))
    res.update(arm=arm, cap=cap, set=sset, scene=sd.name, scene_dir=str(sd), chain="stored", names_source="oracle names + stored SAM 3 masks: DIAGNOSTIC (gate g1)", seconds=round(time.time() - t, 1))
    _save_run(root, arm, sset, sd, res, work / "lift.npz")
    shutil.rmtree(work, ignore_errors=True)
    return res


def run_arm(arm: str, cap: str, sset: str, sd: Path, root: Path, poses: str, masks_from: Path | None = None) -> dict:
    chain = C.ARM_SPEC[arm][1] if arm in C.ARM_SPEC else "frozen"
    if chain == "shipped":
        return run_shipped(arm, cap, sset, sd, root, poses)
    if chain == "gt":
        return run_gt(arm, cap, sset, sd, root, poses)
    if chain == "stored":
        return run_stored(arm, cap, sset, sd, root, poses, masks_from)
    return run_frozen(arm, cap, sset, sd, root, poses, oracle=(chain == "oracle_names"), n8b=(chain == "frozen_n8b"))


def _cell_done(f: Path, retry_errors: bool) -> bool:
    """A run file is DONE when it parses (an unreadable / empty file is not done) and, unless retry_errors, whatever it holds: an error row is a PIPELINE FAILURE of the cell and stays
    (docs/CONFIRM_PREREG.md 8.4: only an infrastructure failure, logged beforehand, is a ground for a re-run, and that is `--retry-errors`)."""
    if not f.exists():
        return False
    try:
        j = json.loads(f.read_text())
    except ValueError:
        return False
    return not (retry_errors and "error" in j)


def stage_run(root: Path, arms: list[str], cap_override: str | None, poses: str, shard: int, nshards: int, force: bool = False, masks_from: Path | None = None, retry_errors: bool = False) -> dict:
    jobs = []
    for arm in arms:
        cap = cap_override or C.ARM_SPEC[arm][0]
        for c, sset, sd in read_units(root, [cap]):
            jobs.append((arm, c, sset, sd))
    n = {"cells": 0, "done_before": 0, "ok": 0, "error": 0}
    for arm, cap, sset, sd in jobs[shard::nshards]:
        f = root / "runs" / arm / sset / f"{sd.name}.json"
        n["cells"] += 1
        if not force and _cell_done(f, retry_errors):
            n["done_before"] += 1
            continue
        try:
            with C.scene_limit(C.SCENE_LIMIT_S["cpu"]):
                res = run_arm(arm, cap, sset, sd, root, poses, masks_from)
            n["ok"] += 1
            # monitoring rule (docs/CONFIRM_PREREG.md 8.2 item 3): status, wall time, number of kept items and of names only: no volume, mass or kcal goes into a log
            print("run", arm, cap, sd.name, res.get("status"), f"{res.get('seconds')}s", "items", len(res.get("items", [])), "names", len(res.get("name_list") or res.get("prompt_names") or []), flush=True)
        except Exception as e:                                                                  # noqa: BLE001
            n["error"] += 1
            res = {"scene": sd.name, "set": sset, "arm": arm, "cap": cap, "error": repr(e), "tb": traceback.format_exc()[-2000:]}
            _atomic_json(f, res)
            print("ERROR run", arm, cap, sd.name, repr(e), flush=True)
    print("stage run:", arms, f"shard {shard}/{nshards}", n, flush=True)
    return n


# ------------------------------------------------------------------------------------------------------------------------------ price (kcal fallback)
SERVER_FAILURE = ("LLM call failed", "LLM endpoint unreachable", "no LLM endpoint", "empty LLM answer")


def stage_price(root: Path, arms: list[str], cap_override: str | None) -> list:
    """Items the local nutrition table could not price carry the flagged generic median until the LLM ingredient breakdown (foodscan.kcal_fallback, the shipped fallback) is asked; this stage
    asks it (needs OPENAI_BASE_URL = a vLLM Qwen3-VL-8B server and KCAL_FALLBACK_CACHE) and re-prices those items.  Idempotent (a priced item has provenance llm_ingredients).
    Quiet-failure guard (audit): kcal_fallback switches itself off for the rest of the process after ONE failed call (`_DOWN`), which would price every later name with the generic median in the
    arms processed afterwards; the flag is cleared before every name, and every item whose answer failed because of the SERVER (call failed / unreachable / empty) is listed and makes the stage exit 3
    (the run files are written; a re-run of this stage after the cause is fixed prices exactly those items)."""
    from foodscan import kcal_fallback, main as M, matching
    matching.set_level(M.SETTINGS["matching"])
    failed: list = []
    for arm in arms:
        cap = cap_override or C.ARM_SPEC[arm][0]
        for _, sset, sd in read_units(root, [cap]):
            f = root / "runs" / arm / sset / f"{sd.name}.json"
            if not f.exists():
                continue
            res = json.loads(f.read_text())
            n = 0
            for it in res.get("items", []):
                prov = (it.get("nutrition_provenance") or {}).get("kind")
                if prov in ("generic", "none") and it.get("mass_g") is not None and it.get("name") != "food":
                    kcal_fallback._DOWN[0] = False
                    per100, p, warn = kcal_fallback.price_per100(it.get("lookup_name") or it["name"])
                    if per100 is not None and p.get("kind") == "llm_ingredients":
                        M._set_fallback_nutrition(it, per100, p, warn)
                        n += 1
                    elif str(p.get("fallback_reason") or "").startswith(SERVER_FAILURE):
                        failed.append((arm, sd.name, it["name"], str(p.get("fallback_reason"))))
            if n:
                res["totals"], _ = M._totals(res["items"])
                res["nutrition_summary"] = M._nutrition_summary(res["items"])
                res["status"] = M._status(res["items"], "ok")
                _atomic_json(f, res)
            print("price", arm, sd.name, n, "items repriced by the LLM fallback", flush=True)
    print("stage price:", len(failed), "items whose fallback call failed because of the server", sorted({x[3] for x in failed}), flush=True)
    return failed


def show(root: Path, arm: str, scene: str | None = None) -> str:
    """Per-item table (name, volume mL, mass g, kcal) of the result JSONs of one arm: the answer of the single entry point."""
    out = []
    for f in sorted((Path(root) / "runs" / arm).rglob("*.json")):
        if f.name.endswith(".lift.json") or (scene and f.stem != scene):
            continue
        j = json.loads(f.read_text())
        out.append(f"{arm} {f.stem}: status {j.get('status', j.get('error'))}  kcal total {((j.get('totals') or {}).get('kcal') or 0):.1f}")
        for it in j.get("items", []):
            vol = it.get("volume_pipeline_ml", it.get("volume_ml"))
            out.append(f"  item {it['id']:>3}  {str(it['name']):<28} volume {vol:8.1f} mL  mass {(it.get('mass_g') or 0):8.1f} g  kcal {(it.get('kcal') or 0):7.1f}  ({it.get('kind')}, {(it.get('nutrition_provenance') or {}).get('kind')})")
    return "\n".join(out)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["prep", "lift-a", "bundle", "run", "price", "show"])
    ap.add_argument("--arm", default="FROZEN1", help="show: the arm to print")
    ap.add_argument("--scene", default=None, help="show: one scene")
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--caps", default="T0,T2")
    ap.add_argument("--arms", default=",".join(C.ARMS))
    ap.add_argument("--cap", default=None, help="run / price: use this capture tag for every arm (real scans: R)")
    ap.add_argument("--poses", default="arkit")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--retry-errors", action="store_true", help="run: also redo cells whose run file is an error row (an INFRASTRUCTURE re-run, logged beforehand, docs/CONFIRM_PREREG.md 8.4)")
    ap.add_argument("--masks-from", type=Path, default=None, help="run, arm STM_R: root of the stored SAM 3 masks of the real scans ($P/geom_real/masks)")
    a = ap.parse_args(argv)
    caps = a.caps.split(",")
    if a.stage == "show":
        print(show(a.root, a.arm, a.scene))
        return
    if a.stage == "prep":
        stage_prep(a.root, caps, a.poses, a.shard, a.nshards)
    elif a.stage == "lift-a":
        stage_lift_a(a.root, caps, a.poses, a.shard, a.nshards)
    elif a.stage == "bundle":
        stage_bundle(a.root, caps, a.shard, a.nshards)
    elif a.stage == "run":
        stage_run(a.root, a.arms.split(","), a.cap, a.poses, a.shard, a.nshards, a.force, a.masks_from, a.retry_errors)
    else:
        if stage_price(a.root, a.arms.split(","), a.cap):
            raise SystemExit(3)


if __name__ == "__main__":
    main()
