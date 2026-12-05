"""eval.mfa_prep and the scripts/bouchet/mfa_* chain (track MAIN/mf3d-arms; docs/MF3D_SINGLE.md 0.8): lists, META and dry checks of the DEV scenes of the EASY single-food set; the dependency plan of
mfa_all.sh (DRY mode and with a fake sbatch).  Synthetic fixtures plus the committed split / object tables; no cluster data."""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import mfa_prep as MP  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
BOUCHET = REPO / "scripts" / "bouchet"
SPLIT = REPO / "results" / "voldial" / "easy_split_v2.tsv"
OBJECTS = REPO / "results" / "mf3d" / "easy_objects.tsv"


# ------------------------------------------------------------------------------------------------------------------------ synthetic layout
def _gt(asset: str, name: str = "apple", volume: float = 100.0) -> dict:
    return {"items": [{"id": 1, "name": name, "asset_id": asset, "category": name.title(), "volume_ml": volume, "mass_g": 90.0, "kcal": 50.0, "off_container": False}], "container": {"kind": "plate"}}


def _scan(d: Path, n: int, gt: dict) -> None:
    for sub in ("rgb", "depth", "conf", "smooth_depth"):
        (d / sub).mkdir(parents=True)
        for k in range(n):
            (d / sub / f"{k:06d}.x").write_bytes(b"0")
    (d / "frames.jsonl").write_text("".join(json.dumps({"index": k}) + "\n" for k in range(n)))
    (d / "meta.json").write_text("{}")
    (d / "gt.json").write_text(json.dumps(gt))
    (d / "gt" / "masks").mkdir(parents=True)
    (d / "gt" / "points.npz").write_bytes(b"0")
    for k in range(n):
        (d / "gt" / "masks" / f"{k:06d}.png").write_bytes(b"0")
    (d / "gt" / "masks" / "instances.json").write_text("{}")


SPLIT_ROWS = [  # category, object, scene, split
    ("apple", "obj_apple_1", "s998000", "DEV"), ("apple", "obj_apple_2", "s998001", "DEV"), ("kiwi", "obj_kiwi_1", "s998002", "DEV"),
    ("egg", "obj_egg_1", "s998003", "TEST"), ("bagel", "obj_bagel_1", "s998004", "TEST"),
]


def _split_file(tmp: Path, rows=SPLIT_ROWS) -> Path:
    p = tmp / "split.tsv"
    p.write_text("category\tobject\tscene_id\tsplit\n" + "".join("\t".join(r) + "\n" for r in rows))
    return p


def _objects_file(tmp: Path, rows=SPLIT_ROWS, open_scene: str = "s998002") -> Path:
    cols = ["sid", "object", "category", "source", "mass_suspect", "volume_source", "in_dev21", "in_val95", "in_train150_plan", "in_sealed285"]
    lines = ["\t".join(cols)]
    for c, o, s, _ in rows:
        op = s == open_scene
        lines.append("\t".join([s, o, c, "polyhaven" if op else "metafood3d", "" if op else ("1" if s == "s998001" else "0"), "mesh_filled" if op else "mesh_weld", "" if op else "1", "" if op else "0", "" if op else "0", "" if op else "0"]))
    p = tmp / "objects.tsv"
    p.write_text("\n".join(lines) + "\n")
    return p


def _layout(tmp: Path, rows=SPLIT_ROWS, with_test_scans: bool = False, state: bool = True):
    """Scans of the DEV scenes (and, only on request, of a TEST scene: the list builder must never look at it), lists/all with ALL scenes, done markers."""
    root = tmp / "mf3d"
    for c, o, s, sp in rows:
        if sp == "DEV" or with_test_scans:
            _scan(root / "gen" / "scans" / s, MP.VP.N_STOCK, _gt(o, c))
            _scan(root / "T2" / "scans" / s, MP.VP.N_T2, _gt(o, c))
    (tmp / "all").mkdir()
    (tmp / "all" / "T0.txt").write_text("".join(f"{s}\t{root}/gen/scans/{s}\n" for _, _, s, _ in rows))
    (tmp / "all" / "T2.txt").write_text("".join(f"{s}\t{root}/T2/scans/{s}\n" for _, _, s, _ in rows))
    done = root / "state" / "done"
    done.mkdir(parents=True)
    if state:
        for _, _, s, _ in rows:
            (done / f"{s}.json").write_text(json.dumps({"sid": s, "recipe_flags": {"stock": ["rot", "traj"], "T2": ["rot", "traj"], "T6": ["rot", "traj"]},
                                                        "stages": {k: {"ok": True} for k in ("gen", "T2", "T6", "qa", "variants")}}))
    return root, _split_file(tmp, rows), _objects_file(tmp, rows)


