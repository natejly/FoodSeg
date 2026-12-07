"""pipeline/eval/plates_threevol.py: the three volumes of every kept item of the chain's own cells on the simulated plates (full-plates stage 2; track MAIN/fullplates).

The re-run itself (the real `run_meal` on a scan with the stored SAM 3 dumps) needs a scan, the dumps and open3d and is checked by the cluster smoke; what is tested here is everything around it, on small fabricated
chain roots: the cells come from the chain's own list and the scene list, the shards cover every cell exactly once, the join to the chain is per chain item id (extras and fragments kept, an item only the re-run has is
ignored), the identity check flags (never repairs) a cell whose re-run is not the chain's, the cell-level input check, the collector's one row per kept chain item (also for cells that failed or are missing), its own
re-derivation of the identity, the guard of the second sealed set (scene ids s996000 to s997999 and the roots seal2 / confirm2cap) with no switch, and the field names of the REAL chain files (the committed run
files of the validation plates)."""
from __future__ import annotations

import csv
import json
import shutil
import sys
import tarfile
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import frozen_config as C  # noqa: E402
from eval import frozen_run as FR  # noqa: E402
from eval import plates_threevol as P  # noqa: E402
from eval import realsession_threevol as T  # noqa: E402
from test_famm import FakeRunMeal, make_auto_root, make_scan  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SCANS = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/valcap/T2/scans"


# ------------------------------------------------------------------------------------------------------------ fixtures
def citem(i, name, vol, env, fp=40.0, h=30.0):
    """an item of the CHAIN's run file (foodscan.main's conversion, volume_pipeline_ml set by frozen_run)"""
    return {"id": i, "name": name, "volume_ml": vol, "volume_pipeline_ml": vol, "volume_envelope_ml": env, "footprint_cm2": fp, "height_mm": h, "kind": "single"}


def chain_file(scene, items, used=True, sset="val", names=("kiwi", "potato"), counts=None, scan_root=SCANS):
    return {"arm": "FROZEN1", "cap": "T2", "set": sset, "scene": scene, "scene_dir": f"{scan_root}/{scene}", "chain": "frozen", "name_list": list(names), "name_counts": counts or {n: 1 for n in names},
            "p8": {"topk": "count"}, "status": "ok", "items": items,
            "support": {"carve": {"used": used, "why": "fake gate", "sigma_mm": 2.3, "margin_mm": 2.3, "mode": "auto"}}}


def raw_item(i, stock, used, env, fp=40.0, h=30.0, **kw):
    """a RAW run_meal item of the forced re-run that reproduces the chain: the forced carve is the chain's volume where the gate chose carving, the plane volume where it chose plane closing"""
    carve = stock if used else stock * 1.2
    plane = stock if not used else stock * 0.9
    return {"id": i, "volume_ml": carve, "volume_plane_ml": plane, "volume_envelope_ml": env, "volume_carved_ml": carve, "carve_raw_ml": carve - 4.0, "carve_model_ml": carve, "hidden_ml": 3.0,
            "footprint_cm2": fp, "height_mm": h, "height_med_mm": 12.0, "height_mean_mm": 13.0, "kind": "single", **kw}


class Replay:
    """stand-in for `realsession_threevol.rerun_automatic`: re-produces the chain's cell from the chain's own file; the knobs inject what a wrong replay would do"""

    def __init__(self):
        self.calls = []
        self.dev = {}               # (scene, item id) -> keys of the raw item to override
        self.extra = {}             # scene -> raw items only the re-run has
        self.raise_for = set()
        self.dup_for = set()
        self.reverse = False
        self.forced_gate = {"used": True, "why": "forced", "mode": "carve"}       # the gate record of the forced re-run (what `gate_info(raw)` reads)

    def __call__(self, arm, cap, sset, sd, root, poses, work):
        self.calls.append((arm, cap, sset, sd.name, Path(root), poses, Path(work)))
        Path(work).mkdir(parents=True, exist_ok=True)                                  # like the real re-run: a scratch folder that is removed at the end, and left behind by an exception
        (Path(work) / "scratch.txt").write_text("x")
        if sd.name in self.raise_for:
            raise RuntimeError("boom")
        chain = json.loads((Path(root) / "runs" / arm / sset / f"{sd.name}.json").read_text())
        used = chain["support"]["carve"]["used"]
        items = [raw_item(c["id"], c["volume_pipeline_ml"], used, c["volume_envelope_ml"], c["footprint_cm2"], c["height_mm"], **self.dev.get((sd.name, c["id"]), {})) for c in chain["items"]]
        items += self.extra.get(sd.name, [])
        if sd.name in self.dup_for:
            items.append(dict(items[0]))
        if self.reverse:
            items.reverse()
        shutil.rmtree(work, ignore_errors=True)
        return {"items": items, "support": {"carve": dict(self.forced_gate)}}


def make_root(tmp_path, cells: dict, sset="val", cap="T2", arm="FROZEN1", scan_root=SCANS):
    """a chain root: lists/<cap>.txt with one unit per scene and runs/<arm>/<set>/<scene>.json; `cells`: scene -> chain file (dict), None (no file) or the string 'error'"""
    root = tmp_path / "chain"
    (root / "lists").mkdir(parents=True)
    (root / "lists" / f"{cap}.txt").write_text("".join(f"{sset}\t{scan_root}/{s}\n" for s in cells))
    for s, body in cells.items():
        if body is None:
            continue
        f = root / "runs" / arm / sset / f"{s}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"scene": s, "error": "RuntimeError('crash')"} if body == "error" else body))
    return root


def three_cells():
    return {"s990000": chain_file("s990000", [citem(0, "kiwi", 100.0, 120.0), citem(1, "potato", 250.0, 300.0), citem(2, "potato", 12.0, 14.0)], used=True),
            "s990001": chain_file("s990001", [citem(3, "kiwi", 80.0, 95.0), citem(7, "bread", 31.0, 40.0)], used=False),
            "s990002": chain_file("s990002", [citem(5, "kiwi", 55.0, 60.0)], used=True)}


@pytest.fixture
def env(tmp_path, monkeypatch):
    """the replay and the A5 name reader replaced: the replay reproduces the chain, the A5 reader returns the chain's own stored name list (so the cell-level input check passes unless a test breaks it)"""
    rp = Replay()
    monkeypatch.setattr(T, "rerun_automatic", rp)
    names = {"override": None}

    def a5(root, cap, scene):
        if names["override"] is not None:
            return names["override"]
        ch = json.loads((Path(root) / "runs" / "FROZEN1" / "val" / f"{scene}.json").read_text())
        return ch["name_list"], ch["name_counts"], {}

    monkeypatch.setattr(FR, "a5_name_list", a5)
    monkeypatch.delenv("PTV_COMMIT", raising=False)
    return rp, names, tmp_path


def run_all(root, tv, scenes=None, **kw):
    return P.stage_run(root, "FROZEN1", "T2", scenes, tv, **kw)


def rows_of(root, tv, scenes=None):
    return P.collect(root, "FROZEN1", "T2", tv, "val", "iphone_v2", scenes)


