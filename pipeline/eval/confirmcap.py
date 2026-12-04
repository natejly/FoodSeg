"""CONFIRM capture (docs/CONFIRM_CAPTURE.md): the low-ring second capture (arm T2 of docs/LOW_RING.md) of every accepted PLATE scene of the sealed nightgen2 CONFIRM set, generation + automatic QA only.

THE CONFIRM SET IS SEALED.  Nothing here shows an image, runs a volume / segmentation / naming method or computes an accuracy number: the checks are file integrity (a JPEG / PNG must decode,
that is all), counts, pose gates against the scene's own spec, and numeric equality of the shared frames' sensor records with the stock capture.  `eval.lowring_qa.contact_sheet`
and `synth.qa_gate --sheet` write pictures: never call them on a CONFIRM scene.

A job table row (TSV, columns COLS) holds everything `synth.batch --lowring ARM --from-settled STOCK_ROOT` needs to replay one settled scene; for the CONFIRM set the rows are built from
the nightgen2 manifest (`rows`), for the validation on non-sealed scenes from a hand-written table (results/confirmcap/validation_rows.tsv).  Commands (all CPU except the render itself):

  rows      --manifest M [--out F]          accepted PLATE CONFIRM scenes -> job table rows (deterministic: sorted by scene id)
  claim     (--manifest M | --rows F) --out OUT --arms "T2" --job ID      one claimable (arm, scene) as a row + arm column (exit 1: nothing left); atomic claim dirs under OUT/state
  cmd       --row ROW --arm T2 --out OUT --code CODE --blender B          the synth.batch arguments, NUL separated (testable: the sbatch does `mapfile -d ''`)
  finish    --sid S --arm T2 --out OUT --rc N [--max-fails 2]             after a render: done marker, failure count, dead marker with the reason from OUT/<arm>/failed/<sid>.log
  qa        (--manifest M | --rows F) --out OUT --arm T2 [--qa-dir D] [--workers N] [--identity-tol-rel R --identity-tol-abs A]  automatic QA of both captures of every scene with a T2 scan (per-scene JSON in QA-DIR);
            with the two tolerances the identity checks accept float64 round-off (amendment B19 of docs/CONFIRM_PREREG.md), recorded in each JSON; without them: bit for bit
  variants  --gen ROOT --label T2|stock --scenes F --out VAR --variants v3b_nom,v3b_high [--shard I/N] [--delete-raw]     lidar_v3b variants (CPU; eval.lidarsim_refinalize.build)
  lists     --manifest M --out OUT --qa-dir D --dest DIR [--identity-tol-rel R --identity-tol-abs A]   confirm_plates_both.txt + confirmcap_summary.json (a pure function of the manifest and the QA JSONs;
            refuses QA records made with another identity tolerance than the one given)
  e2only    --manifest M --out OUT --qa-dir D [--gate-dir G] --dest DIR   confirm_plates_e2only.txt (`scene<TAB>frame,frame`, offending low frames 24-31, the audit kit's format) + .json: stock passes, T2 fails ONLY E2_near_plane; offending frames + per-frame minimum depth (numbers only)
  retry-dead --out OUT [--arm T2]                                          clear the dead markers (a deterministic failure is retried only on request)
  validate  --rows F --out OUT --json J [--ref-t2 ROOT]                      validation of the adapted path on NON-sealed scenes (T0 reproduction, T2 QA, comparison with an existing T2)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
import traceback
from collections import Counter
from pathlib import Path

S = os.environ.get("CCAP_S", "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36")
P = os.environ.get("CCAP_P", "/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
NG2 = f"{S}/nightgen2"

COLS = ("sid", "pool", "stock_root", "assets", "plan", "collision", "rejects", "seed", "layout", "gap", "recipe", "set")
ARM = "T2"
N_STOCK, N_LOW = 24, 8
CONFIRM_SID_RANGE = (990000, 992000)        # s990000-s991999: CONFIRM v1 (s9900xx, plate re-plan s9902xx) and v2 (s9910xx, s9912xx); never rendered by the validation path
GAP_DEFAULT = "0.1 0.4"                     # nightgen2 config.env GAP (the manifest has gap_mm null for sparse scenes)
STALE_S = 75 * 60                           # a claim older than this without a result is reclaimed (render cap 45 min + slack)
MAX_FAILS = 2
E2_GATE = "E2_near_plane"
E2_FAIL_M = 0.06                            # synth.qa_geom.GEOM_THRESH["E2_near_m"]["fail"] (a unit test pins the equality): a frame whose smallest noise-free depth is below this is "too close"

NG2_CFG = {"pool": "ng2", "stock_root": f"{NG2}/gen", "plan": f"{NG2}/plan/plan.json", "assets": f"{NG2}/plan/assets_{{set}}.jsonl",
           "collision": f"{S}/poolwide/collision_v2", "rejects": f"{S}/poolwide/v2/asset_rejects_v2.json"}

# gates (fixed before any CONFIRM scene is rendered; calibrated on the DEV pilot numbers of results/lowring/pilot/qa_T2_*.json: low elevation 12.8-25.1 deg, rim clearance >= 0.202 m, camera z >= 0.097 m)
LOW_EL_RANGE_DEG = (10.0, 30.0)             # design 20 deg + clip(N(0, 2), +-4) + the framing shift of the hand-held jitter (21 DEV plates: 12.8-27.4)
LOW_EL_REC_RANGE_DEG = (16.0, 24.0)         # the generator's own record (before the framing shift)
LOW_EL_POSE_VS_REC_DEG = 8.0                # pose-derived elevation vs recorded elevation
RIM_CLEAR_MIN_M = 0.19                      # design 0.20 m (the framing shift moves the eye by up to ~16 mm)
DIST_MAX_M = 0.52
CAM_Z_MIN_M = 0.04
SHARED_DEPTH_TOL_M, SHARED_DEPTH_PX_SHARE = 1e-3, 5e-4      # shared stock frames: share of clean-depth pixels off by more than 1 mm must stay below 0.05 % per frame
SHARED_MASK_PX = 50                                          # label pixels that differ per shared frame (GPU float nondeterminism moves a few edge pixels: DEV <= 4)
POSE_TOL_M, POSE_TOL_DEG = 1e-6, 1e-6
ITEM_VOLATILE = {"frames_visible", "visible_surface_frac", "contact_surface_frac"}      # per-item numbers that depend on the frame set
GT_SAME_KEYS = ("scene_id", "synthetic", "preset", "distractors", "phone_camera", "container", "table_plane_arkit", "world_to_arkit", "total_volume_ml", "lidar_params", "pose_noise")
PROV_SAME_KEYS = ("seed", "scene_index", "res_scale", "spp", "preset_args", "noise_profile", "recipe", "mesh_only", "generator_version")


# ------------------------------------------------------------------------------------------------------------------------ small helpers
def read_json(p) -> dict:
    return json.loads(Path(p).read_text())


def read_jsonl(p) -> list[dict]:
    return [json.loads(ln) for ln in Path(p).read_text().splitlines() if ln.strip()]


def sid_num(sid: str) -> int:
    return int(str(sid).lstrip("s"))


def is_confirm_sid(sid: str) -> bool:
    return CONFIRM_SID_RANGE[0] <= sid_num(sid) < CONFIRM_SID_RANGE[1]


def _same(a, b) -> bool:
    f = lambda o: json.dumps(o, sort_keys=True, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))     # noqa: E731
    return f(a) == f(b)


# Identity tolerance (docs/CONFIRM_PREREG.md amendment B19, decided 2026-12-04 04:44 CST): the identity checks of the stock / T2 pair compared with EXACT equality in the production QA; with a tolerance they accept float64
# round-off only.  `tol` = None (exact, the original rule) or {"rel": r, "abs": a}: two numbers are the same when |x - y| <= a + r * max(|x|, |y|) (a is in the quantity's own unit: metres for translations,
# dimensionless for rotation matrices and for the pose-noise parameters); non-numbers (strings, booleans, None), the key sets and the lengths of containers must still be EXACTLY equal.
IDENTITY_TOL_REL, IDENTITY_TOL_ABS = 1e-12, 1e-12


def make_tol(rel, abs_) -> dict | None:
    """The tolerance record of the CLI / the QA record: None (exact) when neither is given, an error when only one is."""
    if rel is None and abs_ is None:
        return None
    if rel is None or abs_ is None:
        raise ValueError("give both the relative and the absolute identity tolerance, or neither")
    if rel < 0 or abs_ < 0:
        raise ValueError("identity tolerances must be >= 0")
    return {"rel": float(rel), "abs": float(abs_)}


def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _close(a, b, tol: dict | None) -> bool:
    """tol None: `_same` (exact).  Else the structural comparison described above (numpy arrays and scalars are converted with tolist / item first)."""
    if tol is None:
        return _same(a, b)
    if hasattr(a, "tolist"):
        a = a.tolist()
    if hasattr(b, "tolist"):
        b = b.tolist()
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_close(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    if _is_num(a) and _is_num(b):
        if a == b:
            return True
        fa, fb = float(a), float(b)
        if fa != fa or fb != fb or fa in (float("inf"), float("-inf")) or fb in (float("inf"), float("-inf")):
            return False
        return abs(fa - fb) <= tol["abs"] + tol["rel"] * max(abs(fa), abs(fb))
    return type(a) is type(b) and a == b if not (_is_num(a) or _is_num(b)) else False


def check_qa_tolerance(q: dict, tol: dict | None) -> None:
    """A list or an E2-only list is built only from QA records made with the SAME identity tolerance as the one the builder is asked for (a record without the key counts as exact)."""
    if q.get("identity_tolerance") != tol:
        raise ValueError(f"QA record of {q.get('sid')} was made with identity tolerance {q.get('identity_tolerance')}, the list builder was asked for {tol}")


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


# ------------------------------------------------------------------------------------------------------------------------ which scenes
def accepted_plate_confirm(rows: list[dict]) -> list[dict]:
    """Manifest rows of the accepted PLATE scenes of the CONFIRM set, one per scene (the accepted attempt), sorted by scene id.  A bowl never qualifies (plates only, owner's rule)."""
    best: dict[str, dict] = {}
    for r in rows:
        if r.get("status") != "accepted" or r.get("set") != "confirm":
            continue
        if (r.get("container") or {}).get("kind") != "plate":
            continue
        sid = r["scene"]
        if r.get("dish") not in (None, "plate"):
            raise ValueError(f"manifest row of {sid}: dish {r.get('dish')!r} but container kind plate")
        if not is_confirm_sid(sid):
            raise ValueError(f"manifest row of {sid} says set confirm but the id is outside the CONFIRM range")
        if sid not in best or int(r.get("attempt", 0)) > int(best[sid].get("attempt", 0)):
            best[sid] = r
    return [best[s] for s in sorted(best)]


def row_from_manifest(r: dict, cfg: dict | None = None) -> dict:
    """The job table row of one accepted manifest row.  `seed_arg` of the manifest is the EFFECTIVE render seed (seed0 + 1000 x attempt: 1992 for a retried recipe-v2 scene), which is also what gt.json records."""
    cfg = cfg or NG2_CFG
    recipe = r.get("recipe_requested") or r.get("recipe") or "v1"
    layout = r["layout"]
    gap = (r.get("gap_mm") or GAP_DEFAULT) if layout == "crowded" else ""
    return {"sid": r["scene"], "pool": cfg["pool"], "stock_root": cfg["stock_root"], "assets": cfg["assets"].format(set=r["set"]), "plan": cfg["plan"], "collision": cfg["collision"],
            "rejects": cfg["rejects"], "seed": str(int(r["seed_arg"])), "layout": layout, "gap": gap, "recipe": "" if recipe == "v1" else recipe, "set": r["set"]}


def rows_from_manifest(manifest_rows: list[dict], cfg: dict | None = None) -> list[dict]:
    return [row_from_manifest(r, cfg) for r in accepted_plate_confirm(manifest_rows)]


def format_row(row: dict) -> str:
    return "\t".join(str(row.get(c, "")) for c in COLS)


def parse_row(line: str) -> dict:
    parts = line.rstrip("\n").split("\t")
    parts += [""] * (len(COLS) - len(parts))
    return dict(zip(COLS, parts[: len(COLS)]))


def read_rows(path) -> list[dict]:
    return [parse_row(ln) for ln in Path(path).read_text().splitlines() if ln.strip() and not ln.startswith("#")]


def render_args(row: dict, arm: str, out_root, code_dir, blender: str, online_dir: str | None = None, keep_raw: bool = True, settle_only: bool = False) -> list[str]:
    """Arguments of `python -m synth.batch` that re-render the settled scene of `row` with the camera path of `arm` into OUT/<arm>/{specs,scans,raw}/<sid>.  Every generator argument is the one of the
    stock generation of the scene (scripts/bouchet/ng2_worker.sbatch gen_one); only `--lowring ARM --from-settled STOCK_ROOT` (the replay, physics not re-run) and `--max-attempts 1` are added."""
    online_dir = online_dir or f"{P}/data/datasets/online"
    a = ["--assets", row["assets"], "--root", f"{out_root}/{arm}", "--n", "1", "--start", str(sid_num(row["sid"])), "--seed", str(int(row["seed"])), "--spp", "128", "--views", "24",
         "--preset", "hard", "--physics", "mpm", "--mpm-time", "2.0", "--collision-cache", row["collision"], "--online-dir", online_dir, "--noise-profile", "iphone_v2", "--mesh-only",
         "--mesh-dish", "alternate", "--mesh-scale", "0.95", "1.05"]
    if row.get("rejects"):
        a += ["--asset-rejects", row["rejects"]]
    if row.get("plan"):
        a += ["--mesh-plan", str(row["plan"]).replace("{CODE}", str(code_dir))]
    if row["layout"] == "crowded":
        a += ["--mesh-layout", "crowded", "--mesh-gap-mm"] + (row.get("gap") or GAP_DEFAULT).split()
    elif row["layout"] == "sparse":
        a += ["--mesh-margin-mm", "7", "--mesh-items", "2", "4"]
    else:
        raise ValueError(f"unknown layout {row['layout']!r}")
    a += ["--no-amodal", "--max-attempts", "1", "--lowring", arm, "--from-settled", row["stock_root"], "--blender", blender]
    if row.get("recipe"):
        a += ["--recipe", row["recipe"]]
    if keep_raw:
        a += ["--keep-raw"]
    if settle_only:          # CPU dry run: replay the sampler, run every equality check of lowring_batch, write the composed spec; nothing is rendered
        a += ["--settle-only"]
    return a


# ------------------------------------------------------------------------------------------------------------------------ claims
def scan_done(out_root, arm: str, sid: str) -> bool:
    return (Path(out_root) / arm / "scans" / sid / "gt.json").exists()


def _state(out_root) -> Path:
    return Path(out_root) / "state"


def dead_path(out_root, arm, sid) -> Path:
    return _state(out_root) / "dead" / f"{arm}_{sid}.json"


def check_row_vs_stock(row: dict) -> str | None:
    """Cheap pre-render check of a row against the stock scan's own gt.json (no render is wasted on a mislabelled row).  Returns a reason or None."""
    gp = Path(row["stock_root"]) / "scans" / row["sid"] / "gt.json"
    sp = Path(row["stock_root"]) / "specs" / row["sid"] / "spec.json"
    if not gp.exists() or not sp.exists():
        return f"stock scan or settled spec missing ({gp.parent}, {sp})"
    gt = read_json(gp)
    prov = gt.get("provenance") or {}
    if int(prov.get("seed", -1)) != int(row["seed"]):
        return f"seed mismatch: row {row['seed']} vs stock gt.json {prov.get('seed')}"
    if int(prov.get("scene_index", -1)) != sid_num(row["sid"]):
        return f"scene_index mismatch: {prov.get('scene_index')}"
    if row.get("set") == "confirm" and (gt.get("container") or {}).get("kind") != "plate":
        return f"not a plate scene ({(gt.get('container') or {}).get('kind')}): plates only"
    rec_stock = ((prov.get("recipe") or {}).get("name")) or "v1"
    if (row.get("recipe") or "v1") != rec_stock and not (row.get("recipe") == "v2" and rec_stock in ("v2", "custom")):
        return f"recipe mismatch: row {row.get('recipe') or 'v1'} vs stock {rec_stock}"
    return None


def _claim_time(d: Path) -> float:
    """When the claim was made (second field of the job file; the directory's mtime if the file is missing or unreadable)."""
    try:
        return float((d / "job").read_text().split()[1])
    except Exception:      # noqa: BLE001
        return d.stat().st_mtime


def claim_next(rows: list[dict], out_root, arms, job: str, now: float | None = None, stale_s: float = STALE_S, validate=check_row_vs_stock) -> tuple[dict, str] | None:
    """Atomically claim the first (arm, scene) that has no scan, no dead marker and no live claim.  A claim older than `stale_s` without a result is reclaimed (its worker died).  A row that fails
    `validate` is marked dead with the reason instead of being rendered."""
    now = time.time() if now is None else now
    cl = _state(out_root) / "claims"
    cl.mkdir(parents=True, exist_ok=True)
    (_state(out_root) / "dead").mkdir(parents=True, exist_ok=True)
    for arm in arms:
        for row in rows:
            sid = row["sid"]
            if scan_done(out_root, arm, sid) or dead_path(out_root, arm, sid).exists():
                continue
            d = cl / f"{arm}_{sid}"
            try:
                d.mkdir()
            except FileExistsError:
                age = now - _claim_time(d)
                if age <= stale_s:
                    continue
                shutil.rmtree(d, ignore_errors=True)
                try:
                    d.mkdir()
                except FileExistsError:
                    continue
            (d / "job").write_text(f"{job} {int(now)}\n")
            why = validate(row) if validate else None
            if why:
                write_dead(out_root, arm, sid, rc=-1, reason=why)
                continue
            return row, arm
    return None


def write_dead(out_root, arm, sid, rc, reason, fails=None) -> None:
    p = dead_path(out_root, arm, sid)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"sid": sid, "arm": arm, "rc": rc, "reason": reason, "fails": fails}, indent=1))


