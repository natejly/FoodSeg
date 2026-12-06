"""Height read-out of the fits on the TRUE shape (track MAIN/s3dfit, stage 1c; docs/S3D_FIT_METHODS.md section 4.  Synthetic data only).

Why this run exists.  The planner asked (stage 1c) for the bias of the fitted HEIGHT of the true shape (fitted height / true height) per noise level, with and without the silhouette term.  The rows of the frozen sweep carry
volumes, not the placement, and the height of a turned shape cannot be recovered from a volume, so the height cannot be read from them (the sweep itself is not touched and not repeated).  This run re-runs, on the 70 scenes of
block A (docs/S3D_FIT_METHODS.md 3.6; `--block B` for the confirmation later),
with the SAME observations (the bench's own `run_task`: same cameras, noise, bands, carve, start draws) and the SAME fit calls (`run_fits`), the fits

    R1 (7 parameters, no silhouette term), R1s (R1 + the silhouette term alone), R3f (R1's parametrisation + silhouette term + scale prior + guard),
    R2 (8 parameters: R1 + a vertical stretch), R2s (R2 with R3f's terms)           [R2 and R2s only in the 11 focus cells]

with the true shape, from the start t5 at pose level 0, in the 11 focus cells of the sweep plus 6 extra cells (gap 0 and gap 80 x (3 mm, band 0), (3 mm, band 2), (1 mm, band 4): the noise / band combinations that the focus
cells do not have, so that the noise and the outline erosion can be told apart), and records the height and the footprint diameter of every placed shape (`h_m`, `L_m`; the truth `h_true_m`, `L_true_m`).  The fixed
design is `H_CELLS` / `h_plan` below (committed before the run).  Identity check (`check`): V_mesh, the residual and the objective of every (scene, cell, fit) that the sweep also has must equal the sweep's row, because
the fits are deterministic: this is also a reproduction of the sweep's rows by a second run.

    PYTHONPATH=pipeline python3 -m tools.s3dfit_height_run run --out results/s3dfit/synth/height [--workers N] [--seeds 0,1,...]
    PYTHONPATH=pipeline python3 -m tools.s3dfit_height_run assemble --out results/s3dfit/synth/height
    PYTHONPATH=pipeline python3 -m tools.s3dfit_height_run check --out results/s3dfit/synth/height --rows results/s3dfit/synth/rows_A.csv.gz
"""
from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

from eval import s3dfit_synth as SY

H_EXTRA_CELLS = [("A", g, nz, b) for g in (0, 80) for (nz, b) in ((3.0, 0), (3.0, 2), (1.0, 4))]
H_CELLS = list(SY.FOCUS_CELLS) + H_EXTRA_CELLS                                   # 11 + 6 = 17 cells
H_FITS_FOCUS = ["orc", "R1", "R1s", "R3f", "R2", "R2s"]                          # R2 follows R1 and R2s follows R3f, as in the sweep's plan (they nest them)
H_FITS_EXTRA = ["orc", "R1", "R1s", "R3f"]
H_SEEDS = tuple(range(SY.N_SEEDS))
H_BLOCK = "A"                                                                    # the scenes of block A (3.6); block B only for the confirmation of section 8
IDENT_FITS = ("R1", "R3f", "R2", "R2s", "orc")                                    # the fits that the sweep has in the same cells (R1s is not in the sweep's plan at pose level 0)
KEY = ["family", "seed", "cam", "gap", "noise_mm", "band_px", "input", "start_kind", "pose_px", "fit"]


def h_plan(cell, kind: str) -> dict:
    """{start kind: fits} of one cell and shape input: only the true shape, only the start t5."""
    if kind != "true":
        return {}
    return {SY.MAIN_START: H_FITS_FOCUS if cell in SY.FOCUS_CELLS else H_FITS_EXTRA}


def h_scenes(seeds=H_SEEDS, families=SY.FAMILIES, block: str = H_BLOCK) -> list[tuple[str, int]]:
    """The scenes of the block, seed-major (all families of seed 0, then seed 1, ...), so that a partial run is balanced over the families."""
    keep = set(SY.plan_scenes(block=block))
    return [(f, s) for s in seeds for f in families if (f, s) in keep]