# ------------------------------------------------------------------------------------------------------------ the guard
@pytest.mark.parametrize("name,refused", [("s996000", True), ("s997999", True), ("s996500", True), ("s996000_T2", True), ("s995999", False), ("s998000", False), ("s990000", False),
                                          ("s992200", False), ("20261017_212836_scan", False)])
def test_the_guard_refuses_exactly_the_second_sealed_range(name, refused):
    assert P.forbidden_scene(name) is refused
    if refused:
        with pytest.raises(P.ForbiddenScene, match="s996000 to s997999"):
            P.guard_scene(name)
    else:
        P.guard_scene(name)


def test_the_guard_refuses_a_scene_list_with_a_forbidden_id(tmp_path):
    f = tmp_path / "scenes.txt"
    f.write_text("s990000\ns996500\n")
    with pytest.raises(P.ForbiddenScene, match="s996500"):
        P.read_scene_list(f)
    f.write_text(f"val\t{SCANS}/s997001\n")                                      # a cells line: the scene is the directory name
    with pytest.raises(P.ForbiddenScene):
        P.read_scene_list(f)


def test_the_guard_refuses_a_chain_list_with_a_forbidden_scene(tmp_path, env):
    root = make_root(tmp_path, {"s990000": None, "s996001": None})
    with pytest.raises(P.ForbiddenScene, match="s996001"):
        P.chain_units(root, "T2")
    with pytest.raises(P.ForbiddenScene):
        P.select_cells(root, "FROZEN1", "T2", None)
    assert P.main(["cells", "--root", str(root), "--arm", "FROZEN1", "--cap", "T2"]) == 2


def test_the_guard_refuses_the_cell_itself_before_anything_is_read(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "run_cell", lambda *a, **k: pytest.fail("the wrapper must not be reached for a forbidden scene"))
    with pytest.raises(P.ForbiddenScene):
        P.run_plate_cell("FROZEN1", "T2", "val", Path(SCANS) / "s997000", tmp_path / "root", tmp_path / "tv")
    assert not (tmp_path / "tv").exists()


def test_the_guard_refuses_the_collector_too(tmp_path):
    with pytest.raises(P.ForbiddenScene):
        P.cell_rows("val", "iphone_v2", "FROZEN1", "T2", "val", Path(SCANS) / "s996123", tmp_path / "root", tmp_path / "tv")


def test_the_guard_refuses_the_roots_of_the_second_sealed_set(tmp_path):
    for bad in (tmp_path / "seal2" / "main", tmp_path / "confirm2cap" / "x", Path("/nfs/scratch/seal2")):
        with pytest.raises(P.ForbiddenScene, match="second sealed set"):
            P.guard_path(bad)
    P.guard_path(tmp_path / "frozen" / "confirm" / "sealed")                       # the FIRST sealed set is not forbidden
    root = make_root(tmp_path, {"s990000": chain_file("s990000", [citem(0, "kiwi", 1.0, 2.0)])})
    with pytest.raises(P.ForbiddenScene):
        P.stage_run(root, "FROZEN1", "T2", None, tmp_path / "confirm2cap" / "tv")
    assert P.main(["collect", "--root", str(root), "--arm", "FROZEN1", "--cap", "T2", "--tv-root", str(tmp_path / "seal2" / "tv"), "--tag", "x", "--variant", "y",
                   "--rows", str(tmp_path / "r.csv"), "--manifest", str(tmp_path / "m.json")]) == 2
    assert not (tmp_path / "r.csv").exists()


def test_no_option_switches_the_guard_off(tmp_path):
    ap = P.build_parser()
    opts = {o for sp in ap._subparsers._group_actions[0].choices.values() for a in sp._actions for o in a.option_strings}
    assert not any(w in o for o in opts for w in ("forbid", "guard", "allow", "force", "seal2", "unsafe", "skip", "ignore", "bypass", "second"))
    root = make_root(tmp_path, {"s996001": None})
    for flag in ("--allow-forbidden", "--force", "--no-guard"):
        with pytest.raises(SystemExit):
            P.main(["run", "--root", str(root), "--arm", "FROZEN1", "--cap", "T2", "--tv-root", str(tmp_path / "tv"), flag])
    assert P.main(["run", "--root", str(root), "--arm", "FROZEN1", "--cap", "T2", "--tv-root", str(tmp_path / "tv")]) == 2
    assert not (tmp_path / "tv").exists()                                           # the refusal came before anything was written


def test_a_forbidden_scene_that_reaches_the_loop_stops_the_stage_instead_of_becoming_an_error_cell(tmp_path, env, monkeypatch):
    root = make_root(tmp_path, {"s990000": chain_file("s990000", [citem(0, "kiwi", 1.0, 2.0)])})
    monkeypatch.setattr(P, "select_cells", lambda *a, **k: [("T2", "val", Path(SCANS) / "s997500")])      # the selection bypassed
    with pytest.raises(P.ForbiddenScene):
        P.stage_run(root, "FROZEN1", "T2", None, tmp_path / "tv")
    assert not (tmp_path / "tv").exists() or not list((tmp_path / "tv").rglob("*.json"))                          # no cell file, in particular no error cell


# ------------------------------------------------------------------------------------------------------------ scene list, cells, shards
def test_scene_list_formats_and_errors(tmp_path):
    f = tmp_path / "s.txt"
    f.write_text("# comment\n\ns990002\nval\t/some/dir/s990000\n  s990001  \n")
    assert P.read_scene_list(f) == ["s990002", "s990000", "s990001"]
    f.write_text("s990000\ns990000\n")
    with pytest.raises(ValueError, match="twice"):
        P.read_scene_list(f)
    f.write_text("\n# nothing\n")
    with pytest.raises(ValueError, match="no scene"):
        P.read_scene_list(f)


def test_cells_are_the_chains_own_units_restricted_to_the_scene_list_in_the_chains_order(tmp_path, env):
    root = make_root(tmp_path, three_cells())
    assert [sd.name for _, _, sd in P.select_cells(root, "FROZEN1", "T2", None)] == ["s990000", "s990001", "s990002"]
    cells = P.select_cells(root, "FROZEN1", "T2", ["s990002", "s990000"])                                  # the chain's order, not the list's
    assert [(c, s, str(sd)) for c, s, sd in cells] == [("T2", "val", f"{SCANS}/s990000"), ("T2", "val", f"{SCANS}/s990002")]
    with pytest.raises(ValueError, match="not in the chain's list"):
        P.select_cells(root, "FROZEN1", "T2", ["s990000", "s990009"])
    dup = make_root(tmp_path / "d", {"s990000": None})
    (dup / "lists" / "T2.txt").write_text(f"val\t{SCANS}/s990000\nval\t{SCANS}/s990000\n")
    with pytest.raises(ValueError, match="twice"):
        P.chain_units(dup, "T2")


