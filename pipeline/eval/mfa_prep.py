"""MF3D arms preparation (track MAIN/mf3d-arms; DEVELOPMENT assets, NOT a test result): the scene lists, the scorer metadata and the dry checks of the reference arms (docs/MF3D_SINGLE.md 0.8) on the
DEV scenes of the EASY single-food set, for the UNCHANGED frozen runner / scorer.  Nothing here runs a method; it lists, counts, hashes and compares small files, and reads gt.json and the frame directories of
DEV scenes only.

    python -m eval.mfa_prep lists  --all-t0 L0 --all-t2 L2 --split SPLIT --scan-root R --out LISTDIR [--sset easy]        LISTDIR/T0.txt, T2.txt (lines  <set><TAB><scan dir>), LISTDIR/../dev_sids.txt is written by `all`
    python -m eval.mfa_prep meta   --split SPLIT --objects OBJ --out META.json                                         META.json for `frozen_score --meta` (the sealing kit's own builder, imported)
    python -m eval.mfa_prep check  --split SPLIT --objects OBJ --lists LISTDIR --meta META.json --scan-root R [--state-dir D] [--expect-scenes 51 --expect-categories 22] [--out CHECK.json]
    python -m eval.mfa_prep all    --split SPLIT --objects OBJ --all-t0 L0 --all-t2 L2 --scan-root R [--state-dir D] --out-dir V     lists + dev_sids.txt + META.json + lists_check.json in V
    python -m eval.mfa_prep sealed --seal SEAL.json --out sealed_files.json                                           {"files": SEAL.json["files"]} for `python -m eval.frozen_config verify`

The split is `results/voldial/easy_split_v2.tsv` (category-level: columns category, object, scene_id, split).  Only its DEV rows are ever turned into a list entry, a META entry or a path: a line of
`lists/all` whose scene is not a DEV scene is skipped the moment it is read (nothing about it is stored, returned or printed except a count), and `check` fails when a scene or a category of the TEST split is in
a list or in META, when an id lies in the sealed blocks s996000-s997999, or when a DEV scene lacks one of its captures.  The cluster's own `lists/dev` and `lists/test` follow a VOID object-level split and are not read.
`valdev_prep.check` / `make_lists` and `frozen_seal.build_meta` / `read_two_col` / `check_scan` are imported unchanged (no validation-id regex, no `set == val` test).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

from eval import frozen_score as FS
from eval import frozen_seal as FSEAL
from eval import valdev_prep as VP

EASY_ID = re.compile(r"^s998\d{3}$")                 # the EASY single-food block s998000-s998078 (docs/MF3D_SINGLE.md 0.6)
SEALED_BLOCK = (996000, 997999)                      # CONFIRM-2: sealed, never touched
SSET = "easy"                                        # ONE constant set name in column 1 of the chain's lists (a directory name of runs/<arm>/<set>/)
RECIPE = "v2:rot,traj"                               # generator recipe v2 flags `rot` + `traj` of every capture of this set (docs/MF3D_SINGLE.md 0.7)
RECIPE_FLAGS = ["rot", "traj"]
SPLIT_COLS = ("category", "object", "scene_id", "split")
USED_COLS = ("in_dev21", "in_val95", "in_train150_plan", "in_sealed285")     # "development-exposed": the mesh was an item of at least one of the four earlier scene sets (docs 0.6; the Nov. run is not one of them)
EXPECT_SCENES, EXPECT_CATEGORIES = 51, 22            # DEV: 51 scenes in 22 categories (docs/MF3D_SINGLE.md 2.6)


def sid_number(sid: str) -> int:
    return int(sid[1:])


def read_split(path) -> list[dict]:
    """Rows of the category-level split file; refuses a bad header or split value, an id outside the EASY block or inside the sealed blocks, a duplicate scene or object, and a category on both sides."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    if not rows or tuple(rows[0].keys()) != SPLIT_COLS:
        raise SystemExit(f"REFUSED: {path}: columns must be {SPLIT_COLS}")
    for r in rows:
        if r["split"] not in ("DEV", "TEST"):
            raise SystemExit(f"REFUSED: {path}: split must be DEV or TEST, got {r['split']!r}")
        if not EASY_ID.match(r["scene_id"]) or SEALED_BLOCK[0] <= sid_number(r["scene_id"]) <= SEALED_BLOCK[1]:
            raise SystemExit(f"REFUSED: {r['scene_id']!r} is not a scene of the EASY block s998xxx")
    for col in ("scene_id", "object"):
        vals = [r[col] for r in rows]
        if len(vals) != len(set(vals)):
            raise SystemExit(f"REFUSED: {path}: duplicate {col}")
    both = {r["category"] for r in rows if r["split"] == "DEV"} & {r["category"] for r in rows if r["split"] == "TEST"}
    if both:
        raise SystemExit(f"REFUSED: {path}: a category is on both sides of the split (the split is by whole category): {sorted(both)}")
    return rows


