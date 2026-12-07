"""Tests of part 3 of eval.c2_arms: the roots file, the loader, the commands layout / identity / score / tables / verify-rows with their refusals, the joined rows, the sensitivity rows, the calorie read-outs.

Synthetic roots are written to tmp_path in the layout of the sealed run (chain roots BASE/<name>/score and runs/FROZEN1/<set>, replay outputs TV/<name> with the tv.sha256 that eval.c2_threevol writes); the
development tests (bottom of the file) read results/ of the first sealed set and of the validation plates only to reproduce numbers that committed files already hold and print nothing.  Nothing of the
second sealed set is read.  The synthetic scene ids are t000 ...; the seal is a synthetic file with the schema of the seal."""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from eval import c2_arms as C  # noqa: E402
from eval import c2_threevol as C2TV  # noqa: E402
from eval import frozen_score as FS  # noqa: E402

PRIOR_PATH = ROOT / "results" / "fullplates" / "thin" / "prior_table.csv"
B = 200
ITEM_HEAD = ["arm", "scene", "gid", "true_name", "V_g", "convexity", "convex", "family", "family_fresh", "mesh_in_old_pool", "recipe", "variant", "found", "row_item", "V_hat", "ape", "signed", "pred_name", "exact", "price",
             "true_kcal", "pred_kcal", "k_ape", "mass_suspect", "volume_source", "identity_exact"]
SCENE_HEAD = ["arm", "scene", "status", "failure_reason", "n_items", "extras", "absorbed", "extra_vol_share", "tot_v_ape", "tot_v_sgn", "tot_k_ape", "tot_k_sgn", "kcal_ok", "any_mass_suspect", "kcal_pop", "missed_share",
              "runtime_s", "n_scored", "recipe"]
TV_HEAD = ["scene", "chain_item_id", "item_name", "v_stock", "v_carve", "v_plane", "v_env", "footprint_cm2", "height_med_mm", "gate_path", "carve_available", "identity_pass", "identity_conflict", "inputs_ok", "row_status",
           "cell_status", "root_tag"]
KCAL_PER_ML = {"rice": 1.3, "tortilla chips": 5.0, "soup": 0.5, "gravy": 1.0, "stew": 1.0}
PER100 = {"rice": 130.0, "tortilla chips": 500.0, "soup": 50.0, "gravy": 100.0}


def blend(vp, vc):
    return math.exp(0.75 * math.log(max(vp, 1.0)) + 0.25 * math.log(max(vc, 1.0)))


# ------------------------------------------------------------------------------------------------------------------------------ a synthetic sealed layout
class World:
    """The truth shared by every capture of a plate set: plate i holds rice (gid 1), a tortilla chip (gid 2; plates with i % 4 != 1) or a soup (gid 2), a gravy that is a kept item and no row (an extra) and, in every third
    plate, a truth item the chain never finds (gid 3).  Plate t001 is a crashed cell.  Even plates are on the plane path, odd plates on the carve path.  The chip's volume is ten times the cap, so the cap binds on it."""

    def __init__(self, n: int = 36, seed: int = 3):
        from eval import fullplates_thin as FT
        cls, t, H, L = C.load_prior(PRIOR_PATH).lookup(["tortilla chips"], C.CAP_VARIANT)
        self.t, self.H, self.L = float(t[0]), float(H[0]), float(L[0])
        self.A, self.h = 0.5 * self.L ** 2 / 100.0, 0.5 * self.H
        self.cap = self.A * self.t / 10.0
        rng = np.random.default_rng(seed)
        self.scenes = [f"t{i:03d}" for i in range(n)]
        self.crashed = {"t001"}
        self.truth = {}
        for i, sc in enumerate(self.scenes):
            second = ("tortilla chips", self.cap * rng.uniform(0.8, 1.2), "famA") if i % 4 != 1 else ("soup", rng.uniform(40, 90), "famB")
            tr = [(1, "rice", rng.uniform(30, 80), "famA"), (2, *second)]
            if i % 3 == 0:
                tr.append((3, "stew", 25.0, "famB"))
            self.truth[sc] = tr
        del FT

    def capture(self, k: int) -> dict:
        rng = np.random.default_rng(1000 + k)
        out = {}
        for i, sc in enumerate(self.scenes):
            path = "plane" if i % 2 == 0 else "carve"
            if sc in self.crashed:
                out[sc] = {"status": "pipeline_failure", "kept": [], "path": path}
                continue
            kept = []
            for cid, (gid, name, vg, fam) in enumerate(self.truth[sc][:2], start=1):
                chips = name == "tortilla chips"
                vs = 10 * self.cap if chips else vg * rng.uniform(0.7, 1.3)
                vc, vp = vs * rng.uniform(0.8, 1.2), vs * rng.uniform(0.8, 1.2)
                kept.append(dict(id=cid, name=name, vs=vs, vc=vc, vp=vp, ve=(vs if path == "plane" else vp * 1.05), A=(self.A if chips else 20.0), h=(self.h if chips else 10.0), row=gid))
            kept.append(dict(id=3, name="gravy", vs=10.0, vc=11.0, vp=12.0, ve=(10.0 if path == "plane" else 12.6), A=5.0, h=3.0, row=None))
            out[sc] = {"status": "ok", "kept": kept, "path": path}
        return out


def write_root(base: Path, tvb: Path, name: str, w: World, k: int, replay: bool = True, break_plates: int = 0, gt: bool = False) -> None:
    """One root in the sealed layout.  break_plates: the replay's v_stock of the first kept item of that many plates is changed by half (the published rows stay)."""
    cap = w.capture(k)
    root = Path(base) / name
    sd = root / "score"
    sd.mkdir(parents=True)
    irows, srows, tvrows, runs = [], [], [], {}
    broken = 0
    for sc in w.scenes:
        c = cap[sc]
        kept, tr = c["kept"], w.truth[sc]
        vs_of = {x["id"]: x["vs"] for x in kept}
        rowmap = {x["row"]: x["id"] for x in kept if x["row"] is not None}                  # the gravy (kept item 3) is no row: the truth item of gid 3 is missed
        total = sum(vs_of.values())
        true_total = sum(t[2] for t in tr)
        crashed = c["status"] == "pipeline_failure"
        for gid, tname, vg, fam in tr:
            found = (not crashed) and gid in rowmap
            vh = vs_of[rowmap[gid]] if found else 0.0
            tk = 2.0 * vg
            pk = KCAL_PER_ML[tname] * vh if found else 0.0
            for arm, vv in (("FROZEN1", vh), ("BASE", vh * 1.05)):
                irows.append([arm, sc, gid, tname, vg, 0.9, "True", fam, "True" if fam == "famA" else "False", "False", "v1", "iphone_v2", int(found), (rowmap[gid] if found else ""), vv, 100 * abs(vv / vg - 1), 100 * (vv / vg - 1),
                              tname if found else "", int(found), 1, tk, pk, (100 * abs(pk / tk - 1) if found else 100.0), 0, "mesh", True])
        ta, ts = (100.0, -100.0) if crashed else (100 * abs(total / true_total - 1), 100 * (total / true_total - 1))
        for arm in ("FROZEN1", "BASE"):
            srows.append([arm, sc, c["status"], "", len(kept), (0 if crashed else 1), 0, 0.0, ta, ts, 0.0, 0.0, 1, 0, (0 if crashed else 1), 0.0, 1.0, len(tr), "v1"])
        if not crashed:
            for x in kept:
                vs = x["vs"] * (1.5 if (x["id"] == 1 and broken < break_plates) else 1.0)
                tvrows.append([sc, x["id"], x["name"], vs, x["vc"], x["vp"], x["ve"], x["A"], x["h"], c["path"], True, True, False, True, "ok", "ok", name])
            broken += 1 if broken < break_plates else 0
        runs[sc] = {"status": c["status"], "error": "boom"} if crashed else {"status": "ok", "items": [
            {"id": x["id"], "name": x["name"], "kind": "food", "kcal": KCAL_PER_ML[x["name"]] * x["vs"], "mass_g": 1.1 * x["vs"], "volume_ml": x["vs"], "volume_pipeline_ml": x["vs"], "mass_volume_ml": 1.1 * x["vs"],
             "volume_envelope_ml": x["ve"], "footprint_cm2": x["A"], "height_mm": x["h"], "nutrition_per_100g": {"kcal": PER100[x["name"]]}, "nutrition_provenance": {"kind": "table"}} for x in kept]}
    pd.DataFrame(irows, columns=ITEM_HEAD).to_csv(sd / "rows_items.csv", index=False)
    pd.DataFrame(srows, columns=SCENE_HEAD).to_csv(sd / "rows_scenes.csv", index=False)
    it = pd.DataFrame(irows, columns=ITEM_HEAD)
    f1 = it[it["arm"] == "FROZEN1"]
    sc1 = pd.DataFrame(srows, columns=SCENE_HEAD)
    sc1 = sc1[sc1["arm"] == "FROZEN1"]
    fnd = f1[f1["found"] == 1]
    pub = {"absolute": {"FROZEN1": {"median_ape": [float(np.median(f1["ape"].where(f1["found"] == 1, 100.0))), 0, 0], "median_signed_found": [float(np.median(fnd["signed"])), 0, 0],
                                    "per_scan_volume_ape": [float(np.median(sc1["tot_v_ape"])), 0, 0]}},
           "hypotheses": {h: {"label": "SUPPORTED", "point": -4.0, "lo": -6.0, "hi": -2.0} for h in ("H1", "H2", "H3a", "H4", "H5")}, "contrasts": {"C1": {"median_ape": [1.0, 0.5, 1.5]}}}
    (sd / "summary.json").write_text(json.dumps(pub))
    for sc, j in runs.items():
        d = root / "runs" / "FROZEN1" / "set1"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{sc}.json").write_text(json.dumps(j))
    (sd / "rows.sha256").write_text(FS.hash_run_tree(root) + "  runs/\n")
    if replay:
        tv = Path(tvb) / name
        tv.mkdir(parents=True)
        pd.DataFrame(tvrows, columns=TV_HEAD).to_csv(tv / "rows.csv", index=False)
        (tv / "manifest.json").write_text(json.dumps({"rows": len(tvrows), "rows_expected_from_chain": len(tvrows), "sealed_mode": {"exit": {"case": "all_identity_passed", "code": 0, "registered_identity_failures": 0, "other_identity_failures": 0, "blocking": False}}}))
        C2TV.write_record(tv)
    if gt:
        for sc in w.scenes:
            d = Path(base).parent / "scans" / sc
            d.mkdir(parents=True, exist_ok=True)
            (d / "gt.json").write_text(json.dumps({"items": [{"id": g, "asset_id": f"asset_{sc}_{g}", "mass_g": 100.0 * g, "name": n, "volume_ml": v, "kcal": 2.0 * v} for g, n, v, _ in w.truth[sc]]}))


ROOT_CAPTURES = {"main": 0, "v3b_nom": 1, "v3b_high": 4, "rep2": 2, "rep3": 3}


