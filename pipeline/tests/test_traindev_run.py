"""eval.traindev_prep / eval.traindev_table / scripts/bouchet/tfz_* (docs/TRAIN_DEV.md section 6): the frozen arms on the NON-sealed train plate scenes (development set), ON HOLD, nothing submitted.
Synthetic fixtures, the committed train / validation results, and a stub `sbatch`: no cluster, no GPU."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import traindev_prep as TP  # noqa: E402
from eval import traindev_table as TT  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CAP = REPO / "results" / "traindev" / "capture"
TFZ_ALL = REPO / "scripts" / "bouchet" / "tfz_all.sh"


# ------------------------------------------------------------------------------------------------------------------------ traindev_prep
def _gt(items=None):
    items = items if items is not None else [{"id": 1, "asset_id": "m1", "name": "kiwi", "volume_ml": 50.0, "mass_g": 40.0, "kcal": 20.0, "off_container": False},
                                             {"id": 2, "asset_id": "m2", "name": "falafel", "volume_ml": 60.0, "mass_g": 55.0, "kcal": 180.0, "off_container": False}]
    return {"items": items, "container": {"kind": "plate"}}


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


def test_ids_must_be_train_ids_and_never_a_confirm_validation_or_later_set(tmp_path):
    for bad in ("s990100", "s991405", "s992200", "s993202", "s996000", "s997005", "s998000", "s99420", "s9942000"):
        f = tmp_path / "ids.txt"
        f.write_text("s994204\n" + bad + "\n")
        with pytest.raises(SystemExit, match="REFUSED: not train scene ids"):
            TP.read_train_ids(f)
    f = tmp_path / "ok.txt"
    f.write_text("s995291\ns994204\tfoo\n")
    assert TP.read_train_ids(f) == ["s994204", "s995291"]


def test_lists_have_the_frz_all_format_with_the_train_label(tmp_path):
    out = TP.make_lists(["s994204", "s995291"], tmp_path / "stock", tmp_path / "t2", tmp_path / "lists")
    assert out["n"] == 2
    assert (tmp_path / "lists" / "T0.txt").read_text() == f"train\t{tmp_path / 'stock' / 's994204'}\ntrain\t{tmp_path / 'stock' / 's995291'}\n"
    assert (tmp_path / "lists" / "T2.txt").read_text().splitlines()[1] == f"train\t{tmp_path / 't2' / 's995291'}"


def test_meta_from_the_real_train_summary_covers_every_listed_scene_and_item():
    ids = TP.read_train_ids(CAP / "train_plates_both.txt")
    summary = json.loads((CAP / "traincap_summary.json").read_text())
    meta = TP.make_meta(ids, summary)
    assert len(ids) == 118 and len(meta["scenes"]) == 118 and len(meta["items"]) == 397
    assert all(set(v) >= {"mesh", "family", "family_fresh", "mesh_in_old_pool", "mass_suspect", "volume_source"} and v["family"] for v in meta["items"].values())
    assert {m["recipe"] for m in meta["scenes"].values()} == {"v1", "v2"} and all(m["variant"] == "iphone_v2" for m in meta["scenes"].values())
    assert sum(1 for m in meta["items"].values() if m["family_fresh"]) == 4              # the four Corn dog items


def test_meta_refuses_a_summary_of_another_set_and_a_scene_that_failed_a_gate():
    ids = ["s994204"]
    val = json.loads((REPO / "results" / "valcap" / "valcap_summary.json").read_text())
    with pytest.raises(SystemExit, match="not 'train'"):
        TP.make_meta(ids, val)
    summary = json.loads((CAP / "traincap_summary.json").read_text())
    summary["scenes"]["s994204"]["in_both_list"] = False
    with pytest.raises(SystemExit, match="not marked as passing both captures"):
        TP.make_meta(ids, summary)


def test_the_real_list_is_the_summarys_both_list_and_excludes_the_overwritten_scene():
    ids = TP.read_train_ids(CAP / "train_plates_both.txt")
    summary = json.loads((CAP / "traincap_summary.json").read_text())
    assert set(ids) == {s for s, v in summary["scenes"].items() if v["in_both_list"]}
    assert "s994350" not in ids and "s994350" in summary["failures"]


def _layout(tmp: Path, sids=("s994204", "s995291"), t2_gt=None):
    for s in sids:
        _scan(tmp / "stock" / s, TP.N_STOCK, _gt())
        _scan(tmp / "t2" / s, TP.N_T2, t2_gt or _gt())
    ids = tmp / "ids.txt"
    ids.write_text("".join(f"{s}\n" for s in sids))
    TP.make_lists(sorted(sids), tmp / "stock", tmp / "t2", tmp / "lists")
    meta = {"scenes": {s: {"recipe": "v1"} for s in sids}, "items": {f"{s}:{i}": {"family": "x"} for s in sids for i in (1, 2)}}
    return ids, meta


def test_check_passes_on_a_good_layout_and_finds_the_overwritten_stock_scan(tmp_path):
    ids, meta = _layout(tmp_path)
    res = TP.check(TP.read_train_ids(ids), tmp_path / "lists", meta)
    assert res["ok"] and res["n_scenes"] == 2 and res["n_scored_gt_items"] == 4
    summary = {"scenes": {s: {"items": [{"id": 1}, {"id": 2}, {"id": 3}]} for s in ("s994204", "s995291")}}      # the s994350 shape: the summary has an item the stock gt.json lacks
    res = TP.check(TP.read_train_ids(ids), tmp_path / "lists", meta, summary)
    assert not res["ok"] and "summary items [1, 2, 3] != gt.json items [1, 2]" in res["scenes_with_problems"]["s994204"][0]


def test_check_finds_a_different_truth_in_the_two_captures(tmp_path):
    other = _gt([{"id": 1, "asset_id": "m1", "name": "kiwi", "volume_ml": 51.0, "mass_g": 40.0, "kcal": 20.0, "off_container": False},
                 {"id": 2, "asset_id": "m2", "name": "falafel", "volume_ml": 60.0, "mass_g": 55.0, "kcal": 180.0, "off_container": False}])
    ids, meta = _layout(tmp_path, t2_gt=other)
    res = TP.check(TP.read_train_ids(ids), tmp_path / "lists", meta)
    assert not res["ok"] and any("gt check" in p for p in res["scenes_with_problems"]["s994204"])


# ------------------------------------------------------------------------------------------------------------------------ traindev_table
def test_item_table_join_adds_the_mesh_origin_and_a_missing_item_is_an_error(tmp_path):
    tab = tmp_path / "items.tsv"
    tab.write_text("scene\titem\tmesh_origin\ns994204\t1\tv1\ns994204\t2\tv2_repaired\n")
    rows = [{"scene": "s994204", "gid": "1"}, {"scene": "s994204", "gid": 2}]
    TT.join_item_fields(rows, tab)
    assert [r["mesh_origin"] for r in rows] == ["v1", "v2_repaired"]
    with pytest.raises(SystemExit, match="not in the item table"):
        TT.join_item_fields([{"scene": "s994204", "gid": "3"}], tab)


def test_the_real_train_item_table_has_every_listed_item():
    import csv
    tab = {(r["scene"], int(r["item"])): r for r in csv.DictReader(open(CAP / "item_table.tsv"), delimiter="\t")}
    summary = json.loads((CAP / "traincap_summary.json").read_text())
    ids = TP.read_train_ids(CAP / "train_plates_both.txt")
    assert all((s, int(i["id"])) in tab for s in ids for i in summary["scenes"][s]["items"])
    assert {r["mesh_origin"] for r in tab.values()} <= {"v1", "v2_extra33", "v2_repaired"}


def test_table_builder_runs_on_the_committed_validation_run_with_the_label_it_is_given():
    val, dev = REPO / "results" / "frozen" / "val", REPO / "results" / "frozen" / "dev"
    need = [val / "rows_items.csv", val / "summary.json", val / "kcal_inputs.csv", REPO / "results" / "valcap" / "scene_table.tsv", dev / "summary.json"]
    if not all(p.exists() for p in need):
        pytest.skip("results/frozen/val or dev not present")
    res, md = TT.build(val, val / "kcal_inputs.csv", val / "famm" / "famm_dev.json", 30, REPO / "results" / "valcap" / "scene_table.tsv", None, [("DEV (21)", dev)], "SETX")
    assert "SETX (95 scenes)" in md and "VAL (95 scenes)" not in md and "VAL (95)" not in md and "DEV (21)" in md and "Arms: the five automatic arms" in md
    assert res["label"] == "SETX" and res["n_scenes"] == 95 and res["n_items"] == 381 and res["kcal_inputs_vs_scorer_rows"]["ok"]
    assert set(res["shortlist_recall"]) == {"SETX (95 scenes)", "DEV (21)"} and "family" in res["splits"] and "stratum" in res["splits"]
    assert f"same {res['n_scenes']} scenes" in md                                                 # the family-M heading carries the scene count, not a hard-coded 95


# ------------------------------------------------------------------------------------------------------------------------ tfz_all.sh
def _tree(tmp: Path, done="COMPLETE 2026-12-05 01:53:31 EST (fixture)", final_ok=True) -> Path:
    s = tmp / "scratch"
    (s / "traincap" / "lists").mkdir(parents=True)
    (s / "traincap" / "ctl").mkdir(parents=True)
    (s / "nightgen2" / "gen" / "scans").mkdir(parents=True)
    (s / "traincap" / "T2" / "scans").mkdir(parents=True)
    (s / "trainfz").mkdir(parents=True)
    (s / "traincap" / "lists" / "train_plates_both.txt").write_text("s994204\n")
    (s / "traincap" / "lists" / "traincap_summary.json").write_text("{}")
    (s / "traincap" / "ctl" / "DONE").write_text(done + "\n")
    (s / "trainfz" / "sealed_files.json").write_text('{"files": {}}')
    if final_ok:
        (s / "traincap" / "lists" / "FINAL_OK").write_text("{}")
    return s


def _run(s: Path, extra_env=None, bin_dir: Path | None = None, args=()):
    env = {**os.environ, "TFZ_S": str(s), **(extra_env or {})}
    for k in ("V", "ROOT", "M_ROOT", "IDS", "SUMMARY", "STOCK_SCANS", "T2_SCANS", "LISTDIR", "META", "DRY", "KILL", "POST"):
        if k not in (extra_env or {}):
            env.pop(k, None)
    if bin_dir:
        env["PATH"] = f"{bin_dir}:{env['PATH']}"
    return subprocess.run(["bash", str(TFZ_ALL), str(REPO), *args], env=env, capture_output=True, text=True, timeout=120)


def _dry_jobs(stderr: str) -> dict[str, dict]:
    jobs = {}
    for ln in stderr.splitlines():
        if not ln.startswith("DRY sbatch"):
            continue
        name = re.search(r"--job-name=(\S+)", ln).group(1)
        dep = re.search(r"--dependency=(\w+):(\S+)", ln)
        jobs[name] = {"line": ln, "id": ln.rsplit("-> ", 1)[1], "dep_kind": dep.group(1) if dep else None, "deps": dep.group(2).split(":") if dep else [],
                      "gpu": "tfz_gpu.sbatch" in ln, "nice": re.search(r"--nice=(\d+)", ln).group(1)}
    return jobs


def test_dry_run_prints_the_whole_chain_and_changes_nothing(tmp_path):
    s = _tree(tmp_path)
    before = sorted(p.relative_to(s) for p in s.rglob("*"))
    r = _run(s, {"DRY": "1"})
    assert r.returncode == 0, r.stderr[-800:]
    assert "DRY: 16 chain jobs + done" in r.stdout and sorted(p.relative_to(s) for p in s.rglob("*")) == before
    jobs = _dry_jobs(r.stderr)
    names = ["verify", "prep", "gpu_aT0", "gpu_aT2", "mid", "gpu_bT0", "gpu_bT2", "fin", "kfb", "score", "collect", "mprep", "m", "mprice", "mscore", "mcollect", "done"]
    assert list(jobs) == [f"tfz_{n}" for n in names]
    byid = {j["id"]: n for n, j in jobs.items()}
    assert len(byid) == 17                                                    # distinct ids: the checksum of the arguments, which hold the job name
    expect = {"verify": [], "prep": ["verify"], "gpu_aT0": ["prep"], "gpu_aT2": ["prep"], "mid": ["gpu_aT0", "gpu_aT2"], "gpu_bT0": ["mid"], "gpu_bT2": ["mid"], "fin": ["gpu_bT0", "gpu_bT2"], "kfb": ["fin"],
              "score": ["kfb"], "collect": ["score"], "mprep": ["kfb"], "m": ["mprep"], "mprice": ["m"], "mscore": ["mprice"], "mcollect": ["mscore"]}
    for n, deps in expect.items():
        j = jobs[f"tfz_{n}"]
        assert [byid[d][4:] for d in j["deps"]] == deps, n
        assert j["dep_kind"] == ("afterok" if deps else None), n
    done = jobs["tfz_done"]
    assert done["dep_kind"] == "afterany" and len(done["deps"]) == 16
    assert all(j["nice"] == "1000" for j in jobs.values())
    for n, j in jobs.items():
        assert ("--partition=gpu_h200" in j["line"]) == j["gpu"], n          # the GPU stages are pinned to one partition, nothing else is on a GPU
        assert j["gpu"] or "--partition=day" in j["line"]
        assert "vfz" not in j["line"] and "valdev" not in j["line"].replace("eval.valdev_kcal", "")        # the collector module is the validation run's (generic); no other validation path


def test_dry_run_arms_roots_and_the_family_m_arguments(tmp_path):
    s = _tree(tmp_path)
    r = _run(s, {"DRY": "1"})
    jobs = _dry_jobs(r.stderr)
    main, m = f"{s}/trainfz/main", f"{s}/trainfz/m"
    assert "ARMS=GTM_T0,GTM_T2" in jobs["tfz_prep"]["line"] and "STAGES=prep run" in jobs["tfz_prep"]["line"]
    assert "ARMS=BASE,CAP" in jobs["tfz_mid"]["line"] and "STAGES=lift-a bundle run" in jobs["tfz_mid"]["line"]
    assert "ARMS=SEG,FROZEN1,NAM8,ORN_T0,ORN_T2" in jobs["tfz_fin"]["line"]
    assert "ARMS=BASE,CAP,SEG,FROZEN1,NAM8,ORN_T0,ORN_T2,GTM_T0,GTM_T2" in jobs["tfz_kfb"]["line"] and "MODE=kfb" in jobs["tfz_kfb"]["line"]
    assert f"ROOT={main}" in jobs["tfz_gpu_aT0"]["line"] and "CAPS=T0" in jobs["tfz_gpu_aT0"]["line"] and "CAPS=T2" in jobs["tfz_gpu_bT2"]["line"]
    sc = jobs["tfz_score"]["line"]
    assert "frozen_score" in sc and f"all --root {main} --out {main}/score" in sc and "--variant iphone_v2" in sc and "--seal" not in sc
    assert "eval.valdev_kcal" in jobs["tfz_collect"]["line"] and f"--root {main} --a5-root {main}" in jobs["tfz_collect"]["line"] and "--label auto" in jobs["tfz_collect"]["line"]
    mm = jobs["tfz_m"]["line"]
    assert "eval.famm_run" in mm and f"--auto-root {main} --root {m}" in mm and "--arms BASE,CAP,SEG,FROZEN1" in mm and f"ROOT={m}" in mm
    mc = jobs["tfz_mcollect"]["line"]
    assert f"--root {m} --a5-root {main}" in mc and "--label M" in mc and f"ROOT={m}" in mc
    assert f"ROOT={m}" in jobs["tfz_mprice"]["line"] and "MODE=mprice" in jobs["tfz_mprice"]["line"]
    ver = jobs["tfz_verify"]["line"]
    for part in ("frozen_config verify", "traindev_prep lists", "--sset train", "traindev_prep meta", "traindev_prep check", "frozen_config hashes", "train_plates_both.txt", "traincap_summary.json", "T2/scans", "nightgen2/gen/scans"):
        assert part in ver, part


def test_gpu_time_limits_stay_inside_the_20_gpu_hour_budget():
    t = TFZ_ALL.read_text()
    h = {k: re.search(rf"{k}=\$\{{{k}:-(\d\d):(\d\d):(\d\d)\}}", t) for k in ("GPUA_TIME", "GPUB_TIME", "KFB_TIME", "MPRICE_TIME")}
    hrs = {k: int(v.group(1)) + int(v.group(2)) / 60 for k, v in h.items()}
    assert 2 * hrs["GPUA_TIME"] + 2 * hrs["GPUB_TIME"] + hrs["KFB_TIME"] + hrs["MPRICE_TIME"] <= 20.0


@pytest.mark.parametrize("what", ["done_not_complete", "no_final_ok", "root_outside", "root_in_validation_tree", "ids_in_a_sealed_tree", "no_sealed_list", "missing_ids"])
def test_the_chain_refuses_what_it_must_refuse(tmp_path, what):
    kw, env = {}, {"DRY": "1"}
    if what == "done_not_complete":
        kw["done"] = "FINAL_CHECKS_FAILED 2026"
    if what == "no_final_ok":
        kw["final_ok"] = False
    s = _tree(tmp_path, **kw)
    if what == "root_outside":
        env["ROOT"] = str(tmp_path / "elsewhere" / "main")
    if what == "root_in_validation_tree":
        env.update(V=str(s / "valdev"), ROOT=str(s / "valdev" / "main"), M_ROOT=str(s / "valdev" / "m"))
    if what == "ids_in_a_sealed_tree":
        d = s / "frozen" / "confirm"
        d.mkdir(parents=True)
        (d / "ids.txt").write_text("s994204\n")
        env["IDS"] = str(d / "ids.txt")
    if what == "no_sealed_list":
        (s / "trainfz" / "sealed_files.json").unlink()
    if what == "missing_ids":
        (s / "traincap" / "lists" / "train_plates_both.txt").unlink()
    r = _run(s, env)
    assert r.returncode == 1 and "FATAL" in r.stderr + r.stdout and "DRY sbatch" not in r.stderr


def _stub_bin(tmp: Path, fail_at: int | None = None) -> Path:
    b = tmp / "bin"
    b.mkdir()
    (b / "sbatch").write_text(f"""#!/bin/bash
