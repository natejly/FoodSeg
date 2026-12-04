"""Re-render an ALREADY SETTLED stock scene with another camera path (synth.batch --lowring ARM --from-settled ROOT; docs/LOW_RING.md).

Why: the arms of the low-ring study must differ from the stock scan only through the camera.  Re-running the generator end to end would also re-run the soft-body physics (MPM, GPU
floating point) and could settle the food a little differently.  So batch.run_scene replays the (cheap, physics-free) sampler of the stock scene id to draw the arm's camera with the
real generator code, and this module then takes the settled stock spec (ROOT/specs/<sid>/spec.json), swaps in the camera block (+ spec["lowring"] / spec["recipe"] of the arm), checks that
everything else the sampler produced equals the settled spec, and runs the same render + finalize tail as batch.run_scene.  Not fingerprinted (pipeline/synth).

Checks (any failure raises; the batch logs it under ROOT/failed): container, distractors, table, mat, rig, lighting, look, style, world_to_arkit, intrinsics, dof and the item list
(id, name, asset id, scale) of the replay equal the settled spec; the replay's container.npz equals the stock one; with no low ring and no recipe flag (arm T0) the replayed camera
equals the stock camera bit for bit; with a low ring in "add" mode the first n_stock poses equal the stock poses, in "swap" mode the poses outside the replaced slots do (arms with the
recipe-v2 orbit, T4 / T5, have a different orbit by design and are not compared).
"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import numpy as np


def _load(root, sid) -> tuple[dict, dict]:
    root = Path(root)
    spec = json.loads((root / "specs" / sid / "spec.json").read_text())
    gt = json.loads((root / "scans" / sid / "gt.json").read_text())
    return spec, gt


def stock_attempt(root, sid: str) -> int:
    """Sampler attempt of the stock scan (rng stream [seed, i, attempt]; 0 for the first)."""
    gt = json.loads((Path(root) / "scans" / sid / "gt.json").read_text())
    return int((((gt.get("provenance") or {}).get("mesh_only") or {}).get("attempt")) or 0)


def _same(a, b) -> bool:
    f = lambda o: json.dumps(o, sort_keys=True, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))     # noqa: E731
    return f(a) == f(b)


def check_same_scene(replay: dict, settled: dict, replay_dir: Path, settled_dir: Path) -> dict:
    """Raise unless the replayed (pre-physics) spec and the settled spec describe the same scene apart from the camera path.  Returns a small record for the provenance."""
    bad = [k for k in ("container", "distractors", "table", "mat", "rig", "lighting", "look", "style", "preset", "world_to_arkit") if not _same(replay.get(k), settled.get(k))]
    for k in ("K", "width", "height", "res_scale", "dof"):
        if not _same(replay["camera"].get(k), settled["camera"].get(k)):
            bad.append(f"camera.{k}")
    ri = [(it["id"], it["name"], it.get("asset_id"), it.get("scale")) for it in replay["items"]]
    si = [(it["id"], it["name"], it.get("asset_id"), it.get("scale")) for it in settled["items"]]
    if ri != si:
        bad.append("items")
    for f in sorted(p.name for p in settled_dir.glob("*.npz")):
        if not (replay_dir / f).exists():
            bad.append(f"missing {f}")
            continue
        za, zb = np.load(replay_dir / f), np.load(settled_dir / f)
        if sorted(za.files) != sorted(zb.files) or any(not np.array_equal(za[k], zb[k]) for k in za.files):
            bad.append(f"mesh {f}")
    if bad:
        raise RuntimeError("lowring replay does not reproduce the settled scene: " + ", ".join(bad))
    return {"n_items": len(si), "checked": ["container", "distractors", "table", "mat", "rig", "lighting", "look", "style", "world_to_arkit", "K", "dof", "items", "meshes"]}


def compose(settled: dict, replay: dict) -> tuple[dict, dict]:
    """The settled spec with the replay's camera path (c2w, timestamps) and its lowring / recipe records.  -> (spec, check record)."""
    out = json.loads(json.dumps(settled))
    out["camera"]["c2w"] = replay["camera"]["c2w"]
    out["camera"]["timestamps"] = replay["camera"]["timestamps"]
    for k in ("lowring", "recipe"):
        if k in replay:
            out[k] = replay[k]
        else:
            out.pop(k, None)
    s_c2w, r_c2w = np.array(settled["camera"]["c2w"], float), np.array(replay["camera"]["c2w"], float)
    lr = replay.get("lowring")
    rec: dict = {}
    # A settled scene that was itself generated with a recipe (the nightgen2 recipe-v2 scenes, replayed with the same `--recipe`) has the SAME orbit: the shared-frame checks below apply to it
    # (T0: bit for bit; add / swap: the stock poses).  Only an arm whose recipe differs from the settled scene's (T4 / T5 on a v1 scene) skips them.
    if "recipe" in replay and not _same(replay["recipe"], settled.get("recipe")):        # T4 / T5: the recipe-v2 orbit replaces the stock one, nothing to compare with
        rec["recipe"] = replay["recipe"]
    elif lr is not None and lr["mode"] == "hemi":      # complete-coverage arms (T6 / T6x): a new path, nothing shared with the stock camera
        rec["hemi"] = True
    elif lr is None:
        if r_c2w.shape != s_c2w.shape or not np.array_equal(r_c2w, s_c2w):
            raise RuntimeError("lowring T0: the replayed camera is not the stock camera (the sampler replay diverged)")
        rec["camera_replay_equals_stock"] = True
    elif lr is not None and lr["mode"] == "add":
        n = lr["n_stock"]
        if r_c2w.shape[0] < n or not np.array_equal(r_c2w[:n], s_c2w[:n]):
            raise RuntimeError("lowring add: the first stock poses differ from the stock camera (the sampler replay diverged)")
        rec["stock_frames_equal"] = True
    elif lr is not None and lr["mode"] == "swap":
        rep = set(lr["replaced_slots"])
        keep = [i for i in range(len(s_c2w)) if i not in rep]
        if r_c2w.shape != s_c2w.shape or not np.array_equal(r_c2w[keep], s_c2w[keep]):
            raise RuntimeError("lowring swap: the kept poses differ from the stock camera (the sampler replay diverged)")
        rec["stock_frames_equal"] = True
    if "recipe" in replay and "recipe" not in rec:
        rec["recipe_equals_settled"] = True
    return out, rec


