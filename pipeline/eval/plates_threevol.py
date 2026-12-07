"""plates_threevol: the three volumes of every KEPT item of the chain's own cells on the simulated development plates (full-plates stage 2; track MAIN/fullplates).

New file.  Nothing under foodscan/ is edited and `eval.realsession_threevol` (the wrapper of the real-session rehearsals) is only CALLED, never changed: its `run_cell` re-runs the volume stage of ONE chain cell under the
forced carve with the plane capture of `eval.szp_run.captures`, on exactly the chain's inputs (the A5 name set and counts + SAM 3 dumps pass A and B for the frozen chain), joins the re-run to the chain's items by
chain item id and ties each item to the chain's own number by an identity check (the envelope volume is equal; the chain's volume is the forced carve where the gate chose carving, the plane-closing volume where it
chose plane closing; 1e-6 relative).  This driver adds what plates need and the rehearsals did not: the cells come from the chain root's own list (`ROOT/lists/<cap>.txt`) restricted to a scene list, a stride shard, the
automatic order only, a guard that refuses the second sealed set, a cell-level check that the chain's stored inputs are the ones the replay uses, and a collector that writes ONE ROW PER KEPT CHAIN ITEM (matched to a
true item or not: fragments and extras are kept, they are needed for plate totals) with the three volumes, the raw envelope, the gate's path and reason, the footprint and height, and the identity fields.

    python -m eval.plates_threevol run     --root ROOT --arm FROZEN1 --cap T2 --tv-root TV [--scenes FILE] [--poses arkit] [--shard i --nshards n] [--retry-errors]      # cluster, CPU only
    python -m eval.plates_threevol collect --root ROOT --arm FROZEN1 --cap T2 --tv-root TV --tag TAG --variant V [--scenes FILE] --rows OUT.csv --manifest OUT.json      # cluster, CPU only
    python -m eval.plates_threevol cells   --root ROOT --arm FROZEN1 --cap T2 [--scenes FILE] [--shard i --nshards n] [--count]                                          # what a shard would run

Layout: the chain root is only READ (`ROOT/lists`, `ROOT/runs/<arm>/<set>/<scene>.json`, `ROOT/a5`, `ROOT/dump`, `ROOT/dumpb`, `ROOT/names8b`).  Every output is below TV: `TV/automatic/<arm>/<set>/<scene>.json`
(the wrapper's cell file, stamped by this driver; a cell file without the stamp is not done), `TV/work/` (removed after each cell), `TV/CODE_COMMIT`, and the collector's rows and manifest.

The identity of a row is checked twice, by two code paths: `identity_ok` is the wrapper's flag, `audit_ok` is a re-derivation by the collector from the chain's run JSON as it is NOW and the cell file (the cell's item ids
are the chain's, the cell's stored chain volume is the chain's, the envelope is equal, the gate's choice carries the chain's number; the footprint and height are compared as well, informational), `identity_conflict`
says that the two disagree, `inputs_ok` is the cell-level check of the chain's stored inputs, and `identity_pass` is their conjunction.  A failing cell is flagged in its rows, never repaired and never dropped.
No truth is read anywhere in this file and nothing is scored.

GUARD: scene ids from s996000 to s997999 (the second sealed set) are refused everywhere a scene name enters (scene list, chain list, cell, collector) and the roots named seal2 / confirm2cap are refused; there is no
option that switches this off.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import os
import platform
import re
import shutil
import socket
import sys
import time
import traceback
from pathlib import Path

from eval import realsession_threevol as T

ORDER = "automatic"                                                    # the only stage order this driver runs
STAMP_VERSION = 1                                                      # a cell file is DONE only with plates_tv.version == this
FORBIDDEN_IDS = range(996000, 998000)                                  # scene ids of the second sealed set: s996000 to s997999
FORBIDDEN_PARTS = ("seal2", "confirm2cap")                             # path components of the second sealed set's roots
REL_TOL, ABS_TOL = 1e-6, 1e-6                                          # the audit's identity tolerance (the wrapper's own is the same, a test pins it)
EXIT_FLAGGED = 6                                                       # exit code of `collect` when anything is not a clean pass (the files are written first)
SKIP_STATES = (("the chain's result file", "skipped_chain_absent"), ("the chain's cell is an error row", "skipped_chain_error_row"), ("the chain's cell kept no item", "skipped_no_items"))


# ------------------------------------------------------------------------------------------------------------------------------ the guard
class ForbiddenScene(Exception):
    """A scene id of the second sealed set (or a root of it) reached the driver."""


def forbidden_scene(name) -> bool:
    """True if any run of digits in `name` is a number from 996000 to 997999 (`s996000`, `s997999`, `s996500_T2`, ...)."""
    return any(int(m) in FORBIDDEN_IDS for m in re.findall(r"\d+", str(name)))


def guard_scene(name, where: str = "") -> None:
    if forbidden_scene(name):
        raise ForbiddenScene(f"REFUSED: the scene {str(name)!r}{where} is in the id range s996000 to s997999 (the second sealed set); this driver never reads, re-runs or collects it and has no option that allows it")


def guard_path(path, what: str = "path") -> None:
    parts = Path(str(path)).parts
    if any(p in FORBIDDEN_PARTS for p in parts):
        raise ForbiddenScene(f"REFUSED: the {what} {str(path)!r} is inside the second sealed set ({'/'.join(FORBIDDEN_PARTS)}); this driver never reads or writes there")


# ------------------------------------------------------------------------------------------------------------------------------ small helpers
def _num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _rel_close(a, b) -> bool:
    a, b = _num(a), _num(b)
    return a is not None and b is not None and math.isclose(a, b, rel_tol=REL_TOL, abs_tol=ABS_TOL)


def _int_id(x):
    """The item id as an int, or None (bool and non-integral values are not ids)."""
    if isinstance(x, bool):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return int(v) if math.isfinite(v) and v == int(v) else None


def _read_json(p):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return None


def _atomic_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float))
    os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------------------------------------ the cells
def arm_capture(arm: str) -> str:
    """The capture tag of the arm (eval.frozen_config.ARM_SPEC) if the replay covers its chain (frozen or shipped), else an error."""
    from eval import frozen_config as C
    if arm not in C.ARM_SPEC:
        raise ValueError(f"unknown arm {arm!r}")
    cap, chain = C.ARM_SPEC[arm]
    if chain not in ("frozen", "shipped"):
        raise ValueError(f"the replay covers the frozen and the shipped chain, not {arm} ({chain})")
    return cap


def read_scene_list(path) -> list[str]:
    """Scene ids from a file: one per line, a bare id or a cells line `<set><TAB><scan dir>` (the scene is the directory name); blank lines and `#` lines are skipped.  A forbidden id, a repeated id or an
    empty list is an error."""
    out: list[str] = []
    for ln in Path(path).read_text().splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        f = s.split("\t")
        name = Path(f[1].strip()).name if len(f) > 1 else f[0].strip()
        guard_scene(name, f" (in {path})")
        if name in out:
            raise ValueError(f"the scene {name} is listed twice in {path}")
        out.append(name)
    if not out:
        raise ValueError(f"{path} lists no scene")
    return out


def chain_units(root, cap: str) -> list[tuple[str, str, Path]]:
    """[(cap, set, scan dir)] of the chain root's own list ROOT/lists/<cap>.txt, in list order; every scene is guarded, a repeated scene is an error."""
    from eval.frozen_gpu import read_units
    root = Path(root)
    units = read_units(root, [cap])
    seen: set[str] = set()
    for _, _, sd in units:
        guard_scene(sd.name, f" (in {root}/lists/{cap}.txt)")
        guard_path(sd, "scan directory")
        if sd.name in seen:
            raise ValueError(f"the scene {sd.name} is listed twice in {root}/lists/{cap}.txt")
        seen.add(sd.name)
    return units


