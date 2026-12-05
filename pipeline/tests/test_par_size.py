"""Tests of the size supplement of the posereal study (docs/POSE_REALISTIC.md amendment A6): the pinned lists, the link farm and gate G1 over both sets with the 5 % rule (the recipe leg of G1 included), the run
lists, the seeded C0 subset, the array index -> scenes mapping, the per-task driver (variants, the unchanged runner, sidecar, skip / retry, refusal of an unlisted scene), the shell text of par_sz.sbatch under a
fake python (exit codes, G6 STOP, budget stop, empty chunk), and the chain `par_sz_chain.sh` (dry run and real path against a fake ssh that must not be called in a dry run).

Run from the repo root:   PYTHONPATH=<repo>:<repo>/pipeline python -m pytest pipeline/tests/test_par_size.py -q -p no:cacheprovider
"""
import contextlib
import dataclasses
import json
import os
import stat
import subprocess
from pathlib import Path

import numpy as np
import pytest

lidar = pytest.importorskip("synth.lidar")
PoseNoiseParams, perturb_poses = lidar.PoseNoiseParams, lidar.perturb_poses

from eval import par_posereal as PP                                    # noqa: E402
from eval import par_size as SZ                                        # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts" / "bouchet"
PY = "/home/nate/venvs/foodseg-cls/bin/python"
A = np.array([[1.0, 0, 0, 0.12], [0, 0, 1.0, -0.21], [0, -1.0, 0, 0.33], [0, 0, 0, 1.0]])
V2 = {"name": "v2", "flags": ["clutter", "conf", "fx", "meta", "rot", "traj"]}


# ------------------------------------------------------------------------------------------------------------- a synthetic world: scans, specs, the pinned lists, the DEV list
def _true_poses(n, radius=0.35, phase=0.0):
    out = []
    for i in range(n):
        az = 2 * np.pi * i / n + phase
        el = np.radians(42 + 24 * np.sin(3 * az))
        c = radius * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        z = c / np.linalg.norm(c)
        x = np.cross([0, 0, 1.0], z)
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        T = np.eye(4)
        T[:3, :3] = np.stack([x, y, z], 1)
        T[:3, 3] = c
        out.append(T)
    return out


def _frame_row(i, T):
    return {"index": i, "timestamp": 1.5 * i, "trackingState": "normal", "intrinsics": [[1440.0, 0, 960.5], [0, 1440.0, 720.5], [0, 0, 1]], "transform": T.tolist(), "imageWidth": 1920, "imageHeight": 1440,
            "depthWidth": 256, "depthHeight": 192, "exposureDuration": 0.01, "exposureOffset": 0.0}


def make_scene(scans_root, specs_root, sid, n=24, seed=7, recipe=None, gt_recipe="same", phase=0.0):
    """<scans_root>/<sid> (gt.json, frames.jsonl, per-frame files) and <specs_root>/<sid>/spec.json; the exported poses are what synth.finalize writes.  recipe: the spec's `recipe` (None: none);
    gt_recipe: "same" (gt.json carries it too, as finalize writes it), None (it does not)."""
    pn = PoseNoiseParams(trans_step_m=0.0016, rot_step_deg=0.62, momentum=0.55, jump_p=0.05, jump_m=(0.005, 0.01))
    true = _true_poses(n, phase=phase)
    sd, spd = Path(scans_root) / sid, Path(specs_root) / sid
    spd.mkdir(parents=True)
    sd.mkdir(parents=True)
    spec = {"scene_id": sid, "camera": {"c2w": [t.tolist() for t in true], "timestamps": [1.7 * i for i in range(n)]}, "world_to_arkit": A.tolist()}
    if recipe:
        spec["recipe"] = recipe
    (spd / "spec.json").write_text(json.dumps(spec))
    exp = [A @ T for T in perturb_poses(true, np.random.default_rng([seed, int(sid.lstrip("s")), 7]), pn)]
    d = dataclasses.asdict(pn)
    d["jump_m"] = list(d["jump_m"])
    gt = {"scene_id": sid, "world_to_arkit": A.tolist(), "pose_noise": d, "provenance": {"seed": seed}, "table_plane_arkit": {"normal": [0.0, 1.0, 0.0], "point": (A @ np.array([0, 0, 0, 1.0]))[:3].tolist()}}
    if gt_recipe == "same":
        if recipe:
            gt["recipe"] = recipe
    elif gt_recipe:
        gt["recipe"] = gt_recipe
    (sd / "gt.json").write_text(json.dumps(gt))
    (sd / "frames.jsonl").write_text("".join(json.dumps(_frame_row(i, exp[i])) + "\n" for i in range(n)))
    for sub, ext in PP.FRAME_SUBS:
        (sd / sub).mkdir(parents=True, exist_ok=True)
        for i in range(n):
            (sd / sub / f"{i:06d}.{ext}").write_bytes(b"x")
    (sd / "gt" / "points.npz").write_bytes(b"x")
    (sd / "gt" / "masks" / "instances.json").write_text("{}")
    (sd / "meta.json").write_text(json.dumps({"savedFrames": n}))
    return sd


LAYOUT = {"S285": ("confirm", "frozen/confirm/sealed/lists/main", "nightgen2/gen", "confirmcap/T2"), "V95": ("val", "valdev/lists", "nightgen2/gen", "valcap/T2")}


def make_world(tmp, ids_by_set=None, v2=(), gt_only_recipe=(), d21=("s901000", "s901002")):
    """A fake $S / $P: the stock and T2 scans and specs of every scene of both sets at the roots the pins name, the four list files, `lowring/lists/plates21.txt` and the DEV-40 list.  Returns (S, P, pins).
    v2: (set, scene) pairs whose spec and gt.json carry a recipe with rot / traj; gt_only_recipe: pairs whose gt.json carries it but the spec does not."""
    ids_by_set = ids_by_set or {"S285": ["s990000", "s990002", "s990005", "s991000"], "V95": ["s992200", "s992201", "s993200"]}
    S, P = Path(tmp) / "S", Path(tmp) / "P"
    pins = {}
    for name, ids in ids_by_set.items():
        setname, ldir, stock, t2 = LAYOUT[name]
        for cap, base, n in (("T0", stock, 24), ("T2", t2, 32)):
            for k, sid in enumerate(ids):
                rec = V2 if (name, sid) in v2 else None
                gt_rec = V2 if (name, sid) in gt_only_recipe else "same"
                make_scene(S / base / "scans", S / base / "specs", sid, n=n, seed=11 + k, recipe=rec, gt_recipe=gt_rec, phase=0.1 * k)
        files = {}
        for cap, base in (("T0", stock), ("T2", t2)):
            p = S / ldir / f"{cap}.txt"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("".join(f"{setname}\t{S / base / 'scans' / sid}\n" for sid in ids))
            files[cap] = (f"{ldir}/{cap}.txt", SZ.sha256_bytes(p.read_bytes()))
        pins[name] = SZ.SetPin(name, SZ.ids_sha256(ids), len(ids), files, {"T0": f"{stock}/scans", "T2": f"{t2}/scans"})
    (S / "lowring" / "lists").mkdir(parents=True)
    (S / "lowring" / "lists" / "plates21.txt").write_text("".join(f"{s}\n" for s in d21))
    (P / "volseg" / "lists").mkdir(parents=True)
    (P / "volseg" / "lists" / "all.txt").write_text("".join(f"segbench\t/x/y/{s}\n" for s in list(d21) + ["s901004"]))
    return S, P, pins


def run_pre(tmp, ids_by_set=None, v2=(), gt_only_recipe=(), d21=("s901000", "s901002"), mutate=None):
    S, P, pins = make_world(tmp, ids_by_set, v2, gt_only_recipe, d21)
    if mutate:
        mutate(S, P, pins)
    out = Path(tmp) / "out"
    msgs: list = []
    rc = SZ.preflight(out, S, P, pins, log=msgs.append, d21_n=len(d21))
    return rc, out, S, msgs


# ------------------------------------------------------------------------------------------------------------- pins, lists, the C0 subset, the chunks
def test_the_pins_of_the_real_sets_have_the_declared_form():
    assert set(SZ.PINS) == {"S285", "V95"} and SZ.PINS["S285"].n == 285 and SZ.PINS["V95"].n == 95
    assert SZ.PINS["S285"].ids_sha256 == "d3d90d12b9d31f334f0e92978bbeadfe75db867759cc3b28a0269cd2b608b265"      # confirm_plates_both.txt (A6 item 2)
    for p in SZ.PINS.values():
        assert len(p.ids_sha256) == 64 and set(p.lists) == {"T0", "T2"} and all(len(h) == 64 for _, h in p.lists.values())
    assert SZ.PINS["S285"].lists["T0"][0] == "frozen/confirm/sealed/lists/main/T0.txt" and SZ.PINS["S285"].roots == {"T0": "nightgen2/gen/scans", "T2": "confirmcap/T2/scans"}
    assert SZ.PINS["V95"].lists["T2"][0] == "valdev/lists/T2.txt" and SZ.PINS["V95"].roots == {"T0": "nightgen2/gen/scans", "T2": "valcap/T2/scans"}


def test_the_c0_subset_is_the_seeded_draw_without_replacement_and_its_pin_holds():
    assert (SZ.C0_SEED, SZ.C0_N) == (20261204, 16)
    drawn = SZ.c0_draw_indices(285)
    assert drawn == list(SZ.C0_INDEX_PIN) and len(set(drawn)) == 16 and all(0 <= i < 285 for i in drawn)      # numpy 1.26.4 of the pin; a different numpy stream shows up here
    assert drawn == [int(i) for i in np.random.default_rng(20261204).choice(285, size=16, replace=False)]
    ids = [f"s99{k:04d}" for k in range(285)]
    sub, note = SZ.c0_subset(ids)
    assert sub == [ids[i] for i in SZ.C0_INDEX_PIN] and len(set(sub)) == 16 and note["pinned"] and note["draw_equals_used"] and note["seed"] == 20261204
    assert SZ.c0_subset(list(reversed(ids)))[0] == sub                                                          # drawn from the SORTED list, whatever the order given
    small, n2 = SZ.c0_subset(ids[:7])
    assert len(small) == 7 and not n2["pinned"]                                                                # fewer scenes than 16: all of them (synthetic worlds only)
    assert SZ.c0_subset(ids[:100])[0] == [sorted(ids[:100])[i] for i in SZ.c0_draw_indices(100)]


