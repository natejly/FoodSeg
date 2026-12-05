"""s3deasy_stock: `eval.voldial_run.run_cell` (the volume-dial harness, imported and called UNCHANGED) with the captures the SAM 3D fits of docs/S3D_EASY.md need.

    python -m eval.s3deasy_stock --cells CELLS --knobs KNOBS --out ROOT [--work DIR] [--shard i/n] [--only TAG[,TAG]] [--scenes a,b] [--split TEST --allow-test FROZEN.json]

`--split TEST` (docs/S3D_EASY.md A3.w 3 / 4, the second TEST event) runs the stock-knob TEST cells of the 28 TEST scenes through the same harness call: the harness's own TEST gate (`voldial_common.check_test_gate`) must be opened with the committed
`results/voldial/frozen.json`, a DEV cell is refused in that mode and a TEST cell in the default mode.  The cell JSONs the harness writes hold the first event's truth columns: this track neither fetches nor reads them.

For every cell of CELLS (the cells-file format of eval.voldial_common; the round-1 cells of the DEV scenes, stock knob set) the harness runs exactly as in round 1 and writes ROOT/cells/<celltag>/<scene>.json (the same
row JSON: its volumes can be compared with the collected round-1 rows, which is the identity check of the replay).  In addition, for each run_meal run of the cell (run1 = volume auto, run2 = forced carve when the stock gate
chose plane closing) ROOT/captures/<celltag>/<scene>/run<n>/ gets
    lift.npz       the run's own lift: `xyz`, `lift_label` (pipeline instance ids, 253 clutter, 254 container, 0 table)
    masks_sam/     (SAM cells) the per-frame instance label maps of the replay of the SAM 3 dump (`<frame>.png`, instances.json, concepts.json): the masks the run lifted
    cloud.npz      the fused LiDAR cloud of the run (`xyz`, `label`) and the support plane (`n`, `d`)
    caps.npz       the carve survivors of every carve-path item (eval.surfbias_run.save_caps)
    poses.npz      `index`, `T_cw` (OpenCV camera-to-world of every frame as the run's carve views were built: the in-run REFINED poses at rung B, the ground-truth poses at P and NP), `normal` (tracking normal)
    run.json       the run's items (volumes, support_local / dish records), gt_match, support / carve info, the keyword arguments of the run
Nothing under pipeline/foodscan/ is edited and no harness file is changed: the capture wraps module-level names (as eval.surfbias_run and eval.voldial_hull do) and restores them; the wrappers return exactly what
they wrap, so no volume can change (checked against round 1).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):    # the bit-reproducibility condition of the harness (docs/SURFACE_BIAS.md section 8)
    os.environ.setdefault(_v, "1")

import argparse
import json
import shutil
import time
import traceback
from pathlib import Path

import numpy as np


def _plain(v):
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    if isinstance(v, Path):
        return str(v)
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, np.ndarray):
        return v.tolist() if v.size <= 64 else f"<array {v.shape}>"
    return str(v)


def save_cloud(path: Path, cloud) -> None:
    pts, labels, plane = cloud
    np.savez_compressed(path, xyz=np.asarray(pts, np.float32), label=np.asarray(labels, np.int16), n=np.asarray(plane.normal, float), d=float(plane.d))


class Capture:
    """Context manager around ONE `run_cell` call: records, per run_meal run of the cell, the files of its work directory (lift, SAM masks), the carve / cloud capture, the poses and the run's result; `save` writes them."""

    def __init__(self, dest: Path):
        self.dest = Path(dest)
        self.runs: list[dict] = []
        self.cur: dict | None = None
        self._restore: list = []

    def __enter__(self):
        import foodscan.run_meal as RM

        from eval import voldial_run as VR
        from eval import volseg_run as V
        cap = self
        orig_one, orig_dv, orig_shutil = VR._one_run, RM.depth_views, V.shutil

        def one_run(cell, sd, kw, work, want_budget, entry=None, hull=None):
            cap.cur = {"poses": None, "lift": None, "masks": None, "kw": _plain({k: v for k, v in kw.items() if not callable(v)})}
            cap.runs.append(cap.cur)
            r, rec = orig_one(cell, sd, kw, work, want_budget, entry, hull)
            cap.cur["rec"] = rec
            cap.cur["result"] = {"items": r.get("items"), "gt_match": r.get("gt_match"), "support": r.get("support"), "frames": r.get("frames"), "volume_mode": r.get("volume")}
            return r, rec

        def dviews(scan, *a, **k):
            views = orig_dv(scan, *a, **k)
            if cap.cur is not None and cap.cur.get("poses") is None:
                cap.cur["poses"] = (np.array([f.index for f in scan.frames]), np.array([f.T_cw for f in scan.frames]), np.array([f.tracking_state == "normal" for f in scan.frames]))
            return views

        class Shim:                                                  # volseg_run.run_one deletes its work directory at the end of a run: copy what we keep first
            def __getattr__(self, name):
                return getattr(shutil, name)

            @staticmethod
            def rmtree(path, *a, **k):
                cap._on_rmtree(Path(path))
                return shutil.rmtree(path, *a, **k)

        VR._one_run, RM.depth_views, V.shutil = one_run, dviews, Shim()

        def restore():
            VR._one_run, RM.depth_views, V.shutil = orig_one, orig_dv, orig_shutil
        self._restore.append(restore)
        return self

    def __exit__(self, *exc):
        for r in self._restore:
            r()
        self._restore = []
        return False

    def _on_rmtree(self, path: Path) -> None:
        if self.cur is None:
            return
        try:
            d = self.dest / f"run{len(self.runs)}"
            lp = path / "lift.npz"
            if lp.exists():
                d.mkdir(parents=True, exist_ok=True)
                z = np.load(lp)
                np.savez_compressed(d / "lift.npz", xyz=z["xyz"], lift_label=z["lift_label"])
                self.cur["lift"] = True
            mp = path / "masks_sam"
            if mp.exists():
                d.mkdir(parents=True, exist_ok=True)
                shutil.rmtree(d / "masks_sam", ignore_errors=True)
                shutil.copytree(mp, d / "masks_sam", ignore=shutil.ignore_patterns("raw"))
                self.cur["masks"] = True
        except Exception:                                            # noqa: BLE001  never stop a run for a capture
            self.cur["capture_error"] = traceback.format_exc()[-600:]

    def save(self) -> dict:
        """Write the rest (cloud, caps, poses, run.json) next to the files `_on_rmtree` already copied; returns the list of files of every run."""
        from eval import surfbias_run as SR
        info = {"runs": len(self.runs), "files": []}
        for n, run in enumerate(self.runs, 1):
            d = self.dest / f"run{n}"
            d.mkdir(parents=True, exist_ok=True)
            rec = run.get("rec") or {}
            if run.get("lift"):
                info["files"].append(f"run{n}/lift.npz")
            if run.get("masks"):
                info["files"].append(f"run{n}/masks_sam")
            if rec.get("cloud") is not None:
                save_cloud(d / "cloud.npz", rec["cloud"])
                info["files"].append(f"run{n}/cloud.npz")
            if rec.get("caps"):
                SR.save_caps(d / "caps.npz", rec["caps"])
                info["files"].append(f"run{n}/caps.npz")
            if run.get("poses") is not None:
                idx, T, normal = run["poses"]
                np.savez_compressed(d / "poses.npz", index=idx, T_cw=T, normal=normal)
                info["files"].append(f"run{n}/poses.npz")
            (d / "run.json").write_text(json.dumps(_plain({"kw": run.get("kw"), **(run.get("result") or {}), "capture_error": run.get("capture_error")}), default=str))
        return info


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", type=Path, required=True)
    ap.add_argument("--knobs", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=None)
    ap.add_argument("--shard", default=None, help="i/n: this process takes cells i, i+n, ...")
    ap.add_argument("--only", default=None, help="comma list of celltags")
    ap.add_argument("--scenes", default=None, help="comma list of scenes")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--split", choices=("DEV", "TEST"), default="DEV",
                    help="DEV (default): the DEV cells of the main study, a TEST cell is refused.  TEST: the stock-knob cells of the second TEST event (docs/S3D_EASY.md A3 / A3.w 3 and 4); needs --allow-test, refuses a DEV cell")
    ap.add_argument("--allow-test", type=Path, default=None, help="the committed frozen-choice file that opens the harness's own TEST gate (results/voldial/frozen.json); only with --split TEST")
    a = ap.parse_args(argv)
    from eval import voldial_common as C
    from eval import voldial_run as VR
    cells = C.read_cells(a.cells)
    if a.only:
        keep = set(a.only.split(","))
        cells = [c for c in cells if c.celltag in keep]
    if a.scenes:
        keep = set(a.scenes.split(","))
        cells = [c for c in cells if c.scene in keep]
    if a.split == "DEV" and a.allow_test is not None:
        raise PermissionError("--allow-test belongs to --split TEST; a DEV run never opens the TEST gate")
    fz = C.check_test_gate(cells, a.allow_test if a.split == "TEST" else None)
    if a.split == "TEST" and (fz is None or not cells):
        raise PermissionError("--split TEST needs TEST cells and --allow-test FROZEN.json (the harness's TEST gate)")
    for c in cells:
        C.check_scene(c.scene)
        if c.split != a.split:
            raise PermissionError(f"cell {c.celltag} {c.scene} has split {c.split}: a --split {a.split} run never runs a cell of another split")
        if a.split == "TEST" and c.knob != "stock":
            raise PermissionError(f"cell {c.celltag} {c.scene} has knob set {c.knob!r}: TEST mode runs stock-knob cells only (A3.w 3)")
    knobs = VR.load_knobs(a.knobs)
    C.check_test_knobs(cells, knobs, fz)
    if a.shard:
        i, n = (int(x) for x in a.shard.split("/"))
        cells = cells[i::n]
    if a.limit:
        cells = cells[:a.limit]
    commit = os.environ.get("VD_COMMIT", "")
    work = a.work or Path(os.environ.get("VD_WORK") or os.environ.get("TMPDIR") or "/tmp") / f"s3e_{os.getpid()}"
    for c in cells:
        d = a.out / "captures" / c.celltag / c.scene
        if (d / "DONE").exists():
            continue
        t = time.time()
        with Capture(d) as cap:
            res = VR.run_cell(c, knobs, a.out / "cells", work=work, commit=commit, frozen_sha=(fz or {}).get("sha256", ""))
        if "error" in res:
            d.mkdir(parents=True, exist_ok=True)
            (d / "ERROR.json").write_text(json.dumps({"error": res["error"], "tb": res.get("tb")}))
            print(c.celltag, c.scene, "ERROR", res["error"], flush=True)
            continue
        info = cap.save()
        (d / "DONE").write_text(json.dumps({"seconds": round(time.time() - t, 1), "commit": commit, **info}))
        print(c.celltag, c.scene, f"ok {time.time() - t:.0f}s gate_used={res['gate']['used']} rows={len(res['rows'])} run2={res['has_run2']} files={len(info['files'])}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