def failure_reason(out_root, arm: str, sid: str) -> str:
    """Last line of the batch's own failure log (`failed/<sid>.log`: traceback + subprocess output), else the empty string."""
    f = Path(out_root) / arm / "failed" / f"{sid}.log"
    if not f.exists():
        return ""
    lines = [ln for ln in f.read_text(errors="replace").splitlines() if ln.strip()]
    errs = [ln for ln in lines if ("Error" in ln or "Exception" in ln) and not ln.startswith(" ")]
    return (errs[0] if errs else (lines[0] if lines else ""))[:400]


def dead_reason(out_root, arm: str, sid: str) -> str:
    p = dead_path(out_root, arm, sid)
    return ("render failed: " + (read_json(p).get("reason") or "?")) if p.exists() else ""


def finish(out_root, arm: str, sid: str, rc: int, max_fails: int = MAX_FAILS) -> str:
    """After a render attempt.  'done' when the scan exists; else the claim is released and the failure counted; after `max_fails` failures the scene is dead (listed with the reason)."""
    st = _state(out_root)
    claim = st / "claims" / f"{arm}_{sid}"
    if scan_done(out_root, arm, sid):
        return "done"
    (st / "fails").mkdir(parents=True, exist_ok=True)
    fp = st / "fails" / f"{arm}_{sid}"
    n = (int(fp.read_text()) if fp.exists() else 0) + 1
    fp.write_text(str(n))
    reason = failure_reason(out_root, arm, sid) or f"render exit {rc}"
    shutil.rmtree(claim, ignore_errors=True)
    if n >= max_fails:
        write_dead(out_root, arm, sid, rc=rc, reason=reason, fails=n)
        return "dead"
    return "retry"


def retry_dead(out_root, arm: str | None = None) -> int:
    k = 0
    for p in sorted((_state(out_root) / "dead").glob("*.json")):
        if arm and not p.name.startswith(arm + "_"):
            continue
        base = p.stem
        shutil.rmtree(_state(out_root) / "claims" / base, ignore_errors=True)
        (_state(out_root) / "fails" / base).unlink(missing_ok=True)
        p.unlink()
        k += 1
    return k


# ------------------------------------------------------------------------------------------------------------------------ QA: files
def frame_paths(scan: Path, i: int) -> dict[str, Path]:
    n = f"{i:06d}"
    return {"rgb": scan / "rgb" / f"{n}.jpg", "depth": scan / "depth" / f"{n}.f32", "smooth_depth": scan / "smooth_depth" / f"{n}.f32", "conf": scan / "conf" / f"{n}.u8",
            "depth_clean": scan / "gt" / "depth_clean" / f"{n}.f32", "mask": scan / "gt" / "masks" / f"{n}.png"}


def check_files(scan, n_expected: int | None = None, decode: bool = True) -> dict:
    """Frame count, presence, size and decodability of every per-frame file.  Decoding a JPEG / PNG is an integrity check (PIL `load`), nothing is displayed or stored."""
    import numpy as np
    scan = Path(scan)
    probs: list[str] = []
    try:
        rows = read_jsonl(scan / "frames.jsonl")
        read_json(scan / "gt.json")
        read_json(scan / "meta.json")
    except Exception as e:      # noqa: BLE001
        return {"ok": False, "n_frames": 0, "problems": [f"unreadable metadata: {type(e).__name__}: {e}"]}
    n = len(rows)
    if n_expected is not None and n != n_expected:
        probs.append(f"{n} frames, expected {n_expected}")
    idx = [int(r["index"]) for r in rows]
    if idx != list(range(n)):
        probs.append("frame indices are not 0..n-1")
    for r in rows:
        i = int(r["index"])
        fp = frame_paths(scan, i)
        dw, dh = int(r["depthWidth"]), int(r["depthHeight"])
        for k, p in fp.items():
            if not p.exists():
                probs.append(f"frame {i}: {k} missing")
                continue
            want = {"depth": dw * dh * 4, "smooth_depth": dw * dh * 4, "depth_clean": dw * dh * 4, "conf": dw * dh}.get(k)
            if want is not None and p.stat().st_size != want:
                probs.append(f"frame {i}: {k} has {p.stat().st_size} bytes, expected {want}")
        if decode and not any(pr.startswith(f"frame {i}:") for pr in probs):
            try:
                from PIL import Image
                for k, wh in (("rgb", (int(r["imageWidth"]), int(r["imageHeight"]))), ("mask", (int(r["imageWidth"]), int(r["imageHeight"])))):
                    with Image.open(fp[k]) as im:
                        im.load()
                        if im.size != wh:
                            probs.append(f"frame {i}: {k} is {im.size}, expected {wh}")
                for k in ("depth", "smooth_depth", "depth_clean"):
                    a = np.fromfile(fp[k], dtype="<f4")
                    if not np.isfinite(a).all():
                        probs.append(f"frame {i}: {k} has non-finite values")
                c = np.fromfile(fp["conf"], dtype=np.uint8)
                if c.size and int(c.max()) > 2:
                    probs.append(f"frame {i}: conf value {int(c.max())} > 2")
            except Exception as e:      # noqa: BLE001
                probs.append(f"frame {i}: unreadable ({type(e).__name__}: {e})")
        if len(probs) > 12:
            probs.append("... (more)")
            break
    return {"ok": not probs, "n_frames": n, "problems": probs[:14]}