def build_all(tmp: Path, w: World, names=None, no_replay=(), break_plates: dict | None = None) -> dict:
    base, tvb = Path(tmp) / "base", Path(tmp) / "tv"
    for n in (names or list(ROOT_CAPTURES)):
        write_root(base, tvb, n, w, ROOT_CAPTURES[n], replay=(n not in no_replay and n != "e2only"), break_plates=(break_plates or {}).get(n, 0), gt=(n == "main"))
    sl = Path(tmp) / "scenes.txt"
    sl.write_text("".join(f"set1\t{Path(tmp) / 'scans' / sc}\n" for sc in w.scenes))
    spec = C.layout(base, tvb, scene_list=sl, no_replay=no_replay)
    rj = Path(tmp) / "roots.json"
    rj.write_text(json.dumps(spec))
    seal = Path(tmp) / "SEAL2.json"
    seal.write_text(json.dumps({"files": {"x": "0"}, "lists": {"l": "0"}, "scene_ids": w.scenes, "scene_list_sha256": "0", "meta_sha256": "0", "commit": "abc123def456"}))
    first, hold = Path(tmp) / "first.json", Path(tmp) / "hold.txt"
    first.write_text(json.dumps({"hypotheses": {h: {"label": "SUPPORTED", "point": -5.0, "lo": -7.0, "hi": -3.0} for h in ("H1", "H2", "H3a", "H4", "H5")}}))
    hold.write_text("famB\n")
    return {"base": base, "tvb": tvb, "roots_json": rj, "roots": C.load_roots_file(rj), "seal": seal, "first": first, "hold": hold, "scene_list": sl, "tmp": Path(tmp)}


def quiet(*a, **k):
    return None


@pytest.fixture(scope="module")
def world():
    return World()


@pytest.fixture(scope="module")
def happy(tmp_path_factory, world):
    """The whole sealed flow on synthetic roots: identity of every root that has a replay, then one score."""
    env = build_all(tmp_path_factory.mktemp("sealed"), world)
    ident, out = env["tmp"] / "ident", env["tmp"] / "out"
    lines = []
    C.run_identity(env["roots"], ident, PRIOR_PATH, env["seal"], log=lines.append)
    summary = C.run_score(env["roots"], ident, out, PRIOR_PATH, env["first"], env["hold"], env["seal"], B=B, n_seeds=2, log=quiet)
    return {**env, "ident": ident, "out": out, "summary": summary, "identity_lines": lines, "world": world}


# ------------------------------------------------------------------------------------------------------------------------------ layout, roots file, scene list
def test_layout_lists_the_roots_that_exist_with_their_replay_and_reads_no_data(tmp_path):
    base = tmp_path / "base"
    for n in ("main", "rep2", "s9", "v3b_nom"):
        (base / n / "score").mkdir(parents=True)
        (base / n / "score" / "rows_items.csv").write_text("not read")
    (base / "rep3" / "score").mkdir(parents=True)                                                  # no rows_items.csv: not a root
    spec = C.layout(base, scene_list=tmp_path / "l.txt", no_replay=("rep2",))
    assert set(spec) == {"main", "rep2", "s9", "v3b_nom"}
    assert spec["main"]["role"] == "main" and spec["v3b_nom"]["role"] == "sensor_nom"
    assert spec["main"]["tv_root"] == str(tmp_path / "tv" / "main")                              # TV_BASE = dirname(BASE)/tv (DECISIONS_2 A2)
    assert "tv_root" not in spec["s9"] and "scene_list" not in spec["s9"]                          # s9 and e2only get no replay and no volume arm
    assert "tv_root" not in spec["rep2"] and spec["rep2"]["role"] == "rep2"                       # declared not completed
    assert spec["main"]["scene_list"] == str(tmp_path / "l.txt") and spec["main"]["runs_dir"] == str(base / "main" / "runs" / "FROZEN1")


def test_layout_takes_tv_base_from_the_environment_and_the_command_refuses_to_overwrite(tmp_path, monkeypatch, capsys):
    base = tmp_path / "base"
    (base / "main" / "score").mkdir(parents=True)
    (base / "main" / "score" / "rows_items.csv").write_text("x")
    monkeypatch.setenv("TV_BASE", str(tmp_path / "elsewhere"))
    out = tmp_path / "roots.json"
    assert C.main(["layout", "--base", str(base), "--out", str(out)]) == 0
    assert json.loads(out.read_text())["main"]["tv_root"] == str(tmp_path / "elsewhere" / "main")
    assert "not found under" in capsys.readouterr().out
    assert C.main(["layout", "--base", str(base), "--out", str(out)]) == 1                         # the roots file is the launcher's record: never overwritten
    assert "REFUSED" in capsys.readouterr().err