def select_cells(root, arm: str, cap: str, scenes: list[str] | None) -> list[tuple[str, str, Path]]:
    """The cells of the arm on the capture: the chain's own units (so the scan directories are the chain's), restricted to `scenes` (None: all), in the chain's list order.  A scene of the scene list that the chain's
    list does not hold is an error."""
    want_cap = arm_capture(arm)
    if cap != want_cap:
        raise ValueError(f"the arm {arm} runs on the capture {want_cap}, not {cap}")
    units = chain_units(root, cap)
    if scenes is None:
        return units
    have = {sd.name for _, _, sd in units}
    missing = [s for s in scenes if s not in have]
    if missing:
        raise ValueError(f"{len(missing)} scene(s) of the scene list are not in the chain's list {root}/lists/{cap}.txt: {missing[:5]}")
    keep = set(scenes)
    return [u for u in units if u[2].name in keep]


def shard_cells(cells: list, shard: int, nshards: int) -> list:
    """A stride shard (cells[shard::nshards]): the shards 0..nshards-1 together hold every cell exactly once."""
    if nshards < 1 or not 0 <= shard < nshards:
        raise ValueError(f"shard {shard} of {nshards} is not a valid shard")
    return cells[shard::nshards]


# ------------------------------------------------------------------------------------------------------------------------------ one cell
def check_inputs(arm: str, cap: str, sset: str, sd: Path, root: Path, chain: dict) -> list[str]:
    """Why the chain's stored run file does NOT describe the cell the replay is about to run (empty list: it does): the chain's arm, capture, set, scene, scan directory and chain kind are the replay's, the A5 name
    list and counts the replay reads are the ones the chain stored (frozen chain; the stored 8B names for the shipped chain), the P8 setting is the chain's, and the chain's item ids are integers and unique."""
    from eval import frozen_config as C
    from eval import frozen_run as FR
    why: list[str] = []
    for key, want in (("arm", arm), ("cap", cap), ("set", sset), ("scene", sd.name), ("scene_dir", str(sd))):
        if chain.get(key) != want:
            why.append(f"the chain's {key} is {chain.get(key)!r}, the replay's is {want!r}")
    kind = C.ARM_SPEC[arm][1]
    if chain.get("chain") != kind:
        why.append(f"the chain's kind is {chain.get('chain')!r}, the arm {arm} is {kind!r}")
    if kind == "frozen":
        names, counts, _ = FR.a5_name_list(root, cap, sd.name)
        if chain.get("name_list") != names:
            why.append(f"the chain's name list {chain.get('name_list')!r} is not the A5 list the replay reads {names!r}")
        if chain.get("name_counts") != counts:
            why.append(f"the chain's name counts {chain.get('name_counts')!r} are not the A5 counts the replay reads {counts!r}")
        if chain.get("p8") != dict(C.P8_CFG):
            why.append(f"the chain's P8 setting {chain.get('p8')!r} is not {dict(C.P8_CFG)!r}")
    else:
        rec = _read_json(Path(root) / "names8b" / cap / f"{sd.name}.json") or {}
        if chain.get("vlm_names") != rec.get("names"):
            why.append(f"the chain's namer names {chain.get('vlm_names')!r} are not the stored 8B names the replay reads {rec.get('names')!r}")
    ids = [_int_id(c.get("id")) for c in chain.get("items") or []]
    if any(i is None for i in ids):
        why.append("a chain item has no integer id")
    elif len(set(ids)) != len(ids):
        why.append("chain item ids are not unique")
    return why


