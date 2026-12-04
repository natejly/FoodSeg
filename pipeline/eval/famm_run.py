"""Sensitivity family M (masks-first) of docs/CONFIRM_PREREG.md appendix B15 (docs/FAMILY_M.md).  CPU only, no SAM 3, no namer, no ground truth.

In the automatic chain `run_meal.run(segment=True)` fuses and refines the poses BEFORE SAM 3 has produced a mask, so the pose refinement uses its depth-only accept rule and `support_local` is skipped
(docs/REAL_MASKS.md).  Family M gives the chain's OWN per-frame masks (the label PNGs, `instances.json`, `concepts.json` that the automatic run of the same arm and scene wrote and `eval.frozen_run.keep_masks`
saved as `runs/<arm>/<set>/<scene>.masks/`) to `foodscan.main.run(..., names=..., masks_dir=...)` FIRST, the supplied-mask entry point of the GTM_* rows and gate g1, so that the refinement sees the masks
(object rule) and `support_local` runs.  Everything else is the automatic arm's: same scan directory and frames, same masks, same names (the SAM co-vote names of the saved `instances.json` for BASE / CAP;
for SEG / FROZEN1 the saved A5 name set and counts, the P8a dump rebuilt from the saved dumps and A1 re-run on the NEW lift), plated stack, learned correction OFF, FDC off, the shared kcal cache.

    python -m eval.famm_run run   --auto-root AUTO --root ROOT --arms BASE,CAP,SEG,FROZEN1 [--cap R] [--shard i --nshards n] [--force]
    python -m eval.famm_run price --root ROOT --arms ... [--cap R]            kcal fallback from the (copied) shared cache; needs no GPU while every name is cached (exit 3 otherwise)
    python -m eval.famm_run check --inputs AUTO --scratch DIR --scenes s1,s2 --arms BASE,FROZEN1     plumbing check: pose refinement switched off in both orders -> the two runs may differ only in mask-evidence bookkeeping

AUTO = a root written by eval.frozen_run (the primary run, or a re-run with the audited code that saves the masks); it is only READ.  ROOT = a new root (lists/, cache/ copied from AUTO by
scripts/bouchet/fm_family.sh; runs/<arm>/<set>/<scene>.json + .lift.npz written here).  ROOT must not be AUTO and must not lie inside a sealed tree.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import sys
import time
import traceback
from pathlib import Path

import numpy as np

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")                      # bit-reproducibility condition of the volume budget (docs/SURFACE_BIAS.md section 8), as eval.frozen_run

from eval import frozen_config as C                      # noqa: E402
from eval import frozen_run as FR                        # noqa: E402
from eval.frozen_gpu import _atomic_json, read_units     # noqa: E402

FAMM_ARMS = ("BASE", "CAP", "SEG", "FROZEN1")           # docs/CONFIRM_PREREG.md B15
FORBIDDEN_ROOT_PARTS = ("frozen/confirm", "confirmcap", "nightgen2")   # a family-M ROOT is never inside a sealed tree


# ------------------------------------------------------------------------------------------------------------------------------ masks of the automatic run
def masks_path(auto_root: Path, arm: str, sset: str, scene: str) -> Path:
    """Where eval.frozen_run.keep_masks saved the masks the automatic run of (arm, scene) actually used."""
    return Path(auto_root) / "runs" / arm / sset / f"{scene}.masks"


def auto_json_path(auto_root: Path, arm: str, sset: str, scene: str) -> Path:
    return Path(auto_root) / "runs" / arm / sset / f"{scene}.json"


def tree_digest(d: Path) -> str:
    """sha256 over the sorted (relative path, file bytes) of every file under d: the identity of a mask directory."""
    h = hashlib.sha256()
    for p in sorted(Path(d).rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(d)).encode())
            h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def check_roots(auto_root: Path, root: Path) -> None:
    a, r = Path(auto_root).resolve(), Path(root).resolve()
    if a == r:
        raise SystemExit("FATAL: the family-M root must not be the automatic root (the automatic run is only read)")
    if any(x in str(r) for x in FORBIDDEN_ROOT_PARTS):
        raise SystemExit(f"FATAL: the family-M root {r} lies inside a sealed tree ({FORBIDDEN_ROOT_PARTS})")
    if str(r).startswith(str(a) + os.sep):
        raise SystemExit("FATAL: the family-M root must not lie inside the automatic root")


def load_auto(auto_root: Path, arm: str, sset: str, sd: Path) -> tuple[dict | None, Path | None, str | None]:
    """(automatic run JSON, saved masks dir, reason this cell has no M run).  A cell whose automatic run failed or has no masks has nothing to give run_meal first."""
    f = auto_json_path(auto_root, arm, sset, sd.name)
    if not f.exists():
        return None, None, "the automatic run file is absent"
    j = json.loads(f.read_text())
    if "error" in j:
        return j, None, "the automatic run is an error row: " + str(j["error"])[:120]
    if j.get("status") == "naming_failed" or not j.get("items"):
        return j, None, f"the automatic run kept no item (status {j.get('status')})"
    m = masks_path(auto_root, arm, sset, sd.name)
    if not (m / "instances.json").exists() or not any(m.glob("*.png")):
        return j, None, f"no saved masks at {m} (the automatic run predates the audit's keep_masks, or kept none)"
    return j, m, None


# ------------------------------------------------------------------------------------------------------------------------------ the supplied-mask entry point
def run_main_masks(sd: Path, cl: Path, out: Path, poses: str, masks_src: Path, names: list[str] | None) -> tuple[dict, dict]:
    """foodscan.main.run (plated stack, learned correction OFF, FDC off) on a blind work dir with the saved masks given FIRST: names + masks_dir, the oracle entry point of the GTM_* rows and gate g1.
    The masks are copied to out/masks (the automatic run's layout) so that nothing under AUTO is ever opened for writing.  -> (converted result, raw run_meal result), as frozen_run._run_main."""
    from foodscan import main as M
    shutil.rmtree(cl, ignore_errors=True)
    shutil.rmtree(out, ignore_errors=True)
    FR.blind_workdir(sd, cl)
    shutil.copytree(masks_src, out / "masks")
    with FR.patched_shipped(None, None) as cap:           # no namer, no SAM 3: neither is called (masks_dir given); the other patches (plated stack, learned OFF, FDC offline) are the automatic arm's
        res = M.run(cl, out, names=list(names) if names else None, masks_dir=out / "masks", poses=poses, plated_stack=True)
    raw = cap.get("raw") or {}
    res = json.loads(json.dumps(res, default=str))
    FR._items_pipeline_volume(res.get("items", []))
    res.update(support=raw.get("support"), dropped_items=raw.get("dropped_items"), prompt_names=raw.get("prompt_names"))
    return res, raw


def _provenance(res: dict, auto: dict, auto_root: Path, arm: str, sset: str, sd: Path, msrc: Path | None, t: float) -> None:
    res.update(arm=arm, scene=sd.name, set=sset, scene_dir=str(sd), family="M", masks_first=msrc is not None, masks_source=str(msrc) if msrc else None,
               masks_sha256=tree_digest(msrc) if msrc else None, auto_run=str(auto_json_path(auto_root, arm, sset, sd.name)), seconds=round(time.time() - t, 1))
    for k in ("cap", "chain", "names_source", "vlm_names", "name_list", "name_counts", "a5_instance_names", "p8"):
        if k in auto and k not in res:
            res[k] = auto[k]


def run_shipped_m(arm: str, cap: str, sset: str, sd: Path, root: Path, auto_root: Path, poses: str, auto: dict, msrc: Path) -> dict:
    """BASE-M / CAP-M: the saved masks of the shipped run, given first; names = the SAM co-vote names in the saved instances.json (the automatic arm's item names)."""
    t = time.time()
    cl, out = root / "work" / "run" / arm / sd.name, root / "work" / "run_out" / arm / sd.name
    res, raw = run_main_masks(sd, cl, out, poses, msrc, auto.get("prompt_names"))
    inst = out / "masks" / "instances.json"
    _provenance(res, auto, auto_root, arm, sset, sd, msrc, t)
    res["cap"] = cap
    FR._save_run(root, arm, sset, sd, res, cl / "lift.npz", {"instances": np.array(inst.read_text() if inst.exists() else "{}")})
    shutil.rmtree(cl, ignore_errors=True)
    shutil.rmtree(out, ignore_errors=True)
    return res


def run_frozen_m(arm: str, cap: str, sset: str, sd: Path, root: Path, auto_root: Path, poses: str, auto: dict, msrc: Path) -> dict:
    """SEG-M / FROZEN1-M: the saved masks given first, then A1 re-run on the NEW lift with the saved name set and counts (the P8a dump is rebuilt from the saved dumps, exactly as the automatic arm
    built it), then the same re-pricing.  Name set, counts and prompts are the automatic run's own; nothing is asked of A5 or of any model."""
    from eval import frozen_a1 as A1
    t = time.time()
    names = list(auto.get("name_list") or [])
    counts = {str(k): int(v) for k, v in (auto.get("name_counts") or {}).items()}
    work = root / "work" / "run" / arm / sd.name
    cl, out = work / "scan", work / "out"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    dump_p8 = work / "dump_p8.npz"
    FR.build_p8_dump(auto_root / "dump" / cap / f"{sd.name}.npz", auto_root / "dumpb" / cap / f"{sd.name}.npz", dump_p8, names, counts)
    res, raw = run_main_masks(sd, cl, out, poses, msrc, auto.get("prompt_names"))
    info: dict = {}
    assign: dict = {}
    if res.get("items") and (cl / "lift.npz").exists():
        assign, info = A1.assign_names(sd, dump_p8, raw.get("items", res["items"]), cl / "lift.npz", names, [counts[n] for n in names], root / "cache" / cap / f"{sd.name}.npz")
    if assign:
        FR._reprice(res, raw, assign)
    _provenance(res, auto, auto_root, arm, sset, sd, msrc, t)
    res.update(cap=cap, name_list=names, name_counts=counts, a1={k: v for k, v in info.items()}, a1_assign={str(k): v for k, v in assign.items()})
    inst = out / "masks" / "instances.json"
    FR._save_run(root, arm, sset, sd, res, cl / "lift.npz", {"instances": np.array(inst.read_text() if inst.exists() else "{}")})
    shutil.rmtree(work, ignore_errors=True)
    return res


def run_arm_m(arm: str, cap: str, sset: str, sd: Path, root: Path, auto_root: Path, poses: str) -> dict:
    """One (arm, scene) cell of family M.  A cell whose automatic run has no masks to give is NOT silently dropped: it is written as an error row naming the reason (the scorer makes it a crash row),
    except when the automatic run itself kept no item (naming failed): then the M cell is that same failure row."""
    chain = C.ARM_SPEC[arm][1]
    auto, msrc, why = load_auto(auto_root, arm, sset, sd)
    if why is not None:
        if auto is not None and "error" not in auto and (auto.get("status") == "naming_failed" or not auto.get("items")):
            res = {**auto, "family": "M", "masks_first": False, "m_note": why}
            FR._save_run(root, arm, sset, sd, res, None)
            return res
        raise RuntimeError("family M: " + why)
    if chain == "shipped":
        return run_shipped_m(arm, cap, sset, sd, root, auto_root, poses, auto, msrc)
    if chain == "frozen":
        return run_frozen_m(arm, cap, sset, sd, root, auto_root, poses, auto, msrc)
    raise ValueError(f"family M covers BASE, CAP, SEG and FROZEN1 only, not {arm} ({chain})")


def stage_run(root: Path, auto_root: Path, arms: list[str], cap_override: str | None, poses: str, shard: int, nshards: int, force: bool = False, retry_errors: bool = False) -> dict:
    """The M cells of `arms` for every scene of ROOT/lists, a shard of them; resumable (an existing parsable run file is done; an error row stays unless retry_errors), time limit per cell as the primary."""
    check_roots(auto_root, root)
    jobs = []
    for arm in arms:
        if arm not in FAMM_ARMS:
            raise SystemExit(f"family M arms are {FAMM_ARMS}, not {arm}")
        cap = cap_override or C.ARM_SPEC[arm][0]
        for c, sset, sd in read_units(root, [cap]):
            jobs.append((arm, c, sset, sd))
    n = {"cells": 0, "done_before": 0, "ok": 0, "error": 0}
    for arm, cap, sset, sd in jobs[shard::nshards]:
        f = root / "runs" / arm / sset / f"{sd.name}.json"
        n["cells"] += 1
        if not force and FR._cell_done(f, retry_errors):
            n["done_before"] += 1
            continue
        try:
            with C.scene_limit(C.SCENE_LIMIT_S["cpu"]):
                res = run_arm_m(arm, cap, sset, sd, root, auto_root, poses)
            n["ok"] += 1
            rf = ((res.get("support") or {}).get("pose_correct") or {}).get("refine") or {}
            print("run-M", arm, cap, sd.name, res.get("status"), f"{res.get('seconds')}s", "items", len(res.get("items", [])), "refine", rf.get("mode"), flush=True)
        except Exception as e:                                                                  # noqa: BLE001
            n["error"] += 1
            _atomic_json(f, {"scene": sd.name, "set": sset, "arm": arm, "cap": cap, "family": "M", "error": repr(e), "tb": traceback.format_exc()[-2000:]})
            print("ERROR run-M", arm, cap, sd.name, repr(e), flush=True)
    print("stage run-M:", arms, f"shard {shard}/{nshards}", n, flush=True)
    return n


# ------------------------------------------------------------------------------------------------------------------------------ run comparison (unit tests, plumbing check)
META_RE = re.compile(r"^(seconds|timings_s\.|config\.git_commit|family$|masks_first$|masks_source$|masks_sha256$|auto_run$|m_note$|scene_dir$)")
REFINE_RE = re.compile(r"^support\.(pose_correct|mask_evidence)(\.|$)")
IDENTITY_ITEM = ("id", "name", "name_source", "name_shipped", "kind", "mask_ids", "mask_color", "nutrition_source", "lookup_name")


def leaves(x, prefix: str = "") -> dict:
    """{dotted path: leaf value} of a JSON-like object (lists indexed [i]); floats are kept exact."""
    out: dict = {}
    if isinstance(x, dict):
        for k in sorted(x, key=str):
            out.update(leaves(x[k], f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(x, (list, tuple)):
        for i, v in enumerate(x):
            out.update(leaves(v, f"{prefix}[{i}]"))
        if not x:
            out[prefix] = []
    else:
        out[prefix] = x
    return out


def diff_paths(a: dict, b: dict) -> list[str]:
    la, lb = leaves(a), leaves(b)
    return sorted(p for p in set(la) | set(lb) if la.get(p, "<absent>") != lb.get(p, "<absent>") and not _nan_equal(la.get(p), lb.get(p)))


def _nan_equal(x, y) -> bool:
    return isinstance(x, float) and isinstance(y, float) and x != x and y != y


def classify(path: str) -> str:
    """meta (provenance of the run itself) | refinement (the refinement / mask-evidence bookkeeping of `support`) | identity (item ids, names, kinds, mask ids, nutrition provenance kind,
    status, prompts, plated gate: what an M cell must share with its automatic cell) | downstream (every other number: volumes, masses, kcal, the lift, the carve gate ... that the poses can move)."""
    if META_RE.match(path):
        return "meta"
    if REFINE_RE.match(path):
        return "refinement"
    m = re.match(r"^items\[\d+\]\.(\w+)", path)
    if m and m.group(1) in IDENTITY_ITEM:
        return "identity"
    if re.match(r"^items\[\d+\]\.nutrition_provenance\.kind$", path) or path in ("status", "prompt_names", "name_list", "name_counts", "plated_gate.plated", "arm", "cap", "set", "scene") \
            or path.startswith(("prompt_names[", "name_list[", "name_counts.", "vlm_names", "names_source", "schema_version")):
        return "identity"
    if re.match(r"^items\[\d+\]$", path) or re.match(r"^items(\.|$)", path):
        return "identity"
    return "downstream"


def compare_runs(auto: dict, m: dict) -> dict:
    """{class: [paths]} of the leaves that differ between an automatic run JSON and its M run JSON.  An absent item (different item count) shows up as `identity` paths."""
    out: dict = {"meta": [], "refinement": [], "identity": [], "downstream": []}
    for p in diff_paths(auto, m):
        out[classify(p)].append(p)
    return out


# ------------------------------------------------------------------------------------------------------------------------------ plumbing check (pose refinement neutralised)
@contextlib.contextmanager
def neutralised(support_local: bool = False):
    """foodscan.main.SETTINGS with the pose refinement OFF (and support_local as given) for BOTH orders: what remains different between an automatic and an M run is then only whether the masks exist
    before the (disabled) refinement and `support_local` (mask evidence) -- the plumbing of family M, not its effect."""
    from foodscan import main as M
    saved = dict(M.SETTINGS)
    M.SETTINGS.update(pose_refine=False, support_local=support_local)
    try:
        yield
    finally:
        M.SETTINGS.clear()
        M.SETTINGS.update(saved)


def _link_inputs(src: Path, dst: Path, caps: list[str], scenes: list[str]) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for sub in ("dump", "dumpb", "names8b", "a5"):
        if (src / sub).exists() and not (dst / sub).exists():
            (dst / sub).symlink_to((src / sub).resolve())
    if not (dst / "cache").exists() and (src / "cache").exists():
        shutil.copytree(src / "cache", dst / "cache")
    (dst / "lists").mkdir(exist_ok=True)
    for cap in caps:
        keep = [ln for ln in (src / "lists" / f"{cap}.txt").read_text().splitlines() if ln.strip() and Path(ln.split("\t")[1].strip()).name in scenes]
        (dst / "lists" / f"{cap}.txt").write_text("\n".join(keep) + "\n")


def plumbing_check(inputs: Path, scratch: Path, scenes: list[str], arms: list[str], poses: str = "arkit", support_local: bool = False) -> dict:
    """For each (arm, scene): the automatic run and the M run with the refinement switched off in both; both are written under `scratch`; report the differing leaves by class.  Pass = nothing but
    meta and refinement-bookkeeping differs (support_local off: also `support.mask_evidence` equal)."""
    caps = sorted({C.ARM_SPEC[a][0] for a in arms})
    auto_root, m_root = Path(scratch) / "auto", Path(scratch) / "m"
    for r in (auto_root, m_root):
        _link_inputs(Path(inputs), r, caps, scenes)
    rows = []
    with neutralised(support_local):
        for arm in arms:
            cap = C.ARM_SPEC[arm][0]
            for c, sset, sd in read_units(auto_root, [cap]):
                FR.run_arm(arm, c, sset, sd, auto_root, poses)
                run_arm_m(arm, c, sset, sd, m_root, auto_root, poses)
                a = json.loads(auto_json_path(auto_root, arm, sset, sd.name).read_text())
                m = json.loads(auto_json_path(m_root, arm, sset, sd.name).read_text())
                d = compare_runs(a, m)
                za, zm = np.load(auto_json_path(auto_root, arm, sset, sd.name).with_suffix(".lift.npz"), allow_pickle=True), np.load(auto_json_path(m_root, arm, sset, sd.name).with_suffix(".lift.npz"), allow_pickle=True)
                lift_equal = bool(np.array_equal(za["lift_label"], zm["lift_label"]) and np.array_equal(za["xyz"], zm["xyz"]))
                ok = not d["identity"] and not d["downstream"] and lift_equal
                rows.append({"arm": arm, "scene": sd.name, "support_local": support_local, "n_items": len(a.get("items", [])), "volumes_identical": all(
                    x.get("volume_pipeline_ml") == y.get("volume_pipeline_ml") for x, y in zip(a.get("items", []), m.get("items", []))), "lift_identical": lift_equal,
                    "differs": {k: v[:12] for k, v in d.items()}, "n_differ": {k: len(v) for k, v in d.items()}, "pass": bool(ok)})
                print("check", arm, sd.name, "PASS" if ok else "FAIL", {k: len(v) for k, v in d.items()}, flush=True)
    return {"support_local": support_local, "cells": rows, "pass": all(r["pass"] for r in rows) and bool(rows)}


# ------------------------------------------------------------------------------------------------------------------------------ CLI
def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["run", "price", "check"])
    ap.add_argument("--root", type=Path)
    ap.add_argument("--auto-root", type=Path)
    ap.add_argument("--arms", default=",".join(FAMM_ARMS))
    ap.add_argument("--cap", default=None, help="use this capture tag for every arm (real scans: R)")
    ap.add_argument("--poses", default="arkit")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--inputs", type=Path, help="check: an automatic root whose dump / dumpb / names8b / a5 / cache / lists are the inputs")
    ap.add_argument("--scratch", type=Path, help="check: output directory (two roots are made under it)")
    ap.add_argument("--scenes", default=None, help="check: comma-separated scene names")
    ap.add_argument("--support-local", action="store_true", help="check: leave support_local ON in both orders (default OFF)")
    ap.add_argument("--out", type=Path, default=None, help="check: write the result JSON here")
    a = ap.parse_args(argv)
    arms = a.arms.split(",")
    if a.stage == "run":
        stage_run(a.root, a.auto_root, arms, a.cap, a.poses, a.shard, a.nshards, a.force, a.retry_errors)      # error rows are written and counted by the scorer; the array task itself did its job
    elif a.stage == "price":
        if FR.stage_price(a.root, arms, a.cap):
            raise SystemExit(3)
    else:
        res = plumbing_check(a.inputs, a.scratch, a.scenes.split(","), arms, a.poses, a.support_local)
        if a.out:
            _atomic_json(a.out, res)
        print("plumbing check:", "PASS" if res["pass"] else "FAIL", len(res["cells"]), "cells", flush=True)
        if not res["pass"]:
            raise SystemExit(4)


if __name__ == "__main__":
    main()
