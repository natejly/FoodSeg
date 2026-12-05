"""tools.mf3_plan: the names table, the EASY-single selection / split / scene ids and the generator files.  Synthetic inputs only (no cluster data, no committed pool); the expected
selections and splits are computed here with hashlib, independently of the module."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import confirmcap as CC  # noqa: E402
from synth import collision  # noqa: E402
from synth import density  # noqa: E402
from tools import mf3_plan as P  # noqa: E402


def sel_hash(oid: str) -> str:
    return hashlib.sha256(f"easy-select-v1|{oid}".encode()).hexdigest()


def spl_hash(oid: str) -> str:
    return hashlib.sha256((oid + "easy-split-v1").encode()).hexdigest()


POOL_KEYS = {"mass_g": 100.0, "procedural": False, "generated": False, "watertight": True, "color": None, "object": "x", "volume_source": "mesh_weld", "volume_ok": True,
             "container_shaped": False, "id": "", "source": "metafood3d", "name": "", "category": "", "path": "", "fmt": "obj", "to_m": 1.0, "volume_ml": 100.0, "extent_m": [0.05, 0.05, 0.05],
             "n_faces": 10, "fndds_code": 1, "kcal": 50.0, "protein_g": 1.0, "fat_g": 1.0, "carb_g": 1.0, "ref_volume_ml": 100.0, "watertight_trimesh": True, "volume_trimesh_ml": 100.0,
             "up_axis": "Z", "serve": "plated", "kind": "mesh", "split": None, "density_g_ml": 0.9, "leakage_note": "n", "pool": "v2_extra33", "status": "usable", "audit_flags": [],
             "mass_suspect": False}
OPEN_KEYS = {"mass_g": None, "procedural": False, "generated": False, "watertight": True, "color": None, "object": "x", "volume_source": "mesh_filled", "volume_ok": True,
             "container_shaped": False, "id": "", "source": "polyhaven", "name": "", "category": "", "path": "", "fmt": "gltf", "to_m": 1.0, "up_axis": "Z", "role": "food",
             "pool_kind": "asset", "pool": "polyhaven_food", "licence": "CC0", "attribution": "a", "url": "u", "mass_source": "density_table", "open_ok": True, "open_reason": None,
             "volume_ml": 100.0, "closure": "closed_after_weld", "bodies": 1, "extent_m": [0.06, 0.06, 0.07], "n_faces": 100, "serve": "whole_produce", "plate_ok": False,
             "density_g_ml": 0.8, "texture": {"lab": [40.0, 10.0, 10.0]}, "collision": {"file": "", "n_parts": 1}}
ELIG_COLS = ("id", "category", "pool_status", "volume_ml", "circ_cm", "plate_ok_volume", "plate_ok_footprint", "plate_eligible_hull", "plate_reason", "plate_eligible_boxfallback")
EXPO_COLS = ("id", "in_dev21", "in_val95", "in_train150_plan", "in_sealed285", "in_e2e299", "in_early_sets")


def pool_row(oid, name, cat, status="usable", vs="mesh_weld", vol=120.0, **over):
    r = dict(POOL_KEYS, id=oid, name=name, category=cat, object=oid.split("_", 2)[-1], status=status, volume_source=vs, volume_ml=vol, ref_volume_ml=round(vol, 2),
             path=f"/nfs/x/{oid}.obj", mass_g=vol * 1.5)
    r.update(over)
    return r


def open_row(oid, cat, vol=100.0, closure="closed_after_weld", **over):
    r = dict(OPEN_KEYS, id=oid, name=cat, category=cat, object=oid, volume_ml=vol, closure=closure, path=f"/nfs/o/{oid}.gltf", collision={"file": f"{oid}.v2.npz", "n_parts": 2})
    r.update(over)
    return r


def write_world(tmp: Path, easy_final=None, extra_pool=(), extra_open=()):
    """A small universe.  MetaFood3D: apple x5 (3 weld + 2 repaired; the weld ones have the LARGEST selection hash, the repaired ones the smallest, so the closure class matters), pear x2,
    plum, fig (single objects: one with an even first hash digit of the split rule, one odd), kiwi, melon_1 (usable, not plate eligible), melon_2 (downranked, eligible), grape (downranked).
    Open: kiwi (closed_after_fill, 100 mL), lime (closed, 50 mL), pomegranate (744 mL), a cake that is not open_ok, a surface."""
    apples = [f"metafood3d_Apple_apple_{i}" for i in range(1, 60)]
    by_hash = sorted(apples, key=sel_hash)
    weld, repaired = by_hash[-3:], by_hash[:2]
    plums = [f"metafood3d_Plum_plum_{i}" for i in range(1, 40)]
    even = next(i for i in plums if spl_hash(i)[0] in "02468ace")
    figs = [f"metafood3d_Fig_fig_{i}" for i in range(1, 40)]
    odd = next(i for i in figs if spl_hash(i)[0] not in "02468ace")
    spec = ([(i, "apple", "Apple", "usable", "mesh_weld", 1) for i in weld] + [(i, "apple", "Apple", "usable", "mesh_repaired_meshfix", 1) for i in repaired]
            + [("metafood3d_Pear_pear_1", "pear", "Pear", "usable", "mesh_weld", 1), ("metafood3d_Pear_pear_2", "pear", "Pear", "usable", "mesh_repaired_meshfix", 1)]
            + [(even, "plum", "Plum", "usable", "mesh_weld", 1), (odd, "fig", "Fig", "usable", "mesh_weld", 1), ("metafood3d_Kiwi_new_kiwi_1", "kiwi", "Kiwi", "usable", "mesh_weld", 1),
               ("metafood3d_Melon_melon_1", "melon", "Melon", "usable", "mesh_weld", 0), ("metafood3d_Melon_melon_2", "melon", "Melon", "usable_downranked", "mesh_weld", 1),
               ("metafood3d_Grape_grape_1", "grape", "Grape", "usable_downranked", "mesh_weld", 0)])
    pool = [pool_row(i, n, c, st, vs) for i, n, c, st, vs, _ in spec] + list(extra_pool)
    elig = {i: h for i, *_, h in spec}
    opn = [open_row("polyhaven_food_kiwi_01", "kiwi", 100.0, "closed_after_fill"), open_row("polyhaven_food_lime_01", "lime", 50.0, "closed"),
           open_row("polyhaven_food_pomegranate_01", "pomegranate", 744.0), open_row("polyhaven_cake", "whole cake", 2000.0, open_ok=False),
           open_row("polyhaven_surface", "wood", 1.0, role="surface")] + list(extra_open)
    d = tmp / "in"
    d.mkdir(parents=True, exist_ok=True)
    (d / "pool.jsonl").write_text("".join(json.dumps(r) + "\n" for r in pool))
    (d / "open.jsonl").write_text("".join(json.dumps(r) + "\n" for r in opn))
    (d / "elig.tsv").write_text("\t".join(ELIG_COLS) + "\n" + "".join("\t".join(str(x) for x in (r["id"], r["category"], r["status"], r["volume_ml"], "4.5", 1, 1, elig.get(r["id"], 1), "ok", 1)) + "\n" for r in pool))
    (d / "expo.tsv").write_text("\t".join(EXPO_COLS) + "\n" + "".join("\t".join((r["id"], "0", "1", "0", "0", "1", "dev40" if k % 2 else "-")) + "\n" for k, r in enumerate(pool)))
    easy_final = easy_final or {"apple": "EASY", "pear": "EASY", "plum": "EASY", "fig": "EASY", "kiwi": "EASY", "lime": "NOT", "melon": "EASY"}
    (d / "easy.tsv").write_text("category\tverdict_gpt-6-luna\tverdict_gpt-6.2-sol\tfinal\n" + "".join(f"{k}\t{v}\t{v}\t{v}\n" for k, v in easy_final.items()))
    (d / "ids_in_use.txt").write_text("s000001 4\ns000002 5\ns995362 11\n")
    res = tmp / "results"
    (res / "old").mkdir(parents=True, exist_ok=True)
    (res / "old" / "queue.jsonl").write_text(json.dumps({"sid": "s990000", "seed": 991}) + "\n" + json.dumps({"sid": "s995369", "seed": 996}) + "\n")
    (res / "old" / "list.txt").write_text("s991000\ns991001\n")
    return {"inp": {"pool": d / "pool.jsonl", "eligibility": d / "elig.tsv", "exposure": d / "expo.tsv", "open": d / "open.jsonl"}, "easy": d / "easy.tsv", "ids_in_use": d / "ids_in_use.txt",
            "results": res, "weld": weld, "repaired": repaired, "plum": even, "fig": odd, "pool": pool, "open": opn, "tmp": tmp}


def run(w, tag="a", **kw):
    out, pdir = w["tmp"] / tag / "out", w["tmp"] / tag / "plan"
    kw.setdefault("ids_in_use", w["ids_in_use"])
    kw.setdefault("results_root", w["results"])
    res = P.run_plan(w["inp"], w["easy"], out, pdir, **kw)
    return res, out, pdir


def tsv(path):
    lines = Path(path).read_text().splitlines()
    cols = lines[0].split("\t")
    return [dict(zip(cols, ln.split("\t"))) for ln in lines[1:]]


def tree_bytes(*dirs):
    return {f"{i}/{p.name}": p.read_bytes() for i, d in enumerate(dirs) for p in sorted(Path(d).iterdir()) if p.is_file()}


# ---- the names table and the funnel ---------------------------------------------------------------------------------------------------------------------------------------------
def test_names_funnel_counts_on_a_small_index(tmp_path):
    w = write_world(tmp_path)
    res = P.run_names(w["inp"], tmp_path / "o")
    f = json.loads((tmp_path / "o" / "easy_funnel.json").read_text())
    m, o, c = f["metafood3d"], f["open"], f["candidates"]
    assert (m["index_rows"], m["by_status"], m["step1_status_usable"], m["step2_plate_eligible_hull_of_usable"]) == (13, {"usable": 11, "usable_downranked": 2}, 11, 10)
    assert (m["cross_check_plate_eligible_hull_any_status"], m["cross_check_downranked_plate_eligible_left_out"], m["names_with_candidates"]) == (11, 1, 5)
    assert m["status_differs_between_index_and_eligibility_table"] == []
    assert (o["rows_total"], o["food_rows"], o["step1_food_open_ok"], o["step2_volume_le_250"], o["names_with_candidates"]) == (5, 4, 3, 2, 2)
    assert o["volume_over_250"] == ["polyhaven_food_pomegranate_01"]
    assert o["footprint_test_pending_on_cluster"] == ["polyhaven_food_kiwi_01", "polyhaven_food_lime_01"]
    assert (c["objects"], c["metafood3d"], c["open"], c["names"]) == (12, 10, 2, 6)
    assert c["names_in_both_sources"] == ["kiwi"] and c["names_open_only"] == ["lime"]
    assert res["names"] == 6
    assert f["per_name"]["melon"] == {"mf3d_index_rows": 2, "mf3d_usable": 1, "mf3d_usable_plate_eligible_hull": 0, "open_ok": 0, "open_volume_le_250": 0, "n_metafood3d": 0, "n_open": 0,
                                       "n_candidates": 0}
    assert f["per_name"]["pomegranate"]["open_ok"] == 1 and f["per_name"]["pomegranate"]["open_volume_le_250"] == 0
    rows = tsv(tmp_path / "o" / "easy_names.tsv")
    assert [r["name"] for r in rows] == ["apple", "fig", "kiwi", "lime", "pear", "plum"]                    # sorted; melon, grape, pomegranate have no candidate
    assert {r["name"]: (r["n_metafood3d"], r["n_open"], r["sources"]) for r in rows} == {
        "apple": ("5", "0", "metafood3d"), "fig": ("1", "0", "metafood3d"), "kiwi": ("1", "1", "metafood3d+polyhaven"), "lime": ("0", "1", "polyhaven"), "pear": ("2", "0", "metafood3d"),
        "plum": ("1", "0", "metafood3d")}
    assert f["names_changed_by_normalisation"] == []


def test_names_refuses_tables_that_do_not_cover_the_index(tmp_path):
    w = write_world(tmp_path)
    lines = w["inp"]["eligibility"].read_text().splitlines()
    w["inp"]["eligibility"].write_text("\n".join(lines[:-1]) + "\n")                                          # one index row has no eligibility row
    with pytest.raises(ValueError, match="differ"):
        P.run_names(w["inp"], tmp_path / "o")


# ---- selection ------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_hash_conventions_are_pinned():
    assert P.select_hash("metafood3d_Pear_pear_1") == "0df0891052916424f8ce27e2f74d7d2fbbe6c67ccf31df01428d592d5bfb43cf"       # sha256("easy-select-v1|" + id)
    assert P.split_hash("metafood3d_Pear_pear_1") == "af4b6c76c9a35cfe0fb28a57c275ded79a072bb78be5046d397743360a9f793a"        # sha256(id + "easy-split-v1"), no separator
    assert P.select_hash("polyhaven_food_kiwi_01") == "247b495ebfe207e0bb3c2b091bbf222e6d56f6d548d75b501d30f2081f3cd76d"
    assert P.split_hash("polyhaven_food_kiwi_01") == "7d6787cadd8a3eae1945725938ae6db7188122789354c3cca32b35f849d13448"


def test_selection_closure_class_first_then_hash_at_most_three_deterministic(tmp_path):
    w = write_world(tmp_path)
    uni = P.build_universe(w["inp"]["pool"], w["inp"]["eligibility"], w["inp"]["exposure"], w["inp"]["open"])
    apples = [o for o in uni["objects"] if o["name"] == "apple"]
    assert len(apples) == 5
    pure_hash_top3 = sorted((o["object"] for o in apples), key=sel_hash)[:3]
    assert set(pure_hash_top3) != set(w["weld"])                       # precondition: hash order alone would pick the repaired meshes
    ranked = P.rank_category(apples)
    assert [o["object"] for o in ranked] == sorted(w["weld"], key=sel_hash) + sorted(w["repaired"], key=sel_hash)
    assert [o["closure_class"] for o in ranked] == [0, 0, 0, 1, 1]
    easy = {"apple": "EASY", "pear": "NOT", "plum": "NOT", "fig": "NOT", "kiwi": "NOT", "lime": "NOT"}
    selected, info = P.select_and_split(uni["objects"], easy)
    assert [o["object"] for o in selected] == sorted(w["weld"])         # the 3 natively closed ones, in (name, id) order
    assert info == {"apple": {"n_candidates": 5, "n_selected": 3, "n_dev": 2, "n_test": 1, "n_metafood3d_selected": 3, "n_open_selected": 0}}
    assert {o["object"]: o["rank"] for o in selected} == {i: k for k, i in enumerate(sorted(w["weld"], key=sel_hash), 1)}
    shuffled = P.build_universe(w["inp"]["pool"], w["inp"]["eligibility"], w["inp"]["exposure"], w["inp"]["open"])["objects"][::-1]
    again, _ = P.select_and_split(shuffled, easy)
    assert [(o["object"], o["split"]) for o in again] == [(o["object"], o["split"]) for o in selected]
    for o in selected:                                                                                   # open meshes: weld / closed = class 0, fill = class 1
        assert o["kind"] == "mf3d"
    assert P.closure_class({"kind": "open", "row": {"closure": "closed"}}) == 0 and P.closure_class({"kind": "open", "row": {"closure": "closed_after_weld"}}) == 0
    assert P.closure_class({"kind": "open", "row": {"closure": "closed_after_fill"}}) == 1 and P.closure_class({"kind": "open", "row": {}}) == 1
    assert P.closure_class({"kind": "mf3d", "row": {"volume_source": "mesh_weld"}}) == 0 and P.closure_class({"kind": "mf3d", "row": {"volume_source": "mesh_repaired_meshfix"}}) == 1
    assert P.closure_class({"kind": "mf3d", "row": {"volume_source": "something_else"}}) == 1


def test_selection_takes_all_when_fewer_than_three_and_refuses_a_fourth(tmp_path):
    w = write_world(tmp_path)
    uni = P.build_universe(w["inp"]["pool"], w["inp"]["eligibility"], w["inp"]["exposure"], w["inp"]["open"])
    easy = {n: "EASY" for n in ("apple", "pear", "plum", "fig", "kiwi", "lime")}
    selected, info = P.select_and_split(uni["objects"], easy)
    assert {k: v["n_selected"] for k, v in info.items()} == {"apple": 3, "fig": 1, "kiwi": 2, "lime": 1, "pear": 2, "plum": 1}
    assert len(selected) == 10
    apples4 = [dict(o) for o in uni["objects"] if o["name"] == "apple"][:4]
    assert len(apples4) == 4
    with pytest.raises(ValueError, match="at most"):
        P.split_category(apples4)


def test_split_rule_for_three_two_and_one_object(tmp_path):
    w = write_world(tmp_path)
    uni = P.build_universe(w["inp"]["pool"], w["inp"]["eligibility"], w["inp"]["exposure"], w["inp"]["open"])
    easy = {n: "EASY" for n in ("apple", "pear", "plum", "fig", "kiwi", "lime")}
    selected, _ = P.select_and_split(uni["objects"], easy)
    got = {o["object"]: o["split"] for o in selected}
    three = sorted(w["weld"], key=spl_hash)                              # ascending digest of id + salt: DEV, DEV, TEST
    assert [got[i] for i in three] == ["DEV", "DEV", "TEST"]
    two = sorted(["metafood3d_Pear_pear_1", "metafood3d_Pear_pear_2"], key=spl_hash)
    assert [got[i] for i in two] == ["DEV", "TEST"]
    kiwis = sorted(["metafood3d_Kiwi_new_kiwi_1", "polyhaven_food_kiwi_01"], key=spl_hash)
    assert [got[i] for i in kiwis] == ["DEV", "TEST"]
    even, odd = w["plum"], w["fig"]
    assert spl_hash(even)[0] in "02468ace" and spl_hash(odd)[0] not in "02468ace"
    assert got[even] == "DEV" and got[odd] == "TEST"                    # one object: DEV iff the first hex digit of its hash is even
    lime = "polyhaven_food_lime_01"
    assert got[lime] == ("DEV" if spl_hash(lime)[0] in "02468ace" else "TEST")
    for digit_id in (even, odd):                                         # the rule applied alone, on a one-object category
        assert P.split_category([{"object": digit_id}]) == {digit_id: "DEV" if spl_hash(digit_id)[0] in "02468ace" else "TEST"}
    assert P.split_category([]) == {}


def test_hex_digit_rule_covers_every_digit():
    even_digits, odd_digits = set("02468ace"), set("13579bdf")
    seen_even = seen_odd = 0
    for i in range(400):
        oid = f"obj_{i}"
        lab = P.split_category([{"object": oid}])[oid]
        d = spl_hash(oid)[0]
        assert d in even_digits | odd_digits and lab == ("DEV" if d in even_digits else "TEST")
        seen_even += lab == "DEV"
        seen_odd += lab == "TEST"
    assert seen_even > 100 and seen_odd > 100


def test_same_name_merges_a_metafood3d_and_an_open_object(tmp_path):
    w = write_world(tmp_path)
    res, out, pdir = run(w)
    objs = {r["object"]: r for r in tsv(out / "easy_objects.tsv")}
    kiwi = [r for r in objs.values() if r["category"] == "kiwi"]
    assert sorted(r["source"] for r in kiwi) == ["metafood3d", "polyhaven"]
    assert {r["n_in_category"] for r in kiwi} == {"2"} and {r["n_selected_in_category"] for r in kiwi} == {"2"}
    assert {r["raw_category"] for r in kiwi} == {"Kiwi", "kiwi"}                       # one NAME, two raw categories
    assert objs["metafood3d_Kiwi_new_kiwi_1"]["rank"] == "1" and objs["polyhaven_food_kiwi_01"]["rank"] == "2"        # weld (class 0) before fill (class 1)
    assert {r["split"] for r in kiwi} == {"DEV", "TEST"}
    items = {s: v["items"][0] for s, v in json.loads((pdir / "plan.json").read_text())["scenes"].items()}
    assert sorted(i["name"] for i in items.values()).count("kiwi") == 2


# ---- scene ids and the disjointness check ------------------------------------------------------------------------------------------------------------------------------------------
def test_scene_ids_are_consecutive_in_name_then_object_order(tmp_path):
    w = write_world(tmp_path)
    res, out, pdir = run(w)
    rows = tsv(out / "easy_objects.tsv")
    assert res["objects"] == len(rows) == 9 and res["categories"] == 5 and (res["first_sid"], res["last_sid"]) == ("s998000", "s998008")
    assert [r["sid"] for r in rows] == [f"s{998000 + k}" for k in range(9)]
    assert [(r["category"], r["object"]) for r in rows] == sorted((r["category"], r["object"]) for r in rows)
    assert (pdir / "ids.txt").read_text().split() == [r["sid"] for r in rows]
    assert list(json.loads((pdir / "plan.json").read_text())["scenes"]) == [r["sid"] for r in rows]
    assert [r["category"] for r in rows] == ["apple"] * 3 + ["fig"] + ["kiwi"] * 2 + ["pear"] * 2 + ["plum"]          # lime is NOT, melon has no candidate
    assert tsv(out / "easy_split.tsv") == [{"object": r["object"], "category": r["category"], "split": r["split"]} for r in rows]
    rep = json.loads((out / "easy_ids_check.json").read_text())
    assert rep["ok"] and rep["n_sids"] == 9 and rep["id_range"] == "s998000-s998299" and rep["reserved_ranges"] == ["s996000-s997999"] and rep["clashing_ids"] == {}
    assert rep["ids_in_use_file"] == {"n_ids": 3, "max": "s995362", "n_clashes": 0} and rep["scan"]["files_scanned"] == 2 and rep["seeds"]["seeds_in_use_checked"] == [991, 996]
    assert sorted(rep["sources"]) == ["old/list.txt", "old/queue.jsonl"]


def _refusal(w, tag, **kw):
    with pytest.raises(P.IdCollisionError) as e:
        run(w, tag, **kw)
    out, pdir = w["tmp"] / tag / "out", w["tmp"] / tag / "plan"
    assert not pdir.exists() or not list(pdir.iterdir())                                      # no generator file for ids that clash
    assert not (out / "easy_objects.tsv").exists() and not (out / "easy_plan_meta.json").exists()
    rep = json.loads((out / "easy_ids_check.json").read_text())                               # the report that explains the refusal is written
    assert rep["ok"] is False
    return rep, str(e.value)


def test_a_sid_inside_the_confirm2_range_is_refused(tmp_path):
    w = write_world(tmp_path)
    rep, msg = _refusal(w, "r1", first_sid=996500)
    assert rep["ids_inside_reserved_range"][0] == "s996500" and rep["ids_outside_allowed_range"][0] == "s996500" and "reserved" in msg
    rep = P.check_ids(["s997999"], 999, w["ids_in_use"], w["results"])
    assert not rep["ok"] and rep["ids_inside_reserved_range"] == ["s997999"]
    with pytest.raises(P.IdCollisionError):
        P.require_ids_ok(rep)


def test_a_sid_outside_the_easy_range_is_refused(tmp_path):
    w = write_world(tmp_path)
    rep, _ = _refusal(w, "r2", first_sid=998295)                      # 9 scenes: s998295 ... s998303
    assert rep["ids_outside_allowed_range"] == ["s998300", "s998301", "s998302", "s998303"]
    rep, _ = _refusal(w, "r3", first_sid=997995)                      # starts inside CONFIRM-2 (5 ids), the rest is inside the EASY range
    assert rep["ids_inside_reserved_range"] == [f"s{n}" for n in range(997995, 998000)] and rep["ids_outside_allowed_range"] == rep["ids_inside_reserved_range"]
    assert P.check_ids(["s998000", "s998299"], 999, w["ids_in_use"], w["results"])["ok"]            # both ends of the range are allowed
    assert not P.check_ids(["s997999"], 999, w["ids_in_use"], w["results"])["ok"]
    assert not P.check_ids(["s998300"], 999, w["ids_in_use"], w["results"])["ok"]


def test_a_sid_inside_an_ids_in_use_file_is_refused(tmp_path):
    w = write_world(tmp_path)
    w["ids_in_use"].write_text("s000001 4\ns998003 7\n")
    rep, msg = _refusal(w, "r4")
    assert rep["clashing_ids"] == {"s998003": ["ids_in_use_file"]} and "s998003" in msg
    assert rep["ids_in_use_file"]["n_clashes"] == 1


def test_a_sid_found_in_a_committed_plan_queue_manifest_or_list_file_is_refused(tmp_path):
    w = write_world(tmp_path)
    (w["results"] / "deep" / "er").mkdir(parents=True)
    (w["results"] / "deep" / "er" / "manifest_x.jsonl").write_text(json.dumps({"scene": "s998004", "seed_arg": 5}) + "\n")
    rep, _ = _refusal(w, "r5")
    assert rep["clashing_ids"] == {"s998004": ["deep/er/manifest_x.jsonl"]}
    (w["results"] / "deep" / "er" / "manifest_x.jsonl").unlink()
    (w["results"] / "deep" / "er" / "plan.json").write_text(json.dumps({"scenes": {"s998000": {}}}))
    rep, _ = _refusal(w, "r6")
    assert rep["clashing_ids"] == {"s998000": ["deep/er/plan.json"]}
    (w["results"] / "deep" / "er" / "plan.json").unlink()
    (w["results"] / "deep" / "er" / "notes.md").write_text("s998000 is reserved for mf3d")            # not a plan / queue / manifest / list file by name or extension: not read
    (w["results"] / "deep" / "er" / "numbers.csv").write_text("s998001,5\n")                          # a data table without such a name: not read
    assert run(w, "ok")[0]["ids_ok"]


def test_a_render_seed_in_use_is_refused_and_a_missing_source_is_an_error(tmp_path):
    w = write_world(tmp_path)
    (w["results"] / "old" / "queue2.jsonl").write_text(json.dumps({"sid": "s990003", "seed": 999}) + "\n")
    rep, msg = _refusal(w, "r7")
    assert rep["seeds"]["clashing_seeds"] == [999, 1999] and "seed" in msg
    (w["results"] / "old" / "queue2.jsonl").write_text(json.dumps({"sid": "s990003", "seed": 1999}) + "\n")      # the retry seed (999 + 1000) in use
    assert _refusal(w, "r8")[0]["seeds"]["clashing_seeds"] == [1999]
    with pytest.raises(FileNotFoundError):
        P.check_ids(["s998000"], 999, tmp_path / "nope.txt", w["results"])
    with pytest.raises(FileNotFoundError):
        P.check_ids(["s998000"], 999, w["ids_in_use"], tmp_path / "no_results")
    with pytest.raises(ValueError):
        P.check_ids(["s998000", "s998000"], 999, w["ids_in_use"], w["results"])


def test_own_outputs_inside_the_results_tree_do_not_clash_with_a_second_run(tmp_path):
    w = write_world(tmp_path)
    out, pdir = w["results"] / "elsewhere" / "tables", w["results"] / "elsewhere" / "plan"
    kw = dict(ids_in_use=w["ids_in_use"], results_root=w["results"])
    P.run_plan(w["inp"], w["easy"], out, pdir, **kw)
    assert "s998000" in (pdir / "ids.txt").read_text()
    P.run_plan(w["inp"], w["easy"], out, pdir, **kw)                    # --out and --plan-dir are not read as "earlier" id lists
    own = w["results"] / "mf3d"
    own.mkdir()
    (own / "queue_of_this_track.jsonl").write_text(json.dumps({"sid": "s998000", "seed": 999}) + "\n")      # results/mf3d is this track's own directory
    P.run_plan(w["inp"], w["easy"], out, pdir, **kw)


# ---- the generator files ---------------------------------------------------------------------------------------------------------------------------------------------------------
def test_plan_json_has_one_item_of_scale_one_per_scene(tmp_path):
    w = write_world(tmp_path)
    res, out, pdir = run(w, cluster_root="/nfs/c/mf3d/")
    plan = json.loads((pdir / "plan.json").read_text())
    assert plan["seed"] == 999 and plan["set"] == "easy" and len(plan["scenes"]) == 9
    objs = {r["sid"]: r for r in tsv(out / "easy_objects.tsv")}
    for sid, sc in plan["scenes"].items():
        assert sc["dish"] == "plate" and len(sc["items"]) == 1
        it = sc["items"][0]
        assert it["scale"] == 1.0 and isinstance(it["scale"], float) and it["scale"]            # spec_hard: float(it.get("scale") or rng.uniform(...)): 1.0 is truthy and kept
        assert it["id"] == objs[sid]["object"] and it["family"] == it["category"] == objs[sid]["raw_category"] and it["name"] == objs[sid]["category"]
        assert (sc["split"], sc["set"], sc["recipe"], sc["stratum"], sc["planned_stratum"], sc["layout"], sc["seed"]) == ("easy", "easy", "v2:rot,traj", "single", "single", "crowded", 999)
        assert sc["obj_split"] == objs[sid]["split"] and sc["obj_split"] in ("DEV", "TEST")
    assert {r["object"] for r in objs.values()} == {sc["items"][0]["id"] for sc in plan["scenes"].values()}


def test_rows_tsv_round_trips_through_confirmcap(tmp_path):
    w = write_world(tmp_path)
    res, out, pdir = run(w, cluster_root="/nfs/c/mf3d/")                                        # a trailing slash is dropped
    text = (pdir / "rows.tsv").read_text()
    lines = text.splitlines()
    assert len(lines) == 9 and not any(ln.startswith("#") for ln in lines) and text.endswith("\n")
    assert tuple(CC.COLS) == P.JOB_COLS
    sids = (pdir / "ids.txt").read_text().split()
    for sid, ln in zip(sids, lines):
        row = CC.parse_row(ln)
        assert row == {"sid": sid, "pool": "mf3", "stock_root": "/nfs/c/mf3d/gen", "assets": "/nfs/c/mf3d/plan/assets_easy.jsonl", "plan": "/nfs/c/mf3d/plan/plan.json",
                       "collision": "/nfs/c/mf3d/collision", "rejects": "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/v2/asset_rejects_v2.json", "seed": "999",
                       "layout": "crowded", "gap": "0.1 0.4", "recipe": "v2:rot,traj", "set": "easy"}
        assert CC.format_row(row) == ln and not CC.is_confirm_sid(sid)
    assert CC.read_rows(pdir / "rows.tsv") == [CC.parse_row(ln) for ln in lines]
    args = CC.render_args(CC.parse_row(lines[0]), "T2", "/out", "/code", "/blender")
    assert args[args.index("--assets") + 1] == "/nfs/c/mf3d/plan/assets_easy.jsonl" and args[args.index("--mesh-plan") + 1] == "/nfs/c/mf3d/plan/plan.json"
    assert args[args.index("--start") + 1] == "998000" and args[args.index("--seed") + 1] == "999" and args[args.index("--recipe") + 1] == "v2:rot,traj"
    assert args[args.index("--mesh-gap-mm"):args.index("--mesh-gap-mm") + 3] == ["--mesh-gap-mm", "0.1", "0.4"] and args[args.index("--mesh-layout") + 1] == "crowded"
    assert CC.GAP_DEFAULT == P.GAP
    with pytest.raises(ValueError):
        P.run_plan(w["inp"], w["easy"], tmp_path / "x", tmp_path / "y", cluster_root="relative/root", ids_in_use=w["ids_in_use"], results_root=w["results"])


def test_open_row_is_served_as_plated_and_metafood3d_rows_are_unchanged(tmp_path):
    w = write_world(tmp_path)
    res, out, pdir = run(w)
    lines = (pdir / "assets_easy.jsonl").read_text().splitlines()
    rows = {json.loads(ln)["id"]: (ln, json.loads(ln)) for ln in lines}
    ln, kiwi = rows["polyhaven_food_kiwi_01"]
    assert kiwi["serve"] == "plated" and kiwi["role"] == "food" and kiwi["mass_g"] is None and kiwi["volume_ml"] == 100.0 and kiwi["open_ok"] is True
    src_open = next(r for r in w["open"] if r["id"] == "polyhaven_food_kiwi_01")
    assert src_open["serve"] == "whole_produce"                                                # the catalog row itself is not touched
    assert {k: v for k, v in kiwi.items() if k != "serve" and k in src_open} == {k: v for k, v in src_open.items() if k != "serve"}
    index_lines = {json.loads(x)["id"]: x for x in w["inp"]["pool"].read_text().splitlines()}
    for oid, (ln, r) in rows.items():
        if oid.startswith("metafood3d_"):
            assert ln == index_lines[oid]                                                      # byte-identical to the index line
    pool_keys = set(POOL_KEYS)
    assert pool_keys <= set(kiwi)                                                              # every key the pool rows have
    filled = sorted(pool_keys - set(OPEN_KEYS))
    assert all(kiwi[k] is None for k in filled) and "kcal" in filled and "mass_suspect" in filled and "status" in filled
    meta = json.loads((out / "easy_plan_meta.json").read_text())["asset_rows"]
    assert meta["pool_keys_missing_from_open_rows_filled_with_none"] == filled and set(meta["none_tolerated_because"]) == set(filled)
    assert meta["open_serve_changed_to_plated"] == {"polyhaven_food_kiwi_01": "whole_produce"} and "role" in meta["open_only_keys_kept"]
    assert set(P.NONE_TOLERATED) == set(filled)                                                # no stale entry: the table covers exactly the keys that open rows lack


def test_a_pool_key_that_nobody_checked_makes_plan_refuse(tmp_path):
    w = write_world(tmp_path, extra_pool=[pool_row("metafood3d_Fig_fig_9", "fig", "Fig", brand_new_key="x")])
    pool = [json.loads(x) for x in w["inp"]["pool"].read_text().splitlines()]
    for r in pool:
        r.setdefault("brand_new_key", "y")                                                     # now EVERY pool row has a key the open rows lack
    w["inp"]["pool"].write_text("".join(json.dumps(r) + "\n" for r in pool))
    with pytest.raises(ValueError, match="brand_new_key"):
        run(w)
    assert not (w["tmp"] / "a" / "plan" / "plan.json").exists()


def test_collision_links_and_the_cache_file_name(tmp_path):
    w = write_world(tmp_path)
    res, out, pdir = run(w)
    links = {r["object"]: r for r in tsv(pdir / "collision_links.tsv")}
    root = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
    assert links["metafood3d_Kiwi_new_kiwi_1"] == {"object": "metafood3d_Kiwi_new_kiwi_1", "source": f"{root}/poolwide/collision_v2/metafood3d_Kiwi_new_kiwi_1.v2.npz",
                                                   "link": "metafood3d_Kiwi_new_kiwi_1.v2.npz"}
    assert links["polyhaven_food_kiwi_01"]["source"] == f"{root}/openassets/collision/polyhaven_food_kiwi_01.v2.npz" and links["polyhaven_food_kiwi_01"]["link"] == "polyhaven_food_kiwi_01.v2.npz"
    assert len(links) == 9
    aid = "metafood3d_Crab cake_new_crab_cake_3"                                                # ids can contain spaces: the link name keeps them
    assert f"{aid}{P.COLLISION_SUFFIX}" == f"{aid}.{collision.CACHE_VERSION}.npz"               # synth.collision.ensure builds the cache file name exactly like this
    assert P.COLLISION_SUFFIX == f".{collision.CACHE_VERSION}.npz"
    pre = tsv(pdir / "preflight_needed.tsv")
    assert [r["object"] for r in pre] == ["polyhaven_food_kiwi_01"] and pre[0]["extent_cm_xyz"] == "6x6x7" and pre[0]["path"] == "/nfs/o/polyhaven_food_kiwi_01.gltf"
    rows = [json.loads(x) for x in w["inp"]["open"].read_text().splitlines()]
    rows[0]["collision"]["file"] = "other.npz"                                                  # the catalog names a cache file that is not <id>.v2.npz
    w["inp"]["open"].write_text("".join(json.dumps(r) + "\n" for r in rows))
    with pytest.raises(ValueError, match="collision file"):
        run(w, "b")
    rows.append(dict(rows[0]))
    w["inp"]["open"].write_text("".join(json.dumps(r) + "\n" for r in rows))
    with pytest.raises(ValueError, match="duplicate id"):
        P.build_universe(w["inp"]["pool"], w["inp"]["eligibility"], w["inp"]["exposure"], w["inp"]["open"])


def test_truth_columns_of_the_object_table(tmp_path):
    w = write_world(tmp_path)
    res, out, pdir = run(w)
    objs = {r["object"]: r for r in tsv(out / "easy_objects.tsv")}
    mf = objs["metafood3d_Kiwi_new_kiwi_1"]
    assert (mf["truth_mass_source"], mf["mass_g_sheet"], mf["mass_g_truth"], mf["sheet_volume_ml"], mf["volume_ml"], mf["kcal_sheet"], mf["mass_suspect"]) == ("sheet weight", "180", "180", "120", "120", "50", "0")
    assert (mf["pool_status"], mf["volume_source"], mf["closure"], mf["circ_cm"], mf["closure_class"]) == ("usable", "mesh_weld", "", "4.5", "0")
    assert (mf["in_dev21"], mf["in_val95"], mf["in_e2e299"]) == ("0", "1", "1") and mf["in_early_sets"] in ("-", "dev40")
    op = objs["polyhaven_food_kiwi_01"]
    assert density.density_for("kiwi", "piece") == 0.9 == P.open_density("kiwi")               # open assets carry mass_g null: the generator labels volume x 0.9 (not density_g_ml 0.8)
    assert (op["truth_mass_source"], op["mass_g_truth"], op["volume_ml"], op["closure"], op["volume_source"], op["closure_class"]) == ("generator density table, volume x 0.9", "90", "100",
                                                                                                                                       "closed_after_fill", "mesh_filled", "1")
    for col in ("sheet_volume_ml", "mass_g_sheet", "kcal_sheet", "mass_suspect", "pool_status", "circ_cm", "in_dev21", "in_val95", "in_train150_plan", "in_sealed285", "in_e2e299", "in_early_sets"):
        assert op[col] == "", col
    assert list(op) == list(P.OBJECT_COLS)


def test_exclude_option_removes_objects_after_the_filters(tmp_path):
    w = write_world(tmp_path)
    ex = tmp_path / "exclude.txt"
    ex.write_text("# failed the footprint pre-flight\npolyhaven_food_kiwi_01\tfootprint too wide\n\n")
    res, out, pdir = run(w, exclude_path=ex)
    objs = [r["object"] for r in tsv(out / "easy_objects.tsv")]
    assert "polyhaven_food_kiwi_01" not in objs and res["objects"] == 8 and res["open_preflight"] == 0
    meta = json.loads((out / "easy_plan_meta.json").read_text())
    assert meta["exclusions"]["ids"] == ["polyhaven_food_kiwi_01"] and meta["funnel"]["excluded_after_filters"] == {"n": 1, "objects": ["polyhaven_food_kiwi_01"]}
    assert meta["funnel"]["candidates"]["objects"] == 11 and len(meta["exclusions"]["file_sha256"]) == 64
    assert (pdir / "preflight_needed.tsv").read_text().splitlines() == ["\t".join(("object", "name", "source", "volume_ml", "extent_cm_xyz", "path", "test"))]
    ex.write_text("metafood3d_No_such_object\n")
    with pytest.raises(ValueError, match="no object"):
        run(w, "b", exclude_path=ex)


def test_easy_table_is_validated(tmp_path):
    w = write_world(tmp_path)
    e = w["easy"]
    e.write_text("category\tfinal\napple\tEASY\npear\tEASY\n")                                  # candidate names without a verdict
    with pytest.raises(ValueError, match="no verdict"):
        run(w)
    e.write_text("category\tfinal\n" + "".join(f"{n}\tMAYBE\n" for n in ("apple", "pear", "plum", "fig", "kiwi", "lime")))
    with pytest.raises(ValueError, match="EASY or NOT"):
        run(w)
    e.write_text("category\tfinal\napple\tEASY\napple\tNOT\n")
    with pytest.raises(ValueError, match="twice"):
        run(w)
    e.write_text("category\tverdict\napple\tEASY\n")
    with pytest.raises(ValueError, match="missing column"):
        run(w)
    e.write_text("category\tfinal\n" + "".join(f"{n}\tNOT\n" for n in ("apple", "pear", "plum", "fig", "kiwi", "lime")))
    with pytest.raises(ValueError, match="no EASY"):
        run(w)
    e.write_text("\ufeffcategory\tfinal\nApple \teasy\n" + "".join(f"{n}\tNOT\n" for n in ("pear", "plum", "fig", "kiwi", "lime")), encoding="utf-8")      # BOM, case and spaces are tolerated
    assert run(w)[0]["objects"] == 3


def test_meta_has_counts_rules_and_hashes(tmp_path):
    w = write_world(tmp_path)
    res, out, pdir = run(w)
    meta = json.loads((out / "easy_plan_meta.json").read_text())
    assert meta["seed"] == 999 and meta["first_sid"] == "s998000" and meta["last_sid"] == "s998008" and meta["recipe"] == "v2:rot,traj" and meta["scale"] == 1.0 and meta["ids_check_ok"]
    c = meta["counts"]
    assert (c["objects"], c["categories"]) == (9, 5) and c["by_source"] == {"metafood3d": 8, "polyhaven": 1}
    splits = [r["split"] for r in tsv(out / "easy_objects.tsv")]
    assert c["by_split"] == {"DEV": splits.count("DEV"), "TEST": splits.count("TEST")} and sum(c["by_split"].values()) == 9
    assert c["categories_by_n_selected"] == {"1": 2, "2": 2, "3": 1} and set(c["by_category"]) == {"apple", "fig", "kiwi", "pear", "plum"}
    assert meta["rules"]["select"] == P.SELECT_RULE and meta["rules"]["split"] == P.SPLIT_RULE
    assert 'sha256(f"easy-select-v1|{object id}").hexdigest()' in meta["rules"]["select"] and "no separator" in meta["rules"]["split"] and "(0,2,4,6,8,a,c,e)" in meta["rules"]["split"]
    assert meta["easy_categories"]["sha256"] == hashlib.sha256(w["easy"].read_bytes()).hexdigest()
    assert meta["easy_categories"]["n_easy"] == 6 and meta["easy_categories"]["n_not"] == 1 and meta["easy_categories"]["easy_names_without_candidates"] == ["melon"]
    assert meta["funnel"]["metafood3d"]["step1_status_usable"] == 11 and meta["funnel"]["open"]["step2_volume_le_250"] == 2
    for name, h in meta["outputs_sha256"].items():
        f = out / name if (out / name).exists() else pdir / name
        assert hashlib.sha256(f.read_bytes()).hexdigest() == h, name
    assert set(meta["outputs_sha256"]) == {"plan.json", "assets_easy.jsonl", "rows.tsv", "ids.txt", "collision_links.tsv", "preflight_needed.tsv", "easy_objects.tsv", "easy_split.tsv",
                                           "easy_ids_check.json"}


# ---- determinism and the command line ---------------------------------------------------------------------------------------------------------------------------------------------
def test_second_run_is_byte_identical(tmp_path):
    w = write_world(tmp_path)
    _, out1, pdir1 = run(w, "a")
    _, out2, pdir2 = run(w, "b")
    t1, t2 = tree_bytes(out1, pdir1), tree_bytes(out2, pdir2)
    assert t1 == t2 and len(t1) == 10
    _, out3, pdir3 = run(w, "a")                                                               # over its own previous output
    assert tree_bytes(out3, pdir3) == t1
    P.run_names(w["inp"], tmp_path / "n1")
    P.run_names(w["inp"], tmp_path / "n2")
    assert tree_bytes(tmp_path / "n1") == tree_bytes(tmp_path / "n2") and len(tree_bytes(tmp_path / "n1")) == 2
    for p in (out1 / "easy_plan_meta.json", pdir1 / "plan.json", out1 / "easy_ids_check.json"):
        text = p.read_text()
        assert str(tmp_path) not in text and json.loads(text)                                  # no local path, no time stamp: valid JSON


def test_dumps_is_deterministic_and_compact():
    a = {"b": [1, 2], "a": {"x": 1.0, "y": None}, "c": [{"k": 1}, {"k": 2}]}
    assert P.dumps(a) == P.dumps({"c": [{"k": 1}, {"k": 2}], "a": {"y": None, "x": 1.0}, "b": [1, 2]})
    assert json.loads(P.dumps(a)) == a and '"a": {"x": 1.0, "y": null}' in P.dumps(a)
    with pytest.raises(ValueError):
        P.dumps({"a": float("nan")})
    assert P.fixed(234.01265982785696) == "234.01266" and P.fixed(5.0) == "5" and P.fixed(-0.0) == "0" and P.fixed(0.1 + 0.2) == "0.3"
    with pytest.raises(ValueError):
        P.cell("a\tb")


def test_command_line(tmp_path, capsys):
    w = write_world(tmp_path)
    common = ["--pool", str(w["inp"]["pool"]), "--eligibility", str(w["inp"]["eligibility"]), "--exposure", str(w["inp"]["exposure"]), "--open", str(w["inp"]["open"])]
    assert P.main(["names", "--out", str(tmp_path / "o")] + common) == 0
    assert capsys.readouterr().out.startswith("6 names (12 candidate objects: 10 MetaFood3D + 2 open; 1 names open-only, 1 in both sources)")
    plan = ["plan", "--easy", str(w["easy"]), "--out", str(tmp_path / "o"), "--plan-dir", str(tmp_path / "p"), "--cluster-root", "/nfs/c/mf3d", "--ids-in-use", str(w["ids_in_use"]),
            "--results-root", str(w["results"])] + common
    assert P.main(plan + ["--first-sid", "998000"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("9 objects in 5 categories") and "s998000-s998008" in out and "ids check ok True" in out and "1 open object(s) need the cluster footprint pre-flight" in out
    assert (tmp_path / "p" / "rows.tsv").read_text().startswith("s998000\tmf3\t/nfs/c/mf3d/gen\t")
    (tmp_path / "p2").mkdir()
    assert P.main([a if a != str(tmp_path / "p") else str(tmp_path / "p2") for a in plan] + ["--first-sid", "996000"]) == 1
    assert "REFUSED" in capsys.readouterr().err and list((tmp_path / "p2").iterdir()) == []
    assert P.main(plan + ["--first-sid", "998000", "--seed", "998"]) == 0                      # another render seed is accepted (nothing uses 998 here)
    inside = str(P.REPO / "pipeline" / "results" / "mf3d")                                      # `--out results/mf3d` typed in pipeline/ would land here
    with pytest.raises(SystemExit, match="inside pipeline/"):
        P.main(["names", "--out", inside] + common)
    with pytest.raises(SystemExit, match="inside pipeline/"):
        P.main([a if a != str(tmp_path / "p") else inside for a in plan])
    assert not Path(inside).exists()