def test_scene_list_reads_both_formats_and_refuses_a_repeated_scene(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("s1\ns2 extra words\n\n")
    assert C.read_scene_list(p) == ["s1", "s2"]
    p.write_text("set1\t/x/y/s1\nset2\t/x/y/s2\n")
    assert C.read_scene_list(p) == ["s1", "s2"]
    p.write_text("s1\ns1\n")
    with pytest.raises(C.Refused, match="twice"):
        C.read_scene_list(p)


def test_roots_file_refuses_an_unknown_role_a_missing_score_dir_and_two_roots_of_one_role(tmp_path):
    def load(d):
        p = tmp_path / "r.json"
        p.write_text(json.dumps(d))
        return C.load_roots_file(p)
    with pytest.raises(C.Refused, match="unknown role"):
        load({"x": {"role": "nonsense", "score_dir": "d"}})
    with pytest.raises(C.Refused, match="no score_dir"):
        load({"main": {}})
    with pytest.raises(C.Refused, match="same role"):
        load({"main": {"score_dir": "a"}, "again": {"role": "main", "score_dir": "b"}})
    r = load({"main": {"score_dir": "a", "tv_root": "/t/main"}})["main"]
    assert r["tv_rows"] == "/t/main/rows.csv" and r["tv_manifest"] == "/t/main/manifest.json" and r["tv_record"] == "/t/main/tv.sha256"


# ------------------------------------------------------------------------------------------------------------------------------ verify-rows
def test_verify_rows_passes_on_untouched_roots_and_names_what_is_wrong_otherwise(tmp_path, world, capsys):
    env = build_all(tmp_path, world, names=["main", "rep2"])
    assert C.main(["verify-rows", "--roots", str(env["roots_json"])]) == 0
    assert "main: tv_sha256 verified" in capsys.readouterr().out
    rows = env["tvb"] / "main" / "rows.csv"
    rows.write_text(rows.read_text() + " ")                                                        # one byte appended to a replay row file
    assert C.main(["verify-rows", "--roots", str(env["roots_json"])]) == 1
    assert "main: tv_sha256 FAILS" in capsys.readouterr().out and "does not hash to the record" in "".join(C.verify_tv(env["tvb"] / "main"))
    (env["tvb"] / "rep2" / "tv.sha256").unlink()
    assert any("does not exist" in p for p in C.verify_tv(env["tvb"] / "rep2"))
    run = next((env["base"] / "rep2" / "runs").rglob("t000.json"))                                   # the chain root's run tree changed after rows.sha256 was written
    run.write_text(run.read_text() + " ")
    assert any("rows.sha256 says" in p for p in C.verify_rows_sha(env["base"] / "rep2", env["base"] / "rep2" / "score"))
    assert C.main(["verify-rows", "--roots", str(env["roots_json"])]) == 1


# ------------------------------------------------------------------------------------------------------------------------------ identity (stage 1)
def test_identity_writes_one_record_per_root_with_a_replay_and_prints_status_and_ids_only(happy):
    ident = sorted(p.name for p in happy["ident"].glob("*.json"))
    assert ident == ["identity_main.json", "identity_rep2.json", "identity_rep3.json", "identity_v3b_high.json", "identity_v3b_nom.json"]
    lines = "\n".join(happy["identity_lines"])
    assert lines.count("PASSED") == 5 and "FAILED" not in lines and "R0 median" not in lines and not re.search(r"\d+\.\d+", lines)      # no volume, no error, no name
    text = lines + "".join(p.read_text() for p in happy["ident"].glob("*.json"))
    for token in ("T2", "CV", "C1", "C2", "V_C", "V_T2"):
        assert token not in text, token
    doc = json.loads((happy["ident"] / "identity_main.json").read_text())
    rec = doc["record"]
    assert rec["status"] == "PASSED" and rec["passed"] is True and rec["plates"] == 36 and (rec["limit_pass"], rec["limit_fallback"]) == (0, 3) and rec["r0_median"]["abs_diff"] <= 1e-9 and rec["k_on_fallback"] == 0
    assert doc["inputs"]["rows_items.csv"] and doc["inputs"]["tv_rows"] and doc["modules"]["prior_sha256"] == C.PRIOR_SHA256 and doc["seal"]["scenes_in_seal"] == 36 and doc["sealed_mode_exit"]["present"] is True and doc["sealed_mode_exit"]["code"] == 0


def test_identity_refuses_to_overwrite_a_record_and_a_replay_whose_record_does_not_verify_before_reading_a_row(tmp_path, world, monkeypatch):
    env = build_all(tmp_path, world, names=["main"])
    C.run_identity(env["roots"], tmp_path / "id1", PRIOR_PATH, log=quiet)
    with pytest.raises(C.Refused, match="exists"):
        C.run_identity(env["roots"], tmp_path / "id1", PRIOR_PATH, log=quiet)
    rows = env["tvb"] / "main" / "rows.csv"
    rows.write_text(rows.read_text() + " ")
    monkeypatch.setattr(C, "typed_replay", lambda *a, **k: pytest.fail("a replay row was read although the record does not verify"))
    assert C.run_identity(env["roots"], tmp_path / "id2", PRIOR_PATH, log=quiet) == {}                # DECISIONS_10 item 1: that root's replay did not complete (no refusal); no replay row was read
    assert json.loads((tmp_path / "id2" / "NO_REPLAY.json").read_text())["roots"]["main"]["replay_not_completed"]["tv_sha256"]


def test_a_root_with_failing_plates_between_the_two_limits_proceeds_with_the_fallback_and_score_needs_no_option(tmp_path, world, capsys):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"], break_plates={"rep2": 1})        # n = 36: pass limit 0, fallback limit 3
    assert C.main(["identity", "--roots", str(env["roots_json"]), "--out", str(tmp_path / "id"), "--prior", str(PRIOR_PATH)]) == 2
    out = capsys.readouterr().out
    assert "identity rep2: FAILED stage 1, proceeds with 1 plate on the fallback; failing plates: t" in out and out.count("PASSED") == 3 and not re.search(r"\d+\.\d+", out)
    rec = json.loads((tmp_path / "id" / "identity_rep2.json").read_text())["record"]
    assert rec["status"] == "FALLBACK" and rec["plates_failing"] == 1 and rec["k_on_fallback"] == 1 and rec["above_pass_limit"] is True and rec["above_fallback_limit"] is False
    assert rec["r0_median"]["equal"] is True and rec["passed"] is False and len(rec["failing_items"]) >= 1
    s = C.run_score(env["roots"], tmp_path / "id", tmp_path / "out", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet)
    assert s["stage1"]["rep2"]["status"] == "FALLBACK" and s["stage1"]["main"]["status"] == "PASSED" and s["deviations"] == [] and s["roots"]["rep2"]["facts"]["fallback_found_items"] >= 1
    assert "rep2" in s["roots"] and s["hypotheses"]["HA5"]["label"] in ("SUPPORTED", "NOT SHOWN", "REVERSED")                      # a root that proceeds with the fallback is scored
    argv = ["score", "--roots", "r", "--identity", "i", "--out", "o", "--prior", "p", "--first-test", "f"]
    with pytest.raises(SystemExit):
        C.build_parser().parse_args(argv + ["--accept-fallback", "main"])                         # the option is gone (DECISIONS_5 item 8)
    assert C.build_parser().parse_args(argv + ["--repair-record", "x"]).repair_record == Path("x")


def test_a_root_with_more_failing_plates_than_the_fallback_limit_or_a_differing_median_is_not_tested(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"], break_plates={"rep2": 4, "v3b_nom": 3})     # rep2: 4 > 3; v3b_nom: 3 = the fallback limit
    sj = env["base"] / "rep3" / "score" / "summary.json"
    d = json.loads(sj.read_text())
    d["absolute"]["FROZEN1"]["median_ape"][0] += 0.5                                               # the published median of rep3 is not the one its rows give
    sj.write_text(json.dumps(d))
    res = C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    assert [res[n]["status"] for n in ("main", "v3b_nom", "rep2", "rep3")] == ["PASSED", "FALLBACK", "NOT TESTED", "NOT TESTED"]
    assert res["rep3"]["r0_median"]["equal"] is False and res["rep3"]["plates_failing"] == 0 and res["rep2"]["above_fallback_limit"] is True
    assert res["rep2"]["plates_failing"] == 4 and res["rep2"]["k_on_fallback"] == 0 and res["v3b_nom"]["k_on_fallback"] == 3 and res["main"]["k_on_fallback"] == 0     # k counts only the plates of a root that PROCEEDS with the fallback (S13)
    s = C.run_score(env["roots"], tmp_path / "id", tmp_path / "out", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet)
    assert s["hypotheses"]["HA5"]["label"] == "NOT TESTED" and "D6" in s["contrasts_missing"] and s["ship"]["three_captures_recommended"] is False and s["hypotheses"]["R6"]["label"] in ("SUPPORTED", "NOT SHOWN")
    assert s["roots"]["rep2"]["not_scored"].startswith("stage 1 NOT TESTED (4 of 36") and "median of R0 differs" in s["roots"]["rep3"]["not_scored"] and s["roots"]["v3b_nom"]["not_scored"] is None
    assert "R0" in s["absolute_chain_only_roots"]["rep2"] and "main" in s["absolute"] and "rep2" not in s["absolute"]


# ------------------------------------------------------------------------------------------------------------------------------ score: its refusals
def test_score_refuses_an_existing_output_directory(happy):
    with pytest.raises(C.Refused, match="output directory .* exists"):
        C.run_score(happy["roots"], happy["ident"], happy["out"], PRIOR_PATH, happy["first"], happy["hold"], B=B, n_seeds=1, log=quiet)
    assert C.main(["score", "--roots", str(happy["roots_json"]), "--identity", str(happy["ident"]), "--out", str(happy["out"]), "--prior", str(PRIOR_PATH), "--first-test", str(happy["first"])]) == 1


def test_score_refuses_without_the_identity_record_of_any_root_that_has_a_replay(happy, tmp_path):
    import shutil
    d = tmp_path / "ident_missing_one"
    shutil.copytree(happy["ident"], d)
    (d / "identity_rep3.json").unlink()
    with pytest.raises(C.Refused, match="no identity record of root rep3"):
        C.run_score(happy["roots"], d, tmp_path / "o", PRIOR_PATH, happy["first"], happy["hold"], B=B, n_seeds=1, log=quiet)
    assert not (tmp_path / "o").exists()                                                           # nothing was created


def test_score_refuses_an_identity_record_written_for_other_input_files_or_other_modules(happy, tmp_path):
    import shutil
    d = tmp_path / "ident_copy"
    shutil.copytree(happy["ident"], d)
    doc = json.loads((d / "identity_main.json").read_text())
    doc["inputs"]["rows_items.csv"] = "0" * 64
    (d / "identity_main.json").write_text(json.dumps(doc))
    with pytest.raises(C.Refused, match="other input files"):
        C.run_score(happy["roots"], d, tmp_path / "o1", PRIOR_PATH, happy["first"], happy["hold"], B=B, n_seeds=1, log=quiet)
    doc["inputs"] = json.loads((happy["ident"] / "identity_main.json").read_text())["inputs"]
    doc["modules"]["fullplates_thin_sha256"] = "1" * 64
    (d / "identity_main.json").write_text(json.dumps(doc))
    with pytest.raises(C.Refused, match="other module or prior-table hashes"):
        C.run_score(happy["roots"], d, tmp_path / "o2", PRIOR_PATH, happy["first"], happy["hold"], B=B, n_seeds=1, log=quiet)


def test_score_refuses_when_the_thin_sheet_module_or_the_prior_table_hash_differs(happy, tmp_path, monkeypatch):
    monkeypatch.setattr(C, "FT_SHA256", "0" * 64)
    with pytest.raises(C.Refused, match="fullplates_thin.py has sha256"):
        C.run_score(happy["roots"], happy["ident"], tmp_path / "o1", PRIOR_PATH, happy["first"], happy["hold"], B=B, n_seeds=1, log=quiet)
    monkeypatch.undo()
    other = tmp_path / "prior_other.csv"
    other.write_bytes(PRIOR_PATH.read_bytes() + b"\n")
    with pytest.raises(C.Refused, match="frozen prior table"):
        C.run_score(happy["roots"], happy["ident"], tmp_path / "o2", other, happy["first"], happy["hold"], B=B, n_seeds=1, log=quiet)
    assert not (tmp_path / "o1").exists() and not (tmp_path / "o2").exists()


def test_score_refuses_replay_rows_whose_verify_rows_does_not_pass_and_a_chain_root_whose_rows_sha256_differs(tmp_path, world, monkeypatch):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"])
    C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    rows = env["tvb"] / "v3b_nom" / "rows.csv"
    rows.write_text(rows.read_text() + " ")
    monkeypatch.setattr(C, "typed_replay", lambda *a, **k: pytest.fail("a replay row was read although a record does not verify"))
    with pytest.raises(C.Refused, match="v3b_nom: tv_sha256 does not verify"):
        C.run_score(env["roots"], tmp_path / "id", tmp_path / "o1", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet)
    monkeypatch.undo()
    rows.write_text(rows.read_text().rstrip(" "))
    run = next((env["base"] / "rep3" / "runs").rglob("t002.json"))
    run.write_text(run.read_text() + " ")
    with pytest.raises(C.Refused, match="rep3: rows_sha256 does not verify"):
        C.run_score(env["roots"], tmp_path / "id", tmp_path / "o2", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet)


def test_score_refuses_a_seal_that_does_not_name_a_scene_and_a_seal_that_is_not_a_seal(happy, tmp_path):
    bad = json.loads(happy["seal"].read_text())
    bad["scene_ids"] = bad["scene_ids"][:-1]
    p = tmp_path / "seal_short.json"
    p.write_text(json.dumps(bad))
    with pytest.raises(C.Refused, match="not in the seal"):
        C.run_score(happy["roots"], happy["ident"], tmp_path / "o1", PRIOR_PATH, happy["first"], happy["hold"], p, B=B, n_seeds=1, log=quiet)
    p.write_text("{}")
    with pytest.raises(C.Refused, match="lacks the key"):
        C.check_seal(p, ["t000"])
    with pytest.raises(C.Refused):
        C.check_seal(tmp_path / "nonexistent.json", ["t000"])


def test_score_refuses_when_there_is_no_main(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "rep2"], no_replay=("main",))
    roots = {n: s for n, s in env["roots"].items() if n != "main"}
    with pytest.raises(C.Refused, match="no root with the role main"):
        C.run_score(roots, tmp_path / "id", tmp_path / "o", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet)
    assert not (tmp_path / "o").exists()


def test_the_scored_scenes_must_be_the_listed_scenes(tmp_path, world):
    env = build_all(tmp_path, world, names=["main"])
    env["scene_list"].write_text("".join(f"set1\t{tmp_path / 'scans' / sc}\n" for sc in world.scenes[:-1]))
    with pytest.raises(C.Refused, match="not the listed scenes"):
        C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)


# ------------------------------------------------------------------------------------------------------------------------------ score: the happy path, the outputs, the numbers recomputed from the joined rows
def test_score_writes_the_summary_the_joined_rows_and_the_markdown(happy):
    out = happy["out"]
    assert (out / "summary_arms.json").is_file() and (out / "summary_arms.md").is_file()
    names = sorted(p.name for p in (out / "joined").iterdir())
    for root in ("main", "v3b_nom", "v3b_high", "rep2", "rep3"):
        for kind in ("items", "nonrow", "plates"):
            assert f"{kind}_{root}.csv" in names
    assert not any("e2only" in n for n in names)                                                   # a root without a replay has no volume arm
    s = json.loads((out / "summary_arms.json").read_text())
    for key in ("contrasts", "hypotheses", "replication", "flags", "ship", "absolute", "absolute_plates", "sensitivity", "modules", "roots", "readings", "seal", "deviations"):
        assert key in s
    assert set(s["hypotheses"]) >= {"H1", "HA1", "HA2", "HA3", "HA4", "HA5", "R6", "N_scenes"} and s["hypotheses"]["N_scenes"] == 36
    assert s["hypotheses"]["H1"]["label"].split(" below")[0] in ("SUPPORTED", "NOT SUPPORTED", "INCONCLUSIVE")
    assert set(s["contrasts"]) >= {"D1", "D2", "D3", "D4", "D5", "D6", "D7", "D9", "D6t", "D6t_R0", "D8", "D8e"}
    md = (out / "summary_arms.md").read_text()
    assert "Primary result" in md and "Hypotheses" in md and s["hypotheses"]["H1"]["label"] in md
    assert len(s["readings"]) >= 17 and s["B"] == B and s["modules"]["prior_sha256"] == C.PRIOR_SHA256


def test_d1_to_d5_can_be_recomputed_from_the_joined_rows_alone_with_the_unchanged_boot2(happy):
    s = json.loads((happy["out"] / "summary_arms.json").read_text())
    it = pd.read_csv(happy["out"] / "joined" / "items_main.csv")
    pl = pd.read_csv(happy["out"] / "joined" / "plates_main.csv")
    ape = lambda col: 100 * np.abs(it[col] / it["V_g"] - 1)                                       # noqa: E731
    for cid, (b, a) in (("D1", ("T2_C1", "R0")), ("D2", ("C1", "R0")), ("D3", ("C2", "R0")), ("D7", ("T2_C2", "T2_C1"))):
        ref = FS.boot2(ape(f"V_{b}").to_numpy(), ape(f"V_{a}").to_numpy(), it["scene"].to_numpy(object), np.median, B)
        got = s["contrasts"][cid]
        assert (got["point"], got["lo"], got["hi"], got["p"]) == pytest.approx((ref["point"], ref["lo"], ref["hi"], ref["p"]), abs=1e-9), cid
    ref = FS.boot2(pl["E_T2_C1"].to_numpy(), pl["E_R0"].to_numpy(), pl["scene"].to_numpy(object), np.median, B)
    assert (s["contrasts"]["D5"]["point"], s["contrasts"]["D5"]["lo"], s["contrasts"]["D5"]["hi"]) == pytest.approx((ref["point"], ref["lo"], ref["hi"]), abs=1e-9)
    assert s["flags"]["T2_C1"]["1"]["lo"] == s["contrasts"]["D1"]["lo"] and s["flags"]["C1"]["4"]["holds"] in (True, False)