def test_array_index_to_scenes_mapping():
    ids = [f"s99{k:04d}" for k in range(285)]
    assert SZ.n_tasks(285, 5) == 57 and SZ.n_tasks(95, 5) == 19 and SZ.n_tasks(21, 1) == 21 and SZ.n_tasks(16, 4) == 4 and SZ.n_tasks(10, 3) == 4
    got = [SZ.chunk_scenes(ids, 5, k) for k in range(57)]
    assert [s for c in got for s in c] == ids and all(len(c) == 5 for c in got) and SZ.chunk_scenes(ids, 5, 57) == [] and SZ.chunk_scenes(ids, 5, 1000) == []
    assert SZ.chunk_scenes(ids, 5, 0) == ids[:5] and SZ.chunk_scenes(ids, 5, 56) == ids[280:285] and SZ.chunk_scenes(ids[:283], 5, 56) == ids[280:283]
    assert SZ.chunk_scenes(ids, 1, 20) == [ids[20]] and SZ.chunk_scenes(ids[:21], 1, 21) == []
    for bad in ((0, 0), (5, -1), (-3, 2)):
        with pytest.raises(ValueError):
            SZ.chunk_scenes(ids, *bad)


def test_plan_cli_prints_the_scenes_of_a_task(tmp_path, capsys):
    lst = tmp_path / "run.txt"
    lst.write_text("".join(f"s99{k:04d}\n" for k in range(12)))
    assert SZ.main(["plan", "--list", str(lst), "--chunk", "5", "--index", "2"]) == 0
    assert capsys.readouterr().out.split() == ["s990010", "s990011"]
    assert SZ.main(["plan", "--list", str(lst), "--chunk", "5", "--index", "3"]) == 0 and capsys.readouterr().out == ""


def test_load_set_accepts_the_pinned_lists_and_names_every_problem_otherwise(tmp_path):
    S, P, pins = make_world(tmp_path)
    st = SZ.load_set(pins["S285"], S)
    assert st["ids"] == ["s990000", "s990002", "s990005", "s991000"] and len(st["T0"]) == len(st["T2"]) == 4 and st["files"]["T0"]["sha256"] == pins["S285"].lists["T0"][1]
    pin = pins["S285"]
    lst0 = S / pin.lists["T0"][0]
    orig = lst0.read_text()

    def expect(msg, new_pin=None):
        with pytest.raises(SZ.SzError) as e:
            SZ.load_set(new_pin or pin, S)
        assert msg in str(e.value), str(e.value)
    lst0.write_text(orig.replace("s990002", "s990003"))                                                           # the list changed: its sha256 is not the pin
    expect("has sha256")
    lst0.write_text(orig)
    expect("the ids hash", dataclasses.replace(pin, ids_sha256="0" * 64))
    expect("4 scenes, the pin is 5", dataclasses.replace(pin, n=5))
    expect("has sha256", dataclasses.replace(pin, lists={"T0": (pin.lists["T0"][0], "1" * 64), "T2": pin.lists["T2"]}))
    expect("not directly under", dataclasses.replace(pin, roots={"T0": "somewhere/else", "T2": pin.roots["T2"]}))
    (S / pin.lists["T2"][0]).unlink()
    expect("does not exist")


def test_load_set_rejects_unsorted_duplicate_and_mismatched_lists(tmp_path):
    S, P, pins = make_world(tmp_path)
    pin = pins["S285"]
    lines = (S / pin.lists["T0"][0]).read_text().splitlines(keepends=True)

    def with_t0(new_lines):
        p = S / pin.lists["T0"][0]
        p.write_text("".join(new_lines))
        return dataclasses.replace(pin, lists={"T0": (pin.lists["T0"][0], SZ.sha256_bytes(p.read_bytes())), "T2": pin.lists["T2"]}, ids_sha256=pin.ids_sha256)
    for new, needle in ((lines[::-1], "not sorted"), (lines + lines[:1], "listed twice"), (lines[:3], "different scenes"), (["broken line\n"] + lines[1:], "is not '<set><TAB><scan dir>'")):
        with pytest.raises(SZ.SzError) as e:
            SZ.load_set(with_t0(new), S)
        assert needle in str(e.value), (needle, str(e.value))
        (S / pin.lists["T0"][0]).write_text("".join(lines))


# ------------------------------------------------------------------------------------------------------------- the pre-flight: farm, G1 with the recipe leg, the 5 % rule, the run lists
def test_preflight_passes_when_every_scan_reproduces_its_poses(tmp_path):
    rc, out, S, msgs = run_pre(tmp_path)
    assert rc == 0, msgs[-4:]
    lists = out / "lists"
    assert (lists / "S285.run.txt").read_text().split() == ["s990000", "s990002", "s990005", "s991000"] and (lists / "V95.run.txt").read_text().split() == ["s992200", "s992201", "s993200"]
    assert (lists / "D21.run.txt").read_text().split() == ["s901000", "s901002"] and (lists / "S285.c0.run.txt").read_text().split() == ["s990000", "s990002", "s990005", "s991000"]
    g1 = json.loads((out / "pre" / "g1_sz.json").read_text())
    assert g1["gate"] == "G1" and g1["n_scans"] == g1["n_expected"] == 14 and all(r["ok"] for r in g1["scans"]) and g1["max_dev_stock"] < 1e-9 and g1["max_dev_kappa0"] == 0.0
    assert {s["set"] for s in g1["sets"].values()} == {"S285", "V95"} and all(s["run"] and s["n_fail"] == 0 for s in g1["sets"].values())
    farm = out / "orig"
    for cap, ids in (("T0", ["s990000", "s992200"]), ("T2", ["s990005", "s993200"])):
        for sid in ids:
            assert (farm / cap / "scans" / sid).is_symlink() and (farm / cap / "specs" / sid / "spec.json").is_file() and (farm / cap / "scans" / sid / "gt.json").is_file()
    pre = json.loads((out / "pre" / "pre_sz.json").read_text())
    assert pre["ok"] and pre["exit"] == 0 and pre["farm"]["n_links"] == 2 * 2 * 7 and pre["run_lists"] == {"S285": 4, "V95": 3, "D21": 2}
    assert {n: f["T0"]["sha256"] for n, f in pre["files"].items()} == {n: pre["pins"][n]["lists"]["T0"][1] for n in pre["pins"]}


def test_a_v2_recipe_fails_the_o14_leg_and_more_than_five_percent_means_the_set_is_not_run(tmp_path):
    """Every recipe-v2 spec carries rot and traj: G1 (O14) fails the scene in both captures; at 25 % of S285 that set is NOT run (no run list, exit 5) while V95 (no recipe) runs; the failure is classed as the recipe leg."""
    rc, out, S, msgs = run_pre(tmp_path, v2=[("S285", "s991000")])
    assert rc == 0                                                                                                 # A6 item 6 stops a SET: V95 still runs, so the job does not fail
    lists = out / "lists"
    assert not (lists / "S285.run.txt").exists() and not (lists / "S285.c0.run.txt").exists() and (lists / "V95.run.txt").is_file() and (lists / "D21.run.txt").is_file()
    g1 = json.loads((out / "pre" / "g1_sz.json").read_text())
    s = g1["sets"]["S285"]
    assert s["n_fail"] == 1 and s["failed"] == ["s991000"] and s["share_fail"] == 0.25 and not s["run"] and s["n_fail_recipe_leg_only"] == 1 and s["n_fail_other"] == 0
    assert s["by_recipe"]["v2"] == {"n": 1, "fail": 1} and s["by_recipe"]["none"] == {"n": 3, "fail": 0}
    bad = [r for r in g1["scans"] if r["scene"] == "s991000" and r["set"] == "S285"]
    assert len(bad) == 2 and all((not r["ok"]) and "recipe flags" in r["reasons"][0] and r["dev_stock"] < 1e-9 for r in bad)          # the numeric legs pass, the O14 leg fails
    pre = json.loads((out / "pre" / "pre_sz.json").read_text())
    assert pre["exit"] == 0 and pre["not_run"] == ["S285"] and not pre["ok"] and pre["partial"] and (out / "pre" / "NOT_RUN.txt").read_text() == "S285\n"
    assert any("PRE-FLIGHT PARTIAL" in m and "S285 not run" in m for m in msgs)


def test_no_set_left_to_run_is_exit_5_and_both_are_named(tmp_path):
    rc, out, S, msgs = run_pre(tmp_path, v2=[("S285", "s991000"), ("V95", "s993200")])
    assert rc == SZ.EXIT_NOT_RUN == 5
    assert not (out / "lists" / "S285.run.txt").exists() and not (out / "lists" / "V95.run.txt").exists() and (out / "lists" / "D21.run.txt").is_file()
    assert (out / "pre" / "NOT_RUN.txt").read_text().split() == ["S285", "V95"] and any("PRE-FLIGHT STOP" in m for m in msgs)
    pre = json.loads((out / "pre" / "pre_sz.json").read_text())
    assert pre["exit"] == 5 and not pre["partial"] and pre["not_run"] == ["S285", "V95"]
    rc2, out2, S2, msgs2 = run_pre(tmp_path / "again")                                                             # a later clean pre-flight in the same tree removes the marker
    assert rc2 == 0 and not (out2 / "pre" / "NOT_RUN.txt").exists()