def dev_rows(rows: list[dict]) -> list[dict]:
    return sorted((r for r in rows if r["split"] == "DEV"), key=lambda r: r["scene_id"])


def read_objects(path) -> dict[str, dict]:
    """results/mf3d/easy_objects.tsv by scene id (column sid).  Its own `split` column is the VOID object-level split and is never used."""
    with open(path, newline="") as f:
        return {r["sid"]: r for r in csv.DictReader(f, delimiter="\t")}


# ------------------------------------------------------------------------------------------------------------------------------ lists
def read_all_list(path, keep: set[str]) -> tuple[dict[str, str], int]:
    """{scene: scan dir} of a `lists/all` file (lines `<sid><TAB><dir>`) for the scenes in `keep` only; every other line is skipped at once and only COUNTED (a scene outside `keep` is never stored or returned)."""
    out: dict[str, str] = {}
    n_skipped = 0
    for ln in Path(path).read_text().splitlines():
        if not ln.strip():
            continue
        sid, d = (x.strip() for x in ln.split("\t")[:2])
        if sid not in keep:
            n_skipped += 1
            continue
        if Path(d).name != sid:
            raise ValueError(f"{path}: the scan dir {d!r} of {sid} does not end in its id")
        if sid in out:
            raise ValueError(f"{path}: duplicate scene {sid}")
        out[sid] = d
    return out, n_skipped


def make_lists(all_t0, all_t2, rows: list[dict], scan_root, out, sset: str = SSET) -> dict:
    """LISTDIR/T0.txt (stock captures, $R/gen/scans/<sid>) and T2.txt (low-ring captures, $R/T2/scans/<sid>) of the DEV scenes, sorted by scene id, ONE set name; the scan dirs of `lists/all` must equal that layout."""
    scan_root = Path(scan_root)
    ids = [r["scene_id"] for r in dev_rows(rows)]
    keep = set(ids)
    stock_root, t2_root = scan_root / "gen" / "scans", scan_root / "T2" / "scans"
    res = {}
    for tag, src, root in (("T0", all_t0, stock_root), ("T2", all_t2, t2_root)):
        got, n_skipped = read_all_list(src, keep)
        missing = sorted(keep - set(got))
        if missing:
            raise SystemExit(f"REFUSED: {src} lacks DEV scenes {missing[:6]} ({len(missing)}): stale list? (lists/FINAL_OK, rebuilt 2026-12-05 08:03 EST, holds all 79 scenes)")
        wrong = [s for s in ids if got[s] != str(root / s)]
        if wrong:
            raise SystemExit(f"REFUSED: {src}: the scan dir of {wrong[:3]} is not {root}/<sid>")
        res[tag] = {"n_lines_other_scenes_skipped": n_skipped}
    h = VP.make_lists(ids, stock_root, t2_root, out, sset)
    res.update(n=h["n"], T0_sha256=h["T0"], T2_sha256=h["T2"])
    return res


# ------------------------------------------------------------------------------------------------------------------------------ META
def item_meta(obj: dict) -> dict:
    """One item's metadata flags from a row of easy_objects.tsv: open-licence objects (source != metafood3d) have no sheet weight and no kcal: `mass_suspect` True so that they drop out of the mass and
    calorie populations; a MetaFood3D object takes the pool flag (0 / 1; a blank is an error); `mesh_in_old_pool` = used as an item in one of the four earlier scene sets (USED_COLS)."""
    open_lic = obj["source"] != "metafood3d"
    if open_lic:
        ms = True
    elif obj["mass_suspect"] in ("0", "1"):
        ms = obj["mass_suspect"] == "1"
    else:
        raise SystemExit(f"REFUSED: {obj['sid']}: mass_suspect is {obj['mass_suspect']!r} for a MetaFood3D object")
    return {"mass_suspect": ms, "mesh_in_old_pool": (not open_lic) and any(obj.get(c) == "1" for c in USED_COLS), "open_licence": open_lic}


