"""tools.mf3_redraw_summary (result of the stage-2a re-draw of the dead EASY-single scenes): synthetic summaries only."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

PIPE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PIPE))
from tools import mf3_redraw_summary as S                # noqa: E402

SPLIT = [{"category": "apple", "object": "o0", "scene_id": "s998000", "split": "DEV"}, {"category": "apple", "object": "o1", "scene_id": "s998001", "split": "DEV"},
         {"category": "kiwi", "object": "o2", "scene_id": "s998002", "split": "DEV"}, {"category": "cabbage", "object": "o3", "scene_id": "s998003", "split": "TEST"},
         {"category": "cabbage", "object": "o4", "scene_id": "s998004", "split": "TEST"}]


def att(seed, status, gates=None):
    return {"status": status, "seed": seed, "reason": None, "failed_gates": {"T6": gates} if gates else {}, "warned_gates": {}, "recipe_flags": {}}


def first_pass():
    sc = {"s998000": {"status": "done", "attempt_used": 0, "seed_used": 999, "listed": True, "attempts": {"0": att(999, "done")}},
          "s998001": {"status": "done", "attempt_used": 1, "seed_used": 1999, "listed": True, "attempts": {"0": att(999, "failed", ["gate:E2_near_plane"]), "1": att(1999, "done")}},
          "s998002": {"status": "dead", "attempts": {"0": att(999, "failed", ["gate:E2_near_plane"]), "1": att(1999, "failed", ["gate:E2_near_plane"])}},
          "s998003": {"status": "dead", "attempts": {"0": att(999, "failed", ["gate:E2_near_plane"]), "1": att(1999, "failed", ["gate:E2_near_plane"])}},
          "s998004": {"status": "done", "attempt_used": 0, "seed_used": 999, "listed": True, "attempts": {"0": att(999, "done")}}}
    return {"scenes": sc, "counts": {"done": 3, "dead": 2, "in_progress": 0, "pending": 0, "total": 5}, "attempt_used_counts": {"0": 2, "1": 1}}


def final(restore_both=False):
    f = json.loads(json.dumps(first_pass()))
    sc = f["scenes"]
    sc["s998002"] = {"status": "done", "attempt_used": 2, "seed_used": 2999, "listed": True, "redraw": True, "gpu_host": "n1", "gpu": "H100",
                     "attempts": {"0": att(999, "failed", ["gate:E2_near_plane"]), "1": att(1999, "failed", ["gate:E2_near_plane"]), "2": att(2999, "done")}}
    if restore_both:
        sc["s998003"] = {"status": "done", "attempt_used": 4, "seed_used": 4999, "listed": True, "redraw": True,
                         "attempts": {"0": att(999, "failed"), "1": att(1999, "failed"), "2": att(2999, "failed", ["gate:E2_near_plane"]), "3": att(3999, "failed", ["gate:E2_near_plane", "gate:F3_depth_vs_clean"]), "4": att(4999, "done")}}
        f["counts"] = {"done": 5, "dead": 0, "in_progress": 0, "pending": 0, "total": 5}
    else:
        sc["s998003"]["attempts"].update({str(k): att(1000 * k + 999, "failed", ["gate:E2_near_plane"]) for k in (2, 3, 4, 5)})
        f["counts"] = {"done": 4, "dead": 1, "in_progress": 0, "pending": 0, "total": 5}
    f["redrawn_scenes"] = sorted(s for s, e in sc.items() if e.get("redraw"))
    f["attempt_used_counts"] = {"0": 2, "1": 1, "2": 1} if not restore_both else {"0": 2, "1": 1, "2": 1, "4": 1}
    return f


def test_result_tables_and_counts(tmp_path):
    res = S.build(first_pass(), final(), SPLIT, tmp_path)
    assert res["problems"] == [] and res["restored"] == ["s998002"] and res["still_dead"] == ["s998003"] and res["not_finished"] == [] and res["redrawn_scenes"] == ["s998002"]
    assert res["before"]["by_split"]["DEV"] == {"planned_scenes": 3, "planned_categories": 2, "done_scenes": 2, "listed_scenes": 2, "categories_with_a_scene": 1, "dead_scenes": ["s998002"], "categories_without_a_scene": ["kiwi"]}
    assert res["after"]["by_split"]["DEV"]["done_scenes"] == 3 and res["after"]["by_split"]["DEV"]["categories_without_a_scene"] == [] and res["after"]["by_split"]["TEST"]["dead_scenes"] == ["s998003"]
    assert res["after"]["by_split"]["TEST"]["done_scenes"] == 1 and res["after"]["by_split"]["TEST"]["categories_with_a_scene"] == 1
    assert res["untouched"] == {"n_done_in_first_pass": 3, "n_changed": 0, "changed": []} and res["seeds_used_by_restored"] == {"s998002": 2999}
    assert res["categories"] == {"n_categories": 3, "n_categories_with_a_scene_before": 2, "n_categories_with_a_scene_after": 3}
    rows = list(csv.DictReader(open(tmp_path / "redraw_result.tsv"), delimiter="\t"))
    assert [r["sid"] for r in rows] == ["s998002", "s998003"] and rows[0]["restored"] == "1" and rows[0]["attempt_used"] == "2" and rows[0]["seed_used"] == "2999" and rows[0]["option_changed"] == "none"
    assert rows[0]["first_pass_seeds"] == "999,1999" and rows[0]["redraw_attempts"] == "a2:seed2999:done" and rows[0]["split_v2"] == "DEV" and rows[0]["category"] == "kiwi" and rows[0]["gpu"] == "H100"
    assert rows[1]["restored"] == "0" and rows[1]["status_after"] == "dead" and rows[1]["n_redraw_attempts"] == "4" and rows[1]["redraw_attempts"].startswith("a2:seed2999:failed(gate:E2_near_plane) a3:seed3999:failed")
    cats = {r["category"]: r for r in csv.DictReader(open(tmp_path / "counts_by_category.tsv"), delimiter="\t")}
    assert cats["kiwi"]["done_before"] == "0" and cats["kiwi"]["done_after"] == "1" and cats["kiwi"]["restored"] == "s998002" and cats["cabbage"]["done_after"] == "1" and cats["apple"]["restored"] == ""
    assert json.loads((tmp_path / "counts.json").read_text())["restored"] == ["s998002"]


def test_both_restored_and_the_failed_gates_of_a_failed_redraw(tmp_path):
    res = S.build(first_pass(), final(restore_both=True), SPLIT, tmp_path)
    assert res["problems"] == [] and res["restored"] == ["s998002", "s998003"] and res["still_dead"] == [] and res["after"]["by_split"]["TEST"]["done_scenes"] == 2
    rows = {r["sid"]: r for r in csv.DictReader(open(tmp_path / "redraw_result.tsv"), delimiter="\t")}
    assert rows["s998003"]["redraw_attempts"] == "a2:seed2999:failed(gate:E2_near_plane) a3:seed3999:failed(gate:E2_near_plane,gate:F3_depth_vs_clean) a4:seed4999:done"


def test_checks_catch_a_changed_finished_scene_and_a_missing_redraw_flag(tmp_path):
    f = final()
    f["scenes"]["s998001"]["seed_used"] = 2999                       # a scene finished in the first pass whose seed changed
    f["scenes"]["s998002"]["redraw"] = False
    res = S.build(first_pass(), f, SPLIT, tmp_path)
    assert res["untouched"]["changed"] == ["s998001"]
    assert any("s998001" in p for p in res["problems"]) and any("does not mark it as a re-draw" in p for p in res["problems"]) and any("redrawn_scenes" in p for p in res["problems"])
    g = final()
    g["scenes"]["s998002"]["attempt_used"] = 1
    assert any("a re-draw has attempt 2 or later" in p for p in S.build(first_pass(), g, SPLIT, tmp_path)["problems"])
    h = final()
    h["problems"] = ["x: done marker but y"]
    assert any("the lists' own problems" in p for p in S.build(first_pass(), h, SPLIT, tmp_path)["problems"])


def test_render_seconds_and_sacct_hours(tmp_path):
    render = [{"sid": "s998002", "stage": st, "secs": str(v), "attempt": str(k)} for k, sts in ((0, (("gen", 300),)), (2, (("gen", 300), ("T2", 400), ("T6", 900), ("qa", 60), ("variants", 140))), (3, (("gen", 100),)))
              for st, v in sts] + [{"sid": "s998000", "stage": "gen", "secs": "999", "attempt": "2"}]
    r = S.render_seconds(render, {"s998002", "s998003"})
    assert r["n_attempts_run"] == 2 and r["total_stage_seconds"] == 1900.0 and r["stage_seconds"] == {"T2": 400.0, "T6": 900.0, "gen": 400.0, "qa": 60.0, "variants": 140.0}
    assert r["seconds_per_attempt"] == {"s998002 a2": 1800.0, "s998002 a3": 100.0} and r["total_stage_hours"] == pytest.approx(1900 / 3600)
    sac = [{"JobID": "35810332_0", "JobName": "mf3_scene", "Elapsed": "01:00:00", "State": "COMPLETED", "AllocTRES": "cpu=6,gres/gpu=1,mem=32G"},
           {"JobID": "35810332_1", "JobName": "mf3_scene", "Elapsed": "1-00:30:00", "State": "CANCELLED by 1", "AllocTRES": "cpu=6,gres/gpu=1"},
           {"JobID": "35810332_1.batch", "JobName": "batch", "Elapsed": "05:00:00", "State": "COMPLETED", "AllocTRES": "cpu=6"},
           {"JobID": "35810333", "JobName": "mf3_final", "Elapsed": "00:02:00", "State": "COMPLETED", "AllocTRES": "cpu=2"}]
    s = S.sacct_hours(sac)
    assert s["n_array_tasks"] == 2 and s["gpu_hours"] == pytest.approx(1.0 + 24.5) and s["states"] == {"COMPLETED": 1, "CANCELLED": 1}
    res = S.build(first_pass(), final(), SPLIT, tmp_path, render, sac)
    assert res["render_seconds_redraw"]["n_attempts_run"] == 2 and res["sacct"]["n_array_tasks"] == 2


def test_cli(tmp_path):
    b, a, sp = tmp_path / "b.json", tmp_path / "a.json", tmp_path / "split.tsv"
    b.write_text(json.dumps(first_pass()))
    a.write_text(json.dumps(final()))
    sp.write_text("category\tobject\tscene_id\tsplit\n" + "".join(f"{r['category']}\t{r['object']}\t{r['scene_id']}\t{r['split']}\n" for r in SPLIT))
    rt = tmp_path / "rt.tsv"
    rt.write_text("s998002\tgen\t300\tn1\tH100\t2\t0\n")
    assert S.main(["--before", str(b), "--after", str(a), "--split", str(sp), "--render-times", str(rt), "--out", str(tmp_path / "out")]) == 0
    assert json.loads((tmp_path / "out" / "counts.json").read_text())["render_seconds_redraw"]["total_stage_seconds"] == 300.0
    bad = json.loads(a.read_text())
    bad["scenes"]["s998000"]["status"] = "dead"
    a.write_text(json.dumps(bad))
    assert S.main(["--before", str(b), "--after", str(a), "--split", str(sp), "--out", str(tmp_path / "out2")]) == 1