def make_rerun(audit: dict):
    """The `rerun` hook given to `T.run_cell`: the cell-level input check against the chain's stored file, then the wrapper's own `rerun_automatic` (forced carve + plane capture on the chain's inputs), then a check that
    the re-run's item ids are unique (the wrapper joins by id and would keep the last of two).  What it learns goes into `audit` (read by `run_plate_cell` for the cell's stamp)."""
    def rerun(arm, cap, sset, sd, root, poses, work):
        root = Path(root)
        chain = _read_json(root / "runs" / arm / sset / f"{sd.name}.json") or {}
        audit["cell_why"] = check_inputs(arm, cap, sset, sd, root, chain)
        raw = T.rerun_automatic(arm, cap, sset, sd, root, poses, work)
        ids = [_int_id(it.get("id")) for it in (raw or {}).get("items") or []]
        audit["rerun_item_ids"] = ids
        if any(i is None for i in ids):
            audit["cell_why"].append("a re-run item has no integer id")
        dup = sorted(i for i, k in collections.Counter(i for i in ids if i is not None).items() if k > 1)
        if dup:
            raise RuntimeError(f"the re-run holds the item id(s) {dup} more than once: the join by chain item id would be ambiguous")
        return raw
    return rerun


def make_stamp(audit: dict) -> dict:
    import numpy
    why = audit.get("cell_why")
    return {"version": STAMP_VERSION, "code_commit": os.environ.get("PTV_COMMIT", ""), "python": platform.python_version(), "numpy": numpy.__version__, "host": socket.gethostname(),
            "inputs_ok": None if why is None else not why, "inputs_why": list(why or []), "rerun_item_ids": audit.get("rerun_item_ids")}


def run_plate_cell(arm: str, cap: str, sset: str, sd: Path, root: Path, tv_root: Path, poses: str = "arkit") -> dict:
    """One cell: the wrapper's `run_cell` in the automatic order (read the chain's file, re-run once under the forced carve, join per chain item id, identity per item), with the cell-level input check, then the
    cell file is rewritten with the driver's stamp.  A cell the chain could not run (no file, an error row, no item) comes back as `skipped` with its reason; an exception of the re-run is raised."""
    sd, root, tv_root = Path(sd), Path(root), Path(tv_root)
    guard_scene(sd.name, f" (cell {arm} {cap})")
    guard_path(sd, "scan directory")
    guard_path(root, "chain root")
    guard_path(tv_root, "output root")
    audit: dict = {}
    rec = T.run_cell(ORDER, arm, cap, sset, sd, root, root, tv_root, poses, rerun=make_rerun(audit))
    rec["plates_tv"] = make_stamp(audit)
    _atomic_json(T.tv_path(tv_root, ORDER, arm, sset, sd.name), rec)
    return rec


