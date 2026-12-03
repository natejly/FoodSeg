"""eval.plating_plan (matched-set selection) and eval.plating_analyze (tidy vs natural statistics) on synthetic inputs."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import plating_analyze as PA  # noqa: E402
from eval import plating_plan as PP  # noqa: E402


# ---- plan ------------------------------------------------------------------------------------------------

def _plan():
    scenes = {}
    meshes = []
    for sp, base in (("val", 920000), ("test", 930000), ("train", 910000)):
        for i in range(40):
            strat = ("mixed", "duplicates", "lookalike", "sparse")[i % 4]
            dish = ("plate", "bowl")[(i // 4) % 2]
            items = [{"id": f"{sp}_a{i % 3}", "name": "a", "category": "A"}, {"id": f"{sp}_b{i % 2}", "name": "b", "category": "B"}]
            scenes[f"s{base + i}"] = {"split": sp, "stratum": strat, "dish": dish, "layout": "sparse" if strat == "sparse" else "crowded", "items": items, "seed": 1}
    for sp in ("val", "test", "train"):
        for k in range(3):
            meshes.append({"id": f"{sp}_a{k}", "split": sp})
        for k in range(2):
            meshes.append({"id": f"{sp}_b{k}", "split": sp})
    # one poisoned entry: a val scene that contains a train mesh must never be selected
    scenes["s920999"] = {"split": "val", "stratum": "mixed", "dish": "plate", "layout": "crowded",
                         "items": [{"id": "train_a0", "name": "a", "category": "A"}, {"id": "val_b0", "name": "b", "category": "B"}], "seed": 1}
    return {"scenes": scenes}, {"meshes": meshes}


def test_plan_select_balanced_and_clean():
    plan, sj = _plan()
    sel = PP.select(plan, sj, {"val": 12, "test": 12}, 7)
    assert len(sel) == 24
    ids = [s for s, _ in sel]
    assert len(set(ids)) == 24 and all(980000 <= int(s[1:]) < 980012 or 985000 <= int(s[1:]) < 985012 for s in ids)
    assert all(e["split"] in ("val", "test") for _, e in sel)
    assert "s920999" not in {e["source"] for _, e in sel}
    for sp in ("val", "test"):
        cells = {(e["stratum"], e["dish"]) for _, e in sel if e["split"] == sp}
        assert len(cells) >= 4                                   # round robin over the (stratum, dish) cells
    # deterministic
    assert [s for s, _ in PP.select(plan, sj, {"val": 12, "test": 12}, 7)] == ids
    # every item mesh of a selected scene belongs to the scene's split
    ms = {m["id"]: m["split"] for m in sj["meshes"]}
    assert all(ms[it["id"]] == e["split"] for _, e in sel for it in e["items"])


def test_plan_cli_writes_files(tmp_path):
    plan, sj = _plan()
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    (tmp_path / "SPLIT.json").write_text(json.dumps(sj))
    (tmp_path / "assets_val.jsonl").write_text('{"id": "val_a0"}\n')
    (tmp_path / "assets_test.jsonl").write_text('{"id": "test_a0"}\n')
    out = tmp_path / "out"
    assert PP.main(["--plan", str(tmp_path / "plan.json"), "--split-json", str(tmp_path / "SPLIT.json"), "--assets-dir", str(tmp_path), "--out-dir", str(out),
                    "--n-val", "5", "--n-test", "5"]) == 0
    pl = json.loads((out / "plan.json").read_text())["scenes"]
    assert len(pl) == 10 and (out / "pairs.tsv").read_text().count("\n") == 10
    assert len((out / "assets_all.jsonl").read_text().splitlines()) == 2


# ---- statistics -------------------------------------------------------------------------------------------

def _row(scene, gid, arm, ape, touching=False, on_item=False, tilt=0.0, hidden=0.3, occ=0.0, vol=40.0):
    est = vol * (1 + ape / 100)
    return {"arm": arm, "scene": scene, "gid": gid, "name": f"n{gid % 3}", "vol": vol, "est": est, "missed": False, "ape": ape, "signed": ape,
            "abs_log": abs(np.log(est / vol)), "split": "test", "stratum": "mixed", "dish": "plate", "touching_gt": touching, "hid_gt": None,
            "touching": touching, "n_contacts": int(touching), "support": "item" if on_item else "dish", "on_item": on_item, "leaning": False,
            "tilt_flat": tilt, "tilt_axis": tilt, "tilt_scan": tilt, "flipped": False, "vis_any": 1 - hidden, "hidden": hidden, "occluded": occ,
            "contact_area": 0.0, "dish_contact": 100.0, "mesh_metrics": True}


def _synthetic(n_scenes=30, seed=0, touching_effect=30.0):
    rng = np.random.default_rng(seed)
    tid, nat = [], []
    for s in range(n_scenes):
        sc = f"s98{s:04d}"
        for g in range(1, 5):
            base = float(abs(rng.normal(10, 3)))
            tid.append(_row(sc, g, "tidy", base, touching=g >= 3))
            touch = g >= 3
            nat.append(_row(sc, g, "natural", base + (touching_effect if touch else 0.0) + float(rng.normal(0, 2)), touching=touch, hidden=0.3 + 0.1 * touch))
    return {"tidy": tid, "natural": nat}


def test_cluster_boot_median_and_diff():
    rows = _synthetic()
    m = PA.cluster_boot_median(rows["natural"], "ape", 300)
    assert m[1] < m[0] < m[2] and m[3] == 120
    d = PA.cluster_boot_diff(rows["natural"], rows["natural"], "ape", 300, fa=lambda r: r["touching"], fb=lambda r: not r["touching"])
    assert d[1] > 15 and d[3] == 60 and d[4] == 60                # touching items are ~30 points worse and the CI excludes 0
    nt = PA.cluster_boot_diff(rows["tidy"], rows["tidy"], "ape", 300, fa=lambda r: r["gid"] >= 3, fb=lambda r: r["gid"] < 3)
    assert nt[1] < 0 < nt[2]                                      # no effect in the tidy arm
    pd = PA.paired_item_delta(rows["natural"], rows["tidy"], "ape", 300, filt=lambda r: r["touching"])
    assert 25 < pd[0] < 35 and pd[1] > 20


def test_factor_model_ranks_touching_first():
    rows = _synthetic(touching_effect=60.0)
    fm = PA.factor_model(rows["natural"], B=100)
    c = {f: abs(v["coef"]) for f, v in fm["factors"].items()}
    assert max(c, key=c.get) in ("touching", "hidden")             # hidden is collinear with touching in this fixture
    assert fm["factors"]["touching"]["lo"] > 0 or fm["factors"]["hidden"]["lo"] > 0
    assert 0 < fm["r2"] <= 1


def test_report_runs_and_has_the_sections():
    rows = _synthetic()
    txt, res = PA.report(rows, B=100)
    for h in ("Headline", "Touching penalty", "Natural arm by factor", "Which factor matters most"):
        assert h in txt
    assert res["touch"]["natural"]["diff"][0] > 15 and abs(res["touch"]["tidy"]["diff"][0]) < 10
    assert res["delta"]["item_paired"][0] >= 0


def test_item_rows_join_metrics():
    arm = {"scenes": {"s980000": {"gt": {1: {"vol": 30.0, "est": 36.0, "missed": False, "name": "a", "touching": True, "hid": 0.2},
                                          2: {"vol": 20.0, "est": 0.0, "missed": True, "name": "b", "touching": False, "hid": None}}}}}
    metrics = {"s980000": {"items": [{"id": 1, "touching": True, "n_contacts": 2, "support": "item", "leaning": False, "tilt_flat_deg": 40.0, "tilt_axis_deg": 30.0, "tilt_scan_deg": 150.0,
                                       "vis_any": 0.7, "hidden_frac": 0.3, "occ_items": 0.1}]}}
    rows = PA.item_rows(arm, "natural", metrics, {"s980000": {"split": "val", "stratum": "mixed", "dish": "bowl"}}, {}, "natural")
    r1, r2 = sorted(rows, key=lambda r: r["gid"])
    assert abs(r1["ape"] - 20.0) < 1e-9 and r1["on_item"] and r1["flipped"] and r1["touching"] and r1["mesh_metrics"]
    assert r2["missed"] and abs(r2["ape"] - 100.0) < 1e-9 and not r2["mesh_metrics"]
