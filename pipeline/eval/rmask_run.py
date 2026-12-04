"""MAIN/realmask: one-factor-at-a-time diagnosis of the real-scan mask discrepancy (docs/REAL_MASKS.md).

A CELL is a mask configuration; running it on one scan produces TWO volume results, one per set of volume-stage CONDITIONS:
  vp "live"   : what the shipped main path does.  SAM 3 runs AFTER pose refinement and mask evidence, so run_meal refines the poses depth-only and skips
                support_local ("no masks").  Replay cells: run_meal.run(segment=True, sam_replay=...) exactly as foodscan.main.run calls it
                (reproduces BASE of results/frozen/real).  Stored-mask cells: the stored masks, but with support_local=False and the maskless pose-refine
                keywords of run_meal (identical to what run_meal does when no mask exists).
  vp "stored" : what docs/REAL_CHECK.md T2 / gate g1 did.  The masks exist before pose refinement and the lift: mask-aware refinement (silhouette term,
                object rule) and support_local ON.  Replay cells: the masks written by the live run are given back to run_meal as masks_dir.
Mask sources: "stored" = $P/geom_real/masks/<scan>/masks (original run of 2026-10-17, id -> oracle name as eval.realcheck_run.NAMES);
              "replay" = detections of SAM 3 served from a dump (foodscan.sam_replay) through the unchanged segment_scan / lift (no foodscan file edited).
Nothing here is tuned: the cells are a fixed grid (see CELLS).  Reads scans / dumps, writes under --root only.

    python -m eval.rmask_run list
    python -m eval.rmask_run cell NAME SCAN_NAME --root ROOT            # cluster, thesis env, CPU
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
S = Path("/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36")
SCANS = ("20261017_212836_scan", "20261017_213105_scan")
STORED_ROOT = P / "geom_real" / "masks"
OLD_ROOT = S / "frozen" / "real"                       # frozen real run: dump/R/<scan>.npz (generic phrase, 8B names, aux), dumpb/R (A5 name)
TRUTH_ML = {"kiwi": 90.5, "sweet potato": 252.0}      # data/demo_truth.json (weighed mass / handbook density)
STORED_NAMES = {"20261017_212836_scan": {"1": "kiwi", "2": "sweet potato", "3": "sweet potato"},     # = eval.realcheck_run.NAMES
                "20261017_213105_scan": {"1": "sweet potato", "2": "kiwi"}}
MASKLESS_REFINE = {"raw": True, "stride": 2, "win": 5, "w_sil": 0.0, "rule": "depth"}   # run_meal's branch when no mask exists before fusion
AUX = ["plate", "bowl", "cup", "fork", "knife", "spoon", "napkin", "phone"]


@dataclass
class Cell:
    name: str
    src: str = "replay"                       # "stored" | "replay"
    dump: str = "new"                         # "old" (frozen real dump + A5 pass-B dump) | "new" (rmask dump2: every key its own phrase)
    generic: str = "single food item"         # the phrase that answers the generic key FOOD ("food" in old dumps = "single food item")
    names: tuple = ("kiwi", "sweet potato")   # item names given to segment_scan
    simplify: bool = False                    # segment.simplify_names (kiwi -> "fruit", the original run)
    merge: str = "none"                       # run_meal merge: name (original run) | none (plated stack)
    food_thresh: float = 0.3
    name_thresh: float = 0.2
    p8: int = 0                               # P8: keep the k best detections per frame for every name prompt (0 = off)
    stride: int = 1                           # every n-th frame is given to SAM 3 / the pipeline
    morph: int = 0                            # >0 dilate / <0 erode the generic masks by |n| px (sensitivity only)
    extra: tuple = ()                         # extra volume-stage variants on the same masks: "sl_off" (masks exist, support_local off), "rf_off" (masks exist, maskless pose refinement), "norefine" (pose_refine off)
    note: str = ""


def _cells() -> dict[str, Cell]:
    c: dict[str, Cell] = {}

    def add(**k):
        cell = Cell(**k)
        c[cell.name] = cell

    add(name="STORED", src="stored", merge="name", extra=("sl_off", "rf_off"), note="stored masks (original run); g1")
    # --- prompt type grid on a fresh SAM 3 dump (needs dump2): generic phrase x name prompts, volume-stage merge as the two configurations use it
    for g, gk in (("food", "F"), ("single food item", "S")):
        for nm, names, simp, nk in (("spec", ("kiwi", "sweet potato"), False, "k"), ("simp", ("kiwi", "sweet potato"), True, "f"), ("none", (), False, "0")):
            for mg in ("name", "none"):
                add(name=f"N_{gk}{nk}_{mg}", dump="new", generic=g, names=names, simplify=simp, merge=mg,
                    note=f"generic '{g}', names {'none' if not names else ('simplified (fruit)' if simp else 'specific (kiwi)')}, merge {mg}")
    # --- the live configuration on the OLD (frozen-run) dump: reproduces BASE, then factors
    add(name="O_live", dump="old", merge="none", extra=("sl_off", "rf_off"), note="BASE: 8B names kiwi / sweet potato, 'single food item', merge none (frozen run dump)")
    add(name="STORED_x", src="stored", merge="name", extra=("sl_off", "rf_off", "norefine"), note="STORED + norefine variant")
    add(name="O_live_x", dump="old", merge="none", extra=("sl_off", "rf_off", "norefine"), note="O_live + norefine variant")
    add(name="O_live_mname", dump="old", merge="name", note="BASE with merge name")
    add(name="O_gen_only", dump="old", names=(), merge="none", note="no name prompts at all (pass A)")
    add(name="O_p8", dump="old", p8=1, merge="none", note="BASE + P8 top-1 per name")
    add(name="O_a5", dump="old", names=("mango", "sweet potato"), p8=1, merge="none", note="FROZEN1: A5 names (mango, sweet potato) + P8a")
    add(name="O_food05", dump="old", food_thresh=0.5, name_thresh=0.5, merge="none", note="BASE, generic and name floor 0.5")
    add(name="O_food02", dump="old", food_thresh=0.2, name_thresh=0.2, merge="none", note="BASE, generic floor 0.2")
    add(name="O_food04", dump="old", food_thresh=0.4, name_thresh=0.2, merge="none", note="BASE, generic floor 0.4")
    add(name="O_stride2", dump="old", stride=2, merge="none", note="BASE on every 2nd frame")
    add(name="O_stride4", dump="old", stride=4, merge="none", note="BASE on every 4th frame")
    add(name="O_erode1", dump="old", morph=-1, merge="none", note="BASE, generic masks eroded 1 px (1008 grid), sensitivity")
    add(name="O_dilate1", dump="old", morph=1, merge="none", note="BASE, generic masks dilated 1 px (1008 grid), sensitivity")
    return c


CELLS = _cells()


# --------------------------------------------------------------------------------------------------------------------------------- replay backend
class AliasReplay:
    """Replay of one or two sam_replay dumps with (a) key aliases (the generic key answered by another phrase), (b) a frame map (stride), (c) P8 top-k on name prompts,
    (d) an optional morphological change of the generic masks.  Same set_image / detect interface as foodscan.sam_replay.ReplayBackend."""

    def __init__(self, dumps: list[Path], generic_key: str, names: list[str], p8: int, frame_map: list[int] | None, morph: int, rb_cls=None):
        if rb_cls is None:
            from foodscan.sam_replay import ReplayBackend as rb_cls
        self.rb = [rb_cls(d) for d in dumps if d is not None and Path(d).exists()]
        if not self.rb:
            raise FileNotFoundError(f"no dump among {dumps}")
        self.where: dict[str, int] = {}
        for i, r in enumerate(self.rb):
            for p in r.idx["prompts"]:
                self.where.setdefault(p, i)
        self.generic_key, self.names, self.p8, self.fmap, self.morph = generic_key, set(names), p8, frame_map, morph
        self.calls = 0

    def set_image(self, img):
        k, self.calls = self.calls, self.calls + 1
        fi = self.fmap[k] if self.fmap is not None else k
        f = self.rb[0].idx["frames"].get(str(fi))
        if f is None:
            raise IndexError(f"dump has no frame {fi}")
        if f["hw"] is not None and (img.height, img.width) != tuple(f["hw"]):
            raise ValueError(f"frame {fi}: image {(img.height, img.width)} vs dump {tuple(f['hw'])}")
        return fi

    def detect(self, state, prompt):
        key = self.generic_key if prompt == "food" else prompt
        if key not in self.where:
            raise KeyError(f"prompt {key!r} (asked as {prompt!r}) not in the dumps {[r.idx['prompts'] for r in self.rb]}")
        m, s = self.rb[self.where[key]].detect(state, key)
        if prompt == "food" and self.morph and len(s):
            from scipy import ndimage as ndi
            it = abs(self.morph)
            m = np.stack([ndi.binary_dilation(x, iterations=it) if self.morph > 0 else ndi.binary_erosion(x, iterations=it) for x in m])
        if self.p8 and prompt in self.names and len(s):
            from eval.sp2_filter import topk_names
            m, s = topk_names(m, s, self.p8, None)
        return m, s


# --------------------------------------------------------------------------------------------------------------------------------- work dirs and run_meal calls
def make_work(scan: Path, work: Path, positions: list[int]) -> list[int]:
    """Symlink work copy of `scan` holding only the frames `positions` of frames.jsonl.  All frames: the original layout.  A thinned scan is RENUMBERED 0..n-1 (frame files
    and the frames.jsonl `index`), because the 3D id linking and the lift key the frames by `index`; masks of such a copy are named by the new index."""
    rows = [ln for ln in (scan / "frames.jsonl").read_text().splitlines() if ln.strip()]
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    if len(positions) == len(rows):
        for sub in ("rgb", "depth", "conf", "smooth_depth", "depth_hr"):
            if (scan / sub).exists():
                os.symlink(scan / sub, work / sub)
        (work / "frames.jsonl").write_text("\n".join(rows) + "\n")
        shutil.copy(scan / "meta.json", work / "meta.json")
        return [json.loads(r)["index"] for r in rows]
    new_rows = []
    for sub in ("rgb", "depth", "conf", "smooth_depth", "depth_hr"):
        if (scan / sub).exists():
            (work / sub).mkdir()
    for k, p in enumerate(positions):
        r = json.loads(rows[p])
        orig = r["index"]
        for sub in ("rgb", "depth", "conf", "smooth_depth", "depth_hr"):
            if (scan / sub).exists():
                f = next((scan / sub).glob(f"{orig:06d}.*"), None)
                if f is not None:
                    os.symlink(f, work / sub / f"{k:06d}{f.suffix}")
        r["index"] = k
        new_rows.append(json.dumps(r))
    (work / "frames.jsonl").write_text("\n".join(new_rows) + "\n")
    shutil.copy(scan / "meta.json", work / "meta.json")
    return list(range(len(positions)))


def stored_masks_dir(scan: Path, work: Path) -> Path:
    src = STORED_ROOT / scan.name / "masks"
    md = work / "masks"
    md.mkdir(parents=True, exist_ok=True)
    for p in src.iterdir():
        if p.suffix == ".png" or (p.suffix == ".json" and p.stem.isdigit()):
            os.symlink(p, md / p.name)
    inst = json.loads((src / "instances.json").read_text())
    for k, v in inst.items():
        v["name"] = STORED_NAMES[scan.name].get(k, v["name"])
        v["kind"] = "food"
    (md / "instances.json").write_text(json.dumps(inst))
    shutil.copy(src / "concepts.json", md / "concepts.json")
    return md


def _kw(cell: Cell) -> dict:
    from eval.frozen_run import shipped_kw
    kw = shipped_kw(plated=True)               # SETTINGS + plated stack, learned correction None
    kw["merge"] = cell.merge
    return kw


def _summ(res: dict) -> dict:
    """Compact record of one run_meal result."""
    sup = res.get("support") or {}
    pr = ((sup.get("pose_correct") or {}).get("refine")) or {}
    car = sup.get("carve") or {}
    ds = sup.get("dish_surface") or {}
    me = sup.get("mask_evidence") or {}
    items = []
    for it in res.get("items", []):
        items.append({"id": it.get("id"), "name": it.get("name"), "volume_ml": it.get("volume_ml"), "volume_envelope_ml": it.get("volume_envelope_ml"),
                      "footprint_cm2": it.get("footprint_cm2"), "height_mm": it.get("height_mm"), "n_points": it.get("n_points")})
    return {"status": res.get("status"), "items": items, "dropped": res.get("dropped_items"),
            "refine": {"mode": pr.get("mode"), "reason": pr.get("reason"), "sigma_hat_mm": pr.get("sigma_hat_mm"), "mask_note": pr.get("mask_note")},
            "carve": {"used": car.get("used"), "why": car.get("why"), "sigma_mm": car.get("sigma_mm"), "margin_mm": car.get("margin_mm")},
            "support_local": me.get("support_local"), "mask_evidence_skipped": me.get("skipped"),
            "dish_h_med_mm": ds.get("h_med_mm"), "plane_tilt_deg": (sup.get("plane") or {}).get("tilt_deg"),
            "lift_merged_ids": (sup.get("lift") or {}).get("merged_ids"), "merge": (sup.get("merge") or {}).get("merged"), "frames": (sup.get("lift") or {}).get("frames")}


def _id_map(masks_dir: Path, res: dict) -> dict[int, int]:
    from foodscan.main import _mask_id_map
    ids = [int(k) for k in json.loads((masks_dir / "instances.json").read_text())]
    return _mask_id_map(ids, res)


def _run_stored_conditions(scan_work: Path, masks_dir: Path, kw: dict) -> dict:
    from foodscan.run_meal import run
    return run(scan_work, masks_dir=masks_dir, nutrition=False, poses="arkit", **kw)


def _run_live_conditions_stored_masks(scan_work: Path, masks_dir: Path, kw: dict) -> dict:
    from foodscan.run_meal import run
    kw = {**kw, "support_local": False, "pose_refine_kw": dict(MASKLESS_REFINE)}
    return run(scan_work, masks_dir=masks_dir, nutrition=False, poses="arkit", **kw)


def _run_variant(scan_work: Path, masks_dir: Path, kw: dict, ex: str) -> dict:
    from foodscan.run_meal import run
    kw = {**kw, **({"support_local": False} if ex == "sl_off" else {"pose_refine_kw": dict(MASKLESS_REFINE)} if ex == "rf_off" else {"pose_refine": False} if ex == "norefine" else {})}
    return run(scan_work, masks_dir=masks_dir, nutrition=False, poses="arkit", **kw)


def _run_live_replay(scan_work: Path, masks_out: Path, cell: Cell, scan: Path, kw: dict, positions: list[int]) -> dict:
    """run_meal exactly as foodscan.main.run calls it for live SAM 3 (segment=True), the SAM 3 detections served from the dump."""
    import foodscan.sam_replay as SR
    from foodscan import segment
    from foodscan.run_meal import run
    old_dump = [OLD_ROOT / "dump" / "R" / f"{scan.name}.npz", OLD_ROOT / "dumpb" / "R" / f"{scan.name}.npz"]
    new_dump = [Path(os.environ["RMASK_DUMP2"]) / f"{scan.name}.npz"]
    dumps = old_dump if cell.dump == "old" else new_dump
    generic_key = "food" if cell.dump == "old" else cell.generic
    fmap = positions if cell.stride > 1 else None
    saved_rb, saved_seg = SR.ReplayBackend, segment.segment_scan
    extra = {"simplify_names": cell.simplify, "food_thresh": cell.food_thresh, "name_thresh": cell.name_thresh}

    def seg_wrapper(*a, **k):
        k.pop("generic_prompt", None)
        return saved_seg(*a, **{**k, **extra})
    try:
        SR.ReplayBackend = lambda path: AliasReplay(dumps, generic_key, list(segment.prompt_names(list(cell.names), 12, cell.simplify)), cell.p8, fmap, cell.morph, saved_rb)
        segment.segment_scan = seg_wrapper
        return run(scan_work, masks_dir=masks_out, segment=True, names=list(cell.names) or None, sam_replay=dumps[0], seg_mode="image", linker="covote",
                   poses="arkit", nutrition=False, **kw)
    finally:
        SR.ReplayBackend, segment.segment_scan = saved_rb, saved_seg


# --------------------------------------------------------------------------------------------------------------------------------- mask metrics vs the stored masks
def _labels(md: Path, fi_stem: str) -> np.ndarray:
    from PIL import Image
    return np.asarray(Image.open(md / f"{fi_stem}.png"))


def mask_metrics(scan_name: str, live_md: Path, id_to_item: dict[int, int], stems: list[str], stored_stems: list[str]) -> dict:
    """Per live item x stored item: frames with a live mask, mean per-frame area ratio (live / stored, frames without a live mask count 0), summed area ratio, mean per-frame IoU,
    share of the live area inside the stored item (precision) and of the stored area covered (recall).  `stems[k]` is the k-th used frame of the live masks, `stored_stems[k]` the
    stored frame it corresponds to (same name when all frames are used)."""
    st_ids = {"kiwi": [int(k) for k, v in STORED_NAMES[scan_name].items() if v == "kiwi"], "sweet potato": [int(k) for k, v in STORED_NAMES[scan_name].items() if v == "sweet potato"]}
    st_dir = STORED_ROOT / scan_name / "masks"
    live_items = sorted(set(id_to_item.values()))
    acc = {(li, sn): {"inter": 0, "live": 0, "stored": 0, "iou": [], "ratio": [], "frames_live": 0, "frames_stored": 0} for li in live_items for sn in st_ids}
    for st, sst in zip(stems, stored_stems):
        L = _labels(live_md, st).astype(np.int32)
        Sm = _labels(st_dir, sst).astype(np.int32)
        if L.shape != Sm.shape:
            raise ValueError(f"label map sizes differ: {L.shape} vs {Sm.shape}")
        lm = {li: np.isin(L, [g for g, i in id_to_item.items() if i == li]) for li in live_items}
        sm = {sn: np.isin(Sm, ids) for sn, ids in st_ids.items()}
        for li in live_items:
            for sn in st_ids:
                a, b = lm[li], sm[sn]
                inter, uni = int((a & b).sum()), int((a | b).sum())
                r = acc[(li, sn)]
                r["inter"] += inter
                r["live"] += int(a.sum())
                r["stored"] += int(b.sum())
                r["iou"].append(inter / uni if uni else 1.0)
                r["ratio"].append(a.sum() / b.sum() if b.sum() else float("nan"))
                r["frames_live"] += int(a.any())
                r["frames_stored"] += int(b.any())
    out = {}
    for (li, sn), r in acc.items():
        out[f"{li}|{sn}"] = {"live_item": li, "stored_item": sn, "frames_live": r["frames_live"], "frames_stored": r["frames_stored"], "mean_area_ratio": float(np.nanmean(r["ratio"])),
                             "sum_area_ratio": r["live"] / max(r["stored"], 1), "mean_iou": float(np.mean(r["iou"])), "precision": r["inter"] / max(r["live"], 1),
                             "recall": r["inter"] / max(r["stored"], 1)}
    return out


def match_items(mm: dict) -> dict[int, str]:
    """live item id -> the stored item name with the larger mean per-frame IoU (> 0.05)."""
    best: dict[int, tuple[float, str]] = {}
    for v in mm.values():
        li = v["live_item"]
        if li not in best or v["mean_iou"] > best[li][0]:
            best[li] = (v["mean_iou"], v["stored_item"])
    return {li: sn for li, (score, sn) in best.items() if score > 0.05}


# --------------------------------------------------------------------------------------------------------------------------------- one cell on one scan
def run_cell(cell: Cell, scan_name: str, root: Path, keep_masks: bool = True) -> dict:
    scan = P / "geom_real" / "scans" / scan_name
    N = sum(1 for ln in (scan / "frames.jsonl").read_text().splitlines() if ln.strip())
    positions = list(range(0, N, cell.stride))
    wbase = Path(os.environ.get("TMPDIR", "/tmp")) / f"rmask_{os.getpid()}"
    t0 = time.time()
    kw = _kw(cell)
    rec: dict = {"cell": asdict(cell), "scan": scan_name, "n_frames_total": N, "n_frames_used": len(positions)}
    try:
        if cell.src == "stored":
            w1 = wbase / "w_stored"
            make_work(scan, w1, positions)
            md = stored_masks_dir(scan, w1)
            r_st = _run_stored_conditions(w1, md, kw)
            rec["vp_stored"] = _summ(r_st)
            w2 = wbase / "w_live"
            make_work(scan, w2, positions)
            md2 = stored_masks_dir(scan, w2)
            r_lv = _run_live_conditions_stored_masks(w2, md2, kw)
            rec["vp_live"] = _summ(r_lv)
            maps = {"stored": (md, r_st), "live": (md2, r_lv)}
            for ex in cell.extra:
                w3 = wbase / f"w_{ex}"
                make_work(scan, w3, positions)
                rec[f"vp_{ex}"] = _summ(_run_variant(w3, stored_masks_dir(scan, w3), kw, ex))
        else:
            w1 = wbase / "w_live"
            make_work(scan, w1, positions)
            mo = w1 / "masks_out"
            r_lv = _run_live_replay(w1, mo, cell, scan, kw, positions)
            rec["vp_live"] = _summ(r_lv)
            w2 = wbase / "w_stored"
            make_work(scan, w2, positions)
            md2 = w2 / "masks"
            shutil.copytree(mo, md2)
            try:
                r_st = _run_stored_conditions(w2, md2, kw)
                rec["vp_stored"] = _summ(r_st)
            except Exception as e:                                  # noqa: BLE001
                rec["vp_stored"] = {"error": f"{type(e).__name__}: {e}"}
                r_st = None
            maps = {"live": (mo, r_lv), "stored": (md2, r_st)}
            for ex in cell.extra:
                w3 = wbase / f"w_{ex}"
                make_work(scan, w3, positions)
                shutil.copytree(mo, w3 / "masks")
                rec[f"vp_{ex}"] = _summ(_run_variant(w3, w3 / "masks", kw, ex))
        # per-frame mask metrics of the masks as the live (or stored) path lifted them, against the stored masks
        key = "live" if cell.src == "replay" else "stored"
        md_use, res_use = maps[key]
        # frame stems of the live masks are the frame file stems of the used frames (stored masks are named by frame position of the full scan)
        stems_live = sorted(p.stem for p in md_use.glob("*.png"))
        stems_stored = [f"{positions[int(x)]:06d}" for x in stems_live] if cell.src == "replay" else stems_live      # a thinned scan is renumbered: live frame k = stored frame positions[k]
        id_map = _id_map(md_use, res_use)
        mm = mask_metrics(scan_name, md_use, id_map, stems_live, stems_stored)
        rec["mask_metrics"] = mm
        rec["item_match"] = {str(k): v for k, v in match_items(mm).items()}
        rec["id_map"] = {str(k): v for k, v in id_map.items()}
        if keep_masks and cell.src == "replay":
            dst = root / "masks" / cell.name / scan_name
            shutil.rmtree(dst, ignore_errors=True)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(md_use, dst)
        rec["seconds"] = round(time.time() - t0, 1)
        rec["ok"] = True
    except Exception as e:                                            # noqa: BLE001
        import traceback
        rec["ok"] = False
        rec["error"] = f"{type(e).__name__}: {e}"
        rec["traceback"] = traceback.format_exc()[-3000:]
        rec["seconds"] = round(time.time() - t0, 1)
    finally:
        shutil.rmtree(wbase, ignore_errors=True)
    return rec


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "cell"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("scan", nargs="?")
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "list":
        print("\n".join(CELLS))
        return
    if a.cmd == "cell":
        cell = CELLS[a.name]
        if cell.dump == "new":
            os.environ.setdefault("RMASK_DUMP2", str(a.root / "dump2"))
        rec = run_cell(cell, a.scan, a.root)
        (a.root / "cells").mkdir(parents=True, exist_ok=True)
        f = a.root / "cells" / f"{a.name}__{a.scan}.json"
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(rec, indent=1, default=str))
        os.replace(tmp, f)
        print(a.name, a.scan, "ok" if rec["ok"] else "FAIL " + rec.get("error", ""), rec["seconds"], "s", flush=True)
        return


if __name__ == "__main__":
    main()
