"""Size supplement of the posereal study (docs/POSE_REALISTIC.md amendments A6 and A7): the dual-estimator item rows (stock gate, forced carve, plane closing; GT masks) under the pose conditions RF and G
(and C0 on 16 scenes) for the 285 plates of the spent sealed set (S285), the 95 validation plates (V95) and, as rehearsal and gate G6, the 21 DEV plates (D21).  New file; nothing of the posereal
generator, of `eval.corrfit_dual_run` or of `foodscan/` is edited.

    python -m eval.par_size pre    --out OUT [--s-root S] [--p-root P]    lists + link farm + gate G1 on every scan of S285 and V95 + one run list per set and condition (exit 0, 2 inputs, 4 farm, 5 NOTHING is left to run)
    python -m eval.par_size plan   --list FILE --chunk N --index K                the scene ids of array task K (one per line)
    python -m eval.par_size run    --set S285|V95|D21 --conds RF[,G,C0] --caps T0,T2 --list FILE (--chunk N --index K | --scenes a,b) --orig FARM --out OUT --work DIR [--fallback-list F] [--manifest M --split-json J]
    python -m eval.par_size budget --status FILE --job par_sz_rf --max-hours 20   (exit 7 when the task-hours of that job in the status file exceed the budget: the stop rule of A7 item 6)

Scenes are always taken from explicit lists.  S285 and V95 are read from the lists the sealed run and the validation chain read (`$S/frozen/confirm/sealed/lists/main/{T0,T2}.txt`, `$S/valdev/lists/{T0,T2}.txt`), pinned
below by sha256 together with the sha256 of the explicit id lists (results/confirmcap/primary/confirm_plates_both.txt, results/valcap/val_plates_both.txt) and the scan roots; a changed list, a changed root or an
id that is not on the list stops the job.  `run` refuses any scene that is not on the run list (the explicit list that `pre` wrote after gate G1).

Amendment A7 (recipe v2).  Half of the scenes of S285 and V95 are recipe v2: their specs carry the flags `rot` and `traj`, so the generator scaled the recorded pose noise before the walk and RF (rotation x 0.5,
G_fix) would stack on that (O14).  A scene is recipe-v1 when its spec and its gt.json carry no recipe record (positive evidence only: anything else, an unreadable file included, is v2).  RF runs on recipe-v1 scenes
that pass EVERY leg of G1 and never on a v2 scene (`run` refuses it by itself, whatever the list says).  G and C0 do not use the noise model: they run on every listed scene whose NUMERIC legs of G1 pass (stock
regeneration, kappa 0, frame counts; plus the integrity legs: inputs readable, per-frame files present), v1 and v2 alike; the recipe leg of G1 does not apply to them.  The 5 % rule of A6 item 6 is applied per
set, condition and recipe stratum: a stratum with more than 5 % failing scenes is not run under that condition, the other stratum still is.  Fallback for G on the v2 stratum: when more than 5 % of the v2 scenes of
a set fail the stock-regeneration leg ("as a whole"), criteria (i) kappa 0 equals the spec's true poses, (ii) the frame counts agree, (iii) every exported pose lies within 5 cm and 10 degrees of the true pose of the
same frame are applied to EVERY v2 scan of the set instead of the stock leg, and the scans run through it carry the mark g_scope = fallback.  C0 needs no generated pose: in that regime a v2 scene needs only the
integrity legs for C0.

`pre` (A6 items 5 and 6, A7 item 2).  1. verifies the pins; 2. builds the link farm `<out>/orig/<arm>/{scans,specs}/<scene>` (symbolic links to the true scan and spec directories; `par_posereal.farm_plan` /
`build_farm`: all or nothing for both sets); 3. gate G1 on every scan of both captures through `par_posereal.check_scan` UNCHANGED (generator reproduces the exported poses to 1e-9, kappa 0 equals the spec GT, frame
counts, per-frame files, O14: a spec recipe with `rot` or `traj` fails), plus one cross-check of this file (gt.json `recipe` against the spec's); every failure is recorded with the LEG it belongs to (stock, kappa0,
frames, recipe, files, inputs); 4. per set, condition and stratum the decision above; 5. writes `<out>/lists/<SET>.<COND>.run.txt` for RF and G of S285 and V95 and for C0 of S285 (the C0 subset: 16 scenes drawn
without replacement from the sorted S285 list with `numpy.random.default_rng(20261204)`, pinned below, 9 v1 and 7 v2, intersected with the C0 decision), `<SET>.G.fallback.txt` (the scenes run under G through the
fallback; only in that regime), `D21.run.txt` (`$S/lowring/lists/plates21.txt`, which must lie in the DEV-40 list), `pre/g1_sz.json` (every scan, every scene with its legs and decisions) and `pre/scenes_sz.tsv`.
A stratum that fails the 5 % rule is named in `pre/NOT_RUN.txt`; the job exits 5 only when no list of RF / G of any set is left, otherwise 0 and the tasks of an array without a list fail with exit 2.

`run` (A6 item 4).  For its scenes x captures x conditions: generates the variant of RF / G in a task-local work directory with `par_posereal.gen_variant` (G1 inside; for G with the recipe leg removed or, on a scene of
the fallback list, replaced by criteria (i) to (iii)), runs `eval.corrfit_dual_run.main` UNCHANGED with
`--paths --list L --poses pipeline --depth pipeline --masks gt --retry-errors` on the variant (C0: on the original scan), moves its json to `<out>/<set>/<capture>__<cond>/<scene>.json`, writes the per-scan sidecar
`<out>/<set>/<capture>__<cond>/side/<scene>.json` (the sidecar is kept out of the collector's `s*.json` glob), removes the variant, skips a scan that is done and retries an errored one.  Sidecar fields and where they
come from: gate on / off, sigma (mm), gate margin and the number of views come from the run json itself (`gate.used`, `gate.sigma_mm`, `gate.margin_mm`; views = the count in `gate.why`, else `scene_row.frames`, the source
is recorded); the refinement mode (accepted = `refine`, refused = any other) is NOT in the run json (`corrfit_dual_run` keeps only the gate block of `support`), so it comes from the runtime hooks of
`eval.par_posereal_run.install_hooks` (`foodscan.pose_refine.pose_refine` and `foodscan.run_meal.run`, restored after every scan), whose `build_sidecar` also gives the pose error of the poses given to and used by the fusion.
The recipe stratum (`recipe` = v1 | v2, read from the scan's own spec and gt.json) and the mark `g_scope` (g1 | fallback | as_is for C0) are in the sidecar.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import sys
import time
import traceback
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from eval import par_posereal as PP

S_ROOT = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
P_ROOT = "/nfs/roberts/project/cpsc4900/cpsc4900_njl36"
SETS = ("S285", "V95", "D21")
FARM_SETS = ("S285", "V95")                     # the sets read through the link farm built by `pre`; D21 is read through the farm of amendment A5 ($S/par/orig)
CAPTURES = ("T0", "T2")
CONDS = ("RF", "G", "C0")                       # RF the matched model, G the true poses, C0 the scan's own exported poses (A6 item 3; V95 is run under G as well: A7 item 2)
STRATA = ("v1", "v2")                           # A7: the recipe strata of a set (v1: no recipe record in the spec and the gt.json; v2: every other scene)
MAX_FAIL_SHARE = 0.05                           # A6 item 6 / A7 item 2: more than 5 % of the scenes of a stratum fail -> the stratum is not run under that condition
BUDGET_RF_H = 20.0                              # A7 item 6: the RF array of S285 may use 20 task-hours, the later arrays are cancelled above that
FALLBACK_T_M, FALLBACK_R_DEG = 0.05, 10.0       # A7 item 2 (iii): every exported pose within 5 cm and 10 degrees of the true pose of the same frame
(LEG_STOCK, LEG_KAPPA0, LEG_FRAMES, LEG_RECIPE, LEG_FILES, LEG_INPUTS, LEG_OTHER) = ("stock", "kappa0", "frames", "recipe", "files", "inputs", "other")   # the legs of gate G1 a reason belongs to
NUMERIC_LEGS = (LEG_STOCK, LEG_KAPPA0, LEG_FRAMES)                     # A7 item 2: the stock regeneration reproduces the exported poses; kappa 0 equals the true poses; the frame counts agree
INTEGRITY_LEGS = (LEG_FILES, LEG_INPUTS, LEG_OTHER)                    # a scan whose inputs cannot be read or whose per-frame files are missing cannot be run under any condition
DUAL_TAG = "dual_ppipeline_dpipeline_adopted"   # the directory `eval.corrfit_dual_run` writes under its --out (tag_of("pipeline", "pipeline", "adopted", "gt"))
RUNNER_FLAGS = ("--paths", "--poses", "pipeline", "--depth", "pipeline", "--masks", "gt", "--retry-errors")     # A6 item 4 (A2 item 3), plus --list / --out / manifest per scan
C0_SEED, C0_N = 20261204, 16                    # A6 item 3: the C0 subset
# default_rng(20261204).choice(285, size=16, replace=False) on the sorted S285 list, drawn with numpy 1.26.4 on 2026-12-04 (the cluster has numpy 2.5.3; `pre` redraws and records whether the stream agrees)
C0_INDEX_PIN = (280, 245, 235, 0, 95, 233, 123, 29, 221, 58, 54, 96, 82, 140, 176, 179)
RECIPE_WORDS = "recipe flags"                   # the wording of the O14 reasons of par_posereal.g1_numbers and of the cross-check below
EXIT_INPUTS, EXIT_FARM, EXIT_NOT_RUN, EXIT_FAILED, EXIT_REFUSED, EXIT_BUDGET = 2, 4, 5, 6, 3, 7


@dataclass(frozen=True)
class SetPin:
    """The pinned inputs of one set: sha256 of the explicit id list (ids joined by newlines, with a final newline: the hash of the list file), the two list files the sealed run / the validation chain read (path
    relative to $S and sha256) and the scan root every listed directory must lie in (relative to $S)."""
    name: str
    ids_sha256: str
    n: int
    lists: dict
    roots: dict


PINS = {
    "S285": SetPin("S285", "d3d90d12b9d31f334f0e92978bbeadfe75db867759cc3b28a0269cd2b608b265", 285,
                   {"T0": ("frozen/confirm/sealed/lists/main/T0.txt", "48d97ea7f5c3e57ca3f114104249d4416545f414588eccc55174d06e3ec3bf75"),
                    "T2": ("frozen/confirm/sealed/lists/main/T2.txt", "20b05c678a3622eccd6df85786a39dcee85667934969349fb2470485f97f4ea4")},
                   {"T0": "nightgen2/gen/scans", "T2": "confirmcap/T2/scans"}),
    "V95": SetPin("V95", "011012e0f62bd2436ae6b041e78cbcc2eafb4ec55bc5b02eb931d9ca6aa7ff54", 95,
                  {"T0": ("valdev/lists/T0.txt", "2b18ca692463e86ead65279c7f3e70ae984c67b39cc5dd480c4eb4f28901a9db"),
                   "T2": ("valdev/lists/T2.txt", "9cff78e002ff3f89ee50054e858f0f6f85dd3573c4dd905af26de7c3122145ae")},
                  {"T0": "nightgen2/gen/scans", "T2": "valcap/T2/scans"}),
}


class SzError(Exception):
    """An input problem of the pre-flight (a pin that does not hold, a malformed list): exit code 2."""


def _write_json(path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float))
    os.replace(tmp, path)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def ids_sha256(ids) -> str:
    """The hash of an explicit id list: the ids, one per line, final newline (= the sha256 of confirm_plates_both.txt / val_plates_both.txt)."""
    return sha256_bytes(("\n".join(ids) + "\n").encode())


# ------------------------------------------------------------------------------------------------------------- lists and pins
def read_two_col(path) -> list:
    """Lines `<set><TAB><scan dir>` -> [(set, dir)]; blank lines are skipped, any other line must have exactly two non-empty columns."""
    out = []
    for k, ln in enumerate(Path(path).read_text().splitlines(), 1):
        if not ln.strip():
            continue
        cols = ln.split("\t")
        if len(cols) != 2 or not cols[0].strip() or not cols[1].strip():
            raise SzError(f"{path}: line {k} is not '<set><TAB><scan dir>'")
        out.append((cols[0].strip(), cols[1].strip()))
    return out


def load_set(pin: SetPin, s_root) -> dict:
    """Read and verify the two pinned list files of a set.  Every problem is collected and raised together (SzError): a list file that is missing or whose sha256 differs from the pin, a malformed line, a scan
    directory outside the pinned root of its capture, T0 and T2 ids that differ or are not distinct and sorted, the wrong number of scenes, the ids hash.  Returns {"ids", "T0", "T2" ([(set, dir)]), "files"}."""
    s_root = Path(s_root)
    problems: list = []
    got: dict = {}
    files: dict = {}
    for cap in CAPTURES:
        rel, want = pin.lists[cap]
        p = s_root / rel
        if not p.is_file():
            problems.append(f"{pin.name} {cap}: the list {p} does not exist")
            continue
        raw = p.read_bytes()
        files[cap] = {"path": str(p), "sha256": sha256_bytes(raw), "pinned": want}
        if files[cap]["sha256"] != want:
            problems.append(f"{pin.name} {cap}: {p} has sha256 {files[cap]['sha256']}, the pin is {want}")
            continue
        try:
            rows = read_two_col(p)
        except SzError as e:
            problems.append(str(e))
            continue
        root = str(s_root / pin.roots[cap])
        bad = [d for _, d in rows if str(Path(d).parent) != root]
        if bad:
            problems.append(f"{pin.name} {cap}: {len(bad)} scan directories are not directly under {root}, e.g. {bad[:2]}")
        got[cap] = rows
    ids: list = []
    if set(got) == set(CAPTURES):
        i0, i2 = [Path(d).name for _, d in got["T0"]], [Path(d).name for _, d in got["T2"]]
        if i0 != i2:
            problems.append(f"{pin.name}: the T0 and T2 lists name different scenes or another order")
        ids = i0
        if len(set(ids)) != len(ids):
            problems.append(f"{pin.name}: a scene is listed twice")
        if ids != sorted(ids):
            problems.append(f"{pin.name}: the ids are not sorted")
        if len(ids) != pin.n:
            problems.append(f"{pin.name}: {len(ids)} scenes, the pin is {pin.n}")
        if ids_sha256(ids) != pin.ids_sha256:
            problems.append(f"{pin.name}: the ids hash is {ids_sha256(ids)}, the pin is {pin.ids_sha256}")
    if problems:
        raise SzError("; ".join(problems))
    return {"ids": ids, "T0": got["T0"], "T2": got["T2"], "files": files}


def c0_draw_indices(n_items: int, seed: int = C0_SEED, k: int = C0_N) -> list:
    """The C0 subset of A6 item 3 as indices: `numpy.random.default_rng(seed).choice(n_items, size=k, replace=False)`."""
    return [int(i) for i in np.random.default_rng(seed).choice(n_items, size=min(k, n_items), replace=False)]


def c0_subset(ids) -> tuple:
    """(the 16 scenes of the C0 subset in draw order, a record).  Drawn without replacement from the sorted list; for the 285 scenes of S285 the pinned indices are used (the stream of `Generator.choice` is
    not promised across numpy versions: the redraw is compared with the pin and the record says whether it agrees)."""
    s = sorted(ids)
    drawn = c0_draw_indices(len(s))
    use = list(C0_INDEX_PIN) if len(s) == 285 else drawn
    note = {"seed": C0_SEED, "n": C0_N, "numpy": np.__version__, "drawn_indices": drawn, "used_indices": use, "pinned": len(s) == 285, "draw_equals_used": drawn == use}
    return [s[i] for i in use], note


def chunk_scenes(ids, chunk: int, index: int) -> list:
    """The scenes of array task `index`: ids[index * chunk : (index + 1) * chunk] (an index beyond the list gives an empty chunk)."""
    if chunk < 1 or index < 0:
        raise ValueError(f"chunk {chunk} / index {index}")
    return list(ids[index * chunk:(index + 1) * chunk])


def n_tasks(n_scenes: int, chunk: int) -> int:
    return -(-int(n_scenes) // int(chunk))


def read_ids(path) -> list:
    """An explicit scene list: the first column of every non-blank line."""
    return [ln.split()[0] for ln in Path(path).read_text().splitlines() if ln.strip()]


# ------------------------------------------------------------------------------------------------------------- the pre-flight
def gt_recipe_record(scan):
    """The recipe record gt.json carries (synth.finalize writes `recipe` only when a flag is on; None otherwise)."""
    return json.loads((Path(scan) / "gt.json").read_text()).get("recipe")


def gt_recipe_flags(scan) -> list:
    """The recipe flags gt.json records."""
    return list((gt_recipe_record(scan) or {}).get("flags") or [])


def legs_of(reasons) -> list:
    """The legs of gate G1 that a list of failure reasons (`par_posereal.check_scan`, `g1_scan`) belongs to, each once, in the order of first mention: stock (the generator at stock parameters does not reproduce the
    exported poses), kappa0 (kappa 0 differs from the spec's true poses), frames (frame count differs from the spec's), recipe (O14: a recipe that rescales the pose noise), files (per-frame files missing), inputs
    (a file cannot be read, or there is no record), other (anything else: a frame subset's parent checks, which T0 and T2 do not have)."""
    legs: list = []
    for r in reasons:
        if "stock regeneration differs" in r:
            leg = LEG_STOCK
        elif "kappa = 0 differs" in r:
            leg = LEG_KAPPA0
        elif "frames but" in r and "spec frames" in r:
            leg = LEG_FRAMES
        elif RECIPE_WORDS in r:
            leg = LEG_RECIPE
        elif "missing files" in r:
            leg = LEG_FILES
        elif r.startswith("inputs:") or r.startswith("gt.json unreadable") or "no record" in r:
            leg = LEG_INPUTS
        else:
            leg = LEG_OTHER
        if leg not in legs:
            legs.append(leg)
    return legs


def g1_scan(scan, farm_root) -> dict:
    """Gate G1 of one scan: `par_posereal.check_scan` unchanged (numeric legs, per-frame files, O14), then the cross-check of this file: gt.json carrying a recipe flag that rescales the pose noise (rot / traj)
    while the spec does not fails the scan (recipe leg).  The record gets `recipe_gt` (the gt.json recipe record) and `legs` (the legs that failed)."""
    rec = PP.check_scan(scan, farm_root, integrity=True)
    try:
        gt_rec = gt_recipe_record(scan)
    except Exception as e:                                                                  # noqa: BLE001
        rec["reasons"].append(f"gt.json unreadable for the recipe cross-check: {e!r}")
        rec["ok"] = False
        rec["legs"] = legs_of(rec["reasons"])
        return rec
    flags = list((gt_rec or {}).get("flags") or [])
    rec["recipe_gt"] = gt_rec
    rec["recipe_gt_flags"] = flags
    spec_flags = list(((rec.get("recipe") or {}).get("flags")) or [])
    if set(flags) & set(PP.RECIPE_RESCALING) and not set(spec_flags) & set(PP.RECIPE_RESCALING):
        rec["reasons"].append(f"gt.json carries {RECIPE_WORDS} {flags} that rescale the pose noise, the spec does not ({spec_flags})")
        rec["ok"] = False
    rec["legs"] = legs_of(rec["reasons"])
    return rec


# ------------------------------------------------------------------------------------------------------------- A7: strata, scope per condition, the 5 % rule, the fallback
def recipe_stratum(*records) -> str:
    """The recipe stratum of a scene from the recipe records of its spec and gt.json (None / empty = no record): "v1" when none of them carries a record, or only a plain v1 record with no flag that rescales the
    pose noise (rot / traj); "v2" for every other recipe (a recipe whose flags rescale the noise, or any recipe that is not plain v1: RF is never run on it)."""
    for r in records:
        if not r:
            continue
        name = r.get("name") if isinstance(r, dict) else None
        flags = (r.get("flags") if isinstance(r, dict) else None) or []
        if name != "v1" or set(flags) & set(PP.RECIPE_RESCALING):
            return "v2"
    return "v1"


def scene_stratum(recs) -> str:
    """The stratum of a scene from the G1 records of its scans (`g1_scan`): v1 only on positive evidence, i.e. at least one record has read its spec and its gt.json and none of the records that did carries a recipe
    record.  A capture whose files cannot be read gives no evidence (the scene fails its inputs leg anyway); a scene with no readable record at all is v2 (RF never runs on a scene that is not positively v1)."""
    seen = False
    for r in recs:
        if not r or "spec" not in r or "recipe_gt" not in r:
            continue
        seen = True
        if recipe_stratum(r.get("recipe"), r.get("recipe_gt")) != "v1":
            return "v2"
    return "v1" if seen else "v2"


def scan_stratum(scan) -> tuple:
    """(stratum, record) of ONE scan directory from its own gt.json and spec, read again by the driver: the lists are not trusted for RF.  An unreadable file gives ("v2", {"error": ...})."""
    try:
        scan = Path(scan)
        gt = json.loads((scan / "gt.json").read_text())
        spec = json.loads(PP.find_spec(scan, gt).read_text())
    except Exception as e:                                                                  # noqa: BLE001
        return "v2", {"error": repr(e)[:200], "spec_recipe": None, "gt_recipe": None}
    return recipe_stratum(spec.get("recipe"), gt.get("recipe")), {"spec_recipe": spec.get("recipe"), "gt_recipe": gt.get("recipe")}


def pose_deviation(E, G) -> tuple:
    """(translation distance in metres, rotation angle in degrees) of every exported pose E[k] from the true pose G[k] of the same frame; arrays (n, 4, 4)."""
    E, G = np.asarray(E, float), np.asarray(G, float)
    t = np.linalg.norm(E[:, :3, 3] - G[:, :3, 3], axis=1)
    R = np.einsum("nij,nik->njk", E[:, :3, :3], G[:, :3, :3])                                   # R_E^T R_G
    cos = np.clip((np.trace(R, axis1=1, axis2=2) - 1.0) / 2.0, -1.0, 1.0)
    return t, np.degrees(np.arccos(cos))


def fallback_criteria(inp, dev_kappa0, legs) -> dict:
    """The criteria of the fallback for G on the v2 stratum (A7 item 2) for one scan: (i) kappa 0 equals the spec's true poses (`dev_kappa0` == 0 and no kappa0 leg), (ii) the frame counts agree (no frames leg),
    (iii) every exported pose of the scan lies within FALLBACK_T_M and FALLBACK_R_DEG of the true pose of the same frame (`inp.G`, the spec GT).  A shifted frame order fails (iii): successive orbit frames are 11 to 15 degrees
    and several centimetres apart."""
    own = np.array([r["transform"] for r in inp.rows], float).reshape(-1, 4, 4)
    G = np.asarray(inp.G, float).reshape(-1, 4, 4)
    t, ang = pose_deviation(own, G) if own.shape == G.shape else (np.array([]), np.array([]))
    c1 = dev_kappa0 == 0.0 and LEG_KAPPA0 not in legs
    c2 = LEG_FRAMES not in legs
    t_max, r_max = (float(t.max()), float(ang.max())) if t.size else (float("inf"), float("inf"))
    c3 = bool(t.size) and t_max <= FALLBACK_T_M and r_max <= FALLBACK_R_DEG
    return {"kappa0": bool(c1), "frames": bool(c2), "pose_dev": bool(c3), "t_max_m": t_max, "r_max_deg": r_max, "t_limit_m": FALLBACK_T_M, "r_limit_deg": FALLBACK_R_DEG, "ok": bool(c1 and c2 and c3)}


def fallback_of_record(rec) -> dict:
    """`fallback_criteria` for the G1 record of one scan (the inputs are loaded again from the record's scan directory)."""
    if not rec:
        return {"ok": False, "why": "no record"}
    try:
        inp = PP.load_inputs(rec["scan"])
    except Exception as e:                                                                  # noqa: BLE001
        return {"ok": False, "why": f"inputs: {e!r}"[:200]}
    return fallback_criteria(inp, rec.get("dev_kappa0"), rec.get("legs") or legs_of(rec.get("reasons") or []))


def five_percent_rule(n: int, n_fail: int) -> bool:
    """A6 item 6 / A7 item 2: a stratum with more than 5 % failing scenes is not run; exactly 5 % runs; an empty stratum has nothing to run."""
    return n > 0 and n_fail / n <= MAX_FAIL_SHARE


def v2_regime(ids, strata: dict, legs: dict) -> dict:
    """A7 item 2, the fallback regime of a set: the stock-regeneration leg fails on the v2 stratum "as a whole" when MORE than 5 % of its v2 scenes have a scan that fails that leg."""
    v2 = [s for s in ids if strata[s] == "v2"]
    fail = [s for s in v2 if any(LEG_STOCK in legs[s][c] for c in CAPTURES)]
    return {"n_v2": len(v2), "n_stock_leg_fail": len(fail), "share": (len(fail) / len(v2)) if v2 else 0.0, "stock_leg_fail": fail, "fallback": bool(v2) and len(fail) / len(v2) > MAX_FAIL_SHARE}


def scene_status(cond: str, stratum: str, legs_by_cap: dict, fb_by_cap: dict | None, fallback_regime: bool) -> tuple:
    """(status, why) of one scene under one condition.  status: run | fail | n/a (RF on a v2 scene: not defined).
    RF: v1 only; every leg of G1 must pass (the recipe leg included).  G: no leg but the recipe leg may fail; on a v2 scene in the fallback regime the stock leg is replaced by the criteria (i) to (iii) of both
    captures (`fb_by_cap`).  C0: like G, and in the fallback regime a v2 scene needs only the integrity legs (no generated pose)."""
    allegs = {leg for c in CAPTURES for leg in legs_by_cap[c]}
    if cond == "RF":
        if stratum != "v1":
            return "n/a", "RF is not defined for recipe-v2 scenes (A7 item 2, O14)"
        return ("run", "") if not allegs else ("fail", "legs failed: " + ",".join(sorted(allegs)))
    if stratum == "v2" and fallback_regime:
        bad = allegs & set(INTEGRITY_LEGS)
        if bad:
            return "fail", "legs failed: " + ",".join(sorted(bad))
        if cond == "C0":
            return "run", ""
        crit = [c for c in CAPTURES if not (fb_by_cap or {}).get(c, {}).get("ok")]
        return ("run", "") if not crit else ("fail", "fallback criteria (A7 item 2) failed on " + ",".join(crit))
    bad = allegs - {LEG_RECIPE}
    return ("run", "") if not bad else ("fail", "legs failed: " + ",".join(sorted(bad)))


def decide_set(name: str, ids, records: list, fallback_of=None) -> dict:
    """The A7 decision of one set from the G1 records of its scans (`g1_scan`, keys set / arm / scene): the stratum of every scene, the legs that failed per capture, the regime of the v2 stratum, per scene and
    condition run | fail | n/a, per condition and stratum the 5 % rule, and the run lists.  `fallback_of(record) -> criteria` is called for the v2 scans of the set only in the fallback regime.  A scene fails when
    any of its scans fails (or has no record).  Returns {"set", "n_scenes", "strata", "regime", "scenes", "cond", "run", "g_fallback"}."""
    by_scene: dict = {s: {} for s in ids}
    for r in records:
        if r.get("set") == name and r.get("scene") in by_scene:
            by_scene[r["scene"]][r["arm"]] = r
    strata = {s: scene_stratum([by_scene[s].get(c) for c in CAPTURES]) for s in ids}
    legs = {s: {c: (list(by_scene[s][c].get("legs") if by_scene[s][c].get("legs") is not None else legs_of(by_scene[s][c]["reasons"])) if c in by_scene[s] else [LEG_INPUTS]) for c in CAPTURES} for s in ids}
    regime = v2_regime(ids, strata, legs)
    fb: dict = {}
    if regime["fallback"] and fallback_of is not None:
        for s in ids:
            if strata[s] == "v2":
                fb[s] = {c: fallback_of(by_scene[s].get(c)) for c in CAPTURES}
    scenes: dict = {}
    for s in ids:
        rec = {"stratum": strata[s], "legs": legs[s]}
        if s in fb:
            rec["fallback"] = fb[s]
        for cond in CONDS:
            st, why = scene_status(cond, strata[s], legs[s], fb.get(s), regime["fallback"])
            rec[cond] = {"status": st, "why": why}
        scenes[s] = rec
    cond_sum: dict = {c: {} for c in CONDS}
    run: dict = {c: [] for c in CONDS}
    for cond in CONDS:
        for stratum in STRATA:
            sc = [s for s in ids if strata[s] == stratum]
            if cond == "RF" and stratum == "v2":
                cond_sum[cond][stratum] = {"n": len(sc), "defined": False, "n_fail": 0, "share_fail": 0.0, "run": False, "failed": [], "why": "RF is not defined for recipe-v2 scenes (A7 item 2, O14)"}
                continue
            failed = [s for s in sc if scenes[s][cond]["status"] == "fail"]
            ok = five_percent_rule(len(sc), len(failed))
            cond_sum[cond][stratum] = {"n": len(sc), "defined": True, "n_fail": len(failed), "share_fail": (len(failed) / len(sc)) if sc else 0.0, "run": ok, "failed": failed,
                                       "reasons_first_six": {s: scenes[s][cond]["why"] for s in failed[:6]}}
            if ok:
                run[cond] += [s for s in sc if scenes[s][cond]["status"] == "run"]
    run = {c: sorted(v) for c, v in run.items()}
    g_fb = sorted(s for s in run["G"] if strata[s] == "v2" and regime["fallback"])
    return {"set": name, "n_scenes": len(ids), "max_share": MAX_FAIL_SHARE, "strata": {k: sum(1 for s in ids if strata[s] == k) for k in STRATA}, "regime": regime, "scenes": scenes, "cond": cond_sum,
            "run": run, "g_fallback": g_fb}


def write_arm_lists(sets: dict, lists_dir) -> None:
    """`<lists>/<SET>.txt` (the explicit id list) and `<lists>/<SET>/<arm>.txt` (lines `<arm><TAB><scan dir>`, the format of the lowring lists that `par_posereal.farm_plan` reads)."""
    lists_dir = Path(lists_dir)
    for name, st in sets.items():
        (lists_dir / name).mkdir(parents=True, exist_ok=True)
        (lists_dir / f"{name}.txt").write_text("".join(f"{s}\n" for s in st["ids"]))
        for cap in CAPTURES:
            (lists_dir / name / f"{cap}.txt").write_text("".join(f"{cap}\t{d}\n" for _, d in st[cap]))


def build_farms(sets: dict, lists_dir, farm_root) -> dict:
    """All or nothing for both sets: `par_posereal.farm_plan` of every set first; when any problem exists no link is made at all, otherwise `build_farm` for each set (idempotent)."""
    problems: list = []
    for name, st in sets.items():
        _, pr = PP.farm_plan(Path(lists_dir) / name, CAPTURES, st["ids"], farm_root)
        problems += [f"{name}: {p}" for p in pr]
    rep = {"gate": "farm", "farm_root": str(farm_root), "sets": list(sets), "problems": problems, "links": [], "ok": False}
    if problems:
        return rep
    for name, st in sets.items():
        sub = PP.build_farm(Path(lists_dir) / name, CAPTURES, st["ids"], farm_root)
        rep["links"] += [{**x, "set": name} for x in sub["links"]]
        rep["problems"] += [f"{name}: {p}" for p in sub["problems"]]
    rep["ok"] = not rep["problems"]
    return rep


def d21_scenes(s_root, p_root, n: int = 21) -> list:
    """The 21 DEV plates (`$S/lowring/lists/plates21.txt`), each of which must lie in the DEV-40 list (`$P/volseg/lists/all.txt`) as the earlier par_* scripts check."""
    ids = read_ids(Path(s_root) / "lowring" / "lists" / "plates21.txt")
    dev40 = [ln.split("\t")[-1].strip() for ln in (Path(p_root) / "volseg" / "lists" / "all.txt").read_text().splitlines() if ln.strip()]
    names = {Path(d).name for d in dev40}
    bad = [s for s in ids if s not in names]
    if bad or len(ids) != n or len(set(ids)) != n:
        raise SzError(f"D21: {len(ids)} scenes ({len(set(ids))} distinct, expected {n}), not in the DEV-40 list: {bad[:5]}")
    return ids


def short_set(dec: dict) -> dict:
    """A set decision of `decide_set` without its per-scene tables and lists (what pre_sz.json and the aggregation carry): the strata, the regime, per condition and stratum the 5 % rule, the sizes of the run lists."""
    out = {k: v for k, v in dec.items() if k not in ("scenes", "run", "g_fallback")}
    out["regime"] = {k: v for k, v in dec["regime"].items() if k != "stock_leg_fail"}
    out["cond"] = {c: {s: {k: v for k, v in d.items() if k not in ("failed", "reasons_first_six")} for s, d in by.items()} for c, by in dec["cond"].items()}
    out["n_run"] = {c: len(v) for c, v in dec["run"].items()}
    out["n_g_fallback"] = len(dec["g_fallback"])
    return out


def write_scene_table(path, sets_dec: dict) -> None:
    """pre/scenes_sz.tsv: one line per scene: set, scene, stratum, the legs that failed at T0 and T2, and the status of RF, G and C0 (run | fail | n/a) with the way G was admitted (g1 | fallback)."""
    lines = ["set\tscene\tstratum\tlegs_T0\tlegs_T2\tRF\tG\tC0\tg_path\tnote"]
    for name, dec in sets_dec.items():
        for s, r in dec["scenes"].items():
            g_path = ("fallback" if (r["stratum"] == "v2" and dec["regime"]["fallback"]) else "g1") if r["G"]["status"] == "run" else ""
            note = "; ".join(f"{c}: {r[c]['why']}" for c in CONDS if r[c]["status"] == "fail")
            lines.append("\t".join([name, s, r["stratum"], ",".join(r["legs"]["T0"]) or "-", ",".join(r["legs"]["T2"]) or "-", r["RF"]["status"], r["G"]["status"], r["C0"]["status"], g_path, note]))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines) + "\n")