# ------------------------------------------------------------------------------------------------------------------------ QA: poses, identity
def low_frame_geometry(spec: dict) -> dict:
    from eval.lowring_qa import frame_geometry
    g = frame_geometry(spec)
    low = [i for i, f in enumerate(g["low"]) if f]
    lr = spec.get("lowring") or {}
    recs = [f for f in (lr.get("frames") or []) if not f.get("dropped")]
    el = [float(g["el"][i]) for i in low]
    return {"n_low": len(low), "el_min": min(el) if el else None, "el_max": max(el) if el else None, "dist_max": max(float(g["dist"][i]) for i in low) if low else None,
            "rim_clear_min": min(float(g["rim_clear"][i]) for i in low) if low else None, "cam_z_min": float(min(g["cam_z"])), "records_el": [float(f["el_deg"]) for f in recs],
            "pose_vs_record_max_deg": max((abs(a - float(f["el_deg"])) for a, f in zip(el, recs)), default=0.0)}


def check_pose_identity(stock_scan, arm_scan, stock_spec: dict, arm_spec: dict, n_stock: int = N_STOCK, n_low: int = N_LOW, tol: dict | None = None) -> dict:
    """Shared-frame identity with the stock capture (spec c2w and timestamps of the first n_stock frames; exported poses and per-frame records of the scan files) and the low-ring geometry gates.
    `tol` None: bit for bit (the original rule); `tol` {"rel", "abs"}: float64 round-off accepted (see `_close`).  The result's `exact` says whether the bit-for-bit rule would have passed too."""
    import numpy as np
    probs: list[str] = []
    exact = True
    s_c, a_c = np.array(stock_spec["camera"]["c2w"], float), np.array(arm_spec["camera"]["c2w"], float)
    if s_c.shape[0] != n_stock:
        probs.append(f"stock spec has {s_c.shape[0]} frames, expected {n_stock}")
    if a_c.shape[0] != n_stock + n_low:
        probs.append(f"T2 spec has {a_c.shape[0]} frames, expected {n_stock + n_low}")
    if a_c.shape[0] >= n_stock and s_c.shape[0] >= n_stock:
        c_exact = np.array_equal(a_c[:n_stock], s_c[:n_stock])
        exact &= bool(c_exact)
        if not (c_exact or (tol is not None and _close(a_c[:n_stock], s_c[:n_stock], tol))):
            probs.append("spec c2w of the shared frames differ from the stock spec")
    st, at = stock_spec["camera"]["timestamps"], arm_spec["camera"]["timestamps"]
    t_exact = list(map(float, at[:n_stock])) == list(map(float, st[:n_stock]))
    exact &= t_exact
    if not (t_exact or (tol is not None and _close(list(map(float, at[:n_stock])), list(map(float, st[:n_stock])), tol))):
        probs.append("timestamps of the shared frames differ")
    rs, ra = read_jsonl(Path(stock_scan) / "frames.jsonl"), read_jsonl(Path(arm_scan) / "frames.jsonl")
    tdiff, rec_bad, pose_bad = 0.0, 0, 0
    for x, y in zip(rs[:n_stock], ra[:n_stock]):
        d = float(np.abs(np.array(x["transform"]) - np.array(y["transform"])).max())
        tdiff = max(tdiff, d)
        exact &= d == 0.0
        pose_bad += (d > 0.0) if tol is None else (not _close(x["transform"], y["transform"], tol))
        xr, yr = ({k: v for k, v in r.items() if k != "index"} for r in (x, y))
        exact &= _same(xr, yr)
        if not _close(xr, yr, tol):
            rec_bad += 1
    if pose_bad:
        probs.append(f"exported poses of the shared frames differ (max {tdiff:.3g})")
    if rec_bad:
        probs.append(f"{rec_bad} shared frames have a different frames.jsonl record")
    lr = arm_spec.get("lowring") or {}
    if lr.get("arm") != ARM or lr.get("mode") != "add" or lr.get("n_stock") != n_stock:
        probs.append(f"spec['lowring'] is not the T2 add record: {({k: lr.get(k) for k in ('arm', 'mode', 'n_stock')})}")
    geo = low_frame_geometry(arm_spec) if a_c.shape[0] > n_stock else {}
    if geo:
        if geo["el_min"] < LOW_EL_RANGE_DEG[0] or geo["el_max"] > LOW_EL_RANGE_DEG[1]:
            probs.append(f"low frame elevation {geo['el_min']:.1f}..{geo['el_max']:.1f} deg outside {LOW_EL_RANGE_DEG}")
        if geo["records_el"] and (min(geo["records_el"]) < LOW_EL_REC_RANGE_DEG[0] or max(geo["records_el"]) > LOW_EL_REC_RANGE_DEG[1]):
            probs.append(f"recorded low elevation {min(geo['records_el']):.1f}..{max(geo['records_el']):.1f} deg outside {LOW_EL_REC_RANGE_DEG}")
        if geo["pose_vs_record_max_deg"] > LOW_EL_POSE_VS_REC_DEG:
            probs.append(f"pose-derived low elevation differs from the generator record by {geo['pose_vs_record_max_deg']:.1f} deg")
        if geo["rim_clear_min"] < RIM_CLEAR_MIN_M:
            probs.append(f"nearest dish rim {geo['rim_clear_min']:.3f} m from a low camera (< {RIM_CLEAR_MIN_M})")
        if geo["dist_max"] > DIST_MAX_M:
            probs.append(f"low camera distance {geo['dist_max']:.3f} m > {DIST_MAX_M}")
        if geo["cam_z_min"] < CAM_Z_MIN_M:
            probs.append(f"camera height {geo['cam_z_min']:.3f} m < {CAM_Z_MIN_M}")
    return {"ok": not probs, "problems": probs, "exact": bool(exact), "tolerance": tol, "exported_pose_max_abs_diff": tdiff, "n_dropped": lr.get("n_dropped"), "n_moved": sum(1 for f in (lr.get("frames") or []) if f.get("az_shift_deg")),
            "n_raised_for_rim": lr.get("n_raised_for_rim"), "geometry": {k: v for k, v in geo.items() if k != "records_el"}}


def check_sensor_identity(stock_gt: dict, arm_gt: dict, tol: dict | None = None) -> dict:
    """Scene, sensor parameters (`lidar_params`: noise levels, persistent-bias amplitude / mix / field seed), pose-noise model, phone camera, table plane, items (apart from the per-item numbers that depend on
    the frame set) and the generation provenance (seed, recipe, mesh-only record) must equal the stock capture's: bit for bit with `tol` None, up to float64 round-off with `tol` {"rel", "abs"} (`_close`).
    The result's `exact` says whether the bit-for-bit rule would have passed too."""
    probs: list[str] = []
    exact = True

    def same(x, y) -> bool:
        nonlocal exact
        ok_exact = _same(x, y)
        exact &= ok_exact
        return ok_exact or (tol is not None and _close(x, y, tol))
    for k in GT_SAME_KEYS:
        if not same(stock_gt.get(k), arm_gt.get(k)):
            probs.append(f"gt.json '{k}' differs from the stock capture")
    si, ai = stock_gt.get("items") or [], arm_gt.get("items") or []
    if len(si) != len(ai):
        probs.append("different number of items")
    for x, y in zip(si, ai):
        d = sorted(k for k in set(x) | set(y) if k not in ITEM_VOLATILE and not same(x.get(k), y.get(k)))
        if d:
            probs.append(f"item {x.get('id')}: fields differ from the stock capture: {d}")
    sp, ap = stock_gt.get("provenance") or {}, arm_gt.get("provenance") or {}
    for k in PROV_SAME_KEYS:
        if not same(sp.get(k), ap.get(k)):
            probs.append(f"provenance '{k}' differs from the stock capture")
    for k in sorted(k for k in sp if k.startswith("settle_")):
        if not same(sp.get(k), ap.get(k)):
            probs.append(f"provenance '{k}' differs from the stock capture")
    return {"ok": not probs, "problems": probs[:14], "exact": bool(exact), "tolerance": tol, "lidar_params_equal": _close(stock_gt.get("lidar_params"), arm_gt.get("lidar_params"), tol),
            "field_seed": (arm_gt.get("lidar_params") or {}).get("field_seed"), "bias_amp_m": (arm_gt.get("lidar_params") or {}).get("bias_amp_m")}


def check_provenance(arm_gt: dict, stock_gt: dict, n_expected: int = N_STOCK + N_LOW) -> dict:
    """The T2 scan says what it is: replay of the settled scene (physics not re-run), arm T2, stock frames equal, 32 frames, iphone_v2 noise, same finalize seed as the stock scan."""
    pr = arm_gt.get("provenance") or {}
    lr = pr.get("lowring") or {}
    probs = []
    if pr.get("physics") != "reused_settled":
        probs.append(f"physics is {pr.get('physics')!r}, expected 'reused_settled'")
    if lr.get("arm") != ARM:
        probs.append(f"provenance arm {lr.get('arm')!r}")
    if not lr.get("stock_frames_equal"):
        probs.append("the replay did not record stock_frames_equal")
    if int(lr.get("n_frames", -1)) != n_expected:
        probs.append(f"provenance n_frames {lr.get('n_frames')}")
    if pr.get("noise_profile") != "iphone_v2":
        probs.append(f"noise profile {pr.get('noise_profile')!r}")
    if (stock_gt.get("provenance") or {}).get("recipe") != pr.get("recipe"):
        probs.append("recipe record differs from the stock capture")
    if (arm_gt.get("container") or {}).get("kind") != "plate":
        probs.append("not a plate scene")
    return {"ok": not probs, "problems": probs}


def check_gt_pose(scan) -> dict:
    """GT-pose gate (docs/LOW_RING.md 0.6.3): the spec-based GT poses equal the harness reconstruction (< 1e-6 m, 1e-6 deg) for every frame of the scan."""
    try:
        from eval.lowring_run import check_scan
        r = check_scan(Path(scan))
        return {"ok": bool(r["ok"]), "problems": [] if r["ok"] else [f"GT pose gate: {r['max_t_err_m']:.3g} m, {r['max_rot_err_deg']:.3g} deg"], **{k: r[k] for k in ("max_t_err_m", "max_rot_err_deg", "drift_t_mm_med", "drift_t_mm_max", "drift_rot_deg_med")}}
    except Exception as e:      # noqa: BLE001
        return {"ok": False, "problems": [f"GT pose gate crashed: {type(e).__name__}: {e}"]}


