"""voldial_scans_table: the scans table of eval.voldial_cells from scan lists and a metadata table (docs/VOL_DIAL.md 0.2).  Pure python.

    python -m tools.voldial_scans_table --lists T0:ip=FILE,T0:v3b=FILE,T2:ip=FILE,... --meta META.(tsv|csv|json) --out SCANS.tsv [--scene-col scene] [--default-split DEV]

--lists   comma-separated CAPTURE:SENSOR=FILE; FILE lines are the repository's list format  `<set><TAB><scan dir>`  (or just a scan directory); the scene is the directory name.
--meta    one row per SCENE (or per scene of the lists): columns (aliases accepted) scene, object (object / asset / asset_id / mesh), category (category / family / food), split (split / role).
          Values of split are normalised: dev / development / DEV -> DEV; test / TEST -> TEST; val / validation -> VAL; real -> REAL.  A json file may be a list of such rows or {scene: {fields}}.
          A scene of a list without a metadata row, a missing field, an unknown split value, or an object that appears in both DEV and TEST is an ERROR (nothing is guessed).
Output: tab separated with the header scene, scan_dir, capture, sensor, split, category, object (the input of `eval.voldial_cells build`).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ALIASES = {"scene": ("scene", "scene_id", "scan", "id"), "object": ("object", "asset", "asset_id", "mesh", "object_id"), "category": ("category", "family", "food", "label"), "split": ("split", "role", "set_split")}
SPLITS = {"dev": "DEV", "development": "DEV", "test": "TEST", "val": "VAL", "validation": "VAL", "real": "REAL"}


def _pick(row: dict, key: str) -> str | None:
    for a in ALIASES[key]:
        if a in row and str(row[a]).strip() != "":
            return str(row[a]).strip()
    return None


def read_meta(path, scene_col: str | None = None) -> dict[str, dict]:
    path = Path(path)
    if path.suffix == ".json":
        j = json.loads(path.read_text())
        rows = [{"scene": k, **v} for k, v in j.items()] if isinstance(j, dict) else list(j)
    else:
        with open(path, newline="") as fh:
            rows = list(csv.DictReader(fh, delimiter="\t" if path.suffix in (".tsv", ".txt") else ","))
    out: dict[str, dict] = {}
    for r in rows:
        r = {str(k).strip(): v for k, v in r.items()}
        if scene_col:
            r["scene"] = r.get(scene_col)
        scene = _pick(r, "scene")
        if not scene:
            raise ValueError(f"{path}: a metadata row has no scene: {r}")
        fields = {k: _pick(r, k) for k in ("object", "category", "split")}
        out[scene] = fields
    return out


def read_list(path) -> list[str]:
    dirs = []
    for ln in Path(path).read_text().splitlines():
        if ln.strip() and not ln.startswith("#"):
            dirs.append(ln.split("\t")[-1].strip())
    return dirs


def build(lists: dict[tuple[str, str], list[str]], meta: dict[str, dict], default_split: str | None = None) -> list[dict]:
    rows = []
    for (cap, sen), dirs in lists.items():
        for d in dirs:
            scene = Path(d).name
            m = meta.get(scene)
            if m is None:
                raise ValueError(f"scene {scene} ({cap} {sen}) has no metadata row")
            miss = [k for k in ("object", "category") if not m.get(k)]
            if miss:
                raise ValueError(f"scene {scene}: metadata lacks {miss}")
            sp = m.get("split") or default_split
            if sp is None:
                raise ValueError(f"scene {scene}: no split in the metadata and no --default-split")
            norm = SPLITS.get(str(sp).strip().lower())
            if norm is None:
                raise ValueError(f"scene {scene}: unknown split value {sp!r}")
            rows.append({"scene": scene, "scan_dir": d, "capture": cap, "sensor": sen, "split": norm, "category": m["category"], "object": m["object"]})
    by_obj: dict = {}
    for r in rows:
        by_obj.setdefault(r["object"], set()).add(r["split"])
    both = sorted(o for o, s in by_obj.items() if {"DEV", "TEST"} <= s)
    if both:
        raise ValueError(f"objects in both DEV and TEST: {both[:5]} (the split is of objects)")
    return rows


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lists", required=True)
    ap.add_argument("--meta", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scene-col", default=None)
    ap.add_argument("--default-split", default=None)
    a = ap.parse_args(argv)
    lists = {}
    for item in a.lists.split(","):
        key, path = item.split("=", 1)
        cap, sen = key.split(":")
        lists[(cap.strip(), sen.strip())] = read_list(path.strip())
    rows = build(lists, read_meta(a.meta, a.scene_col), a.default_split)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["scene", "scan_dir", "capture", "sensor", "split", "category", "object"], delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    c = {}
    for r in rows:
        c[r["split"]] = c.get(r["split"], 0) + 1
    print(json.dumps({"scans": len(rows), "by_split": c, "scenes": len({r["scene"] for r in rows}), "objects": len({r["object"] for r in rows}), "categories": len({r["category"] for r in rows})}))


if __name__ == "__main__":
    main()