def test_the_arm_decides_the_capture_and_only_the_replayable_chains_are_accepted(tmp_path, env):
    assert (P.arm_capture("FROZEN1"), P.arm_capture("SEG"), P.arm_capture("BASE"), P.arm_capture("CAP")) == ("T2", "T0", "T0", "T2")
    for arm in ("GTM_T2", "ORN_T2", "NAM8", "NOPE"):
        with pytest.raises(ValueError):
            P.arm_capture(arm)
    root = make_root(tmp_path, three_cells())
    with pytest.raises(ValueError, match="runs on the capture T2"):
        P.select_cells(root, "FROZEN1", "T0", None)


@pytest.mark.parametrize("n,k", [(1, 1), (1, 3), (7, 3), (7, 7), (7, 8), (10, 4), (285, 60), (95, 32)])
def test_shards_hold_every_cell_exactly_once(n, k):
    cells = list(range(n))
    shards = [P.shard_cells(cells, i, k) for i in range(k)]
    flat = [c for s in shards for c in s]
    assert sorted(flat) == cells and len(flat) == n                                  # covered, none twice
    assert all(s == sorted(s) for s in shards)
    assert max(len(s) for s in shards) - min(len(s) for s in shards) <= 1            # balanced
    for bad in ((-1, k), (k, k), (0, 0)):
        with pytest.raises(ValueError):
            P.shard_cells(cells, *bad)


def test_the_stage_over_all_shards_runs_every_cell_once_and_resumes(tmp_path, env):
    rp, _, _ = env
    cells = {f"s99000{i}": chain_file(f"s99000{i}", [citem(0, "kiwi", 10.0 + i, 20.0 + i), citem(1, "potato", 30.0 + i, 40.0 + i)], used=bool(i % 2)) for i in range(7)}
    root = make_root(tmp_path, cells)
    tv = tmp_path / "tv"
    total = {"cells": 0, "ok": 0, "done_before": 0}
    for i in range(3):
        n = run_all(root, tv, None, shard=i, nshards=3)
        assert n["error"] == 0 and n["skipped"] == 0 and n["identity_failed"] == 0
        for k in total:
            total[k] += n[k]
    assert total == {"cells": 7, "ok": 7, "done_before": 0}
    assert sorted(c[3] for c in rp.calls) == sorted(cells)                           # each cell re-run exactly once
    assert len(list((tv / "automatic" / "FROZEN1" / "val").glob("*.json"))) == 7
    n = run_all(root, tv, None, shard=0, nshards=1)                                  # a second pass recomputes nothing
    assert n["done_before"] == 7 and n["ok"] == 0 and len(rp.calls) == 7


# ------------------------------------------------------------------------------------------------------------ one cell
def test_the_cell_hands_the_wrapper_the_chains_inputs_and_writes_only_under_the_output_root(tmp_path, env):
    rp, _, _ = env
    root = make_root(tmp_path, three_cells())
    tv = tmp_path / "tv"
    snap = lambda r: sorted((str(p), p.stat().st_mtime_ns) for p in Path(r).rglob("*"))      # noqa: E731
    before = snap(root)
    rec = P.run_plate_cell("FROZEN1", "T2", "val", Path(SCANS) / "s990000", root, tv)
    assert snap(root) == before                                                      # the chain's root is only read
    arm, cap, sset, scene, root_, poses, work = rp.calls[0]
    assert (arm, cap, sset, scene, root_, poses) == ("FROZEN1", "T2", "val", "s990000", root, "arkit")
    assert work == tv / "work" / "automatic" / "FROZEN1" / "s990000" and not work.exists()                       # the scratch folder is below the output root and is gone
    f = tv / "automatic" / "FROZEN1" / "val" / "s990000.json"
    assert json.loads(f.read_text()) == json.loads(json.dumps(rec, default=float)) and rec["plates_tv"]["version"] == P.STAMP_VERSION and rec["plates_tv"]["inputs_ok"] is True
    assert rec["status"] == "ok" and rec["identity_ok"] is True and rec["n_chain"] == 3 and rec["order"] == "automatic"


def test_the_join_is_per_chain_item_id_extras_are_kept_and_an_item_only_the_rerun_has_is_ignored(tmp_path, env):
    rp, _, _ = env
    cells = {"s990000": chain_file("s990000", [citem(3, "kiwi", 100.0, 120.0), citem(7, "potato", 40.0, 50.0), citem(8, "potato", 6.0, 7.0), citem(12, "bread", 70.0, 90.0)], used=False)}
    root = make_root(tmp_path, cells)
    rp.extra["s990000"] = [raw_item(99, 5.0, False, 6.0)]                            # an item only the re-run has
    rp.reverse = True                                                                # and the re-run lists its items in another order
    tv = tmp_path / "tv"
    run_all(root, tv)
    rows, man = rows_of(root, tv)
    assert [r["chain_item_id"] for r in rows] == [3, 7, 8, 12] and len(rows) == 4    # one row per kept chain item, fragments and extras included, the re-run's extra item not
    by = {r["chain_item_id"]: r for r in rows}
    for i, stock in ((3, 100.0), (7, 40.0), (8, 6.0), (12, 70.0)):
        assert by[i]["v_stock"] == stock and by[i]["v_plane"] == stock and by[i]["v_carve"] == pytest.approx(1.2 * stock)      # gate chose plane: stock = plane, the carve is the other number
    assert man["cells_with_rerun_only_items"] == 1 and man["rows"] == man["rows_expected_from_chain"] == 4 and man["ok_all"] is True


@pytest.mark.parametrize("used", [True, False])
def test_the_gate_choice_carries_the_chains_number(tmp_path, env, used):
    rp, _, _ = env
    root = make_root(tmp_path, {"s990000": chain_file("s990000", [citem(0, "kiwi", 100.0, 120.0)], used=used)})
    # the OTHER estimator moves: not tied to the chain's number, the cell still passes; the chosen one moves: flagged
    rp.dev[("s990000", 0)] = {"volume_plane_ml": 77.0} if used else {"volume_ml": 77.0}
    run_all(root, tmp_path / "tv")
    rows, man = rows_of(root, tmp_path / "tv")
    assert rows[0]["identity_pass"] is True and man["ok_all"] is True and rows[0]["gate_path"] == ("carve" if used else "plane")
    rp.dev[("s990000", 0)] = {"volume_ml": 77.0} if used else {"volume_plane_ml": 77.0}
    run_all(root, tmp_path / "tv2")
    rows, man = rows_of(root, tmp_path / "tv2")
    assert rows[0]["identity_pass"] is False and rows[0]["identity_ok"] is False and rows[0]["audit_ok"] is False and not man["ok_all"]
    assert "gate chose" in rows[0]["identity_why"] and man["cells_identity_fail"] == 1


