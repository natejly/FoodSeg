"""Truth audit for the end-to-end calorie baseline: how gt.json mass_g / kcal / volume_ml of MetaFood3D-mesh scenes are defined, and how circular that is with our tables.

    python -m eval.kcal_e2e_truth --list LIST --xlsx complete_dataset_nutrition_v2.xlsx --out truth.json [--data DATA]

LIST lines: `<set>\t<scan dir>`.  Per item (scanned MF3D meshes only; synth.spec_hard "a scan's mass scales with its volume"):
  mass_g = sheet Weight (g) x s^3,  kcal = sheet Energy (Kcal) x s^3   (s = the scene's serving scale, 0.95-1.05; synth/spec_hard.py:1364-1380)
  volume_ml = mesh volume x s^3 (the mesh unit was chosen so the mesh volume agrees with the sheet's own Volume column, synth/assets.py).
Checks written per item: mass_g / Weight -> implied s (must be in [0.95, 1.05]); kcal/mass vs Energy/Weight (must be equal: same s^3); kcal per 100 g of the sheet vs the FNDDS
table row of the sheet's own FNDDS code (how independent the truth kcal/g is from our table); kcal per 100 g our L1b name lookup gives for the true name vs the sheet (name-matching error with
a perfect name); mesh volume vs sheet Volume; true bulk density mass / volume.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def norm(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def _read_xlsx(xlsx: Path) -> list[list]:
    """First worksheet of an .xlsx as a list of rows (stdlib only: the thesis env has no openpyxl)."""
    import zipfile
    import xml.etree.ElementTree as ET
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    z = zipfile.ZipFile(xlsx)
    sst = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
            sst.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
    sheet = sorted(n for n in z.namelist() if n.startswith("xl/worksheets/sheet"))[0]
    rows = []
    for r in ET.fromstring(z.read(sheet)).iter("{%s}row" % ns["m"]):
        row = {}
        for c in r.findall("m:c", ns):
            col = 0
            for ch in re.match(r"[A-Z]+", c.get("r")).group(0):
                col = col * 26 + ord(ch) - 64
            v = c.find("m:v", ns)
            if c.get("t") == "inlineStr":
                val = "".join(t.text or "" for t in c.iter("{%s}t" % ns["m"]))
            elif v is None:
                val = None
            elif c.get("t") == "s":
                val = sst[int(v.text)]
            elif c.get("t") in ("str", "b", "e"):
                val = v.text
            else:
                val = float(v.text)
            row[col - 1] = val
        rows.append([row.get(i) for i in range(max(row) + 1)] if row else [])
    return rows


def load_sheet(xlsx: Path) -> dict:
    rows = iter(_read_xlsx(xlsx))
    head = next(rows)
    col = {str(h).strip(): i for i, h in enumerate(head) if h}
    out = {}
    for r in rows:
        r = list(r) + [None] * (len(head) - len(r))
        if not r or r[col["Object_name"]] is None:
            continue
        g = {k: r[i] for k, i in col.items()}
        num = lambda k: float(g[k]) if isinstance(g.get(k), (int, float)) else None  # noqa: E731
        out[(norm(g["Object_name"]), norm(g["Food_Type"]))] = {
            "object": str(g["Object_name"]).strip(), "type": str(g["Food_Type"]).strip(), "code": g.get("FNDDS Food Code"),
            "weight": num("Weight (g)"), "energy": num("Energy (Kcal)"), "volume": num("Volume")}
    return out


def sheet_row(sheet: dict, asset_id: str, category: str):
    """asset ids are `metafood3d_<category>_<object>` (synth.assets index_mesh_dir)."""
    rest = asset_id[len("metafood3d_"):]
    cat_n = norm(category)
    obj_n = norm(rest[len(category) + 1:]) if rest.lower().startswith(category.lower() + "_") else None
    if obj_n is not None and (cat_n, obj_n) in sheet:
        return sheet[(cat_n, obj_n)]
    for (c, o), v in sheet.items():             # fallback: concatenation match
        if c + o == norm(rest) or (c == cat_n and o == norm(rest)):
            return v
    return None


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--xlsx", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--data", type=Path, default=None, help="data dir with fndds/ and nutrition_local.csv (default: the tree's own)")
    a = ap.parse_args(argv)
    import csv
    from foodscan import matching
    from foodscan.nutrition import DEFAULT_DATA_DIR, local_per100g
    matching.set_level("L1b")
    data = a.data or DEFAULT_DATA_DIR
    fndds = {}
    with open(Path(data) / "fndds" / "fndds_2019_2020_per100g.csv") as f:
        for r in csv.DictReader(f):
            fndds[str(r["food_code"])] = r
    sheet = load_sheet(a.xlsx)
    out = {}
    for ln in a.list.read_text().splitlines():
        if not ln.strip():
            continue
        _, d = ln.split("\t")
        sd = Path(d)
        gt = json.loads((sd / "gt.json").read_text())
        items = []
        for it in gt["items"]:
            row = {k: it.get(k) for k in ("id", "name", "category", "source", "asset_id", "volume_ml", "mass_g", "kcal", "mass_source", "off_container",
                                          "volume_envelope_ml", "bulk_density_g_ml", "procedural", "generated")}
            sh = sheet_row(sheet, it["asset_id"], it["category"]) if str(it.get("asset_id", "")).startswith("metafood3d_") else None
            row["sheet"] = sh
            if sh and sh["weight"] and it.get("mass_g"):
                s3 = it["mass_g"] / sh["weight"]
                row["scale_implied"] = s3 ** (1 / 3)
                row["kcal100_gt"] = 100 * it["kcal"] / it["mass_g"] if it.get("kcal") is not None else None
                row["kcal100_sheet"] = 100 * sh["energy"] / sh["weight"] if sh["energy"] is not None else None
                row["mesh_vol_vs_sheet_vol"] = (it["volume_ml"] / s3) / sh["volume"] if sh["volume"] else None
                fr = fndds.get(str(int(sh["code"]))) if sh["code"] not in (None, "") and str(sh["code"]).replace(".0", "").isdigit() else None
                row["fndds_code_row"] = {"description": fr["description"], "kcal100": float(fr["kcal"])} if fr else None
            if it.get("mass_g") and it.get("volume_ml"):
                row["rho_true_g_ml"] = it["mass_g"] / it["volume_ml"]
            lk = local_per100g(it["name"])
            row["our_name_kcal100"] = lk["kcal"] if lk else None
            row["our_name_match"] = lk["matched"] if lk else None
            items.append(row)
        out[sd.name] = {"container": gt["container"]["kind"], "items": items}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, default=float))
    n = sum(len(v["items"]) for v in out.values())
    print(f"{len(out)} scenes, {n} items -> {a.out}")


if __name__ == "__main__":
    main()
