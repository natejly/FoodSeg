"""s3deasy_fit_run: the cluster runner of the CPU fits of docs/S3D_EASY.md (S_raw, S_ext, S_fuse, f, S_mid, S_hid per cell) and of the oracle O_ext (amendment A2).

    python -u -m eval.s3deasy_fit_run --mode fit  --cells CELLS.tsv --stock $S/s3deasy/stock --views $S/s3deasy/views --sam3d $S/s3deasy/sam3d_out --out $S/s3deasy/fits [--scenes a,b | FILE] [--only TAG,TAG]
                                       [--cache $S/s3deasy/meshvol] [--shard i/n]
    python -u -m eval.s3deasy_fit_run --mode oext --cells CELLS.tsv --stock $S/s3deasy/stock --views $S/s3deasy/views --out $S/s3deasy/oext [...]

CELLS.tsv: the cells file of the stock runs (results/s3deasy/inputs/cells_stock_T0.tsv: celltag, set, scan_dir, capture, sensor, rung, masks, ..., split), 368 cells of the 46 DEV scenes.  Per cell the stock capture
`<stock>/captures/<celltag>/<scene>/` (run1 = the stock run, run2 = the forced carve when the stock gate chose plane closing; `DONE` marks a finished capture) gives the frame of the arms; the item id is the one of the
cell's views (`<masks>__<scene>__i<id>__f*.npz`: the true item for GT masks, the scored SAM instance for the chain's masks).  The cell's JSON is written to `<out>/<celltag>/<scene>.json` (atomically; a finished cell is
skipped, so a job can be re-submitted).

TEST mode (docs/S3D_EASY.md A3.w, A4.w; the second TEST event): `--split TEST --freeze results/s3deasy/frozen_s3d.json` runs the 112 TEST cells (`results/s3deasy/test_inputs/cells_stock_T0_test.tsv`; stock, views and meshes under
`$S/s3deasy/test`) in fit mode only (no oracle, no `--no-hid`), keeps in each cell JSON only what the freeze needs (S_fuse, f, S_hid and the derived S_mid; `eval.s3deasy_fit.restrict_outputs`: no S_raw, no S_ext, no per-view
`raw` / `extent_matched` / `aligned`), and prints "ok" or "none" per arm, never a volume.  DEV cells are refused in that mode, TEST cells in the default mode.

Sharding: the cells are grouped by (scene, mask source) (the 12 meshes of a group are the same for every sensor and rung, and the per-mesh volume cache makes the later cells of a group cheap); group g goes to task g mod n.
The S-arm computation of a cell runs inside `LeakGuard(masks)` (eval.s3deasy_leak): a forbidden open (a GT file on a chain-mask cell, any truth file on any cell) aborts the cell and fails the job; the receipt (every data
file the cell read) is stored in the JSON.  The oracle runs inside `LeakGuard('oracle')`.  Only DEV cells are accepted; the sealed block s996000-s997999 and any non-DEV cell stop the run.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

from eval import s3deasy_fit as F
from eval import s3deasy_leak as L
from eval import s3deasy_oext as O

FORBIDDEN = range(996000, 998000)
TEST_NEEDED = ("S_fuse", "f", "S_hid")                                    # `fit_outputs_needed` of results/s3deasy/frozen_s3d.json


def read_cells(path: Path) -> list[dict]:
    cells = []
    for ln in Path(path).read_text().splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        p = ln.split("\t")
        cells.append({"celltag": p[0], "scan_dir": p[2], "capture": p[3], "sensor": p[4], "rung": p[5], "masks": p[6], "split": p[-1], "scene": Path(p[2]).name})
    return cells


def check_cell(c: dict, split: str = "DEV") -> None:
    n = int(c["scene"].lstrip("s")) if c["scene"].lstrip("s").isdigit() else None
    if n is not None and n in FORBIDDEN:
        raise PermissionError(f"scene {c['scene']} belongs to the sealed block s996000-s997999")
    if split == "TEST":
        if c["split"] != "TEST":
            raise PermissionError(f"cell {c['celltag']} {c['scene']} is not a TEST cell ({c['split']}): the TEST mode runs TEST cells only")
        if c["rung"] != "B" or c["sensor"] not in ("ip", "v3b"):
            raise ValueError(f"unexpected TEST cell {c['celltag']}: rung {c['rung']}, sensor {c['sensor']} (the second TEST event reads rung B, both sensors)")
    elif c["split"] != "DEV":
        raise PermissionError(f"cell {c['celltag']} {c['scene']} is not a DEV cell ({c['split']}): this track never runs a TEST cell")
    if c["masks"] not in ("gt", "sam") or c["capture"] != "T0":
        raise ValueError(f"unexpected cell {c['celltag']}: masks {c['masks']}, capture {c['capture']}")


def load_freeze(path: Path) -> dict:
    """The committed freeze of the second TEST event (results/s3deasy/frozen_s3d.json), checked: frozen, and the outputs it needs are exactly S_fuse, f and S_hid.  Adds its sha256."""
    import hashlib
    raw = Path(path).read_bytes()
    j = json.loads(raw)
    if j.get("frozen") is not True or sorted(j.get("fit_outputs_needed", [])) != sorted(TEST_NEEDED):
        raise PermissionError(f"{path} is not the freeze of the second TEST event (frozen true, fit_outputs_needed = {list(TEST_NEEDED)})")
    j["sha256"] = hashlib.sha256(raw).hexdigest()
    return j


def groups_of(cells: list[dict], by: str = "group") -> list[list[dict]]:
    """The units of work that go to one task: the cells of one (scene, mask source) together (by = 'group'), or every cell alone (by = 'cell', for a short run that wants all the parallelism there is)."""
    g: dict = {}
    for c in cells:
        g.setdefault((c["scene"], c["masks"]) if by == "group" else (c["scene"], c["masks"], c["celltag"]), []).append(c)
    return [sorted(v, key=lambda c: c["celltag"]) for _, v in sorted(g.items())]


def view_item_ids(views: Path, masks: str, scene: str) -> list[int]:
    ids = sorted({int(p.name.split("__i")[1].split("__f")[0]) for p in Path(views).glob(f"{masks}__{scene}__i*__f*.npz")})
    return ids


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, default=float))
    os.replace(tmp, path)


def run_cell(c: dict, a) -> dict | None:
    cap = Path(a.stock) / "captures" / c["celltag"] / c["scene"]
    out = Path(a.out) / c["celltag"] / f"{c['scene']}.json"
    if out.exists():
        return None
    if not (cap / "DONE").exists():
        print(c["celltag"], c["scene"], "NO CAPTURE (no DONE)", flush=True)
        return {"error": "no capture"}
    ids = view_item_ids(a.views, c["masks"], c["scene"])
    if len(ids) != 1:
        print(c["celltag"], c["scene"], f"ITEM IDS {ids} (expected exactly one)", flush=True)
        return {"error": f"item ids {ids}"}
    iid = ids[0]
    run_dir = cap / "run1"
    carve_dir = cap / "run2" if (cap / "run2" / "run.json").exists() else run_dir
    t0 = time.time()
    test = getattr(a, "split", "DEV") == "TEST"
    if a.mode == "fit":
        with L.LeakGuard(c["masks"], f"{c['celltag']} {c['scene']}") as g:
            res = F.fit_cell(scene=c["scene"], masks=c["masks"], iid=iid, run_dir=run_dir, carve_dir=carve_dir, views_dir=Path(a.views), sam_dir=Path(a.sam3d), scan_dir=Path(c["scan_dir"]), with_hid=not a.no_hid,
                             **({"needed": tuple(a.freeze_needed)} if test else {}))
        res["leak"] = g.receipt()
    else:
        with L.LeakGuard("oracle", f"{c['celltag']} {c['scene']}") as g:
            res = O.oext_cell(scene=c["scene"], rung=c["rung"], iid=iid, run_dir=run_dir, scan_dir=Path(c["scan_dir"]))
        res["leak"] = g.receipt()
    res.update(celltag=c["celltag"], sensor=c["sensor"], rung=c["rung"], capture=c["capture"], mode=a.mode, seconds_total=round(time.time() - t0, 1))
    if test:
        res.update(split="TEST", freeze_sha256=a.freeze_sha256)
    write_json(out, res)
    if test:                                                                                     # the job log of a TEST cell carries no volume (A4.w 6)
        summ = {k: ("none" if v.get("volume_ml") is None else "ok") for k, v in res.get("arms", {}).items()}
    else:
        summ = {k: (None if v.get("volume_ml") is None else round(v["volume_ml"], 1)) for k, v in res.get("arms", {}).items()} if a.mode == "fit" else {"O_ext": res.get("volume_ml")}
    print(c["celltag"], c["scene"], f"{res['seconds_total']:.0f}s", f"meshes={res.get('n_meshes')}", summ, f"files={res['leak']['n_files']}", flush=True)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=("fit", "oext"), required=True)
    ap.add_argument("--cells", type=Path, required=True)
    ap.add_argument("--stock", type=Path, required=True)
    ap.add_argument("--views", type=Path, required=True)
    ap.add_argument("--sam3d", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scenes", default="", help="comma list of scenes, or a file with one scene per line")
    ap.add_argument("--only", default="", help="comma list of celltags")
    ap.add_argument("--cache", type=Path, default=None, help="directory of the per-mesh volume cache (fit mode)")
    ap.add_argument("--shard", default="0/1", help="i/n")
    ap.add_argument("--by", choices=("group", "cell"), default="group", help="shard unit: the cells of a (scene, mask source) together, or every cell alone")
    ap.add_argument("--no-hid", action="store_true", help="fit mode: skip S_hid")
    ap.add_argument("--split", choices=("DEV", "TEST"), default="DEV", help="TEST = the second TEST event (needs --freeze; fit mode only; TEST cells only)")
    ap.add_argument("--freeze", type=Path, default=None, help="TEST mode: results/s3deasy/frozen_s3d.json")
    a = ap.parse_args(argv)
    if a.mode == "fit" and a.sam3d is None:
        ap.error("--sam3d is required in fit mode")
    if a.split == "TEST":
        if a.freeze is None:
            raise PermissionError("the TEST mode needs the committed freeze (--freeze results/s3deasy/frozen_s3d.json)")
        if a.mode != "fit" or a.no_hid:
            raise PermissionError("the TEST mode runs the fit mode with S_hid only: no oracle (oext) mode and no --no-hid")
        fz = load_freeze(a.freeze)
        a.freeze_needed, a.freeze_sha256 = list(fz["fit_outputs_needed"]), fz["sha256"]
    elif a.freeze is not None:
        ap.error("--freeze belongs to --split TEST")
    cells = read_cells(a.cells)
    for c in cells:
        check_cell(c, a.split)
    if a.scenes:
        p = Path(a.scenes)
        keep = set(p.read_text().split()) if p.is_file() else set(a.scenes.split(","))
        cells = [c for c in cells if c["scene"] in keep]
    if a.only:
        keep = set(a.only.split(","))
        cells = [c for c in cells if c["celltag"] in keep]
    i, n = (int(x) for x in a.shard.split("/"))
    mine = [c for gi, grp in enumerate(groups_of(cells, a.by)) if gi % n == i for c in grp]
    print(f"s3deasy_fit_run {a.mode}: {len(mine)} of {len(cells)} cells (shard {i}/{n})", flush=True)
    nerr = 0
    with F.volume_cache(a.cache if a.mode == "fit" else None):
        for c in mine:
            try:
                r = run_cell(c, a)
                if r is not None and "error" in r:
                    nerr += 1
            except L.LeakError:
                print("LEAK", c["celltag"], c["scene"], flush=True)
                traceback.print_exc()
                return 4
            except Exception:                                                                    # noqa: BLE001
                nerr += 1
                print("FAIL", c["celltag"], c["scene"], flush=True)
                traceback.print_exc()
                write_json(Path(a.out) / "_errors" / f"{c['celltag']}__{c['scene']}.json", {"celltag": c["celltag"], "scene": c["scene"], "tb": traceback.format_exc()[-1500:]})
    print(f"done: {len(mine)} cells, {nerr} errors", flush=True)
    return 1 if nerr else 0


if __name__ == "__main__":
    sys.exit(main())