def test_a_cell_that_fails_the_identity_is_flagged_in_its_rows_never_repaired_and_never_dropped(tmp_path, env):
    rp, _, _ = env
    root = make_root(tmp_path, three_cells())
    rp.dev[("s990000", 1)] = {"volume_envelope_ml": 301.0}                           # one item of one cell: not the same lift
    tv = tmp_path / "tv"
    n = run_all(root, tv)
    assert n["identity_failed"] == 1 and n["ok"] == 3
    rows, man = rows_of(root, tv)
    assert len(rows) == 6 and man["rows"] == man["rows_expected_from_chain"] == 6
    bad = [r for r in rows if not r["identity_pass"]]
    assert [(r["scene"], r["chain_item_id"]) for r in bad] == [("s990000", 1)] and "envelope volume differs" in bad[0]["identity_why"] and "envelope" in bad[0]["audit_why"]
    assert bad[0]["v_env"] == 301.0 and bad[0]["env_chain_ml"] == 300.0              # both numbers stay, nothing is repaired
    assert man["rows_identity_pass"] == 5 and man["rows_identity_fail"] == 1 and man["cells_identity_pass"] == 2 and man["cells_identity_fail"] == 1 and man["ok_all"] is False
    assert [c["scene"] for c in man["failed_cells"]] == ["s990000"]


def test_the_cell_level_input_check_flags_a_replay_that_does_not_read_the_chains_inputs(tmp_path, env):
    rp, names, _ = env
    root = make_root(tmp_path, three_cells())
    names["override"] = (["kiwi", "bread"], {"kiwi": 1, "bread": 1}, {})              # the A5 names the replay would read differ from the ones the chain stored
    run_all(root, tmp_path / "tv")
    rows, man = rows_of(root, tmp_path / "tv")
    assert all(not r["identity_pass"] and r["inputs_ok"] is False and r["identity_ok"] is True for r in rows if r["scene"] == "s990000")        # the volumes agree, the inputs do not
    assert "name list" in rows[0]["inputs_why"] and man["rows_inputs_not_ok"] == 6 and man["ok_all"] is False
    names["override"] = (["kiwi", "potato"], {"kiwi": 2, "potato": 1}, {})                      # same names, other counts
    run_all(root, tmp_path / "tv2")
    rows, _ = rows_of(root, tmp_path / "tv2")
    assert any("name counts" in (r["inputs_why"] or "") for r in rows)


@pytest.mark.parametrize("key,val,word", [("arm", "SEG", "arm"), ("cap", "T0", "cap"), ("set", "confirm", "set"), ("scene", "s999999", "scene"), ("scene_dir", "/elsewhere/s990000", "scene_dir"), ("chain", "shipped", "kind"),
                                          ("p8", {"topk": "one"}, "P8")])
def test_check_inputs_names_every_field_that_differs(tmp_path, env, key, val, word):
    root = make_root(tmp_path, three_cells())
    chain = json.loads((root / "runs" / "FROZEN1" / "val" / "s990000.json").read_text())
    sd = Path(SCANS) / "s990000"
    assert P.check_inputs("FROZEN1", "T2", "val", sd, root, chain) == []
    chain[key] = val
    why = P.check_inputs("FROZEN1", "T2", "val", sd, root, chain)
    assert len(why) == 1 and word in why[0]
    chain = json.loads((root / "runs" / "FROZEN1" / "val" / "s990000.json").read_text())
    chain["items"][1]["id"] = chain["items"][0]["id"]
    assert P.check_inputs("FROZEN1", "T2", "val", sd, root, chain) == ["chain item ids are not unique"]


def test_check_inputs_for_the_shipped_chain_compares_the_stored_8b_names(tmp_path, env):
    root = tmp_path / "root"
    (root / "names8b" / "T0").mkdir(parents=True)
    (root / "names8b" / "T0" / "s1.json").write_text(json.dumps({"names": ["kiwi"], "items": [{"name": "kiwi"}]}))
    chain = {"arm": "BASE", "cap": "T0", "set": "val", "scene": "s1", "scene_dir": "/d/s1", "chain": "shipped", "vlm_names": ["kiwi"], "items": []}
    assert P.check_inputs("BASE", "T0", "val", Path("/d/s1"), root, chain) == []
    chain["vlm_names"] = ["potato"]
    assert "stored 8B names" in P.check_inputs("BASE", "T0", "val", Path("/d/s1"), root, chain)[0]


def test_duplicate_item_ids_in_the_rerun_make_an_error_cell_and_the_chains_items_still_get_rows(tmp_path, env):
    rp, _, _ = env
    root = make_root(tmp_path, three_cells())
    rp.dup_for.add("s990001")
    n = run_all(root, tmp_path / "tv")
    assert n["error"] == 1 and n["ok"] == 2
    assert not (tmp_path / "tv" / "work" / "automatic" / "FROZEN1" / "s990001").exists()
    rows, man = rows_of(root, tmp_path / "tv")
    err = [r for r in rows if r["scene"] == "s990001"]
    assert len(err) == 2 and all(r["row_status"] == "rerun_error" and not r["identity_pass"] and r["v_carve"] is None and r["v_stock"] in (80.0, 31.0) for r in err)
    assert "more than once" in err[0]["identity_why"] and man["cells_by_state"] == {"error": 1, "ok": 2} and man["cells_failed"] == 1 and len(rows) == 6


def test_an_exception_of_the_rerun_is_an_error_cell_and_stays_unless_retry_errors(tmp_path, env):
    rp, _, _ = env
    root = make_root(tmp_path, three_cells())
    rp.raise_for.add("s990002")
    tv = tmp_path / "tv"
    n = run_all(root, tv)
    assert (n["ok"], n["error"]) == (2, 1) and len(rp.calls) == 3
    assert not (tv / "work" / "automatic" / "FROZEN1" / "s990002").exists()                                     # the scratch folder the failed re-run left behind is removed
    rec = json.loads((tv / "automatic" / "FROZEN1" / "val" / "s990002.json").read_text())
    assert rec["status"] == "error" and "boom" in rec["error"] and rec["plates_tv"]["version"] == P.STAMP_VERSION
    n = run_all(root, tv)                                                             # an error cell is a result: not recomputed
    assert n["done_before"] == 3 and len(rp.calls) == 3
    rp.raise_for.clear()
    n = run_all(root, tv, retry_errors=True)                                          # only an infrastructure re-run (logged beforehand) redoes it
    assert (n["done_before"], n["ok"]) == (2, 1) and len(rp.calls) == 4
    assert json.loads((tv / "automatic" / "FROZEN1" / "val" / "s990002.json").read_text())["status"] == "ok"


def test_an_unstamped_cell_file_is_an_interrupted_cell_not_a_done_one(tmp_path, env):
    rp, _, _ = env
    root = make_root(tmp_path, three_cells())
    tv = tmp_path / "tv"
    T.run_cell("automatic", "FROZEN1", "T2", "val", Path(SCANS) / "s990000", root, root, tv, "arkit", rerun=rp)       # what the wrapper alone writes: no stamp
    f = tv / "automatic" / "FROZEN1" / "val" / "s990000.json"
    assert f.exists() and not P.is_done(f)
    rows, man = rows_of(root, tv, ["s990000"])                                       # the collector does not take it for a cell either
    assert man["cells_by_state"] == {"missing": 1} and all(r["row_status"] == "cell_missing" and not r["identity_pass"] for r in rows) and len(rows) == 3
    rec = json.loads(f.read_text())
    rec["plates_tv"] = {"version": P.STAMP_VERSION + 1, "inputs_ok": True}                 # a stamp of another format is not this driver's stamp
    f.write_text(json.dumps(rec))
    assert not P.is_done(f) and rows_of(root, tv, ["s990000"])[1]["cells_by_state"] == {"missing": 1}
    n = run_all(root, tv)
    assert n["done_before"] == 0 and n["ok"] == 3 and P.is_done(f)
    f.write_text("{not json")
    assert not P.is_done(f)


