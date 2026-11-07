"""Download a small food-like YCB (HF ll4ma-lab/ycb-fixed-meshes poisson/) + GSO (HF suvadityamuk/google-scanned-objects-raw) set.
    python fetch_assets.py <out_dir>"""
import sys, zipfile, io, urllib.request, urllib.parse
from pathlib import Path

out = Path(sys.argv[1])
YCB = ["002_master_chef_can", "003_cracker_box", "004_sugar_box", "005_tomato_soup_can-1", "006_mustard_bottle",
       "007_tuna_fish_can", "008_pudding_box", "009_gelatin_box", "010_potted_meat_can", "011_banana",
       "012_strawberry", "013_apple", "014_lemon", "015_peach", "016_pear", "017_orange", "018_plum", "024_bowl"]
GSO = ["BAGEL_WITH_CHEESE", "Little_Debbie_Cloud_Cakes_10_ct", "Little_Debbie_Chocolate_Cupcakes_8_ct",
       "Vans_Cereal_Honey_Nut_Crunch_11_oz_box", "Nestl_Crunch_Girl_Scouts_Cookie_Flavors_Caramel_Coconut_78_oz_box",
       "KS_Chocolate_Cube_Box_Assortment_By_Neuhaus_2010_Ounces",
       "Nestle_Nesquik_Chocolate_Powder_Flavored_Milk_Additive_109_Oz_Canister",
       "Polar_Herring_Fillets_Smoked_Peppered_705_oz_total", "Black_Forest_Fruit_Snacks_Juicy_Filled_Centers_10_pouches_9_oz_total",
       "Twinlab_100_Whey_Protein_Fuel_Cookies_and_Cream", "Threshold_Bead_Cereal_Bowl_White",
       "Threshold_Porcelain_Serving_Bowl_Coupe_White", "Sea_to_Summit_Xl_Bowl", "Room_Essentials_Bowl_Turquiose",
       "Threshold_Ramekin_White_Porcelain", "Threshold_Porcelain_Coffee_Mug_All_Over_Bead_White",
       "Room_Essentials_Mug_White_Yellow", "Now_Designs_Bowl_Akita_Black", "Cole_Hardware_Butter_Dish_Square_Red",
       "Nordic_Ware_Original_Bundt_Pan", "Fruity_Friends", "Squirt_Strain_Fruit_Basket"]
HF = "https://huggingface.co/datasets/"

def get(url):
    with urllib.request.urlopen(urllib.parse.quote(url, safe=":/?=&")) as r:
        return r.read()

for n in YCB:
    d = out / "ycb" / n
    if (d / "textured.obj").exists():
        continue
    d.mkdir(parents=True, exist_ok=True)
    for f in ("textured.obj", "textured.mtl", "textured.png"):
        (d / f).write_bytes(get(f"{HF}ll4ma-lab/ycb-fixed-meshes/resolve/main/{n}/poisson/{f}"))
    print("ycb", n, flush=True)
for n in GSO:
    d = out / "gso" / n
    if d.exists():
        continue
    try:
        zipfile.ZipFile(io.BytesIO(get(f"{HF}suvadityamuk/google-scanned-objects-raw/resolve/main/{n}.zip"))).extractall(d)
        print("gso", n, flush=True)
    except Exception as e:  # noqa: BLE001
        print("FAIL", n, e)