def test_summarize_set_applies_the_five_percent_rule_exactly():
    def recs(name, n, fail, reason="stock regeneration differs"):
        out = []
        for k in range(n):
            for arm in ("T0", "T2"):
                out.append({"set": name, "scene": f"s99{k:04d}", "arm": arm, "ok": k >= fail, "reasons": [] if k >= fail else [reason]})
        return out
    ids285 = [f"s99{k:04d}" for k in range(285)]
    assert SZ.summarize_set("S285", ids285, recs("S285", 285, 14))["run"] is True                                  # 14 of 285 = 4.91 %
    s15 = SZ.summarize_set("S285", ids285, recs("S285", 285, 15))
    assert s15["run"] is False and s15["n_fail"] == 15 and s15["n_fail_other"] == 15 and s15["n_fail_recipe_leg_only"] == 0                    # 15 of 285 = 5.26 %
    ids20 = ids285[:20]
    assert SZ.summarize_set("X", ids20, recs("X", 20, 1))["run"] is True and SZ.summarize_set("X", ids20, recs("X", 20, 2))["run"] is False    # exactly 5 % passes, 10 % does not
    ids95 = ids285[:95]
    assert SZ.summarize_set("V95", ids95, recs("V95", 95, 4))["run"] is True and SZ.summarize_set("V95", ids95, recs("V95", 95, 5))["run"] is False     # 4.2 % / 5.3 %
    half = recs("S285", 4, 0)                                                                                      # a scene fails when ONE capture fails
    half[1]["ok"], half[1]["reasons"] = False, ["recipe flags ['rot']"]
    s = SZ.summarize_set("S285", ids285[:4], half)
    assert s["failed"] == ["s990000"] and s["failed_recipe_leg_only"] == ["s990000"] and not s["run"]
    missing = SZ.summarize_set("S285", ids285[:2], [r for r in recs("S285", 2, 0) if not (r["scene"] == "s990001" and r["arm"] == "T2")])
    assert missing["failed"] == ["s990001"]                                                                         # no record = failure


def test_exactly_five_percent_of_the_scenes_failing_still_runs_the_rest(tmp_path):
    ids = {"S285": [f"s990{k:03d}" for k in range(20)], "V95": ["s992200", "s992201"]}
    rc, out, S, msgs = run_pre(tmp_path, ids_by_set=ids, v2=[("S285", "s990019")])
    assert rc == 0, msgs[-3:]
    keep = (out / "lists" / "S285.run.txt").read_text().split()
    assert len(keep) == 19 and "s990019" not in keep
    g1 = json.loads((out / "pre" / "g1_sz.json").read_text())
    assert g1["sets"]["S285"]["share_fail"] == 0.05 and g1["sets"]["S285"]["run"] and (out / "lists" / "V95.run.txt").is_file()
    sub = (out / "lists" / "S285.c0.run.txt").read_text().split()                                                   # the draw of 16 of 20, minus the failed scene when it was drawn
    drawn = sorted([sorted(ids["S285"])[i] for i in SZ.c0_draw_indices(20)])                                         # drawn from the SORTED LIST of the set, not from the run list
    assert sub == [x for x in drawn if x != "s990019"] and "s990019" not in sub and set(sub) <= set(keep)
    pre = json.loads((out / "pre" / "pre_sz.json").read_text())
    assert pre["c0_subset"]["run"] == sub and pre["c0_subset"]["subset"] == drawn and pre["c0_subset"]["left_out_by_g1"] == sorted(set(drawn) - set(sub))


def test_g1_cross_check_gt_json_recipe_without_a_spec_recipe_fails_the_scan(tmp_path):
    rc, out, S, msgs = run_pre(tmp_path, gt_only_recipe=[("V95", "s993200")])
    g1 = json.loads((out / "pre" / "g1_sz.json").read_text())
    bad = [r for r in g1["scans"] if r["scene"] == "s993200"]
    assert rc == 0 and all((not r["ok"]) and any("gt.json carries recipe flags" in x for x in r["reasons"]) for r in bad)      # the strengthening of this file: gt.json says rot / traj, the spec does not (V95 is not run, S285 is)
    assert (out / "pre" / "NOT_RUN.txt").read_text() == "V95\n" and not (out / "lists" / "V95.run.txt").exists()
    assert g1["sets"]["V95"]["n_fail_recipe_leg_only"] == 1


def test_a_recipe_without_rescaling_flags_does_not_fail_g1(tmp_path):
    def mutate(S, P, pins):                                                                                       # other recipe flags (fx, conf, ...) leave the pose noise alone: G1 passes
        for base in ("nightgen2/gen", "confirmcap/T2"):
            for sid in ("s990000",):
                p = S / base / "specs" / sid / "spec.json"
                if p.exists():
                    z = json.loads(p.read_text())
                    z["recipe"] = {"name": "custom", "flags": ["fx", "conf"]}
                    p.write_text(json.dumps(z))
    rc, out, S, msgs = run_pre(tmp_path, mutate=mutate)
    assert rc == 0, msgs[-3:]


def test_a_numeric_g1_failure_is_classed_apart_from_the_recipe_leg(tmp_path):
    def mutate(S, P, pins):
        p = S / "nightgen2/gen/scans" / "s992200" / "frames.jsonl"                                                # the exported poses are not the stock walk of the recorded noise
        rows = [json.loads(ln) for ln in p.read_text().splitlines()]
        rows[5]["transform"][0][3] += 0.01
        p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    rc, out, S, msgs = run_pre(tmp_path, mutate=mutate)
    g1 = json.loads((out / "pre" / "g1_sz.json").read_text())
    assert rc == 0 and g1["sets"]["V95"]["failed"] == ["s992200"] and g1["sets"]["V95"]["n_fail_other"] == 1 and g1["sets"]["V95"]["n_fail_recipe_leg_only"] == 0 and not g1["sets"]["V95"]["run"]


def test_a_missing_per_frame_file_fails_the_scene(tmp_path):
    def mutate(S, P, pins):
        (S / "confirmcap/T2/scans" / "s990002" / "rgb" / "000003.jpg").unlink()
    rc, out, S, msgs = run_pre(tmp_path, ids_by_set={"S285": [f"s990{k:03d}" for k in range(20)], "V95": ["s992200", "s992201"]}, mutate=mutate)
    assert rc == 0                                                                                                   # 1 of 20 = 5 %: the set still runs without that scene
    assert "s990002" not in (out / "lists" / "S285.run.txt").read_text().split()
    assert "missing files" in json.dumps(json.loads((out / "pre" / "g1_sz.json").read_text())["sets"]["S285"]["reasons_first_six"])


def test_farm_problem_makes_no_link_and_exits_4(tmp_path):
    def mutate(S, P, pins):
        import shutil
        shutil.rmtree(S / "valcap/T2/specs" / "s993200")                                                             # a spec directory is gone: one problem, no link of either set
    rc, out, S, msgs = run_pre(tmp_path, mutate=mutate)
    assert rc == SZ.EXIT_FARM == 4
    assert not (out / "orig").exists() or not any((out / "orig").rglob("*"))
    assert not (out / "lists" / "S285.run.txt").exists() and not (out / "pre" / "g1_sz.json").exists()
    rep = json.loads((out / "pre" / "farm_sz.json").read_text())
    assert not rep["ok"] and any("V95" in p and "s993200" in p for p in rep["problems"]) and rep["links"] == []


def test_a_pin_that_does_not_hold_stops_everything_with_exit_2(tmp_path):
    def mutate(S, P, pins):
        (S / pins["V95"].lists["T0"][0]).write_text("changed\n")
    rc, out, S, msgs = run_pre(tmp_path, mutate=mutate)
    assert rc == SZ.EXIT_INPUTS == 2 and not (out / "lists" / "S285.run.txt").exists() and not (out / "pre" / "g1_sz.json").exists()
    assert "sha256" in json.loads((out / "pre" / "pre_sz.json").read_text())["error"]


def test_d21_must_be_in_the_dev40_list(tmp_path):
    def mutate(S, P, pins):
        (P / "volseg" / "lists" / "all.txt").write_text("segbench\t/x/y/s901000\n")                                  # s901002 is no longer in the DEV-40 list
    rc, out, S, msgs = run_pre(tmp_path, mutate=mutate)
    assert rc == 2 and "DEV-40" in json.loads((out / "pre" / "pre_sz.json").read_text())["error"]


def test_a_stale_run_list_of_an_earlier_preflight_is_removed(tmp_path):
    """A run list left by an earlier pre-flight must never be read: it is deleted before the new decision is written (a set that is not run has no list)."""
    S, P, pins = make_world(tmp_path, v2=[("S285", "s991000")])
    out = tmp_path / "out"
    (out / "lists").mkdir(parents=True)
    for name in ("S285.run.txt", "S285.c0.run.txt", "V95.run.txt", "D21.run.txt"):
        (out / "lists" / name).write_text("s990000\n")
    assert SZ.preflight(out, S, P, pins, lambda *a: None, d21_n=2) == 0
    assert not (out / "lists" / "S285.run.txt").exists() and not (out / "lists" / "S285.c0.run.txt").exists()
    assert (out / "lists" / "V95.run.txt").read_text().split() == ["s992200", "s992201", "s993200"] and (out / "lists" / "D21.run.txt").read_text().split() == ["s901000", "s901002"]


def test_policy_v1only_is_not_a6_it_takes_recipe_scenes_out_of_scope_before_the_five_percent_rule(tmp_path):
    ids = {"S285": [f"s990{k:03d}" for k in range(20)], "V95": ["s992200", "s992201"]}
    v2 = [("S285", f"s990{k:03d}") for k in range(12, 20)]                                                       # 8 of 20 scenes carry the v2 recipe
    rc, out, S, msgs = run_pre(tmp_path / "strict", ids_by_set=ids, v2=v2)
    assert rc == 0 and not (out / "lists" / "S285.run.txt").exists() and (out / "pre" / "NOT_RUN.txt").read_text() == "S285\n"     # A6 as declared: 40 % fail the O14 leg, the set is not run
    S2, P2, pins = make_world(tmp_path / "v1", ids_by_set=ids, v2=v2)
    out2 = tmp_path / "v1" / "out"
    assert SZ.preflight(out2, S2, P2, pins, lambda *a: None, d21_n=2, recipe_policy="v1only") == 0
    keep = (out2 / "lists" / "S285.run.txt").read_text().split()
    assert keep == [f"s990{k:03d}" for k in range(12)]
    g1 = json.loads((out2 / "pre" / "g1_sz.json").read_text())
    s285 = g1["sets"]["S285"]
    assert g1["recipe_policy"] == "v1only" and s285["n_scenes"] == 12 and s285["n_scenes_in_list"] == 20 and s285["n_out_of_scope_recipe"] == 8 and s285["out_of_scope_recipe"] == [x[1] for x in v2] and s285["n_fail"] == 0
    assert json.loads((out2 / "pre" / "pre_sz.json").read_text())["recipe_policy"] == "v1only"
    assert all(r["ok"] is False for r in g1["scans"] if r["scene"] in s285["out_of_scope_recipe"] and r["set"] == "S285")        # their scans still fail G1 (the numbers are kept); they are only out of scope