def test_cells_the_chain_could_not_run_are_skipped_with_their_reason_and_have_no_rows(tmp_path, env):
    root = make_root(tmp_path, {"s990000": None, "s990001": "error", "s990002": chain_file("s990002", [], used=True), "s990003": chain_file("s990003", [citem(0, "kiwi", 9.0, 10.0)])})
    tv = tmp_path / "tv"
    n = run_all(root, tv)
    assert (n["skipped"], n["ok"], n["error"]) == (3, 1, 0)
    rows, man = rows_of(root, tv)
    assert man["cells_by_state"] == {"ok": 1, "skipped_chain_absent": 1, "skipped_chain_error_row": 1, "skipped_no_items": 1}
    assert len(rows) == 1 and man["rows_expected_from_chain"] == 1 and man["cells_failed"] == 0
    assert man["failed_cells"] == []                                                                       # a chain-side skip is counted, it is not a failure of this stage
    assert man["ok_all"] is False                                                                          # but a chain file that is absent is not a clean run


def test_the_hook_changes_nothing_about_the_wrappers_own_call(tmp_path, env, monkeypatch):
    seen = {}
    monkeypatch.setattr(T, "rerun_automatic", lambda *a: seen.update(args=a) or {"items": [raw_item(0, 100.0, True, 120.0)]})
    root = make_root(tmp_path, {"s990000": chain_file("s990000", [citem(0, "kiwi", 100.0, 120.0)])})
    P.run_plate_cell("FROZEN1", "T2", "val", Path(SCANS) / "s990000", root, tmp_path / "tv", "arkit")
    assert seen["args"] == ("FROZEN1", "T2", "val", Path(SCANS) / "s990000", root, "arkit", tmp_path / "tv" / "work" / "automatic" / "FROZEN1" / "s990000")


def test_one_code_state_per_output_root(tmp_path, env):
    root = make_root(tmp_path, three_cells())
    tv = tmp_path / "tv"
    run_all(root, tv, commit="aaaa1111")
    assert (tv / "CODE_COMMIT").read_text().strip() == "aaaa1111"
    run_all(root, tv, commit="aaaa1111")
    with pytest.raises(SystemExit, match="one code state"):
        run_all(root, tv, commit="bbbb2222")
    run_all(root, tmp_path / "other", commit="bbbb2222")                              # another root, another code state: fine


def test_the_output_root_is_never_the_chains_root_or_inside_it(tmp_path, env):
    root = make_root(tmp_path, three_cells())
    for bad in (root, root / "tv"):
        with pytest.raises(SystemExit, match="only read"):
            P.stage_run(root, "FROZEN1", "T2", None, bad)
    assert not (root / "tv").exists() and not (root / "automatic").exists()


# ------------------------------------------------------------------------------------------------------------ the collector
def test_the_collector_writes_one_row_per_kept_chain_item_with_the_columns_the_stage_promises(tmp_path, env):
    rp, _, _ = env
    cells = three_cells()
    cells["s990003"] = chain_file("s990003", [citem(0, "kiwi", 9.0, 10.0), citem(1, "bread", 4.0, 5.0)], used=False)      # a cell that is never run
    root = make_root(tmp_path, cells)
    tv = tmp_path / "tv"
    run_all(root, tv, ["s990000", "s990001", "s990002"])                                # s990003 stays missing
    rows, man = rows_of(root, tv)
    assert len(rows) == 8 == man["rows"] == man["rows_expected_from_chain"]                # the missing cell's two items are rows too, flagged
    miss = [r for r in rows if r["scene"] == "s990003"]
    assert all(r["row_status"] == "cell_missing" and r["identity_pass"] is False and r["v_carve"] is None and r["v_stock"] in (9.0, 4.0) for r in miss) and man["cells_by_state"] == {"missing": 1, "ok": 3}
    assert man["cells_failed"] == 1 and man["ok_all"] is False and man["cells_done"] == 3 and man["cells_expected"] == 4
    out = tmp_path / "rows.csv"
    P.write_outputs(rows, man, out, tmp_path / "manifest.json")
    with out.open() as f:
        rd = csv.DictReader(f)
        assert rd.fieldnames == P.ROW_FIELDS
        got = list(rd)
    for k in ("root_tag", "arm", "capture", "variant", "scene", "chain_item_id", "v_stock", "v_carve", "v_plane", "v_env", "gate_path", "gate_why", "footprint_cm2", "height_mm", "identity_ok", "identity_why"):
        assert k in P.ROW_FIELDS
    first = got[0]
    assert (first["root_tag"], first["arm"], first["capture"], first["variant"], first["scene"], first["chain_item_id"], first["item_name"]) == ("val", "FROZEN1", "T2", "iphone_v2", "s990000", "0", "kiwi")
    assert (float(first["v_stock"]), float(first["v_carve"]), float(first["v_plane"]), float(first["v_env"])) == (100.0, 100.0, pytest.approx(90.0), 120.0)      # gate chose carving on s990000
    assert (first["gate_path"], first["gate_why"], float(first["gate_sigma_mm"]), first["identity_ok"], first["identity_pass"], first["carve_available"], first["row_status"]) == ("carve", "fake gate", 2.3, "True", "True", "True", "ok")
    assert (float(first["footprint_cm2"]), float(first["height_mm"]), float(first["height_med_mm"]), float(first["env_chain_ml"]), first["geom_equal"]) == (40.0, 30.0, 12.0, 120.0, "True")
    assert got[3]["gate_path"] == "plane" and float(got[3]["v_stock"]) == 80.0 and float(got[3]["v_plane"]) == 80.0 and float(got[3]["v_carve"]) == pytest.approx(96.0)
    assert [(r["scene"], r["chain_item_id"]) for r in got[:6]] == [("s990000", "0"), ("s990000", "1"), ("s990000", "2"), ("s990001", "3"), ("s990001", "7"), ("s990002", "5")]
    assert json.loads((tmp_path / "manifest.json").read_text())["rows"] == 8


def test_the_carve_that_was_not_available_is_flagged_in_its_row(tmp_path, env):
    rp, _, _ = env
    root = make_root(tmp_path, {"s990000": chain_file("s990000", [citem(0, "kiwi", 100.0, 120.0)], used=False)})
    rp.dev[("s990000", 0)] = {"volume_carved_ml": None, "volume_ml": 100.0}
    run_all(root, tmp_path / "tv")
    rows, man = rows_of(root, tmp_path / "tv")
    assert rows[0]["carve_available"] is False and man["rows_carve_unavailable"] == 1 and rows[0]["identity_pass"] is True


