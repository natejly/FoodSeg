"""Index the downloaded open assets (eval.openassets_fetch output) into `assets_open.jsonl`, with the project's filters.

    cd pipeline && python -m eval.openassets_ingest --raw $S/openassets/raw --out $S/openassets/index \
        [--collision-cache DIR] [--colour-json colour_check.json] [--visual-rejects visual_rejects.json] [--no-collision]

Per food: load (trimesh), weld + hole fill (`closure`), exact volume of the closed mesh, connected bodies, texture colour
(project's qa_colour Lab), size against asset_qa's plausible range (flag only, never rescaled), CoACD collision
decomposition (`synth.collision`), mass by the project's density table (`mass_source: density_table`, mass_g left None so
gt.json labels it `density`, never `asset`). Per dish: rim diameter, depth, wall profile, symmetry, interior closure, and a
fitted `geometry.Container` (`container_fit`); then the existing placement code (`synth.mesh_place`) is run on the fitted
container with the accepted foods to show that food can be placed. HDRIs and table textures are checked and converted
(ambientCG maps are renamed to the generator's diffuse / rough / normal_gl).
A second run with --colour-json (from eval.openassets_preview) and --visual-rejects applies the render-based colour check
and the hand verdicts on the preview sheets.
"""
from __future__ import annotations

import argparse
import json
import shutil
import struct
from pathlib import Path

import numpy as np

from synth import assets_open as ao
from synth.assets import ONLINE_CATEGORY, _rec
from synth.asset_qa import _parse_expected

FOOD_REJECT = {   # Poly Haven food-tagged models that are not a single plated-food asset
    "bananas": "bunch of 5 bananas in one 60 cm mesh",
    "long_life_food": "packaged goods (cartons, tins), not food",
    "russian_food_cans_01": "packaged goods (cans), not food",
    "wooden_cutting_board": "a board (clutter), not food",
}
HARD_SIZE = (0.6, 1.6)     # reject outside [0.6 x lower, 1.6 x upper] of the plausible range; between that and +-15 % only flag
CATEGORY = {**ONLINE_CATEGORY, "carrot_cake": "whole cake", "strawberry_chocolate_cake": "whole cake",
            "bananas": "banana", "hamburger_buns": "bread roll"}
SIZE_REF_OVERRIDE = {"whole cake": (16.0, 26.0, "platter")}   # the asset_qa table's `cake` is a slice / small cake
SERVE_OVERRIDE = {"carrot_cake": "platter", "strawberry_chocolate_cake": "platter"}
DISH_KEEP = {"wooden_bowl_01": "bowl", "wooden_bowl_02": "bowl", "carved_wooden_plate": "plate"}
DISH_REJECT = {   # Poly Haven dish-tagged models that are not a plate or a bowl
    "brass_goblets": "goblets (cups)", "brass_pan_01": "cooking pan with a handle", "brass_pot_02": "pot",
    "brass_vase_04": "vase", "ceramic_pot": "65 cm storage pot", "jug_01": "jug", "pot_enamel_01": "enamel cooking pot",
    "tea_set_01": "tea set, 10 separate pieces in one mesh", "wine_bottles_01": "wine bottles", "wooden_spoon": "cutlery",
}