def preflight(out, s_root=S_ROOT, p_root=P_ROOT, pins=None, log=print, d21_n: int = 21) -> int:
    """Everything `par_sz_pre` does (module doc); returns the exit code.  Writes <out>/pre/{pre_sz,farm_sz,g1_sz}.json, pre/scenes_sz.tsv and <out>/lists/* (amendment A7: one run list per set and condition)."""
    t0 = time.time()
    out = Path(out)
    pins = pins or PINS
    lists_dir, farm_root, pre_dir = out / "lists", out / "orig", out / "pre"
    for d in (lists_dir, farm_root, pre_dir):
        d.mkdir(parents=True, exist_ok=True)
    (pre_dir / "NOT_RUN.txt").unlink(missing_ok=True)                                         # written again only by a pre-flight that gets as far as the G1 decision
    rec: dict = {"stage": "par_sz_pre", "amendment": "A6, A7", "s_root": str(s_root), "pins": {n: {"ids_sha256": p.ids_sha256, "n": p.n, "lists": p.lists, "roots": p.roots} for n, p in pins.items()}}
    try:
        sets = {name: load_set(pin, s_root) for name, pin in pins.items()}
        d21 = d21_scenes(s_root, p_root, d21_n)
    except SzError as e:
        rec.update(ok=False, exit=EXIT_INPUTS, error=str(e))
        _write_json(pre_dir / "pre_sz.json", rec)
        log(f"PRE-FLIGHT STOP (inputs): {e}")
        return EXIT_INPUTS
    rec["files"] = {n: s["files"] for n, s in sets.items()}
    log(f"pins hold: " + ", ".join(f"{n} {len(s['ids'])} scenes" for n, s in sets.items()) + f"; D21 {len(d21)} scenes")
    write_arm_lists(sets, lists_dir)
    farm = build_farms(sets, lists_dir, farm_root)
    _write_json(pre_dir / "farm_sz.json", farm)
    rec["farm"] = {"ok": farm["ok"], "n_links": len(farm["links"]), "problems": farm["problems"][:20]}
    if not farm["ok"]:
        rec.update(ok=False, exit=EXIT_FARM)
        _write_json(pre_dir / "pre_sz.json", rec)
        log(f"FARM FAIL: {len(farm['problems'])} problems, e.g. {farm['problems'][:3]}")
        return EXIT_FARM
    log(f"FARM PASS: {len(farm['links'])} links under {farm_root}")
    records: list = []
    n_total = sum(len(s["ids"]) for s in sets.values()) * len(CAPTURES)
    for name, st in sets.items():
        for cap in CAPTURES:
            for k, sc in enumerate(st["ids"]):
                r = g1_scan(farm_root / cap / "scans" / sc, farm_root)
                r.update(set=name, arm=cap)
                records.append(r)
                if (len(records) % 50) == 0 or not r["ok"] and len(records) <= 3:
                    log(f"G1 {len(records)} of {n_total} scans, {sum(not x['ok'] for x in records)} failed so far ({time.time() - t0:.0f} s)")
    decs = {name: decide_set(name, st["ids"], records, fallback_of_record) for name, st in sets.items()}
    g1 = {"gate": "G1", "amendment": "A6 item 6, A7 item 2", "tol": PP.G1_TOL, "n_scans": len(records), "n_expected": n_total, "max_fail_share": MAX_FAIL_SHARE, "sets": {n: short_set(d) for n, d in decs.items()},
          "scenes": {n: d["scenes"] for n, d in decs.items()}, "max_dev_stock": max((r.get("dev_stock", 0.0) for r in records), default=None),
          "max_dev_kappa0": max((r.get("dev_kappa0", 0.0) for r in records), default=None), "scans": records}
    _write_json(pre_dir / "g1_sz.json", g1)
    write_scene_table(pre_dir / "scenes_sz.tsv", decs)
    rec["g1"] = g1["sets"]
    for n, d in decs.items():
        rg = d["regime"]
        log(f"G1 {n}: {d['strata']['v1']} v1 and {d['strata']['v2']} v2 scenes; the stock leg fails on {rg['n_stock_leg_fail']} of {rg['n_v2']} v2 scenes ({100 * rg['share']:.1f} %): " +
            ("FALLBACK regime for G on v2 (A7 item 2)" if rg["fallback"] else "no fallback"))
        for cond in CONDS:
            for stratum in STRATA:
                c = d["cond"][cond][stratum]
                if c["defined"] and c["n"]:
                    log(f"  {n} {cond} {stratum}: {c['n_fail']} of {c['n']} scenes fail ({100 * c['share_fail']:.1f} %) -> " + ("RUN" if c["run"] else f"NOT RUN: more than {100 * MAX_FAIL_SHARE:.0f} % fail"))
    for name in sets:                                                                        # a stale run list of an earlier pre-flight (or of stage SZ-1) can never be read: it is removed first
        for cond in CONDS:
            (lists_dir / f"{name}.{cond}.run.txt").unlink(missing_ok=True)
        (lists_dir / f"{name}.G.fallback.txt").unlink(missing_ok=True)
        (lists_dir / f"{name}.run.txt").unlink(missing_ok=True)
    (lists_dir / "S285.c0.run.txt").unlink(missing_ok=True)
    (lists_dir / "D21.run.txt").unlink(missing_ok=True)
    runs: dict = {}
    for name, d in decs.items():
        for cond in ("RF", "G"):
            if d["run"][cond]:
                (lists_dir / f"{name}.{cond}.run.txt").write_text("".join(f"{s}\n" for s in d["run"][cond]))
                runs[f"{name}.{cond}"] = d["run"][cond]
        if d["g_fallback"]:
            (lists_dir / f"{name}.G.fallback.txt").write_text("".join(f"{s}\n" for s in d["g_fallback"]))
    if "S285" in decs:                                                                       # C0 only on the pinned subset of S285 (A6 item 3), 9 v1 and 7 v2 scenes
        sub, note = c0_subset(sets["S285"]["ids"])
        c0_ok = set(decs["S285"]["run"]["C0"])
        kept = sorted(s for s in sub if s in c0_ok)
        if kept:
            (lists_dir / "S285.C0.run.txt").write_text("".join(f"{s}\n" for s in kept))
            runs["S285.C0"] = kept
        by_st = {k: sorted(s for s in sub if decs["S285"]["scenes"][s]["stratum"] == k) for k in STRATA}
        rec["c0_subset"] = {**note, "subset": sorted(sub), "run": kept, "left_out_by_g1": sorted(set(sub) - set(kept)), "by_stratum": {k: len(v) for k, v in by_st.items()}}
        log(f"C0 subset: {len(kept)} of {len(sub)} scenes run ({len(by_st['v1'])} v1 and {len(by_st['v2'])} v2 in the draw; draw equals the pin: {note['draw_equals_used']}, numpy {note['numpy']})")
    (lists_dir / "D21.run.txt").write_text("".join(f"{s}\n" for s in d21))
    runs["D21"] = d21
    rec["run_lists"] = {n: len(v) for n, v in runs.items()}
    not_run = [f"{n} {cond} {stratum}" for n, d in decs.items() for cond in CONDS for stratum in STRATA
               if d["cond"][cond][stratum]["defined"] and d["cond"][cond][stratum]["n"] and not d["cond"][cond][stratum]["run"] and not (n == "V95" and cond == "C0")]
    code = EXIT_NOT_RUN if not any(k.endswith((".RF", ".G")) for k in runs) else 0              # A7: a stratum is stopped, not the study: the job fails only when no list of RF or G is left
    rec.update(ok=not not_run, partial=bool(not_run) and code == 0, exit=code, not_run=not_run, g_fallback={n: d["g_fallback"] for n, d in decs.items()}, seconds=round(time.time() - t0, 1))
    _write_json(pre_dir / "pre_sz.json", rec)
    (pre_dir / "NOT_RUN.txt").unlink(missing_ok=True)
    if not_run:
        (pre_dir / "NOT_RUN.txt").write_text("".join(f"{n}\n" for n in not_run))
        log(f"PRE-FLIGHT {'STOP' if code else 'PARTIAL'}: not run (more than {100 * MAX_FAIL_SHARE:.0f} % of the scenes of the stratum fail, A7 item 2): {'; '.join(not_run)}; no scene of those strata is on a run list" +
            ("" if code else "; the other strata run (an array without a list fails with exit 2)"))
        return code
    log(f"PRE-FLIGHT PASS: run lists {rec['run_lists']} ({rec['seconds']} s)")
    return 0


