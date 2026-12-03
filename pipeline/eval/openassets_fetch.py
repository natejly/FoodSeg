"""Anonymous download of the openly licensed asset sources (no login, no form, generic User-Agent).

    cd pipeline && python -m eval.openassets_fetch --out $S/openassets/raw [--list] [--sources ...]

Sources (each in its own directory OUT/<source>/<id>/, files exactly as published):
  polyhaven          food-tagged and dish-tagged glTF models, CC0 (api.polyhaven.com/assets?type=models&categories=food|dishes)
  polyhaven_hdri     curated indoor / studio HDRIs, 2k .hdr, CC0   (list: synth.fetch_assets.HDRIS)
  polyhaven_surface  curated tabletop PBR textures, 2k jpg, CC0     (list: synth.fetch_assets.SURFACES)
  gso                Google Scanned Objects bowls and plates via Gazebo Fuel; only models whose own licence field is
                     CC BY 4.0 or CC0 are taken (the Fuel API reports the licence per model)
  ambientcg          a few CC0 tabletop materials, 2K-JPG zips (ambientcg.com/api/v2/full_json)

OUT/sources.jsonl: one line per downloaded item (source, id, role, licence, attribution, url, files with sha256).
OUT/CHECKSUMS.sha256: every downloaded file.  OUT/fetch_report.json: counts and bytes per source.
Re-running resumes (an item with a .done marker is skipped).  Only meshes and textures are fetched, nothing is
executed; zip members with absolute or '..' paths are skipped.  No request carries a name, a project or an account.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path

from synth import fetch_assets as fa

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
fa.UA = UA          # the original fetcher names the project in its User-Agent; requests here must be generic

OK_LICENCES = ("creative commons zero", "creative commons attribution 4.0", "cc0", "cc by 4.0")
GSO_NAMES = ("bowl", "plate")
# tabletop materials, by ambientCG asset id: chosen from the site's wood / marble / fabric / concrete / plaster
# listings; kept only if the preview contact sheet (openassets_preview) looks like a tabletop
AMBIENTCG_IDS = ["Wood099", "Wood097", "Marble006", "Marble012", "Fabric030", "Concrete034", "Plaster003", "Wood051"]


def polyhaven_models() -> list[dict]:
    """All food-tagged and dish-tagged Poly Haven models (the role is decided later, by name and size)."""
    out, seen = [], set()
    for cat in ("food", "dishes"):
        idx = json.loads(fa.get(f"https://api.polyhaven.com/assets?type=models&categories={cat}"))
        for aid, info in sorted(idx.items()):
            if aid in seen:
                continue
            seen.add(aid)
            files = json.loads(fa.get(f"https://api.polyhaven.com/files/{aid}"))["gltf"]["2k"]["gltf"]
            out.append({"source": "polyhaven", "id": aid, "name": info["name"], "role": "unclassified",
                        "ph_categories": info.get("categories", []), "licence": "CC0",
                        "attribution": ", ".join(info.get("authors", {})), "url": f"https://polyhaven.com/a/{aid}",
                        "dimensions_mm": info.get("dimensions"),
                        "_files": {f"{aid}.gltf": files["url"], **{k: v["url"] for k, v in files["include"].items()}}})
    return out


def gso_models() -> list[dict]:
    old = dict(fa.GSO_QUERIES)
    fa.GSO_QUERIES.clear()
    fa.GSO_QUERIES.update({q: "container" for q in GSO_NAMES})
    try:
        recs = fa.gso()
    finally:
        fa.GSO_QUERIES.clear()
        fa.GSO_QUERIES.update(old)
    keep = []
    for r in recs:
        lic = str(r["licence"]).lower()
        if any(k in lic for k in OK_LICENCES):
            keep.append(r)
        else:
            print(f"SKIP gso/{r['id']}: licence '{r['licence']}' not confirmed as CC0 / CC BY 4.0")
    return keep


def ambientcg_materials() -> list[dict]:
    out = []
    for aid in AMBIENTCG_IDS:
        d = json.loads(fa.get(f"https://ambientcg.com/api/v2/full_json?id={aid}&include=downloadData"))
        if not d.get("foundAssets"):
            print(f"SKIP ambientcg/{aid}: not found")
            continue
        a = d["foundAssets"][0]
        url = next((x["fullDownloadPath"] if "fullDownloadPath" in x else x["downloadLink"] for x in
                    a["downloadFolders"]["default"]["downloadFiletypeCategories"]["zip"]["downloads"]
                    if x["attribute"] == "2K-JPG"), None)
        if not url:
            continue
        out.append({"source": "ambientcg", "id": aid, "name": aid, "role": "surface", "kind": "ambientcg",
                    "licence": "CC0", "attribution": "ambientCG", "url": f"https://ambientcg.com/a/{aid}",
                    "tags": a.get("tags", [])[:10], "_zip": url})
    return out


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch_item(rec: dict, out: Path) -> None:
    if rec["source"] == "ambientcg":                       # same safe extraction as fetch_assets.fetch
        d = out / "ambientcg" / rec["id"]
        if (d / ".done").exists():
            return
        d.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(fa.get(rec["_zip"]))) as z:
            for m in z.infolist():
                if not m.is_dir() and not m.filename.startswith("/") and ".." not in m.filename \
                        and m.filename.lower().endswith((".jpg", ".png", ".mtlx", ".usdc")):
                    z.extract(m, d)
        (d / ".done").write_text("ok")
    else:
        fa.fetch(rec, out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--sources", nargs="+", default=["polyhaven", "polyhaven_hdri", "polyhaven_surface", "gso", "ambientcg"])
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    getters = {"polyhaven": polyhaven_models, "polyhaven_hdri": fa.hdris, "polyhaven_surface": fa.surfaces,
               "gso": gso_models, "ambientcg": ambientcg_materials}
    recs = [r for s in args.sources for r in getters[s]()]
    for r in recs:
        print(f"{r['source']:<18} {r['id']}")
    print(len(recs), "items")
    if args.list:
        return
    out.mkdir(parents=True, exist_ok=True)
    lines, sums, report = {}, [], {}
    for r in recs:
        try:
            fetch_item(r, out)
        except Exception as e:  # noqa: BLE001
            print(f"FAILED {r['source']}/{r['id']}: {e}")
            continue
        d = out / r["source"] / r["id"]
        files = {}
        for p in sorted(d.rglob("*")):
            if p.is_file() and p.name != ".done":
                files[str(p.relative_to(d))] = sha256(p)
                sums.append(f"{files[str(p.relative_to(d))]}  {r['source']}/{r['id']}/{p.relative_to(d)}")
        rec = {k: v for k, v in r.items() if not k.startswith("_")}
        rec["files"] = files
        lines[(r["source"], r["id"])] = rec
        s = report.setdefault(r["source"], {"items": 0, "files": 0, "bytes": 0})
        s["items"] += 1
        s["files"] += len(files)
        s["bytes"] += sum((d / f).stat().st_size for f in files)
    (out / "sources.jsonl").write_text("".join(json.dumps(v) + "\n" for v in lines.values()))
    (out / "CHECKSUMS.sha256").write_text("\n".join(sums) + "\n")
    (out / "fetch_report.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