def _prep(tmp: Path):
    root, split, obj = _layout(tmp)
    rows, objects = MP.read_split(split), MP.read_objects(obj)
    h = MP.make_lists(tmp / "all" / "T0.txt", tmp / "all" / "T2.txt", rows, root, tmp / "V" / "lists")
    meta = MP.make_meta(rows, objects)
    return root, rows, objects, meta, h


# ------------------------------------------------------------------------------------------------------------------------ the committed tables
def test_the_real_split_has_51_dev_scenes_in_22_categories_and_28_test_scenes_in_11():
    rows = MP.read_split(SPLIT)
    dev = MP.dev_rows(rows)
    assert len(rows) == 79 and len(dev) == 51
    assert len({r["category"] for r in dev}) == 22
    test = [r for r in rows if r["split"] == "TEST"]
    assert len(test) == 28 and len({r["category"] for r in test}) == 11
    assert not ({r["category"] for r in dev} & {r["category"] for r in test})


def test_the_real_meta_is_complete_and_open_licence_objects_are_mass_suspect():
    rows, objects = MP.read_split(SPLIT), MP.read_objects(OBJECTS)
    meta = MP.make_meta(rows, objects)
    dev = MP.dev_rows(rows)
    assert sorted(meta["scenes"]) == [r["scene_id"] for r in dev] and len(meta["items"]) == 51
    assert all(k.endswith(":1") for k in meta["items"])
    open_ids = [r["scene_id"] for r in dev if objects[r["scene_id"]]["source"] != "metafood3d"]
    assert len(open_ids) == 5
    assert all(meta["items"][f"{s}:1"]["mass_suspect"] is True and meta["scenes"][s]["any_mass_suspect"] for s in open_ids)
    n_suspect = sum(1 for r in dev if objects[r["scene_id"]]["source"] == "metafood3d" and objects[r["scene_id"]]["mass_suspect"] == "1")
    assert sum(1 for v in meta["items"].values() if v["mass_suspect"]) == n_suspect + 5
    assert all(meta["scenes"][s]["recipe"] == "v2:rot,traj" and meta["scenes"][s]["variant"] == "iphone_v2" for s in meta["scenes"])
    assert all(v["family"] == v["category"] for v in meta["items"].values())
    assert all(meta["scenes"][s]["volume_source"] == meta["items"][f"{s}:1"]["volume_source"] for s in meta["scenes"])      # the scene-level source is the item's own (`mesh_filled` kept)
    assert sum(1 for v in meta["items"].values() if v["mesh_in_old_pool"]) == sum(1 for r in dev if any(objects[r["scene_id"]].get(c) == "1" for c in MP.USED_COLS))
    # no TEST scene, category or object anywhere in the metadata
    test_ids = {r["scene_id"] for r in rows if r["split"] == "TEST"}
    assert not (set(meta["scenes"]) & test_ids) and not {k.split(":")[0] for k in meta["items"]} & test_ids


def test_sealed_files_equals_the_files_of_the_seal(tmp_path):
    n = MP.sealed_files(REPO / "results" / "confirm" / "sealed" / "SEAL.json", tmp_path / "sealed_files.json")
    seal = json.loads((REPO / "results" / "confirm" / "sealed" / "SEAL.json").read_text())["files"]
    got = json.loads((tmp_path / "sealed_files.json").read_text())
    assert n == len(seal) == 810 and got == {"files": seal}