def is_done(f: Path, retry_errors: bool = False) -> bool:
    """A cell file is done when it parses and carries this driver's stamp (a file the wrapper wrote that was not stamped is an interrupted cell); an error cell stays unless `retry_errors`."""
    old = _read_json(f)
    if not isinstance(old, dict) or (old.get("plates_tv") or {}).get("version") != STAMP_VERSION:
        return False
    return not (retry_errors and old.get("status") == "error")


def check_code_marker(tv_root: Path, commit: str) -> None:
    """One code state per output root: TV/CODE_COMMIT is created with the first run (atomically: a link of a finished file, so that tasks that start together never read a half-written marker) and must equal the commit
    of every later run (a mixed folder could not be told apart afterwards)."""
    f = Path(tv_root) / "CODE_COMMIT"
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f"{f.name}.{os.getpid()}.tmp")
    tmp.write_text(commit + "\n")
    try:
        os.link(tmp, f)
    except FileExistsError:
        pass
    except OSError:                                                                             # a file system without hard links: the plain replace, only when the marker is absent
        if not f.exists():
            os.replace(tmp, f)
    finally:
        tmp.unlink(missing_ok=True)
    old = f.read_text().strip()
    if old != commit:
        raise SystemExit(f"FATAL: {f} holds the code commit {old!r}, this run is {commit!r}: one output root, one code state (use a fresh output root)")


def stage_run(root, arm: str, cap: str, scenes: list[str] | None, tv_root, poses: str = "arkit", shard: int = 0, nshards: int = 1, retry_errors: bool = False, commit: str | None = None) -> dict:
    """The cells of one shard, resumable (a stamped cell file is done), a failing cell an error cell and never a stop (a forbidden scene is a stop).  The log lines hold status, wall time and counts only."""
    from eval import frozen_config as C
    root, tv_root = Path(root), Path(tv_root)
    guard_path(root, "chain root")
    guard_path(tv_root, "output root")
    if tv_root.resolve() == root.resolve() or root.resolve() in tv_root.resolve().parents:
        raise SystemExit("FATAL: the output root must not be the chain's own root or inside it (the chain's results are only read)")
    cells = shard_cells(select_cells(root, arm, cap, scenes), shard, nshards)
    commit = os.environ.get("PTV_COMMIT", "") if commit is None else commit
    if commit:
        check_code_marker(tv_root, commit)
    n = {"cells": 0, "done_before": 0, "ok": 0, "skipped": 0, "error": 0, "identity_failed": 0}
    for _, sset, sd in cells:
        f = T.tv_path(tv_root, ORDER, arm, sset, sd.name)
        n["cells"] += 1
        if is_done(f, retry_errors):
            n["done_before"] += 1
            continue
        try:
            with C.scene_limit(C.SCENE_LIMIT_S["cpu"]):
                rec = run_plate_cell(arm, cap, sset, sd, root, tv_root, poses)
            n[rec["status"]] += 1
            if rec["status"] == "ok" and not rec.get("identity_ok"):
                n["identity_failed"] += 1
            print("ptv", arm, cap, sd.name, rec["status"], f"{rec['seconds']}s", "items", len(rec.get("items", [])), "identity", "ok" if rec.get("identity_ok") else "NOT-OK" if rec["status"] == "ok" else "-", flush=True)
        except ForbiddenScene:
            raise
        except Exception as e:                                                                  # noqa: BLE001
            n["error"] += 1
            _atomic_json(f, {"scan": sd.name, "set": sset, "arm": arm, "cap": cap, "order": ORDER, "status": "error", "error": repr(e), "tb": traceback.format_exc()[-2000:], "plates_tv": make_stamp({})})
            shutil.rmtree(tv_root / "work" / ORDER / arm / sd.name, ignore_errors=True)
            print("ERROR ptv", arm, cap, sd.name, repr(e), flush=True)
    print("stage ptv:", arm, f"cap {cap} shard {shard}/{nshards}", n, flush=True)
    return n


# ------------------------------------------------------------------------------------------------------------------------------ the collector
def _gate_path(used) -> str:
    return "carve" if used is True else "plane" if used is False else ""


def _chain_stock(c: dict | None):
    c = c or {}
    return _num(c.get("volume_pipeline_ml", c.get("volume_ml")))


def _chain_used(chain) -> bool | None:
    return (((chain or {}).get("support") or {}).get("carve") or {}).get("used")