def test_policy_v1only_still_applies_the_five_percent_rule_to_the_scenes_in_scope(tmp_path):
    ids = {"S285": [f"s990{k:03d}" for k in range(20)], "V95": ["s992200", "s992201"]}

    def mutate(S, P, pins):
        for sid in ("s990001", "s990002"):                                                                          # two numeric failures among the 12 v1 scenes: 16.7 %
            p = S / "nightgen2/gen/scans" / sid / "frames.jsonl"
            rows = [json.loads(ln) for ln in p.read_text().splitlines()]
            rows[5]["transform"][0][3] += 0.01
            p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    S, P, pins = make_world(tmp_path, ids_by_set=ids, v2=[("S285", f"s990{k:03d}") for k in range(12, 20)])
    mutate(S, P, pins)
    out = tmp_path / "out"
    assert SZ.preflight(out, S, P, pins, lambda *a: None, d21_n=2, recipe_policy="v1only") == 0                     # S285 is not run (16.7 % of the v1 scenes fail), V95 runs
    assert not (out / "lists" / "S285.run.txt").exists() and (out / "lists" / "V95.run.txt").is_file() and (out / "pre" / "NOT_RUN.txt").read_text() == "S285\n"
    with pytest.raises(ValueError):
        SZ.preflight(out, S, P, pins, lambda *a: None, d21_n=2, recipe_policy="all")


def test_chain_recipe_policy_option_goes_to_the_pre_job_only_and_defaults_to_strict(tmp_path):
    env, log = _fake_ssh(tmp_path)
    r = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--dry-run", "--recipe-policy", "v1only", CODE_DIR], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0 and not log.exists() and "NOT part of amendment A6" in r.stderr
    cmds = {ln.split("--job-name=")[1].split()[0]: ln for ln in r.stderr.splitlines() if ln.startswith("[dry-run] ssh bouchet ") and "--job-name=" in ln}
    assert "RECIPE_POLICY=v1only" in cmds["par_sz_pre"] and not any("RECIPE_POLICY" in cmds[n] for n in NAMES[1:])
    d = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--dry-run", CODE_DIR], capture_output=True, text=True, env=env, timeout=60)
    assert "RECIPE_POLICY" not in d.stderr and "NOT part of amendment A6" not in d.stderr
    for args in (["--recipe-policy", "all", CODE_DIR], ["--recipe-policy=", CODE_DIR], ["--recipe-policy"]):
        b = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--dry-run"] + args, capture_output=True, text=True, env=env, timeout=60)
        assert b.returncode == 64, (args, b.stderr)
    assert "--recipe-policy \"${RECIPE_POLICY:-strict}\"" in (SCRIPTS / "par_sz_pre.sbatch").read_text()


# ------------------------------------------------------------------------------------------------------------- the per-task driver
def fake_dual_main(calls, mode="ok"):
    """A stand-in for eval.corrfit_dual_run.main: records argv and the list file, writes the json the real runner writes under <out>/<tag>/<scene>.json."""
    def main(argv):
        calls.append({"argv": list(argv), "list": Path(argv[argv.index("--list") + 1]).read_text()})
        out = Path(argv[argv.index("--out") + 1])
        sset, scan = calls[-1]["list"].strip().split("\t")
        scene = Path(scan).name
        d = out / SZ.DUAL_TAG
        d.mkdir(parents=True, exist_ok=True)
        if mode == "error":
            res = {"scene": scene, "tag": SZ.DUAL_TAG, "error": "RuntimeError('boom')", "scene_row": {"scene": scene}}
        else:
            row = {"scene": scene, "item_id": 1, "name": "a", "true_vol_ml": 10.0, "geom_vol_ml": 11.0, "n_gt": 1, "scored": True, "gt_ids": [1], "gt_names": ["a"], "f": {}, "v_final": 11.0, "v_plane": 10.5,
                   "v_env": 10.5, "v_carved": 11.0}
            res = {"scene": scene, "tag": SZ.DUAL_TAG, "gate": {"used": True, "why": "24 views, azimuth gap 30 deg, sigma 4.0 mm", "sigma_mm": 4.0, "margin_mm": 4.0, "has_carve_info": True, "forced_rung": False},
                   "scene_row": {"scene": scene, "frames": 24, "seconds": 3.0, "pipeline_version": "pv", "fingerprint_ok": True}, "rows_stock": [row], "rows_carve": None}
        (d / f"{scene}.json").write_text(json.dumps(res))
    return main


@contextlib.contextmanager
def fake_hooks(box):
    box.update(info={"mode": "refused", "gain_all": 0.01}, support={"plane": {"tilt_deg": 0.3}})
    yield box


@pytest.fixture
def driver(tmp_path, monkeypatch):
    rc, out, S, msgs = run_pre(tmp_path)
    assert rc == 0
    calls: list = []
    import eval.corrfit_dual_run as CD
    import eval.par_posereal_run as PR
    monkeypatch.setattr(CD, "main", fake_dual_main(calls))
    monkeypatch.setattr(PR, "install_hooks", fake_hooks)
    return {"orig": out / "orig", "out": tmp_path / "res", "work": tmp_path / "work", "calls": calls, "ids": (out / "lists" / "S285.run.txt").read_text().split(), "monkeypatch": monkeypatch, "tmp": tmp_path}


def _run(d, cond="RF", cap="T0", scene="s990000", set_="S285", **kw):
    return SZ.run_scan(set_, scene, cap, cond, d["orig"], d["out"], d["work"], log=lambda *a: None, **kw)


def test_run_scan_generates_the_variant_runs_the_unchanged_runner_and_writes_json_and_sidecar(driver):
    r = _run(driver, "RF", "T2", "s990002")
    assert r["status"] == "ok", r
    (call,) = driver["calls"]
    argv = call["argv"]
    assert argv[:argv.index("--out")][:2] == ["--list", argv[1]] and tuple(argv[argv.index("--paths"):argv.index("--paths") + 7]) == ("--paths", "--poses", "pipeline", "--depth", "pipeline", "--masks", "gt")
    assert "--retry-errors" in argv and "--manifest" not in argv and "--split-json" not in argv
    sset, scan = call["list"].strip().split("\t")
    assert sset == "S285" and scan.endswith("/arms/T2__RF/scans/s990002") and "/orig/" not in scan                # the runner reads the VARIANT of the scan
    orig = driver["orig"] / "T2" / "scans" / "s990002"
    jpath, spath = SZ.cell_paths(driver["out"], "S285", "T2", "RF", "s990002")
    assert jpath == driver["out"] / "S285" / "T2__RF" / "s990002.json" and spath == driver["out"] / "S285" / "T2__RF" / "side" / "s990002.json" and jpath.is_file() and spath.is_file()
    side = json.loads(spath.read_text())
    assert (side["set"], side["capture"], side["cond"], side["gate_on"], side["sigma_mm"], side["views"], side["views_source"], side["refine_mode"], side["refine_accepted"]) == \
        ("S285", "T2", "RF", True, 4.0, 24, "gate_why", "refused", False)
    assert side["runner_flags"] == list(SZ.RUNNER_FLAGS) and side["source_scan"].endswith("orig/T2/scans/s990002") and side["n_items"] == 1 and "given" in side and "used" in side
    assert not (driver["work"] / "arms" / "T2__RF" / "scans" / "s990002").exists() and not (driver["work"] / "dual" / "T2__RF").exists()      # the variant and the runner's directory are removed
    assert SZ.is_done(jpath, spath)
    assert not list(driver["out"].rglob("_work")) and not list(driver["out"].rglob("*.tmp"))


def test_sidecar_marks_an_accepted_refinement_and_a_refinement_that_was_never_called(driver):
    import eval.par_posereal_run as PR

    @contextlib.contextmanager
    def accepted(box):
        box.update(info={"mode": "refine", "gain_all": 0.4}, support={"plane": {"tilt_deg": 0.2}})
        yield box

    @contextlib.contextmanager
    def never_called(box):
        yield box
    driver["monkeypatch"].setattr(PR, "install_hooks", accepted)
    assert _run(driver, "RF", "T0", "s990005")["status"] == "ok"
    side = json.loads(SZ.cell_paths(driver["out"], "S285", "T0", "RF", "s990005")[1].read_text())
    assert side["refine_mode"] == "refine" and side["refine_accepted"] is True
    driver["monkeypatch"].setattr(PR, "install_hooks", never_called)
    assert _run(driver, "G", "T0", "s990005")["status"] == "ok"
    side2 = json.loads(SZ.cell_paths(driver["out"], "S285", "T0", "G", "s990005")[1].read_text())
    assert side2["refine_mode"] == "not_called" and side2["refine_accepted"] is False                                # anything but `refine` counts as a refusal in the tables (A3 item 5)


