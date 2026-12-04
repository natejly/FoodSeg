"""eval.traincap / tools.traincap_finalize and the capture scripts (docs/TRAIN_DEV.md section 3): the low-ring second capture of the NON-sealed train plate scenes as a thin wrapper over eval.confirmcap, built to FOLLOW a
running generation chain.  Synthetic fixtures only (no cluster data, no Blender)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import confirmcap as C  # noqa: E402
from eval import traincap as T  # noqa: E402
from test_confirmcap import _depth_clean, _mrow, _qa_rec, _row, _stock, _write_manifest  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
TOL = {"rel": 1e-12, "abs": 1e-12}


def trow(sid, **kw):
    kw.setdefault("setname", "train")
    kw.setdefault("seed", 995)
    return _mrow(sid, **kw)


# ------------------------------------------------------------------------------------------------------------------------ selection, patching
def test_selection_is_accepted_plate_train_only_and_never_confirm_or_val():
    rows = [trow("s994202"), trow("s994201", status="rejected"), trow("s994201", attempt=1, seed=1995), trow("s994203", kind="bowl"), _mrow("s990001"), _mrow("s992200", setname="val"),
            trow("s995200", recipe="v2", seed=996), trow("s994204", status="gen_failed"), _mrow("s991000", recipe="v2", seed=992)]
    acc = T.accepted_plate_train(rows)
    assert [r["scene"] for r in acc] == ["s994201", "s994202", "s995200"] and [r["attempt"] for r in acc] == [1, 0, 0]
    assert T.accepted_plate_train(list(reversed(rows))) == acc
    with pytest.raises(ValueError, match="REFUSED"):
        T.accepted_plate_train([trow("s990005")])                                       # a row that says train but carries a CONFIRM id
    with pytest.raises(ValueError, match="outside the train range"):
        T.accepted_plate_train([trow("s992005")])                                       # ... or a validation id
    with pytest.raises(ValueError):
        T.accepted_plate_train([dict(trow("s994209"), dish="bowl")])
    assert T.accepted_plate_train([_mrow(f"s990{k:03d}") for k in range(5)]) == []      # a CONFIRM-only manifest selects nothing
    assert C.accepted_plate_confirm([trow("s994202")]) == []                            # confirmcap itself is untouched
    assert T.is_train_sid("s994200") and T.is_train_sid("s995369") and not T.is_train_sid("s993258") and not T.is_train_sid("s991999")


def test_patched_installs_and_restores():
    orig, keys = C.accepted_plate_confirm, C.META_ITEM_KEYS
    rows = [trow("s994202"), _mrow("s990001")]
    assert [r["scene"] for r in C.accepted_plate_confirm(rows)] == ["s990001"]
    with T.patched():
        assert [r["scene"] for r in C.accepted_plate_confirm(rows)] == ["s994202"]
        r = C.rows_from_manifest(rows)[0]
        assert r["sid"] == "s994202" and r["set"] == "train" and r["assets"].endswith("plan/assets_train.jsonl") and r["seed"] == "995" and r["stock_root"].endswith("nightgen2/gen")
        assert C.LOW_CAMERA_NOTE == T.TRAIN_LOW_CAMERA_NOTE and set(T.EXTRA_ITEM_KEYS) <= set(C.META_ITEM_KEYS)
        meta = C.scene_meta(dict(trow("s994202"), items=[{"id": 1, "family": "A", "family_fresh": False, "pool_origin": "v1", "volume_ml": 12.5, "mass_g": 13.0, "kcal": 30.0}]))
        assert meta["items"][0]["pool_origin"] == "v1" and meta["items"][0]["kcal"] == 30.0
    assert C.accepted_plate_confirm is orig and C.META_ITEM_KEYS is keys and C.PRIMARY_STATEMENT != T.TRAIN_PRIMARY_STATEMENT
    with pytest.raises(RuntimeError):
        with T.patched():
            raise RuntimeError("x")
    assert C.accepted_plate_confirm is orig and C.META_ITEM_KEYS is keys                # restored after an error too


# ------------------------------------------------------------------------------------------------------------------------ the live-manifest snapshot
def test_snapshot_parses_only_complete_train_lines_atomically_and_never_goes_backwards(tmp_path):
    src, dst = tmp_path / "manifest.jsonl", tmp_path / "snap" / "manifest_train.jsonl"
    conf = json.dumps(_mrow("s990001"))
    good = [json.dumps(trow("s994200")), json.dumps(trow("s994201", status="rejected")), json.dumps(trow("s995200", recipe="v2", seed=996))]
    # garbage WITHOUT the train marker (would crash a parser), a val row, three train rows, a corrupt complete train line, and a train line still being written (no newline)
    src.write_text("\n".join([conf, "{this is not json and mentions confirm", json.dumps(_mrow("s992200", setname="val")), good[0], good[1], '{"set": "train", "scene": "s99', good[2]]) + "\n" + good[0][:30])
    r = T.snapshot_manifest(src, dst)
    assert r == {"lines_in_source": 7, "train_rows": 3, "skipped_partial": 1, "accepted_plate": 2, "kept_old": False}
    assert dst.read_text().splitlines() == good and not list(dst.parent.glob("*.tmp*"))
    # the source is rewritten while being read (fewer accepted rows): the old snapshot is kept
    src.write_text(conf + "\n" + good[0] + "\n")
    r = T.snapshot_manifest(src, dst)
    assert r["kept_old"] and r["accepted_plate"] == 2 and dst.read_text().splitlines() == good
    # a new accepted row appears
    src.write_text("\n".join([conf] + good + [json.dumps(trow("s994202"))]) + "\n")
    assert T.snapshot_manifest(src, dst)["accepted_plate"] == 3 and len(dst.read_text().splitlines()) == 4
    # a train row with a CONFIRM id is a data error, never copied
    src.write_text(json.dumps(trow("s990009")) + "\n")
    with pytest.raises(ValueError, match="refuses"):
        T.snapshot_manifest(src, tmp_path / "other.jsonl")
    assert not (tmp_path / "other.jsonl").exists()
    # CLI
    src.write_text("\n".join([conf] + good) + "\n")
    assert T.main(["snapshot", "--src", str(src), "--dst", str(tmp_path / "cli.jsonl")]) == 0
    assert (tmp_path / "cli.jsonl").read_text().splitlines() == good


# ------------------------------------------------------------------------------------------------------------------------ rows, claims, commands
def test_render_args_of_a_train_row_are_the_stock_generation_command():
    row = C.row_from_manifest(trow("s995200", recipe="v2", seed=996))
    a = C.render_args(row, "T2", "/o", "/c", "/b")
    assert a[a.index("--assets") + 1].endswith("plan/assets_train.jsonl") and a[a.index("--start") + 1] == "995200" and a[a.index("--seed") + 1] == "996" and "--recipe" in a and "--keep-raw" in a
    assert a[a.index("--root") + 1] == "/o/T2" and "--from-settled" in a and a[a.index("--lowring") + 1] == "T2"


def test_claim_validates_plate_and_refuses_confirm_and_val_ids(tmp_path):
    _stock(tmp_path, "s994202", seed=995)
    _stock(tmp_path, "s994203", seed=995, kind="bowl")
    r_ok = _row(tmp_path, "s994202", seed=995, set="train")
    r_bowl = _row(tmp_path, "s994203", seed=995, set="train")
    assert C.check_row_vs_stock(r_bowl) is None and "plates only" in T.check_row_vs_stock_train(r_bowl) and T.check_row_vs_stock_train(r_ok) is None
    assert "REFUSED" in T.check_row_vs_stock_train(_row(tmp_path, "s990001", seed=991)) and "REFUSED" in T.check_row_vs_stock_train(_row(tmp_path, "s992200", seed=993))
    out = tmp_path / "out"
    got = C.claim_next([r_bowl, r_ok], out, ["T2"], "j1", validate=T.check_row_vs_stock_train)
    assert got[0]["sid"] == "s994202" and C.dead_path(out, "T2", "s994203").exists()


def test_cli_claim_rows_and_cmd(tmp_path, capsys):
    man = _write_manifest(tmp_path, [trow("s994202"), trow("s995200", recipe="v2", seed=996), _mrow("s990001"), _mrow("s992200", setname="val")])
    assert T.main(["rows", "--manifest", str(man)]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert [ln.split("\t")[0] for ln in lines] == ["s994202", "s995200"] and lines[0].split("\t")[-1] == "train" and lines[1].split("\t")[10] == "v2"
    assert T.main(["cmd", "--row", lines[1], "--arm", "T2", "--out", "/o", "--code", "/c"]) == 0
    assert "--recipe\0v2" in capsys.readouterr().out
    rows_file = tmp_path / "rows.tsv"
    rows_file.write_text("s990001\tng2\t/x\n")
    with pytest.raises(SystemExit, match="REFUSED"):
        T.main(["claim", "--rows", str(rows_file), "--out", str(tmp_path / "o")])


def test_variants_refuse_to_delete_the_generation_chains_raw_frames():
    ok = ["variants", "--gen", "/s/traincap/T2", "--label", "T2", "--scenes", "f", "--out", "/o", "--delete-raw"]
    T.check_variants_args(ok)
    T.check_variants_args(["variants", "--gen", f"{C.NG2}/gen", "--label", "stock", "--scenes", "f", "--out", "/o"])             # building stock variants from the raw frames is fine
    for bad in (["variants", "--gen", f"{C.NG2}/gen", "--label", "stock", "--delete-raw"], ["variants", "--gen", "/x", "--label", "stock", "--delete-raw"], ["variants", "--gen", f"{C.NG2}/gen", "--label", "T2", "--delete-raw"]):
        with pytest.raises(SystemExit, match="REFUSED"):
            T.check_variants_args(bad)
    with pytest.raises(SystemExit, match="REFUSED"):
        T.main(["variants", "--gen", f"{C.NG2}/gen", "--label", "stock", "--scenes", "f", "--out", "/o", "--variants", "v3b_nom", "--delete-raw"])


# ------------------------------------------------------------------------------------------------------------------------ lists, e2only, finalize (train names)
def _fixture(tmp_path):
    """Two accepted train scenes: s994200 passes (exact identity), s995200 fails only E2 (offending low frame 27); a CONFIRM and a val row sit in the live manifest; variants, QA, chain list, E2 causes, join check exist."""
    live_rows = [trow("s994200", fresh=(False, False)), trow("s995200", recipe="v2", seed=996, fresh=(False, False)), _mrow("s990001"), _mrow("s992200", setname="val")]
    live = _write_manifest(tmp_path, live_rows)
    snap = tmp_path / "manifest_train.jsonl"
    T.snapshot_manifest(live, snap)
    out, qa, gate, lists = tmp_path / "out", tmp_path / "out" / "qa", tmp_path / "gate", tmp_path / "lists"
    for d in (qa, gate, lists):
        d.mkdir(parents=True, exist_ok=True)

    def rec(sid, exact, **kw):
        q = _qa_rec(sid, **kw)
        q.update(identity_tolerance=TOL, identity_exact=exact)
        return q
    (qa / "s994200.json").write_text(json.dumps(rec("s994200", True, ok=True)))
    (qa / "s995200.json").write_text(json.dumps(rec("s995200", True, gates=["E2_near_plane"], recipe="v2")))
    _depth_clean(out, "s995200", {27: 0.041})
    (gate / "s995200.json").write_text(json.dumps({"checks": {"E2_near_plane": {"depth_clean_min_m": 0.041}}}))
    for v in ("v3b_nom", "v3b_high"):
        for lab in ("stock", "T2"):
            for sid in ("s994200", "s995200"):
                d = out / "var" / v / lab / sid
                d.mkdir(parents=True)
                (d / "gt.json").write_text(json.dumps({"lidar_params": {"bias": 1.0}}))
    ng2 = tmp_path / "train_plate_accepted.txt"
    ng2.write_text("s994200\ns995200\n")
    fam = tmp_path / "families.json"
    fam.write_text(json.dumps({"fam0": {"split": "train", "fresh": False}, "fam1": {"split": "train", "fresh": False}}))
    return live, snap, out, qa, gate, lists, ng2, fam


def _run_lists(tmp_path, snap, out, qa, gate, lists, ng2, fam):
    base = ["--manifest", str(snap), "--out", str(out), "--qa-dir", str(qa), "--dest", str(lists)]
    assert T.main(["lists"] + base + ["--var", str(out / "var"), "--ng2-list", str(ng2)]) == 0
    assert T.main(["e2only"] + base + ["--gate-dir", str(gate)]) == 0
    (lists / "e2_causes.json").write_text(json.dumps({"scenes": {"s995200": {"e2_failed": True}, "s994200": {"e2_failed": False}}}))
    (lists / "meta_join_check.json").write_text(json.dumps({"ok": True}))


def test_lists_e2only_and_strict_with_train_names_and_a_clean_finalize(tmp_path):
    live, snap, out, qa, gate, lists, ng2, fam = _fixture(tmp_path)
    _run_lists(tmp_path, snap, out, qa, gate, lists, ng2, fam)
    assert (lists / "train_plates_both.txt").read_text() == "s994200\n" and (lists / "train_plates_strict.txt").read_text() == "s994200\n"
    assert (lists / "train_plates_e2only.txt").read_text() == "s995200\t27\n" and not (lists / "val_plates_both.txt").exists() and not (lists / "confirm_plates_both.txt").exists()
    sm = json.loads((lists / "traincap_summary.json").read_text())
    assert sm["set"] == "train" and sm["n_accepted_plate_confirm"] == 2 and sm["n_both_pass"] == 1 and sm["failures"].keys() == {"s995200"} and "s990001" not in sm["scenes"] and "s992200" not in sm["scenes"]
    assert sm["sensor_variants"]["v3b_high/stock"] == 1 and sm["sensor_variants"]["v3b_nom/lidar_params_equal"] == 1
    assert "TRAIN capture" in (lists / "traincap_summary.md").read_text() and "CONFIRM capture" not in (lists / "traincap_summary.md").read_text()
    assert C.accepted_plate_confirm.__module__ == "eval.confirmcap" and C.PRIMARY_STATEMENT != T.TRAIN_PRIMARY_STATEMENT            # nothing stays patched
    from tools import traincap_finalize as F
    r = F.check(out, lists, snap, live, fam)
    assert r["ok"], r["problems"]
    assert r["n_accepted"] == 2 and r["n_both"] == 1 and r["n_e2only"] == 1 and set(r["sha256"]) >= {"train_plates_both.txt", "traincap_summary.json"}
    assert F.main(["--out", str(out), "--lists", str(lists), "--manifest", str(snap), "--live", str(live), "--families", str(fam)]) == 0 and (lists / "FINAL_OK").exists() and not (lists / "FINAL_FAILED.json").exists()


def test_finalize_names_each_problem(tmp_path):
    from tools import traincap_finalize as F
    live, snap, out, qa, gate, lists, ng2, fam = _fixture(tmp_path)
    _run_lists(tmp_path, snap, out, qa, gate, lists, ng2, fam)
    # (1) a variant is missing
    import shutil
    shutil.rmtree(out / "var" / "v3b_high" / "stock" / "s994200")
    _run_lists(tmp_path, snap, out, qa, gate, lists, ng2, fam)
    assert any("v3b_high/stock" in p for p in F.check(out, lists, snap, live, fam)["problems"])
    (out / "var" / "v3b_high" / "stock" / "s994200").mkdir()
    (out / "var" / "v3b_high" / "stock" / "s994200" / "gt.json").write_text(json.dumps({"lidar_params": {"bias": 1.0}}))
    _run_lists(tmp_path, snap, out, qa, gate, lists, ng2, fam)
    assert F.check(out, lists, snap, live, fam)["ok"]
    # (2) a scene was accepted in the live manifest after the snapshot
    _write_manifest(tmp_path, [trow("s994200"), trow("s995200", recipe="v2", seed=996), trow("s994201"), _mrow("s990001")])
    assert any("not the live manifest's accepted train set" in p for p in F.check(out, lists, snap, live, fam)["problems"])
    _write_manifest(tmp_path, [trow("s994200", fresh=(False, False)), trow("s995200", recipe="v2", seed=996, fresh=(False, False)), _mrow("s990001")])
    # (3) a family that is not a train family
    fam.write_text(json.dumps({"fam0": {"split": "train"}, "fam1": {"split": "test"}}))
    assert any("not train families" in p for p in F.check(out, lists, snap, live, fam)["problems"])
    fam.write_text(json.dumps({"fam0": {"split": "train"}, "fam1": {"split": "train"}}))
    # (4) the chain's own list disagrees with the manifest rule (lag or a missing scene)
    ng2.write_text("s994200\n")
    _run_lists(tmp_path, snap, out, qa, gate, lists, ng2, fam)
    assert any("cross-check" in p for p in F.check(out, lists, snap, live, fam)["problems"])
    ng2.write_text("s994200\ns995200\n")
    _run_lists(tmp_path, snap, out, qa, gate, lists, ng2, fam)
    # (5) a pending scene
    (qa / "s995200.json").unlink()
    _run_lists(tmp_path, snap, out, qa, gate, lists, ng2, fam)
    assert any("pending" in p for p in F.check(out, lists, snap, live, fam)["problems"])
    assert F.main(["--out", str(out), "--lists", str(lists), "--manifest", str(snap)]) == 1 and (lists / "FINAL_FAILED.json").exists() and not (lists / "FINAL_OK").exists()


# ------------------------------------------------------------------------------------------------------------------------ the cause analysis through the wrapper
def test_e2cause_and_e2report_commands(tmp_path):
    pytest.importorskip("scipy")
    import numpy as np
    from test_valcap import DH, DW, _synthetic_scan
    out = tmp_path / "out"
    scan, spec = _synthetic_scan(out / "T2", "s994202", n_frames=26)
    (out / "T2" / "specs" / "s994202").mkdir(parents=True)
    (out / "T2" / "specs" / "s994202" / "spec.json").write_text(json.dumps(spec))
    d = np.fromfile(scan / "gt" / "depth_clean" / "000025.f32", "<f4").reshape(DH, DW)
    d[20, 30] = 0.05
    d.tofile(scan / "gt" / "depth_clean" / "000025.f32")
    qa = out / "qa"
    qa.mkdir()
    q = dict(_qa_rec("s994202", gates=["E2_near_plane"]), identity_tolerance=TOL)
    (qa / "s994202.json").write_text(json.dumps(q))
    man = _write_manifest(tmp_path, [trow("s994202"), _mrow("s990001")])
    dest = tmp_path / "dest"
    assert T.main(["e2cause", "--manifest", str(man), "--out", str(out), "--dest", str(dest)]) == 0
    ec = json.loads((dest / "e2_causes.json").read_text())
    assert ec["scenes"]["s994202"]["e2_failed"] and "(train set, T2 captures)" in (dest / "e2_causes.md").read_text() and "validation set" not in (dest / "e2_causes.md").read_text().splitlines()[0]
    assert T.main(["e2report", "--manifest", str(man), "--out", str(out), "--e2cause", str(dest / "e2_causes.json"), "--dest", str(dest)]) == 0
    rep = json.loads((dest / "e2_report.json").read_text())
    assert rep["n_distractors"] == 1 and rep["scenes"]["s994202"]["distractors"][0]["name"] == "bottle" and "(train set, T2 captures)" in (dest / "e2_report.md").read_text()


# ------------------------------------------------------------------------------------------------------------------------ files
def test_scripts_use_only_the_train_root_and_job_prefix():
    for n in ("traincap_render.sbatch", "traincap_cpu.sbatch", "traincap_chain.sh", "traincap_ctl.sh", "traincap_deploy.sh"):
        t = (REPO / "scripts" / "bouchet" / n).read_text()
        code = "\n".join(ln for ln in t.splitlines() if not ln.lstrip().startswith("#"))
        assert "confirmcap/" not in code and "frozen/" not in code and "eval.confirmcap" not in code and "eval.valcap" not in code and "valcap/" not in code and "valrep" not in code, n
        assert "traincap" in code
    for n, pre in (("traincap_render.sbatch", "tcap_render"), ("traincap_ctl.sh", "tcap_ctl"), ("traincap_cpu.sbatch", "tcap_cpu")):
        assert f"--job-name={pre}" in (REPO / "scripts" / "bouchet" / n).read_text()
    ctl = (REPO / "scripts" / "bouchet" / "traincap_ctl.sh").read_text()
    assert "--nice=200" in ctl and "MAX_RENDER_TASKS=${MAX_RENDER_TASKS:-12}" in ctl and "THROTTLE_MAX=${THROTTLE_MAX:-12}" in ctl and "GPU_H_BUDGET=${GPU_H_BUDGET:-88}" in ctl and "JobArrayTaskLimit" in ctl
    assert "--delete-raw" not in "\n".join(ln for ln in (REPO / "scripts/bouchet/traincap_cpu.sbatch").read_text().splitlines() if "label stock" in ln and not ln.lstrip().startswith("#"))
    t = (REPO / "scripts" / "bouchet" / "traincap_render.sbatch").read_text()
    assert "s994*|s995*" in t and "$OUT/state/YIELD" in t and "$OUT/state/STOP" in t and "eval.traincap snapshot" in t


def test_nothing_in_the_new_modules_writes_pictures_except_the_overlay():
    t = (REPO / "pipeline" / "eval" / "traincap.py").read_text()
    assert "PIL" not in t and "contact_sheet" not in t and "--sheet" not in t


# ------------------------------------------------------------------------------------------------------------------------ the per-scene and per-item tables
def test_scene_and_item_tables(tmp_path):
    from tools import traincap_scene_table as TT
    live, snap, out, qa, gate, lists, ng2, fam = _fixture(tmp_path)
    _run_lists(tmp_path, snap, out, qa, gate, lists, ng2, fam)
    sel = tmp_path / "selection.json"
    sel.write_text(json.dumps({"chosen": ["s994200"]}))
    assert TT.main(["--summary", str(lists / "traincap_summary.json"), "--e2cause", str(lists / "e2_causes.json"), "--out-scenes", str(tmp_path / "s.tsv"), "--out-items", str(tmp_path / "i.tsv"), "--plan-order", str(sel), "--out-families", str(tmp_path / "f.md")]) == 0
    ft = (tmp_path / "f.md").read_text()
    assert "| fam0 | no | 2 | 50.0 % | 1 | 50.0 % | 1 | 1 |" in ft and "**4** (2 scenes)" in ft and "**2** (1 scenes)" in ft
    sc = [ln.split("\t") for ln in (tmp_path / "s.tsv").read_text().splitlines()]
    assert sc[0] == list(TT.SCENE_COLS) and [r[0] for r in sc[1:]] == ["s994200", "s995200"]
    col = {c: i for i, c in enumerate(sc[0])}
    assert sc[1][col["verdict"]] == "pass" and sc[2][col["verdict"]] == "e2_only" and sc[1][col["planned"]] == "1" and sc[2][col["planned"]] == "0" and sc[1][col["families"]] == "fam0;fam1" and sc[1][col["n_families"]] == "2"
    it = [ln.split("\t") for ln in (tmp_path / "i.tsv").read_text().splitlines()]
    assert it[0] == list(TT.ITEM_COLS) and len(it) == 1 + 4 and {r[0] for r in it[1:]} == {"s994200", "s995200"} and {r[4] for r in it[1:]} == {"fam0", "fam1"} and it[2][-1] in ("pass", "e2_only")