# ------------------------------------------------------------------------------------------------------------------------ split file guards
@pytest.mark.parametrize("mutate,msg", [
    (lambda r: r[:-1] + [(r[-1][0], r[-1][1], "s998004", "VAL")], "split must be DEV or TEST"),
    (lambda r: r[:-1] + [(r[-1][0], r[-1][1], "s992200", "TEST")], "not a scene of the EASY block"),
    (lambda r: r[:-1] + [(r[-1][0], r[-1][1], "s996500", "TEST")], "not a scene of the EASY block"),
    (lambda r: r[:-1] + [(r[-1][0], r[-1][1], "s998000", "TEST")], "duplicate scene_id"),
    (lambda r: r[:-1] + [(r[-1][0], "obj_apple_1", "s998004", "TEST")], "duplicate object"),
    (lambda r: r[:-1] + [("apple", "obj_x", "s998004", "TEST")], "both sides of the split"),
])
def test_read_split_refuses_a_bad_file(tmp_path, mutate, msg):
    with pytest.raises(SystemExit, match=msg):
        MP.read_split(_split_file(tmp_path, mutate(list(SPLIT_ROWS))))


def test_read_split_refuses_the_wrong_columns(tmp_path):
    p = tmp_path / "s.tsv"
    p.write_text("category\tobject\tscene\tsplit\napple\to\ts998000\tDEV\n")
    with pytest.raises(SystemExit, match="columns must be"):
        MP.read_split(p)


# ------------------------------------------------------------------------------------------------------------------------ lists
def test_lists_hold_the_dev_scenes_only_in_the_chain_format_and_skip_test_lines_unseen(tmp_path):
    root, rows, objects, meta, h = _prep(tmp_path)
    t0 = (tmp_path / "V" / "lists" / "T0.txt").read_text().splitlines()
    t2 = (tmp_path / "V" / "lists" / "T2.txt").read_text().splitlines()
    assert t0 == [f"easy\t{root}/gen/scans/{s}" for s in ("s998000", "s998001", "s998002")]
    assert t2 == [f"easy\t{root}/T2/scans/{s}" for s in ("s998000", "s998001", "s998002")]
    assert h["n"] == 3 and h["T0"]["n_lines_other_scenes_skipped"] == 2 and h["T2"]["n_lines_other_scenes_skipped"] == 2
    assert "s998003" not in json.dumps(h) and "s998004" not in json.dumps(h)                       # a skipped scene is only counted, never named
    for s in ("s998003", "s998004"):                                                              # the TEST scenes have no scan in this layout: the builder never needed one
        assert not (root / "gen" / "scans" / s).exists()
    assert list(FS_read_list(tmp_path / "V" / "lists" / "T0.txt")) == ["s998000", "s998001", "s998002"]    # the scorer reads them


def FS_read_list(p):
    from eval import frozen_score as FS
    return FS.read_list(p)


def test_lists_refuse_a_stale_list_and_a_different_layout(tmp_path):
    root, split, obj = _layout(tmp_path)
    rows = MP.read_split(split)
    (tmp_path / "all" / "T0.txt").write_text((tmp_path / "all" / "T0.txt").read_text().replace("s998001", "s998999"))
    with pytest.raises(SystemExit, match="lacks DEV scenes"):
        MP.make_lists(tmp_path / "all" / "T0.txt", tmp_path / "all" / "T2.txt", rows, root, tmp_path / "L")
    root2, split2, obj2 = _layout(tmp_path / "b") if (tmp_path / "b").mkdir() is None else (None, None, None)
    rows2 = MP.read_split(split2)
    with pytest.raises(SystemExit, match="is not"):
        MP.make_lists(tmp_path / "b" / "all" / "T0.txt", tmp_path / "b" / "all" / "T2.txt", rows2, tmp_path / "elsewhere", tmp_path / "L2")


# ------------------------------------------------------------------------------------------------------------------------ dry checks
def _check(tmp_path, root, rows, objects, meta, **kw):
    return MP.check(rows, objects, tmp_path / "V" / "lists", meta, root, root / "state" / "done", expect_scenes=3, expect_categories=2, **kw)


def test_check_passes_on_a_good_layout_and_reports_the_counts(tmp_path):
    root, rows, objects, meta, _ = _prep(tmp_path)
    r = _check(tmp_path, root, rows, objects, meta)
    assert r["ok"], r["problems"]
    assert (r["n_scenes"], r["n_categories"], r["n_scored_gt_items"], r["n_scenes_both_captures"], r["n_done_markers"]) == (3, 2, 3, 3, 3)
    assert r["test_scenes_in_lists"] == [] and r["test_categories_in_lists"] == [] and r["n_test_scenes_excluded"] == 2 and r["set_name"] == "easy"
    assert r["n_open_licence_items"] == 1 and r["n_mass_suspect_items"] == 2 and r["true_names_by_category"] == {"apple": ["apple"], "kiwi": ["kiwi"]}
    assert "s998003" not in json.dumps(r) and "s998004" not in json.dumps(r)


