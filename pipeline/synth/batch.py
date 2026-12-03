"""Sample, render and finalize scenes end to end (one Blender process per scene).

    python -m synth.batch --assets ../data/synth/assets.jsonl --root ../data/synth/v0 \
        --n 50 [--start 0] [--res-scale 0.5] [--spp 64] [--blender ~/blender/blender-4.2.1-linux-x64] \
        [--preset hard]

Layout under ROOT: specs/<sid>/ (spec + meshes), raw/<sid>/ (npz, deleted unless
--keep-raw), scans/<sid>/ (FoodScan format + gt). Scenes whose scans/<sid>/gt.json
exists are skipped (scans are written to <sid>.tmp and renamed, gt.json last, so a crash never leaves a
half scan under the final name), so a Slurm array can rerun the same command after a crash
with --start set per task (or --shard i/n). A scene that raises or times out is logged to
ROOT/failed/<sid>.log (traceback + subprocess output) and the batch continues; ROOT/batch_report.json
lists done / skipped / failed scenes at the end.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import traceback
from pathlib import Path

import numpy as np

from .assets import load_index
from . import assets_open
from .collision import ensure as ensure_collision
from .fetch_assets import HDRIS, SURFACES
from .mesh_place import REST_META_KEYS
from .finalize import finalize
from .spec import sample_scene
from .spec_hard import sample_scene_hard

RENDER = Path(__file__).with_name("render.py")
SURFACE_IDS = {i for ids in SURFACES.values() for i in ids}     # the curated list (some fetched sets were dropped)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", required=True)
    ap.add_argument("--root", required=True)
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--views", type=int, default=24)
    ap.add_argument("--res-scale", type=float, default=1.0)
    ap.add_argument("--spp", type=int, default=128)
    ap.add_argument("--blender", default=str(Path.home() / "blender" / "blender-4.2.1-linux-x64"))
    ap.add_argument("--hdri-dir", default=None, help="default (hard): <online>/polyhaven_hdri")
    ap.add_argument("--n5k-dir", default=None, help="Nutrition5k (meal compositions); default <online>/../Nutrition5k")
    ap.add_argument("--online-dir", default=None,
                    help="synth.fetch_assets output (HDRIs, tabletop textures); default <assets>/../../datasets/online")
    ap.add_argument("--keep-raw", action="store_true")
    ap.add_argument("--settle-only", action="store_true", help="write specs and run MPM only, no render")
    ap.add_argument("--keep-hr", action="store_true")
    ap.add_argument("--amodal", action=argparse.BooleanOptionalAction, default=None,
                    help="per-item amodal masks (gt/amodal; one extra 1-spp pass per item); default on for --preset hard")
    ap.add_argument("--amodal-every", type=int, default=3, help="amodal masks for every Nth view only (underside visibility still uses all frames' depth)")
    ap.add_argument("--max-repeat", type=int, default=2, help="hard preset: max copies of one mesh in a scene")
    ap.add_argument("--bowl-frac", type=float, default=0.3, help="hard preset: share of dishes that are bowls (when the meal is open)")
    ap.add_argument("--preset", choices=["v0", "hard"], default="v0", help="hard: see synth/spec_hard.py")
    ap.add_argument("--collision-cache", default=None, help="CoACD parts cache (default: <assets dir>/collision)")
    ap.add_argument("--hull-only", action="store_true", help="single convex hull per scan (old physics)")
    ap.add_argument("--physics", choices=["mpm", "bullet"], default="mpm",
                    help="hard preset: mpm settles soft food and dropped scans together, rigid-only scenes too "
                         "(synth.mpm); bullet: Blender rigid bodies only (fallback, time-limited)")
    ap.add_argument("--mpm-time", type=float, default=1.0)
    ap.add_argument("--max-attempts", type=int, default=3,
                    help="hard preset: resample a scene (new rng stream) when its finalized gt fails the cheap QC "
                         "flags (item off the dish, item seen in < 3 frames, volume mismatch); 1 = never")
    ap.add_argument("--split", choices=["train", "val", "test", "novel"], default=None,
                    help="draw food meshes only from this split's pool in --splits-json (object-disjoint scenes)")
    ap.add_argument("--splits-json", default=None, help="splits.json from manifest --write-splits (required with --split)")
    ap.add_argument("--shard", default=None, metavar="I/N", help="process only scenes with index %% N == I")
    ap.add_argument("--noise-profile", choices=["legacy", "iphone_v1", "iphone_v2", "lidar_v3", "lidar_v3b"], default="legacy",
                    help="LiDAR noise model (synth.lidar): legacy = the original 2 mm-white model (reproduces old sets); iphone_v1 = fitted on real iPad scans; iphone_v2 = v1 with edge bleed, confidence-0 share and per-frame tilt closer to real")
    ap.add_argument("--v5-foods", action="store_true",
                    help="draw procedural foods / toppings / greens / meal templates only from synth.foods_v5 (never used in the 820 training scenes); no Nutrition5k dishes")
    ap.add_argument("--mesh-only", action="store_true",
                    help="hard preset: scenes of scanned mesh assets only (2-4 distinct items, one copy each; no procedural foods, "
                         "heaps, toppings, greens, piles, meal templates); see spec_hard.enable_mesh_only")
    ap.add_argument("--mesh-dish", choices=["plate", "bowl", "alternate"], default="alternate",
                    help="--mesh-only: dish kind (alternate: plate for an even scene index, bowl for an odd one)")
    ap.add_argument("--mesh-items", type=int, nargs=2, default=(2, 4), metavar=("LO", "HI"), help="--mesh-only: kinds of food per scene (small scans come as 2-5 copies)")
    ap.add_argument("--mesh-scale", type=float, nargs=2, default=(0.95, 1.05), metavar=("LO", "HI"),
                    help="--mesh-only: serving scale range (default: real size +-5 %%)")
    ap.add_argument("--mesh-margin-mm", type=float, default=7.0, help="--mesh-only: clearance kept between footprints")
    ap.add_argument("--mesh-layout", choices=("sparse", "crowded"), default="sparse",
                    help="--mesh-only: sparse (clearance --mesh-margin-mm, default) or crowded (neighbours in contact, cluster grown from the dish centre)")
    ap.add_argument("--mesh-gap-mm", type=float, nargs=2, default=(0.3, 2.0), metavar=("LO", "HI"),
                    help="--mesh-only --mesh-layout crowded: footprint gap between neighbours (LO >= 0.3 keeps hulls from intersecting)")
    ap.add_argument("--mesh-plan", default=None, metavar="PATH",
                    help='--mesh-only: json {"scenes": {scene_id: {"dish": "plate|bowl", "items": [{"id": asset id}]}}}; planned scenes serve exactly those scans')
    ap.add_argument("--asset-rejects", default=None, metavar="PATH",
                    help='--mesh-only: json {"rejects": [{"id": "...", "reason": "..."}]}; those assets (index id, or name) are never served')
    ap.add_argument("--recipe", default=None, metavar="R",
                    help="synth.simv2 realism recipe: none (default; env SYNTH_RECIPE is the fallback), v2, or a flag subset such as v2:fx,traj,rot (docs/SIM_V2.md); recorded in spec['recipe'] and gt.provenance")
    ap.add_argument("--plating", default=None, metavar="SPEC",
                    help="--mesh-only: untidy plating (synth.plating, docs/PLATING.md): none (default), natural (all modes), or a subset such as "
                         "orient,contact,lean,stack,pile,rim / natural:-rim; a suffix @0.5 plates that share of the scenes. The tidy layout is sampled as usual (same random draws), then the items are "
                         "re-plated with rigid-body contact by pybullet and synth.mpm is skipped for the scene")
    ap.add_argument("--attempt0", type=int, default=0, metavar="K",
                    help="first placement attempt (default 0): a plated arm of a matched pair starts at the attempt its tidy twin ended on, so both share dish, cameras and sensor draws (docs/PLATING.md)")
    ap.add_argument("--mesh-real-dish-p", type=float, default=0.0, metavar="P",
                    help="--mesh-only: share of scenes served on a scanned dish from --dish-pool (default 0 = procedural dishes only)")
    ap.add_argument("--lowring", default=None, metavar="ARM",
                    help="synth.lowring (docs/LOW_RING.md): opt-in camera arm T0..T5 (T1 swap / T2 add at 20 deg, T3 add at 30 deg, T4 recipe-v2 orbit, T5 T4 + low ring) or swap:EL / add:EL; "
                         "the scene is the same, only the camera path changes (side-stream draws); env SYNTH_LOWRING is the fallback")
    ap.add_argument("--from-settled", default=None, metavar="ROOT",
                    help="with --lowring: re-render the ALREADY SETTLED scene of ROOT/specs/<sid>/spec.json (stock generator root, scans/<sid>/gt.json gives its attempt) with the camera path of the arm: "
                         "the sampler is replayed (cheap, no physics) only to draw the camera, the settled items / lighting / clutter are the stock ones (checked), the physics is not re-run")
    assets_open.add_cli_args(ap)             # opt-in open-asset pools (default off), docs/OPEN_ASSETS.md
    ap.add_argument("--render-timeout", type=float, default=1800.0, help="seconds per Blender subprocess")
    args = ap.parse_args()
    from . import simv2
    from . import lowring
    if args.lowring is not None and args.recipe is None and lowring.arm_recipe(args.lowring):
        args.recipe = lowring.arm_recipe(args.lowring)         # T4 / T5 carry the recipe-v2 orbit flag
    simv2.configure(args.recipe)
    lowring.configure(args.lowring)
    if args.v5_foods:
        from . import foods_v5
        foods_v5.enable()

    if args.mesh_only:
        if args.preset != "hard":
            ap.error("--mesh-only needs --preset hard")
        from . import spec_hard
        from .mesh_place import load_rejects
        spec_hard.enable_mesh_only(args.mesh_dish, tuple(args.mesh_items), tuple(args.mesh_scale),
                                   rejects=load_rejects(args.asset_rejects), margin_m=args.mesh_margin_mm * 1e-3,
                                   layout=args.mesh_layout, gap_m=tuple(g * 1e-3 for g in args.mesh_gap_mm),
                                   plan=(json.load(open(args.mesh_plan))["scenes"] if args.mesh_plan else None),
                                   real_dish_p=args.mesh_real_dish_p)

    root = Path(args.root)
    assets = load_index(args.assets)
    if args.split:
        from .manifest import split_pool
        assets = split_pool(assets, json.loads(Path(args.splits_json).read_text()), args.split)
    cache = Path(args.collision_cache) if args.collision_cache else Path(args.assets).parent / "collision"
    online = Path(args.online_dir) if args.online_dir else Path(args.assets).resolve().parent.parent / "datasets" / "online"
    hdri_dir = Path(args.hdri_dir) if args.hdri_dir else (online / "polyhaven_hdri" if args.preset == "hard" else None)
    hdris = sorted(str(p.resolve()) for p in hdri_dir.rglob("*.hdr")
                   if args.hdri_dir or p.parent.name in HDRIS) if hdri_dir and hdri_dir.exists() else None   # curated rooms
    surfaces = []                                  # PBR tabletops (hard preset)
    if (online / "sources.jsonl").exists():
        for line in (online / "sources.jsonl").read_text().splitlines():
            r = json.loads(line)
            d = online / r["source"] / r["id"]
            if r.get("role") == "surface" and r["id"] in SURFACE_IDS and (d / "diffuse.jpg").exists():
                dims = r.get("dimensions_mm") or [1000, 1000]
                surfaces.append({"dir": str(d.resolve()), "kind": r["kind"], "tile_m": max(dims[:2]) / 1000.0})
    assets, hdris, surfaces = assets_open.apply_cli(args, assets, hdris, surfaces)   # no-op without a pool flag
    n5k = None                                     # real dish compositions for synth.meals
    n5k_dir = Path(args.n5k_dir) if args.n5k_dir else online.parent / "Nutrition5k"
    if args.preset == "hard" and (n5k_dir / "metadata").exists():
        from .composition import load_dishes, norm, resolve
        cats = {norm(a["category"]) for a in assets if a.get("role", "food") == "food"
                and a.get("volume_ok", a["watertight"]) and not a.get("container_shaped")}
        n5k = {"dishes": load_dishes(n5k_dir), "mapping": resolve(cats)}
    print(f"{len(hdris or [])} HDRIs, {len(surfaces)} tabletop textures, "
          f"{len(n5k['dishes']) if n5k else 0} Nutrition5k dishes", flush=True)
    bproc = Path(sys.executable).with_name("blenderproc")
    shard_i, shard_n = (int(x) for x in args.shard.split("/")) if args.shard else (0, 1)
    report = {"args": vars(args), "done": [], "skipped": [], "failed": {}}
    for i in range(args.start, args.start + args.n):
        sid = f"s{i:06d}"
        if i % shard_n != shard_i:
            continue
        sdir, rdir, odir = root / "specs" / sid, root / "raw" / sid, root / "scans" / sid
        if (odir / "gt.json").exists():
            report["skipped"].append(sid)
            continue
        out_log: list[str] = []         # subprocess stdout/stderr for the failure log
        try:
            for attempt in range(getattr(args, "attempt0", 0), max(1, args.max_attempts)):
                try:
                    gt = run_scene(i, sid, args, assets, cache, hdris, surfaces, n5k, bproc, sdir, rdir, odir,
                                   out_log, attempt=attempt)
                    bad = [] if args.settle_only else gt_qc_problems(gt)
                except Resample as e:           # settled spec already fails: resample before any rendering
                    gt, bad = None, e.problems
                if not bad or attempt + 1 >= args.max_attempts:
                    break
                print(f"{sid}: attempt {attempt + 1} fails QC ({', '.join(bad)}); resampling", flush=True)
                if args.mesh_only:              # bounded, logged re-placement of --mesh-only scenes
                    with open(root / "mesh_only_retries.jsonl", "a") as f_:
                        f_.write(json.dumps({"scene": sid, "attempt": attempt + 1, "max_attempts": args.max_attempts, "problems": bad}) + "\n")
                shutil.rmtree(odir, ignore_errors=True)
                shutil.rmtree(rdir, ignore_errors=True)
                shutil.rmtree(sdir, ignore_errors=True)
            if args.settle_only:        # spec + MPM only, nothing rendered
                continue
            report["done"].append(sid)
        except Exception as e:  # noqa: BLE001  one bad scene must not kill the batch
            (root / "failed").mkdir(parents=True, exist_ok=True)
            (root / "failed" / f"{sid}.log").write_text(
                traceback.format_exc() + "\n--- subprocess output ---\n" + "\n".join(out_log))
            report["failed"][sid] = f"{type(e).__name__}: {e}"
            shutil.rmtree(odir.with_name(odir.name + ".tmp"), ignore_errors=True)
            print(f"{sid}: FAILED ({type(e).__name__}: {e}); log in {root / 'failed' / (sid + '.log')}", flush=True)
            continue
        finally:
            if not args.keep_raw and rdir.exists() and sid not in report["failed"]:
                shutil.rmtree(rdir, ignore_errors=True)
        off = [it["name"] for it in gt["items"] if it["off_container"]]
        print(f"{sid}: {gt['container']['kind']}, {len(gt['items'])} items, "
              f"{gt['total_volume_ml']:.0f} mL, {gt['_wall_s']:.0f}s"
              + (f"  WARNING off the dish: {off}" if off else ""), flush=True)
    name = "batch_report.json" if shard_n == 1 else f"batch_report_{shard_i}of{shard_n}.json"
    (root / name).write_text(json.dumps(report, indent=1, default=str))
    print(f"done {len(report['done'])}, skipped {len(report['skipped'])}, failed {len(report['failed'])}")


def _run_render_cmd(cmd: list[str], timeout: float, grace: float = 20.0) -> tuple[int, str, bool]:
    """Run cmd in its own process group; on timeout SIGTERM then SIGKILL the whole group so the
    Blender child of the blenderproc wrapper cannot be orphaned. Returns (returncode, output, timed_out)."""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace",
                            start_new_session=True)
    pgid = proc.pid                       # session leader: pgid == pid
    try:
        out, err = proc.communicate(timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        timed_out = True
        for sig, wait in ((signal.SIGTERM, grace), (signal.SIGKILL, None)):
            try:
                os.killpg(pgid, sig)
            except ProcessLookupError:
                pass
            try:
                out, err = proc.communicate(timeout=wait)
                break
            except subprocess.TimeoutExpired:
                continue
        else:
            out = err = ""
        try:
            os.killpg(pgid, signal.SIGKILL)   # reap any stragglers left after the leader exited
        except ProcessLookupError:
            pass
    return proc.returncode, (out or "")[-20000:] + "\n" + (err or "")[-20000:], timed_out


def _run(cmd: list[str], timeout: float, log: list[str]) -> subprocess.CompletedProcess:
    rc, output, timed_out = _run_render_cmd(cmd, timeout)
    if timed_out:
        log.append(f"TIMEOUT after {timeout:.0f}s\n{output}")
        raise subprocess.TimeoutExpired(cmd, timeout)
    log.append(output)
    return subprocess.CompletedProcess(cmd, rc)


class Resample(Exception):
    def __init__(self, problems):
        super().__init__(", ".join(problems))
        self.problems = problems


def gt_qc_problems(gt: dict) -> list[str]:
    """The manifest flags that are known right after rendering (manifest.VOLUME_TOL; seg_export-based ones are not)."""
    from .manifest import VOLUME_TOL
    its = gt["items"]
    bad = []
    if any(it["off_container"] for it in its):
        bad.append("off_container")
    if any(it["frames_visible"] < 3 for it in its):
        bad.append("barely_visible")
    if any(abs(it["scene_volume_ml"] - it["volume_ml"]) > VOLUME_TOL * it["volume_ml"] for it in its):
        bad.append("volume_mismatch")
    return bad


def run_scene(i, sid, args, assets, cache, hdris, surfaces, n5k, bproc, sdir, rdir, odir, out_log,
              attempt: int = 0) -> dict:
    t0 = time.time()
    sampler = sample_scene_hard if args.preset == "hard" else sample_scene
    extra = {"surfaces": surfaces, "n5k": n5k, "bowl_frac": args.bowl_frac, "max_repeat": args.max_repeat} if args.preset == "hard" else {}
    if getattr(args, "from_settled", None):          # lowring re-render of a settled stock scene: replay its own sampler attempt
        from .lowring_batch import stock_attempt
        attempt = stock_attempt(args.from_settled, sid)
    spec = sampler(np.random.default_rng([args.seed, i] + ([attempt] if attempt else [])), assets, sdir, sid, n_views=args.views,
                   res_scale=args.res_scale, hdris=hdris, **extra)
    if getattr(args, "from_settled", None):
        from .lowring_batch import run_from_settled
        return run_from_settled(i, sid, args, spec, bproc, sdir, rdir, odir, out_log, t0)
    if args.preset == "hard" and not args.hull_only:   # true-shape compound colliders for dropped scans
        by_id = {a["id"]: a for a in assets}
        for it in spec["items"]:
            if it["dynamic"] and it["fmt"] != "npz" and it["asset_id"] in by_id:
                it["collision"] = str(ensure_collision(by_id[it["asset_id"]], cache).resolve())
        (sdir / "spec.json").write_text(json.dumps(spec, indent=1, default=lambda o: o.tolist()))
    from . import spec_hard
    if args.mesh_only and attempt + 1 < args.max_attempts and sid in spec_hard.MESH_ONLY["plan"]:
        if (spec.get("mesh_only") or {}).get("unplaced"):          # a planned scene must hold every planned scan
            raise Resample(["plan_unplaced"])
    elif args.mesh_only and attempt + 1 < args.max_attempts:        # still no serving after the in-scene redraws: resample
        from .mesh_place import serving_ok
        if not serving_ok(spec["container"]["kind"], len({it["category"] for it in spec["items"]}), len(spec["items"])):
            raise Resample(["single_kind"])
    physics = "none"
    plat = None
    if getattr(args, "plating", None):                  # opt-in: untidy plating replaces the MPM settle of a mesh-only scene
        from . import plating as plating_mod
        plat = plating_mod.parse(args.plating)
        if plat.on and not (args.mesh_only and args.preset == "hard"):
            raise SystemExit("--plating needs --mesh-only --preset hard")
        plat = plat if plat.on and plating_mod.selected(plat, sid) else None
    if plat is not None:
        physics = "bullet_plating"
        try:
            spec = plating_mod.settle_scene(spec, sdir, plat, sid, log=lambda m: print(f"{sid} {m}", flush=True))
        except (RuntimeError, NotImplementedError) as e:
            print(f"{sid}: plating failed ({e}); resampling", flush=True)
            raise Resample(["plating_failed"])
        (sdir / "spec.json").write_text(json.dumps(spec, indent=1, default=lambda o: o.tolist()))
    elif args.preset == "hard" and args.physics == "mpm":
        physics = "mpm"
        from .mpm import settle               # taichi: only when used
        try:
            spec = settle(spec, sdir, sim_time=args.mpm_time, log=lambda m: print(f"{sid} {m}", flush=True))
        except Exception as e:                # fall back to Blender's Bullet for this scene
            print(f"{sid}: MPM failed ({type(e).__name__}: {e}), falling back to Bullet", flush=True)
            out_log.append(f"MPM failed:\n{traceback.format_exc()}")
            physics = "bullet (mpm failed)"
            spec = json.loads((sdir / "spec.json").read_text())
        (sdir / "spec.json").write_text(json.dumps(spec, indent=1, default=lambda o: o.tolist()))
    elif args.preset == "hard":
        physics = "bullet"
    if args.settle_only:                    # spec + MPM only (render elsewhere, e.g. A/B of looks)
        return {}
    if args.preset == "hard" and physics in ("mpm", "bullet_plating") and attempt + 1 < args.max_attempts:
        from .presettle import settled_problems          # off the dish / volume mismatch / unseen item, pre-render
        bad = settled_problems(spec, sdir, check_penetration=bool(args.mesh_only) and plat is None)   # plated scenes: exact-mesh check in synth.qa_plating
        if args.mesh_only and not ((spec.get("physics") or {}).get("rest") or {}).get("settle_at_rest", True):
            bad = sorted(set(bad) | {"not_at_rest"})
        if bad:
            raise Resample(bad)
    shutil.rmtree(rdir, ignore_errors=True)    # never finalize a previous attempt's frames
    shutil.rmtree(odir.with_name(odir.name + ".tmp"), ignore_errors=True)
    cmd = [str(bproc), "run", "--custom-blender-path", args.blender, str(RENDER),
           str(sdir / "spec.json"), str(rdir), "--spp", str(args.spp)] + (["--amodal", "--amodal-every", str(args.amodal_every)] if args.amodal or (args.amodal is None and args.preset == "hard") else [])
    ok = lambda r: r.returncode == 0 and (rdir / "render_meta.json").exists()    # noqa: E731
    try:
        r = _run(cmd, args.render_timeout, out_log)
        if not ok(r):
            raise RuntimeError(f"render exit {r.returncode}")
    except (RuntimeError, subprocess.TimeoutExpired):
        # usually the GPU ran out of memory (it may be shared); retry once on the CPU
        print(f"{sid}: GPU render failed, retrying on CPU", flush=True)
        shutil.rmtree(rdir, ignore_errors=True)
        r = _run(cmd + ["--cpu"], args.render_timeout, out_log)
        if not ok(r):
            raise RuntimeError(f"render failed (exit {r.returncode}) on GPU and CPU")
    prov = {"seed": args.seed, "scene_index": i, "views": args.views, "res_scale": args.res_scale,
            "spp": args.spp, "physics": physics, "preset_args": {"preset": args.preset, "hull_only": args.hull_only,
            "mpm_time": args.mpm_time, "n5k": bool(n5k), "n_hdris": len(hdris or []), "n_surfaces": len(surfaces)}}
    if plat is not None:
        prov["plating"] = {**plat.to_json(), "items": (spec.get("plating") or {}).get("items")}
    if args.noise_profile != "legacy":
        prov["noise_profile"] = args.noise_profile
    if args.v5_foods:
        prov["foods"] = "v5"
    if args.mesh_only:
        prov["mesh_only"] = {"dish": args.mesh_dish, "items": list(args.mesh_items), "scale": list(args.mesh_scale),
                             "margin_mm": args.mesh_margin_mm, "asset_rejects": args.asset_rejects, "attempt": attempt}
        rest = (spec.get("physics") or {}).get("rest")
        if rest:                          # read by qa_geom C4 (keys contain "settle"): gt.provenance and meta.json
            prov.update({k: rest[k] for k in REST_META_KEYS if k in rest})
    gt = finalize(sdir, rdir, odir, seed=args.seed, keep_hr=args.keep_hr, provenance=prov, noise_profile=args.noise_profile)
    gt["_wall_s"] = time.time() - t0
    if args.mesh_only and (odir / "meta.json").exists() and (spec.get("physics") or {}).get("rest"):
        meta = json.loads((odir / "meta.json").read_text())
        meta.update({k: v for k, v in prov.items() if k.startswith("settle_")})
        meta["settle_per_body"] = spec["physics"]["rest"].get("per_body")
        (odir / "meta.json").write_text(json.dumps(meta, indent=2))
    return gt


if __name__ == "__main__":
    main()