def test_the_variant_has_the_declared_poses_rf_regenerated_g_the_spec_gt_c0_the_original(driver):
    seen = {}

    def cap(argv_):
        pass
    import eval.corrfit_dual_run as CD
    base = fake_dual_main(driver["calls"])

    def spy(argv):
        scan = Path(Path(argv[argv.index("--list") + 1]).read_text().strip().split("\t")[1])
        seen[len(seen)] = (scan, [json.loads(ln)["transform"] for ln in (scan / "frames.jsonl").read_text().splitlines()], (scan / "par_pose.json").exists())
        base(argv)
    driver["monkeypatch"].setattr(CD, "main", spy)
    for cond in ("RF", "G", "C0"):
        assert _run(driver, cond, "T0", "s990000")["status"] == "ok"
    orig_rows = [json.loads(ln)["transform"] for ln in (driver["orig"] / "T0" / "scans" / "s990000" / "frames.jsonl").read_text().splitlines()]
    (s_rf, t_rf, p_rf), (s_g, t_g, p_g), (s_c0, t_c0, p_c0) = seen[0], seen[1], seen[2]
    assert p_rf and p_g and not p_c0 and t_c0 == orig_rows and str(s_c0).endswith("orig/T0/scans/s990000")                                     # C0: the original scan, untouched
    inp = PP.load_inputs(driver["orig"] / "T0" / "scans" / "s990000")
    assert np.array_equal(np.array(t_g), inp.G) and not np.allclose(np.array(t_rf), np.array(orig_rows))                                       # G = the spec GT exactly; RF differs from the exported poses
    E, _ = PP.make_poses(inp, PP.CONDS["RF"])
    assert np.array_equal(np.array(t_rf), E)                                                                                                 # RF = the declared generator, replicate 0


def test_a_done_scan_is_skipped_and_an_errored_one_is_retried(driver):
    assert _run(driver)["status"] == "ok" and len(driver["calls"]) == 1
    assert _run(driver)["status"] == "done" and len(driver["calls"]) == 1                                         # skipped: the runner is not called again
    jpath, spath = SZ.cell_paths(driver["out"], "S285", "T0", "RF", "s990000")
    jpath.write_text(json.dumps({"scene": "s990000", "error": "RuntimeError('old')"}))                           # an errored json
    assert not SZ.is_done(jpath, spath)
    assert _run(driver)["status"] == "ok" and len(driver["calls"]) == 2 and "error" not in json.loads(jpath.read_text())
    spath.unlink()                                                                                                # a finished json without its sidecar is redone
    assert _run(driver)["status"] == "ok" and len(driver["calls"]) == 3 and spath.is_file()


def test_a_runner_error_is_kept_visible_and_the_scan_fails(driver):
    import eval.corrfit_dual_run as CD
    driver["monkeypatch"].setattr(CD, "main", fake_dual_main(driver["calls"], "error"))
    r = _run(driver, "G", "T0", "s990005")
    jpath, spath = SZ.cell_paths(driver["out"], "S285", "T0", "G", "s990005")
    assert r["status"] == "failed" and "boom" in r["why"] and jpath.is_file() and "error" in json.loads(jpath.read_text()) and not spath.exists() and not SZ.is_done(jpath, spath)
    driver["monkeypatch"].setattr(CD, "main", fake_dual_main(driver["calls"]))
    assert _run(driver, "G", "T0", "s990005")["status"] == "ok"                                                  # the next task retries it


def test_gate_g1_inside_the_driver_blocks_a_variant_of_a_recipe_scan(driver):
    z = driver["orig"] / "T0" / "specs" / "s990000" / "spec.json"
    sp = json.loads(z.read_text())
    sp["recipe"] = V2
    z.resolve().write_text(json.dumps(sp))
    r = _run(driver, "RF", "T0", "s990000")
    assert r["status"] == "failed" and "gate G1 failed" in r["why"] and "recipe flags" in r["why"] and driver["calls"] == []
    assert _run(driver, "C0", "T0", "s990000")["status"] == "ok"                                                  # C0 does not use the generator (a scene that failed G1 is not on the run list anyway)


def test_a_missing_scan_fails_without_calling_the_runner(driver):
    r = _run(driver, "RF", "T0", "s999999")
    assert r["status"] == "failed" and "missing scan" in r["why"] and driver["calls"] == []


def test_manifest_and_split_are_passed_on_to_the_runner_only_when_given(driver):
    assert _run(driver, "C0", "T0", "s990000", manifest="/m/manifest.jsonl", split="/m/SPLIT.json")["status"] == "ok"
    argv = driver["calls"][0]["argv"]
    assert argv[argv.index("--manifest") + 1] == "/m/manifest.jsonl" and argv[argv.index("--split-json") + 1] == "/m/SPLIT.json"


def test_run_task_refuses_a_scene_that_is_not_on_the_explicit_list_and_runs_nothing(driver, capsys):
    msgs: list = []
    rc = SZ.run_task("S285", ["RF"], ["T0"], ["s990000", "s995555"], driver["ids"], driver["orig"], driver["out"], driver["work"], log=msgs.append)
    assert rc == SZ.EXIT_REFUSED == 3 and driver["calls"] == [] and not driver["out"].exists()                     # not even the listed scene of the same task runs
    assert any("s995555" in m and "not on the explicit run list" in m for m in msgs)
    lst = driver["tmp"] / "run.txt"
    lst.write_text("".join(f"{s}\n" for s in driver["ids"]))
    argv = ["run", "--set", "S285", "--conds", "RF", "--caps", "T0", "--list", str(lst), "--scenes", "s990000,s991001", "--orig", str(driver["orig"]), "--out", str(driver["out"]), "--work", str(driver["work"])]
    assert SZ.main(argv) == 3 and driver["calls"] == []
    assert SZ.run_task("S285", ["XX"], ["T0"], ["s990000"], driver["ids"], driver["orig"], driver["out"], driver["work"], log=msgs.append) == 3
    assert SZ.run_task("S999", ["RF"], ["T0"], ["s990000"], driver["ids"], driver["orig"], driver["out"], driver["work"], log=msgs.append) == 3
    assert SZ.run_task("S285", ["RF"], ["T5"], ["s990000"], driver["ids"], driver["orig"], driver["out"], driver["work"], log=msgs.append) == 3


def test_run_task_runs_every_scene_capture_and_condition_and_reports_failures(driver):
    msgs: list = []
    rc = SZ.run_task("S285", ["RF", "G"], ["T0", "T2"], ["s990000", "s990002"], driver["ids"], driver["orig"], driver["out"], driver["work"], log=msgs.append)
    assert rc == 0 and len(driver["calls"]) == 8
    assert sorted(p.name for p in (driver["out"] / "S285").iterdir()) == ["T0__G", "T0__RF", "T2__G", "T2__RF"]
    assert SZ.run_task("S285", ["RF", "G"], ["T0", "T2"], ["s990000", "s990002"], driver["ids"], driver["orig"], driver["out"], driver["work"], log=msgs.append) == 0 and len(driver["calls"]) == 8   # all done: nothing runs again
    import eval.corrfit_dual_run as CD
    driver["monkeypatch"].setattr(CD, "main", fake_dual_main(driver["calls"], "error"))
    assert SZ.run_task("S285", ["C0"], ["T0"], ["s990005"], driver["ids"], driver["orig"], driver["out"], driver["work"], log=msgs.append) == SZ.EXIT_FAILED == 6


def test_cli_run_with_chunk_and_index_takes_the_scenes_of_that_task(driver):
    lst = driver["tmp"] / "run.txt"
    lst.write_text("".join(f"{s}\n" for s in driver["ids"]))
    argv = ["run", "--set", "S285", "--conds", "C0", "--caps", "T0", "--list", str(lst), "--chunk", "3", "--index", "1", "--orig", str(driver["orig"]), "--out", str(driver["out"]), "--work", str(driver["work"])]
    assert SZ.main(argv) == 0
    assert [Path(c["list"].strip().split("\t")[1]).name for c in driver["calls"]] == driver["ids"][3:6]          # the 4 scenes of the world: index 1 of chunk 3 is the last one
    assert SZ.main(argv[:-4] + ["--index", "5", "--orig", str(driver["orig"]), "--out", str(driver["out"]), "--work", str(driver["work"])]) == 0 and len(driver["calls"]) == len(driver["ids"][3:6])


# ------------------------------------------------------------------------------------------------------------- the budget rule of A6 item 9
def test_task_hours_sum_the_wall_seconds_of_the_named_job_only(tmp_path):
    st = tmp_path / "STATUS.md"
    st.write_text("2026-12-04T21:00:00-06:00 par_sz job par_sz_rf/100_0 set S285 conds [RF] caps [T0,T2] scenes s990000..s990009 n=5 rc=0 wall 1800s\n"
                  "2026-12-04T21:30:00-06:00 par_sz job par_sz_rf/100_1 set S285 conds [RF] caps [T0,T2] scenes s990010..s990019 n=5 rc=6 wall 5400s\n"
                  "2026-12-04T21:40:00-06:00 par_sz job par_sz_g/101_0 set S285 conds [G] caps [T0,T2] scenes a..b n=5 rc=0 g6=PASS wall 7200s\n"
                  "2026-12-04T21:45:00-06:00 par_sz job par_sz_pre/99 pre-flight rc=0 wall 900s out /x (pre/pre_sz.json)\n"
                  "2026-12-04T21:50:00-06:00 CHAIN SUBMITTED par_sz_pre=1 code /x wall 99999s\n")
    assert SZ.task_hours(st, "par_sz_rf") == 2.0 and SZ.task_hours(st, "par_sz_g") == 2.0 and SZ.task_hours(st, "par_sz_pre") == 0.25 and SZ.task_hours(st, "par_sz_vrf") == 0.0
    assert SZ.task_hours(tmp_path / "none.md", "par_sz_rf") == 0.0
    assert SZ.main(["budget", "--status", str(st), "--job", "par_sz_rf", "--max-hours", "40"]) == 0
    assert SZ.main(["budget", "--status", str(st), "--job", "par_sz_rf", "--max-hours", "2"]) == 0                  # exactly the budget is not above it
    assert SZ.main(["budget", "--status", str(st), "--job", "par_sz_rf", "--max-hours", "1.99"]) == SZ.EXIT_BUDGET == 7


# ------------------------------------------------------------------------------------------------------------- the shell text of par_sz.sbatch under a fake python
def _header(script):
    return {ln.split("=")[0][len("#SBATCH --"):]: ln.split("=", 1)[1] for ln in (SCRIPTS / script).read_text().splitlines() if ln.startswith("#SBATCH --")}