def test_check_fails_when_a_test_scene_or_a_sealed_block_scene_is_in_a_list(tmp_path):
    root, rows, objects, meta, _ = _prep(tmp_path)
    for s in ("s998003", "s996001"):
        for t, sub in (("T0", "gen"), ("T2", "T2")):
            p = tmp_path / "V" / "lists" / f"{t}.txt"
            orig = p.read_text()
            p.write_text(orig + f"easy\t{root}/{sub}/scans/{s}\n")
        r = _check(tmp_path, root, rows, objects, meta)
        assert not r["ok"] and r["problems"]
        if s == "s998003":
            assert r["test_scenes_in_lists"] == ["s998003"] and r["test_categories_in_lists"] == []
        else:
            assert r["sealed_block_scene" + "s_in_lists"] == ["s996001"]
        for t in ("T0", "T2"):
            p = tmp_path / "V" / "lists" / f"{t}.txt"
            p.write_text("".join(ln + "\n" for ln in p.read_text().splitlines() if not ln.endswith(s)))
    assert _check(tmp_path, root, rows, objects, meta)["ok"]


def test_check_finds_a_missing_capture_a_wrong_object_a_missing_marker_and_wrong_flags(tmp_path):
    root, rows, objects, meta, _ = _prep(tmp_path)
    shutil.rmtree(root / "T2" / "scans" / "s998001" / "depth")                                    # a capture without its depth frames
    gt = json.loads((root / "gen" / "scans" / "s998002" / "gt.json").read_text())
    gt["items"][0]["asset_id"] = "someone_else"
    for sub in ("gen", "T2"):
        (root / sub / "scans" / "s998002" / "gt.json").write_text(json.dumps(gt))
    (root / "state" / "done" / "s998000.json").unlink()
    m = json.loads((root / "state" / "done" / "s998001.json").read_text())
    m["recipe_flags"]["T6"] = ["rot"]
    (root / "state" / "done" / "s998001.json").write_text(json.dumps(m))
    r = _check(tmp_path, root, rows, objects, meta)
    assert not r["ok"] and "s998001" in r["scenes_with_problems"] and r["n_scenes_both_captures"] == 2
    assert any("s998002" in p and "someone_else" in p for p in r["gt_problems"])
    assert r["done_markers_missing"] == ["s998000"] and r["recipe_flags_not_rot_traj"] == ["s998001"]


def test_check_finds_metadata_problems(tmp_path):
    root, rows, objects, meta, _ = _prep(tmp_path)
    bad = json.loads(json.dumps(meta))
    bad["items"]["s998002:1"]["mass_suspect"] = False                                             # an open-licence object that is not mass_suspect
    bad["items"]["s998000:1"]["mesh"] = "other"
    bad["scenes"]["s998003"] = {}                                                                 # a TEST scene in META
    r = _check(tmp_path, root, rows, objects, bad)
    assert not r["ok"] and len(r["meta_problems"]) >= 3


def test_check_counts_must_match_the_expected_numbers(tmp_path):
    root, rows, objects, meta, _ = _prep(tmp_path)
    r = MP.check(rows, objects, tmp_path / "V" / "lists", meta, root, root / "state" / "done")       # expects 51 scenes in 22 categories
    assert not r["ok"] and any("expected 51" in p for p in r["problems"]) and any("expected 22" in p for p in r["problems"])


def test_cli_all_writes_lists_ids_meta_and_the_check(tmp_path):
    root, split, obj = _layout(tmp_path)
    V = tmp_path / "V"
    argv = ["all", "--split", str(split), "--objects", str(obj), "--all-t0", str(tmp_path / "all" / "T0.txt"), "--all-t2", str(tmp_path / "all" / "T2.txt"), "--scan-root", str(root),
            "--state-dir", str(root / "state" / "done"), "--out-dir", str(V), "--expect-scenes", "3", "--expect-categories", "2"]
    with pytest.raises(SystemExit) as e:
        MP.main(argv)
    assert e.value.code == 0
    assert (V / "dev_sids.txt").read_text().split() == ["s998000", "s998001", "s998002"]
    chk = json.loads((V / "lists_check.json").read_text())
    assert chk["ok"] and set(chk["inputs_sha256"]) == {"split", "objects", "T0", "T2", "META"}
    assert sorted(json.loads((V / "meta" / "META.json").read_text())["scenes"]) == ["s998000", "s998001", "s998002"]
    (root / "state" / "done" / "s998001.json").unlink()
    with pytest.raises(SystemExit) as e:
        MP.main(argv)
    assert e.value.code == 1