def audit_item(c: dict | None, ci: dict | None, used) -> tuple[bool, list[str], bool | None]:
    """The collector's own re-derivation of one item's identity from the chain's run file as it is now (`c`, the chain's item) and the cell file's record of that item (`ci`): same id; the volume the cell stored for the
    chain is the chain's now; the envelope is equal; the chain's volume is the cell's forced carve where the chain's gate chose carving and the cell's plane-closing volume where it chose plane closing.  Returns (ok,
    reasons, geometry equal): the footprint and height of the chain's item against the re-run's, an informational extra that is not part of `ok`."""
    why: list[str] = []
    if c is None or ci is None:
        return False, ["no chain item" if c is None else "no cell record for the chain's item id"], None
    if _int_id(c.get("id")) is None or _int_id(ci.get("id")) != _int_id(c.get("id")):
        why.append(f"the cell's item id {ci.get('id')!r} is not the chain's {c.get('id')!r}")
    stock = _chain_stock(c)
    if not _rel_close(stock, ci.get("stock_ml")):
        why.append(f"the volume the cell stored for the chain ({ci.get('stock_ml')}) is not the chain's volume now ({stock})")
    if not _rel_close(c.get("volume_envelope_ml"), ci.get("envelope_ml")):
        why.append(f"the chain's envelope volume ({c.get('volume_envelope_ml')}) is not the re-run's ({ci.get('envelope_ml')})")
    if used is None:
        why.append("the chain's run file has no gate decision")
    else:
        target = ci.get("carve_ml") if used else ci.get("plane_ml")
        if not _rel_close(stock, target):
            why.append(f"the chain's volume ({stock}) is not the re-run's {'forced carve' if used else 'plane-closing volume'} ({target}) although the gate chose {'carving' if used else 'plane closing'}")
    geom = _rel_close(c.get("footprint_cm2"), ci.get("footprint_cm2")) and _rel_close(c.get("height_mm"), ci.get("height_mm"))
    return not why, why, geom


def _alignment_why(chain_items: list, tv_items: list) -> str | None:
    cid = [_int_id(c.get("id")) for c in chain_items]
    tid = [_int_id(i.get("id")) for i in tv_items]
    if cid != tid or None in cid or len(set(cid)) != len(cid):
        return f"the cell's item ids {tid} are not the chain's item ids {cid} (same ids, same order, unique)"
    return None


def _skip_state(reason) -> str:
    for prefix, state in SKIP_STATES:
        if str(reason).startswith(prefix):
            return state
    return "skipped_other"


DEFINITIONS = {
    "cells_done": "cells whose stamped cell file says ok or skipped (the chain had nothing to read); missing and error cells are not done",
    "cells_failed": "missing (no stamped cell file) plus error (the re-run raised)",
    "cells_identity_pass": "ok cells in which every kept chain item has identity_pass",
    "rows_identity_pass": "rows with identity_pass: row_status ok AND the wrapper's identity_ok AND the collector's own re-derivation audit_ok AND no conflict between the two AND the cell-level inputs_ok",
    "rows_expected_from_chain": "the number of kept items in the chain's run files now (one row per kept chain item, whatever the state of its cell)",
    "ok_all": "every cell done or a chain-side skip (not an absent chain file), every row passes, no conflict, one code commit, the scene list covers the whole chain list",
    "geom_equal": "informational: the footprint and height of the chain's item equal the re-run's (not part of identity_pass)",
}

ROW_FIELDS = ["root_tag", "arm", "capture", "variant", "scene", "set", "chain_item_id", "item_name",
              "v_stock", "v_carve", "v_plane", "v_env",
              "gate_path", "gate_why", "gate_sigma_mm", "gate_margin_mm", "gate_mode", "gate_forced_used", "gate_forced_why", "gate_forced_sigma_mm", "gate_forced_margin_mm",
              "carve_available", "v_carved_raw", "carve_raw_ml", "carve_model_ml", "hidden_ml", "footprint_cm2", "height_mm", "height_med_mm", "height_mean_mm", "kind",
              "env_chain_ml", "footprint_chain_cm2", "height_chain_mm", "geom_equal",
              "identity_ok", "identity_why", "audit_ok", "audit_why", "inputs_ok", "inputs_why", "identity_conflict", "identity_pass",
              "row_status", "cell_status", "cell_identity_ok", "n_chain", "n_rerun", "code_commit", "seconds"]