def shared_frame_stats(stock_scan, arm_scan, n_stock: int = N_STOCK) -> dict:
    """Numbers on the 24 frames the two captures share (GT channels: clean depth and instance masks; the noisy channels and the RGB carry independent noise draws by construction).  The sanity gate flags a
    gross divergence (wrong scene / wrong replay), not float noise: per frame at most SHARED_DEPTH_PX_SHARE of the clean-depth pixels off by > 1 mm, at most SHARED_MASK_PX label pixels different.
    Informational: share of noisy-depth pixels that differ, share of confidence pixels that differ, mean absolute RGB difference and the ratio of mean luminance (exposure key)."""
    import numpy as np
    from PIL import Image
    stock_scan, arm_scan = Path(stock_scan), Path(arm_scan)
    worst_d, worst_m, nd, nc, rgb_mad, lum = 0.0, 0, [], [], [], []
    for i in range(n_stock):
        fs, fa = frame_paths(stock_scan, i), frame_paths(arm_scan, i)
        a, b = np.fromfile(fa["depth_clean"], "<f4"), np.fromfile(fs["depth_clean"], "<f4")
        worst_d = max(worst_d, float((np.abs(a - b) > SHARED_DEPTH_TOL_M).mean()))
        with Image.open(fa["mask"]) as ma, Image.open(fs["mask"]) as mb:
            worst_m = max(worst_m, int((np.asarray(ma) != np.asarray(mb)).sum()))
        nd.append(float((np.abs(np.fromfile(fa["depth"], "<f4") - np.fromfile(fs["depth"], "<f4")) > 1e-4).mean()))
        nc.append(float((np.fromfile(fa["conf"], np.uint8) != np.fromfile(fs["conf"], np.uint8)).mean()))
        with Image.open(fa["rgb"]) as ia, Image.open(fs["rgb"]) as ib:
            xa, xb = np.asarray(ia.convert("RGB"), np.float32), np.asarray(ib.convert("RGB"), np.float32)
        rgb_mad.append(float(np.abs(xa - xb).mean()))
        lum.append(float(xa.mean() / max(float(xb.mean()), 1e-6)))
    probs = []
    if worst_d > SHARED_DEPTH_PX_SHARE:
        probs.append(f"clean depth of a shared frame differs on {100 * worst_d:.3f} % of the pixels")
    if worst_m > SHARED_MASK_PX:
        probs.append(f"instance masks of a shared frame differ on {worst_m} pixels")
    return {"ok": not probs, "problems": probs, "clean_depth_worst_px_share_gt_1mm": worst_d, "mask_worst_diff_px": worst_m, "noisy_depth_px_diff_share_mean": float(np.mean(nd)),
            "conf_px_diff_share_mean": float(np.mean(nc)), "rgb_mean_abs_diff_mean": float(np.mean(rgb_mad)), "luminance_ratio_t2_over_stock_mean": float(np.mean(lum)),
            "luminance_ratio_min": float(np.min(lum)), "luminance_ratio_max": float(np.max(lum))}


def check_error_rows(out_root, arm: str, sid: str, manifest_row: dict | None = None) -> dict:
    """Zero error rows: no failure log / dead marker for the scene in the render root; for the stock capture the manifest row says generation rc 0 and the generator's QA gate passed with nothing failed."""
    probs = []
    root = Path(out_root)
    if (root / arm / "failed" / f"{sid}.log").exists():
        probs.append(f"render failure log exists: {failure_reason(out_root, arm, sid)}")
    if dead_path(out_root, arm, sid).exists():
        probs.append("scene is marked dead")
    if manifest_row is not None:
        if (manifest_row.get("gen") or {}).get("rc", 0) != 0:
            probs.append(f"stock generation rc {manifest_row['gen']['rc']}")
        q = manifest_row.get("qa") or {}
        if q.get("status") != "pass" or q.get("failed"):
            probs.append(f"stock QA gate status {q.get('status')} failed {q.get('failed')}")
    return {"ok": not probs, "problems": probs}


def qa_scene(row: dict, out_root, arm: str = ARM, manifest_row: dict | None = None, gt_pose: bool = True, qa_gate_dir=None, shared: bool = True, identity_tol: dict | None = None) -> dict:
    """Automatic QA of one scene's two captures.  Returns a record whose `ok` is true iff every gate passed; `reasons` lists the failures (never silently dropped).
    `identity_tol` (None = bit-for-bit, the production rule; {"rel", "abs"} = float64 round-off accepted, amendment B19) applies to the pose_identity and sensor_identity checks only and is recorded in the record
    (`identity_tolerance`), with `identity_exact` = whether the bit-for-bit rule would have passed as well (None when the T2 scan is absent)."""
    sid = row["sid"]
    stock_scan = Path(row["stock_root"]) / "scans" / sid
    arm_scan = Path(out_root) / arm / "scans" / sid
    res: dict = {"sid": sid, "arm": arm, "recipe": row.get("recipe") or "v1", "checks": {}}
    ch = res["checks"]

    def run(name, fn):
        try:
            ch[name] = fn()
        except Exception as e:      # noqa: BLE001
            ch[name] = {"ok": False, "problems": [f"check crashed: {type(e).__name__}: {e}"], "trace": traceback.format_exc()[-600:]}

    STOCK_CHECKS = ("error_rows_stock", "files_stock", "gt_pose_stock")
    ch["error_rows_stock"] = check_error_rows(out_root, arm, sid, manifest_row) if manifest_row is not None else {"ok": True, "problems": [], "note": "no manifest row"}
    run("files_stock", lambda: check_files(stock_scan, N_STOCK))
    if gt_pose:
        run("gt_pose_stock", lambda: check_gt_pose(stock_scan))
    if not (arm_scan / "gt.json").exists():
        ch["t2_scan_present"] = {"ok": False, "problems": [dead_reason(out_root, arm, sid) or "no T2 scan"]}
        ch["error_rows_t2"] = check_error_rows(out_root, arm, sid)
    else:
        ch["t2_scan_present"] = {"ok": True, "problems": []}
        run("error_rows_t2", lambda: check_error_rows(out_root, arm, sid))
        run("files_t2", lambda: check_files(arm_scan, N_STOCK + N_LOW))
        sg, ag = read_json(stock_scan / "gt.json"), read_json(arm_scan / "gt.json")
        ss, at = read_json(Path(row["stock_root"]) / "specs" / sid / "spec.json"), read_json(Path(out_root) / arm / "specs" / sid / "spec.json")
        run("pose_identity", lambda: check_pose_identity(stock_scan, arm_scan, ss, at, tol=identity_tol))
        run("sensor_identity", lambda: check_sensor_identity(sg, ag, tol=identity_tol))
        run("provenance", lambda: check_provenance(ag, sg))
        if shared and ch["files_stock"]["ok"] and ch["files_t2"]["ok"]:
            run("shared_frames", lambda: shared_frame_stats(stock_scan, arm_scan))
        if gt_pose:
            run("gt_pose_t2", lambda: check_gt_pose(arm_scan))
        if qa_gate_dir is not None:
            def gate():
                f = next((q for q in (Path(qa_gate_dir) / f"qa_{sid}.json", Path(qa_gate_dir) / f"{sid}.json") if q.exists()), Path(qa_gate_dir) / f"qa_{sid}.json")
                if not f.exists():
                    return {"ok": False, "problems": ["synth.qa_gate has not run on the T2 scan"]}
                q = read_json(f)
                st = q.get("status") or q.get("verdict")
                return {"ok": st != "fail", "status": st, "problems": [] if st != "fail" else [f"synth.qa_gate on the T2 scan: {q.get('failed')}"], "warned": q.get("warned")}
            run("qa_gate_t2", gate)
    res["reasons"] = [f"{k}: {p}" for k, v in ch.items() if not v.get("ok") for p in (v.get("problems") or ["failed"])]
    res["stock_ok"] = all(ch[k].get("ok") for k in STOCK_CHECKS if k in ch)
    res["t2_ok"] = all(v.get("ok") for k, v in ch.items() if k not in STOCK_CHECKS)
    res["ok"] = bool(res["stock_ok"] and res["t2_ok"])
    res["identity_tolerance"] = identity_tol
    idc = [ch.get(k) for k in ("pose_identity", "sensor_identity")]
    res["identity_exact"] = bool(all(c.get("exact") for c in idc)) if all(isinstance(c, dict) and "exact" in c for c in idc) else None
    return res


# ------------------------------------------------------------------------------------------------------------------------ validation on NON-sealed scenes
def compare_scans(a, b, n: int | None = None) -> dict:
    """Numeric difference of two scans over their first `n` frames (all frames when None; both scans must have them): per channel the max absolute difference.  Used for the adapted path against an
    existing scan of the same scene (DEV) and for the shared 24 frames of a stock / T2 sensor variant pair.  Channels a scan does not have (variant scans share RGB / masks by symlink) are compared as is."""
    import numpy as np
    from PIL import Image
    a, b = Path(a), Path(b)
    ra, rb = read_jsonl(a / "frames.jsonl"), read_jsonl(b / "frames.jsonl")
    m = min(len(ra), len(rb)) if n is None else n
    strip = lambda rows: [{k: v for k, v in r.items() if k != "index"} for r in rows[:m]]       # noqa: E731
    out: dict = {"n_frames": [len(ra), len(rb)], "n_compared": m, "records_equal": _same(strip(ra), strip(rb))}
    if n is None and len(ra) != len(rb) or min(len(ra), len(rb)) < m:
        return out
    mx = {k: 0.0 for k in ("depth", "smooth_depth", "depth_clean")}
    conf_px = mask_px = 0
    rgb_max = 0.0
    for i in range(m):
        fa, fb = frame_paths(a, i), frame_paths(b, i)
        for k in mx:
            mx[k] = max(mx[k], float(np.abs(np.fromfile(fa[k], "<f4") - np.fromfile(fb[k], "<f4")).max()))
        conf_px += int((np.fromfile(fa["conf"], np.uint8) != np.fromfile(fb["conf"], np.uint8)).sum())
        with Image.open(fa["mask"]) as x, Image.open(fb["mask"]) as y:
            mask_px += int((np.asarray(x) != np.asarray(y)).sum())
        with Image.open(fa["rgb"]) as x, Image.open(fb["rgb"]) as y:
            rgb_max = max(rgb_max, float(np.abs(np.asarray(x.convert("RGB"), np.int16) - np.asarray(y.convert("RGB"), np.int16)).max()))
    ga, gb = read_json(a / "gt.json"), read_json(b / "gt.json")
    out.update({f"max_abs_diff_{k}": v for k, v in mx.items()}, conf_px_diff=conf_px, mask_px_diff=mask_px, rgb_max_abs_diff=rgb_max,
               gt_same_keys_equal=all(_same(ga.get(k), gb.get(k)) for k in GT_SAME_KEYS if k != "lidar_params"), lidar_params_equal=_same(ga.get("lidar_params"), gb.get("lidar_params")),
               items_equal=_same(ga.get("items"), gb.get("items")))
    return out


def compare_specs(a: dict, b: dict) -> dict:
    """Camera path and low-ring record of two composed specs of the same scene and arm: must be identical (poses bit for bit, frame layout = the generator's record without clutter bookkeeping)."""
    import numpy as np
    ca, cb = np.array(a["camera"]["c2w"], float), np.array(b["camera"]["c2w"], float)
    la, lb = a.get("lowring") or {}, b.get("lowring") or {}
    return {"n_frames": [int(ca.shape[0]), int(cb.shape[0])], "c2w_equal": bool(ca.shape == cb.shape and np.array_equal(ca, cb)), "timestamps_equal": a["camera"]["timestamps"] == b["camera"]["timestamps"],
            "lowring_record_equal": _same(la, lb), "items_equal": _same(a.get("items"), b.get("items"))}