# ------------------------------------------------------------------------------------------------------------- the per-task driver
def cell_paths(out, set_: str, cap: str, cond: str, scene: str) -> tuple:
    """(run json, sidecar) of one scan: <out>/<set>/<capture>__<cond>/<scene>.json and .../side/<scene>.json."""
    d = Path(out) / set_ / f"{cap}__{cond}"
    return d / f"{scene}.json", d / "side" / f"{scene}.json"


def is_done(jpath, spath) -> bool:
    """A scan is done when its run json parses without an `error` and its sidecar parses."""
    if not (Path(jpath).is_file() and Path(spath).is_file()):
        return False
    try:
        z = json.loads(Path(jpath).read_text())
        json.loads(Path(spath).read_text())
    except Exception:                                                                       # noqa: BLE001
        return False
    return "error" not in z


def views_of(why, frames):
    """(number of views, source): the count at the start of the gate's reason (`<n> views, azimuth gap ..., sigma ...` / `<n> views < 8`), else the run's frame count."""
    m = re.match(r"\s*(\d+) views", why or "")
    if m:
        return int(m.group(1)), "gate_why"
    return (None if frames is None else int(frames)), ("frames" if frames is not None else None)


def sidecar_fields(res: dict) -> dict:
    """The per-scan facts of A6 item 4 that the run json holds (the refinement mode is added from the hooks)."""
    gate, srow = res.get("gate") or {}, res.get("scene_row") or {}
    views, src = views_of(gate.get("why"), srow.get("frames"))
    return {"gate_on": bool(gate.get("used")), "gate_why": gate.get("why"), "sigma_mm": gate.get("sigma_mm"), "margin_mm": gate.get("margin_mm"), "views": views, "views_source": src,
            "frames": srow.get("frames"), "second_run": res.get("rows_carve") is not None, "n_items": len(res.get("rows_stock") or []), "pipeline_version": srow.get("pipeline_version"),
            "fingerprint_ok": srow.get("fingerprint_ok"), "dual_seconds": srow.get("seconds")}