def test_the_collector_re_derives_the_identity_and_catches_a_cell_file_that_lies(tmp_path, env):
    rp, _, _ = env
    root = make_root(tmp_path, three_cells())
    tv = tmp_path / "tv"
    run_all(root, tv)
    f = tv / "automatic" / "FROZEN1" / "val" / "s990000.json"
    rec = json.loads(f.read_text())
    rec["items"][1]["plane_ml"], rec["items"][1]["carve_ml"] = 1.0, 2.0                    # numbers that are not the chain's, while the wrapper's flags still say identity_ok
    f.write_text(json.dumps(rec))
    rows, man = rows_of(root, tv)
    r = [x for x in rows if x["scene"] == "s990000" and x["chain_item_id"] == 1][0]
    assert r["identity_ok"] is True and r["audit_ok"] is False and r["identity_conflict"] is True and r["identity_pass"] is False and "gate chose carving" in r["audit_why"]
    assert man["rows_identity_conflict"] == 1 and man["ok_all"] is False


def test_the_collector_catches_a_chain_file_that_changed_after_the_cell_was_computed(tmp_path, env):
    root = make_root(tmp_path, three_cells())
    tv = tmp_path / "tv"
    run_all(root, tv)
    g = root / "runs" / "FROZEN1" / "val" / "s990002.json"
    ch = json.loads(g.read_text())
    ch["items"][0]["volume_pipeline_ml"] = 56.0                                          # the chain was re-run in the meantime
    g.write_text(json.dumps(ch))
    rows, man = rows_of(root, tv)
    r = [x for x in rows if x["scene"] == "s990002"][0]
    assert r["audit_ok"] is False and r["identity_ok"] is True and r["identity_conflict"] is True and "the chain's volume now" in r["audit_why"] and r["v_stock"] == 56.0 and man["ok_all"] is False


def test_the_collector_catches_cell_items_that_are_not_the_chains_items(tmp_path, env):
    root = make_root(tmp_path, three_cells())
    tv = tmp_path / "tv"
    run_all(root, tv)
    f = tv / "automatic" / "FROZEN1" / "val" / "s990000.json"
    rec = json.loads(f.read_text())
    rec["items"].reverse()                                                                # same ids, another order: not what the chain scored, position by position
    f.write_text(json.dumps(rec))
    rows, man = rows_of(root, tv)
    cell = [x for x in rows if x["scene"] == "s990000"]
    assert [x["chain_item_id"] for x in cell] == [0, 1, 2] and all(x["audit_ok"] is False and "same ids, same order" in x["audit_why"] and x["identity_pass"] is False for x in cell)
    assert all(x["identity_pass"] for x in rows if x["scene"] != "s990000")
    rec["items"].pop()                                                                    # an item without a record
    f.write_text(json.dumps(rec))
    rows, _ = rows_of(root, tv)
    assert sum(1 for x in rows if x["scene"] == "s990000" and x["row_status"] == "no_cell_item") == 1


def test_a_chain_item_the_rerun_did_not_have_is_flagged(tmp_path, env, monkeypatch):
    rp, _, _ = env
    root = make_root(tmp_path, three_cells())
    orig = rp.__call__

    def drop_last(arm, cap, sset, sd, root_, poses, work):
        raw = orig(arm, cap, sset, sd, root_, poses, work)
        if sd.name == "s990000":
            raw["items"] = raw["items"][:-1]
        return raw
    monkeypatch.setattr(T, "rerun_automatic", drop_last)
    run_all(root, tmp_path / "tv")
    rows, man = rows_of(root, tmp_path / "tv")
    lost = [r for r in rows if r["row_status"] == "item_not_in_rerun"]
    assert [(r["scene"], r["chain_item_id"]) for r in lost] == [("s990000", 2)] and lost[0]["identity_pass"] is False and lost[0]["v_carve"] is None and len(rows) == 6


def test_collect_cli_writes_the_files_first_and_exits_nonzero_when_anything_is_flagged(tmp_path, env):
    rp, _, _ = env
    root = make_root(tmp_path, three_cells())
    tv = tmp_path / "tv"
    scenes = tmp_path / "scenes.txt"
    scenes.write_text("s990000\ns990001\ns990002\n")
    common = ["--root", str(root), "--arm", "FROZEN1", "--cap", "T2", "--tv-root", str(tv), "--scenes", str(scenes)]
    assert P.main(["run", *common, "--shard", "0", "--nshards", "2"]) == 0
    out = ["--tag", "val", "--variant", "iphone_v2", "--rows", str(tmp_path / "r.csv"), "--manifest", str(tmp_path / "m.json"), "--job-ids", "run=1 collect=2", "--seal-verify", str(tmp_path / "seal.txt")]
    (tmp_path / "seal.txt").write_text("HASH MISMATCH docs/CONFIRM_PREREG.md: x\n1 mismatches\n\nseal verified (810 files)\n")
    assert P.main(["collect", *common, *out]) == P.EXIT_FLAGGED                              # shard 1 has not run: its cell is missing
    m = json.loads((tmp_path / "m.json").read_text())
    assert m["cells_by_state"] == {"missing": 1, "ok": 2} and (tmp_path / "r.csv").exists()
    assert P.main(["run", *common, "--shard", "1", "--nshards", "2"]) == 0
    assert P.main(["collect", *common, *out]) == 0
    m = json.loads((tmp_path / "m.json").read_text())
    assert m["ok_all"] is True and m["rows"] == 6 and m["rows_identity_pass"] == 6 and m["cells_identity_pass"] == 3 and m["chain_units_not_requested"] == 0 and m["scene_list_size"] == 3
    assert m["variant"] == "iphone_v2" and m["root_tag"] == "val" and m["arm"] == "FROZEN1" and m["capture"] == "T2" and m["order"] == "automatic" and m["job_ids"] == "run=1 collect=2" and m["seal_verify"] == "seal verified (810 files)"
    assert P.main(["cells", "--root", str(root), "--arm", "FROZEN1", "--cap", "T2", "--scenes", str(scenes), "--shard", "1", "--nshards", "2", "--count"]) == 0


def test_a_scene_list_that_is_smaller_than_the_chains_list_is_reported_not_hidden(tmp_path, env):
    root = make_root(tmp_path, three_cells())
    run_all(root, tmp_path / "tv", ["s990000"])
    rows, man = rows_of(root, tmp_path / "tv", ["s990000"])
    assert man["cells_expected"] == 1 and man["chain_list_size"] == 3 and man["chain_units_not_requested"] == 2 and man["ok_all"] is False        # a smoke is not a complete run