def test_the_arms_in_the_joined_rows_are_the_arithmetic_of_the_three_volumes(happy):
    it = pd.read_csv(happy["out"] / "joined" / "items_main.csv")
    r = it[(it["scene"] == "t000") & (it["gid"] == 1)].iloc[0]                                    # plane-path plate, rice
    assert r["gate_path"] == "plane" and r["V_R0"] == pytest.approx(r["v_stock"]) and r["V_CV"] == pytest.approx(r["v_carve"]) and r["V_C2"] == pytest.approx(r["v_plane"])
    assert r["V_C1"] == pytest.approx(blend(r["v_plane"], r["v_carve"])) and r["V_T2_C1"] == pytest.approx(r["V_C1"]) and r["item_name"] == "rice"
    chip = it[(it["scene"] == "t000") & (it["gid"] == 2)].iloc[0]                                 # the cap binds
    assert chip["item_name"] == "tortilla chips" and chip["V_T2_C1"] == pytest.approx(happy["world"].cap) and chip["V_T2_C1"] < chip["V_C1"] and bool(chip["chg_T2_C1"])
    miss = it[(it["scene"] == "t000") & (it["gid"] == 3)].iloc[0]                                 # a missed item has volume 0 in every arm
    assert miss["found"] == 0 and all(miss[f"V_{a}"] == 0 for a in C.ARM_ORDER)


def test_the_joined_rows_carry_the_columns_the_s18_script_reads(happy):
    it = pd.read_csv(happy["out"] / "joined" / "items_main.csv")
    need = ["scene", "gid", "asset_id", "item_name", "kind", "gate_path", "v_stock", "chain_mass_g", "chain_kcal", "true_kcal", "true_mass_g", "mass_suspect"] + [f"V_{a}" for a in C.ARM_ORDER] + [f"kcal_K_{a}" for a in ("R0", "CV", "C2", "C1", "T2_C1", "T2_C2")]
    assert set(need) <= set(it.columns), set(need) - set(it.columns)
    r = it[(it["scene"] == "t002") & (it["gid"] == 1)].iloc[0]
    assert r["asset_id"] == "asset_t002_1" and r["true_mass_g"] == 100.0 and r["kind"] == "food" and r["chain_mass_g"] == pytest.approx(1.1 * r["v_stock"])
    assert r["kcal_K_R0"] == pytest.approx(r["chain_kcal"]) and r["kcal_K_C2"] == pytest.approx(r["chain_kcal"] * r["V_C2"] / r["v_stock"]) and r["kcal_K_T2_C1"] == pytest.approx(r["chain_kcal"] * r["V_T2_C1"] / r["v_stock"])
    assert r["kcal_E_C2"] == pytest.approx(r["true_kcal"] / r["V_g"] * r["V_C2"])                    # path E: true calories per true mL times the arm's volume
    nr = pd.read_csv(happy["out"] / "joined" / "nonrow_main.csv")
    assert set(nr["item_name"]) == {"gravy"} and len(nr) == 35 and {"kcal_K_R0", "kcal_K_C1", "kcal_K_T2_C1", "V_C1", "chain_kcal"} <= set(nr.columns)
    assert np.allclose(nr["kcal_K_C2"], nr["chain_kcal"] * nr["V_C2"] / nr["v_stock"], rtol=1e-12, atol=0) and not it["asset_id"].isna().any()


def test_d4_is_registered_in_the_all_scenes_frame_with_the_skipped_count_and_the_diagnostic(happy):
    s = json.loads((happy["out"] / "summary_arms.json").read_text())
    d4 = s["contrasts"]["D4"]
    it = pd.read_csv(happy["out"] / "joined" / "items_main.csv")
    n_changed = int(it["chg_T2_C1"].sum())
    assert d4["frame"] == "all_scenes" and d4["n_changed_found"] == n_changed == d4["n"] >= 20 and d4["B_eff"] + d4["skipped"] == B and d4["B"] == B
    assert d4["diagnostic_changed_items_only"]["frame"] == "changed_items_only" and d4["diagnostic_changed_items_only"]["n_changed_found"] == n_changed
    assert s["hypotheses"]["HA3"]["tested"] is True and s["hypotheses"]["HA3"]["n_changed_found"] == n_changed
    x, y, m = 100 * np.abs(it["V_T2_C1"] / it["V_g"] - 1), 100 * np.abs(it["V_C1"] / it["V_g"] - 1), it["chg_T2_C1"].to_numpy(bool)
    assert d4["point"] == pytest.approx(float(np.median(x[m]) - np.median(y[m])), abs=1e-9)


def test_every_sensitivity_row_but_s18_is_present_and_the_roots_that_were_not_run_say_so(happy):
    sens = json.loads((happy["out"] / "summary_arms.json").read_text())["sensitivity"]
    assert set(sens) == {sid for sid, *_ in C.SENSITIVITY} and "S18" not in sens                   # S18 is the other script's
    for sid in ("S1", "S3", "S5", "S6", "S7", "S8", "S11_rep2", "S11_rep3", "S12", "S13", "S14", "S15", "S16", "S17", "S19"):
        assert sens[sid].get("status") is None, (sid, sens[sid].get("status"))
    assert sens["S2"]["absolute"]["R0"]["n_items"] == 36 * 2 + 12 - 0 + 0 or sens["S2"]["n_items"] > 0
    assert sens["S9"]["status"].startswith("not run") and "S10" not in sens        # S9 is not exercised on development data (no such root); S10 is not used and there is no root e2only (5, 2.1)
    assert sens["S3"]["D5"]["defined"] is False and "D4" in sens["S3"] and set(sens["S5"]) >= {"below 10 mL", "20 to 80 mL", "80 mL and above"}
    assert set(sens["S4"]) >= {"HOLD families", "other family units"} and sens["S4"]["HOLD families"]["n_items"] + sens["S4"]["other family units"]["n_items"] == 36 * 2 + 12
    assert set(sens["S7"]) - {"text"} == {"carve chosen", "plane chosen", "no_stratum"} and sens["S8"]["chain_extras"]["extras_total"] == 35
    ns, gpp = sens["S7"]["no_stratum"], json.loads((happy["out"] / "summary_arms.json").read_text())["roots"]["main"]["facts"]["gate_paths_by_plate"]
    assert ns["n_plates"] == sum(v for k, v in gpp.items() if k not in ("carve", "plane")) and ns["n_plates_in_strata"] == gpp.get("carve", 0) + gpp.get("plane", 0) and ns["n_plates"] + ns["n_plates_in_strata"] == sum(gpp.values())      # DECISIONS_13 d
    assert sens["S12"]["median_of_three"]["T2_C1"]["median_ape"]["point"] is not None and set(sens["S12"]["spread"]) == set(C.ARM_ORDER)
    assert sens["S16"]["contrasts"]["D1"]["n_seeds"] == 2 and "D4" in sens["S16"]["contrasts"] and "D8" not in sens["S16"]["contrasts"] and sens["S13"]["plates_left_out"] == []
    assert set(sens["S14"]["paired"]) == {"rep2 - main", "rep3 - main", "rep3 - rep2"} and sens["S19"]["changed_by_truth"]["T2_C1"]["not_chips_by_truth"] == 0


def test_consensus_rows_d6t_and_the_capture_recommendation_follow_the_text(happy):
    s = json.loads((happy["out"] / "summary_arms.json").read_text())
    ship, hyp = s["ship"], s["hypotheses"]
    assert "D6p" not in s["contrasts"] and "D6t" in s["contrasts"] and "D6t_R0" in s["contrasts"]
    pl = [pd.read_csv(happy["out"] / "joined" / f"plates_{r}.csv", float_precision="round_trip") for r in ("main", "rep2", "rep3")]
    for key, col in (("D6t", "T2_C1"), ("D6t_R0", "R0")):
        cons = np.median(np.stack([d[f"T_{col}"].to_numpy() for d in pl], axis=1), axis=1)            # the median of the three plate totals
        ref = FS.boot2(100 * np.abs(cons / pl[0]["true_total"].to_numpy() - 1), pl[0][f"E_{col}"].to_numpy(), pl[0]["scene"].to_numpy(object), np.median, B)
        for k in ("point", "lo", "hi", "p"):
            assert s["contrasts"][key][k] == pytest.approx(ref[k], abs=1e-9), (key, k)
    x = {"FROZEN-2": ("HA5", "D6t"), "FROZEN-1": ("R6", "D6t_R0")}.get(ship["ships"])
    rec = ship["three_captures"]
    if x is None:
        assert rec["recommended"] is False and ship["three_captures_recommended"] is False
    else:
        assert rec["recommended"] == (hyp[x[0]]["label"] == "SUPPORTED" and not s["contrasts"][x[1]]["lo"] > 0) and rec["test"] == x[0] and rec["d6t"]["lo"] == s["contrasts"][x[1]]["lo"]
    it = [pd.read_csv(happy["out"] / "joined" / f"items_{r}.csv") for r in ("main", "rep2", "rep3")]
    cons = np.median(np.stack([d["V_T2_C1"].to_numpy() for d in it], axis=1), axis=1)                # the median of the three captures' volumes of the item
    e = 100 * np.abs(cons / it[0]["V_g"].to_numpy() - 1)
    ref = FS.boot2(e, 100 * np.abs(it[0]["V_T2_C1"].to_numpy() / it[0]["V_g"].to_numpy() - 1), it[0]["scene"].to_numpy(object), np.median, B)
    assert s["contrasts"]["D6"]["point"] == pytest.approx(ref["point"], abs=1e-9) and s["contrasts"]["D6"]["lo"] == pytest.approx(ref["lo"], abs=1e-9)
    assert ship["ships"] in ("FROZEN-2", "FROZEN-1", "not decided") or ship["ships"].startswith("chain with")