def _h_task(a):
    import pandas as pd
    fam, seed, part = a
    SY.HEIGHT_COLUMNS = True                                                                               # the columns h_m, L_m, h_true_m, L_true_m (off in the sweep)
    try:
        rows = SY.run_task(fam, seed, False, H_CELLS, h_plan, [])
    except Exception as e:                                                                                 # noqa: BLE001  (a failed scene is recorded, never fatal)
        rows = [{"family": fam, "seed": seed, "fit": "task", "failed": 1, "error": repr(e)[:200], "dev": 0}]
    tmp = part.with_name(f".{part.name}.tmp{os.getpid()}")
    pd.DataFrame(rows).to_csv(tmp, index=False)
    os.replace(tmp, part)
    return len(rows), fam, seed


def run(out: Path, workers: int, seeds=H_SEEDS, block: str = H_BLOCK) -> None:
    import multiprocessing as mp
    (out / "parts").mkdir(parents=True, exist_ok=True)
    tasks = [(f, s, out / "parts" / f"{f}_{s}.csv") for (f, s) in h_scenes(seeds, block=block) if not (out / "parts" / f"{f}_{s}.csv").exists()]
    t0 = time.time()
    print(f"{len(tasks)} scenes to run, {workers} workers", flush=True)
    with mp.get_context("fork").Pool(workers) as pool:
        for i, (n, fam, seed) in enumerate(pool.imap_unordered(_h_task, tasks, chunksize=1)):
            print(f"[{i + 1}/{len(tasks)}] {fam} seed {seed}: {n} rows  {time.time() - t0:.0f}s", flush=True)


def assemble(out: Path, block: str = H_BLOCK) -> Path:
    """height_rows_<block>.csv.gz of the read-out run = the parts of the scenes of the block (every scene must have its part)."""
    import pandas as pd
    miss = [fs for fs in h_scenes(block=block) if not (out / "parts" / f"{fs[0]}_{fs[1]}.csv").exists()]
    if miss:
        raise RuntimeError(f"{len(miss)} scenes have no part, e.g. {miss[:5]}")
    df = pd.concat([pd.read_csv(out / "parts" / f"{f}_{s}.csv", dtype={"input": str, "start_kind": str, "fit": str, "family": str, "cam": str}) for (f, s) in sorted(h_scenes(block=block))], ignore_index=True)
    path = out / f"height_rows_{block}.csv.gz"
    df.to_csv(path, index=False)
    return path


def check(out: Path, rows: Path, block: str = H_BLOCK) -> dict:
    """Identity with the sweep: for every (scene, cell, fit) in both, V_mesh (relative), res_med_mm (absolute) and objective (relative) agree; returns the counts and the largest differences."""
    import numpy as np
    import pandas as pd
    dt = {"input": str, "start_kind": str, "fit": str, "family": str, "cam": str}
    h = pd.concat([pd.read_csv(out / "parts" / f"{f}_{s}.csv", dtype=dt) for (f, s) in sorted(h_scenes(block=block)) if (out / "parts" / f"{f}_{s}.csv").exists()], ignore_index=True)
    s = pd.read_csv(rows, dtype=dt)
    h = h[h.fit.isin(IDENT_FITS) & (h.pose_px == 0) & (h.input == "true")]
    s = s[s.fit.isin(IDENT_FITS) & (s.pose_px == 0) & (s.input == "true")]
    j = h.merge(s, on=KEY, suffixes=("_h", "_s"))
    res = {"rows_height_run": int(len(h)), "rows_sweep_same_scenes": int(len(s.merge(h[["family", "seed"]].drop_duplicates(), on=["family", "seed"]))), "compared": int(len(j))}
    for col, rel in (("v_mesh_ml", True), ("objective", True), ("res_med_mm", False)):
        a, b = j[f"{col}_h"].to_numpy(float), j[f"{col}_s"].to_numpy(float)
        ok = np.isfinite(a) & np.isfinite(b)
        d = np.abs(a[ok] - b[ok]) / (np.abs(b[ok]) + 1e-300 if rel else 1.0)
        res[f"max_{'rel' if rel else 'abs'}_diff_{col}"] = float(d.max()) if len(d) else float("nan")
        res[f"n_{col}"] = int(ok.sum())
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "assemble", "check"])
    ap.add_argument("--out", type=Path, default=Path("results/s3dfit/synth/height"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seeds", default="")
    ap.add_argument("--block", default=H_BLOCK, choices=["A", "B"])
    ap.add_argument("--rows", type=Path, default=Path("results/s3dfit/synth/rows_A.csv.gz"))
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.out, a.workers, [int(x) for x in a.seeds.split(",")] if a.seeds else H_SEEDS, a.block)
    elif a.cmd == "assemble":
        print(assemble(a.out, a.block))
    else:
        print(check(a.out, a.rows, a.block))


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    main()
