"""Frame subsampling of a scan folder for the real session (track MAIN/realsub; docs/REAL_SUBSAMPLE.md).  New file; the step itself uses the standard library only (numpy is used, when present, for the
descriptive trajectory record in subsample.json; nothing is selected from it).

    positions       --scan DIR --n N [--phase P]                          the positions (0-based, frames.jsonl order) and source indices that would be kept
    derive          --scan DIR --out DIR --n N [--phase P] [--force]       one derived scan folder
    derive-session  --validated V.json --scans-root D --out ROOT --n N     every valid scan of a validated session that has a folder (what run_session.sh --subsample calls)
    derive-finished --scans-root D --out ROOT --n N                        every FINISHED scan folder (meta.json has savedFrames) under D (what the early upload calls; needs no sheets)
    variants        --scans DIR [DIR ...] --ns 48,96,128 --phases 3 --out ROOT [--index FILE]    the measurement of docs/REAL_SUBSAMPLE.md: one folder per (scan, N, phase), named <scan>__n<NNN>_p<k>
    manifest        --dir D [--out FILE]                                    sha256 and size of every file under D (to compare two derived trees byte for byte)

The rule ("even_time_v1").  N frames are chosen EVENLY IN TIME over the whole scan, the first and the last frame kept: target times t0 + k (t1 - t0) / (N - 1), k = 0 .. N-1, and for each target the
frame nearest in time (ties: the earlier one); where two targets would take the same frame (a scan with very uneven frame times, N close to the frame count) the order is kept and the later one
moves to the next free position.  It is deterministic and looks at nothing but the frame timestamps of frames.jsonl (the position is used as the time when the timestamps are unusable, and
the record says so).  A scan with N or fewer frames is kept whole.

Why in TIME, and not by pose, coverage or image content: the guided scan is a steep orbit followed by the low ring, in that order, so each phase of the scan is a contiguous stretch of time.
Sampling evenly in time gives every stretch its share of the N frames in proportion to its duration: the proportion of low-ring frames of the full scan is kept BY CONSTRUCTION (to within one
frame), with no look at poses, coverage or images, so nothing can be tuned to a result.  (With a steady frame rate this is the same as even spacing in frame index; in time it also holds when
ARKit dropped frames.)  The record in subsample.json states the share of frames below LOW_RING_ELEV_DEG elevation in the full scan and in the kept frames, as a check, not as an input.

The derived folder is a scan folder of its own: frames renumbered 000000 ..., frames.jsonl with the kept rows (poses, intrinsics, tracking state, timestamps unchanged; `index` renumbered, the original
in `sourceIndex`), rgb/ depth/ conf/ of the kept frames only, meta.json with `savedFrames` = the kept count and a `subsample` block, the coverage summary of the full scan carried over UNCHANGED and
marked in that block as computed on the full scan (it describes what the guide saw during the whole scan, not the kept frames), the voxel map of the full scan when there is one, and subsample.json
(the list of the kept frame indices and where they came from).  smooth_depth/ is not copied (the pipeline never reads it and the upload leaves it out).  The source folder is only read.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
import os
import shutil
import sys
from pathlib import Path

RULE = "even_time_v1"
SCHEMA = "realsession_subsample_v1"
MARKER = "subsample.json"
MIN_SPACING = 1.5                 # frames between grid points below which phase offsets would choose almost the same frames
LOW_RING_ELEV_DEG = 35.0          # descriptive only: a camera below this elevation above the horizontal plane through the look-at point counts as the low ring (steep orbit 45-70 deg, low ring about 20 deg)
SUBDIRS = (("rgb", "jpg", True), ("depth", "f32", True), ("conf", "u8", False))     # (folder, extension, required)
EXIT_ERRORS, EXIT_DISK = 2, 3


class SubsampleError(Exception):
    """A scan that cannot be derived (unfinished, a frame without image or depth, a folder that is not ours in the way)."""


class DiskSpaceError(SubsampleError):
    """Not enough free disk for the derived folders."""


# ----------------------------------------------------------------------------------------------------------------------------
# The rule
# ----------------------------------------------------------------------------------------------------------------------------

def time_axis(times: list[float]) -> tuple[list[float], str]:
    """The time of each frame: the timestamps when they are finite, non-decreasing and span a positive duration, else the frame position (uniform frame rate assumed)."""
    ok = len(times) >= 2 and all(isinstance(t, (int, float)) and math.isfinite(t) for t in times) and times[-1] > times[0] and all(b >= a for a, b in zip(times, times[1:]))
    return (list(times), "timestamp") if ok else (list(range(len(times))), "position")


def _nearest(t: list[float], tau: float) -> int:
    j = bisect.bisect_left(t, tau)
    if j <= 0:
        return 0
    if j >= len(t):
        return len(t) - 1
    return j - 1 if tau - t[j - 1] <= t[j] - tau else j          # a tie goes to the earlier frame


# WHY EVEN IN TIME.  A guided scan is a steep orbit followed by the low ring, in that order, so each phase of the scan is a contiguous stretch of time.  Spacing the N kept frames evenly in TIME gives every
# stretch its share of the N frames in proportion to its duration: the proportion of low-ring frames of the full scan is therefore kept BY CONSTRUCTION (to within one frame), without looking at poses, coverage
# or images, so there is no threshold or criterion that could be tuned to a result.  (Spacing by frame index would give the same only for a steady frame rate; spacing by azimuth, elevation or coverage would
# need a rule someone could adjust.)  tests/test_realsession_subsample.py::test_low_ring_share_is_kept_by_construction builds a scan whose last quarter is the low ring, with and without a dropout of frames.
def select_positions(times: list[float], n: int, phase: float = 0.0) -> list[int]:
    """Positions (0-based, in frames.jsonl order) of the n frames kept out of len(times): evenly in time, first and last kept (phase 0 = the rule).  `phase` in [0, 1) shifts the grid by that
    fraction of one grid step (clipped at the end of the scan): a measurement device (docs/REAL_SUBSAMPLE.md), not part of the rule.  n >= len(times): every frame."""
    f = len(times)
    if n < 2:
        raise ValueError("n must be at least 2 (the first and the last frame are kept)")
    if not 0.0 <= phase < 1.0:
        raise ValueError("phase must be in [0, 1)")
    if n >= f:
        return list(range(f))
    t, _ = time_axis(times)
    t0, t1 = t[0], t[-1]
    step = (t1 - t0) / (n - 1)
    pos = []
    for k in range(n):
        tau = t0 + (k + phase) * step
        if k == 0 and phase == 0.0:
            p = 0
        elif (k == n - 1 and phase == 0.0) or tau >= t1:
            p = f - 1
        else:
            p = _nearest(t, tau)
        pos.append(p)
    for k in range(1, n):                                           # strictly increasing ...
        pos[k] = max(pos[k], pos[k - 1] + 1)
    pos[n - 1] = min(pos[n - 1], f - 1)
    for k in range(n - 2, -1, -1):                                  # ... and with room for the frames after it
        pos[k] = min(pos[k], pos[k + 1] - 1)
    return pos


def grid_spacing_frames(n_frames: int, n: int) -> float:
    """Mean number of frames between two kept frames."""
    return (n_frames - 1) / (n - 1) if n >= 2 else float("inf")


def phases_for(n_frames: int, n: int, phases: int = 3, min_spacing: float = MIN_SPACING) -> list[float]:
    """The phase offsets to measure: phases evenly spread over one grid step, or [0.0] when N covers the scan or the grid spacing is below `min_spacing` frames."""
    if n >= n_frames or grid_spacing_frames(n_frames, n) < min_spacing:
        return [0.0]
    return [p / phases for p in range(phases)]


# ----------------------------------------------------------------------------------------------------------------------------
# Reading a scan
# ----------------------------------------------------------------------------------------------------------------------------

def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def read_rows(scan: Path) -> list[dict]:
    rows = []
    with (scan / "frames.jsonl").open() as f:
        for ln in f:
            ln = ln.strip()
            if ln:
                rows.append(json.loads(ln))
    return rows


def read_meta(scan: Path) -> dict:
    return json.loads((scan / "meta.json").read_text())


def is_finished(scan: Path) -> bool:
    """A scan folder the app finished writing: meta.json has savedFrames (the same test as the early upload)."""
    try:
        return isinstance(read_meta(scan).get("savedFrames"), int)
    except (OSError, ValueError):
        return False


def _frame_files(scan: Path, index: int, smooth: bool = False):
    name = f"{index:06d}"
    for sub, ext, required in SUBDIRS + ((("smooth_depth", "f32", False),) if smooth else ()):
        yield sub, ext, required, scan / sub / f"{name}.{ext}"


def _times(rows: list[dict]) -> list[float]:
    """The timestamp of each row (NaN where a row has none: the rule then falls back to the position as the time)."""
    return [float(r["timestamp"]) if isinstance(r.get("timestamp"), (int, float)) and not isinstance(r.get("timestamp"), bool) else float("nan") for r in rows]


def kept_bytes(scan: Path, rows: list[dict], positions: list[int]) -> int:
    """Bytes of the files a derived folder holds for these frames (the upload size, the two small json files estimated)."""
    tot = 0
    for p in positions:
        for _sub, _ext, _req, path in _frame_files(scan, rows[p]["index"]):
            try:
                tot += path.stat().st_size
            except OSError:
                pass
    try:
        tot += (scan / "meta.json").stat().st_size + int((scan / "frames.jsonl").stat().st_size * len(positions) / max(1, len(rows)))
    except OSError:
        pass
    return tot


# ----------------------------------------------------------------------------------------------------------------------------
# Descriptive trajectory record (numpy, optional): the share of low-ring frames, the azimuth swept per kept frame, the median step
# ----------------------------------------------------------------------------------------------------------------------------

def trajectory_record(rows: list[dict], positions: list[int]) -> dict | None:
    try:
        import numpy as np
    except ImportError:
        return None
    try:
        good = [r for r in rows if r.get("trackingState") == "normal"] or rows
        T = np.array([r["transform"] for r in rows], float)
        Tg = np.array([r["transform"] for r in good], float)
        C, D = T[:, :3, 3], -T[:, :3, 2]                                       # ARKit camera looks along -Z
        Cg, Dg = Tg[:, :3, 3], -Tg[:, :3, 2]
        A, b = np.zeros((3, 3)), np.zeros(3)
        for c, d in zip(Cg, Dg):                                                # the point nearest to all optical axes (foodscan look_at)
            P = np.eye(3) - np.outer(d, d)
            A += P
            b += P @ c
        X = np.linalg.solve(A, b)
        r = C - X
        dist = np.maximum(np.linalg.norm(r, axis=1), 1e-9)
        elev = np.degrees(np.arcsin(np.clip(r[:, 1] / dist, -1, 1)))
        az = np.unwrap(np.arctan2(r[:, 2], r[:, 0]))
        u = r / dist[:, None]

        def med_step(ix) -> float:
            v = u[ix]
            return float(np.degrees(np.median(np.arccos(np.clip((v[1:] * v[:-1]).sum(1), -1.0, 1.0))))) if len(ix) > 2 else float("nan")

        full = list(range(len(rows)))
        low = elev < LOW_RING_ELEV_DEG
        arc = float(np.degrees(az.max() - az.min()))
        return {"low_ring_threshold_deg": LOW_RING_ELEV_DEG, "low_ring_share_full": round(float(low.mean()), 4), "low_ring_share_kept": round(float(low[positions].mean()), 4),
                "elevation_deg_full": [round(float(np.percentile(elev, q)), 1) for q in (0, 50, 100)], "azimuth_arc_deg_full": round(arc, 1),
                "azimuth_deg_per_kept_frame": round(arc / max(1, len(positions) - 1), 2), "median_step_deg_full": round(med_step(full), 3), "median_step_deg_kept": round(med_step(positions), 3)}
    except (np.linalg.LinAlgError, KeyError, ValueError, IndexError):
        return None


# ----------------------------------------------------------------------------------------------------------------------------
# Deriving a folder
# ----------------------------------------------------------------------------------------------------------------------------

def _dump_meta(meta: dict) -> str:
    return json.dumps(meta, indent=2, sort_keys=True, separators=(",", " : ")) + "\n"          # the layout the app's own JSON encoder writes


def _expected_record(src: Path, rows: list[dict], n: int, phase: float, positions: list[int]) -> dict:
    return {"schema": SCHEMA, "rule": RULE, "n_requested": n, "phase": phase, "source_scan": src.name, "source_frames": len(rows), "n_kept": len(positions),
            "source_frames_sha256": _sha256(src / "frames.jsonl"), "source_meta_sha256": _sha256(src / "meta.json")}


def _is_done(dst: Path, expect: dict) -> dict | None:
    """The record of an existing derived folder when it matches `expect` and holds every file it lists; else None."""
    try:
        rec = json.loads((dst / MARKER).read_text())
    except (OSError, ValueError):
        return None
    if any(rec.get(k) != v for k, v in expect.items()):
        return None
    n = rec.get("n_kept", -1)
    try:
        if sum(1 for ln in (dst / "frames.jsonl").read_text().splitlines() if ln.strip()) != n:
            return None
        for sub, ext, required in SUBDIRS:
            have = len(list((dst / sub).glob(f"*.{ext}"))) if (dst / sub).is_dir() else 0
            if required and have != n:
                return None
    except OSError:
        return None
    return rec


def derive(src: str | Path, dst: str | Path, n: int, phase: float = 0.0, force: bool = False, copy_voxels: bool = True, check_disk: bool = True) -> dict:
    """Write the derived scan folder `dst` (N frames chosen by the rule) from `src`; returns its record (subsample.json).  Idempotent: a folder that matches is left alone (record["status"] =
    "unchanged"), a stale one of ours is replaced, a folder without our marker is never touched.  The folder appears atomically (written next to it, then renamed)."""
    src, dst = Path(src), Path(dst)
    if not (src / "meta.json").is_file() or not (src / "frames.jsonl").is_file():
        raise SubsampleError(f"{src}: no meta.json / frames.jsonl")
    meta = read_meta(src)
    if not isinstance(meta.get("savedFrames"), int):
        raise SubsampleError(f"{src}: meta.json has no savedFrames (the scan was not finished)")
    rows = read_rows(src)
    if not rows:
        raise SubsampleError(f"{src}: frames.jsonl is empty")
    times = _times(rows)
    positions = select_positions(times, n, phase)
    _, axis = time_axis(times)
    expect = _expected_record(src, rows, n, phase, positions)
    if not force:
        rec = _is_done(dst, expect)
        if rec is not None:
            return {**rec, "status": "unchanged"}
    if dst.exists() and not (dst / MARKER).is_file():
        raise SubsampleError(f"{dst} exists and is not a derived folder (no {MARKER}); not replaced")
    for p in positions:                                                         # a kept frame must have its image and depth
        for sub, _ext, required, path in _frame_files(src, rows[p]["index"]):
            if required and not path.is_file():
                raise SubsampleError(f"{src}: frame {rows[p]['index']} has no {sub} file ({path.name}); the scan is incomplete")
    need = kept_bytes(src, rows, positions) + (((src / "coverage_voxels.bin").stat().st_size) if copy_voxels and (src / "coverage_voxels.bin").is_file() else 0)
    if check_disk:
        os.makedirs(dst.parent, exist_ok=True)
        free = shutil.disk_usage(dst.parent).free
        if free < need * 1.1 + (256 << 20):
            raise DiskSpaceError(f"{dst.parent}: {free / 2 ** 30:.1f} GB free, {need / 2 ** 30:.2f} GB needed for {dst.name}")
    part = dst.parent / f".{dst.name}.part"
    shutil.rmtree(part, ignore_errors=True)
    part.mkdir(parents=True)
    try:
        for sub, _ext, _req in SUBDIRS:
            (part / sub).mkdir()
        lines, missing_optional = [], 0
        for k, p in enumerate(positions):
            r = rows[p]
            s = r["index"]
            for sub, ext, required, path in _frame_files(src, s):
                if path.is_file():
                    shutil.copyfile(path, part / sub / f"{k:06d}.{ext}")
                else:
                    missing_optional += 1
            row = {**{key: v for key, v in r.items() if key != "index"}, "index": k, "sourceIndex": s}
            lines.append(json.dumps(row, separators=(",", ":")))
        (part / "frames.jsonl").write_text("\n".join(lines) + "\n")
        traj = trajectory_record(rows, positions)
        rec = {**expect, "status": "derived", "time_axis": axis, "source_saved_frames": meta["savedFrames"],
               "grid_spacing_frames": round(grid_spacing_frames(len(rows), n), 3) if n < len(rows) else 1.0, "missing_optional_files": missing_optional,
               "kept_position": positions, "kept_source_index": [rows[p]["index"] for p in positions], "kept_timestamp": [times[p] for p in positions],
               "coverage": "carried over unchanged from the full scan (meta.json key coverage, computed there on all source_frames frames); it does not describe the kept frames",
               "trajectory": traj, "warnings": [] if meta["savedFrames"] == len(rows) else [f"meta.json savedFrames {meta['savedFrames']} differs from the {len(rows)} rows of frames.jsonl"]}
        if copy_voxels and (src / "coverage_voxels.bin").is_file():
            shutil.copyfile(src / "coverage_voxels.bin", part / "coverage_voxels.bin")
        m2 = dict(meta)
        m2["savedFrames"] = len(positions)
        m2["subsample"] = {"schema": SCHEMA, "rule": RULE, "n_requested": n, "n_kept": len(positions), "phase": phase, "source_scan": src.name, "source_frames": len(rows),
                           "coverage": rec["coverage"], "kept_list": MARKER}
        (part / "meta.json").write_text(_dump_meta(m2))
        (part / MARKER).write_text(json.dumps({k: v for k, v in rec.items() if k != "status"}, indent=1) + "\n")
        if dst.exists():
            shutil.rmtree(dst)
        os.replace(part, dst)
    except BaseException:
        shutil.rmtree(part, ignore_errors=True)
        raise
    rec["bytes"] = scan_bytes(dst)
    return rec


def scan_bytes(folder: Path) -> int:
    """Bytes the upload sends for a scan folder (everything except smooth_depth/ and coverage_voxels.bin, as run_session.sh)."""
    tot = 0
    for dp, dn, fns in os.walk(folder):
        if "smooth_depth" in dn:
            dn.remove("smooth_depth")
        for fn in fns:
            if fn != "coverage_voxels.bin":
                tot += os.path.getsize(os.path.join(dp, fn))
    return tot


def derive_many(jobs: list[tuple[Path, Path]], n: int, phase: float = 0.0, log=print) -> dict:
    """Derive several scans (list of (source folder, derived folder)); one disk check for all of them; a scan that cannot be derived is reported and skipped (the others go on)."""
    todo = []
    need = 0
    for src, dst in jobs:
        try:
            rows = read_rows(src)
            pos = select_positions(_times(rows), n, phase) if rows else []
            if _is_done(dst, _expected_record(src, rows, n, phase, pos)) is None:
                need += kept_bytes(src, rows, pos) + (((src / "coverage_voxels.bin").stat().st_size) if (src / "coverage_voxels.bin").is_file() else 0)
        except (OSError, ValueError, SubsampleError):
            pass
        todo.append((src, dst))
    if todo:
        os.makedirs(todo[0][1].parent, exist_ok=True)
        free = shutil.disk_usage(todo[0][1].parent).free
        if free < need * 1.2 + (1 << 30):
            raise DiskSpaceError(f"{todo[0][1].parent}: {free / 2 ** 30:.1f} GB free, about {need / 2 ** 30:.2f} GB needed for the derived folders (1.2 x + 1 GB margin)")
    out = {"derived": [], "unchanged": [], "errors": [], "bytes": 0, "source_frames": 0, "kept_frames": 0}
    for src, dst in todo:
        try:
            rec = derive(src, dst, n, phase, check_disk=False)
        except (SubsampleError, OSError, ValueError, KeyError) as e:
            out["errors"].append({"scan": src.name, "error": f"{type(e).__name__}: {e}"})
            log(f"derive {src.name}: FAILED: {e}")
            continue
        out["unchanged" if rec["status"] == "unchanged" else "derived"].append(src.name)
        out["bytes"] += scan_bytes(dst)
        out["source_frames"] += rec["source_frames"]
        out["kept_frames"] += rec["n_kept"]
        log(f"derive {src.name}: {rec['status']}, {rec['n_kept']} of {rec['source_frames']} frames, {scan_bytes(dst) / 2 ** 20:.0f} MB")
    return out


def derive_session(validated: dict, scans_root: Path, out_root: Path, n: int, log=print) -> dict:
    """The valid scans of a validated session (eval.realsession_sheet.validate_session output) that have a folder under scans_root; same folder names under out_root."""
    jobs = [(Path(scans_root) / s["scan_folder"], Path(out_root) / s["scan_folder"]) for s in validated["scans"]
            if s.get("valid") and (Path(scans_root) / s["scan_folder"] / "meta.json").is_file()]
    return derive_many(jobs, n, 0.0, log)


def derive_finished(scans_root: Path, out_root: Path, n: int, log=print) -> dict:
    jobs = [(d, Path(out_root) / d.name) for d in sorted(Path(scans_root).iterdir()) if d.is_dir() and not d.name.startswith(".") and is_finished(d)]
    return derive_many(jobs, n, 0.0, log)


def variant_name(scan: str, n: int, p: int) -> str:
    return f"{scan}__n{n:03d}_p{p}"


def variants(scans: list[Path], ns: list[int], phases: int, out_root: Path, min_spacing: float = MIN_SPACING, log=print, index_path: Path | None = None) -> list[dict]:
    """The measurement set: for each scan and N < frames, the phases the spacing allows (`phases_for`); N >= frames is the all-frame scan itself and is not written.  Returns the index (also
    written to index_path, default out_root/variants.json): folder, scan, n, phase index, phase, frames kept, bytes."""
    index = []
    for sc in scans:
        rows = read_rows(sc)
        for n in ns:
            for p, ph in enumerate(phases_for(len(rows), n, phases, min_spacing)):
                dst = Path(out_root) / variant_name(sc.name, n, p)
                rec = derive(sc, dst, n, ph)
                index.append({"folder": dst.name, "scan": sc.name, "n": n, "phase_index": p, "phase": ph, "frames": rec["n_kept"], "source_frames": rec["source_frames"], "bytes": scan_bytes(dst),
                              "status": rec["status"], "grid_spacing_frames": rec["grid_spacing_frames"], "trajectory": rec.get("trajectory")})
                log(f"variant {dst.name}: {rec['status']}, {rec['n_kept']} frames, {scan_bytes(dst) / 2 ** 20:.0f} MB")
    Path(out_root).mkdir(parents=True, exist_ok=True)
    ip = Path(index_path) if index_path else Path(out_root) / "variants.json"
    ip.parent.mkdir(parents=True, exist_ok=True)
    ip.write_text(json.dumps(index, indent=1))
    return index


def manifest(folder: Path) -> list[str]:
    """`sha256  bytes  relative path` for every file under folder, sorted: two derived trees are identical when their manifests are."""
    out = []
    for dp, _dn, fns in os.walk(folder):
        for fn in fns:
            p = Path(dp) / fn
            out.append(f"{_sha256(p)}  {p.stat().st_size}  {p.relative_to(folder).as_posix()}")
    return sorted(out, key=lambda ln: ln.split("  ", 2)[2])


# ----------------------------------------------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("positions")
    p.add_argument("--scan", type=Path, required=True)
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--phase", type=float, default=0.0)
    d = sub.add_parser("derive")
    d.add_argument("--scan", type=Path, required=True)
    d.add_argument("--out", type=Path, required=True, help="the derived folder itself")
    d.add_argument("--n", type=int, required=True)
    d.add_argument("--phase", type=float, default=0.0)
    d.add_argument("--force", action="store_true")
    s = sub.add_parser("derive-session")
    s.add_argument("--validated", type=Path, required=True)
    s.add_argument("--scans-root", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True, help="the derived root: one folder per scan, same names")
    s.add_argument("--n", type=int, required=True)
    f = sub.add_parser("derive-finished")
    f.add_argument("--scans-root", type=Path, required=True)
    f.add_argument("--out", type=Path, required=True)
    f.add_argument("--n", type=int, required=True)
    v = sub.add_parser("variants")
    v.add_argument("--scans", type=Path, nargs="+", required=True)
    v.add_argument("--ns", required=True, help="comma list, e.g. 48,96,128")
    v.add_argument("--phases", type=int, default=3)
    v.add_argument("--out", type=Path, required=True)
    v.add_argument("--index", type=Path, help="where to write the index of the variants (default OUT/variants.json; give a path outside OUT to keep OUT to scan folders)")
    m = sub.add_parser("manifest")
    m.add_argument("--dir", type=Path, required=True)
    m.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "positions":
            rows = read_rows(a.scan)
            pos = select_positions(_times(rows), a.n, a.phase)
            print(json.dumps({"frames": len(rows), "n": len(pos), "positions": pos, "source_index": [rows[q]["index"] for q in pos]}))
            return 0
        if a.cmd == "derive":
            rec = derive(a.scan, a.out, a.n, a.phase, a.force)
            print(f"{rec['status']}: {a.out} ({rec['n_kept']} of {rec['source_frames']} frames, {scan_bytes(a.out) / 2 ** 20:.0f} MB)")
            return 0
        if a.cmd in ("derive-session", "derive-finished"):
            res = (derive_session(json.loads(a.validated.read_text()), a.scans_root, a.out, a.n) if a.cmd == "derive-session" else derive_finished(a.scans_root, a.out, a.n))
            print(f"derived {len(res['derived'])}, unchanged {len(res['unchanged'])}, FAILED {len(res['errors'])}: {res['kept_frames']} of {res['source_frames']} frames, {res['bytes'] / 2 ** 20:.0f} MB to upload")
            for e in res["errors"]:
                print(f"FAILED {e['scan']}: {e['error']}")
            return 1 if res["errors"] else 0
        if a.cmd == "variants":
            idx = variants(a.scans, [int(x) for x in a.ns.split(",") if x], a.phases, a.out, index_path=a.index)
            print(f"{len(idx)} variants under {a.out}")
            return 0
        if a.cmd == "manifest":
            text = "\n".join(manifest(a.dir)) + "\n"
            if a.out:
                a.out.write_text(text)
            else:
                sys.stdout.write(text)
            return 0
    except DiskSpaceError as e:
        print(f"NOT ENOUGH DISK: {e}")
        return EXIT_DISK
    except SubsampleError as e:
        print(f"ERROR: {e}")
        return EXIT_ERRORS
    return 2


if __name__ == "__main__":
    sys.exit(main())