def g_admission(inp, num, reasons, use_fallback: bool) -> tuple:
    """Admission of one scan to condition G (A7 item 2): G does not use the noise model, so the recipe leg of G1 does not apply and every other leg must pass; on a scene of the fallback list (the v2 stratum of a set
    whose stock leg fails as a whole) the stock leg is replaced by the criteria (i) to (iii) (`fallback_criteria`).  Returns ((numbers, []), {"g_scope": g1 | fallback, ...}) for `gen_variant`; raises RuntimeError."""
    legs = legs_of(reasons)
    if use_fallback:
        stratum = recipe_stratum(inp.spec.get("recipe"), inp.gt.get("recipe"))
        if stratum != "v2":
            raise RuntimeError(f"gate G1 fallback for {inp.scan}: the fallback is defined for recipe-v2 scenes only (A7 item 2), this scene is {stratum}")
        crit = fallback_criteria(inp, num.get("dev_kappa0"), legs)
        if not crit["ok"]:
            raise RuntimeError(f"gate G1 fallback (A7 item 2) failed for {inp.scan}: kappa0 {crit['kappa0']}, frames {crit['frames']}, poses within {FALLBACK_T_M} m and {FALLBACK_R_DEG} deg {crit['pose_dev']} "
                               f"(largest {crit['t_max_m']:.3g} m, {crit['r_max_deg']:.3g} deg)")
        return (num, []), {"g_scope": "fallback", "g_fallback": crit}
    bad = [r for r in reasons if RECIPE_WORDS not in r]
    if bad:
        raise RuntimeError(f"gate G1 failed for {inp.scan}: {'; '.join(bad)}")
    return (num, []), {"g_scope": "g1"}


