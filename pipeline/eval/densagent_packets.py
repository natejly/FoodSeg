"""Item packets for the density-agent experiment (docs/DENSITY_AGENT.md). CPU only, no API.

    cd pipeline
    python -m eval.densagent_packets frames                 # pick 5 frames per item from the GT masks -> /tmp/densagent_private/rgb_list.txt
    # fetch those rgb frames (read-only ssh tar, command printed by `frames`), then:
    python -m eval.densagent_packets stage-data             # sanitized copy of the reference tables -> /tmp/densagent_run/data
    python -m eval.densagent_packets build                  # packets/<split>/<item_id>/ + truth/<split>.json

Images: crops of the item from the simulated-scan RGB frames of the stored MF3D end-to-end scans (results/metafood3d/e2e/README.md;
cluster data/metafood3d/e2e_scans/orbit/<key>/rgb/*.jpg, 960x720), cropped to the GT-mask box + 15 % margin (same crop rule as
foodscan.gpt_assist.item_crops), the stored GPT runs' original crop directory no longer exists. Frames: the largest-mask frame in each
quarter of the 24 orbit frames plus the larger of the 2 overhead frames (5 images). Geometry: the stored pipeline run
(results/error_budget/mass/items_F.json, cfg F = oracle name + GT masks, carved volume); name-dependent fields are NOT given.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import secrets
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

WORK = Path("/tmp/densagent_private")      # truth, salt, scans, naming, key lists, master packets: NEVER visible to an agent
RUN = Path("/tmp/densagent_run")            # the only tree an agent sees: food_ref.py, data/, runs/<arm>_<vol>/<split>/<item_id>/
DATA_ROOT = Path("/home/nate/Thesis")
SCANS = WORK / "scans"                       # <key>/gt/masks/*.png (+ <key>/rgb/*.jpg after the fetch)
CLUSTER_SCANS = "/nfs/roberts/project/cpsc4900/cpsc4900_njl36/data/metafood3d/e2e_scans/orbit"
MARGIN, MAXSIDE = 0.15, 640
QUARTERS = [range(0, 6), range(6, 12), range(12, 18), range(18, 24)]
OVERHEAD = (24, 25)
SSH = "ssh -o BatchMode=yes -o ConnectTimeout=15 -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet"

TASK_TEMPLATE = """# Task: estimate one food item's bulk density and nutrition

You are given one food item that was scanned on a table. Estimate its bulk density and nutrition per 100 g, then its mass and calories.

## What you have
- `view_1.jpg` ... (crops of the item from different camera positions){geometry_images_note}
- `{geometry_file}`: measurements from the 3D scan (see "Geometry" below).
{tools_block}
## Geometry
`measured_volume_ml` is the scanned volume of the item as it lies (air between pieces and internal voids inside it are included).
`bulk_density_g_ml` in your answer means mass / `measured_volume_ml`: the density to multiply this volume by to get mass.
A whole compact item (an apple) is close to its material density; a heap of pieces, a hollow or porous item is lower.
`fill_ratio` = measured volume / (footprint x height): near 1 is a compact block, low is a hollow, pointed or irregular shape.
`envelope_over_measured` = envelope volume (surface closed over gaps) / measured volume: clearly above 1 means visible voids / loose packing.

## Rules
- Only use the files in this packet and the reference tables. Do not read other files on this machine, do not look for the dataset or any answer key.
- You may say "use the table row unchanged": set `table_row_unchanged` true and give that row's value.
- Reason per instance: preparation state (raw / cooked / fried / breaded), packing, porosity, pieces versus one body, container.
- Give a calibrated range: `low` and `high` should be about an 80 % interval for the true density.
- Mass must equal bulk_density_g_ml x measured_volume_ml, and kcal = mass_g x kcal_per_100g / 100.