def test_the_calorie_readouts_d8_d8e_and_s17_come_from_eval_fullplates_kcal(happy):
    s = json.loads((happy["out"] / "summary_arms.json").read_text())
    it = pd.read_csv(happy["out"] / "joined" / "items_main.csv")
    nr = pd.read_csv(happy["out"] / "joined" / "nonrow_main.csv")
    pop = sorted(set(it["scene"]) - {"t001"})                                                       # kcal_pop plates: every plate but the crashed cell
    for cid, path in (("D8", "K"), ("D8e", "E")):
        err = {}
        for arm in ("R0", "T2_C1"):
            rows = it[it["scene"].isin(pop) & (it["found"] == 1)].groupby("scene")[f"kcal_{path}_{arm}"].sum().reindex(pop).fillna(0.0)
            extra = nr[nr["scene"].isin(pop)].groupby("scene")[f"kcal_K_{arm}"].sum().reindex(pop).fillna(0.0)
            true = it[it["scene"].isin(pop)].groupby("scene")["true_kcal"].sum().reindex(pop)
            err[arm] = 100 * np.abs((rows + extra) / true - 1)
        assert s["contrasts"][cid]["n"] == len(pop) and s["contrasts"][cid]["point"] == pytest.approx(float(np.median(err["T2_C1"]) - np.median(err["R0"])), abs=1e-9), cid
    s17 = s["sensitivity"]["S17"]
    assert set(s17["readouts"]["main"]["plates"]["K"]) == {"R0", "C1", "C2", "T2_C1", "T2_C2"} and set(s17["readouts"]["main"]["terms"]) == {"K", "E"}
    assert set(s17["conversion_factor_by_gate_path"]["main"]) == {"carve", "plane"} and s17["conversion_factor_by_gate_path"]["main"]["plane"]["median"] == pytest.approx(1.1)
    assert s17["names_priced_differently_between_roots"]["count"] == 0 and s17["names_priced_differently_between_roots"]["names_compared"] == 4


def test_tables_command_writes_the_tables_from_the_json_alone_and_refuses_to_overwrite(happy, tmp_path, capsys):
    import shutil
    d = tmp_path / "out_copy"
    d.mkdir()
    shutil.copy(happy["out"] / "summary_arms.json", d / "summary_arms.json")                         # nothing else of the run is needed
    assert C.main(["tables", "--out", str(d)]) == 0
    t = d / "tables"
    for name in ("absolute_items", "absolute_plates", "contrasts", "hypotheses", "flags", "consensus", "sensitivity_index"):
        assert (t / f"{name}.csv").is_file()
    assert (t / "tables.md").is_file()
    ab = pd.read_csv(t / "absolute_items.csv")
    assert set(ab["root"]) == {"main", "v3b_nom", "v3b_high", "rep2", "rep3"} and set(ab["arm"]) == set(C.ARM_ORDER) and len(ab) == 35
    cons = pd.read_csv(t / "consensus.csv")
    assert set(cons["consensus"]) == {"median_of_three", "mean_of_three", "mean_of_two_1_2", "mean_of_two_1_3"}
    capsys.readouterr()
    assert C.main(["tables", "--out", str(d)]) == 1 and "REFUSED" in capsys.readouterr().err
    assert C.main(["tables", "--out", str(tmp_path / "no_such_run")]) == 1


def test_the_score_command_end_to_end_prints_the_primary_result(tmp_path, world, capsys):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"])
    assert C.main(["identity", "--roots", str(env["roots_json"]), "--out", str(tmp_path / "id"), "--prior", str(PRIOR_PATH), "--seal", str(env["seal"])]) == 0
    capsys.readouterr()
    assert C.main(["score", "--roots", str(env["roots_json"]), "--identity", str(tmp_path / "id"), "--out", str(tmp_path / "out"), "--prior", str(PRIOR_PATH), "--first-test", str(env["first"]),
                   "--hold-list", str(env["hold"]), "--seal", str(env["seal"]), "--boot", "100", "--seeds", "1"]) == 0
    out = capsys.readouterr().out
    assert "score: written to" in out and "H1" in out and "ships:" in out
    assert json.loads((tmp_path / "out" / "summary_arms.json").read_text())["B"] == 100


# ------------------------------------------------------------------------------------------------------------------------------ the roots that are not there (8.4, DECISIONS_3 item 5)
def run_without(tmp_path, world, names, no_replay=()):
    env = build_all(tmp_path, world, names=names, no_replay=no_replay)
    C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    return C.run_score(env["roots"], tmp_path / "id", tmp_path / "out", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet)


def test_without_the_v3b_nom_replay_flag_2_counts_as_raised_for_every_arm_and_s1_is_missing(tmp_path, world):
    s = run_without(tmp_path, world, ["main", "v3b_nom", "rep2", "rep3"], no_replay=("v3b_nom",))
    for arm in C.FLAG_ARMS:
        assert s["flags"][arm][2]["holds"] is True and s["flags"][arm][2]["evaluated"] is False and 2 in s["flags"][arm]["flagged"]
    assert s["ship"]["ships"] != "FROZEN-2" and s["sensitivity"]["S1"]["status"].startswith("missing") and s["roots"]["v3b_nom"]["replay"] is False


def test_without_the_rep3_replay_ha5_is_not_tested_with_p_1_d6_is_missing_and_r6_still_runs_on_r0(tmp_path, world):
    s = run_without(tmp_path, world, ["main", "v3b_nom", "rep2", "rep3"], no_replay=("rep3",))
    assert s["hypotheses"]["HA5"]["label"] == "NOT TESTED" and s["hypotheses"]["HA5"]["p_used"] == 1.0 and s["ship"]["three_captures_recommended"] is False
    assert "D6" in s["contrasts_missing"] and "D6t" in s["contrasts_missing"] and "D6t_R0" in s["contrasts"] and "D9" in s["contrasts"] and s["hypotheses"]["R6"]["label"] in ("SUPPORTED", "NOT SHOWN")
    assert s["sensitivity"]["S12"]["status"].startswith("missing") and s["sensitivity"]["S11_rep3"]["status"].startswith("missing") and "R0" in s["absolute_chain_only_roots"]["rep3"]
    assert s["hypotheses"]["HA3"]["p_holm"] is not None and len([h for h in ("HA1", "HA2", "HA3", "HA4", "HA5") if "p_holm" in s["hypotheses"][h]]) == 5       # the family stays five


def test_without_the_chain_run_of_rep3_r6_is_not_tested(tmp_path, world):
    s = run_without(tmp_path, world, ["main", "v3b_nom", "rep2"])
    assert s["hypotheses"]["R6"]["label"] == "NOT TESTED" and "D9" in s["contrasts_missing"] and s["hypotheses"]["HA5"]["label"] == "NOT TESTED"


# ------------------------------------------------------------------------------------------------------------------------------ the pieces
def test_chain_only_root_has_the_published_volume_and_totals_only(world):
    items = pd.DataFrame({"scene": ["a", "a", "b"], "gid": [1, 2, 1], "V_g": [10.0, 20.0, 30.0], "V_hat": [11.0, 0.0, 27.0], "found": [1, 0, 1]})
    scenes = pd.DataFrame({"scene": ["a", "b"], "tot_v_ape": [63.3333333333, 10.0], "tot_v_sgn": [-63.3333333333, -10.0]})
    j = C.chain_only_join("rep2", items, scenes)
    assert list(j.items["V_R0"]) == [11.0, 0.0, 27.0] and list(j.plates["true_total"]) == [30.0, 30.0]
    assert list(j.plates["T_R0"]) == pytest.approx([11.0, 27.0]) and list(j.plates["E_R0"]) == [63.3333333333, 10.0] and j.facts["chain_only"] is True


def test_boot2_all_scenes_skips_counts_and_uses_the_replicates_that_remain():
    rng = np.random.default_rng(5)
    labels = np.repeat([f"s{i}" for i in range(6)], 3)
    x, y = rng.uniform(0, 50, 18), rng.uniform(0, 50, 18)
    mask = np.zeros(18, bool)
    mask[[0, 1, 7]] = True                                                                          # changed items in two of the six scenes only
    got = C.boot2_all_scenes(x, y, mask, labels, B=400, seed=11)
    g = [np.flatnonzero(labels == s) for s in sorted(set(labels))]                                  # an independent loop written from 3.5
    r = np.random.default_rng(11)
    d, skipped = [], 0
    for _ in range(400):
        idx = np.concatenate([g[i] for i in r.integers(0, len(g), len(g))])
        m = mask[idx]
        if not m.any():
            skipped += 1
            continue
        d.append(np.median(x[idx][m]) - np.median(y[idx][m]))
    d = np.array(d)
    p = min(1.0, 2 * (1 + min((d <= 0).sum(), (d >= 0).sum())) / (len(d) + 1))
    assert got["skipped"] == skipped > 0 and got["B_eff"] == len(d) == 400 - skipped
    assert (got["lo"], got["hi"], got["p"]) == pytest.approx((np.percentile(d, 2.5), np.percentile(d, 97.5), p), abs=1e-12)
    assert got["point"] == pytest.approx(np.median(x[mask]) - np.median(y[mask]))
    none = C.boot2_all_scenes(x, y, np.zeros(18, bool), labels, B=50)
    assert none["skipped"] == 50 and none["B_eff"] == 0 and np.isnan(none["p"]) and none["n"] == 0
    assert C.boot2_all_scenes(x, y, mask, labels, B=400, seed=11) == got                           # deterministic


def test_the_same_seed_gives_the_same_draws_as_stage_4s_cluster_draws():
    from eval import size_policy_study as SS
    labels = [f"s{i}" for i in range(7)]
    d = SS.Draws(labels, 300, 20261205)
    g = [np.flatnonzero(np.repeat(labels, 2) == s) for s in sorted(set(labels))]
    r = np.random.default_rng(20261205)
    loop = np.array([r.integers(0, len(g), len(g)) for _ in range(300)])
    assert (d.picks == loop).all()                                                                  # one 2-D draw = the replicate-by-replicate loop of boot2: the registered D4 is stage 4's resampling


def test_load_root_reads_the_published_rows_the_replay_and_the_listed_scenes(tmp_path, world):
    env = build_all(tmp_path, world, names=["main"])
    rd = C.load_root("main", env["roots"]["main"])
    assert len(rd.items) == 36 * 2 + 12 and len(rd.scenes) == 36 and len(rd.tv) == 35 * 3 and rd.base is not None and rd.manifest["rows"] == 105
    assert C.input_hashes(env["roots"]["main"])["tv_rows"] == C.sha256_file(env["tvb"] / "main" / "rows.csv")
    rows = pd.read_csv(env["tvb"] / "main" / "rows.csv")
    rows["root_tag"] = "rep2"
    rows.to_csv(env["tvb"] / "main" / "rows.csv", index=False)
    with pytest.raises(C.Refused, match="does not verify"):
        C.load_root("main", env["roots"]["main"])
    with pytest.raises(C.Refused, match="root_tag"):
        C.load_root("main", env["roots"]["main"], verify=False)


def test_read_truth_reads_asset_id_and_true_mass_from_the_scan_directories_of_the_scene_list(tmp_path, world):
    env = build_all(tmp_path, world, names=["main"])
    t = C.read_truth(env["scene_list"], world.scenes)
    assert len(t) == 36 * 2 + 12 and t.loc[(t["scene"] == "t003") & (t["gid"] == 2), "asset_id"].iloc[0] == "asset_t003_2" and t.loc[(t["scene"] == "t003") & (t["gid"] == 2), "true_mass_g"].iloc[0] == 200.0
    assert C.read_truth(None, world.scenes) is None
    plain = tmp_path / "plain.txt"
    plain.write_text("t000\nt001\n")
    assert C.read_truth(plain, world.scenes) is None                                                # a list without scan directories: the columns stay empty