# ------------------------------------------------------------------------------------------------------------------------ the shell chain
SCRIPTS = ["mfa_all.sh", "mfa_deploy.sh", "mfa_fetch.sh", "mfa_done.sh", "mfa_cpu.sbatch", "mfa_gpu.sbatch", "mfa_py.sbatch", "mfa_prep.sbatch"]


@pytest.mark.parametrize("name", SCRIPTS)
def test_scripts_parse(name):
    assert subprocess.run(["bash", "-n", str(BOUCHET / name)], capture_output=True).returncode == 0


def test_gpu_stage_commands_are_the_validation_chains_and_no_family_m_or_oracle_switch():
    def stage_lines(p):
        return [ln.strip() for ln in (BOUCHET / p).read_text().splitlines() if "python -u -m eval." in ln and "famm_run" not in ln]
    assert stage_lines("mfa_gpu.sbatch") == stage_lines("vfz_gpu.sbatch") and len(stage_lines("mfa_gpu.sbatch")) == 6
    text = (BOUCHET / "mfa_gpu.sbatch").read_text()
    code = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#") or ln.startswith("#SBATCH"))       # the header comments may name what was dropped
    assert "famm" not in code and "mprice" not in code
    assert "#SBATCH --partition=gpu_h200" in text and "NOORACLE must not be set" in text


def test_the_cpu_and_py_scripts_run_the_frozen_modules_unchanged_and_refuse_foreign_roots():
    cpu = (BOUCHET / "mfa_cpu.sbatch").read_text()
    assert "python -u -m eval.frozen_run $ST --root $ROOT --caps $CAPS" in cpu and "CAPS=${CAPS:-T0,T2}" in cpu
    for name in ("mfa_cpu.sbatch", "mfa_py.sbatch", "mfa_gpu.sbatch"):
        r = subprocess.run(["bash", str(BOUCHET / name)], env={**os.environ, "CODE": "/tmp/x", "ROOT": "/tmp/not_the_arms_tree", "STAGES": "run", "PYMOD": "x", "MODE": "a"}, capture_output=True, text=True)
        assert r.returncode == 2 and "ROOT must be under" in r.stdout


def _fake_cluster(tmp: Path, n_dev: int = 3, sealed_scene: str | None = None, check_ok: bool = True):
    """A fake scratch / project tree with everything mfa_all.sh tests, plus fake sbatch / scancel / jq on PATH."""
    S, P = tmp / "S", tmp / "P"
    V = S / "mf3d" / "arms"
    (V / "lists").mkdir(parents=True)
    (V / "meta").mkdir()
    sids = [f"s99800{i}" for i in range(n_dev)] + ([sealed_scene] if sealed_scene else [])
    (V / "lists" / "T0.txt").write_text("".join(f"easy\t{S}/mf3d/gen/scans/{s}\n" for s in sids))
    (V / "lists" / "T2.txt").write_text("".join(f"easy\t{S}/mf3d/T2/scans/{s}\n" for s in sids))
    (V / "dev_sids.txt").write_text("".join(f"{s}\n" for s in sids))
    (V / "meta" / "META.json").write_text("{}")
    (V / "sealed_files.json").write_text('{"files": {}}')
    (V / "lists_check.json").write_text(json.dumps({"ok": check_ok}))
    (V / "verify.txt").write_text("seal verified (810 files)\n")
    for f in (S / "name3d" / "models" / "siglip2_so400m", S / "name3d" / "models" / "minicpmv46", P / "envs" / "thesis", P / "envs" / "vlm"):
        f.mkdir(parents=True)
    (S / "name3d" / "b0").mkdir(parents=True)
    (S / "name3d" / "b0" / "vocab.json").write_text("{}")
    code = tmp / "code"
    code.mkdir()
    bindir = tmp / "bin"
    bindir.mkdir()
    log = tmp / "sbatch.log"
    (bindir / "sbatch").write_text(f'#!/bin/bash\nn=$(cat {tmp}/counter 2>/dev/null || echo 1000); n=$((n+1)); echo $n > {tmp}/counter\n'
                                   f'echo "$n $*" >> {log}\nenv | grep -E "^(STAGES|ARMS|CAPS|MODE|ROOT|PYMOD)=" | tr "\\n" " " >> {log}; echo >> {log}\n'
                                   f'if [ "${{FAKE_SBATCH_FAIL_AT:-0}}" = "$n" ]; then exit 1; fi\necho $n\n')
    (bindir / "scancel").write_text(f'#!/bin/bash\necho "$*" >> {tmp}/scancel.log\n')
    (bindir / "jq").write_text('#!/usr/bin/env python3\nimport json, sys\nsys.exit(0 if json.load(open(sys.argv[-1])).get("ok") is True else 1)\n')
    for f in bindir.iterdir():
        f.chmod(f.stat().st_mode | stat.S_IXUSR)
    env = {**os.environ, "MFA_S": str(S), "MFA_P": str(P), "PATH": f"{bindir}:{os.environ['PATH']}"}
    return S, V, code, env, log


