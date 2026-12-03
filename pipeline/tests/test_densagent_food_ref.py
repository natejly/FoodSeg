"""Unit tests for tools/food_ref.py on a toy data dir (no real tables needed)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import food_ref as fr  # noqa: E402


def _w(p: Path, text: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def toy(tmp_path: Path) -> Path:
    _w(tmp_path / "fndds/fndds_2019_2020_per100g.csv",
       "food_code,description,kcal,protein_g,carb_g,fat_g\n11000001,\"Rice, white, cooked\",130,2.7,28,0.3\n"
       "11000002,\"Rice, brown, cooked\",112,2.3,23.5,0.8\n11000003,\"Apple, raw\",52,0.3,14,0.2\n11000004,\"Rice pudding\",120,3,20,3\n")
    _w(tmp_path / "nutrition_local.csv", "name,kcal,protein_g,carb_g,fat_g,source\nkiwi,61,1.1,14.7,0.5,USDA\n")
    h = "food,kind,bulk_density_g_ml,material_density_g_ml,synonyms,source,basis,is_estimate,uncertainty\n"
    _w(tmp_path / "density/bulk_density.csv", h + "white rice cooked,pile,0.668,1.45,rice;steamed rice,USDA,cup 158 g,0,\napple,pieces,0.6,0.85,,est,guess,1,\n")
    _w(tmp_path / "density/bulk_density_fao.csv", h + "beer (fao),liquid,1.007,1.007,beer,FAO,x,0,\n")
    _w(tmp_path / "density/fndds_cup_density.csv", "food_code,description,n_portions,density_g_ml,basis\n11000001,\"Rice, white, cooked\",2,0.69,1 cup = 163 g\n")
    _w(tmp_path / "density/ausnut_density.csv", "public_food_key,food_name,density_g_ml\nF1,\"Rice, white, cooked\",0.76\n")
    _w(tmp_path / "density/fao/fao_infoods_density_v2_values.csv", "food,density_g_ml,specific_gravity,biblio_id\n\"Rice, white, boiled\",0.73,0.73,USDA\n")
    return tmp_path


def test_search_nutrition_ranks_plain_rice_first(tmp_path):
    t = fr.Tables(toy(tmp_path))
    r = fr.search_nutrition(t, "cooked white rice")
    assert r["fndds"][0]["code"] == "11000001"
    assert all(h["code"] != "11000003" for h in r["fndds"])
    assert fr.search_nutrition(t, "kiwi")["nutrition_local"][0]["name"] == "kiwi"


def test_nutrition_by_code_includes_household_density(tmp_path):
    t = fr.Tables(toy(tmp_path))
    r = fr.nutrition_by_code(t, "11000001")
    assert r["found"] and r["kcal"] == 130 and r["household_measure_density"]["g_ml"] == 0.69
    assert not fr.nutrition_by_code(t, "99")["found"]


def test_search_density_covers_every_source(tmp_path):
    t = fr.Tables(toy(tmp_path))
    r = fr.search_density(t, "white rice cooked")
    assert {h["source"] for h in r["hits"]} >= {"hand_table", "fndds_cup", "ausnut", "fao_infoods"}
    top = r["hits"][0]
    assert top["source"] == "hand_table" and top["g_ml"] == 0.668 and top["kind"] == "pile" and top["is_estimate"] is False
    assert [h for h in r["hits"] if h["name"] == "apple"] == []
    syn = fr.search_density(t, "steamed rice")["hits"][0]          # a synonym hits the hand-table row
    assert syn["name"] == "white rice cooked"


def test_density_stats(tmp_path):
    t = fr.Tables(toy(tmp_path))
    s = fr.density_stats(t, "white rice cooked")
    assert s["per_source"]["hand_table"]["median"] == 0.668
    assert s["pooled"]["min"] == 0.668 and s["pooled"]["max"] == 0.76
    assert s["per_source"]["hand_fao15"]["n"] == 0


def test_cli_text_and_json(tmp_path, capsys):
    d = str(toy(tmp_path))
    assert fr.main(["--data", d, "--json", "search-density", "apple"]) == 0
    assert json.loads(capsys.readouterr().out)["hits"][0]["name"] == "apple"
    assert fr.main(["--data", d, "search-nutrition", "apple"]) == 0
    assert "Apple, raw" in capsys.readouterr().out
    assert fr.main(["kinds"]) == 0
    assert "pile" in capsys.readouterr().out


def test_kinds_constants_match_pipeline():
    from foodscan import density_table as dt
    for k, v in fr.KIND_CONSTANTS.items():
        assert dt.ENVELOPE_RATIO[k] == v, k
    assert dt.BULK_KIND_SCALE["solid"] == 0.87 and "0.87" not in fr.KINDS_TEXT      # the fitted factor is dataset-derived: never shown to the agent
    assert dt.THIN_HEIGHT_MM == 4.0 and dt.THIN_THICKNESS_MM["topping"] == 1.5
    assert dt.RULE_BY_KIND["single"] == "solid" and dt.RULE_BY_KIND["pile"] == "bulk"


def test_kinds_text_has_no_dataset_derived_numbers():
    import re
    txt = fr.KINDS_TEXT
    for banned in ("MASS_BUDGET", "MF3D", "MetaFood", "0.85-1.0", "0.59", "2-3x", "0.87", "pineapple", "strawberry", "orbit"):
        assert banned not in txt, banned
    nums = set(re.findall(r"\d+\.\d+|\d+", txt))
    assert nums <= {"1.18", "1.08", "1.28", "1.00", "3.5", "15", "4", "1.5", "0.35", "0.2", "1", "2", "3", "10", "25", "1.2"}, nums


def test_stemming_plural_and_singular_agree():
    for a, b in (("cookies", "cookie"), ("brownies", "brownie"), ("berries", "berry"), ("fries", "fry"), ("potatoes", "potato")):
        assert fr.toks(a) == fr.toks(b), (a, b)


def test_plural_queries_find_singular_rows_and_fries_beat_fry_sauce(tmp_path):
    _w(tmp_path / "fndds/fndds_2019_2020_per100g.csv",
       "food_code,description,kcal,protein_g,carb_g,fat_g\n1,\"Cookie, NFS\",490,5,65,25\n2,\"Cookie, brownie\",405,5,64,16\n3,\"Berries, NFS\",42,0.7,9.7,0.2\n"
       "4,Fry sauce,535,1,7,56\n5,\"Potato, french fries, NFS\",225,2.5,23,14\n6,Yuca fries,269,1,35,14\n")
    _w(tmp_path / "nutrition_local.csv", "name,kcal,protein_g,carb_g,fat_g,source\n")
    t = fr.Tables(tmp_path)
    codes = lambda q: [h["code"] for h in fr.search_nutrition(t, q)["fndds"]]   # noqa: E731
    assert codes("cookies")[0] == "1" and "2" in codes("cookies")
    assert codes("brownies")[0] == "2"
    assert codes("berries")[0] == "3"
    f = codes("fries")
    assert f.index("4") > f.index("5") and f.index("4") > f.index("6")