def test_every_job_header_is_cpu_only_4_cpus_24g_nice_2000_and_logs_under_par_sz():
    for script, name in (("par_sz.sbatch", "par_sz"), ("par_sz_pre.sbatch", "par_sz_pre")):
        h = _header(script)
        assert (h["account"], h["partition"], h["cpus-per-task"], h["mem"], h["nice"], h["job-name"]) == ("cpsc4900", "day", "4", "24G", "2000", name)
        assert h["output"].startswith("/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/sz/logs/") and "gres" not in h and "gpu" not in json.dumps(h).lower()
        text = (SCRIPTS / script).read_text()
        assert "OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2" in text
        code = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
        assert "par/STATUS.md" not in code and ">> $OUT/STATUS.md" in code and "OUT=${OUT:-$S/par/sz}" in code                   # the status lines go to $S/par/sz/STATUS.md, never to $S/par/STATUS.md
    assert _header("par_sz_pre.sbatch")["time"] == "01:00:00"


@pytest.fixture
def shell_world(tmp_path):
    """A local copy of par_sz.sbatch (only the P / S line and the miniconda line differ, as in the rehearsal) and a fake `python` that logs its arguments, answers `run` and `par_size_agg g6` from the
    environment and hands `plan` and `budget` to the real interpreter."""
    S, P, code = tmp_path / "S", tmp_path / "P", tmp_path / "code"
    (S / "par" / "sz" / "lists").mkdir(parents=True)
    code.mkdir()
    for d in ("pipeline", "results", "scripts"):
        (code / d).symlink_to(REPO / d)
    (code / "COMMIT").write_text("test\n")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    shim = f"""#!/bin/bash
echo "$@" >> "$FAKE_LOG"
case "$*" in
  *"eval.par_size run"*) echo "fake run"; exit ${{RUN_RC:-0}} ;;
  *"eval.par_size_agg g6"*) [ "${{G6_PRINT:-1}}" = 0 ] || echo "G6 ${{G6_STATUS:-PASS}} fake"; exit ${{G6_RC:-0}} ;;
  *) exec {PY} "$@" ;;
esac
"""
    (bindir / "python").write_text(shim)
    (bindir / "python").chmod(0o755)
    text = (SCRIPTS / "par_sz.sbatch").read_text()
    text = text.replace("P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36", f"P={P}; S={S}")
    text = text.replace("module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis", f"export PATH={bindir}:$PATH")
    script = tmp_path / "par_sz.local.sbatch"
    script.write_text(text)
    ids = [f"s99{k:04d}" for k in range(12)]
    (S / "par" / "sz" / "lists" / "S285.run.txt").write_text("".join(f"{s}\n" for s in ids))
    (S / "par" / "sz" / "lists" / "D21.run.txt").write_text("".join(f"{s}\n" for s in ids[:3]))
    log = tmp_path / "fake.log"
    log.write_text("")
    env0 = dict(os.environ, CODE=str(code), FAKE_LOG=str(log), SLURM_ARRAY_JOB_ID="77", SLURM_JOB_NAME="par_sz_rf")
    for k in ("SET", "CONDS", "CAPS", "CHUNK", "GATE", "BUDGET_JOB", "BUDGET_H", "LIST", "ORIG", "OUT", "SZ_MANIFEST", "SZ_SPLIT", "RUN_RC", "G6_RC", "G6_STATUS", "G6_PRINT", "ALLOW_V95_G", "BUDGET_RC"):
        env0.pop(k, None)

    def run(K, **env):
        e = dict(env0, SLURM_ARRAY_TASK_ID=str(K), **env)
        r = subprocess.run(["bash", str(script)], capture_output=True, text=True, env=e, timeout=120)
        return r, log.read_text(), S / "par" / "sz" / "STATUS.md"
    return {"run": run, "S": S, "ids": ids, "log": log, "tmp": tmp_path}


def test_sbatch_task_k_takes_its_chunk_and_writes_one_status_line(shell_world):
    r, log, status = shell_world["run"](1, SET="S285", CONDS="RF", CHUNK="5")
    assert r.returncode == 0, r.stdout[-400:] + r.stderr[-400:]
    run_line = [ln for ln in log.splitlines() if "eval.par_size run" in ln][0]
    ids = shell_world["ids"]
    assert f"--scenes {','.join(ids[5:10])}" in run_line and "--set S285" in run_line and "--conds RF" in run_line and "--caps T0,T2" in run_line
    S = shell_world["S"]
    assert f"--list {S}/par/sz/lists/S285.run.txt" in run_line and f"--orig {S}/par/sz/orig" in run_line and f"--out {S}/par/sz/out" in run_line and f"--work {S}/par/sz/work/77_1" in run_line
    assert "--manifest" not in run_line and "--split-json" not in run_line
    line = status.read_text().strip()
    assert "par_sz job par_sz_rf/77_1 set S285 conds [RF] caps [T0,T2] scenes s990005..s990009 n=5 rc=0 wall " in line and line.endswith("s")
    assert not (S / "par" / "STATUS.md").exists() and not (S / "par" / "sz" / "work" / "77_1").exists()               # the status goes to par/sz only; the work directory is removed
    last, _, _ = shell_world["run"](2, SET="S285", CONDS="RF", CHUNK="5")
    assert f"--scenes {','.join(ids[10:12])}" in shell_world["log"].read_text()                                      # the last task holds what is left (12 scenes, chunk 5)


def test_sbatch_every_array_index_of_the_declared_arrays_maps_to_the_scenes_of_chunk_scenes(shell_world):
    ids = shell_world["ids"]
    for K in range(0, 3):
        shell_world["run"](K, SET="S285", CONDS="RF,G", CAPS="T2", CHUNK="5")
        run_line = [ln for ln in shell_world["log"].read_text().splitlines() if "eval.par_size run" in ln][-1]
        assert f"--scenes {','.join(SZ.chunk_scenes(ids, 5, K))}" in run_line and "--conds RF,G" in run_line and "--caps T2" in run_line


def test_sbatch_past_the_end_of_the_list_does_nothing_and_succeeds(shell_world):
    r, log, status = shell_world["run"](9, SET="S285", CONDS="RF", CHUNK="5")
    assert r.returncode == 0 and "eval.par_size run" not in log and "empty wall 0s" in status.read_text() and "nothing to do" in r.stdout


def test_sbatch_without_a_run_list_fails_with_2(shell_world):
    r, log, status = shell_world["run"](0, SET="V95", CONDS="RF", CHUNK="5")
    assert r.returncode == 2 and "no run list" in r.stdout and "eval.par_size run" not in log


def test_sbatch_defaults_of_the_c0_and_dev_arrays(shell_world):
    S = shell_world["S"]
    r, log, _ = shell_world["run"](0, SET="D21", CONDS="RF,G", CHUNK="1", GATE="g6")
    run_line = [ln for ln in log.splitlines() if "eval.par_size run" in ln][0]
    assert f"--orig {S}/par/orig" in run_line and "--scenes s990000" in run_line and "--conds RF,G" in run_line                  # D21 reads the farm of amendment A5
    (S / "par" / "sz" / "lists" / "S285.c0.run.txt").write_text("s990001\ns990003\ns990004\ns990008\ns990009\n")
    r, log, _ = shell_world["run"](1, SET="S285", CONDS="C0", CHUNK="4", LIST=str(S / "par" / "sz" / "lists" / "S285.c0.run.txt"))
    assert [ln for ln in log.splitlines() if "eval.par_size run" in ln][-1].count("--scenes s990009") == 1 and "--conds C0" in log


def test_sbatch_g6_pass_is_recorded_a_stop_is_exit_3_missing_is_6_a_crash_is_7(shell_world):
    S = shell_world["S"]
    r, log, status = shell_world["run"](0, SET="D21", CONDS="RF,G", CHUNK="1", GATE="g6")
    assert r.returncode == 0 and "g6=PASS wall" in status.read_text()
    g6_line = [ln for ln in log.splitlines() if "eval.par_size_agg g6" in ln][0]
    assert "--strict" in g6_line and "--scenes s990000" in g6_line and "--caps T0,T2" in g6_line and f"--out {S}/par/sz/gates/g6_s990000_s990000.json" in g6_line
    r, _, status = shell_world["run"](1, SET="D21", CONDS="RF,G", CHUNK="1", GATE="g6", G6_STATUS="PASS_ENV_DRIFT")
    assert r.returncode == 0 and "g6=PASS_ENV_DRIFT wall" in status.read_text()
    r, _, status = shell_world["run"](2, SET="D21", CONDS="RF,G", CHUNK="1", GATE="g6", G6_STATUS="STOP", G6_RC="3")
    assert r.returncode == 3 and "rc=3 g6=STOP wall" in status.read_text().splitlines()[-1]                                      # the exit code the afterok chain depends on
    r, _, status = shell_world["run"](0, SET="D21", CONDS="RF,G", CHUNK="1", GATE="g6", G6_RC="4")
    assert r.returncode == 6
    r, _, status = shell_world["run"](0, SET="D21", CONDS="RF,G", CHUNK="1", GATE="g6", G6_RC="9")
    assert r.returncode == 7
    r, _, status = shell_world["run"](0, SET="D21", CONDS="RF,G", CHUNK="1", GATE="g6", G6_PRINT="0", G6_RC="0")
    assert r.returncode == 7 and "g6=unknown wall" in status.read_text().splitlines()[-1]                                          # a gate that exits 0 without printing a grade is never a pass
    r, _, status = shell_world["run"](0, SET="D21", CONDS="RF,G", CHUNK="1", GATE="g6", G6_STATUS="STOP", G6_RC="0")
    assert r.returncode == 3 and "rc=3 g6=STOP wall" in status.read_text().splitlines()[-1]                                        # a printed STOP is a STOP whatever the exit code said
    shell_world["log"].write_text("")
    r, log, status = shell_world["run"](0, SET="D21", CONDS="RF,G", CHUNK="1", GATE="g6", RUN_RC="6")
    assert r.returncode == 6 and "eval.par_size_agg g6" not in log                                                                 # a failed scan: no grade is asked for, the task fails