def validate_row(row: dict, out_root, ref_t2_root=None, var_root=None) -> dict:
    """Validation of the adapted path on ONE non-sealed scene (rows mode only): T0 re-render vs the stock scan (strict: clean depth <= 1e-4 m, masks identical, exported poses identical; plus the noisy
    channels), the full T2 QA, and for a DEV scene the comparison with the existing low-ring T2 scan.  No pictures are made here (contact sheets of NON-sealed scenes come from eval.lowring_qa --sheet)."""
    from eval import lowring_qa
    sid = row["sid"]
    if is_confirm_sid(sid):
        raise ValueError(f"{sid} is a sealed CONFIRM id")
    res: dict = {"sid": sid, "pool": row.get("pool"), "recipe": row.get("recipe") or "v1"}
    stock = Path(row["stock_root"]) / "scans" / sid
    t0 = Path(out_root) / "T0" / "scans" / sid
    if (t0 / "gt.json").exists():
        res["t0_vs_stock"] = lowring_qa.compare_stock(t0, stock)
        res["t0_vs_stock"]["noisy"] = shared_frame_stats(stock, t0)
        res["t0_provenance"] = {k: (read_json(t0 / "gt.json").get("provenance") or {}).get("lowring", {}).get(k) for k in ("camera_replay_equals_stock", "recipe_equals_settled", "n_frames")}
    if (Path(out_root) / "T2" / "scans" / sid / "gt.json").exists():
        q = qa_scene(row, out_root, "T2", None, gt_pose=True)
        res["t2_qa"] = {"ok": q["ok"], "reasons": q["reasons"], "checks": {k: {kk: vv for kk, vv in v.items() if kk not in ("trace",)} for k, v in q["checks"].items()}}
        if ref_t2_root:
            ref = Path(ref_t2_root) / "scans" / sid
            if (ref / "gt.json").exists():
                res["t2_vs_existing_lowring_t2"] = {"scan": compare_scans(Path(out_root) / "T2" / "scans" / sid, ref),
                                                   "spec": compare_specs(read_json(Path(out_root) / "T2" / "specs" / sid / "spec.json"), read_json(Path(ref_t2_root) / "specs" / sid / "spec.json"))}
        if var_root:
            res["variants"] = {}
            for v in ("v3b_nom", "v3b_high"):
                a, b = variant_dir(var_root, v, "stock", sid), variant_dir(var_root, v, "T2", sid)
                if (a / "gt.json").exists() and (b / "gt.json").exists():
                    res["variants"][v] = {"shared_24_frames": compare_scans(b, a, N_STOCK), "n_frames_t2_variant": len(list((b / "depth").glob("*.f32")))}
    return res


# ------------------------------------------------------------------------------------------------------------------------ variants
def variant_dir(var_root, variant: str, label: str, sid: str) -> Path:
    return Path(var_root) / variant / label / sid


def make_variants(gen_root, label: str, sids: list[str], var_root, variants: list[str], delete_raw: bool = False, log=print) -> dict:
    """lidar_v3b variants (docs/LIDAR_SIM_V3.md sections 8-12) of the scans of `gen_root` from the kept render-resolution raw frames: depth / smooth_depth / conf / clean depth are re-simulated, RGB, GT
    and exported poses are shared (symlinks).  Same call as eval.lidarsim_make (seed 0: the sensor parameters and the persistent bias field depend on [seed, scene number] only, so the stock and T2
    variants carry the same ones).  Skips existing variants; `delete_raw` removes gen_root/raw/<sid> when every variant of the scene exists (never use it on the nightgen2 root)."""
    from eval.lidarsim_make import VARIANTS
    from eval.lidarsim_refinalize import build
    gen_root = Path(gen_root)
    out = {"made": [], "skipped": [], "failed": {}}
    for sid in sids:
        for v in variants:
            o = variant_dir(var_root, v, label, sid)
            if (o / "gt.json").exists():
                out["skipped"].append((sid, v))
                continue
            preset, sets = VARIANTS[v]
            t = time.time()
            os.environ.pop("LIDAR_V3_PRESET", None)
            if preset:
                os.environ["LIDAR_V3_PRESET"] = preset
            try:
                o.parent.mkdir(parents=True, exist_ok=True)
                build(gen_root / "scans" / sid, gen_root / "raw" / sid, o, seed=0, sets=sets)
                out["made"].append((sid, v))
                log(sid, v, f"{time.time() - t:.0f}s")
            except Exception as e:      # noqa: BLE001
                out["failed"][f"{sid}:{v}"] = f"{type(e).__name__}: {e}"
                log(sid, v, "FAILED", out["failed"][f"{sid}:{v}"])
            finally:
                os.environ.pop("LIDAR_V3_PRESET", None)
        if delete_raw and all((variant_dir(var_root, v, label, sid) / "gt.json").exists() for v in variants):
            shutil.rmtree(gen_root / "raw" / sid, ignore_errors=True)
    return out


def link_stock_variants(var_root, sids: list[str], variants=("v3b_nom", "v3b_high"), nightgen2_var: str | None = None) -> dict:
    """var/<variant>/stock/<sid> -> the variant the generation chain made ($S/nightgen2/var/<variant>/<sid>: v3b_nom for every accepted scene, v3b_high for the accepted PLATE scenes of CONFIRM and val),
    so the stock and T2 variants share one layout.  Read-only on the chain's tree; a variant it has not made (yet) is listed under `missing`."""
    base = Path(nightgen2_var).parent if nightgen2_var else Path(f"{NG2}/var")
    made: dict = {}
    missing: dict = {}
    for v in variants:
        made[v], missing[v] = [], []
        for sid in sids:
            dst = variant_dir(var_root, v, "stock", sid)
            if dst.exists() or dst.is_symlink():
                continue
            src = base / v / sid
            if not (src / "gt.json").exists():
                missing[v].append(sid)
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.symlink_to(src)
            made[v].append(sid)
    return {"linked": made, "missing": missing}


def variant_status(var_root, sids: list[str], variants=("v3b_nom", "v3b_high"), labels=("stock", "T2"), n_frames=None) -> dict:
    """Per (variant, label): scenes with a complete variant scan (gt.json + n frames) and, per variant, the scenes whose stock and T2 variants carry identical `lidar_params`."""
    out: dict = {}
    for v in variants:
        for lab in labels:
            have = []
            for s in sids:
                d = variant_dir(var_root, v, lab, s)
                if (d / "gt.json").exists():
                    want = (n_frames or {}).get(lab)
                    if want is None or len(list((d / "depth").glob("*.f32"))) == want:
                        have.append(s)
            out[f"{v}/{lab}"] = have
        same, differ = [], []
        for s in sids:
            a, b = variant_dir(var_root, v, "stock", s) / "gt.json", variant_dir(var_root, v, "T2", s) / "gt.json"
            if a.exists() and b.exists():
                (same if _same(read_json(a).get("lidar_params"), read_json(b).get("lidar_params")) else differ).append(s)
        out[f"{v}/lidar_params_equal"] = same
        out[f"{v}/lidar_params_differ"] = differ
    return out


# ------------------------------------------------------------------------------------------------------------------------ lists
def family_status(row: dict) -> str:
    items = row.get("items") or []
    nf = sum(1 for it in items if it.get("family_fresh"))
    return "fresh_only" if items and nf == len(items) else ("seen_only" if nf == 0 else "mixed")


def _quant(v: list[float]) -> dict | None:
    if not v:
        return None
    a = sorted(v)
    q = lambda f: a[min(len(a) - 1, int(f * (len(a) - 1) + 0.5))]      # noqa: E731
    return {"n": len(a), "min": a[0], "p25": q(0.25), "median": q(0.5), "p75": q(0.75), "max": a[-1]}


def capture_pair_stats(qa_records: list[dict]) -> dict:
    """Properties of the capture PAIR (stock vs T2) summarized over the scenes whose QA JSON has them: how different the shared 24 frames are (noisy depth, confidence, RGB, exposure) and the simulated pose drift of
    the two captures.  Numbers about the sensor simulation, not about any method or accuracy; they say what could bias a later comparison of the two captures."""
    sh = [q["checks"]["shared_frames"] for q in qa_records if "shared_frames" in q.get("checks", {}) and "luminance_ratio_t2_over_stock_mean" in q["checks"]["shared_frames"]]
    gp = [(q.get("checks", {}).get("gt_pose_stock", {}), q.get("checks", {}).get("gt_pose_t2", {})) for q in qa_records]
    return {"n_scenes": len(sh),
            "luminance_ratio_t2_over_stock_scene_mean": _quant([x["luminance_ratio_t2_over_stock_mean"] for x in sh]),
            "luminance_ratio_frame_min": _quant([x["luminance_ratio_min"] for x in sh]), "luminance_ratio_frame_max": _quant([x["luminance_ratio_max"] for x in sh]),
            "noisy_depth_px_diff_share": _quant([x["noisy_depth_px_diff_share_mean"] for x in sh]), "conf_px_diff_share": _quant([x["conf_px_diff_share_mean"] for x in sh]),
            "rgb_mean_abs_diff": _quant([x["rgb_mean_abs_diff_mean"] for x in sh]),
            "clean_depth_worst_px_share_gt_1mm": _quant([x["clean_depth_worst_px_share_gt_1mm"] for x in sh]), "mask_worst_diff_px": _quant([x["mask_worst_diff_px"] for x in sh]),
            "drift_t_mm_median_stock": _quant([a["drift_t_mm_med"] for a, b in gp if "drift_t_mm_med" in a]), "drift_t_mm_median_t2": _quant([b["drift_t_mm_med"] for a, b in gp if "drift_t_mm_med" in b]),
            "drift_rot_deg_median_stock": _quant([a["drift_rot_deg_med"] for a, b in gp if "drift_rot_deg_med" in a]), "drift_rot_deg_median_t2": _quant([b["drift_rot_deg_med"] for a, b in gp if "drift_rot_deg_med" in b])}


META_ITEM_KEYS = ("id", "mesh", "category", "family", "family_fresh", "mesh_in_old_pool", "mass_suspect", "pool_status", "volume_source")      # volume_source (mesh_weld | mesh_repaired_meshfix) feeds sensitivity row S8 (docs/CONFIRM_PREREG.md section 5)


def scene_meta(row: dict) -> dict:
    """Per-scene / per-item metadata for the pre-registration's sensitivity rows (docs/CONFIRM_PREREG.md section 5), copied from the nightgen2 manifest row of the accepted attempt: recipe (v1 / v2),
    per item family, family_fresh (held-out family none of whose meshes was in the old 51-mesh pool), mesh_in_old_pool (that mesh itself was), mass_suspect (weight out of line with its category).
    Metadata only: no image, no method output."""
    items = row.get("items") or []
    return {"recipe": row.get("recipe_requested") or row.get("recipe") or "v1", "attempt": int(row.get("attempt", 0)), "stratum": row.get("stratum"), "layout": row.get("layout"),
            "family_status": family_status(row), "n_items": len(items), "n_fresh_items": sum(bool(it.get("family_fresh")) for it in items),
            "fresh_item_share": (sum(bool(it.get("family_fresh")) for it in items) / len(items)) if items else None, "any_mass_suspect": any(bool(it.get("mass_suspect")) for it in items),
            "any_mesh_in_old_pool": any(bool(it.get("mesh_in_old_pool")) for it in items), "items": [{k: it.get(k) for k in META_ITEM_KEYS} for it in items]}