n=$(cat {tmp}/count 2>/dev/null || echo 0); n=$((n+1)); echo $n > {tmp}/count
echo "$n $*" >> {tmp}/sbatch.log
if [ "$n" = "{fail_at or 0}" ]; then echo "sbatch: error: stub failure" >&2; exit 1; fi
echo $((7000+n))
""")
    (b / "scancel").write_text(f"#!/bin/bash\necho \"$*\" >> {tmp}/scancel.log\n")
    for f in b.iterdir():
        f.chmod(0o755)
    return b


def test_a_real_submission_writes_the_job_lists_and_a_second_run_is_refused(tmp_path):
    s = _tree(tmp_path)
    seed = s / "valdev" / "main"
    seed.mkdir(parents=True)
    (seed / "kcal_cache.json").write_text('{"falafel": 5.1}')
    r = _run(s, {}, _stub_bin(tmp_path))
    assert r.returncode == 0, r.stderr[-800:]
    v = s / "trainfz"
    assert (v / "main" / "RUN_MARKER").exists() and (v / "LAST_JOB").read_text().strip() == "7017" and (v / ".submitted").exists() is False
    assert (v / "ALL_JOBS").read_text().strip() == ",".join(str(7000 + i) for i in range(1, 18))
    chain = (v / "chain_jobs.txt").read_text().splitlines()
    assert chain[0] == "verify 7001" and chain[-1] == "done 7017" and len(chain) == 17
    assert json.loads((v / "main" / "kcal_cache.json").read_text()) == {"falafel": 5.1} and len((v / "main" / "kcal_cache_seed.sha256").read_text().strip()) == 64
    assert "tfz chain submitted" in (v / "STATUS.log").read_text()
    log = (tmp_path / "sbatch.log").read_text().splitlines()
    assert len(log) == 17 and all("--export=ALL" in ln for ln in log) and "--dependency=afterany:" + ":".join(str(7000 + i) for i in range(1, 17)) in log[-1]
    r2 = _run(s, {})
    assert r2.returncode == 1 and "RUN_MARKER exists" in r2.stderr + r2.stdout and len((tmp_path / "sbatch.log").read_text().splitlines()) == 17


def test_a_failed_submission_cancels_what_was_submitted_and_frees_the_roots(tmp_path):
    s = _tree(tmp_path)
    r = _run(s, {}, _stub_bin(tmp_path, fail_at=6))
    assert r.returncode != 0 and "a submission failed" in r.stderr
    assert (tmp_path / "scancel.log").read_text().split() == [str(7000 + i) for i in range(1, 6)]
    assert not (s / "trainfz" / "main" / "RUN_MARKER").exists() and not (s / "trainfz" / ".submitted").exists() and not (s / "trainfz" / "ALL_JOBS").exists()


# ------------------------------------------------------------------------------------------------------------------------ the other new files
@pytest.mark.parametrize("name,args", [("tfz_py.sbatch", {"PYMOD": "x"}), ("tfz_cpu.sbatch", {"STAGES": "prep"}), ("tfz_gpu.sbatch", {"MODE": "a"})])
def test_job_scripts_refuse_a_root_outside_trainfz_before_doing_anything(tmp_path, name, args):
    env = {**os.environ, "CODE": str(REPO), "ROOT": str(tmp_path / "valdev" / "main"), **args}
    r = subprocess.run(["bash", str(REPO / "scripts" / "bouchet" / name)], env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 2 and "ROOT must be under" in r.stdout + r.stderr


def test_new_shell_files_parse_and_the_post_script_names_modules_that_exist():
    for f in ("scripts/bouchet/tfz_all.sh", "scripts/bouchet/tfz_deploy.sh", "scripts/bouchet/tfz_done.sh", "scripts/bouchet/tfz_fetch.sh", "scripts/traindev_post.sh",
              "scripts/bouchet/tfz_cpu.sbatch", "scripts/bouchet/tfz_gpu.sbatch", "scripts/bouchet/tfz_py.sbatch"):
        assert subprocess.run(["bash", "-n", str(REPO / f)], capture_output=True).returncode == 0, f
    post = (REPO / "scripts" / "traindev_post.sh").read_text()
    for mod in re.findall(r"python3 -m (eval\.\w+)", post):
        assert (REPO / "pipeline" / (mod.replace(".", "/") + ".py")).exists(), mod
    assert (REPO / "pipeline" / "tools" / "audit_recompute.py").exists() and "results/frozen/train" in post


def test_the_done_script_reports_all_completed_or_not(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "sacct").write_text("#!/bin/bash\nprintf '1|tfz_verify|day|COMPLETED|0:0|00:01:00|60|cpu=2\\n2|tfz_prep|day|%s|0:0|00:02:00|120|cpu=4\\n' \"$STUB_STATE\"\n")
    (bin_dir / "sacct").chmod(0o755)
    for state, want in (("COMPLETED", "RESULT=ALL_COMPLETED jobs_not_completed=0"), ("FAILED", "RESULT=NOT_ALL_COMPLETED jobs_not_completed=1")):
        v = tmp_path / state
        v.mkdir()
        subprocess.run(["bash", str(REPO / "scripts" / "bouchet" / "tfz_done.sh"), str(v), "1,2"], env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "STUB_STATE": state}, check=True)
        assert want in (v / "DONE").read_text().splitlines()[0] and len((v / "DONE").read_text().splitlines()) == 3