def cell_rows(tag: str, variant: str, arm: str, cap: str, sset: str, sd: Path, root: Path, tv_root: Path) -> tuple[list[dict], dict]:
    """The rows of one cell (one per kept item of the chain's run file as it is now) and the cell's entry of the manifest."""
    guard_scene(sd.name, " (collector)")
    chain = _read_json(Path(root) / "runs" / arm / sset / f"{sd.name}.json")
    tv = _read_json(T.tv_path(tv_root, ORDER, arm, sset, sd.name))
    stamp = tv.get("plates_tv") if isinstance(tv, dict) else None
    reason = None
    if not isinstance(tv, dict) or not isinstance(stamp, dict) or stamp.get("version") != STAMP_VERSION:
        state, reason = "missing", ("no cell file" if tv is None else "the cell file is not stamped (an interrupted cell)")
    elif tv.get("status") == "error":
        state, reason = "error", str(tv.get("error"))
    elif tv.get("status") == "skipped":
        state, reason = _skip_state(tv.get("reason")), tv.get("reason")
    elif tv.get("status") == "ok":
        state = "ok"
    else:
        state, reason = "missing", f"unknown cell status {tv.get('status')!r}"
    stamp = stamp if isinstance(stamp, dict) else {}
    tv = tv if isinstance(tv, dict) else {}
    chain_items = [c for c in (chain.get("items") or []) if isinstance(c, dict)] if isinstance(chain, dict) else []
    tv_items = [i for i in (tv.get("items") or []) if isinstance(i, dict)] if state == "ok" else []
    used = _chain_used(chain)
    ginfo = T.gate_info(chain) if isinstance(chain, dict) else {}
    forced = tv.get("gate_forced") or {}
    align = _alignment_why(chain_items, tv_items) if state == "ok" and chain_items else None
    by_id = {_int_id(i.get("id")): i for i in tv_items}
    base = {"root_tag": tag, "arm": arm, "capture": cap, "variant": variant, "scene": sd.name, "set": sset, "cell_status": state, "cell_identity_ok": tv.get("identity_ok") if state == "ok" else None,
            "n_chain": tv.get("n_chain"), "n_rerun": tv.get("n_rerun"), "code_commit": stamp.get("code_commit"), "seconds": tv.get("seconds"),
            "inputs_ok": stamp.get("inputs_ok") if state in ("ok", "error") else None, "inputs_why": "; ".join(stamp.get("inputs_why") or []) or None,
            "gate_path": _gate_path(used), "gate_why": ginfo.get("why"), "gate_sigma_mm": _num(ginfo.get("sigma_mm")), "gate_margin_mm": _num(ginfo.get("margin_mm")), "gate_mode": ginfo.get("mode"),
            "gate_forced_used": forced.get("used"), "gate_forced_why": forced.get("why"),
            "gate_forced_sigma_mm": _num(forced.get("sigma_mm")), "gate_forced_margin_mm": _num(forced.get("margin_mm"))}
    pairs: list[tuple[dict | None, dict | None]]
    if chain_items:
        pairs = [(c, by_id.get(_int_id(c.get("id")))) for c in chain_items]
    else:                                                                                           # the chain's file has no item now: only a cell that holds items can still produce rows (flagged)
        pairs = [(None, i) for i in tv_items]
    rows = []
    for c, ci in pairs:
        row = dict.fromkeys(ROW_FIELDS)                                                              # every row has every column (None where the cell gave nothing)
        row.update(base)
        row.update(chain_item_id=_int_id((c or ci or {}).get("id")), item_name=(c or {}).get("name"), v_stock=_chain_stock(c), env_chain_ml=_num((c or {}).get("volume_envelope_ml")),
                   footprint_chain_cm2=_num((c or {}).get("footprint_cm2")), height_chain_mm=_num((c or {}).get("height_mm")))
        if state == "ok" and c is None:
            row.update(row_status="chain_item_missing", identity_ok=False, identity_why="the chain's run file has no such item now", audit_ok=False, audit_why="the chain's run file has no such item now", identity_conflict=False)
        elif state == "ok" and ci is None:
            row.update(row_status="no_cell_item", identity_ok=False, identity_why="the cell file has no record of this chain item", audit_ok=False, audit_why="no cell record for the chain's item id", identity_conflict=False)
        elif state == "ok":
            ok, why, geom = audit_item(c, ci, used)
            if align:
                ok, why = False, why + [align]
            row.update(v_carve=_num(ci.get("carve_ml")), v_plane=_num(ci.get("plane_ml")), v_env=_num(ci.get("envelope_ml")), carve_available=ci.get("carve_available"), v_carved_raw=_num(ci.get("carved_ml")),
                       carve_raw_ml=_num(ci.get("carve_raw_ml")), carve_model_ml=_num(ci.get("carve_model_ml")), hidden_ml=_num(ci.get("hidden_ml")), footprint_cm2=_num(ci.get("footprint_cm2")),
                       height_mm=_num(ci.get("height_mm")), height_med_mm=_num(ci.get("height_med_mm")), height_mean_mm=_num(ci.get("height_mean_mm")), kind=ci.get("kind"), geom_equal=geom,
                       identity_ok=bool(ci.get("identity_ok")), identity_why=ci.get("identity_why"), audit_ok=ok, audit_why="; ".join(why) or None,
                       row_status="ok" if ci.get("found_in_rerun") else "item_not_in_rerun")
            row["identity_conflict"] = bool(ci.get("identity_ok")) != ok
        else:
            row.update(row_status={"error": "rerun_error", "missing": "cell_missing"}.get(state, "cell_skipped_but_chain_has_items"), identity_ok=False, identity_why=reason, audit_ok=False,
                       audit_why=reason, identity_conflict=False)
        row["identity_pass"] = bool(row["row_status"] == "ok" and row["identity_ok"] and row["audit_ok"] and not row["identity_conflict"] and row["inputs_ok"])
        rows.append(row)
    entry = {"scene": sd.name, "set": sset, "state": state, "reason": reason, "chain_items": len(chain_items), "rows": len(rows), "rows_pass": sum(1 for r in rows if r["identity_pass"]),
             "inputs_ok": base["inputs_ok"], "code_commit": stamp.get("code_commit"), "environment": f"python {stamp.get('python')} numpy {stamp.get('numpy')}" if stamp else None,
             "rerun_only_items": (len(set(i for i in (stamp.get("rerun_item_ids") or []) if i is not None) - {_int_id(c.get("id")) for c in chain_items}) if state == "ok" else None)}
    return rows, entry