def run_scan(set_: str, scene: str, cap: str, cond: str, orig, out, work, manifest=None, split=None, log=print, fallback_ids=()) -> dict:
    """One scan: variant (RF, G) or the original (C0), the unchanged dual runner, sidecar, run json.  Returns {"status": done | ok | failed, "why", "seconds"}.  RF on a scene that is not positively recipe-v1
    (read here from the scan's own spec and gt.json, whatever the lists say) is refused: nothing is generated, status failed with `refused` set (A7 item 2, O14)."""
    from eval import corrfit_dual_run as CD
    from eval import par_posereal_run as PR
    from eval.gsr_common import spec_gt_poses
    jpath, spath = cell_paths(out, set_, cap, cond, scene)
    orig, work = Path(orig), Path(work)
    scan = orig / cap / "scans" / scene
    if not (scan / "gt.json").is_file():
        return {"status": "failed", "why": f"missing scan {scan}", "seconds": 0.0}
    stratum, rinfo = scan_stratum(scan)
    if cond == "RF" and stratum != "v1":
        return {"status": "failed", "refused": True, "seconds": 0.0, "why": f"REFUSED: RF is not run on a scene that is not recipe-v1 (A7 item 2, O14): {scene} {cap}: {rinfo}"}
    if is_done(jpath, spath):
        return {"status": "done", "why": "already done", "seconds": 0.0}
    if jpath.is_file():                                                                     # an errored json, or a finished one without its sidecar: redone
        jpath.unlink()
    t0 = time.time()
    var_root = work / "arms"
    sd = scan
    dual_out = work / "dual" / f"{cap}__{cond}"
    scope: dict = {"g_scope": "as_is"}
    try:
        if cond != "C0":
            inp = PP.load_inputs(scan)
            num, reasons = PP.g1_numbers(inp, orig)
            if cond == "RF":
                g1, scope = (num, reasons), {"g_scope": "g1"}                               # every leg of G1, the recipe leg included: gen_variant raises on any reason
            else:
                g1, scope = g_admission(inp, num, reasons, scene in set(fallback_ids))
            PP.gen_variant(inp, cap, PP.CONDS[cond], var_root, False, g1, orig)             # raises when gate G1 fails: no variant is built
            sd = var_root / PP.run_tag(cap, cond) / "scans" / scene
        lst = work / "lists" / f"{cap}__{cond}.{scene}.txt"
        lst.parent.mkdir(parents=True, exist_ok=True)
        lst.write_text(f"{set_}\t{sd}\n")
        shutil.rmtree(dual_out, ignore_errors=True)
        argv = ["--list", str(lst), "--out", str(dual_out), *RUNNER_FLAGS] + (["--manifest", str(manifest)] if manifest else []) + (["--split-json", str(split)] if split else [])
        box: dict = {}
        with PR.install_hooks(box):
            CD.main(argv)
        sec = round(time.time() - t0, 1)
        f = dual_out / DUAL_TAG / f"{scene}.json"
        if not f.is_file():
            return {"status": "failed", "why": f"the runner wrote no json for {scene}", "seconds": sec}
        res = json.loads(f.read_text())
        if "error" in res:                                                                  # kept in place, so that the failure is visible; the next run retries it
            jpath.parent.mkdir(parents=True, exist_ok=True)
            os.replace(f, jpath)
            return {"status": "failed", "why": str(res["error"])[:300], "seconds": sec}
        rows = [json.loads(ln) for ln in (Path(sd) / "frames.jsonl").read_text().splitlines() if ln.strip()]
        try:
            side = PR.build_sidecar(sd, "B", {}, box, spec_gt_poses(Path(sd)), rows, sec)
        except Exception as e:                                                              # noqa: BLE001   the pose error summaries are extra; the refinement mode is what A6 asks for
            info = box.get("info")
            side = {"schema": 1, "scene": scene, "scan": str(sd), "rung": "B", "refine_mode": "not_called" if info is None else str(info.get("mode", "?")), "qa_error": repr(e)}
        rname = next((str(r["name"]) for r in (rinfo.get("spec_recipe"), rinfo.get("gt_recipe")) if isinstance(r, dict) and r.get("name")), None)
        side.update({"set": set_, "capture": cap, "cond": cond, "scene": scene, "source_scan": str(scan), "runner": "eval.corrfit_dual_run", "runner_flags": list(RUNNER_FLAGS),
                     "hooks": "eval.par_posereal_run.install_hooks", "refine_accepted": side.get("refine_mode") == "refine", "recipe": stratum, "recipe_name": rname,
                     "g_scope": scope["g_scope"], "g_fallback": scope.get("g_fallback"), **sidecar_fields(res)})
        _write_json(spath, side)
        jpath.parent.mkdir(parents=True, exist_ok=True)
        os.replace(f, jpath)                                                                # the json goes last: it is the marker of a finished scan
        return {"status": "ok", "why": "", "seconds": sec, "gate_on": side["gate_on"], "sigma_mm": side["sigma_mm"], "refine_mode": side["refine_mode"], "n_items": side["n_items"],
                "recipe": stratum, "g_scope": scope["g_scope"]}
    except Exception as e:                                                                  # noqa: BLE001
        traceback.print_exc()
        return {"status": "failed", "why": repr(e)[:300], "seconds": round(time.time() - t0, 1)}
    finally:
        if cond != "C0":
            shutil.rmtree(var_root / PP.run_tag(cap, cond) / "scans" / scene, ignore_errors=True)
        shutil.rmtree(dual_out, ignore_errors=True)