def test_sbatch_without_the_g6_switch_never_grades(shell_world):
    r, log, _ = shell_world["run"](0, SET="D21", CONDS="RF,G", CHUNK="1")
    assert r.returncode == 0 and "par_size_agg" not in log


def test_sbatch_budget_stop_ends_the_task_at_once_with_exit_7(shell_world):
    S = shell_world["S"]
    (S / "par" / "sz" / "STATUS.md").write_text("".join(f"x par_sz job par_sz_rf/5_{k} set S285 conds [RF] caps [T0,T2] scenes a..b n=5 rc=0 wall 9000s\n" for k in range(16)))      # 16 x 2.5 h = 40 h
    r, log, status = shell_world["run"](0, SET="S285", CONDS="G", CHUNK="5", BUDGET_JOB="par_sz_rf", BUDGET_H="40")
    assert r.returncode == 0 and "eval.par_size run" in log                                                                          # exactly 40 task-hours is not above the budget
    shell_world["log"].write_text("")
    with open(S / "par" / "sz" / "STATUS.md", "a") as f:
        f.write("x par_sz job par_sz_rf/5_99 set S285 conds [RF] caps [T0,T2] scenes a..b n=5 rc=0 wall 1s\n")
    r, log, status = shell_world["run"](0, SET="S285", CONDS="G", CHUNK="5", BUDGET_JOB="par_sz_rf", BUDGET_H="40")
    assert r.returncode == 7 and "eval.par_size run" not in log and "eval.par_size plan" not in log and "budget stop" in r.stdout
    assert "budget-stop wall 0s" in status.read_text().splitlines()[-1]


def test_sbatch_guards_c0_only_on_the_subset_list_and_v95_only_under_rf(shell_world):
    S = shell_world["S"]
    c0list = S / "par" / "sz" / "lists" / "S285.c0.run.txt"
    c0list.write_text("s990001\ns990003\n")
    r, log, status = shell_world["run"](0, SET="S285", CONDS="C0", CHUNK="4")
    assert r.returncode == 3 and "REFUSED" in r.stdout and "C0 subset" in r.stdout and "eval.par_size run" not in log and "rc=3 refused wall 0s" in status.read_text().splitlines()[-1]
    r, log, _ = shell_world["run"](0, SET="S285", CONDS="C0", CHUNK="4", LIST=str(c0list))
    assert r.returncode == 0 and "--scenes s990001,s990003" in log
    shell_world["log"].write_text("")
    (S / "par" / "sz" / "lists" / "V95.run.txt").write_text("s992200\ns992201\n")
    for conds, allow in (("G", None), ("RF,G", None), ("C0", None), ("C0", "1"), ("G,C0", "1")):
        r, log, _ = shell_world["run"](0, SET="V95", CONDS=conds, CHUNK="5", **({"ALLOW_V95_G": allow} if allow else {}))
        assert r.returncode == 3 and "eval.par_size run" not in log, (conds, allow, r.stdout[-200:])                        # V95 under G needs the planner's request; C0 never runs on V95
    r, log, _ = shell_world["run"](0, SET="V95", CONDS="RF", CHUNK="5")
    assert r.returncode == 0 and "--conds RF" in log
    r, log, _ = shell_world["run"](0, SET="V95", CONDS="G", CHUNK="5", ALLOW_V95_G="1")
    assert r.returncode == 0 and "--conds G" in log
    r, log, _ = shell_world["run"](0, SET="D21", CONDS="C0", CHUNK="1", CAPS="T0")
    assert r.returncode == 0 and "--conds C0" in log                                                                       # the rehearsal set may run C0


def test_sbatch_missing_list_names_the_sets_that_pre_did_not_run_and_writes_a_status_line(shell_world):
    S = shell_world["S"]
    (S / "par" / "sz" / "pre").mkdir()
    (S / "par" / "sz" / "pre" / "NOT_RUN.txt").write_text("V95\nS285\n")
    r, log, status = shell_world["run"](3, SET="V95", CONDS="RF", CHUNK="5")
    assert r.returncode == 2 and "no run list" in r.stdout and "par_sz_pre did not run: V95 S285" in r.stdout and "eval.par_size run" not in log
    assert "rc=2 no-list wall 0s" in status.read_text().splitlines()[-1]


def test_sbatch_budget_check_that_fails_itself_says_so_with_its_exit_code(shell_world):
    S = shell_world["S"]
    (S / "par" / "sz" / "STATUS.md").write_text("")
    bad = shell_world["tmp"] / "bin" / "python"
    text = bad.read_text()
    bad.write_text(text.replace('case "$*" in', 'case "$*" in\n  *"eval.par_size budget"*) exit ${BUDGET_RC:-0} ;;', 1))
    r, log, status = shell_world["run"](0, SET="S285", CONDS="G", CHUNK="5", BUDGET_JOB="par_sz_rf", BUDGET_H="40", BUDGET_RC="9")
    assert r.returncode == 7 and "exited 9" in r.stdout and "eval.par_size run" not in log
    r, log, status = shell_world["run"](0, SET="S285", CONDS="G", CHUNK="5", BUDGET_JOB="par_sz_rf", BUDGET_H="40", BUDGET_RC="0")
    assert r.returncode == 0 and "eval.par_size run" in log


@pytest.fixture
def pre_world(tmp_path):
    """A local copy of par_sz_pre.sbatch (P / S line and the miniconda line only) and a fake python that logs its arguments and the environment variable it was started with."""
    S, P, code = tmp_path / "S", tmp_path / "P", tmp_path / "code"
    (S / "par" / "sz").mkdir(parents=True)
    code.mkdir()
    (code / "COMMIT").write_text("test\n")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "python").write_text("""#!/bin/bash
echo "$@ | PYTHONDONTWRITEBYTECODE=$PYTHONDONTWRITEBYTECODE OMP=$OMP_NUM_THREADS" >> "$FAKE_LOG"
if [ -n "$NOT_RUN" ]; then mkdir -p "$OUT_DIR/pre"; printf '%s\\n' $NOT_RUN > "$OUT_DIR/pre/NOT_RUN.txt"; fi
exit ${PRE_RC:-0}
""")
    (bindir / "python").chmod(0o755)
    text = (SCRIPTS / "par_sz_pre.sbatch").read_text()
    text = text.replace("P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36", f"P={P}; S={S}")
    text = text.replace("module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis", f"export PATH={bindir}:$PATH")
    text = text.replace("cd $CODE/pipeline", "cd $CODE")
    script = tmp_path / "par_sz_pre.local.sbatch"
    script.write_text(text)
    log = tmp_path / "fake.log"
    log.write_text("")

    def run(**env):
        e = dict(os.environ, CODE=str(code), FAKE_LOG=str(log), OUT_DIR=str(S / "par" / "sz"), SLURM_JOB_ID="55")
        for k in ("RECIPE_POLICY", "PRE_RC", "NOT_RUN", "OUT"):
            e.pop(k, None)
        e.update(env)
        r = subprocess.run(["bash", str(script)], capture_output=True, text=True, env=e, timeout=60)
        return r, log.read_text(), S / "par" / "sz" / "STATUS.md"
    return run


def test_pre_sbatch_hands_the_exit_code_of_the_preflight_to_the_chain_and_writes_its_status_line(pre_world):
    for rc in (0, 2, 4, 5):
        r, log, status = pre_world(PRE_RC=str(rc))
        assert r.returncode == rc, (rc, r.stdout, r.stderr)                                                           # the afterok chain depends on this exit code
        assert f"par_sz job par_sz_pre/55 pre-flight rc={rc} wall " in status.read_text().splitlines()[-1]
    r, log, status = pre_world(PRE_RC="0", NOT_RUN="S285")
    assert r.returncode == 0 and "rc=0 not_run=S285, wall " in status.read_text().splitlines()[-1]                      # a not-run set is on the status line
    assert "par_sz_pre/55" in status.read_text() and not (status.parent.parent / "STATUS.md").exists()                    # $S/par/sz/STATUS.md, never $S/par/STATUS.md


def test_pre_sbatch_defaults_to_the_strict_policy_passes_v1only_on_and_stops_python_writing_bytecode(pre_world):
    r, log, _ = pre_world()
    assert "par_size pre --out" in log and "--recipe-policy strict" in log and "PYTHONDONTWRITEBYTECODE=1 OMP=2" in log
    r2, log2, _ = pre_world(RECIPE_POLICY="v1only")
    assert "--recipe-policy v1only" in log2 and "--s-root" in log2 and "--p-root" in log2


# ------------------------------------------------------------------------------------------------------------- the chain
S_CLUSTER = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
CODE_DIR = f"{S_CLUSTER}/par/code_0123abcd"
NAMES = ["par_sz_pre", "par_sz_dev", "par_sz_rf", "par_sz_c0", "par_sz_g", "par_sz_vrf"]


def _fake_ssh(tmp_path, sacct_out="par_cons|RUNNING", deployed="deployed"):
    bindir = tmp_path / "fakebin"
    bindir.mkdir()
    log = tmp_path / "ssh_log.txt"
    script = """#!/bin/bash
cmd="${@: -1}"
printf '%s\\n' "$cmd" >> @LOG@
case "$cmd" in
  *"sbatch --parsable"*) n=$(( $(cat @CNT@ 2>/dev/null || echo 1000) + 1 )); echo $n > @CNT@; echo $n ;;
  *"sacct -j"*) echo '@SACCT@' ;;
  *"echo deployed"*) echo '@DEPLOYED@' ;;
  *) : ;;
esac
exit 0
""".replace("@LOG@", str(log)).replace("@CNT@", str(tmp_path / "counter")).replace("@SACCT@", sacct_out).replace("@DEPLOYED@", deployed)
    (bindir / "ssh").write_text(script)
    (bindir / "ssh").chmod((bindir / "ssh").stat().st_mode | stat.S_IEXEC)
    return dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}", PAR_LOCK=str(tmp_path / "lock"), PAR_JITTER_MS="0"), log


def _plans(stderr):
    return [[c.strip() for c in ln[len("[plan] "):].split("|")] for ln in stderr.splitlines() if ln.startswith("[plan] ")]