# ------------------------------------------------------------------------------------------------------------------------------ development rows: part 3's code against numbers that committed files already hold
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_c2_arms import dev, dev_data, prior, _units  # noqa: E402,F401  (the module-scoped fixtures: stage 1 and 2 of the development roots)

RES = ROOT / "results"
THIN, STAGE2R, KCAL = RES / "fullplates" / "thin", RES / "fullplates" / "stage2r", RES / "fullplates" / "kcal"
KCAL_RUNS = Path("/home/nate/data/foodseg_main/fullplates/stage5/runs")                              # the chain's run JSON of the three development roots (outside git)
kcal_data = pytest.mark.skipif(not (KCAL_RUNS / "val").is_dir() or not (KCAL / "readout5.json").exists(), reason="the run JSON of the development roots or the committed read-out is not available here")


@dev_data
def test_d4_in_the_registered_frame_reproduces_stage_4s_committed_interval_for_the_changed_items(dev):
    items = dev["main"]["j2"].items
    sel, _, _ = _units("main", items)["FIT_main"]
    sub = items[sel]
    ref = pd.read_csv(THIN / "cells4.csv")
    r = ref[(ref["arm"] == "T2_C1") & (ref["cell"] == "K/ip")]                                      # T2 = the registered cap (class S2); T / T_cap / T_one ... are the other variants of the stage
    assert len(r) == 1, ref[["arm", "cell"]].drop_duplicates().head(12)
    r = r.iloc[0]
    m = sub["chg_T2_C1"].to_numpy(bool)
    got = C.boot2_all_scenes(C.ape_col(sub, "T2_C1"), C.ape_col(sub, "C1"), m, sub["scene"].to_numpy(object), B=C.B_DEFAULT, seed=20261205)        # stage 4's seed for scene draws
    assert got["n"] == int(r["n_affected"]) and got["skipped"] == int(r["nan_draws_scene"])
    assert (got["point"], got["lo"], got["hi"]) == pytest.approx((r["aff_diff"], r["aff_diff_scene_lo"], r["aff_diff_scene_hi"]), abs=1e-9)
    assert got["B_eff"] == C.B_DEFAULT - int(r["nan_draws_scene"])


@dev_data
@pytest.mark.parametrize("root", ["main", "v3b_nom", "val"])
def test_the_changed_items_are_exactly_the_items_whose_volume_the_cap_changes_stage_4s_affected_set(dev, root):
    j = dev[root]["j2"]
    tv = j.tv[j.tv["served"]]
    assert ((tv["V_T2_C1"].to_numpy() != tv["V_C1"].to_numpy()) == tv["chg_T2_C1"].to_numpy(bool)).all()
    assert ((tv["V_T2_C2"].to_numpy() != tv["V_C2"].to_numpy()) == tv["chg_T2_C2"].to_numpy(bool)).all()
    it = j.items
    found = it["found"].to_numpy(int) == 1
    assert int(it["chg_T2_C1"].sum()) == int(((it["V_T2_C1"] != it["V_C1"]) & found).sum()) and not it.loc[~found, "chg_T2_C1"].any()


def _numbers(a, b, path=""):
    """(count, worst abs difference) of the numeric leaves of two nested structures; the structures must have the same keys."""
    if isinstance(a, dict):
        assert set(a) == set(b), (path, set(a) ^ set(b))
        out = [_numbers(a[k], b[k], f"{path}/{k}") for k in a]
        return sum(o[0] for o in out), max([o[1] for o in out] or [0.0])
    if a is None or b is None or (isinstance(a, float) and math.isnan(a)):
        assert (a is None or (isinstance(a, float) and math.isnan(a))) and (b is None or (isinstance(b, float) and math.isnan(b))), (path, a, b)
        return 0, 0.0
    assert abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(b))), (path, a, b)
    return 1, abs(float(a) - float(b))


@dev_data
@kcal_data
@pytest.mark.parametrize("root", ["val", "main"])
def test_the_calorie_readout_through_the_loader_reproduces_stage_5s_committed_cell(dev, root):
    """D8 / D8e and S17's terms: eval.fullplates_kcal.score_cell on the arm scorer's own volumes equals the committed order-step-1 read-out (validation plates; the plates of the first sealed set that hold no HOLD item)."""
    j = dev[root]["j2"]
    hold = [ln.strip() for ln in (RES / "frozen2" / "hold_families.txt").read_text().splitlines() if ln.strip()]
    if root == "main":
        fit = set(j.plates["scene"]) - set(j.items.loc[j.items["family"].isin(hold), "scene"])
        j = C.Joined(j.name, *[d[d["scene"].isin(fit)].reset_index(drop=True) for d in (j.items, j.tv, j.plates)], j.facts)
    runs, sha, status, crashed = C.read_run_tables(KCAL_RUNS / root)
    assert not crashed
    runs = runs[runs["scene"].isin(set(j.plates["scene"]))]
    got = C.kcal_root(j, runs, hold if root == "main" else [], C.B_DEFAULT, True)["rec"]
    ref = json.loads((KCAL / "readout5.json").read_text())["cells"][root]
    assert got["n_plates_pop"] == ref["n_plates_pop"] and got["n_kept_pop"] == ref["n_kept_pop"] and got["thin_cap_items_pop"] == ref["thin_cap_items_pop"]
    n = 0
    for path in ("K", "E"):
        for part in ("plate", "item", "terms"):
            c, worst = _numbers(got["paths"][path][part], ref["paths"][path][part], f"{path}/{part}")
            n += c
            assert worst <= 1e-9
    assert n > 300


@dev_data
def test_consensus_of_r0_on_the_validation_plates_with_their_two_repeat_captures_reproduces_the_committed_median_of_three(dev, prior):
    caps = {"val": dev["val"]["j2"]}
    for tag, name in (("rep2", "valrep2"), ("rep3", "valrep3")):
        d = RES / "valrep" / "pipe" / tag / "score_rows"
        items, scenes = C.typed_items(C._read_str(d / "rows_items.csv")), C.typed_scenes(C._read_str(d / "rows_scenes.csv"))
        tv = C.typed_replay(C._read_str(STAGE2R / f"tv_rows_{name}.csv"))
        caps[tag] = C.stage2_arms(C.stage1_join(tag, items, scenes, tv), prior)
    doc = json.loads((RES / "valrep" / "consensus" / "consensus.json").read_text())
    valid = {sc for sc, caps_ok in doc["results"]["valid_captures"].items() if len(caps_ok) == 3}     # the plates whose three captures are valid: the consensus population of the committed read-out
    assert len(valid) == doc["lists"]["3valid"] == 92
    its = [caps[k].items[caps[k].items["scene"].isin(valid)].reset_index(drop=True) for k in ("val", "rep2", "rep3")]
    cons = C.consensus_items(its, C.ARM_ORDER, "median")
    d = C.contrast_consensus(cons, its[0], "R0", C.B_DEFAULT)                                       # D9 on the validation plates: the consensus of R0 minus R0 of capture 1
    ref = doc["results"]["rows"]["auto/FROZEN1"]["vol"]["variants"]["med3"]
    assert d["n"] == ref["n"] == 366 and d["n_scenes"] == ref["n_scenes"] == 92
    assert (d["point"], d["lo"], d["hi"], d["p"]) == pytest.approx((ref["point"], ref["lo"], ref["hi"], ref["p"]), abs=1e-9)
    t2 = C.contrast_consensus(cons, its[0], "T2_C1", C.B_DEFAULT)                                   # D6 on the validation plates is computable (a development read-out; nothing is printed)
    assert np.isfinite(t2["point"]) and np.isfinite(t2["lo"]) and np.isfinite(t2["hi"])


@dev_data
def test_consensus_of_r0_of_two_captures_on_the_validation_plates_reproduces_the_committed_mean12_and_mean13_rows(dev, prior):
    """Version 7, S12: the two-capture consensus is the mean of the two volumes with a missed item counting 0; the rows of the committed read-out (docs/VAL_REPEAT.md 8.4 (b), consensus.json) are `mean12` and `mean13`."""
    caps = {"val": dev["val"]["j2"]}
    for tag, name in (("rep2", "valrep2"), ("rep3", "valrep3")):
        d = RES / "valrep" / "pipe" / tag / "score_rows"
        items, scenes = C.typed_items(C._read_str(d / "rows_items.csv")), C.typed_scenes(C._read_str(d / "rows_scenes.csv"))
        tv = C.typed_replay(C._read_str(STAGE2R / f"tv_rows_{name}.csv"))
        caps[tag] = C.stage2_arms(C.stage1_join(tag, items, scenes, tv), prior)
    doc = json.loads((RES / "valrep" / "consensus" / "consensus.json").read_text())
    valid = {sc for sc, caps_ok in doc["results"]["valid_captures"].items() if len(caps_ok) == 3}
    its = {k: caps[k].items[caps[k].items["scene"].isin(valid)].reset_index(drop=True) for k in ("val", "rep2", "rep3")}
    one_only = 0
    for second, row in (("rep2", "mean12"), ("rep3", "mean13")):
        ref = doc["results"]["rows"]["auto/FROZEN1"]["vol"]["variants"][row]
        cons = C.consensus_items([its["val"], its[second]], C.ARM_ORDER, "median")                   # two captures: the median is the mean
        assert np.array_equal(cons["C_R0"].to_numpy(float), (its["val"]["V_R0"].to_numpy(float) + its[second]["V_R0"].to_numpy(float)) / 2)
        one = cons["found_n"].to_numpy(int) == 1
        one_only += int(one.sum())
        assert np.allclose(cons["C_R0"].to_numpy(float)[one], 0.5 * np.maximum(its["val"]["V_R0"].to_numpy(float), its[second]["V_R0"].to_numpy(float))[one])    # found in one capture: half its volume
        assert int((cons["C_R0"].to_numpy(float) == 0).sum()) == ref["n_consensus_zero"]
        d = C.contrast_consensus(cons, its["val"], "R0", C.B_DEFAULT)
        assert d["n"] == ref["n"] == 366 and d["n_scenes"] == ref["n_scenes"] == 92
        assert (d["point"], d["lo"], d["hi"], d["p"]) == pytest.approx((ref["point"], ref["lo"], ref["hi"], ref["p"]), abs=1e-9)
        assert float(np.median(C.signed_of(cons["C_R0"], cons["V_g"]))) == pytest.approx(ref["cons_signed_median"], abs=1e-9)
    print("items found in exactly one of the two captures (both pairs):", one_only)


def test_s9_calls_the_unchanged_scorers_selection_report_on_the_score_directories_of_main_and_s9(tmp_path, world):
    """S9 is not exercised on development data (no such root exists); this wires the call: the report equals frozen_score.s9_report on the same two directories."""
    base, tvb = tmp_path / "base", tmp_path / "tv"
    write_root(base, tvb, "main", world, 0)
    write_root(base, tvb, "s9", world, 5, replay=False)
    ctx = C.Ctx({}, B=B, score_dirs={"main": str(base / "main" / "score"), "s9": str(base / "s9" / "score")})
    got = C.s_selection(ctx)
    ref = FS.s9_report(base / "main" / "score", base / "s9" / "score", B)
    assert got == ref and set(got) == {"included", "excluded_t2_failed", "difference_excluded_minus_included"}
    assert C.s_selection(C.Ctx({}, B=B))["status"].startswith("not run")


