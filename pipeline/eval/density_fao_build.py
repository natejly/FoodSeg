"""Builds data/density/bulk_density_fao.csv (the L1d density extension) from the FAO/INFOODS Density Database v2.0 values
(data/density/fao/fao_infoods_density_v2_values.csv, the 534 entries with a number, extracted from the public xlsx).
Curated name -> FAO-entry mapping below; each row's bulk = median of its FAO entries (ranges = midpoint). No MF3D value is used.

    cd pipeline && python -m eval.density_fao_build
"""
import csv
import statistics
from pathlib import Path

D = Path(__file__).resolve().parents[2] / "data" / "density"
FAO = D / "fao" / "fao_infoods_density_v2_values.csv"
SRC = "FAO/INFOODS Density Database v2.0 (public xlsx, https://www.fao.org/fileadmin/templates/food_composition/documents/density_DB_v2_0_final-1__1_.xlsx)"
BIB = {"USDA": "USDA 2011 specific gravity of beverages", "FNDDS 4.1": "USDA FNDDS 4.1", "KEN": "Kenya child nutrition project 2004 measured", "S&W": "Stumbo & Weiss 2011 J Food Comp Anal",
       "DK": "Danish food composition databank 1996", "RC": "R. Charrondiere own measurements", "ASI": "ASI bulk density chart"}
# food, kind, synonyms, FAO entries (exact names in the values csv), note on what the value means
ROWS = [
    ("beer (fao)", "liquid", "beer;beers;lager;ale;india pale ale beer;light beer;stout beer;wheat beer;ipa", ["Beer, regular, all", "Beer, light", "Beer, pilsner"], "liquid: envelope = solid"),
    ("wine (fao)", "liquid", "wine;wines;white wine;red wine", ["Wine, table, all", "Wine, table, red", "Wine, table, white"], "liquid"),
    ("spirits (fao)", "liquid", "spirits;whiskey;whisky;vodka;rum;gin;tequila", ["Spirits, 45% alcohol (whiskey)"], "liquid, 45 % alcohol; vodka / rum / gin are 40 %"),
    ("iced tea (fao)", "liquid", "iced tea;ice tea", ["Tea, ready-to-drink, ARIZONA iced tea, with lemon flavor", "Tea, ready-to-drink, LIPTON BRISK iced tea, with lemon flavor",
                                                       "Tea, ready-to-drink, NESTLE, COOL NESTEA ice tea lemon flavor"], "liquid"),
    ("milkshake (fao)", "liquid", "milkshake;milk shake;milk shakes;milkshakes;smoothie;smoothies", ["Milk shake, fruit and other"], "drinkable; was ice cream 0.56 (frozen, aerated)"),
    ("salad dressing (fao)", "puree", "salad dressing;ranch dressing;caesar dressing", ["Salad dressing"], "pourable dressing; was mayonnaise 0.93"),
    ("jam (fao)", "puree", "jam;jams;jelly;jellies;preserves;marmalade", ["Jam", "Jelly", "Jam, sweetened"], "spread"),
    ("stew (fao)", "liquid", "stew;stews;beef stew;goulash", ["Stew, meat", "Stew, vegetable + meat", "Stew, vegetable + potato + meat", "Stew, beans/ peas + meat + vegetables", "Beef stew, canned"], "meat stews, median of 5"),
    ("rice dish (fao)", "pile", "paella;jambalaya;pilaf;rice pilaf", ["Rice + meat", "Rice + meat + vegetable", "Rice + vegetable", "Rice + beans"], "boiled rice with meat / vegetable / beans (Kenya project)"),
    ("filled pasta (fao)", "pile", "ravioli;tortellini", ["Cheese tortellini", "Mini ravioli, canned"], "ravioli is canned in sauce: denser than dry-plated"),
    ("casserole (fao)", "pile", "casserole;casseroles;tuna noodle casserole;moussaka;eggplant parmesan;hash brown casserole",
     ["Tuna noodle casserole", "Broccoli casserole", "Green bean casserole", "Eggplant parmesan", "Moussaka", "Lasagna"], "median of 6 baked dishes"),
    ("biscuit (fao)", "pieces", "biscuit;biscuits", ["Biscuits"], "US biscuit; range 0.41-0.53 -> midpoint"),
    ("bread roll (fao)", "pieces", "roll;rolls;bun;buns;dinner roll;hamburger bun;hot dog bun;sweet roll;sweet rolls", ["Bread, roll, soft"], "light and airy; was cornbread 0.43"),
    ("cornmeal (fao)", "pile", "cornmeal;corn meal", ["Corn/maize, meal"], "dry meal, ASI bulk density"),
    ("bread crumbs (fao)", "pile", "bread crumbs;breadcrumbs", ["Breadcrumbs"], "dry crumbs"),
]


def num(s):
    a = [float(x) for x in s.replace(" ", "").split("-") if x]
    return sum(a) / len(a)


def main():
    fao = {r["food"]: r for r in csv.DictReader(open(FAO))}
    out = []
    for food, kind, syn, ents, note in ROWS:
        vals = [num(fao[e]["density_g_ml"]) for e in ents]
        bulk = round(statistics.median(vals), 3)
        basis = "; ".join(f"'{e}' {fao[e]['density_g_ml'][:6]} [{BIB.get(fao[e]['biblio_id'].strip(), fao[e]['biblio_id'])}]" for e in ents) + f" | median -> {bulk} | {note}"
        mat = bulk if kind in ("liquid", "puree") else ""        # void-free fluid: material = bulk (topping rule reads the material column)
        out.append(dict(food=food, kind=kind, bulk_density_g_ml=bulk, material_density_g_ml=mat, synonyms=syn, source=SRC, basis=basis,
                        is_estimate=0, uncertainty="+-10% (measurement + composition spread); as-served pile / piece value, not material density"))
    with open(D / "bulk_density_fao.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader(); w.writerows(out)
    print(len(out), "rows")


if __name__ == "__main__":
    main()