def test_audit_item_checks_each_condition_on_its_own():
    c = citem(4, "kiwi", 100.0, 120.0)
    ci = {"id": 4, "stock_ml": 100.0, "envelope_ml": 120.0, "carve_ml": 100.0, "plane_ml": 90.0, "footprint_cm2": 40.0, "height_mm": 30.0}
    assert P.audit_item(c, ci, True) == (True, [], True)
    ok, why, _ = P.audit_item(c, ci, False)                                              # the gate chose plane closing: the chain's number would have to be the plane volume (90), it is 100
    assert ok is False and len(why) == 1 and "plane-closing volume" in why[0] and "plane closing" in why[0]
    assert P.audit_item(c, dict(ci, plane_ml=100.0), False)[0] is True
    for bad in (dict(ci, id=5), dict(ci, stock_ml=101.0), dict(ci, envelope_ml=121.0), dict(ci, carve_ml=None), dict(ci, carve_ml=float("nan"))):
        ok, why, _ = P.audit_item(c, bad, True)
        assert ok is False and len(why) >= 1
    assert [len(P.audit_item(c, dict(ci, **kw), True)[1]) for kw in ({"id": 5}, {"stock_ml": 101.0}, {"envelope_ml": 121.0})] == [1, 1, 1]       # one reason each
    ok, why, _ = P.audit_item(c, ci, None)
    assert ok is False and "no gate decision" in why[0]
    assert P.audit_item(c, dict(ci, footprint_cm2=41.0), True) == (True, [], False)       # the geometry is informational: not part of ok
    assert P.audit_item(c, dict(ci, height_mm=31.0), True) == (True, [], False)
    assert P.audit_item(None, ci, True)[0] is False and P.audit_item(c, None, True)[0] is False
    assert P.audit_item(dict(c, volume_pipeline_ml=None), ci, True)[0] is False           # the chain's own volume is missing: nothing to tie
    c2 = {k: v for k, v in c.items() if k != "volume_pipeline_ml"}
    assert P.audit_item(c2, ci, True)[0] is True                                          # no volume_pipeline_ml key: the chain's volume_ml (the wrapper's rule)
    assert P.audit_item(dict(c, id=True), dict(ci, id=True), True)[0] is False            # a bool is not an item id


def test_the_numeric_helpers():
    assert P._rel_close(100.0, 100.0) and P._rel_close(0.0, 5e-7) and P._rel_close(100.0, 100.0 + 1e-5) and not P._rel_close(100.0, 100.0 + 1e-3) and not P._rel_close(0.0, 5e-6)
    assert not P._rel_close(None, 1.0) and not P._rel_close(1.0, float("nan")) and not P._rel_close("x", 1.0)
    assert [P._int_id(x) for x in (3, 3.0, "7", 3.5, None, True, float("inf"), "x")] == [3, 3, 7, None, None, None, None, None]
    assert P._num("2.5") == 2.5 and P._num(None) is None and P._num(float("inf")) is None and P._num("x") is None


def test_the_seal_verification_line_is_read_from_the_end_of_the_verify_output(tmp_path):
    f = tmp_path / "v.txt"
    assert P.read_seal_verify(f) == "absent" and P.read_seal_verify(None) == "absent"
    f.write_text("")
    assert P.read_seal_verify(f) == "empty"
    f.write_text("HASH MISMATCH a: b c\n1 mismatches\n")
    assert P.read_seal_verify(f) == "1 mismatches"
    f.write_text("seal verified (810 files)\n\n")
    assert P.read_seal_verify(f) == "seal verified (810 files)"


def test_the_audits_tolerance_is_the_wrappers():
    assert (P.REL_TOL, P.ABS_TOL) == (T.REL_TOL, T.ABS_TOL) == (1e-6, 1e-6)


def test_the_audit_flags_a_deviation_of_one_part_in_ten_thousand_that_a_loose_tolerance_would_pass(tmp_path, env):
    rp, _, _ = env
    root = make_root(tmp_path, {"s990000": chain_file("s990000", [citem(0, "kiwi", 100.0, 120.0)], used=True)})
    rp.dev[("s990000", 0)] = {"volume_ml": 100.01}                                      # 1e-4 relative
    run_all(root, tmp_path / "tv")
    rows, _ = rows_of(root, tmp_path / "tv")
    assert rows[0]["identity_ok"] is False and rows[0]["audit_ok"] is False and rows[0]["identity_conflict"] is False and rows[0]["identity_pass"] is False


# ------------------------------------------------------------------------------------------------------------ the real chain files
TAR = REPO / "results" / "frozen" / "val" / "runs_json.tar.gz"


@pytest.mark.skipif(not TAR.exists(), reason="results/frozen/val/runs_json.tar.gz not present")
def test_the_real_validation_run_files_go_through_the_driver_and_every_row_passes(tmp_path, env):
    """The field names the driver reads (arm, cap, set, scene, scene_dir, chain, name_list, name_counts, p8, items' id / volume_pipeline_ml / volume_envelope_ml / footprint_cm2 / height_mm, support.carve.used) are
    those of the committed run files of the validation plates; a replay that reproduces the chain passes every row, both gate paths occur, and P8 of the chain is the committed constant."""
    cells = {}
    with tarfile.open(TAR) as tf:
        members = sorted(m for m in tf.getnames() if m.startswith("main/runs/FROZEN1/val/") and m.endswith(".json") and ".lift" not in m)[:40]
        for m in members:
            j = json.loads(tf.extractfile(m).read())
            cells[j["scene"]] = j
    assert len(cells) == 40
    root = make_root(tmp_path, {s: j for s, j in cells.items()}, scan_root=SCANS)
    (root / "lists" / "T2.txt").write_text("".join(f"{j['set']}\t{j['scene_dir']}\n" for j in cells.values()))
    for j in cells.values():
        assert j["p8"] == dict(C.P8_CFG) and j["chain"] == "frozen" and j["cap"] == "T2" and j["arm"] == "FROZEN1"
    n = run_all(root, tmp_path / "tv")
    assert n["error"] == 0 and n["identity_failed"] == 0
    rows, man = rows_of(root, tmp_path / "tv")
    kept = sum(len(j.get("items") or []) for j in cells.values())
    assert kept > 40 and len(rows) == kept == man["rows_expected_from_chain"]
    assert man["rows_identity_pass"] == kept and man["ok_all"] is True and set(man["rows_by_gate_path"]) <= {"carve", "plane"} and man["rows_inputs_not_ok"] == 0
    assert man["rows_geom_unequal"] == 0
    assert {r["gate_path"] for r in rows} == {"carve", "plane"}


# ------------------------------------------------------------------------------------------------------------ end to end through the real wrapper
class FakeRef:
    def relative_height(self, pts):
        return np.linspace(0.004, 0.02, len(pts))