def test_stage1_limits_are_floor_2_and_10_percent_in_integer_arithmetic_and_the_bands_follow_3_7():
    assert [C.stage1_limits(n) for n in (200, 36, 49, 50, 99, 100, 250, 7)] == [(4, 20), (0, 3), (0, 4), (1, 5), (1, 9), (2, 10), (5, 25), (0, 0)]
    assert C.FAIL_STOP == 0.02 and C.FALLBACK_STOP == 0.10
    assert [C.stage1_status(200, k, True) for k in (0, 4, 5, 20, 21, 200)] == ["PASSED", "PASSED", "FALLBACK", "FALLBACK", "NOT TESTED", "NOT TESTED"]
    assert C.stage1_status(200, 0, False) == "NOT TESTED" and C.stage1_status(200, 5, False) == "NOT TESTED"


def test_a_repair_record_is_checked_against_the_running_module_and_binds_identity_and_score(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"])
    sha = C.sha256_file(Path(C.__file__))
    rec = {"commit": "abc123", "sha256": {"pipeline/eval/c2_arms.py": sha}, "cause": "x", "failing_plate_ids": ["t005"], "text_line": "3.7, the line that begins Stage 1"}
    rp = tmp_path / "repair.json"
    rp.write_text(json.dumps(rec))
    (tmp_path / "id1").mkdir()
    with pytest.raises(C.Refused, match="NEW directory"):
        C.run_identity(env["roots"], tmp_path / "id1", PRIOR_PATH, log=quiet, repair=rp)
    C.run_identity(env["roots"], tmp_path / "id2", PRIOR_PATH, log=quiet, repair=rp)
    with pytest.raises(C.Refused, match="repair record"):                                          # the identity records name a repair, score is not given it
        C.run_score(env["roots"], tmp_path / "id2", tmp_path / "out", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet)
    s = C.run_score(env["roots"], tmp_path / "id2", tmp_path / "out", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, repair=rp, log=quiet)
    assert s["repair"]["record"]["commit"] == "abc123" and s["repair"]["record_sha256"] == C.sha256_file(rp)
    C.run_identity(env["roots"], tmp_path / "id3", PRIOR_PATH, log=quiet)                          # records without a repair, score given one
    with pytest.raises(C.Refused, match="without a repair record"):
        C.run_score(env["roots"], tmp_path / "id3", tmp_path / "out3", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, repair=rp, log=quiet)
    bad = dict(rec, sha256={"pipeline/eval/c2_arms.py": "0" * 64})
    rp.write_text(json.dumps(bad))
    with pytest.raises(C.Refused, match="sha256"):
        C.run_identity(env["roots"], tmp_path / "id4", PRIOR_PATH, log=quiet, repair=rp)
    rp.write_text(json.dumps({k: v for k, v in rec.items() if k != "cause"}))
    with pytest.raises(C.Refused, match="lacks cause"):
        C.run_identity(env["roots"], tmp_path / "id5", PRIOR_PATH, log=quiet, repair=rp)


def test_a_replay_manifest_whose_exit_code_is_not_0_is_recorded_and_decides_nothing(tmp_path, world, capsys):
    env = build_all(tmp_path, world, names=["main"])
    tv = env["tvb"] / "main"
    man = json.loads((tv / "manifest.json").read_text())
    man["sealed_mode"] = {"exit": {"case": "error_cell", "code": 6, "registered_identity_failures": 0, "other_identity_failures": 1, "blocking": True}}
    (tv / "manifest.json").write_text(json.dumps(man))
    (tv / "tv.sha256").unlink()
    C2TV.write_record(tv)
    assert C.main(["verify-rows", "--roots", str(env["roots_json"])]) == 0
    assert "sealed_mode_exit verified" in capsys.readouterr().out
    res = C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    doc = json.loads((tmp_path / "id" / "identity_main.json").read_text())
    assert doc["sealed_mode_exit"]["code"] == 6 and doc["sealed_mode_exit"]["case"] == "error_cell" and doc["sealed_mode_exit"]["other_identity_failures"] == 1 and res["main"]["status"] == "PASSED"


def test_h1f_is_in_the_summary_with_its_label_the_pair_line_and_the_replicates_of_the_plain_algorithm(happy):
    s = happy["summary"]
    h1f = s["hypotheses"]["H1"]["h1f"]
    it = pd.read_csv(happy["out"] / "joined" / "items_main.csv", float_precision="round_trip")
    x = 100 * np.abs(it["V_T2_C1"].to_numpy() / it["V_g"].to_numpy() - 1)
    y = 100 * np.abs(it["V_R0"].to_numpy() / it["V_g"].to_numpy() - 1)
    ref = C.boot2_seeded(x, y, it["family"].astype(str).to_numpy(object), np.median, 100 * B, 0)      # the plain algorithm, one rng.integers per replicate
    assert h1f["B"] == 100 * B and h1f["n_clusters"] == 2 and h1f["seed"] == 0
    assert (h1f["L_F"], h1f["U_F"], h1f["p"]) == (ref["lo"], ref["hi"], ref["p"]) and h1f["label"] == ("SUPPORTED-F" if ref["hi"] < 0 else "NOT SHOWN-F")
    assert s["hypotheses"]["H1"]["pair"]["line"] == f"families as units: [{ref['lo']:.2f}, {ref['hi']:.2f}], H1-F: {h1f['label']}"
    assert s["replication"]["R1"]["word"] == "REPLICATED" and s["replication"]["R1"]["label_comparison"] == "SAME LABEL" and s["replication"]["R1"]["first_test"]["lo"] == -7.0
    assert "families as units" in (happy["out"] / "summary_arms.md").read_text() and s["ship"]["table_row"] in (1, 2, 3)


def test_labels_and_flags_that_read_a_root_with_k_plates_on_the_fallback_carry_the_words_and_a_fallback_item_is_not_changed(tmp_path, world, happy):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"], break_plates={"main": 1, "v3b_nom": 2, "rep2": 3})        # n = 36: the fallback band is 1 to 3 failed plates
    C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    s = C.run_score(env["roots"], tmp_path / "id", tmp_path / "out", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet)
    assert [s["stage1"][n]["status"] for n in ("main", "v3b_nom", "rep2", "rep3")] == ["FALLBACK", "FALLBACK", "FALLBACK", "PASSED"]
    h = s["hypotheses"]
    assert h["H1"]["label_printed"] == h["H1"]["label"] + " with 1 plate on the fallback" and h["HA2"]["fallback_note"] == "with 1 plate on the fallback"
    assert h["HA5"]["fallback_note"] == "with 1 plate on the fallback (main); with 3 plates on the fallback (rep2)" and "fallback_note" not in h["R6"]
    f = s["flags"]["C1"]
    assert f[1]["fallback_note"] == "with 1 plate on the fallback" and f[2]["fallback_note"] == "with 2 plates on the fallback" and f[3]["fallback_note"] == f[1]["fallback_note"]
    assert s["ship"]["fallback_note"] == "with 1 plate on the fallback (main); with 2 plates on the fallback (v3b_nom); with 3 plates on the fallback (rep2)" and s["ship"]["ships_printed"].startswith(s["ship"]["ships"] + " with 1")
    assert s["hypotheses"]["H1"]["h1f"]["label_printed"].endswith("with 1 plate on the fallback") and "with 1 plate on the fallback" in (tmp_path / "out" / "summary_arms.md").read_text()
    n_changed = lambda sm: sm["roots"]["main"]["facts"]["changed_items"]["T2_C1"]["found_items"]
    assert n_changed(s) == n_changed(happy["summary"]) - 1                                         # the chip on the failed plate takes the fallback: it is not a changed item (4.1)


def test_main_not_tested_reports_not_decided_and_every_flag_as_raised_but_still_runs_r6_and_the_replication(tmp_path, world, capsys):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"], break_plates={"main": 4})        # 4 > floor(0.10 * 36) = 3
    assert C.main(["identity", "--roots", str(env["roots_json"]), "--out", str(tmp_path / "id"), "--prior", str(PRIOR_PATH)]) == 2
    assert "identity main: FAILED stage 1, NOT TESTED" in capsys.readouterr().out
    assert C.main(["score", "--roots", str(env["roots_json"]), "--identity", str(tmp_path / "id"), "--out", str(tmp_path / "out"), "--prior", str(PRIOR_PATH), "--first-test", str(env["first"]),
                   "--boot", str(B), "--seeds", "1"]) == 0
    assert "H1 n/a" in capsys.readouterr().out
    s = json.loads((tmp_path / "out" / "summary_arms.json").read_text())
    h = s["hypotheses"]
    assert all(h[k]["label"] == "NOT TESTED" for k in ("H1", "HA1", "HA2", "HA3", "HA4", "HA5")) and h["H1"]["h1f"]["label"] == "NOT TESTED" and "D1" not in s["contrasts"] and "D1" in s["contrasts_missing"]
    assert s["ship"]["ships"] == "not decided" and s["ship"]["table_row"] == 4 and s["ship"]["three_captures"]["test"] == "R6" and s["ship"]["three_captures"]["arm"] == "R0"      # H1 NOT TESTED: R6 and D6t of R0 decide the recommendation
    for arm in C.FLAG_ARMS:
        assert [n for n in s["flags"][arm]["flagged"] if n < 5] == [1, 2, 3, 4] and not any(s["flags"][arm][str(n)]["evaluated"] for n in (1, 2, 3, 4))
    assert s["roots"]["main"]["not_scored"].startswith("stage 1 NOT TESTED (4 of 36") and s["roots"]["main"]["stage1"]["status"] == "NOT TESTED" and "main" not in s["absolute"]
    assert h["R6"]["label"] in ("SUPPORTED", "NOT SHOWN") and s["replication"]["R1"]["word"] == "REPLICATED"           # R6 needs the chain's own runs only; R1 to R5 are the unchanged scorer's labels
    assert all(s["sensitivity"][k]["status"].startswith("missing") for k in ("S3", "S5", "S13", "S19")) and not (tmp_path / "out" / "joined" / "items_main.csv").exists()
    assert "not decided" in (tmp_path / "out" / "summary_arms.md").read_text()


def test_r0_is_the_published_volume_the_replay_v_stock_is_only_compared_and_a_non_row_takes_the_run_files_volume(tmp_path, world, monkeypatch):
    env = build_all(tmp_path, world, names=["main"])
    rd = C.load_root("main", env["roots"]["main"])
    runs = C.read_run_tables(env["roots"]["main"]["runs_dir"])[0]
    tv = rd.tv.copy()
    tv["v_stock"] = tv["v_stock"] * (1 + 1e-10)                                                    # within 1e-6 relative of the published volume (and of the plate totals): still served, R0 stays the published number
    j = C.stage1_join("main", rd.items, rd.scenes, tv, runs)
    found = j.items["found"].to_numpy(int) == 1
    assert int(j.items["served"].sum()) == int(found.sum()) and bool(j.tv["vhat_match"].all()) and (j.tv["v_stock"] != j.tv["r0v"]).any()
    assert np.array_equal(j.items["V_R0"].to_numpy(float), np.where(found, j.items["V_hat"].to_numpy(float), 0.0))
    j2 = C.stage2_arms(j, C.load_prior(PRIOR_PATH))
    assert np.array_equal(j2.items["V_R0"].to_numpy(float), np.where(found, j2.items["V_hat"].to_numpy(float), 0.0))
    nonrow = ~j.tv["is_row"].to_numpy(bool)
    assert nonrow.any() and np.array_equal(j.tv.loc[nonrow, "r0v"].to_numpy(float), np.full(int(nonrow.sum()), 10.0))      # the gravy: the run file's volume_pipeline_ml (10 mL)
    r2 = runs.copy()
    r2.loc[(r2["scene"] == "t000") & (r2["item"] == 3), "volume_pipeline_ml"] = np.nan
    r2.loc[(r2["scene"] == "t000") & (r2["item"] == 3), "volume_ml"] = 20.0                         # no pipeline volume: the field volume_ml (M4); the replay says 10 mL, the published volume 20 mL: the item fails stage 1
    j3 = C.stage1_join("main", rd.items, rd.scenes, rd.tv, r2)
    g = j3.tv[(j3.tv["scene"] == "t000") & (j3.tv["chain_item_id"] == 3)].iloc[0]
    assert g["r0v"] == 20.0 and bool(g["served"]) is False and j3.facts["fallback_plates"] == ["t000"]
    with pytest.raises(C.Refused, match="does not hold"):
        C.stage1_join("main", rd.items, rd.scenes, rd.tv, runs[~((runs["scene"] == "t000") & (runs["item"] == 3))])
    monkeypatch.setattr(C, "read_run_tables", lambda *a, **k: (pd.DataFrame(), {}, {}, []))
    with pytest.raises(C.Refused, match="no run JSON"):
        C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    assert not (tmp_path / "id").exists()


def test_run_command_does_stage_2_at_once_only_when_every_root_passed_outright(tmp_path, world, capsys):
    def args(env, d):
        return ["--roots", str(env["roots_json"]), "--identity-out", str(d / "id"), "--out", str(d / "out"), "--prior", str(PRIOR_PATH), "--first-test", str(env["first"]), "--boot", str(B), "--seeds", "1"]
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"])
    assert C.main(["run"] + args(env, tmp_path)) == 0
    out = capsys.readouterr().out
    assert out.count("identity ") == 4 and out.count("PASSED") == 4 and "run: stage 2 written" in out and (tmp_path / "out" / "summary_arms.json").is_file()
    b = tmp_path / "b"
    b.mkdir()
    env2 = build_all(b, world, names=["main", "v3b_nom", "rep2", "rep3"], break_plates={"rep2": 1})
    assert C.main(["run"] + args(env2, b)) == 2
    out2 = capsys.readouterr().out
    assert "stage 1 ended" in out2 and "identity rep2: FAILED stage 1" in out2 and not (b / "out").exists() and not re.search(r"\d+\.\d+", out2.split("stage 1 ended")[0])           # nothing of any arm is printed
    assert C.main(["score", "--roots", str(env2["roots_json"]), "--identity", str(b / "id"), "--out", str(b / "out"), "--prior", str(PRIOR_PATH), "--first-test", str(env2["first"]), "--boot", str(B), "--seeds", "1"]) == 0
    assert (b / "out" / "summary_arms.json").is_file()


def rt(path, **kw):
    return pd.read_csv(path, float_precision="round_trip", **kw)


def test_s3_gives_family_clustered_intervals_for_d2_d3_d6_d9_by_boot2s_draws_and_none_for_d1_d4_d5(happy):
    s3 = happy["summary"]["sensitivity"]["S3"]
    assert set(s3) >= {"D2", "D3", "D6", "D9", "D4", "D5", "B"} and "D1" not in s3 and s3["D4"]["defined"] is False and s3["D5"]["defined"] is False and s3["B"] == B
    it = [rt(happy["out"] / "joined" / f"items_{r}.csv") for r in ("main", "rep2", "rep3")]
    fam = it[0]["family"].astype(str).to_numpy(object)
    e = lambda d, arm: 100 * np.abs(d[f"V_{arm}"].to_numpy() / d["V_g"].to_numpy() - 1)
    for cid, arm in (("D2", "C1"), ("D3", "C2")):
        ref = FS.boot2(e(it[0], arm), e(it[0], "R0"), fam, np.median, B)
        assert all(s3[cid][k] == ref[k] for k in ("point", "lo", "hi", "p")) and s3[cid]["n_clusters"] == 2
    for cid, arm in (("D6", "T2_C1"), ("D9", "R0")):
        cons = np.median(np.stack([d[f"V_{arm}"].to_numpy() for d in it], axis=1), axis=1)
        ref = FS.boot2(100 * np.abs(cons / it[0]["V_g"].to_numpy() - 1), e(it[0], arm), fam, np.median, B)
        assert all(s3[cid][k] == pytest.approx(ref[k], abs=1e-12) for k in ("point", "lo", "hi", "p"))


def test_s12b_d6_and_d9_on_the_items_found_in_all_three_captures_and_the_s16_sentence(happy):
    sens = happy["summary"]["sensitivity"]
    it = [rt(happy["out"] / "joined" / f"items_{r}.csv") for r in ("main", "rep2", "rep3")]
    all3 = np.all(np.stack([d["found"].to_numpy(int) == 1 for d in it], axis=1), axis=1)
    assert 0 < all3.sum() < len(all3) and sens["S12b"]["D6"]["n_items_found_in_all_three"] == int(all3.sum()) == sens["S12b"]["D9"]["n_items_found_in_all_three"]
    cons = np.median(np.stack([d["V_T2_C1"].to_numpy() for d in it], axis=1), axis=1)
    x, y = 100 * np.abs(cons / it[0]["V_g"].to_numpy() - 1), 100 * np.abs(it[0]["V_T2_C1"].to_numpy() / it[0]["V_g"].to_numpy() - 1)
    ref = FS.boot2(x[all3], y[all3], it[0]["scene"].to_numpy(object)[all3], np.median, B)
    assert all(sens["S12b"]["D6"][k] == pytest.approx(ref[k], abs=1e-12) for k in ("point", "lo", "hi", "p"))
    assert "seed 0" in sens["S16"]["label_of_record"] and "changes no label" in sens["S16"]["label_of_record"]


def test_s13_is_printed_for_every_root_that_proceeds_with_the_fallback_and_for_the_consensus(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"], break_plates={"v3b_nom": 2, "rep2": 3})
    C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    s = C.run_score(env["roots"], tmp_path / "id", tmp_path / "out", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet)
    s13 = s["sensitivity"]["S13"]
    assert s13["plates_left_out"] == [] and set(s13["roots"]) == {"sensor_nom", "rep2"}
    assert len(s13["roots"]["sensor_nom"]["plates_left_out"]) == 2 and len(s13["roots"]["rep2"]["plates_left_out"]) == 3
    assert s13["roots"]["rep2"]["n_items"] < s["roots"]["rep2"]["facts"]["scored_items"]
    cw = s13["consensus_without_fallback_plates"]
    assert len(cw["plates_left_out"]) == 3 and cw["D6"]["n"] < s["contrasts"]["D6"]["n"] and "D9" in cw


def test_d8_d8e_and_s17_are_also_computed_for_v3b_nom(happy):
    s = happy["summary"]
    assert "D8_nom" in s["contrasts"] and "D8e_nom" in s["contrasts"] and s["contrasts"]["D8_nom"]["n"] > 0 and C.KCAL_SCORE_ROLES == ("main", "sensor_nom")
    assert set(s["sensitivity"]["S17"]["readouts"]) == {"main", "sensor_nom"}


def test_d6t_of_r0_needs_the_repeat_captures_scored_and_a_plate_without_a_scored_item_is_not_counted(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"], break_plates={"rep2": 4})                        # rep2 NOT TESTED
    C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    s = C.run_score(env["roots"], tmp_path / "id", tmp_path / "out", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet)
    assert "D6t_R0" in s["contrasts"] and "D6t" in s["contrasts_missing"] and "D9" in s["contrasts"] and s["ship"]["three_captures_recommended"] is False
    rd = C.load_root("main", env["roots"]["main"])
    runs = C.read_run_tables(env["roots"]["main"]["runs_dir"])[0]
    extra = pd.concat([rd.scenes, rd.scenes.iloc[[0]].assign(scene="t999")], ignore_index=True)
    j = C.stage1_join("main", rd.items, extra, rd.tv, runs)
    assert len(j.plates) == len(rd.scenes) and j.facts["plates_without_scored_item"] == ["t999"] and "t999" not in set(j.plates["scene"])


def test_check_sealed_mode_reads_the_exit_block_of_the_manifest(tmp_path):
    def chk(man, dev=False):
        p = tmp_path / "m.json"
        p.write_text(json.dumps(man))
        return C.check_sealed_mode(p, dev)
    assert "no sealed_mode block" in chk({"rows": 1})[0] and chk({"rows": 1}, True) == []                  # version 5: refused unless the development option is given
    for code in (0, 1, 6, None, True):                                                                     # version 6: the code is recorded and decides nothing
        assert chk({"sealed_mode": {"exit": {"case": "x", "code": code}}}) == []
    assert "without the exit" in chk({"sealed_mode": {"seal": "x"}})[0]
    assert "does not exist" in C.check_sealed_mode(tmp_path / "none.json")[0]


def test_r0_of_a_non_row_takes_the_pipeline_volume_before_volume_ml_and_kept_items_carry_the_published_volume(tmp_path, world):
    env = build_all(tmp_path, world, names=["main"])
    rd = C.load_root("main", env["roots"]["main"])
    runs = C.read_run_tables(env["roots"]["main"]["runs_dir"])[0]
    r3 = runs.copy()
    sel = (r3["scene"] == "t002") & (r3["item"] == 3)
    r3.loc[sel, "volume_pipeline_ml"], r3.loc[sel, "volume_ml"] = 12.0, 30.0                       # both fields present and different: the pipeline volume is the published one (M4)
    j4 = C.stage1_join("main", rd.items, rd.scenes, rd.tv, r3)
    assert j4.tv[(j4.tv["scene"] == "t002") & (j4.tv["chain_item_id"] == 3)].iloc[0]["r0v"] == 12.0
    tvp = rd.tv.copy()
    tvp["v_stock"] = tvp["v_stock"] * (1 + 1e-10)                                                  # the replay's v_stock differs from the published volume in the last digits: it is only compared
    j2 = C.stage2_arms(C.stage1_join("main", rd.items, rd.scenes, tvp, runs), C.load_prior(PRIOR_PATH))
    kept = C.build_kept(j2, runs)
    rows = kept["is_row"].to_numpy(int) == 1
    assert np.array_equal(kept.loc[rows, "v_stock"].to_numpy(float), kept.loc[rows, "V_hat"].to_numpy(float)) and (kept.loc[~rows, "v_stock"] == 10.0).all()
    assert (kept["tv_v_stock"] != kept["v_stock"]).any() and bool(kept["served"].all() or kept["served"].sum() > 0)