def build_summary(rows: list[dict], objects: dict[str, dict]) -> dict:
    """The capture-summary dict that `frozen_seal.build_meta` reads, for the DEV scenes: one item (id 1) per scene, family = category (single food), recipe v2:rot,traj, no family status."""
    scenes = {}
    for r in dev_rows(rows):
        sid = r["scene_id"]
        o = objects.get(sid)
        if o is None or o["object"] != r["object"] or o["category"] != r["category"]:
            raise SystemExit(f"REFUSED: {sid}: easy_objects.tsv and the split file disagree on the object / category")
        im = item_meta(o)
        scenes[sid] = {"recipe": RECIPE, "family_status": None, "any_mass_suspect": im["mass_suspect"], "any_mesh_in_old_pool": im["mesh_in_old_pool"], "identity_exact": None,
                       "items": [{"id": 1, "mesh": r["object"], "category": r["category"], "family": r["category"], "family_fresh": None, "mesh_in_old_pool": im["mesh_in_old_pool"],
                                  "mass_suspect": im["mass_suspect"], "volume_source": o["volume_source"]}]}
    return {"set": "easy_dev", "scenes": scenes}


def make_meta(rows: list[dict], objects: dict[str, dict]) -> dict:
    """META.json of the DEV scenes by the sealing kit's own builder; the scene-level `volume_source` is then set to the item's own (the builder maps `mesh_filled` to `mesh_weld`: one item per scene)."""
    summary = build_summary(rows, objects)
    ids = sorted(summary["scenes"])
    meta = FSEAL.build_meta(ids, summary)
    for s in ids:
        meta["scenes"][s]["volume_source"] = summary["scenes"][s]["items"][0]["volume_source"]
    return meta


# ------------------------------------------------------------------------------------------------------------------------------ the dry checks
def _read_json(p: Path):
    return json.loads(p.read_text())