class VolRunMeal(FakeRunMeal):
    """run_meal stand-in whose item volumes follow the `volume` keyword like the real stage does (the stand-in of tests/test_realsession_threevol.py): 'carve' (forced) -> the carved volume; 'auto' -> the carved
    volume when the gate is on, plane closing (0.9 x the envelope) when it is off.  It calls `self.item_volume_result` by attribute, so the capture wrappers of eval.szp_run (the real ones) see every item."""

    def __init__(self, gate_on: bool):
        super().__init__()
        self.gate_on = gate_on
        self.env_scale = 1.0

    def item_volume_result(self, volume_envelope_ml, item_pts, ref, name, kind=None, carved_ml=None):
        return {"volume_envelope_ml": volume_envelope_ml, "volume_ml": 0.9 * volume_envelope_ml if carved_ml is None else carved_ml, "volume_carved_ml": carved_ml}

    def run(self, scan_dir, *a, **kw):
        base = super().run(scan_dir, *a, **kw)
        mode = kw.get("volume", "auto")
        on = mode == "carve" or (mode == "auto" and self.gate_on)
        items = []
        for it, carve in zip(base["items"], (100.0, 250.0)):
            r = self.item_volume_result(it["volume_envelope_ml"] * (self.env_scale if mode == "carve" else 1.0), np.zeros((5, 3)), FakeRef(), it["name"], "single", carved_ml=carve if on else None)
            items.append({**it, **r, "carve_raw_ml": None if not on else carve - 4.0, "carve_model_ml": None if not on else carve, "hidden_ml": 3.0 if on else None})
        base["items"] = items
        base["support"]["carve"] = {"used": on, "why": f"fake gate {mode}", "sigma_mm": 2.3, "margin_mm": 2.3, "mode": mode}
        return base


@pytest.fixture
def vol_fake(monkeypatch):
    def install(gate_on):
        import foodscan
        import foodscan.main as M
        fm = VolRunMeal(gate_on)
        monkeypatch.setitem(sys.modules, "foodscan.run_meal", fm)
        monkeypatch.setattr(foodscan, "run_meal", fm, raising=False)
        monkeypatch.setattr(M, "render_overlay", lambda *a, **k: None)
        return fm
    return install


@pytest.mark.parametrize("gate_on", [True, False])
def test_end_to_end_through_the_real_wrapper_on_a_stand_in_for_run_meal(tmp_path, vol_fake, gate_on):
    """The REAL cell code (`frozen_run.run_shipped` for the chain's cell, then this driver: `run_cell`, `rerun_automatic`, `forced_carve`, `szp_run.captures`, the identity check, the stamp, the collector) on a run_meal
    that obeys the `volume` keyword: the chain's cell is produced, the replay re-runs it once under the forced carve, the chain's root is only read, and the rows hold the three volumes of the SAME run, tied to the
    chain's number (gate on: stock = forced carve; gate off: stock = plane closing and the forced carve is the other number)."""
    from foodscan import main as M
    fm = vol_fake(gate_on)
    sd = make_scan(tmp_path)
    root = make_auto_root(tmp_path, sd, cap="T2")
    res = FR.run_shipped("CAP", "T2", "segbench", sd, root, "arkit")
    chain_calls = len(fm.calls)
    assert [i["volume_ml"] for i in res["items"]] == ([100.0, 250.0] if gate_on else [99.0, 234.0]) and res["support"]["carve"]["used"] is gate_on
    snap = lambda r: sorted((str(p), p.stat().st_mtime_ns) for p in Path(r).rglob("*"))      # noqa: E731
    before = snap(root)
    tv = tmp_path / "tv"
    n = P.stage_run(root, "CAP", "T2", None, tv, "arkit")
    assert n == {"cells": 1, "done_before": 0, "ok": 1, "skipped": 0, "error": 0, "identity_failed": 0}, n
    assert snap(root) == before                                                                  # the chain's root is only READ
    assert not (tv / "work" / "automatic" / "CAP" / "s1").exists()
    assert len(fm.calls) == chain_calls + 1 and fm.calls[-1]["kw"].get("volume") == "carve" and all(c["kw"].get("volume", "auto") == "auto" for c in fm.calls[:chain_calls])
    assert M.SETTINGS["volume"] == "auto"
    rows, man = P.collect(root, "CAP", "T2", tv, "val", "iphone_v2")
    assert man["ok_all"] is True and man["rows"] == 2 and man["rows_identity_pass"] == 2 and man["cells_by_state"] == {"ok": 1}
    by = {r["item_name"]: r for r in rows}
    k = by["kiwi"]
    assert (k["v_stock"], k["v_carve"], k["v_plane"], k["v_env"]) == ((100.0, 100.0, 99.0, 110.0) if gate_on else (99.0, 100.0, 99.0, 110.0))
    assert k["gate_path"] == ("carve" if gate_on else "plane") and k["carve_available"] is True and k["height_med_mm"] == pytest.approx(12.0) and k["geom_equal"] is True
    assert [r["v_stock"] for r in rows] == [i["volume_ml"] for i in res["items"]]                # the chain's numbers, read back


def test_end_to_end_a_replay_that_does_not_reproduce_the_chain_is_flagged_and_still_gets_its_rows(tmp_path, vol_fake):
    fm = vol_fake(True)
    sd = make_scan(tmp_path)
    root = make_auto_root(tmp_path, sd, cap="T2")
    FR.run_shipped("CAP", "T2", "segbench", sd, root, "arkit")
    fm.env_scale = 1.01                                                                          # another GPU type or another code state would move the lift: the replay's envelope is not the chain's
    n = P.stage_run(root, "CAP", "T2", None, tmp_path / "tv", "arkit")
    assert n["ok"] == 1 and n["identity_failed"] == 1
    rows, man = P.collect(root, "CAP", "T2", tmp_path / "tv", "val", "iphone_v2")
    assert len(rows) == 2 and man["rows_identity_pass"] == 0 and man["ok_all"] is False and all("envelope volume differs" in r["identity_why"] for r in rows)
    assert all(r["v_env"] == pytest.approx(1.01 * e) for r, e in zip(rows, (110.0, 260.0)))      # the numbers are kept as the replay gave them


# ------------------------------------------------------------------------------------------------------------ the forced re-run's own gate record in the rows
def test_rows_carry_the_sigma_and_margin_of_the_forced_reruns_own_gate_record(env):
    """The cell file holds the gate record of the forced re-run (gate_forced: used, why, sigma_mm, margin_mm, mode).  The rows carry its sigma and margin in their own columns, next to (never instead of) the
    chain's own gate record (sigma 2.3 and margin 2.3 in the fabricated chain files), and None where the cell gave nothing (a missing cell)."""
    rp, _, tmp = env
    rp.forced_gate = {"used": True, "why": "forced", "mode": "carve", "sigma_mm": 3.75, "margin_mm": 1.25}
    root = make_root(tmp, three_cells())
    run_all(root, tmp / "tv", scenes=["s990000", "s990001"])                                       # s990002 stays a missing cell
    rows, _ = rows_of(root, tmp / "tv")
    done = [r for r in rows if r["cell_status"] == "ok"]
    missing = [r for r in rows if r["cell_status"] == "missing"]
    assert len(done) == 5 and len(missing) == 1 and len(rows) == 6
    assert all(r["gate_forced_sigma_mm"] == 3.75 and r["gate_forced_margin_mm"] == 1.25 for r in done)
    assert all(r["gate_sigma_mm"] == 2.3 and r["gate_margin_mm"] == 2.3 for r in rows)               # the chain's own record is another column, unchanged
    assert missing[0]["gate_forced_sigma_mm"] is None and missing[0]["gate_forced_margin_mm"] is None
    assert {"gate_forced_sigma_mm", "gate_forced_margin_mm"} <= set(P.ROW_FIELDS)