def _run_all(code: Path, env: dict, **extra):
    return subprocess.run(["bash", str(BOUCHET / "mfa_all.sh"), str(code)], env={**env, **extra}, capture_output=True, text=True)


def test_dry_mode_prints_the_dependency_plan_and_changes_nothing(tmp_path):
    S, V, code, env, log = _fake_cluster(tmp_path)
    r = _run_all(code, env, DRY="1")
    assert r.returncode == 0, r.stdout + r.stderr
    lines = [ln for ln in r.stderr.splitlines() if ln.startswith("DRY sbatch")]
    assert len(lines) == 12 and "DRY: 11 chain jobs + done" in r.stdout and not log.exists()
    assert not (V / "main").exists() and not (V / "chain_jobs.txt").exists()                      # DRY writes no RUN_MARKER, no root, no job list
    names = [re.search(r"--job-name=(\S+)", ln).group(1) for ln in lines]
    assert names == ["mfa_verify", "mfa_prep", "mfa_gpu_aT0", "mfa_gpu_aT2", "mfa_mid", "mfa_gpu_bT0", "mfa_gpu_bT2", "mfa_fin", "mfa_kfb", "mfa_score", "mfa_collect", "mfa_done"]
    for ln, nm in zip(lines, names):
        if nm == "mfa_verify":
            assert "--dependency" not in ln
        elif nm == "mfa_done":
            assert re.search(r"--dependency=afterany:(DRY\d+:){10}DRY\d+ ", ln)                   # after ALL eleven chain jobs, whatever their state
        else:
            assert re.search(r"--dependency=afterok:DRY\d+", ln) and "afterany" not in ln, ln
        if "_gpu_" in nm or nm == "mfa_kfb":                                                       # every GPU stage: ONE type and nice 1000
            assert "--partition=gpu_h200" in ln and "--nice=1000" in ln and "--time=" in ln, ln
        else:
            assert "--partition=day" in ln and "gpu" not in ln.replace("mfa_gpu", "")
    dep = {nm: re.findall(r"DRY\d+", re.search(r"--dependency=\S+", ln).group(0)) for ln, nm in zip(lines, names) if "--dependency" in ln}
    assert len(dep["mfa_fin"]) == 2 and len(dep["mfa_mid"]) == 2 and len(dep["mfa_gpu_aT0"]) == 1
    assert "STAGES=prep run ARMS=GTM_T0,GTM_T2" in lines[1] and "CAPS=T0 MODE=a" in lines[2] and "CAPS=T2 MODE=a" in lines[3]
    assert "STAGES=lift-a bundle run ARMS=BASE,CAP" in lines[4] and "CAPS=T0 MODE=b" in lines[5] and "CAPS=T2 MODE=b" in lines[6]
    assert "STAGES=run ARMS=SEG,FROZEN1,NAM8,ORN_T0,ORN_T2" in lines[7] and "ARMS=BASE,CAP,SEG,FROZEN1,NAM8,ORN_T0,ORN_T2,GTM_T0,GTM_T2 CAPS= MODE=kfb" in lines[8]
    score = lines[9]
    assert "PYMOD=eval.frozen_score" in score and "PYARGS={all --root " in score and "--seal" not in score and "--variant iphone_v2" in score and "--meta " in score      # development mode: no --seal
    assert "PYMOD=eval.valdev_kcal" in lines[10] and "--label auto" in lines[10] and "famm" not in r.stderr and "mprice" not in r.stderr