def run_task(set_: str, conds, caps, scenes, run_ids, orig, out, work, manifest=None, split=None, log=print, fallback_ids=()) -> int:
    """The scans of one task: every scene x capture x condition; refuses a scene that is not on the run list (exit 3) and, under RF, every scene that is not positively recipe-v1 (exit 3, nothing of the task
    runs: A7 item 2, O14); returns 0, or 6 when a scan failed."""
    if set_ not in SETS:
        log(f"REFUSED: unknown set {set_!r}")
        return EXIT_REFUSED
    for c in conds:
        if c not in CONDS:
            log(f"REFUSED: unknown condition {c!r} (RF | G | C0)")
            return EXIT_REFUSED
    for cap in caps:
        if cap not in CAPTURES:
            log(f"REFUSED: unknown capture {cap!r}")
            return EXIT_REFUSED
    allowed = set(run_ids)
    off = [s for s in scenes if s not in allowed]
    if off:
        log(f"REFUSED: {off[:5]} not on the explicit run list of {set_} ({len(allowed)} scenes)")
        return EXIT_REFUSED
    if "RF" in conds:                                                                        # the driver reads the recipe of every scan itself: a list that names a v2 scene under RF is an error
        strat = {(s, c): scan_stratum(Path(orig) / c / "scans" / s) for s in scenes for c in caps}
        not_v1 = [f"{s} {c}: {info}" for (s, c), (st, info) in strat.items() if st != "v1"]
        if not_v1:
            log(f"REFUSED: RF is not run on a scene that is not recipe-v1 (A7 item 2, O14): {not_v1[:5]} ({len(not_v1)} scans); nothing of this task ran")
            return EXIT_REFUSED
    failed, n_ok, n_done, secs = [], 0, 0, 0.0
    for sc in scenes:
        for cap in caps:
            for cond in conds:
                r = run_scan(set_, sc, cap, cond, orig, out, work, manifest, split, log, fallback_ids)
                secs += r["seconds"]
                if r["status"] == "done":
                    n_done += 1
                elif r["status"] == "ok":
                    n_ok += 1
                    log(f"{set_} {sc} {cap} {cond} ok {r['seconds']:.0f}s recipe={r.get('recipe')} g_scope={r.get('g_scope')} gate_on={r.get('gate_on')} sigma={r.get('sigma_mm')} refine={r.get('refine_mode')} items={r.get('n_items')}")
                else:
                    failed.append((sc, cap, cond, r["why"]))
                    log(f"{set_} {sc} {cap} {cond} FAILED {r['why']}")
    log(f"task summary: {len(scenes)} scenes, {n_ok} run, {n_done} already done, {len(failed)} failed, {secs:.0f} s of scans")
    return EXIT_FAILED if failed else 0