def food_record(src: dict, raw: Path, cache: Path | None, do_collision: bool) -> dict:
    aid = src["id"]
    p = raw / "polyhaven" / aid / f"{aid}.gltf"
    cat = CATEGORY.get(aid) or src["name"].lower()
    base = dict(id=f"polyhaven_{aid}", source="polyhaven", name=cat, category=cat, object=aid, path=str(p.resolve()),
                fmt="gltf", to_m=1.0, up_axis="Z", role="food", pool_kind="asset", pool="polyhaven_food",
                licence="CC0", attribution=src.get("attribution", ""), url=src["url"], mass_source="density_table",
                mass_g=None, open_ok=False, open_reason=None)
    if aid in FOOD_REJECT:
        return _rec(**{**base, "open_reason": FOOD_REJECT[aid]})
    m, pieces = ao.load_zup(p, "gltf")
    w, closure = ao.weld_close(m)
    nb = ao.bodies(w)
    wt = closure != "open"
    vol = float(abs(w.volume) * 1e6) if wt else float(w.convex_hull.volume * 1e6)
    ext = m.extents
    exp = _parse_expected().get(cat)
    sz = ao.size_check(cat, ext)
    if cat in SIZE_REF_OVERRIDE:
        lo, hi, _ = SIZE_REF_OVERRIDE[cat]
        d = float(ext.max()) * 100
        sz = {"max_dim_cm": round(d, 1), "range_cm": [lo, hi], "range_source": "override",
              "verdict": "plausible" if lo * ao.SIZE_TOL[0] <= d <= hi * ao.SIZE_TOL[1] else "implausible"}
    dens = ao.density_info(cat)
    tex = ao.texture_lab(pieces)
    serve = SERVE_OVERRIDE.get(aid) or (exp or {}).get("serve") or "plated"
    rec = {**base, "volume_ml": vol, "volume_source": "mesh_filled" if wt else "hull", "volume_ok": wt, "watertight": wt,
           "closure": closure, "bodies": nb, "extent_m": ext.tolist(), "n_faces": int(len(w.faces)),
           "dimensions_mm_published": src.get("dimensions_mm"), "size_check": sz, "texture": tex, "serve": serve,
           "plate_ok": serve not in ("whole_produce", "platter"), "mass_g_est": vol * dens["density_g_ml"],
           "mass_g_est_foodscan": vol * dens.get("foodscan_density_g_ml", float("nan")), **dens}
    why = []
    if not wt:
        why.append(f"open mesh after weld + hole fill (closure {closure}); volume would be the hull")
    if nb > 1:
        why.append(f"{nb} bodies in one mesh (cluster)")
    ratio = (sz["max_dim_cm"] / sz["range_cm"][1]) if sz.get("range_cm") else 1.0
    low = (sz["max_dim_cm"] / sz["range_cm"][0]) if sz.get("range_cm") else 1.0
    rec["size_flag"] = sz["verdict"] not in ("plausible", "no_reference")          # outside range +-15 %: flagged, kept at published scale
    if ratio > HARD_SIZE[1] or low < HARD_SIZE[0]:
        why.append(f"size implausible: {sz['max_dim_cm']} cm vs {sz['range_cm']} (x{ratio:.2f} of the upper bound)")
    if tex is None:
        why.append("no texture or colour")
    elif tex["magenta"]:
        why.append("texture colour magenta (missing-texture signature)")
    if do_collision and not why and cache is not None:
        try:
            from synth import collision
            cp = collision.ensure({"id": rec["id"], "path": rec["path"], "fmt": "gltf", "up_axis": "Z"}, cache)
            parts = collision.load(cp)
            rec["collision"] = {"file": cp.name, "n_parts": len(parts)}
        except Exception as e:  # noqa: BLE001
            why.append(f"collision decomposition failed: {e!r}"[:120])
    rec["open_ok"], rec["open_reason"] = not why, "; ".join(why) or None
    return _rec(**rec)


def dish_record(src: dict, raw: Path) -> dict:
    source, aid = src["source"], src["id"]
    if source == "polyhaven":
        path, fmt = raw / source / aid / f"{aid}.gltf", "gltf"
    else:
        path, fmt = raw / source / aid / "meshes" / "model.obj", "obj"
    pool = "polyhaven" if source == "polyhaven" else "gso"
    base = dict(id=f"{source}_{aid}", source=source, name=aid, category=aid, object=aid, path=str(path.resolve()), fmt=fmt,
                to_m=1.0, up_axis="Z", role="container", pool_kind="dish", pool=pool, licence=src.get("licence", "CC0"),
                attribution=src.get("attribution", ""), url=src["url"], open_ok=False, open_reason=None)
    if source == "polyhaven" and aid in DISH_REJECT:
        return _rec(**{**base, "open_reason": DISH_REJECT[aid]})
    m, _ = ao.load_zup(path, fmt)
    d = ao.dish_measure(m)
    why = []
    if not d["interior_clean"]:
        why.append(f"interior not clean (coverage {d['interior_coverage']}, open edge {d['interior_open_edge_mm']} mm, up-normals {d['top_up_normal_frac']})")
    if d["container_fit"]["fit_rms_mm"] > 6.0:
        why.append(f"container fit rms {d['container_fit']['fit_rms_mm']} mm (profile not well described by the generator's dish model)")
    ext = np.asarray(d["extent_mm"]) / 1e3
    return _rec(**{**base, **d, "extent_m": ext.tolist(), "dish_kind": d["kind"], "open_ok": not why,
                   "open_reason": "; ".join(why) or None})