def join_check(acc: list[dict], pool_index: dict | None = None, families: dict | None = None) -> dict:
    """The join of the manifest items to the pool index and to the family table, checked on the accepted scenes.  Keys: manifest `items[].mesh` == pool_v2_index.jsonl `id` (its `category` must equal the
    item's `category`, its `mass_suspect` the item's); manifest `items[].family` == `eval.poolwide_split.unit_of(category)` and families.json[family]['fresh'] == the item's `family_fresh`."""
    out: dict = {"n_items": 0, "mesh_not_in_pool_index": [], "category_mismatch": [], "mass_suspect_mismatch": [], "family_not_in_table": [], "family_fresh_mismatch": [], "family_unit_mismatch": []}
    unit_of = None
    if families is not None:
        try:
            from eval.poolwide_split import unit_of      # noqa: F811
        except Exception:      # noqa: BLE001
            unit_of = None
    for r in acc:
        for it in r.get("items") or []:
            out["n_items"] += 1
            tag = f"{r['scene']}#{it.get('id')}"
            if pool_index is not None:
                p = pool_index.get(it.get("mesh"))
                if p is None:
                    out["mesh_not_in_pool_index"].append(tag)
                else:
                    if p.get("category") != it.get("category"):
                        out["category_mismatch"].append(tag)
                    if bool(p.get("mass_suspect")) != bool(it.get("mass_suspect")):
                        out["mass_suspect_mismatch"].append(tag)
            if families is not None:
                f = families.get(it.get("family"))
                if f is None:
                    out["family_not_in_table"].append(tag)
                elif bool(f.get("fresh")) != bool(it.get("family_fresh")):
                    out["family_fresh_mismatch"].append(tag)
                if unit_of is not None and unit_of(it.get("category")) != it.get("family"):
                    out["family_unit_mismatch"].append(tag)
    out["ok"] = not any(out[k] for k in out if isinstance(out[k], list))
    out["checked_against"] = [k for k, v in (("pool_v2_index", pool_index), ("families.json", families)) if v is not None]
    return out


def failed_gates(q: dict) -> list[str]:
    """Names of the failed synth.qa_gate checks recorded in a QA record (`checks.qa_gate_t2.problems`: "synth.qa_gate on the T2 scan: ['E2_near_plane', ...]"); sorted, empty when none."""
    out: list[str] = []
    for p in (((q.get("checks") or {}).get("qa_gate_t2") or {}).get("problems") or []):
        if "synth.qa_gate" in p and "[" in p:
            out += re.findall(r"'([^']+)'", p[p.index("["):])
    return sorted(set(out))


def failure_class(q: dict | None, dead: bool = False) -> str:
    """pass | e2_only (stock capture passes, the T2 capture fails ONLY the synth.qa_gate check E2_near_plane) | e2_plus_other (E2 and another reason) | no_t2_scan | render_failed (dead, no QA record) | other |
    pending (no QA record, not dead).  A function of the QA record only."""
    if q is None:
        return "render_failed" if dead else "pending"
    if q.get("ok"):
        return "pass"
    if ((q.get("checks") or {}).get("t2_scan_present") or {}).get("ok") is False:
        return "no_t2_scan"
    gates, reasons = failed_gates(q), q.get("reasons") or []
    if E2_GATE in gates and q.get("stock_ok"):
        return "e2_only" if gates == [E2_GATE] and len(reasons) == 1 else "e2_plus_other"
    return "other"


LOW_CAMERA_NOTE = ("The QA output (synth.qa_gate E2: depth_clean_min_m, depth_noisy_min_m, cam_to_gt_min_m) and the nightgen2 manifest / plan record neither WHICH object the low camera came close to (food item, distractor, "
                   "table object, plate) nor any object height, so the failure rate is reported by recipe, layout, stratum and item count only; the scene itself was not opened to find out.")
PRIMARY_STATEMENT = ("The primary list (confirm_plates_both.txt) is CONDITIONAL ON A CLEAR LOW-RING PATH: a scene is in it only when its T2 capture passes every synth.qa_gate check, including E2_near_plane (no frame whose "
                     "nearest visible geometry is closer than 0.06 m to the camera), and its stock capture passes too.  Scenes with something close to the low camera path are under-represented in it.  The rule "
                     "concerns camera geometry only, was fixed before any CONFIRM scene was rendered and uses no outcome.")


def failure_breakdown(acc: list[dict], qa_by_sid: dict, dead_sids: set) -> dict:
    """Failure rate of the accepted plate CONFIRM scenes that have a verdict (QA record or dead marker), overall and by recipe / layout / stratum / item count (manifest metadata of the accepted attempt)."""
    cls = {r["scene"]: failure_class(qa_by_sid.get(r["scene"]), r["scene"] in dead_sids) for r in acc}
    judged = {s: c for s, c in cls.items() if c != "pending"}

    def group(keyfn) -> dict:
        g: dict = {}
        for r in acc:
            c = cls[r["scene"]]
            if c == "pending":
                continue
            d = g.setdefault(str(keyfn(r)), {"n": 0, "fail": 0, "e2_only": 0})
            d["n"] += 1
            d["fail"] += c != "pass"
            d["e2_only"] += c == "e2_only"
        for d in g.values():
            d["fail_rate"] = round(d["fail"] / d["n"], 4) if d["n"] else None
        return {k: g[k] for k in sorted(g, key=lambda k: (len(k), k))}
    n, nf = len(judged), sum(c != "pass" for c in judged.values())
    return {"definition": "scenes with a verdict = accepted plate CONFIRM scenes with a QA record or a dead marker; fail = anything but pass (both captures must pass every gate)",
            "n_with_verdict": n, "n_pass": n - nf, "n_fail": nf, "fail_rate": round(nf / n, 4) if n else None, "classes": dict(sorted(Counter(judged.values()).items())),
            "e2_only_scenes": sorted(s for s, c in cls.items() if c == "e2_only"),
            "by_recipe": group(lambda r: r.get("recipe_requested") or r.get("recipe") or "v1"), "by_layout": group(lambda r: r.get("layout")),
            "by_stratum": group(lambda r: r.get("stratum")), "by_n_items": group(lambda r: r.get("n_items", len(r.get("items") or []))),
            "low_camera_object_identity_recorded": False, "low_camera_note": LOW_CAMERA_NOTE, "primary_list_statement": PRIMARY_STATEMENT}


def per_frame_clean_min(scan) -> list:
    """Smallest finite positive noise-free depth (m) of every frame of a scan (gt/depth_clean/*.f32, frame order): the quantity synth.qa_gate E2 grades, one number per frame.  Numbers only."""
    import numpy as np
    out = []
    for f in sorted((Path(scan) / "gt" / "depth_clean").glob("*.f32")):
        a = np.fromfile(f, dtype="<f4")
        a = a[np.isfinite(a) & (a > 0)]
        out.append(float(a.min()) if a.size else None)
    return out


def e2only_txt(sm: dict) -> str:
    """confirm_plates_e2only.txt in the audit sealing kit's format (eval.frozen_seal.read_e2only): one line per scene, `scene<TAB>frame,frame`, the offending LOW frame positions (0-based, in the 32-frame T2 scan, 24-31),
    ascending, scenes ascending.  A scene without an offending low frame cannot be written (the kit refuses a line without indices): it is listed in the JSON (`scenes_without_offending_low_frame`)."""
    out = []
    for s in sorted(sm["scenes"]):
        low = sorted(o["frame"] for o in sm["scenes"][s]["offending_frames"] if o["kind"] == "low_frame")
        if low:
            out.append(f"{s}\t{','.join(str(i) for i in low)}\n")
    return "".join(out)


def e2only_scenes(acc: list[dict], qa_dir, out_root, arm: str = ARM, gate_dir=None, n_stock: int = N_STOCK, identity_tol: dict | None = None) -> tuple[list[str], dict]:
    """The scenes whose stock capture passes and whose T2 capture fails ONLY synth.qa_gate E2_near_plane (a pre-registered sensitivity analysis later removes the offending low frames; the scenes stay sealed
    like the rest), with the frames below the E2 fail threshold and each frame's minimum noise-free depth.  Inputs: the QA records, the per-frame depth minima of the T2 scan; deterministic."""
    qa_dir = Path(qa_dir)
    scenes: dict = {}
    digest_in: list[str] = []
    for r in acc:
        sid = r["scene"]
        f = qa_dir / f"{sid}.json"
        if not f.exists():
            continue
        q = json.loads(f.read_text())
        check_qa_tolerance(q, identity_tol)
        if failure_class(q) != "e2_only":
            continue
        mins = per_frame_clean_min(Path(out_root) / arm / "scans" / sid)
        off = [{"frame": i, "file": f"{i:06d}", "kind": "shared_stock_frame" if i < n_stock else "low_frame", "min_clean_depth_m": m} for i, m in enumerate(mins) if m is not None and m < E2_FAIL_M]
        gate_min = None
        if gate_dir and (Path(gate_dir) / f"{sid}.json").exists():
            g = json.loads((Path(gate_dir) / f"{sid}.json").read_text())
            gate_min = (((g.get("checks") or {}).get(E2_GATE)) or {}).get("depth_clean_min_m")
        valid = [m for m in mins if m is not None]
        scenes[sid] = {"recipe": r.get("recipe_requested") or r.get("recipe") or "v1", "layout": r.get("layout"), "n_items": r.get("n_items", len(r.get("items") or [])), "stratum": r.get("stratum"),
                       "n_frames": len(mins), "scene_min_clean_depth_m": min(valid) if valid else None, "gate_depth_clean_min_m": gate_min,
                       "gate_min_matches_frames": (gate_min is not None and bool(valid) and abs(gate_min - min(valid)) < 1e-6), "n_offending_frames": len(off),
                       "n_offending_low_frames": sum(o["kind"] == "low_frame" for o in off), "offending_frames": off}
        digest_in.append(sha256_text(f.read_text()) + ":" + ",".join(f"{o['frame']}={o['min_clean_depth_m']!r}" for o in off))
    ids = sorted(scenes)
    summary = {"identity_tolerance": identity_tol,
               "definition": f"stock capture passes (stock_ok) and the T2 capture fails ONLY synth.qa_gate {E2_GATE} (its only QA reason); offending frame = a frame of the T2 scan whose smallest noise-free depth "
                             f"(gt/depth_clean, finite, > 0) is below {E2_FAIL_M} m, the gate's fail threshold; the frame index is the position in the 32-frame T2 scan (0-23 shared stock frames, 24-31 the low frames)",
               "threshold_m": E2_FAIL_M, "n_scenes": len(ids), "scenes_without_offending_frame": [s for s in ids if not scenes[s]["n_offending_frames"]],
               "scenes_without_offending_low_frame": [s for s in ids if not scenes[s]["n_offending_low_frames"]],
               "scenes_with_offending_shared_frame": [s for s in ids if scenes[s]["n_offending_frames"] > scenes[s]["n_offending_low_frames"]],
               "gate_min_mismatch": [s for s in ids if not scenes[s]["gate_min_matches_frames"]], "inputs_digest": sha256_text("\n".join(sorted(digest_in))), "scenes": {s: scenes[s] for s in ids}}
    return ids, summary