def build_manifest(tag: str, variant: str, arm: str, cap: str, root: Path, tv_root: Path, scenes: list[str] | None, units_all: list, entries: list[dict], rows: list[dict], job_ids: str = "", seal_verify: str = "") -> dict:
    cells = len(entries)
    states = collections.Counter(e["state"] for e in entries)
    ok_cells = [e for e in entries if e["state"] == "ok"]
    passing = [e for e in ok_cells if e["rows"] == e["rows_pass"] and e["rows"] == e["chain_items"]]
    expected_rows = sum(e["chain_items"] for e in entries)
    bad = [e for e in entries if e["state"] in ("error", "missing") or (e["state"] == "ok" and e not in passing)]
    man = {"root_tag": tag, "arm": arm, "capture": cap, "variant": variant, "order": ORDER, "root": str(root), "tv_root": str(tv_root), "stamp_version": STAMP_VERSION,
           "scene_list_size": None if scenes is None else len(scenes), "chain_list_size": len(units_all), "chain_units_not_requested": len(units_all) - cells,
           "cells_expected": cells, "cells_by_state": dict(sorted(states.items())),
           "cells_done": sum(v for k, v in states.items() if k not in ("missing", "error")), "cells_failed": states.get("missing", 0) + states.get("error", 0),
           "cells_identity_pass": len(passing), "cells_identity_fail": len(ok_cells) - len(passing),
           "rows": len(rows), "rows_expected_from_chain": expected_rows, "rows_identity_pass": sum(1 for r in rows if r["identity_pass"]),
           "rows_identity_fail": sum(1 for r in rows if not r["identity_pass"]), "rows_by_status": dict(sorted(collections.Counter(r["row_status"] for r in rows).items())),
           "rows_wrapper_identity_ok": sum(1 for r in rows if r["identity_ok"]), "rows_audit_ok": sum(1 for r in rows if r["audit_ok"]), "rows_identity_conflict": sum(1 for r in rows if r["identity_conflict"]),
           "rows_inputs_not_ok": sum(1 for r in rows if not r["inputs_ok"]), "rows_geom_unequal": sum(1 for r in rows if r.get("geom_equal") is False),
           "rows_carve_unavailable": sum(1 for r in rows if r.get("carve_available") is False), "rows_by_gate_path": dict(sorted(collections.Counter(r["gate_path"] for r in rows).items())),
           "cells_with_rerun_only_items": sum(1 for e in entries if e.get("rerun_only_items")),
           "code_commits": dict(sorted(collections.Counter(str(e["code_commit"]) for e in entries if e["state"] != "missing").items())),
           "environments": dict(sorted(collections.Counter(str(e["environment"]) for e in entries if e["state"] != "missing").items())),
           "failed_cells": [{"scene": e["scene"], "state": e["state"], "reason": e["reason"], "rows": e["rows"], "rows_pass": e["rows_pass"]} for e in bad], "job_ids": job_ids, "seal_verify": seal_verify, "collector_commit": os.environ.get("PTV_COMMIT", ""), "definitions": DEFINITIONS}
    man["ok_all"] = bool(cells and not bad and man["rows"] == expected_rows and man["rows_identity_fail"] == 0 and man["rows_identity_conflict"] == 0 and man["rows_inputs_not_ok"] == 0
                         and len(man["code_commits"]) <= 1 and man["chain_units_not_requested"] == 0 and not states.get("skipped_chain_absent") and not states.get("skipped_other"))
    return man


