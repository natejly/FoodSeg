"""Scale test of the CPU cell on long scans (track MAIN/realready): how does the time of one pipeline cell grow with the number of frames?

The two real scans have 292 and 207 frames; a guided scan of the session is 900-1350 frames (60-90 s at 15 frames per second).  The sealed per-cell limit is `frozen_config.SCENE_LIMIT_S["cpu"]` = 3600 s and
a time-out is a PIPELINE FAILURE (a crash row), so the question matters.  No real long scan exists, so this builds a PSEUDO-SCAN of k x the frames of a real one: the frames are repeated (symlinks to the
original rgb / depth / conf files, the `frames.jsonl` lines repeated with a monotonic timestamp), and the SAM 3 dump and the 8B names of the original are repeated to match (the dump is replayed, no GPU).
What this does and does not measure: the per-frame work (fusing, label lifting, carving) is the real work on k x as many frames, the pose refinement works on at most 36 evenly spaced views whatever the
frame count (`pose_refine(max_views=36)`), so its cost is that of the original; the repeated frames repeat identical poses, so the geometry is the original's and the cell's result is the original's up to
the extra votes.  It is a TIMING test of the chosen arm (CAP: names + dump only; FROZEN1: also the pass-B dump and the A5 names, so A1 and its heat cloud are computed on the long scan), not a result.

    python -m eval.realsession_scaletest build --scan SCAN_DIR --dump DUMP.npz --names NAMES.json --out ROOT --k 3 [--cap RS]
    python -m eval.realsession_scaletest run --root ROOT --arm CAP --cap RS            runs the cell in a child process, prints seconds and the peak RSS of the child
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np


def build(scan: Path, dump: Path, names: Path, out: Path, k: int, cap: str = "RS", dumpb: Path | None = None, a5: Path | None = None) -> Path:
    n0 = len(list((scan / "rgb").glob("*.jpg")))
    name = f"{scan.name}_x{k}"
    sd = out / "scans" / name
    for sub, ext in (("rgb", "jpg"), ("depth", "f32"), ("conf", "u8")):
        (sd / sub).mkdir(parents=True, exist_ok=True)
        for i in range(k * n0):
            link = sd / sub / f"{i:06d}.{ext}"
            if not link.exists():
                link.symlink_to((scan / sub / f"{i % n0:06d}.{ext}").resolve())
    lines = [json.loads(ln) for ln in (scan / "frames.jsonl").read_text().splitlines() if ln.strip()]
    ts = [f.get("timestamp") for f in lines]
    span = (ts[-1] - ts[0]) + 1.0 / 15.0 if ts[0] is not None else 0.0
    with (sd / "frames.jsonl").open("w") as f:
        for i in range(k * n0):
            d = dict(lines[i % n0])
            if d.get("timestamp") is not None:
                d["timestamp"] = d["timestamp"] + (i // n0) * span
            f.write(json.dumps(d) + "\n")
    meta = json.loads((scan / "meta.json").read_text())
    meta["savedFrames"] = k * n0
    (sd / "meta.json").write_text(json.dumps(meta))
    def repeat_dump(src: Path, dst: Path) -> None:
        z = np.load(src, allow_pickle=False)
        idx = json.loads(str(z["index"]))
        arrs = {}
        frames = {}
        for i in range(k * n0):
            j = i % n0
            frames[str(i)] = idx["frames"][str(j)]
            for pi in range(len(idx["prompts"])):
                if f"s_{j}_{pi}" in z.files:
                    arrs[f"s_{i}_{pi}"] = z[f"s_{j}_{pi}"]
                    arrs[f"m_{i}_{pi}"] = z[f"m_{j}_{pi}"]
        idx["frames"] = frames
        dst.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(dst, index=np.array(json.dumps(idx)), **arrs)

    repeat_dump(dump, out / "dump" / cap / f"{name}.npz")
    if dumpb is not None and Path(dumpb).exists():                                    # the frozen chain also replays the pass-B dump and needs the A5 names of the scan
        repeat_dump(dumpb, out / "dumpb" / cap / f"{name}.npz")
    if a5 is not None and Path(a5).exists():
        (out / "a5" / cap).mkdir(parents=True, exist_ok=True)
        entry = json.loads(Path(a5).read_text()).get(scan.name, {})
        (out / "a5" / cap / "names.json").write_text(json.dumps({name: entry}))
    (out / "names8b" / cap).mkdir(parents=True, exist_ok=True)
    shutil.copy2(names, out / "names8b" / cap / f"{name}.json")
    (out / "lists").mkdir(parents=True, exist_ok=True)
    (out / "lists" / f"{cap}.txt").write_text(f"real\t{sd}\n")
    return sd


def run(root: Path, arm: str, cap: str) -> dict:
    t0 = time.time()
    p = subprocess.run([sys.executable, "-u", "-m", "eval.frozen_run", "run", "--root", str(root), "--arms", arm, "--cap", cap, "--poses", "arkit"], capture_output=True, text=True)
    sec = time.time() - t0
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024.0
    line = next((ln for ln in p.stdout.splitlines() if ln.startswith(f"run {arm} ")), p.stdout[-300:])
    return {"seconds_wall": round(sec, 1), "peak_rss_mb": round(rss, 0), "rc": p.returncode, "line": line, "stderr_tail": p.stderr[-300:] if p.returncode else ""}


def timed(args: list[str]) -> dict:
    """Run `python -u -m <args>` in a child process: wall seconds and the peak RSS of the child (the whole stage, not one cell)."""
    before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    t0 = time.time()
    p = subprocess.run([sys.executable, "-u", "-m", *args], capture_output=True, text=True)
    sec = time.time() - t0
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return {"args": " ".join(args)[:160], "seconds_wall": round(sec, 1), "peak_rss_mb": round(rss / 1024.0, 0), "rss_is_new_max": rss > before, "rc": p.returncode,
            "tail": (p.stdout.strip().splitlines() or [""])[-1][:200], "stderr_tail": p.stderr[-300:] if p.returncode else ""}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--scan", type=Path, required=True)
    b.add_argument("--dump", type=Path, required=True)
    b.add_argument("--names", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--k", type=int, required=True)
    b.add_argument("--cap", default="RS")
    b.add_argument("--dumpb", type=Path, help="the pass-B dump of the scan (needed for the arm FROZEN1)")
    b.add_argument("--a5", type=Path, help="a5/<cap>/names.json of the source root (needed for the arm FROZEN1)")
    t = sub.add_parser("time", help="time one module call in a child process: time -- eval.frozen_run prep --root R --caps RS")
    t.add_argument("args", nargs=argparse.REMAINDER)
    r = sub.add_parser("run")
    r.add_argument("--root", type=Path, required=True)
    r.add_argument("--arm", default="CAP")
    r.add_argument("--cap", default="RS")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        sd = build(a.scan, a.dump, a.names, a.out, a.k, a.cap, a.dumpb, a.a5)
        print(f"built {sd} with {a.k * len(list((a.scan / 'rgb').glob('*.jpg')))} frames")
        return 0
    if a.cmd == "time":
        res = timed([x for x in a.args if x != "--"])
        print(json.dumps(res))
        return 0 if res["rc"] == 0 else 1
    res = run(a.root, a.arm, a.cap)
    print(json.dumps(res))
    return 0 if res["rc"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