def build_lists(manifest_rows: list[dict], qa_dir, out_root, var_root=None, arm: str = ARM, ng2_list: list[str] | None = None, pool_index: dict | None = None, families: dict | None = None,
                identity_tol: dict | None = None) -> tuple[list[str], dict]:
    """The scene list (accepted PLATE CONFIRM scenes whose stock and T2 captures both pass QA, sorted) and the summary.  A pure function of the manifest and the QA JSONs: no clock, no randomness.
    `identity_tol` is the identity tolerance the list is built with (None = bit for bit); every QA record must have been made with exactly that tolerance (`check_qa_tolerance`), so a list can never mix rules."""
    acc = accepted_plate_confirm(manifest_rows)
    qa_dir = Path(qa_dir)
    both, failures, pending, qa_bytes, qa_recs = [], {}, [], [], []
    stock_ok = t2_ok = n_qa = 0
    for r in acc:
        sid = r["scene"]
        f = qa_dir / f"{sid}.json"
        if f.exists():
            raw = f.read_text()
            qa_bytes.append(sha256_text(raw))
            q = json.loads(raw)
            check_qa_tolerance(q, identity_tol)
            qa_recs.append(q)
            n_qa += 1
            stock_ok += bool(q.get("stock_ok"))
            t2_ok += bool(q.get("t2_ok"))
            if q.get("ok"):
                both.append(sid)
            else:
                failures[sid] = q.get("reasons") or ["QA failed"]
        elif dead_path(out_root, arm, sid).exists():
            failures[sid] = [dead_reason(out_root, arm, sid)]
        else:
            pending.append(sid)
    both = sorted(both)
    by_recipe = Counter((r.get("recipe_requested") or r.get("recipe") or "v1") for r in acc if r["scene"] in set(both))
    by_status = Counter(family_status(r) for r in acc if r["scene"] in set(both))
    fam_items: Counter = Counter()
    fam_fresh: dict[str, bool] = {}
    n_fresh = n_seen = 0
    for r in acc:
        if r["scene"] not in set(both):
            continue
        for it in r.get("items") or []:
            fam_items[it["family"]] += 1
            fam_fresh[it["family"]] = bool(it.get("family_fresh"))
            n_fresh += bool(it.get("family_fresh"))
            n_seen += not it.get("family_fresh")
    digest = sha256_text("\n".join(f"{r['scene']}:{r.get('attempt', 0)}:{r.get('seed_arg')}" for r in acc) + "\n--\n" + "\n".join(sorted(qa_bytes)))
    summary = {
        "arm": arm, "n_accepted_plate_confirm": len(acc), "n_qa_run": n_qa,
        "n_both_pass": len(both), "n_stock_pass": stock_ok, "n_t2_pass": t2_ok, "n_failed": len(failures), "n_pending": len(pending),
        "by_recipe": {k: by_recipe.get(k, 0) for k in ("v1", "v2")},
        "by_family_status": {"scenes": {k: by_status.get(k, 0) for k in ("fresh_only", "mixed", "seen_only")}, "items": {"fresh_family": n_fresh, "seen_family": n_seen},
                             "items_by_family": {f: {"items": c, "fresh": fam_fresh[f]} for f, c in sorted(fam_items.items())}},
        "failures": {k: failures[k] for k in sorted(failures)}, "pending": sorted(pending), "inputs_digest": digest}
    bset = set(both)
    summary["capture_pair_stats"] = capture_pair_stats([q for q in qa_recs if q.get("sid") in bset])
    summary["sensitivity_counts"] = {"scenes_any_mass_suspect": sum(1 for r in acc if r["scene"] in bset and scene_meta(r)["any_mass_suspect"]),
                                     "scenes_any_mesh_in_old_pool": sum(1 for r in acc if r["scene"] in bset and scene_meta(r)["any_mesh_in_old_pool"]),
                                     "items_mass_suspect": sum(bool(it.get("mass_suspect")) for r in acc if r["scene"] in bset for it in r.get("items") or []),
                                     "items_mesh_in_old_pool": sum(bool(it.get("mesh_in_old_pool")) for r in acc if r["scene"] in bset for it in r.get("items") or []), "n_items": n_fresh + n_seen}
    qa_by = {q["sid"]: q for q in qa_recs}
    summary["identity_tolerance"] = identity_tol
    summary["identity"] = {"in_list_exact": sum(1 for s_ in both if qa_by[s_].get("identity_exact") is True), "in_list_roundoff_only": sum(1 for s_ in both if qa_by[s_].get("identity_exact") is False),
                           "in_list_unknown": sum(1 for s_ in both if qa_by[s_].get("identity_exact") is None), "roundoff_only_scenes": sorted(s_ for s_ in both if qa_by[s_].get("identity_exact") is False)}
    summary["scenes"] = {r["scene"]: {**scene_meta(r), "in_both_list": r["scene"] in bset, "identity_exact": (qa_by[r["scene"]].get("identity_exact") if r["scene"] in qa_by else None)} for r in acc}
    summary["join"] = {"manifest_items.mesh": "pool_v2_index.jsonl id", "manifest_items.family": "eval.poolwide_split.unit_of(category) (families.json key)", "manifest_items.family_fresh": "families.json[family].fresh",
                       "manifest_items.mesh_in_old_pool": "mesh id in the old 51-mesh pool (poolwide_ng2_manifest)", "manifest_items.mass_suspect": "pool_v2_index.jsonl mass_suspect"}
    summary["join_check"] = join_check(acc, pool_index, families)
    dead_sids = {r["scene"] for r in acc if dead_path(out_root, arm, r["scene"]).exists()}
    summary["failure_breakdown"] = failure_breakdown(acc, qa_by, dead_sids)
    summary["failure_detail"] = {sid: {"class": failure_class(qa_by.get(sid), sid in dead_sids), "stock_ok": (qa_by[sid].get("stock_ok") if sid in qa_by else None),
                                       "t2_ok": (qa_by[sid].get("t2_ok") if sid in qa_by else None), "dead": sid in dead_sids} for sid in sorted(failures)}
    if ng2_list is not None:       # the generation chain's own list of accepted plate CONFIRM scenes (lists/confirm_plate_accepted.txt): same definition, so the sets must agree (it is refreshed every ~15 min: small lags are normal)
        mine, theirs = {r["scene"] for r in acc}, set(ng2_list)
        summary["cross_check_ng2_list"] = {"n_chain_list": len(theirs), "only_in_manifest_rule": sorted(mine - theirs), "only_in_chain_list": sorted(theirs - mine)}
    if var_root is not None:
        vs = variant_status(var_root, both)
        summary["sensor_variants"] = {k: len(v) for k, v in vs.items()}
        summary["sensor_variants_missing"] = {k: sorted(set(both) - set(v)) for k, v in vs.items() if k.endswith(("/stock", "/T2"))}
    return both, summary


def summary_markdown(sm: dict) -> str:
    """The counts of the summary JSON as a small markdown report (what docs/CONFIRM_CAPTURE.md section 6 quotes)."""
    L = [f"# CONFIRM capture, arm {sm['arm']}: counts (generated by `eval.confirmcap lists`; inputs digest `{sm['inputs_digest'][:16]}`)", "",
         f"* accepted plate CONFIRM scenes in the manifest: **{sm['n_accepted_plate_confirm']}**; QA run on {sm['n_qa_run']}; stock capture passes {sm['n_stock_pass']}, T2 capture passes {sm['n_t2_pass']}; **both pass: {sm['n_both_pass']}**; failed {sm['n_failed']}; pending (no T2 scan yet) {sm['n_pending']}",
         f"* by recipe (scenes with both captures): v1 {sm['by_recipe']['v1']}, v2 {sm['by_recipe']['v2']}",
         "* by family status (scenes with both captures): " + ", ".join(f"{k} {v}" for k, v in sm["by_family_status"]["scenes"].items()) + "; items in fresh held-out families " + str(sm["by_family_status"]["items"]["fresh_family"]) + ", in seen families " + str(sm["by_family_status"]["items"]["seen_family"]),
         "* sensitivity counts: " + ", ".join(f"{k} {v}" for k, v in sm["sensitivity_counts"].items())]
    if "identity_tolerance" in sm:
        t, i = sm["identity_tolerance"], sm.get("identity") or {}
        L.append("* identity checks (stock vs T2 shared frames): " + (f"float64 round-off accepted (relative {t['rel']:g}, absolute {t['abs']:g})" if t else "bit for bit (tolerance 0)")
                 + f"; scenes in the list that are bit-identical {i.get('in_list_exact')}, within round-off only {i.get('in_list_roundoff_only')}, unknown {i.get('in_list_unknown')}")
    if "sensor_variants" in sm:
        L.append("* sensor variants present for the scenes in the list: " + ", ".join(f"{k} {v}" for k, v in sorted(sm["sensor_variants"].items())))
    if "cross_check_ng2_list" in sm:
        c = sm["cross_check_ng2_list"]
        L.append(f"* cross-check with the chain's accepted-plate list: {c['n_chain_list']} in the chain list, only in my rule {len(c['only_in_manifest_rule'])}, only in the chain list {len(c['only_in_chain_list'])}")
    jc = sm.get("join_check") or {}
    L.append(f"* metadata join check ({', '.join(jc.get('checked_against', [])) or 'none'}): {'ok' if jc.get('ok') else 'MISMATCHES ' + str({k: len(v) for k, v in jc.items() if isinstance(v, list) and v})}, {jc.get('n_items')} items")
    cp = sm.get("capture_pair_stats") or {}
    if cp.get("n_scenes"):
        f = lambda d: f"median {d['median']:.4g} (min {d['min']:.4g}, max {d['max']:.4g})" if d else "n/a"       # noqa: E731
        L += ["", f"## Capture pair (stock vs T2, shared 24 frames; {cp['n_scenes']} scenes)", "", f"* luminance ratio T2 / stock, scene mean: {f(cp['luminance_ratio_t2_over_stock_scene_mean'])}",
              f"* noisy-depth pixels differing by > 0.1 mm: {f(cp['noisy_depth_px_diff_share'])}; confidence pixels differing: {f(cp['conf_px_diff_share'])}; RGB mean abs difference (grey levels): {f(cp['rgb_mean_abs_diff'])}",
              f"* simulated pose drift, median per scan: stock {f(cp['drift_t_mm_median_stock'])} mm, T2 {f(cp['drift_t_mm_median_t2'])} mm; rotation stock {f(cp['drift_rot_deg_median_stock'])} deg, T2 {f(cp['drift_rot_deg_median_t2'])} deg"]
    fb = sm.get("failure_breakdown")
    if fb:
        L += ["", "## Failure rate (scenes with a verdict)", "", f"* overall: {fb['n_fail']} of {fb['n_with_verdict']} fail ({100 * (fb['fail_rate'] or 0):.1f} %); classes {fb['classes']}"]
        for name in ("by_recipe", "by_layout", "by_stratum", "by_n_items"):
            L.append(f"* {name.replace('_', ' ')}: " + "; ".join(f"{k}: {v['fail']} of {v['n']} ({100 * (v['fail_rate'] or 0):.1f} %, E2 only {v['e2_only']})" for k, v in fb[name].items()))
        L += ["* " + fb["low_camera_note"], "", "**" + fb["primary_list_statement"] + "**"]
    if sm["failures"]:
        L += ["", "## Failures (scene: reasons)", ""] + [f"* {k}: {'; '.join(v)[:400]}" for k, v in sm["failures"].items()]
    if sm["pending"]:
        L += ["", f"## Pending (no T2 scan yet): {len(sm['pending'])} scenes", "", ", ".join(sm["pending"][:60]) + (" ..." if len(sm["pending"]) > 60 else "")]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------------------------ CLI