def hdri_record(src: dict, raw: Path) -> dict:
    p = raw / "polyhaven_hdri" / src["id"] / f"{src['id']}_2k.hdr"
    base = dict(id=f"hdri_{src['id']}", source="polyhaven_hdri", name=src["id"], role="hdri", pool_kind="hdri", pool="polyhaven",
                path=str(p.resolve()), licence="CC0", url=src["url"], open_ok=False, open_reason=None)
    try:
        with open(p, "rb") as f:
            head = f.read(200)
        txt = head.decode("latin1")
        if not txt.startswith("#?RADIANCE"):
            raise ValueError("not a Radiance HDR")
        res = [l for l in txt.split("\n") if l.startswith(("-Y", "+Y"))][0].split()
        base.update(height=int(res[1]), width=int(res[3]), open_ok=True)
    except Exception as e:  # noqa: BLE001
        base["open_reason"] = f"unreadable: {e!r}"[:100]
    return _rec(**base)


def table_record(src: dict, raw: Path, conv: Path) -> dict:
    from PIL import Image
    source, aid = src["source"], src["id"]
    base = dict(id=f"table_{source}_{aid}", source=source, name=aid, role="surface", pool_kind="table",
                pool="polyhaven" if source == "polyhaven_surface" else "ambientcg", kind=src.get("kind", "wood"),
                licence="CC0", url=src["url"], open_ok=False, open_reason=None)
    d = raw / source / aid
    if source == "ambientcg":
        out = conv / "ambientcg" / aid
        out.mkdir(parents=True, exist_ok=True)
        for k, suffix in (("diffuse.jpg", "_2K-JPG_Color.jpg"), ("rough.jpg", "_2K-JPG_Roughness.jpg"),
                          ("normal_gl.jpg", "_2K-JPG_NormalGL.jpg")):
            shutil.copyfile(d / f"{aid}{suffix}", out / k)
        d = out
        tile, tsrc = 1.0, "default (ambientCG gives no tile size in its API; unverified)"
        base["kind"] = "wood" if aid.startswith("Wood") else "stone" if aid.startswith(("Marble", "Concrete", "Plaster")) else "cloth"
    else:
        dims = src.get("dimensions_mm")
        tile, tsrc = (max(dims[:2]) / 1000.0, "polyhaven dimensions") if dims else (1.0, "default")
    try:
        im = Image.open(d / "diffuse.jpg")
        a = np.asarray(im.convert("RGB").resize((64, 64)), float) / 255
        ok = all((d / f).is_file() for f in ("diffuse.jpg", "rough.jpg", "normal_gl.jpg"))
        base.update(path=str(d.resolve()), tile_m=float(tile), tile_m_source=tsrc, size=list(im.size),
                    mean_srgb=(a.mean((0, 1)) * 255).round().astype(int).tolist(), open_ok=ok,
                    open_reason=None if ok else "missing map")
    except Exception as e:  # noqa: BLE001
        base["open_reason"] = f"unreadable: {e!r}"[:100]
    return _rec(**base)


def generic_pieces() -> list[dict]:
    """Scan-like stand-ins of ordinary plated-food sizes (no mesh file: footprint from the extent), to test the dishes
    independently of how few open foods are small enough for a bowl."""
    out = []
    for i, (cat, ext, vol) in enumerate([("meatball", (0.035, 0.035, 0.035), 22), ("potato piece", (0.055, 0.04, 0.03), 45),
                                         ("cutlet", (0.09, 0.06, 0.018), 70), ("dumpling", (0.05, 0.04, 0.025), 35),
                                         ("florets", (0.06, 0.055, 0.05), 60), ("cookie", (0.07, 0.07, 0.012), 30)]):
        out.append({"id": f"test_{cat}", "name": cat, "category": cat, "extent_m": list(ext), "volume_ml": vol, "fmt": "obj",
                    "up_axis": "Z", "to_m": 1.0, "role": "food", "procedural": False})
    return out