def test_chain_dry_run_prints_every_command_and_one_plan_line_per_job_and_never_calls_ssh(tmp_path):
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "ssh").write_text(f"#!/bin/bash\ntouch {tmp_path / 'ssh_was_called'}\nexit 1\n")
    (fake / "ssh").chmod((fake / "ssh").stat().st_mode | stat.S_IEXEC)
    env = dict(os.environ, PATH=f"{fake}:{os.environ['PATH']}")
    r = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--dry-run", "--after", "35756701", CODE_DIR], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0 and not (tmp_path / "ssh_was_called").exists(), r.stderr[-500:]
    plans = _plans(r.stderr)
    assert [p[0] for p in plans] == NAMES
    got = {p[0]: p[1:] for p in plans}
    assert [got[n][0] for n in NAMES] == ["array none", "array 0-20%16", "array 0-56%16", "array 0-3%16", "array 0-28%16", "array 0-18%16"]
    assert all(v[1] == "4 CPU / 24G" and v[4] == "nice 2000" for v in got.values())                                                  # 4 CPUs, 24 GB, nice 2000 for every job
    assert {n: v[2] for n, v in got.items()} == {"par_sz_pre": "--time 01:00:00", "par_sz_dev": "--time 00:30:00", "par_sz_rf": "--time 01:20:00", "par_sz_c0": "--time 01:20:00", "par_sz_g": "--time 01:20:00",
                                                  "par_sz_vrf": "--time 01:20:00"}
    assert {n: v[5] for n, v in got.items()} == {"par_sz_pre": "afterany 35756701", "par_sz_dev": "afterok DRY_par_sz_pre", "par_sz_rf": "afterok DRY_par_sz_dev", "par_sz_c0": "afterany DRY_par_sz_rf, afterok DRY_par_sz_dev",
                                                  "par_sz_g": "afterany DRY_par_sz_c0, afterok DRY_par_sz_dev", "par_sz_vrf": "afterany DRY_par_sz_g, afterok DRY_par_sz_dev"}
    cmds = {ln.split("--job-name=")[1].split()[0]: ln for ln in r.stderr.splitlines() if ln.startswith("[dry-run] ssh bouchet ") and "--job-name=" in ln}
    assert list(cmds) == NAMES and all("--kill-on-invalid-dep=yes" in c and "--export=ALL" in c and "--parsable" in c for c in cmds.values())
    deps = {n: cmds[n].split("--dependency=")[1].split()[0] for n in cmds}
    assert deps == {"par_sz_pre": "afterany:35756701", "par_sz_dev": "afterok:DRY_par_sz_pre", "par_sz_rf": "afterok:DRY_par_sz_dev", "par_sz_c0": "afterany:DRY_par_sz_rf,afterok:DRY_par_sz_dev",
                    "par_sz_g": "afterany:DRY_par_sz_c0,afterok:DRY_par_sz_dev", "par_sz_vrf": "afterany:DRY_par_sz_g,afterok:DRY_par_sz_dev"}
    # A6 item 6: a G6 STOP (dev fails) must cancel every later array: each later array carries afterok of the dev array, and afterany alone would start behind a cancelled par_sz_rf
    assert all("afterok:DRY_par_sz_dev" in deps[n] for n in ("par_sz_rf", "par_sz_c0", "par_sz_g", "par_sz_vrf")) and "afterok" not in deps["par_sz_pre"]
    assert f"--array=0-20%16" in cmds["par_sz_dev"] and "--array=0-56%16" in cmds["par_sz_rf"] and "--array=0-3%16" in cmds["par_sz_c0"] and "--array=0-28%16" in cmds["par_sz_g"] and "--array=0-18%16" in cmds["par_sz_vrf"]
    assert "--array" not in cmds["par_sz_pre"] and "par_sz_pre.sbatch" in cmds["par_sz_pre"] and all("par_sz.sbatch" in cmds[n] for n in NAMES[1:])
    out = f"OUT={S_CLUSTER}/par/sz"
    assert all(out in c and f"CODE={CODE_DIR}" in c for c in cmds.values()) and not any("--gres" in c or "gpu" in c.lower() or "par/STATUS" in c for c in cmds.values())
    assert "SET=D21 CONDS=RF,G CAPS=T0,T2 CHUNK=1 GATE=g6" in cmds["par_sz_dev"] and "SET=S285 CONDS=RF CAPS=T0,T2 CHUNK=5" in cmds["par_sz_rf"] and "SET=V95 CONDS=RF CAPS=T0,T2 CHUNK=5" in cmds["par_sz_vrf"]
    assert f"SET=S285 CONDS=C0 CAPS=T0,T2 CHUNK=4 LIST={S_CLUSTER}/par/sz/lists/S285.c0.run.txt" in cmds["par_sz_c0"] and "SET=S285 CONDS=G CAPS=T0,T2 CHUNK=10" in cmds["par_sz_g"]
    assert all("BUDGET_JOB=par_sz_rf BUDGET_H=40" in cmds[n] for n in ("par_sz_c0", "par_sz_g", "par_sz_vrf")) and not any("BUDGET" in cmds[n] for n in ("par_sz_pre", "par_sz_dev", "par_sz_rf"))
    wait = "state-of-work-and-fixes/scripts/tools/cluster_wait.sh"
    first = r.stdout.split("FIRST DELIVERY")[1].splitlines()[1]
    rest = r.stdout.split("for the REST")[1].splitlines() if "for the REST" in r.stdout else r.stdout.split("the REST")[1].splitlines()
    assert f"{wait} --chain DRY_par_sz_pre,DRY_par_sz_dev,DRY_par_sz_rf --max-minutes 115" in first
    assert any(f"{wait} --chain DRY_par_sz_c0,DRY_par_sz_g,DRY_par_sz_vrf --max-minutes 115" in ln for ln in rest)
    assert r.stdout.count("ONE background wait") == 2
    bad = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--dry-run", "/tmp/not_a_code_dir"], capture_output=True, text=True, env=env, timeout=60)
    assert bad.returncode == 64 and not (tmp_path / "ssh_was_called").exists()


def test_chain_without_after_starts_the_first_job_without_a_dependency_and_bad_ids_are_usage_errors(tmp_path):
    env, log = _fake_ssh(tmp_path)
    r = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--dry-run", CODE_DIR], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0 and not log.exists()
    assert _plans(r.stderr)[0][-1] == "first"
    first_cmd = [ln for ln in r.stderr.splitlines() if ln.startswith("[dry-run]") and "--job-name=par_sz_pre" in ln][0]
    assert "--dependency" not in first_cmd and "--kill-on-invalid-dep" not in first_cmd
    for args in (["--after", "abc", CODE_DIR], ["--after", CODE_DIR], ["--after=", CODE_DIR], ["--after=12x", CODE_DIR], ["--after", "", CODE_DIR]):
        b = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--dry-run"] + args, capture_output=True, text=True, env=env, timeout=60)
        assert b.returncode == 64, (args, b.stderr)                                                                                 # never a silent start without the dependency
    missing = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--dry-run", CODE_DIR, "--after"], capture_output=True, text=True, env=env, timeout=60)
    assert missing.returncode == 64 and "needs a job id" in missing.stderr and not log.exists()
    unknown = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--dry-run", "--nope", CODE_DIR], capture_output=True, text=True, env=env, timeout=60)
    assert unknown.returncode == 64


def test_chain_real_path_checks_the_deploy_and_the_job_then_submits_in_order(tmp_path):
    env, log = _fake_ssh(tmp_path)
    r = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--after", "35756701", CODE_DIR], capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    calls = [(ln.split("--job-name=")[1].split()[0], ln.split("--dependency=")[1].split()[0] if "--dependency=" in ln else None) for ln in log.read_text().splitlines() if "sbatch --parsable" in ln]
    assert calls == [("par_sz_pre", "afterany:35756701"), ("par_sz_dev", "afterok:1001"), ("par_sz_rf", "afterok:1002"), ("par_sz_c0", "afterany:1003,afterok:1002"), ("par_sz_g", "afterany:1004,afterok:1002"),
                     ("par_sz_vrf", "afterany:1005,afterok:1002")]
    text = log.read_text()
    assert "sacct -j 35756701" in text and f"mkdir -p {S_CLUSTER}/par/sz/logs" in text and f"{CODE_DIR}/pipeline/eval/par_size_g6_ref.csv" in text
    assert text.index("sacct -j") < text.index("sbatch --parsable") and text.index("echo deployed") < text.index("sbatch --parsable") and text.index("mkdir -p") < text.index("sbatch --parsable")
    assert "lowring/lists/plates21.txt" in text and "volseg/lists/all.txt" in text and "par/orig/T0/scans" in text and "par/orig/T2/scans" in text           # what the pre-flight and the rehearsal read
    assert f"CHAIN SUBMITTED par_sz_pre=1001(afterany 35756701) par_sz_dev=1002 par_sz_rf=1003 par_sz_c0=1004 par_sz_g=1005 par_sz_vrf=1006 code {CODE_DIR}" in text and f"{S_CLUSTER}/par/sz/STATUS.md" in text.splitlines()[-1]
    assert "cluster_wait.sh --chain 1001,1002,1003 --max-minutes 115" in r.stdout and "cluster_wait.sh --chain 1004,1005,1006 --max-minutes 115" in r.stdout
    assert f"{S_CLUSTER}/par/STATUS.md" not in text


def test_chain_real_path_stops_before_any_submission_when_the_deploy_or_the_job_is_wrong(tmp_path):
    env, log = _fake_ssh(tmp_path, deployed="")
    r = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--after", "35756701", CODE_DIR], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 1 and "does not hold the par_size files" in r.stderr and "sbatch --parsable" not in log.read_text()
    (tmp_path / "b").mkdir()
    env2, log2 = _fake_ssh(tmp_path / "b", sacct_out="")
    r2 = subprocess.run(["bash", str(SCRIPTS / "par_sz_chain.sh"), "--after", "35756701", CODE_DIR], capture_output=True, text=True, env=env2, timeout=60)
    assert r2.returncode == 1 and "unknown to sacct" in r2.stderr and "sbatch --parsable" not in log2.read_text()
