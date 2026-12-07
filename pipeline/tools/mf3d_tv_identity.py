"""mf3d_tv_identity: identity check of the single-food replay rows (`results/mf3d/tv/tv_rows_<tag>.csv`, made by eval.plates_threevol on the 51 development scenes of the pipeline benchmark of docs/MF3D_SINGLE.md) against the
volumes that benchmark PUBLISHED, and the counts of the replay's own flags.

    python3 pipeline/tools/mf3d_tv_identity.py --rows ROWS.csv [--rows ROWS2.csv ...] --scorer results/mf3d/arms/rows_items.csv --par results/mf3d/arms/dev_items_for_par.csv \
        --dev results/mf3d/arms/dev_sids.txt --out results/mf3d/tv/identity.json [--items-dir results/mf3d/tv]

What is compared, per root (one arm on one capture):
  1. the scorer's rows of the benchmark (`rows_items.csv`: arm, scene, found, row_item = the chain's item id, V_hat = the chain's volume): for every scored item of the replayed scenes, `v_stock` of the replay row with the same
     (scene, chain item id) equals V_hat to 1e-6 relative (the check the brief asks for);
  2. the benchmark's per-item table (`dev_items_for_par.csv`: arm, scene, pred_item, pred_volume_ml, volume_envelope_ml, footprint_cm2, height_mm, pred_name, gate_used), which also holds the benchmark's extra items (kept chain
     items that match no true item): the same join, all kept items; `v_stock`, `v_env`, `footprint_cm2`, `height_mm` to 1e-6 relative, the name and the gate path must be equal; the item sets must be equal (no item only on one side);
  3. the scenes of the rows are among the 51 development scenes of `--dev` (none outside), without a repeated item; with `--full` they must also cover all of them (the smoke covers two);
  4. the replay's own flags (row_status, identity_pass, audit_ok, inputs_ok, identity_conflict, geom_equal) are counted, and the rows of amendment A1 of docs/FULL_PLATES_CHAIN.md (the plane volume is empty because the item's
     envelope is not above 0) are listed with the A1 rule: such a row passes when `v_stock` equals `v_env` (plane path) or `v_carve` (carve path) to 1e-6 relative.  A FAILING row is a row whose identity flag is false and that is
     not an A1 row that passes by that rule, or whose `v_stock` differs from a published volume.

Only ids, the chain's volumes, envelope, footprint, height, name and gate path are used from the benchmark's files; no truth column is read and nothing is scored: this computes no arm and no error against the truth.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

REL = 1e-6                    # relative tolerance of every volume comparison
ABS = 1e-9                    # absolute floor (two values this close are equal)
GATE_NAME = {"carve": "carve", "plane": "plane_closing"}      # the replay's names of the gate path -> the benchmark's


def num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def close(a, b) -> bool:
    a, b = num(a), num(b)
    return a is not None and b is not None and abs(a - b) <= max(REL * max(abs(a), abs(b)), ABS)


def rel_diff(a, b):
    a, b = num(a), num(b)
    if a is None or b is None:
        return None
    return 0.0 if a == b else abs(a - b) / max(abs(a), abs(b))


def item_id(x):
    v = num(x)
    return int(v) if v is not None and v == int(v) else None


def truthy(x) -> bool:
    return str(x).strip().lower() in ("true", "1", "1.0")


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def read_ids(path) -> list[str]:
    return [ln.strip() for ln in Path(path).read_text().splitlines() if ln.strip() and not ln.startswith("#")]


def unique(rows, col):
    vals = sorted({r[col] for r in rows})
    return vals[0] if len(vals) == 1 else vals


def check_root(rows: list[dict], scorer: list[dict], par: list[dict], dev: list[str], full: bool = False) -> tuple[dict, list[dict]]:
    """The identity block of one root and the per-item comparison rows."""
    arm, cap, variant, tag = (unique(rows, c) for c in ("arm", "capture", "variant", "root_tag"))
    scenes = sorted({r["scene"] for r in rows})
    out: dict = {"root_tag": tag, "arm": arm, "capture": cap, "variant": variant, "rows": len(rows), "scenes_in_rows": len(scenes)}
    out["scenes_outside_dev"] = [s for s in scenes if s not in dev]
    out["dev_scenes_without_rows"] = len([s for s in dev if s not in scenes])
    out["must_cover_all_dev_scenes"] = bool(full)
    keys = [(r["scene"], item_id(r["chain_item_id"])) for r in rows]
    out["repeated_items"] = sorted({f"{s}:{i}" for s, i in keys if keys.count((s, i)) > 1})
    out["rows_without_integer_item_id"] = sum(1 for _, i in keys if i is None)
    by_key = {(r["scene"], item_id(r["chain_item_id"])): r for r in rows}
    in_scenes = set(scenes)

    # 1. the scorer's rows of the benchmark: scored items of the replayed scenes
    sc = [r for r in scorer if r["arm"] == arm and r["scene"] in in_scenes and truthy(r["found"])]
    sc_cmp = []
    for r in sc:
        k = (r["scene"], item_id(r["row_item"]))
        row = by_key.get(k)
        sc_cmp.append((k, row, r["V_hat"]))
    miss = [f"{k[0]}:{k[1]}" for k, row, _ in sc_cmp if row is None]
    ident = [k for k, row, v in sc_cmp if row is not None and close(row["v_stock"], v)]
    diffs = [rel_diff(row["v_stock"], v) for k, row, v in sc_cmp if row is not None]
    out["scorer"] = {"scored_items": len(sc), "found_in_replay_rows": len(sc) - len(miss), "missing_in_replay_rows": miss, "v_stock_equal_to_V_hat": len(ident),
                     "max_rel_diff": max([d for d in diffs if d is not None], default=None)}

    # 2. the benchmark's per-item table (all kept items, extras included)
    pp = [r for r in par if r["arm"] == arm and r["scene"] in in_scenes]
    par_key = {(r["scene"], item_id(r["pred_item"])): r for r in pp}
    only_rows = sorted(f"{k[0]}:{k[1]}" for k in by_key if k not in par_key)
    only_par = sorted(f"{k[0]}:{k[1]}" for k in par_key if k not in by_key)
    items = []
    for k in sorted(set(by_key) & set(par_key), key=lambda t: (t[0], t[1] if t[1] is not None else -1)):
        r, p = by_key[k], par_key[k]
        it = {"scene": k[0], "chain_item_id": k[1], "role": p.get("role", ""), "v_stock": num(r["v_stock"]), "published_v_hat_scorer": None, "published_pred_volume_ml": num(p["pred_volume_ml"]),
              "rel_diff_v_stock": rel_diff(r["v_stock"], p["pred_volume_ml"]), "v_stock_ok": close(r["v_stock"], p["pred_volume_ml"]),
              "v_env": num(r["v_env"]), "published_envelope_ml": num(p["volume_envelope_ml"]), "env_ok": close(r["v_env"], p["volume_envelope_ml"]),
              "footprint_cm2": num(r["footprint_cm2"]), "published_footprint_cm2": num(p["footprint_cm2"]), "footprint_ok": close(r["footprint_cm2"], p["footprint_cm2"]),
              "height_mm": num(r["height_mm"]), "published_height_mm": num(p["height_mm"]), "height_ok": close(r["height_mm"], p["height_mm"]),
              "item_name": r["item_name"], "published_name": p["pred_name"], "name_ok": r["item_name"] == p["pred_name"],
              "gate_path": r["gate_path"], "published_gate": p["gate_used"], "gate_ok": GATE_NAME.get(r["gate_path"]) == p["gate_used"]}
        for kk, row, v in sc_cmp:
            if kk == k:
                it["published_v_hat_scorer"] = num(v)
        it["scorer_ok"] = None if it["published_v_hat_scorer"] is None else close(r["v_stock"], it["published_v_hat_scorer"])
        items.append(it)
    both = len(items)
    out["per_item_table"] = {"published_items_of_the_replayed_scenes": len(pp), "items_only_in_replay_rows": only_rows, "items_only_in_published_table": only_par, "items_in_both": both,
                             "published_capture_matches": sorted({r.get("cap") for r in pp}) == [cap] if pp else None,
                             "max_rel_diff_v_stock": max([i["rel_diff_v_stock"] for i in items if i["rel_diff_v_stock"] is not None], default=None)}
    for f in ("v_stock_ok", "env_ok", "footprint_ok", "height_ok", "name_ok", "gate_ok"):
        out["per_item_table"][f"{f}_count"] = sum(1 for i in items if i[f])
    out["extras_among_rows"] = sum(1 for i in items if i["role"] == "extra")

    # 4. the replay's own flags and the rows of amendment A1
    flags = {}
    for c in ("row_status", "cell_status", "identity_pass", "identity_ok", "audit_ok", "inputs_ok", "identity_conflict", "geom_equal", "gate_path", "kind"):
        vals: dict = {}
        for r in rows:
            vals[r[c]] = vals.get(r[c], 0) + 1
        flags[c] = dict(sorted(vals.items()))
    out["flags"] = flags
    a1, failing = [], []
    for r in rows:
        k = f"{r['scene']}:{r['chain_item_id']}"
        passed = truthy(r["identity_pass"])
        empty_plane = num(r["v_plane"]) is None
        is_a1 = empty_plane and (num(r["v_env"]) is not None and num(r["v_env"]) <= 0)
        a1_pass = None
        if is_a1:
            want = r["v_env"] if r["gate_path"] == "plane" else r["v_carve"]
            a1_pass = bool(truthy(r["inputs_ok"]) and truthy(r["geom_equal"]) and not truthy(r["identity_conflict"]) and close(r["v_stock"], want))
            a1.append({"row": k, "gate_path": r["gate_path"], "v_stock": num(r["v_stock"]), "v_env": num(r["v_env"]), "v_carve": num(r["v_carve"]), "a1_rule_pass": a1_pass})
        if not passed and not (is_a1 and a1_pass):
            failing.append({"row": k, "why": (r.get("identity_why") or "")[:200], "row_status": r["row_status"], "cell_status": r["cell_status"], "empty_plane_volume": empty_plane})
    out["empty_plane_volume_rows"] = sum(1 for r in rows if num(r["v_plane"]) is None)
    out["a1_rows"] = a1
    out["a1_rows_count"] = len(a1)
    out["a1_rows_passing_by_the_rule"] = sum(1 for a in a1 if a["a1_rule_pass"])
    out["failing_rows"] = failing
    out["failing_rows_count"] = len(failing)
    pt = out["per_item_table"]
    out["identity_ok"] = bool(
        not out["scenes_outside_dev"] and not (full and out["dev_scenes_without_rows"]) and not out["repeated_items"] and not out["rows_without_integer_item_id"] and not miss and not only_rows and not only_par
        and out["scorer"]["v_stock_equal_to_V_hat"] == len(sc) and pt["v_stock_ok_count"] == both and pt["env_ok_count"] == both and pt["footprint_ok_count"] == both
        and pt["height_ok_count"] == both and pt["name_ok_count"] == both and pt["gate_ok_count"] == both and pt["published_capture_matches"] is not False and not failing)
    return out, items


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--rows", action="append", required=True, help="a tv_rows csv of one root (repeatable)")
    ap.add_argument("--scorer", required=True)
    ap.add_argument("--par", required=True)
    ap.add_argument("--dev", required=True, help="the 51 development scene ids, one per line")
    ap.add_argument("--out", required=True)
    ap.add_argument("--items-dir", default=None, help="write identity_items_<root_tag>.csv here")
    ap.add_argument("--full", action="store_true", help="the rows of every root must cover all development scenes (the full run; the smoke covers two)")
    a = ap.parse_args(argv)
    dev = read_ids(a.dev)
    scorer, par = read_csv(a.scorer), read_csv(a.par)
    res = {"tool": "pipeline/tools/mf3d_tv_identity.py", "tolerance": {"relative": REL, "absolute_floor": ABS}, "development_scenes": len(dev),
           "inputs_sha256": {str(p): sha256(p) for p in [*a.rows, a.scorer, a.par, a.dev]}, "roots": []}
    ok = True
    for path in a.rows:
        rows = read_csv(path)
        block, items = check_root(rows, scorer, par, dev, full=a.full)
        block["rows_file"] = str(path)
        res["roots"].append(block)
        ok = ok and block["identity_ok"]
        if a.items_dir and items:
            d = Path(a.items_dir)
            d.mkdir(parents=True, exist_ok=True)
            with open(d / f"identity_items_{block['root_tag']}.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(items[0]))
                w.writeheader()
                w.writerows(items)
    res["identity_ok_all_roots"] = ok
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1, default=float))
    for b in res["roots"]:
        print(f"{b['root_tag']} ({b['arm']} {b['capture']}): rows {b['rows']}, scenes {b['scenes_in_rows']}, scorer items {b['scorer']['scored_items']} equal {b['scorer']['v_stock_equal_to_V_hat']}, "
              f"table items {b['per_item_table']['items_in_both']} v_stock ok {b['per_item_table']['v_stock_ok_count']}, A1 rows {b['a1_rows_count']}, failing rows {b['failing_rows_count']}, identity_ok {b['identity_ok']}")
    print(f"identity_ok_all_roots {ok}")
    return 0 if ok else 6


if __name__ == "__main__":
    sys.exit(main())