# ------------------------------------------------------------------------------------------------------------- the budget rule of A7 item 6 (20 task-hours of par_sz_rf)
STATUS_WALL = re.compile(r"par_sz job (\S+?)/\S+ .*?\bwall (\d+)s\b")


def task_hours(status_path, job: str) -> float:
    """Task-hours of the tasks of `job` in the status file: the sum of `wall <n>s` over its `par_sz job <job>/<id>_<k>` lines."""
    p = Path(status_path)
    if not p.is_file():
        return 0.0
    tot = 0
    for ln in p.read_text().splitlines():
        m = STATUS_WALL.search(ln)
        if m and m.group(1) == job:
            tot += int(m.group(2))
    return tot / 3600.0


# ------------------------------------------------------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("pre")
    a.add_argument("--out", required=True, type=Path, help="$S/par/sz")
    a.add_argument("--s-root", default=S_ROOT)
    a.add_argument("--p-root", default=P_ROOT)
    b = sp.add_parser("plan")
    b.add_argument("--list", required=True, type=Path)
    b.add_argument("--chunk", required=True, type=int)
    b.add_argument("--index", required=True, type=int)
    c = sp.add_parser("run")
    c.add_argument("--set", required=True, choices=SETS)
    c.add_argument("--conds", required=True, help="comma list of RF, G, C0")
    c.add_argument("--caps", default="T0,T2")
    c.add_argument("--list", required=True, type=Path, help="the explicit run list of the set (written by pre)")
    c.add_argument("--chunk", type=int)
    c.add_argument("--index", type=int)
    c.add_argument("--scenes", default=None, help="comma list; each must be on the run list")
    c.add_argument("--fallback-list", default=None, type=Path, help="scenes run under G through the fallback of A7 item 2 (written by pre only in that regime; absent file = none)")
    c.add_argument("--orig", required=True, type=Path, help="link farm <orig>/<capture>/{scans,specs}/<scene>")
    c.add_argument("--out", required=True, type=Path)
    c.add_argument("--work", required=True, type=Path)
    c.add_argument("--manifest", default=None)
    c.add_argument("--split-json", default=None)
    d = sp.add_parser("budget")
    d.add_argument("--status", required=True, type=Path)
    d.add_argument("--job", required=True)
    d.add_argument("--max-hours", required=True, type=float)
    x = ap.parse_args(argv)
    if x.cmd == "pre":
        return preflight(x.out, x.s_root, x.p_root)
    if x.cmd == "plan":
        for s in chunk_scenes(read_ids(x.list), x.chunk, x.index):
            print(s)
        return 0
    if x.cmd == "budget":
        h = task_hours(x.status, x.job)
        print(f"{x.job}: {h:.2f} task-hours in {x.status} (budget {x.max_hours:g})")
        return EXIT_BUDGET if h > x.max_hours else 0
    ids = read_ids(x.list)
    if x.scenes:
        scenes = [s for s in x.scenes.split(",") if s]
    elif x.chunk is not None and x.index is not None:
        scenes = chunk_scenes(ids, x.chunk, x.index)
    else:
        print("run: give --scenes or --chunk and --index", file=sys.stderr)
        return 64
    if not scenes:
        print(f"no scene at index {x.index} of {x.list} (chunk {x.chunk}, {len(ids)} scenes): nothing to do", flush=True)
        return 0
    fb = read_ids(x.fallback_list) if x.fallback_list and x.fallback_list.is_file() else []
    return run_task(x.set, x.conds.split(","), x.caps.split(","), scenes, ids, x.orig, x.out, x.work, x.manifest, x.split_json, fallback_ids=fb)


if __name__ == "__main__":
    sys.exit(main())