def placement_test(dishes: list[dict], foods: list[dict], seeds: int = 6, key: str = "placement_test_open_foods") -> None:
    """Run the existing mesh_place.pick_items / place_best on each dish's fitted container (as spec_hard does for the
    procedural dish) with the accepted foods; records placed / unplaced piece counts per dish in `placement_test`."""
    from synth import mesh_place
    from synth.geometry import container_from_json
    for dsh in dishes:
        c = container_from_json(dsh["container_fit"])
        res = []
        for sd in range(seeds):
            rng = np.random.default_rng(sd)
            rej: list = []
            if c.kind == "plate":
                fit = c.fit_r
                pcs = mesh_place.pick_items(rng, foods, "plate", (2, 4), mesh_place.USABLE_FRAC["plate"] * np.pi * fit ** 2,
                                            frozenset(), None, fit, mesh_place.SCALE_RANGE, rej)
                placed, un = mesh_place.place_best(rng, pcs, c.z_in, fit, None, mesh_place.MARGIN_M) if pcs else ([], [])
            else:
                use_r = mesh_place.bowl_use_r(c)
                pcs = mesh_place.pick_items(rng, foods, "bowl", (2, 4), mesh_place.USABLE_FRAC["bowl"] * np.pi * use_r ** 2,
                                            frozenset(), {"floor": c.floor, "H": c.H, "z_in": c.z_in, "R": c.R}, c.R,
                                            mesh_place.SCALE_RANGE, rej)
                placed, un = mesh_place.place_best(rng, pcs, c.z_in, 0.9 * c.R, c.H, mesh_place.MARGIN_M) if pcs else ([], [])
            res.append({"picked": len(pcs), "placed": len(placed), "unplaced": len(un)})
        dsh[key] = {"seeds": seeds, "picked_mean": float(np.mean([r["picked"] for r in res])),
                                 "placed_mean": float(np.mean([r["placed"] for r in res])),
                                 "scenes_with_zero_pieces": sum(r["placed"] == 0 for r in res),
                                 "unplaced_total": sum(r["unplaced"] for r in res)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--collision-cache", default=None)
    ap.add_argument("--no-collision", action="store_true")
    ap.add_argument("--colour-json", default=None, help="eval.openassets_preview colour_check.json")
    ap.add_argument("--visual-rejects", default=None, help='{"<asset id>": "reason"} from looking at the previews')
    args = ap.parse_args()
    raw, out = Path(args.raw), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cache = Path(args.collision_cache) if args.collision_cache else out.parent / "collision"
    srcs = [json.loads(l) for l in (raw / "sources.jsonl").read_text().splitlines() if l.strip()]
    recs = []
    for s in srcs:
        try:
            if s["source"] == "polyhaven":
                is_food = "food" in s.get("ph_categories", [])
                if is_food:
                    recs.append(food_record(s, raw, cache, not args.no_collision))
                if "dishes" in s.get("ph_categories", []):
                    recs.append(dish_record(s, raw))
            elif s["source"] == "gso":
                recs.append(dish_record(s, raw))
            elif s["source"] == "polyhaven_hdri":
                recs.append(hdri_record(s, raw))
            elif s["source"] in ("polyhaven_surface", "ambientcg"):
                recs.append(table_record(s, raw, out / "converted"))
        except Exception as e:  # noqa: BLE001
            print(f"FAILED {s['source']}/{s['id']}: {e!r}")
            recs.append(_rec(id=f"{s['source']}_{s['id']}", source=s["source"], name=s["id"], open_ok=False,
                             open_reason=f"ingest error {e!r}"[:150], role="error", pool_kind="error", pool="none"))
    if args.colour_json and Path(args.colour_json).exists():
        col = json.loads(Path(args.colour_json).read_text())
        for r in recs:
            c = col.get(r["id"])
            if c and r.get("role") == "food":
                r["colour_check"] = c
                if c.get("verdict") == "hue_shift" and r["open_ok"]:
                    r["open_ok"], r["open_reason"] = False, f"colour check: render hue shifted {c['hue_shift_deg']} deg from the texture"
    if args.visual_rejects and Path(args.visual_rejects).exists():
        vr = json.loads(Path(args.visual_rejects).read_text())
        for r in recs:
            if r["id"] in vr:
                r["open_ok"], r["open_reason"] = False, f"preview: {vr[r['id']]}"
                r["visual_reject"] = True
    foods = [r for r in recs if r.get("pool_kind") == "asset" and r["open_ok"]]
    dishes = [r for r in recs if r.get("pool_kind") == "dish" and r["open_ok"]]
    if dishes and foods:
        placement_test(dishes, foods)
    if dishes:
        placement_test(dishes, generic_pieces(), key="placement_test_generic_pieces")
    tmp = out / "assets_open.jsonl.tmp"                 # atomic: a generator reading the index never sees a half-written file
    tmp.write_text("".join(json.dumps(r) + "\n" for r in recs))
    tmp.replace(out / "assets_open.jsonl")
    by = {}
    for r in recs:
        k = f"{r.get('pool_kind')}/{r.get('pool')}"
        b = by.setdefault(k, {"total": 0, "ok": 0})
        b["total"] += 1
        b["ok"] += bool(r["open_ok"])
    print(json.dumps(by, indent=1))
    for r in recs:
        if not r["open_ok"]:
            print(f"REJECT {r['id']}: {r['open_reason']}")


if __name__ == "__main__":
    main()