def run_from_settled(i, sid, args, replay, bproc, sdir, rdir, odir, out_log, t0) -> dict:
    """The render + finalize tail of batch.run_scene for the composed spec (mirrors it; keep in step)."""
    from .batch import _run
    from .finalize import finalize
    from .mesh_place import REST_META_KEYS
    root = Path(args.from_settled)
    settled, sgt = _load(root, sid)
    chk = check_same_scene(replay, settled, sdir, root / "specs" / sid)
    spec, cam_rec = compose(settled, replay)
    (sdir / "spec.json").write_text(json.dumps(spec, indent=1, default=lambda o: o.tolist()))
    if getattr(args, "settle_only", False):          # dry run (--settle-only): the composed spec (arm camera + checks), nothing rendered
        return {}
    shutil.rmtree(rdir, ignore_errors=True)
    shutil.rmtree(odir.with_name(odir.name + ".tmp"), ignore_errors=True)
    cmd = [str(bproc), "run", "--custom-blender-path", args.blender, str(Path(__file__).with_name("render.py")),
           str(sdir / "spec.json"), str(rdir), "--spp", str(args.spp)] + (["--amodal", "--amodal-every", str(args.amodal_every)] if args.amodal or (args.amodal is None and args.preset == "hard") else [])
    ok = lambda r: r.returncode == 0 and (rdir / "render_meta.json").exists()    # noqa: E731
    import subprocess
    try:
        r = _run(cmd, args.render_timeout, out_log)
        if not ok(r):
            raise RuntimeError(f"render exit {r.returncode}")
    except (RuntimeError, subprocess.TimeoutExpired):
        print(f"{sid}: GPU render failed, retrying on CPU", flush=True)
        shutil.rmtree(rdir, ignore_errors=True)
        r = _run(cmd + ["--cpu"], args.render_timeout, out_log)
        if not ok(r):
            raise RuntimeError(f"render failed (exit {r.returncode}) on GPU and CPU")
    sprov = sgt.get("provenance") or {}
    prov = {"seed": args.seed, "scene_index": i, "views": args.views, "res_scale": args.res_scale, "spp": args.spp, "physics": "reused_settled",
            "preset_args": sprov.get("preset_args") or {"preset": args.preset}, "lowring": {"arm": args.lowring or "T0", "from_settled": str(root), "stock_attempt": stock_attempt(root, sid),
                                                                                           **chk, **cam_rec, "n_frames": len(spec["camera"]["c2w"]),
                                                                                           "spec": {k: v for k, v in (spec.get("lowring") or {}).items() if k not in ("frames", "clutter")}}}
    if args.noise_profile != "legacy":
        prov["noise_profile"] = args.noise_profile
    if sprov.get("mesh_only"):
        prov["mesh_only"] = sprov["mesh_only"]
    rest = (spec.get("physics") or {}).get("rest")
    if rest:
        prov.update({k: rest[k] for k in REST_META_KEYS if k in rest})
    gt = finalize(sdir, rdir, odir, seed=args.seed, keep_hr=args.keep_hr, provenance=prov, noise_profile=args.noise_profile)
    gt["_wall_s"] = time.time() - t0
    if (odir / "meta.json").exists() and rest:
        meta = json.loads((odir / "meta.json").read_text())
        meta.update({k: v for k, v in prov.items() if k.startswith("settle_")})
        meta["settle_per_body"] = rest.get("per_body")
        (odir / "meta.json").write_text(json.dumps(meta, indent=2))
    return gt