def check(rows: list[dict], objects: dict[str, dict], lists_dir, meta: dict, scan_root, state_dir=None, expect_scenes: int | None = EXPECT_SCENES, expect_categories: int | None = EXPECT_CATEGORIES) -> dict:
    """The dry checks written to lists_check.json / check.json; `ok` is true only when every problem list is empty.  Counts: scenes, categories, scored GT items, scenes with both captures, done markers."""
    lists_dir, scan_root = Path(lists_dir), Path(scan_root)
    dev = dev_rows(rows)
    ids = [r["scene_id"] for r in dev]
    by_id = {r["scene_id"]: r for r in dev}
    test_ids = {r["scene_id"] for r in rows if r["split"] == "TEST"}
    test_cats = {r["category"] for r in rows if r["split"] == "TEST"}
    cats: dict[str, int] = {}
    for r in dev:
        cats[r["category"]] = cats.get(r["category"], 0) + 1
    problems: list[str] = []
    out: dict = {"n_scenes": len(ids), "n_categories": len(cats), "scenes_per_category": dict(sorted(cats.items())), "n_test_scenes_excluded": len(test_ids), "n_test_categories_excluded": len(test_cats)}
    if expect_scenes is not None and len(ids) != expect_scenes:
        problems.append(f"{len(ids)} DEV scenes, expected {expect_scenes}")
    if expect_categories is not None and len(cats) != expect_categories:
        problems.append(f"{len(cats)} DEV categories, expected {expect_categories}")
    # lists: exactly the DEV scenes, the same order in both, one set name, the layout of the capture roots, nothing of a TEST category or of the sealed blocks
    t0, t2 = FSEAL.read_two_col(lists_dir / "T0.txt"), FSEAL.read_two_col(lists_dir / "T2.txt")
    if set(t0) != set(ids) or set(t2) != set(ids):
        problems.append(f"the lists differ from the DEV scenes: T0 only {sorted(set(t0) - set(ids))[:3]}, DEV only {sorted(set(ids) - set(t0))[:3]}, T2 only {sorted(set(t2) - set(ids))[:3]}")
    if list(t0) != list(t2):
        problems.append("T0.txt and T2.txt do not list the scenes in the same order")
    names = {v[0] for v in list(t0.values()) + list(t2.values())}
    if len(names) != 1:
        problems.append(f"the lists must carry ONE set name, found {sorted(names)}")
    out["set_name"] = sorted(names)[0] if len(names) == 1 else sorted(names)
    in_test = sorted((set(t0) | set(t2)) & test_ids)
    in_test_cat = sorted({by_id[s]["category"] for s in (set(t0) | set(t2)) if s in by_id} & test_cats)
    in_sealed = sorted(s for s in (set(t0) | set(t2)) if re.match(r"^s\d{6}$", s) and SEALED_BLOCK[0] <= sid_number(s) <= SEALED_BLOCK[1])
    out.update(test_scenes_in_lists=in_test, test_categories_in_lists=in_test_cat, sealed_block_scenes_in_lists=in_sealed)
    if in_test or in_test_cat or in_sealed:
        problems.append("a scene of a TEST category or of the sealed blocks is in a list")
    bad_layout = [s for s in ids if s in t0 and s in t2 and (t0[s][1] != str(scan_root / "gen" / "scans" / s) or t2[s][1] != str(scan_root / "T2" / "scans" / s))]
    if bad_layout:
        problems.append(f"scan dirs off the layout {scan_root}/(gen|T2)/scans/<sid>: {bad_layout[:3]}")
    # both captures present (24 / 32 frames, per-frame GT masks, instances.json, points.npz), truth identical, a META entry for every scored GT item (valdev_prep.check, imported)
    vp = VP.check(ids, lists_dir, meta)
    out.update(n_scored_gt_items=vp["n_scored_gt_items"], scenes_with_problems=vp["scenes_with_problems"], top_level=vp["top_level"], n_scenes_both_captures=len(ids) - len(vp["scenes_with_problems"]))
    if not vp["ok"]:
        problems.append(f"valdev_prep.check: {len(vp['scenes_with_problems'])} scene(s) with problems, top level {vp['top_level']}")
    # one item per scene whose asset is the split's object; the metadata agrees with it; open-licence objects are mass_suspect
    bad_gt, bad_meta, true_names = [], [], {}
    for s in ids:
        d0 = Path(t0[s][1]) if s in t0 else None
        if d0 is None or not (d0 / "gt.json").is_file():
            bad_gt.append(f"{s}: no gt.json")
            continue
        items = FS.load_gt(d0)["items"]
        if len(items) != 1 or str(items[0].get("asset_id")) != by_id[s]["object"]:
            bad_gt.append(f"{s}: gt.json items {[(i.get('id'), i.get('asset_id')) for i in items][:3]} != the one object {by_id[s]['object']}")
            continue
        gid = int(items[0]["id"])
        true_names.setdefault(by_id[s]["category"], set()).add(str(items[0].get("name")))
        mi = (meta.get("items") or {}).get(f"{s}:{gid}") or {}
        if mi.get("mesh") != by_id[s]["object"] or mi.get("category") != by_id[s]["category"]:
            bad_meta.append(f"{s}: META item {mi.get('mesh')!r} / {mi.get('category')!r}")
        if objects.get(s, {}).get("source") not in (None, "metafood3d") and mi.get("mass_suspect") is not True:
            bad_meta.append(f"{s}: an open-licence object must be mass_suspect")
    extra = sorted(set(meta.get("scenes", {})) - set(ids)) + sorted(k for k in (meta.get("items") or {}) if k.split(":")[0] not in set(ids))
    if extra:
        bad_meta.append(f"META holds scenes outside the DEV set: {len(extra)}")
    if (meta.get("scenes") and sorted(meta["scenes"]) != ids):
        bad_meta.append("META scenes != DEV scenes")
    out.update(gt_problems=bad_gt, meta_problems=bad_meta, true_names_by_category={k: sorted(v) for k, v in sorted(true_names.items())},
               n_open_licence_items=sum(1 for s in ids if objects.get(s, {}).get("source") not in (None, "metafood3d")),
               n_mass_suspect_items=sum(1 for k, v in (meta.get("items") or {}).items() if v.get("mass_suspect")),
               n_scenes_any_mass_suspect=sum(1 for v in (meta.get("scenes") or {}).values() if v.get("any_mass_suspect")))
    problems += bad_gt + bad_meta
    # the done markers of the capture chain (all three captures, QA and variants verified) and the recipe flags
    if state_dir is not None:
        sd = Path(state_dir)
        miss, flags_bad, stage_bad = [], [], []
        for s in ids:
            f = sd / f"{s}.json"
            if not f.is_file():
                miss.append(s)
                continue
            m = _read_json(f)
            if any(m.get("recipe_flags", {}).get(c) != RECIPE_FLAGS for c in ("stock", "T2", "T6")):
                flags_bad.append(s)
            if not all(v.get("ok") is True for v in (m.get("stages") or {}).values()) or not m.get("stages"):
                stage_bad.append(s)
        out.update(done_markers_missing=miss, recipe_flags_not_rot_traj=flags_bad, stages_not_ok=stage_bad, n_done_markers=len(ids) - len(miss))
        if miss or flags_bad or stage_bad:
            problems.append(f"done markers: missing {miss[:3]}, flags off {flags_bad[:3]}, stages not ok {stage_bad[:3]}")
    out.update(problems=problems, ok=not problems)
    return out


