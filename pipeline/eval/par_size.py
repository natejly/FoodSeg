"""Size supplement of the posereal study (docs/POSE_REALISTIC.md amendment A6): the dual-estimator item rows (stock gate, forced carve, plane closing; GT masks) under the pose conditions RF and G
(and C0 on 16 scenes) for the 285 plates of the spent sealed set (S285), the 95 validation plates (V95) and, as rehearsal and gate G6, the 21 DEV plates (D21).  New file; nothing of the posereal
generator, of `eval.corrfit_dual_run` or of `foodscan/` is edited.

    python -m eval.par_size pre    --out OUT [--s-root S] [--p-root P] [--recipe-policy strict|v1only]    lists + link farm + gate G1 on every scan of S285 and V95 + the run lists (exit 0, 2 inputs, 4 farm, 5 NO set is left to run)
    python -m eval.par_size plan   --list FILE --chunk N --index K                the scene ids of array task K (one per line)
    python -m eval.par_size run    --set S285|V95|D21 --conds RF[,G,C0] --caps T0,T2 --list FILE (--chunk N --index K | --scenes a,b) --orig FARM --out OUT --work DIR [--manifest M --split-json J]
    python -m eval.par_size budget --status FILE --job par_sz_rf --max-hours 40   (exit 7 when the task-hours of that job in the status file exceed the budget: the stop rule of A6 item 9)

Scenes are always taken from explicit lists.  S285 and V95 are read from the lists the sealed run and the validation chain read (`$S/frozen/confirm/sealed/lists/main/{T0,T2}.txt`, `$S/valdev/lists/{T0,T2}.txt`), pinned
below by sha256 together with the sha256 of the explicit id lists (results/confirmcap/primary/confirm_plates_both.txt, results/valcap/val_plates_both.txt) and the scan roots; a changed list, a changed root or an
id that is not on the list stops the job.  `run` refuses any scene that is not on the run list (the explicit list that `pre` wrote after gate G1).

`pre` (A6 items 5 and 6).  1. verifies the pins; 2. builds the link farm `<out>/orig/<arm>/{scans,specs}/<scene>` (symbolic links to the true scan and spec directories; `par_posereal.farm_plan` / `build_farm`: all or
nothing for both sets); 3. gate G1 on every scan of both captures through `par_posereal.check_scan` UNCHANGED (generator reproduces the exported poses to 1e-9, kappa 0 equals the spec GT, frame counts, per-frame
files, O14: a spec recipe with `rot` or `traj` fails), plus one cross-check of this file that only strengthens it (gt.json `recipe` flags against the spec's); 4. a scene with a scan that fails G1 is listed and left out
in both captures; when more than 5 % of the scenes of a set fail, that set is NOT run (no run list, `pre/NOT_RUN.txt` names it; the job exits 5 only when no set is left, otherwise 0 and the arrays of the not-run set fail
with exit 2 while the other arrays run: A6 item 6 stops a set); 5. writes `<out>/lists/<SET>.run.txt`, the C0 subset `S285.c0.run.txt` (16 scenes drawn without
replacement from the sorted S285 list with `numpy.random.default_rng(20261204)`, pinned below, intersected with the run list) and `D21.run.txt` (`$S/lowring/lists/plates21.txt`, which must lie in the DEV-40 list).

`run` (A6 item 4).  For its scenes x captures x conditions: generates the variant of RF / G in a task-local work directory with `par_posereal.gen_variant` (G1 inside), runs `eval.corrfit_dual_run.main` UNCHANGED with
`--paths --list L --poses pipeline --depth pipeline --masks gt --retry-errors` on the variant (C0: on the original scan), moves its json to `<out>/<set>/<capture>__<cond>/<scene>.json`, writes the per-scan sidecar
`<out>/<set>/<capture>__<cond>/side/<scene>.json` (the sidecar is kept out of the collector's `s*.json` glob), removes the variant, skips a scan that is done and retries an errored one.  Sidecar fields and where they
come from: gate on / off, sigma (mm), gate margin and the number of views come from the run json itself (`gate.used`, `gate.sigma_mm`, `gate.margin_mm`; views = the count in `gate.why`, else `scene_row.frames`, the source
is recorded); the refinement mode (accepted = `refine`, refused = any other) is NOT in the run json (`corrfit_dual_run` keeps only the gate block of `support`), so it comes from the runtime hooks of
`eval.par_posereal_run.install_hooks` (`foodscan.pose_refine.pose_refine` and `foodscan.run_meal.run`, restored after every scan), whose `build_sidecar` also gives the pose error of the poses given to and used by the fusion.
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
CONDS = ("RF", "G", "C0")                       # RF the matched model, G the true poses, C0 the scan's own exported poses (A6 item 3; V95 under G is not run unless asked for)
MAX_FAIL_SHARE = 0.05                           # A6 item 6: more than 5 % of the scenes of a set fail G1 -> the set is not run
DUAL_TAG = "dual_ppipeline_dpipeline_adopted"   # the directory `eval.corrfit_dual_run` writes under its --out (tag_of("pipeline", "pipeline", "adopted", "gt"))
RUNNER_FLAGS = ("--paths", "--poses", "pipeline", "--depth", "pipeline", "--masks", "gt", "--retry-errors")     # A6 item 4 (A2 item 3), plus --list / --out / manifest per scan
C0_SEED, C0_N = 20261204, 16                    # A6 item 3: the C0 subset
# default_rng(20261204).choice(285, size=16, replace=False) on the sorted S285 list, drawn with numpy 1.26.4 on 2026-12-04 (the cluster has numpy 2.5.3; `pre` redraws and records whether the stream agrees)
C0_INDEX_PIN = (280, 245, 235, 0, 95, 233, 123, 29, 221, 58, 54, 96, 82, 140, 176, 179)
RECIPE_WORDS = "recipe flags"                   # the wording of the O14 reasons of par_posereal.g1_numbers and of the cross-check below
RECIPE_POLICIES = ("strict", "v1only")          # strict = A6 as declared (the default); v1only = NOT in A6, usable only after an amendment: scenes whose spec or gt.json carries a rescaling recipe (rot / traj) are out of scope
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
def gt_recipe_flags(scan) -> list:
    """The recipe flags gt.json records (synth.finalize writes `recipe` only when a flag is on)."""
    z = json.loads((Path(scan) / "gt.json").read_text())
    return list((z.get("recipe") or {}).get("flags") or [])


def g1_scan(scan, farm_root) -> dict:
    """Gate G1 of one scan: `par_posereal.check_scan` unchanged (numeric legs, per-frame files, O14), then the one cross-check of this file that only strengthens it: gt.json carrying a recipe flag that rescales the
    pose noise (rot / traj) while the spec does not fails the scan."""
    rec = PP.check_scan(scan, farm_root, integrity=True)
    try:
        flags = gt_recipe_flags(scan)
    except Exception as e:                                                                  # noqa: BLE001
        rec["reasons"].append(f"gt.json unreadable for the recipe cross-check: {e!r}")
        rec["ok"] = False
        return rec
    rec["recipe_gt_flags"] = flags
    spec_flags = list(((rec.get("recipe") or {}).get("flags")) or [])
    if set(flags) & set(PP.RECIPE_RESCALING) and not set(spec_flags) & set(PP.RECIPE_RESCALING):
        rec["reasons"].append(f"gt.json carries {RECIPE_WORDS} {flags} that rescale the pose noise, the spec does not ({spec_flags})")
        rec["ok"] = False
    return rec


def recipe_out_of_scope(recs) -> bool:
    """Policy v1only: a scene is out of scope when the spec or the gt.json of any of its scans carries a recipe flag that rescales the pose noise (rot / traj)."""
    for r in recs:
        flags = set(((r.get("recipe") or {}).get("flags")) or []) | set(r.get("recipe_gt_flags") or [])
        if flags & set(PP.RECIPE_RESCALING):
            return True
    return False


def recipe_leg_only(reasons) -> bool:
    """True when every reason of a G1 failure is the O14 leg (recipe flags) and no numeric or file leg failed."""
    return bool(reasons) and all(RECIPE_WORDS in r for r in reasons)


def summarize_set(name: str, ids, records: list) -> dict:
    """Per scene pass / fail over both captures, the 5 % rule and the breakdown by recipe.  A scene fails when any of its scans fails (or is absent); `run` is False when more than 5 % of the scenes fail."""
    by_scene: dict = {s: {} for s in ids}
    for r in records:
        if r.get("set") == name and r.get("scene") in by_scene:
            by_scene[r["scene"]][r["arm"]] = r
    failed, recipe_only, other, reasons = [], [], [], {}
    by_recipe: dict = {}
    for s in ids:
        recs = by_scene[s]
        rs = [x for arm in CAPTURES for x in (recs[arm]["reasons"] if arm in recs else [f"{arm}: no record"])]
        ok = all(arm in recs and recs[arm]["ok"] for arm in CAPTURES)
        rname = next(((recs[a].get("recipe") or {}).get("name") for a in CAPTURES if a in recs and recs[a].get("recipe")), None) or "none"
        by_recipe.setdefault(rname, {"n": 0, "fail": 0})
        by_recipe[rname]["n"] += 1
        if not ok:
            failed.append(s)
            reasons[s] = rs[:6]
            by_recipe[rname]["fail"] += 1
            (recipe_only if recipe_leg_only(rs) else other).append(s)
    n = len(ids)
    share = len(failed) / n if n else 1.0
    return {"set": name, "n_scenes": n, "n_pass": n - len(failed), "n_fail": len(failed), "share_fail": share, "max_share": MAX_FAIL_SHARE, "run": bool(n) and share <= MAX_FAIL_SHARE,
            "n_fail_recipe_leg_only": len(recipe_only), "n_fail_other": len(other), "failed": failed, "failed_recipe_leg_only": recipe_only, "failed_other": other,
            "reasons_first_six": reasons, "by_recipe": by_recipe}


LONG_G1_KEYS = ("failed", "failed_recipe_leg_only", "failed_other", "reasons_first_six", "out_of_scope_recipe")      # the per-scene lists of a set summary, left out of the short records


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


def preflight(out, s_root=S_ROOT, p_root=P_ROOT, pins=None, log=print, d21_n: int = 21, recipe_policy: str = "strict") -> int:
    """Everything `par_sz_pre` does (module doc); returns the exit code.  Writes <out>/pre/{pre_sz,farm_sz,g1_sz}.json and <out>/lists/*.  recipe_policy "strict" is A6 as declared; "v1only" (NOT in A6: it needs
    an amendment) takes the scenes that carry a rescaling recipe out of the set before the 5 % rule is applied to the rest (they are listed, never run)."""
    if recipe_policy not in RECIPE_POLICIES:
        raise ValueError(f"recipe policy {recipe_policy!r}: strict | v1only")
    t0 = time.time()
    out = Path(out)
    pins = pins or PINS
    lists_dir, farm_root, pre_dir = out / "lists", out / "orig", out / "pre"
    for d in (lists_dir, farm_root, pre_dir):
        d.mkdir(parents=True, exist_ok=True)
    (pre_dir / "NOT_RUN.txt").unlink(missing_ok=True)                                         # written again only by a pre-flight that gets as far as the G1 decision
    rec: dict = {"stage": "par_sz_pre", "amendment": "A6", "recipe_policy": recipe_policy, "s_root": str(s_root), "pins": {n: {"ids_sha256": p.ids_sha256, "n": p.n, "lists": p.lists, "roots": p.roots} for n, p in pins.items()}}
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
    by_scan: dict = {}
    for r in records:
        by_scan.setdefault((r["set"], r["scene"]), []).append(r)
    scope: dict = {}
    for name, st in sets.items():
        oos = sorted(s for s in st["ids"] if recipe_policy == "v1only" and recipe_out_of_scope(by_scan.get((name, s), [])))
        scope[name] = ([s for s in st["ids"] if s not in set(oos)], oos)
    summ = {n: {**summarize_set(n, scope[n][0], records), "n_scenes_in_list": len(st["ids"]), "n_out_of_scope_recipe": len(scope[n][1]), "out_of_scope_recipe": scope[n][1]} for n, st in sets.items()}
    g1 = {"gate": "G1", "amendment": "A6 item 6", "recipe_policy": recipe_policy, "tol": PP.G1_TOL, "n_scans": len(records), "n_expected": n_total, "max_fail_share": MAX_FAIL_SHARE, "sets": summ,
          "max_dev_stock": max((r.get("dev_stock", 0.0) for r in records), default=None), "max_dev_kappa0": max((r.get("dev_kappa0", 0.0) for r in records), default=None), "scans": records}
    _write_json(pre_dir / "g1_sz.json", g1)
    rec["g1"] = {n: {k: v for k, v in s.items() if k not in LONG_G1_KEYS} for n, s in summ.items()}
    for n, s in summ.items():
        log(f"G1 {n}: {s['n_fail']} of {s['n_scenes']} scenes fail ({100 * s['share_fail']:.1f} %; recipe leg only {s['n_fail_recipe_leg_only']}, other {s['n_fail_other']}); "
            f"by recipe {s['by_recipe']}; " + (f"policy {recipe_policy}: {s['n_out_of_scope_recipe']} recipe scenes out of scope; " if recipe_policy != "strict" else "") +
            ("RUN" if s["run"] else f"NOT RUN: more than {100 * MAX_FAIL_SHARE:.0f} % of the scenes fail (A6 item 6)"))
    for name, st in sets.items():                                                            # a stale run list of an earlier pre-flight can never be read: it is removed first
        (lists_dir / f"{name}.run.txt").unlink(missing_ok=True)
    (lists_dir / "S285.c0.run.txt").unlink(missing_ok=True)
    (lists_dir / "D21.run.txt").unlink(missing_ok=True)
    runs = {}
    for name, st in sets.items():
        if summ[name]["run"]:
            keep = [s for s in scope[name][0] if s not in set(summ[name]["failed"])]
            (lists_dir / f"{name}.run.txt").write_text("".join(f"{s}\n" for s in keep))
            runs[name] = keep
    if "S285" in runs:
        sub, note = c0_subset(sets["S285"]["ids"])
        kept = sorted(s for s in sub if s in set(runs["S285"]))
        (lists_dir / "S285.c0.run.txt").write_text("".join(f"{s}\n" for s in kept))
        rec["c0_subset"] = {**note, "subset": sorted(sub), "run": kept, "left_out_by_g1": sorted(set(sub) - set(kept))}
        log(f"C0 subset: {len(kept)} of {len(sub)} scenes run (draw equals the pin: {note['draw_equals_used']}, numpy {note['numpy']})")
    (lists_dir / "D21.run.txt").write_text("".join(f"{s}\n" for s in d21))
    runs["D21"] = d21
    rec["run_lists"] = {n: len(v) for n, v in runs.items()}
    not_run = [n for n, s in summ.items() if not s["run"]]
    code = EXIT_NOT_RUN if len(not_run) == len(summ) else 0                                  # A6 item 6 stops a SET, not the study: the job fails only when no set is left to run
    rec.update(ok=not not_run, partial=bool(not_run) and code == 0, exit=code, not_run=not_run, seconds=round(time.time() - t0, 1))
    _write_json(pre_dir / "pre_sz.json", rec)
    (pre_dir / "NOT_RUN.txt").unlink(missing_ok=True)
    if not_run:
        (pre_dir / "NOT_RUN.txt").write_text("".join(f"{n}\n" for n in not_run))
        log(f"PRE-FLIGHT {'STOP' if code else 'PARTIAL'}: {', '.join(not_run)} not run (more than {100 * MAX_FAIL_SHARE:.0f} % of the scenes fail G1, A6 item 6); no run list was written for "
            f"{'them' if len(not_run) > 1 else 'it'}" + ("" if code else "; the tasks of its arrays fail with exit 2, the other arrays run"))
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


def run_scan(set_: str, scene: str, cap: str, cond: str, orig, out, work, manifest=None, split=None, log=print) -> dict:
    """One scan: variant (RF, G) or the original (C0), the unchanged dual runner, sidecar, run json.  Returns {"status": done | ok | failed, "why", "seconds"}."""
    from eval import corrfit_dual_run as CD
    from eval import par_posereal_run as PR
    from eval.gsr_common import spec_gt_poses
    jpath, spath = cell_paths(out, set_, cap, cond, scene)
    if is_done(jpath, spath):
        return {"status": "done", "why": "already done", "seconds": 0.0}
    if jpath.is_file():                                                                     # an errored json, or a finished one without its sidecar: redone
        jpath.unlink()
    orig, work = Path(orig), Path(work)
    scan = orig / cap / "scans" / scene
    if not (scan / "gt.json").is_file():
        return {"status": "failed", "why": f"missing scan {scan}", "seconds": 0.0}
    t0 = time.time()
    var_root = work / "arms"
    sd = scan
    dual_out = work / "dual" / f"{cap}__{cond}"
    try:
        if cond != "C0":
            inp = PP.load_inputs(scan)
            g1 = PP.g1_numbers(inp, orig)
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
        side.update({"set": set_, "capture": cap, "cond": cond, "scene": scene, "source_scan": str(scan), "runner": "eval.corrfit_dual_run", "runner_flags": list(RUNNER_FLAGS),
                     "hooks": "eval.par_posereal_run.install_hooks", "refine_accepted": side.get("refine_mode") == "refine", **sidecar_fields(res)})
        _write_json(spath, side)
        jpath.parent.mkdir(parents=True, exist_ok=True)
        os.replace(f, jpath)                                                                # the json goes last: it is the marker of a finished scan
        return {"status": "ok", "why": "", "seconds": sec, "gate_on": side["gate_on"], "sigma_mm": side["sigma_mm"], "refine_mode": side["refine_mode"], "n_items": side["n_items"]}
    except Exception as e:                                                                  # noqa: BLE001
        traceback.print_exc()
        return {"status": "failed", "why": repr(e)[:300], "seconds": round(time.time() - t0, 1)}
    finally:
        if cond != "C0":
            shutil.rmtree(var_root / PP.run_tag(cap, cond) / "scans" / scene, ignore_errors=True)
        shutil.rmtree(dual_out, ignore_errors=True)


def run_task(set_: str, conds, caps, scenes, run_ids, orig, out, work, manifest=None, split=None, log=print) -> int:
    """The scans of one task: every scene x capture x condition; refuses a scene that is not on the run list (exit 3); returns 0, or 6 when a scan failed."""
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
    failed, n_ok, n_done, secs = [], 0, 0, 0.0
    for sc in scenes:
        for cap in caps:
            for cond in conds:
                r = run_scan(set_, sc, cap, cond, orig, out, work, manifest, split, log)
                secs += r["seconds"]
                if r["status"] == "done":
                    n_done += 1
                elif r["status"] == "ok":
                    n_ok += 1
                    log(f"{set_} {sc} {cap} {cond} ok {r['seconds']:.0f}s gate_on={r.get('gate_on')} sigma={r.get('sigma_mm')} refine={r.get('refine_mode')} items={r.get('n_items')}")
                else:
                    failed.append((sc, cap, cond, r["why"]))
                    log(f"{set_} {sc} {cap} {cond} FAILED {r['why']}")
    log(f"task summary: {len(scenes)} scenes, {n_ok} run, {n_done} already done, {len(failed)} failed, {secs:.0f} s of scans")
    return EXIT_FAILED if failed else 0


# ------------------------------------------------------------------------------------------------------------- the budget rule of A6 item 9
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
    a.add_argument("--recipe-policy", default="strict", choices=RECIPE_POLICIES, help="strict = A6 as declared; v1only = NOT in A6, only after an amendment: scenes with a rot / traj recipe are out of scope")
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
        return preflight(x.out, x.s_root, x.p_root, recipe_policy=x.recipe_policy)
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
    return run_task(x.set, x.conds.split(","), x.caps.split(","), scenes, ids, x.orig, x.out, x.work, x.manifest, x.split_json)


if __name__ == "__main__":
    sys.exit(main())
