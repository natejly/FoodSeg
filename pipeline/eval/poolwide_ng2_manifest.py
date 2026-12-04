"""nightgen2 manifest rows (family / fresh / mass_suspect per item), sets_done, progress, README.

    python -m eval.poolwide_ng2_manifest row --sid S --attempt A --status accepted|rejected|gen_failed|finalize_failed --gen GEN --qa QA --var VAR --plan plan.json \
        --state STATE --out manifest.jsonl --families families.json --pool pool_v2.json [--rejected DIR] [--fin-secs N] [--variants v3b_nom] [--scripts-dir DIR]
    python -m eval.poolwide_ng2_manifest progress --manifest manifest.jsonl --state STATE --targets confirm=200,val=100,train=300 [--sets-done FILE]
    python -m eval.poolwide_ng2_manifest report --manifest manifest.jsonl --families families.json --out DIR      (family table of the accepted PLATE scenes of each set)
    python -m eval.poolwide_ng2_manifest reconcile --manifest manifest.jsonl --var VAR --variants v3b_nom,v3b_high [--lists DIR]   (single writer only: dish fields, variants on disk, lists)
    python -m eval.poolwide_ng2_manifest remaining --manifest manifest.jsonl --targets confirm=200,val=100,train=300              (plate scenes still missing)

PLATES ONLY (owner's rule 2026-12-03): every row carries `dish` ("plate" / "bowl": the rendered container, else the planned dish) and `counts_toward_target` (accepted AND plate).  Targets, `progress`,
`sets_done`, the family report and `lists` count accepted PLATE scenes only; accepted bowl scenes (rendered before the rule) stay in the manifest and are never counted or reported as a result.

Rows are eval.nightgen_manifest rows plus: set (confirm / val / train), recipe, `sensor_variants` (iphone_v2 = the batch scan, plus the variants present), per item `family`, `family_fresh`
(no mesh of the family was in the old 51-mesh pool), `mesh_in_old_pool` (that mesh itself was), `mass_suspect`, `pool_status`, `volume_source`, `volume_check` (label volume vs the rendered
mesh volume of the generator, relative), and per scene `families`, `n_fresh_items`, `fresh_item_share`, `any_mass_suspect`.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from . import nightgen_manifest as nm


def dish_of(row: dict) -> str | None:
    """the rendered container kind when the scan exists, else the planned dish"""
    return (row.get("container") or {}).get("kind") or row.get("dish_planned") or None


def is_plate_accepted(row: dict) -> bool:
    return row.get("status") == "accepted" and dish_of(row) == "plate"


def mark_scope(row: dict) -> dict:
    row["dish"] = dish_of(row)
    row["counts_toward_target"] = is_plate_accepted(row)
    return row


def augment(row: dict, plan_scene: dict, scan_gt: dict | None, fam: dict, pool: dict, old_mesh: set[str], unit_of) -> dict:
    row["set"] = plan_scene.get("set")
    row["plan_recipe"] = plan_scene.get("recipe")
    if "items" in row:
        gt_items = {it["id"]: it for it in (scan_gt or {}).get("items", [])}
        nf = 0
        fams = set()
        for it in row["items"]:
            cat = it.get("category") or ""
            u = unit_of(cat)
            f = fam.get(u, {})
            p = pool.get(it.get("mesh"), {})
            it["family"] = u
            it["family_fresh"] = bool(f.get("fresh"))
            it["mesh_in_old_pool"] = it.get("mesh") in old_mesh
            it["mass_suspect"] = bool(p.get("mass_suspect"))
            it["pool_status"] = p.get("status")
            it["pool_origin"] = p.get("origin")
            it["volume_source"] = p.get("volume_source")
            g = gt_items.get(it["id"], {})
            if g.get("scene_volume_ml") and g.get("volume_ml"):
                it["volume_check"] = abs(g["scene_volume_ml"] - g["volume_ml"]) / g["volume_ml"]
            nf += it["family_fresh"]
            fams.add(u)
        row["families"] = sorted(fams)
        row["n_fresh_items"] = nf
        row["fresh_item_share"] = nf / max(len(row["items"]), 1)
        row["any_mass_suspect"] = any(i["mass_suspect"] for i in row["items"])
    if row["status"] == "accepted":
        row["sensor_variants"] = ["iphone_v2"] + [v for v in row.get("variants_present", []) if v]
    return mark_scope(row)


def cmd_row(a) -> None:
    from .poolwide_split import unit_of
    fam = json.loads(Path(a.families).read_text())
    poolj = json.loads(Path(a.pool).read_text())
    pool = {m["id"]: m for m in poolj["meshes"]}
    old_mesh = {m["id"] for m in json.loads(Path(a.split_v1).read_text())["meshes"] if m["status"].startswith("usable")} if a.split_v1 else set()
    tmp = Path(tempfile.mkdtemp()) / "row.jsonl"
    b = argparse.Namespace(sid=a.sid, status=a.status, gen=a.gen, qa=a.qa, var=a.var, plan=a.plan, state=a.state, out=str(tmp), attempt=a.attempt,
                           rejected=a.rejected, fin_secs=a.fin_secs, variants=a.variants, scripts_dir=a.scripts_dir)
    nm.cmd_row(b)
    row = json.loads(tmp.read_text().splitlines()[-1])
    scene = json.load(open(a.plan))["scenes"].get(a.sid, {})
    scan = Path(a.rejected) / "scan" if a.status == "rejected" and a.rejected else Path(a.gen) / "scans" / a.sid
    gt = json.load(open(scan / "gt.json")) if (scan / "gt.json").exists() else None
    row = augment(row, scene, gt, fam, pool, old_mesh, unit_of)
    with open(a.out, "a") as f:
        f.write(json.dumps(row) + "\n")


def read_rows(p) -> list[dict]:
    return [json.loads(l) for l in open(p) if l.strip()] if Path(p).exists() else []


def counts(rows: list[dict]) -> dict:
    """accepted PLATE scenes per set and recipe (what the targets count)"""
    acc = defaultdict(Counter)
    for r in rows:
        if is_plate_accepted(r):
            acc[r.get("set")][r.get("recipe")] += 1
    return {s: dict(c) for s, c in acc.items()}


def bowl_counts(rows: list[dict]) -> dict:
    """accepted bowl scenes per set: informational only, never counted"""
    c = Counter(r.get("set") for r in rows if r.get("status") == "accepted" and dish_of(r) == "bowl")
    return dict(c)


def cmd_progress(a) -> None:
    rows = read_rows(a.manifest)
    c = counts(rows)
    tg = {k: int(v) for k, v in (x.split("=") for x in a.targets.split(","))}
    done = [s for s, t in tg.items() if sum(c.get(s, {}).values()) >= t]
    if a.sets_done:
        Path(a.sets_done).write_text("\n".join(done) + ("\n" if done else ""))
    acc = [r for r in rows if r["status"] == "accepted"]
    plate = [r for r in acc if is_plate_accepted(r)]
    import time
    now = time.time()
    gb = sum(r.get("bytes_total", 0) for r in acc) / 1e9
    claims = len([p for p in (Path(a.state) / "claims").iterdir() if p.name.endswith(".a0")]) if (Path(a.state) / "claims").exists() else 0
    per = "; ".join(f"{s} {sum(v.values())}/{tg.get(s, '-')} (v1 {v.get('v1', 0)} v2 {v.get('v2', 0)})" for s, v in sorted(c.items()))
    print(f"accepted PLATE {len(plate)} (targets count plate scenes only; bowl accepted, not counted: {sum(bowl_counts(rows).values())}): {per}; rejected {sum(r['status'] == 'rejected' for r in rows)}; gen_failed {sum(r['status'] == 'gen_failed' for r in rows)}; "
          f"finalize_failed {sum(r['status'] == 'finalize_failed' for r in rows)}; {gb:.1f} GB kept; claimed {claims}; accepted in last hour "
          f"{sum(1 for r in plate if now - r['t_row'] < 3600)}; sets done {done}")


def family_table(rows: list[dict], set_name: str) -> list[dict]:
    acc = [r for r in rows if is_plate_accepted(r) and r.get("set") == set_name]
    items = [i for r in acc for i in r["items"]]
    tot = len(items)
    fam = defaultdict(lambda: {"items": 0, "scenes": set(), "meshes": set(), "fresh": None, "cats": set()})
    for r in acc:
        for i in r["items"]:
            f = fam[i["family"]]
            f["items"] += 1
            f["scenes"].add(r["scene"])
            f["meshes"].add(i["mesh"])
            f["fresh"] = i["family_fresh"]
            f["cats"].add(i["category"])
    out = [{"family": k, "fresh": v["fresh"], "items": v["items"], "item_share": v["items"] / tot if tot else 0, "scenes": len(v["scenes"]),
            "meshes": len(v["meshes"]), "categories": sorted(v["cats"])} for k, v in fam.items()]
    return sorted(out, key=lambda x: -x["items"])


def cmd_report(a) -> None:
    rows = read_rows(a.manifest)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rep = {}
    for s in ("confirm", "val", "train"):
        t = family_table(rows, s)
        if not t:
            continue
        tot = sum(x["items"] for x in t)
        fresh = [x for x in t if x["fresh"]]
        rep[s] = {"dish": "plate", "accepted_scenes": len({r["scene"] for r in rows if is_plate_accepted(r) and r.get("set") == s}),
                  "bowl_scenes_accepted_not_counted": bowl_counts(rows).get(s, 0), "items": tot, "families": len(t),
                  "fresh_families": len(fresh), "fresh_items": sum(x["items"] for x in fresh), "fresh_item_share": sum(x["items"] for x in fresh) / tot,
                  "max_family_share": max(x["item_share"] for x in t), "table": t}
    (out / "family_report.json").write_text(json.dumps(rep, indent=1))
    for s, v in rep.items():
        print(f"{s}: {v['accepted_scenes']} scenes, {v['items']} items, {v['families']} families ({v['fresh_families']} fresh = {v['fresh_items']} items, {v['fresh_item_share']:.2f}), max family share {v['max_family_share']:.3f}")


def write_atomic(path: Path, text: str) -> None:
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def write_lists(rows: list[dict], out: Path) -> dict:
    """<set>_plate_accepted.txt (scene ids) and .jsonl (the fields a consumer needs to find / re-render a scene) for the accepted PLATE scenes of each set"""
    out.mkdir(parents=True, exist_ok=True)
    n = {}
    for s in ("confirm", "val", "train"):
        acc = sorted((r for r in rows if is_plate_accepted(r) and r.get("set") == s), key=lambda r: r["scene"])
        write_atomic(out / f"{s}_plate_accepted.txt", "".join(r["scene"] + "\n" for r in acc))
        keep = ("scene", "attempt", "set", "split", "recipe", "recipe_requested", "seed_arg", "layout", "gap_mm", "stratum", "dish", "container", "n_items", "sensor_variants", "paths")
        write_atomic(out / f"{s}_plate_accepted.jsonl", "".join(json.dumps({k: r.get(k) for k in keep}) + "\n" for r in acc))
        n[s] = len(acc)
    return n


def cmd_reconcile(a) -> None:
    """Single writer only (the finisher): (1) backup once, (2) add `dish` / `counts_toward_target` to every row, (3) for accepted rows, refresh `variants_present`, `paths`, `bytes`,
    `bytes_total`, `sensor_variants` from the variant directories that exist on disk (so a variant made later, e.g. v3b_high for scenes accepted before it was switched on, is recorded),
    (4) rewrite atomically only when something changed, (5) refresh the lists."""
    mp = Path(a.manifest)
    rows = read_rows(mp)
    var = Path(a.var)
    vs = [v for v in a.variants.split(",") if v]
    bak = mp.with_name(mp.stem + ".pre_plateonly.jsonl")
    if rows and not bak.exists():
        bak.write_text(mp.read_text())
    changed = 0
    seen: dict = {}
    for r in rows:                                   # a finisher killed between the row append and its state marker re-does that scene: keep the LAST row of (scene, attempt, status)
        seen[(r["scene"], r["attempt"], r["status"])] = r
    if len(seen) != len(rows):
        print(f"reconcile: {len(rows) - len(seen)} duplicate row(s) dropped (kept the last of each scene / attempt / status)")
        rows = [r for r in rows if seen[(r["scene"], r["attempt"], r["status"])] is r]
        changed += 1
    for r in rows:
        before = json.dumps(r, sort_keys=True)
        mark_scope(r)
        if r.get("status") == "accepted":
            present = [v for v in vs if (var / v / r["scene"] / "gt.json").exists()]
            known = set(r.get("variants_present", []))
            for v in present:
                if v not in known or v not in r.get("bytes", {}):
                    r.setdefault("paths", {})[v] = str(var / v / r["scene"])
                    r.setdefault("bytes", {})[v] = nm.tree_bytes(var / v / r["scene"])
            r["variants_present"] = present + [v for v in r.get("variants_present", []) if v not in vs]
            r["bytes_total"] = sum(r.get("bytes", {}).values())
            r["sensor_variants"] = ["iphone_v2"] + r["variants_present"]
        if json.dumps(r, sort_keys=True) != before:
            changed += 1
    if changed:
        write_atomic(mp, "".join(json.dumps(r) + "\n" for r in rows))
    n = write_lists(rows, Path(a.lists)) if a.lists else {}
    print(f"reconcile: {len(rows)} rows, {changed} changed; plate accepted lists {n}")


def cmd_remaining(a) -> None:
    c = counts(read_rows(a.manifest))
    tg = {k: int(v) for k, v in (x.split("=") for x in a.targets.split(","))}
    print(sum(max(t - sum(c.get(k, {}).values()), 0) for k, t in tg.items()))


def main() -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="c", required=True)
    r = sp.add_parser("row")
    for k in ("sid", "status", "gen", "qa", "var", "plan", "state", "out", "families", "pool"):
        r.add_argument("--" + k, required=True)
    r.add_argument("--attempt", type=int, default=0)
    r.add_argument("--rejected", default=None)
    r.add_argument("--fin-secs", type=float, default=None)
    r.add_argument("--variants", default="")
    r.add_argument("--scripts-dir", default=None)
    r.add_argument("--split-v1", default=None)
    r.set_defaults(f=cmd_row)
    p = sp.add_parser("progress")
    p.add_argument("--manifest", required=True)
    p.add_argument("--state", required=True)
    p.add_argument("--targets", default="confirm=200,val=100,train=300")
    p.add_argument("--sets-done", default=None)
    p.set_defaults(f=cmd_progress)
    q = sp.add_parser("report")
    q.add_argument("--manifest", required=True)
    q.add_argument("--families", default=None)
    q.add_argument("--out", required=True)
    q.add_argument("--lists", default=None)
    q.set_defaults(f=cmd_report)
    rc = sp.add_parser("reconcile")
    rc.add_argument("--manifest", required=True)
    rc.add_argument("--var", required=True)
    rc.add_argument("--variants", default="v3b_nom,v3b_high")
    rc.add_argument("--lists", default=None)
    rc.set_defaults(f=cmd_reconcile)
    rm = sp.add_parser("remaining")
    rm.add_argument("--manifest", required=True)
    rm.add_argument("--targets", default="confirm=200,val=100,train=300")
    rm.set_defaults(f=cmd_remaining)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