def _load_rows(a) -> list[dict]:
    if getattr(a, "rows", None):
        rows = read_rows(a.rows)
        bad = [r["sid"] for r in rows if is_confirm_sid(r["sid"])]
        if bad:
            raise SystemExit(f"REFUSED: {bad[:3]} are CONFIRM scene ids; the validation path never touches the sealed set")
        return rows
    return rows_from_manifest(read_jsonl(a.manifest))


def _manifest_by_sid(path) -> dict:
    return {r["scene"]: r for r in accepted_plate_confirm(read_jsonl(path))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    def src(p):
        g = p.add_mutually_exclusive_group()
        g.add_argument("--manifest", default=f"{NG2}/manifest.jsonl")
        g.add_argument("--rows", default=None, help="validation job table (non-sealed scenes only)")

    p = sp.add_parser("rows"); p.add_argument("--manifest", default=f"{NG2}/manifest.jsonl"); p.add_argument("--out", default=None)
    p = sp.add_parser("claim"); src(p); p.add_argument("--out", required=True); p.add_argument("--arms", default=ARM); p.add_argument("--job", default="manual")
    p = sp.add_parser("cmd"); p.add_argument("--row", required=True); p.add_argument("--arm", default=ARM); p.add_argument("--out", required=True); p.add_argument("--code", required=True)
    p.add_argument("--blender", default=f"{P}/blender/blender-4.2.1-linux-x64"); p.add_argument("--no-keep-raw", action="store_true"); p.add_argument("--settle-only", action="store_true")
    p = sp.add_parser("finish"); p.add_argument("--sid", required=True); p.add_argument("--arm", default=ARM); p.add_argument("--out", required=True); p.add_argument("--rc", type=int, required=True)
    p.add_argument("--max-fails", type=int, default=MAX_FAILS)
    p = sp.add_parser("qa"); src(p); p.add_argument("--out", required=True); p.add_argument("--arm", default=ARM); p.add_argument("--qa-dir", default=None); p.add_argument("--workers", type=int, default=1)
    p.add_argument("--no-gt-pose", action="store_true"); p.add_argument("--gate-dir", default=None, help="synth.qa_gate per-scene JSONs of the T2 scans"); p.add_argument("--sid", action="append", default=[])
    p.add_argument("--identity-tol-rel", type=float, default=None, help="identity checks accept float64 round-off: relative tolerance (amendment B19; give both tolerances or neither = bit for bit)")
    p.add_argument("--identity-tol-abs", type=float, default=None, help="absolute tolerance in the quantity's own unit (metres / dimensionless)")
    p = sp.add_parser("variants"); p.add_argument("--gen", required=True); p.add_argument("--label", required=True); p.add_argument("--scenes", required=True); p.add_argument("--out", required=True)
    p.add_argument("--variants", default="v3b_nom,v3b_high"); p.add_argument("--shard", default="0/1"); p.add_argument("--delete-raw", action="store_true")
    p.add_argument("--link-stock", action="store_true", help="instead of rendering: link the generation chain's own stock variants into OUT/var/<variant>/stock/<sid> (label must be 'stock')")
    p = sp.add_parser("lists"); p.add_argument("--manifest", default=f"{NG2}/manifest.jsonl"); p.add_argument("--out", required=True); p.add_argument("--qa-dir", default=None); p.add_argument("--dest", required=True)
    p.add_argument("--var", default=None); p.add_argument("--arm", default=ARM); p.add_argument("--ng2-list", default=None, help="the chain's lists/confirm_plate_accepted.txt (cross-check)")
    p.add_argument("--pool-index", default=None, help="pool_v2_index.jsonl (join check)"); p.add_argument("--families", default=None, help="plan/families.json (join check)")
    p.add_argument("--identity-tol-rel", type=float, default=None, help="the identity tolerance the QA records must have been made with (refuses a mismatch); neither = bit for bit")
    p.add_argument("--identity-tol-abs", type=float, default=None)
    p = sp.add_parser("e2only"); p.add_argument("--manifest", default=f"{NG2}/manifest.jsonl"); p.add_argument("--out", required=True); p.add_argument("--qa-dir", default=None); p.add_argument("--gate-dir", default=None)
    p.add_argument("--dest", required=True); p.add_argument("--arm", default=ARM)
    p.add_argument("--identity-tol-rel", type=float, default=None, help="the identity tolerance the QA records must have been made with (refuses a mismatch); neither = bit for bit")
    p.add_argument("--identity-tol-abs", type=float, default=None)
    p = sp.add_parser("retry-dead"); p.add_argument("--out", required=True); p.add_argument("--arm", default=None)
    p = sp.add_parser("validate"); p.add_argument("--rows", required=True); p.add_argument("--out", required=True); p.add_argument("--json", required=True)
    p.add_argument("--ref-t2", default=None, help="root of existing low-ring T2 scans (DEV: $S/lowring/arms/T2)"); p.add_argument("--var", default=None, help="variant root (var/<variant>/<stock|T2>/<sid>)")
    a = ap.parse_args(argv)

    if a.cmd == "rows":
        txt = "".join(format_row(r) + "\n" for r in rows_from_manifest(read_jsonl(a.manifest)))
        Path(a.out).write_text(txt) if a.out else sys.stdout.write(txt)
        return 0
    if a.cmd == "claim":
        rows = _load_rows(a)
        got = claim_next(rows, a.out, a.arms.split(), a.job)
        if got is None:
            return 1
        print(format_row(got[0]) + "\t" + got[1])
        return 0
    if a.cmd == "cmd":
        row = parse_row(a.row)
        sys.stdout.write("\0".join(render_args(row, a.arm, a.out, a.code, a.blender, keep_raw=not a.no_keep_raw, settle_only=a.settle_only)) + "\0")
        return 0
    if a.cmd == "finish":
        print(finish(a.out, a.arm, a.sid, a.rc, a.max_fails))
        return 0
    if a.cmd == "validate":
        rows = _load_rows(argparse.Namespace(rows=a.rows, manifest=None))
        res = [validate_row(r, a.out, a.ref_t2, a.var) for r in rows]
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(res, indent=1, default=float))
        for r in res:
            t0 = r.get("t0_vs_stock") or {}
            print(r["sid"], "T0 reproduces" if t0.get("reproduces") else ("T0 " + str({k: t0.get(k) for k in ("depth_clean_max_abs_diff_m", "mask_diff_pixels")}) if t0 else "no T0"),
                  "| T2 QA", "PASS" if (r.get("t2_qa") or {}).get("ok") else ("FAIL " + "; ".join((r.get("t2_qa") or {}).get("reasons", ["none"])[:2]) if r.get("t2_qa") else "no T2"))
        return 0
    if a.cmd == "retry-dead":
        print(retry_dead(a.out, a.arm), "dead markers cleared")
        return 0
    if a.cmd in ("qa", "lists", "e2only"):
        try:
            itol = make_tol(a.identity_tol_rel, a.identity_tol_abs)
        except ValueError as e:
            raise SystemExit(f"REFUSED: {e}")
    if a.cmd == "qa":
        rows = _load_rows(a)
        if a.sid:
            rows = [r for r in rows if r["sid"] in set(a.sid)]
        mrows = _manifest_by_sid(a.manifest) if getattr(a, "manifest", None) and not a.rows else {}
        qd = Path(a.qa_dir or f"{a.out}/qa")
        qd.mkdir(parents=True, exist_ok=True)
        todo = [r for r in rows if (Path(a.out) / a.arm / "scans" / r["sid"] / "gt.json").exists() or dead_path(a.out, a.arm, r["sid"]).exists()]

        def one(r):
            q = qa_scene(r, a.out, a.arm, mrows.get(r["sid"]), gt_pose=not a.no_gt_pose, qa_gate_dir=a.gate_dir, identity_tol=itol)
            (qd / f"{r['sid']}.json").write_text(json.dumps(q, indent=1, sort_keys=True, default=float))
            return r["sid"], q["ok"], q["reasons"][:2]
        if a.workers > 1:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(a.workers) as ex:
                res = list(ex.map(one, todo))
        else:
            res = [one(r) for r in todo]
        for sid, ok, why in res:
            print(sid, "PASS" if ok else "FAIL " + " | ".join(why))
        print(f"{len(res)} scenes checked, {sum(1 for _, ok, _ in res if ok)} pass")
        return 0
    if a.cmd == "variants":
        ids = [s.strip() for s in open(a.scenes) if s.strip()]
        i, n = map(int, a.shard.split("/"))
        ids = [s for k, s in enumerate(ids) if k % n == i]
        if a.link_stock:
            r = link_stock_variants(a.out, ids, tuple(a.variants.split(",")))
            print({v: f"{len(r['linked'][v])} linked, {len(r['missing'][v])} missing" for v in r["linked"]})
            return 0
        r = make_variants(a.gen, a.label, ids, a.out, a.variants.split(","), delete_raw=a.delete_raw, log=lambda *x: print(*x, flush=True))
        print(f"made {len(r['made'])}, skipped {len(r['skipped'])}, failed {len(r['failed'])}")
        return 0 if not r["failed"] else 2
    if a.cmd == "e2only":
        ids, sm = e2only_scenes(accepted_plate_confirm(read_jsonl(a.manifest)), a.qa_dir or f"{a.out}/qa", a.out, a.arm, a.gate_dir, identity_tol=itol)
        d = Path(a.dest)
        d.mkdir(parents=True, exist_ok=True)
        (d / "confirm_plates_e2only.txt").write_text(e2only_txt(sm))
        (d / "confirm_plates_e2only.json").write_text(json.dumps(sm, indent=1, sort_keys=True) + "\n")
        print(f"{len(ids)} scenes fail only {E2_GATE} (stock passes); without an offending frame: {len(sm['scenes_without_offending_frame'])} (low frame: {len(sm['scenes_without_offending_low_frame'])}), with an offending shared frame: {len(sm['scenes_with_offending_shared_frame'])}, gate minimum differs from the frame minima: {len(sm['gate_min_mismatch'])}")
        return 0
    if a.cmd == "lists":
        ng2 = [x.strip() for x in open(a.ng2_list) if x.strip()] if a.ng2_list and Path(a.ng2_list).exists() else None
        pidx = {r["id"]: r for r in read_jsonl(a.pool_index)} if a.pool_index and Path(a.pool_index).exists() else None
        fam = read_json(a.families) if a.families and Path(a.families).exists() else None
        both, summary = build_lists(read_jsonl(a.manifest), a.qa_dir or f"{a.out}/qa", a.out, a.var, a.arm, ng2, pidx, fam, identity_tol=itol)
        d = Path(a.dest)
        d.mkdir(parents=True, exist_ok=True)
        (d / "confirm_plates_both.txt").write_text("".join(s + "\n" for s in both))
        (d / "confirmcap_summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
        (d / "confirmcap_summary.md").write_text(summary_markdown(summary))
        print(f"{len(both)} scenes with both captures passing; failures {summary['n_failed']}, pending {summary['n_pending']}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