def collect(root, arm: str, cap: str, tv_root, tag: str, variant: str, scenes: list[str] | None = None, job_ids: str = "", seal_verify: str = "") -> tuple[list[dict], dict]:
    """One row per kept chain item of every cell of the scene list (cells that are missing, failed or skipped included, flagged) and the manifest (counts, no volumes)."""
    root, tv_root = Path(root), Path(tv_root)
    guard_path(root, "chain root")
    guard_path(tv_root, "output root")
    cells = select_cells(root, arm, cap, scenes)
    units_all = chain_units(root, cap)
    rows: list[dict] = []
    entries: list[dict] = []
    for _, sset, sd in cells:
        r, e = cell_rows(tag, variant, arm, cap, sset, sd, root, tv_root)
        rows += r
        entries.append(e)
    return rows, build_manifest(tag, variant, arm, cap, root, tv_root, scenes, units_all, entries, rows, job_ids, seal_verify)


def read_seal_verify(path) -> str:
    """The last line of the output of `python -m eval.frozen_config verify SEAL.json` ("seal verified (810 files)" or "<n> mismatches"), "absent" when there is no such file, "empty" when it has no line: the statement
    that the code that ran is the sealed run's, as the manifest records it."""
    try:
        lines = [ln.strip() for ln in Path(path).read_text().splitlines() if ln.strip()]
    except (OSError, TypeError):
        return "absent"
    return lines[-1] if lines else "empty"


def write_outputs(rows: list[dict], manifest: dict, rows_path, manifest_path) -> None:
    rows_path, manifest_path = Path(rows_path), Path(manifest_path)
    rows_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = rows_path.with_name(rows_path.name + ".tmp")
    with tmp.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ROW_FIELDS, extrasaction="raise", restval="")
        w.writeheader()
        w.writerows({k: ("" if v is None else v) for k, v in r.items()} for r in rows)
    os.replace(tmp, rows_path)
    _atomic_json(manifest_path, manifest)


# ------------------------------------------------------------------------------------------------------------------------------ CLI
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, tv=True):
        p.add_argument("--root", type=Path, required=True, help="the chain's run root (only read)")
        p.add_argument("--arm", required=True)
        p.add_argument("--cap", required=True)
        p.add_argument("--scenes", type=Path, default=None, help="scene list (ids, or cells lines); default: every unit of the chain's list")
        if tv:
            p.add_argument("--tv-root", type=Path, required=True, help="the output root (never the chain's root)")
    r = sub.add_parser("run")
    common(r)
    r.add_argument("--poses", default="arkit")
    r.add_argument("--shard", type=int, default=0)
    r.add_argument("--nshards", type=int, default=1)
    r.add_argument("--retry-errors", action="store_true")
    c = sub.add_parser("collect")
    common(c)
    c.add_argument("--tag", required=True, help="root tag written to every row (val, s1_main, s1_v3b)")
    c.add_argument("--variant", required=True, help="sensor variant written to every row (iphone_v2, v3b_nom)")
    c.add_argument("--rows", type=Path, required=True)
    c.add_argument("--manifest", type=Path, required=True)
    c.add_argument("--job-ids", default="", help="free text recorded in the manifest (the Slurm job ids of the run array and of this collection)")
    c.add_argument("--seal-verify", type=Path, default=None, help="output file of `python -m eval.frozen_config verify SEAL.json` on the deployed tree; its last line is recorded in the manifest")
    L = sub.add_parser("cells")
    common(L, tv=False)
    L.add_argument("--shard", type=int, default=0)
    L.add_argument("--nshards", type=int, default=1)
    L.add_argument("--count", action="store_true")
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        guard_path(a.root, "chain root")
        scenes = read_scene_list(a.scenes) if a.scenes else None
        if a.cmd == "cells":
            cells = shard_cells(select_cells(a.root, a.arm, a.cap, scenes), a.shard, a.nshards)
            if a.count:
                print(len(cells))
            else:
                for c, sset, sd in cells:
                    print(f"{sset}\t{sd.name}\t{sd}")
            return 0
        guard_path(a.tv_root, "output root")
        if a.cmd == "run":
            stage_run(a.root, a.arm, a.cap, scenes, a.tv_root, a.poses, a.shard, a.nshards, a.retry_errors)
            return 0
        rows, man = collect(a.root, a.arm, a.cap, a.tv_root, a.tag, a.variant, scenes, a.job_ids, read_seal_verify(a.seal_verify))
        write_outputs(rows, man, a.rows, a.manifest)
        print(f"ptv collect {a.tag}: cells {man['cells_expected']} states {man['cells_by_state']}; rows {man['rows']} of {man['rows_expected_from_chain']} expected; identity pass {man['rows_identity_pass']}, fail {man['rows_identity_fail']}; "
              f"conflicts {man['rows_identity_conflict']}; ok_all {man['ok_all']}", flush=True)
        return 0 if man["ok_all"] else EXIT_FLAGGED
    except ForbiddenScene as e:
        print(str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