def sealed_files(seal_path, out) -> int:
    """{"files": SEAL.json["files"]} for `python -m eval.frozen_config verify` (the sealed hashes, copied unchanged)."""
    files = _read_json(Path(seal_path))["files"]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps({"files": files}, indent=1))
    return len(files)


def _write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["lists", "meta", "check", "all", "sealed"])
    ap.add_argument("--split", type=Path)
    ap.add_argument("--objects", type=Path)
    ap.add_argument("--all-t0", type=Path)
    ap.add_argument("--all-t2", type=Path)
    ap.add_argument("--scan-root", type=Path)
    ap.add_argument("--lists", type=Path)
    ap.add_argument("--meta", type=Path)
    ap.add_argument("--state-dir", type=Path, default=None)
    ap.add_argument("--sset", default=SSET)
    ap.add_argument("--expect-scenes", type=int, default=EXPECT_SCENES)
    ap.add_argument("--expect-categories", type=int, default=EXPECT_CATEGORIES)
    ap.add_argument("--seal", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--out-dir", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "sealed":
        print(f"sealed_files.json: {sealed_files(a.seal, a.out)} files -> {a.out}")
        return
    rows = read_split(a.split)
    objects = read_objects(a.objects) if a.objects else {}
    if a.cmd == "lists":
        print(json.dumps(make_lists(a.all_t0, a.all_t2, rows, a.scan_root, a.out, a.sset)))
    elif a.cmd == "meta":
        meta = make_meta(rows, objects)
        _write_json(a.out, meta)
        print(f"META.json: {len(meta['scenes'])} scenes, {len(meta['items'])} items -> {a.out}")
    else:
        if a.cmd == "all":
            V = a.out_dir
            h = make_lists(a.all_t0, a.all_t2, rows, a.scan_root, V / "lists", a.sset)
            (V / "dev_sids.txt").write_text("".join(f"{r['scene_id']}\n" for r in dev_rows(rows)))
            meta = make_meta(rows, objects)
            _write_json(V / "meta" / "META.json", meta)
            lists_dir, meta_p, out_p = V / "lists", V / "meta" / "META.json", V / "lists_check.json"
            print(f"lists: {json.dumps(h)}\nMETA.json: {len(meta['scenes'])} scenes, {len(meta['items'])} items", flush=True)
        else:
            lists_dir, meta_p, out_p = a.lists, a.meta, a.out
            meta = _read_json(meta_p)
        res = check(rows, objects, lists_dir, meta, a.scan_root, a.state_dir, a.expect_scenes, a.expect_categories)
        res["inputs_sha256"] = {"split": FSEAL.sha256_file(a.split), "objects": FSEAL.sha256_file(a.objects), "T0": FSEAL.sha256_file(Path(lists_dir) / "T0.txt"),
                                "T2": FSEAL.sha256_file(Path(lists_dir) / "T2.txt"), "META": FSEAL.sha256_file(Path(meta_p))}
        if out_p:
            _write_json(Path(out_p), res)
        print(f"mfa check: {res['n_scenes']} scenes in {res['n_categories']} categories, {res['n_scored_gt_items']} scored GT items, both captures {res['n_scenes_both_captures']}, "
              f"TEST scenes in lists {len(res['test_scenes_in_lists'])}, {'OK' if res['ok'] else 'PROBLEMS'}", flush=True)
        for p in res["problems"][:12]:
            print("  PROBLEM:", p)
        sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