## Answer
Write ONLY one JSON object (no prose) to `answer.json`. Schema:
```json
{answer_schema}
```
"""

ANSWER_SCHEMA = {
    "name": "short generic food name, as in a nutrition table",
    "fndds_code": "FNDDS food_code string of the best entry, or null",
    "kind": "pile | pieces | puree | liquid | solid | single | leaf | topping",
    "bulk_density_g_ml": {"estimate": 0.0, "low": 0.0, "high": 0.0},
    "table_row_unchanged": False,
    "kcal_per_100g": 0.0, "protein_g_per_100g": 0.0, "carb_g_per_100g": 0.0, "fat_g_per_100g": 0.0,
    "mass_g": 0.0, "kcal": 0.0,
    "sources_used": ["list of the table rows / sources you relied on, with their values"],
    "reasoning": "two or three sentences: why this density for THIS instance",
    "confidence": 0.0,
}


def keys_by_split() -> dict[str, list[str]]:
    d = DATA_ROOT / "results" / "food_matching"
    wt = Path(__file__).resolve().parents[2] / "results" / "food_matching"
    return {s: (wt / f"{s}_keys.txt").read_text().splitlines() for s in ("tune", "test")} if (wt / "tune_keys.txt").exists() else \
           {s: (d / f"{s}_keys.txt").read_text().splitlines() for s in ("tune", "test")}


def mask_areas(key: str) -> dict[int, int]:
    from PIL import Image
    out = {}
    for p in sorted((SCANS / key / "gt" / "masks").glob("*.png")):
        out[int(p.stem)] = int((np.asarray(Image.open(p)) == 1).sum())
    return out


def pick_frames(areas: dict[int, int]) -> list[int]:
    """largest-mask frame per quarter of the orbit + larger overhead; frames with an empty mask are skipped."""
    out = []
    for q in QUARTERS:
        c = [(areas.get(i, 0), -i) for i in q if areas.get(i, 0) > 0]
        if c:
            out.append(-max(c)[1])
    o = [(areas.get(i, 0), -i) for i in OVERHEAD if areas.get(i, 0) > 0]
    if o:
        out.append(-max(o)[1])
    return out


def item_id(key: str, salt: str) -> str:
    return "it_" + hashlib.sha256((salt + key).encode()).hexdigest()[:10]


def salt() -> str:
    f = WORK / "truth" / ".id_salt"
    f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        f.write_text(secrets.token_hex(16))
    return f.read_text().strip()


def cmd_frames(a):
    sel, lines = {}, []
    for ks in keys_by_split().values():
        for k in ks:
            fr = pick_frames(mask_areas(k))
            sel[k] = fr
            lines += [f"{k}/rgb/{i:06d}.jpg" for i in fr]
    (WORK / "frames.json").write_text(json.dumps(sel))
    (WORK / "rgb_list.txt").write_text("\n".join(lines) + "\n")
    print(len(sel), "items,", len(lines), "frames; fetch with:")
    print(f"cd {WORK} && {SSH} 'cd {CLUSTER_SCANS} && tar -cf - --files-from=-' < rgb_list.txt | tar -xf - -C scans")


def crop(key: str, frame: int) -> "Image":
    from PIL import Image
    img = Image.open(SCANS / key / "rgb" / f"{frame:06d}.jpg").convert("RGB")
    m = np.asarray(Image.open(SCANS / key / "gt" / "masks" / f"{frame:06d}.png")) == 1
    ys, xs = np.nonzero(m)
    fx, fy = img.width / m.shape[1], img.height / m.shape[0]
    mx, my = (xs.max() - xs.min() + 1) * MARGIN, (ys.max() - ys.min() + 1) * MARGIN
    box = (max(0, int((xs.min() - mx) * fx)), max(0, int((ys.min() - my) * fy)), min(img.width, int((xs.max() + 1 + mx) * fx)), min(img.height, int((ys.max() + 1 + my) * fy)))
    c = img.crop(box)
    s = MAXSIDE / max(c.size)
    return c.resize((max(1, round(c.width * s)), max(1, round(c.height * s)))) if s < 1 else c


def pipeline_geometry(it: dict) -> dict:
    """ONLY name-independent quantities of the stored pipeline run (cfg F): carved volume, envelope volume, footprint, height."""
    v, env, fp, hh = it["volume_carved_ml"], it["volume_envelope_ml"], it["footprint_cm2"], it["height_mm"]
    return {"volume_condition": "pipeline_estimate", "measured_volume_ml": round(v, 1), "envelope_volume_ml": round(env, 1),
            "footprint_cm2": round(fp, 1), "height_cm": round(hh / 10, 2), "footprint_equiv_diameter_cm": round(2 * (fp / np.pi) ** 0.5, 1),
            "fill_ratio": round(v / (fp * hh / 10), 3), "envelope_over_measured": round(env / v, 3)}


def gt_geometry(g: dict, pg: dict) -> dict:
    v = g["vol_gt"]
    out = dict(pg, volume_condition="ground_truth_volume", measured_volume_ml=round(v, 1))
    out["fill_ratio"] = round(v / (pg["footprint_cm2"] * pg["height_cm"]), 3)
    out["envelope_over_measured"] = round(pg["envelope_volume_ml"] / v, 3)
    out["bounding_extent_cm"] = [round(x, 1) for x in g["extent_cm"]]
    return out


def cmd_stage(a):
    D = RUN / "data"
    for rel in ("fndds/fndds_2019_2020_per100g.csv", "nutrition_local.csv", "density/bulk_density.csv", "density/bulk_density_fao.csv", "density/fndds_cup_density.csv",
                "density/ausnut_density.csv", "density/fao/fao_infoods_density_v2_values.csv"):      # sources.md is withheld: it names MF3D and its dev categories
        s = DATA_ROOT / "data" / rel
        (D / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(s, D / rel)
    shutil.copy(Path(__file__).resolve().parents[1] / "tools" / "food_ref.py", RUN / "food_ref.py")
    print("staged", D, "(no metafood3d sheet, no results, no sources.md)")


def cmd_build(a):
    from eval import food_matching as fm
    from eval.user_hints import e1
    e1.E2E = DATA_ROOT / "results" / "metafood3d" / "e2e"
    e1.NAMES_DIR = WORK / "naming_v2" / "names" / "orbit"
    items = {r["key"]: max(r["items"], key=lambda i: i.get("volume_envelope_ml") or 0)
             for r in json.loads((Path(__file__).resolve().parents[2] / "results/error_budget/mass/items_F.json").read_text())
             if r["set"] == "mf3d" and r["cfg"] == "F" and r["items"]}
    sel = json.loads((WORK / "frames.json").read_text())
    S = salt()
    report = {}
    for split, ks in keys_by_split().items():
        recs = {r["key"]: r for r in fm.records("all")}
        truth, ok, missing = {}, 0, []
        for k in ks:
            iid = item_id(k, S)
            frames = [f for f in sel[k] if (SCANS / k / "rgb" / f"{f:06d}.jpg").exists()]
            if len(frames) < 3:
                missing.append(k)
                if not a.no_images:
                    continue
                frames = []
            g = json.loads((DATA_ROOT / "results/metafood3d/e2e/gt" / k / "gt.json").read_text())
            pg = pipeline_geometry(items[k])
            d = WORK / "packets" / split / iid
            d.mkdir(parents=True, exist_ok=True)
            for n, f in enumerate(frames, 1):
                crop(k, f).save(d / f"view_{n}.jpg", "JPEG", quality=85)          # PIL writes no EXIF
            (d / "geometry.json").write_text(json.dumps(pg, indent=1))
            (d / "geometry_gtvol.json").write_text(json.dumps(gt_geometry(g, pg), indent=1))
            (d / "task.md").write_text(render_task("geometry.json", bool(frames), True))              # default = arm A1 at the pipeline volume; other arms: `materialize`
            r = recs[k]
            truth[iid] = dict(key=k, category=r["cat"], weight_g=r["w"], vol_gt_ml=r["V"], kcal=r["kcal"], fndds=r["fndds"], vlm_name=r["name_v"], oracle_name=r["name_o"],
                              carved_ml=r["carved"], fp_cm2=r["fp"], hh_mm=r["hh"], noise=bool(r["noise"]), n_views=len(frames), frames=frames)
            ok += 1
        (WORK / "truth").mkdir(parents=True, exist_ok=True)
        (WORK / "truth" / f"{split}.json").write_text(json.dumps(truth, indent=1))
        report[split] = dict(items=len(ks), packets_written=ok, with_images=ok - len(missing) if a.no_images else ok, missing_images=len(missing))
    print(json.dumps(report, indent=1))


ARMS = {"A1": dict(images=True, tools=True), "A2": dict(images=False, tools=True), "A3": dict(images=True, tools=False)}


def cmd_materialize(a):
    """runs/<arm>_<vol>/<split>/<item_id>/: copies of the packet files this arm may see + its task.md. A2 gets the stored VLM top-1 name instead of images."""
    arm = ARMS[a.arm]
    gf = "geometry.json" if a.volume == "pipeline" else "geometry_gtvol.json"
    n = 0
    for split in ("tune", "test"):
        if a.split not in ("all", split):
            continue
        truth = json.loads((WORK / "truth" / f"{split}.json").read_text())
        for iid, t in truth.items():
            src, dst = WORK / "packets" / split / iid, RUN / "runs" / f"{a.arm}_{a.volume}" / split / iid
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copy(src / gf, dst / gf)
            if arm["images"]:
                for v in sorted(src.glob("view_*.jpg")):
                    shutil.copy(v, dst / v.name)
            txt = render_task(gf, arm["images"], arm["tools"])
            if not arm["images"]:
                nm = t["vlm_name"] if t["vlm_name"].lower() not in {"food", "foods", "fruit", "vegetable", "meat", "snack", "produce", "dish", "meal"} else "unknown"
                txt = txt.replace("## Geometry", f"## Name\nA small vision model looked at the item and said: \"{nm}\" (it is wrong about one time in three; judge it yourself).\n\n## Geometry", 1)
            (dst / "task.md").write_text(txt)
            n += 1
    print(a.arm, a.volume, n, "run dirs under", RUN / "runs" / f"{a.arm}_{a.volume}")


PILOT_QUOTA = {"single": 2, "puree": 2, "pieces": 3, "pile": 2, "solid": 2, "liquid": 1}      # 12 items; kind = the stored pipeline kind (oracle-name run), used only to stratify


def cmd_pilot(a):
    """12 TUNE items stratified over the pipeline kinds, deterministic (sorted by sha256 of the item id); written to /tmp/densagent_private/pilot_tune.json (outside the packets)."""
    truth = json.loads((WORK / "truth" / "tune.json").read_text())
    kind = {r["key"]: max(r["items"], key=lambda i: i.get("volume_envelope_ml") or 0)["kind"]
            for r in json.loads((Path(__file__).resolve().parents[2] / "results/error_budget/mass/items_F.json").read_text()) if r["set"] == "mf3d" and r["cfg"] == "F" and r["items"]}
    by = {}
    for iid, t in sorted(truth.items(), key=lambda x: hashlib.sha256(x[0].encode()).hexdigest()):
        by.setdefault(kind[t["key"]], []).append(iid)
    pick, left = [], 0
    for k, q in PILOT_QUOTA.items():
        got = by.get(k, [])[:q]
        pick += [(i, k) for i in got]
        left += q - len(got)
    used = {i for i, _ in pick}
    rest = [(i, kind[truth[i]["key"]]) for kind_items in by.values() for i in kind_items if i not in used]
    pick += sorted(rest, key=lambda x: hashlib.sha256(x[0].encode()).hexdigest())[:left]
    (WORK / "pilot_tune.json").write_text(json.dumps([dict(item_id=i, kind=k) for i, k in pick], indent=1))
    print(json.dumps(pick))


TOOLS_ON = """- Reference tables, searched with the CLI (run from any directory):
  - `python3 /tmp/densagent_run/food_ref.py --data /tmp/densagent_run/data search-nutrition "<query>" [-k 15]`
  - `python3 /tmp/densagent_run/food_ref.py --data /tmp/densagent_run/data nutrition <food_code>`
  - `python3 /tmp/densagent_run/food_ref.py --data /tmp/densagent_run/data search-density "<query>" [-k 15]`
  - `python3 /tmp/densagent_run/food_ref.py --data /tmp/densagent_run/data density-stats "<query>"`
  - `python3 /tmp/densagent_run/food_ref.py --data /tmp/densagent_run/data kinds`
"""
TOOLS_OFF = "- No reference tables and no shell in this condition: answer from your own knowledge and reply with the JSON object as your final message.\n"


def render_task(geometry_file: str, images: bool, tools: bool) -> str:
    return TASK_TEMPLATE.format(tools_block=(TOOLS_ON if tools else TOOLS_OFF).rstrip("\n"), tools_note="",
        geometry_images_note="" if images else " (NOT provided in this condition: you have no images)", geometry_file=geometry_file,
        answer_schema=json.dumps(ANSWER_SCHEMA, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["frames", "stage-data", "build", "materialize", "pilot"])
    ap.add_argument("--no-images", action="store_true", help="build geometry / truth / task.md without views (rgb frames not fetched); rerun after the fetch")
    ap.add_argument("--arm", choices=list(ARMS), default="A1")
    ap.add_argument("--volume", choices=["pipeline", "gt"], default="gt")
    ap.add_argument("--split", choices=["tune", "test", "all"], default="tune")
    a = ap.parse_args()
    {"frames": cmd_frames, "stage-data": cmd_stage, "build": cmd_build, "materialize": cmd_materialize, "pilot": cmd_pilot}[a.cmd](a)