@pytest.mark.parametrize("what", ["marker", "sealed_scene", "check_not_ok", "verify", "lists_differ", "set_name"])
def test_all_refuses_before_submitting_anything(tmp_path, what):
    S, V, code, env, log = _fake_cluster(tmp_path, sealed_scene="s996001" if what == "sealed_scene" else None, check_ok=(what != "check_not_ok"))
    if what == "marker":
        (V / "main").mkdir()
        (V / "main" / "RUN_MARKER").write_text("x")
    if what == "verify":
        (V / "verify.txt").write_text("3 mismatches\n")
    if what == "lists_differ":
        (V / "lists" / "T2.txt").write_text("".join(f"easy\t{S}/mf3d/T2/scans/{s}\n" for s in ("s998000", "s998002", "s998001")))
    if what == "set_name":
        (V / "lists" / "T2.txt").write_text((V / "lists" / "T2.txt").read_text().replace("easy", "val"))
    r = _run_all(code, env)
    assert r.returncode != 0 and "FATAL" in r.stdout and not log.exists()


def test_a_real_submission_records_the_chain_and_a_failed_submission_cancels_everything(tmp_path):
    S, V, code, env, log = _fake_cluster(tmp_path)
    r = _run_all(code, env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (V / "main" / "RUN_MARKER").is_file() and (V / "main" / "lists" / "T0.txt").read_text() == (V / "lists" / "T0.txt").read_text()
    jobs = (V / "chain_jobs.txt").read_text().split("\n")
    assert [j.split()[0] for j in jobs if j] == ["verify", "prep", "gpu_aT0", "gpu_aT2", "mid", "gpu_bT0", "gpu_bT2", "fin", "kfb", "score", "collect", "done"]
    assert (V / "LAST_JOB").read_text().strip() == jobs[-2].split()[1] and len((V / "ALL_JOBS").read_text().strip().split(",")) == 12
    assert not (V / ".submitted").exists() and "mfa chain submitted" in (V / "STATUS.log").read_text()
    # a second run on the same root is refused (one run per root)
    assert _run_all(code, env).returncode != 0
    # a submission that fails in the middle: everything submitted so far is cancelled and the RUN_MARKER is removed
    shutil.rmtree(V / "main")
    (tmp_path / "counter").write_text("2000")
    r = _run_all(code, env, FAKE_SBATCH_FAIL_AT="2005")
    assert r.returncode != 0 and "a submission failed" in r.stderr
    assert not (V / "main" / "RUN_MARKER").exists() and not (V / ".submitted").exists()
    assert sorted((tmp_path / "scancel.log").read_text().split()) == ["2001", "2002", "2003", "2004"]


def test_done_marker_script_writes_failed_only_when_a_job_did_not_complete(tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "sbatch").write_text("#!/bin/bash\n")
    (bindir / "sacct").write_text('#!/bin/bash\nif [ "$FAKE_BAD" = 1 ]; then echo "11|mfa_fin|day|FAILED|1:0|00:01:00|60|cpu=4"; fi\necho "12|mfa_score|day|COMPLETED|0:0|00:01:00|60|cpu=4"\n')
    (bindir / "sacct").chmod(0o755)
    env = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}"}
    V = tmp_path / "V1"
    V.mkdir()
    assert subprocess.run(["bash", str(BOUCHET / "mfa_done.sh"), str(V), "11,12"], env={**env, "FAKE_BAD": "0"}).returncode == 0
    assert "RESULT=ALL_COMPLETED jobs_not_completed=0" in (V / "DONE").read_text().splitlines()[0] and not (V / "FAILED").exists()
    V2 = tmp_path / "V2"
    V2.mkdir()
    assert subprocess.run(["bash", str(BOUCHET / "mfa_done.sh"), str(V2), "11,12"], env={**env, "FAKE_BAD": "1"}).returncode == 0
    assert "RESULT=NOT_ALL_COMPLETED jobs_not_completed=1" in (V2 / "DONE").read_text().splitlines()[0] and (V2 / "FAILED").is_file()
