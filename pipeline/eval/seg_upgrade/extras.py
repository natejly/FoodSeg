"""Seg-upgrade EXTRAS: diagnose the kept items that own no scored GT item (C1 "extra items") and replay opt-in post-processing rules on the stored run JSONs.

    python -m eval.seg_upgrade.extras diagnose --runs RUNS --ov OV --arm C1 --out FILE.json
    python -m eval.seg_upgrade.extras rules --runs RUNS --ov OV --list LIST --sets s1,s2 --arm C1 --ref C0 --work SCRATCH --out FILE.json

Offline only, never imported by the pipeline: every rule acts on fields stored in the result JSON (items, extras), no lift npz needed. Rules are opt-in dicts for `apply_rule`:
  min_score / min_nv   drop items with mask_score < s / mean views per lift point (extras.nv_mean) < k
  merge {ratio, contact}  an item with volume <= ratio * target merges into its largest strictly bigger touching neighbour of the same name (a generic "food" item
                       takes any named neighbour); volume and mass are ADDED (approximation: a real merge would re-carve the union); contact = extras.contact_frac >= contact
  oracle_orphans       GT-aware ceiling, not a rule: drop every item that owns no scored GT item
  vol_frac             drop items with volume < vol_frac * (dish volume before the rule); with `touching` c only those with extras.contact_frac >= c (isolated small items stay)
The touching neighbours are not stored by id, only n_nbr and nbr_vol_ml (sum of their volumes): `neighbours` recovers the ids by an exact subset-sum.
"""
from __future__ import annotations

import argparse
import copy
import itertools
import json
from pathlib import Path

import numpy as np


def neighbours(j: dict) -> dict[int, list[int]]:
    """item id -> ids of touching kept items, recovered from extras.n_nbr / nbr_vol_ml by exact subset-sum (unique on all 707 C1 dev items; ambiguous or none -> [])."""
    vol = {int(i["id"]): float(i.get("volume_ml") or 0.0) for i in j["items"]}
    out = {}
    for i in vol:
        e = j["extras"].get(str(i)) or {}
        n, tgt = int(e.get("n_nbr") or 0), float(e.get("nbr_vol_ml") or 0.0)
        sols = [s for s in itertools.combinations([x for x in vol if x != i], n) if n and abs(sum(vol[x] for x in s) - tgt) < 1e-6]
        out[i] = list(sols[0]) if len(sols) == 1 else []
    return out


def apply_rule(j: dict, rule: dict) -> dict:
    """Copy of run JSON `j` with the rule applied to `items` (totals volume_ml / mass_g recomputed, dropped ids appended to dropped_items). Unknown keys raise."""
    bad = set(rule) - {"min_score", "min_nv", "merge", "vol_frac", "touching", "oracle_orphans"}
    assert not bad, f"unknown rule keys {bad}"
    j = copy.deepcopy(j)
    items = {int(i["id"]): i for i in j["items"]}
    tot0 = sum(float(i.get("volume_ml") or 0.0) for i in items.values())
    gone = set()
    for i, it in items.items():
        e = j["extras"].get(str(i)) or {}
        if it.get("mask_score", 1.0) < rule.get("min_score", -1) or (e.get("nv_mean") or 0.0) < rule.get("min_nv", -1):
            gone.add(i)
    if rule.get("oracle_orphans"):       # DIAGNOSTIC CEILING, uses GT ownership: drop every kept item that owns no scored GT item
        gone |= {i for i in items if not (j["gt_match"]["items"].get(str(i)) or {}).get("n_gt")}
    if "merge" in rule:
        ratio, contact = rule["merge"]["ratio"], rule["merge"]["contact"]
        nb = neighbours(j)
        parent = {}
        for i in sorted(items, key=lambda x: float(items[x].get("volume_ml") or 0.0)):
            if i in gone or (j["extras"].get(str(i)) or {}).get("contact_frac", 0.0) < contact:
                continue
            v, name = float(items[i].get("volume_ml") or 0.0), items[i]["name"]
            c = [x for x in nb[i] if x not in gone and float(items[x].get("volume_ml") or 0.0) > v and v <= ratio * float(items[x].get("volume_ml") or 0.0)
                 and (items[x]["name"] == name or (name == "food" and items[x]["name"] != "food"))]
            if c:
                parent[i] = max(c, key=lambda x: float(items[x].get("volume_ml") or 0.0))
        def root(i):
            while i in parent:
                i = parent[i]
            return i
        gm = j["gt_match"]
        for i in sorted(parent, key=lambda x: float(items[x].get("volume_ml") or 0.0)):      # smallest first, so a chain collects into its root
            t = items[parent[i]]
            for k in ("volume_ml", "mass_g"):
                t[k] = float(t.get(k) or 0.0) + float(items[i].get(k) or 0.0)
            gone.add(i)
            a, b = gm["items"].get(str(i)), gm["items"].get(str(parent[i]))
            if a and a["n_gt"] and b is not None:       # a fragment that owned a scored GT item hands it to the target, which then owns a blob (the harness's own convention)
                for k in ("gt_ids", "gt_names"):
                    b[k] = list(b.get(k, [])) + list(a.get(k, []))
                for k in ("n_gt", "target_ml", "target_env_ml"):
                    b[k] = b.get(k, 0) + a.get(k, 0)
                for g in gm["gt_items"]:
                    if g.get("owner") == i:
                        g["owner"] = parent[i]
    if "vol_frac" in rule:
        gone |= {i for i, it in items.items() if float(it.get("volume_ml") or 0.0) < rule["vol_frac"] * tot0
                 and (j["extras"].get(str(i)) or {}).get("contact_frac", 0.0) >= rule.get("touching", 0.0)}
    for g in j["gt_match"]["gt_items"]:       # an owner removed by a drop rule: the harness's status for a GT item whose owner is not kept
        if g.get("owner") in gone and g["status"] == "matched":
            g["status"] = "dropped"
    j["dropped_items"] = list(j.get("dropped_items") or []) + [{"id": i, "name": items[i]["name"], "n_points": items[i].get("n_points"), "rule": True} for i in sorted(gone)]
    j["items"] = [it for it in j["items"] if int(it["id"]) not in gone]
    t = j.get("totals")
    if isinstance(t, dict):
        t["volume_ml"] = sum(float(i.get("volume_ml") or 0.0) for i in j["items"])
        t["mass_g"] = sum(float(i.get("mass_g") or 0.0) for i in j["items"])
    return j


# ---------------------------------------------------------------- diagnosis
def _ovread(ov: Path, arm: str, sset: str, stem: str) -> dict[tuple[int, int], int]:
    return {tuple(map(int, k.split(","))): n for k, n in json.loads((ov / arm / sset / f"{stem}.json").read_text())["cnt"].items()}


def diagnose(runs: Path, ov: Path, arm: str) -> list[dict]:
    """One record per extra item (kept, no scored GT item matched; the scorer's orphan rule) with its features and bucket.
    Buckets (first match): background (< 50 % of its lift points within the GT match radius of any GT food point), gt_gap (its top GT item is unscored),
    fragment (top GT item is scored and owned by another kept item, extra has < 50 % of the owner's points), duplicate (>= 50 %), other."""
    recs = []
    for f in sorted((runs / arm).glob("*/*.json")):
        j = json.loads(f.read_text())
        sset, sc = f.parent.name, f"{f.parent.name}:{f.stem}"
        cnt = _ovread(ov, arm, sset, f.stem)
        gm = j["gt_match"]
        gts = {int(g["id"]): g for g in gm["gt_items"]}
        its = {int(k): v for k, v in gm["items"].items()}
        byid = {int(i["id"]): i for i in j["items"]}
        tot = sum(float(i.get("volume_ml") or 0.0) for i in j["items"])
        nb = neighbours(j)
        for i, it in byid.items():
            if its.get(i, {"n_gt": 0})["n_gt"]:
                continue
            e = j["extras"][str(i)]
            c = {g: n for (g, l), n in cnt.items() if l == i}
            ovn, npt = sum(c.values()), max(int(it["n_points"]), 1)
            top = max(c, key=c.get) if c else None
            g = gts.get(top)
            own = byid.get(g.get("owner")) if g else None
            if not c or ovn / npt < 0.5:
                b = "background"
            elif not g["scored"]:
                b = "gt_gap"
            elif own is not None:
                b = "fragment" if it["n_points"] < 0.5 * own["n_points"] else "duplicate"
            else:
                b = "other"
            name_rel = "-" if own is None else "same" if own["name"] == it["name"] else "generic" if it["name"] == "food" else "diff"
            recs.append({"scene": sc, "id": i, "bucket": b, "name": it["name"], "name_rel": name_rel, "owner_id": None if own is None else int(own["id"]),
                         "owner_in_nbrs": own is not None and int(own["id"]) in nb[i], "vol_ml": float(it["volume_ml"]), "share": float(it["volume_ml"]) / tot,
                         "gt_total_ml": float(gm["scored_total_ml"]), "n_points": int(it["n_points"]), "ext_mm": e["ext_mm"], "footprint_cm2": it["footprint_cm2"],
                         "score": it["mask_score"], "nv_mean": e["nv_mean"], "contact_frac": e["contact_frac"], "n_nbr": e["n_nbr"],
                         "gt_cover": ovn / npt, "owner_vol_ml": None if own is None else float(own["volume_ml"])})
    return recs


def _stamp(j: dict, stamp: str | None) -> dict:
    """The 2026-11-29 cluster pull predates the replay_commit key (the scorer refuses rows without it). stamp = the label to write there, only if the row has none."""
    if stamp and not j.get("replay_commit"):
        j["replay_commit"] = stamp
    return j


def rules_replay(runs: Path, ov: Path, list_file: Path, sets: list[str], base: str, ref: str, work: Path, rules: dict[str, dict], stamp: str | None = None) -> dict:
    """Write each rule's variant (base arm's JSONs with the rule applied) under work/runs/<base>_<name>, symlink the ov and the base / ref arm, and score through compare()."""
    from eval.seg_upgrade.compare import compare
    wr, wo = work / "runs", work / "ov"
    for d in (wr, wo):
        d.mkdir(parents=True, exist_ok=True)
    for a in {base, ref}:
        if not (wo / a).exists():
            (wo / a).symlink_to((ov / a).resolve())
        for f in sorted((runs / a).glob("*/*.json")):       # copied so a missing replay_commit can be stamped (see `stamp`)
            o = wr / a / f.parent.name / f.name
            o.parent.mkdir(parents=True, exist_ok=True)
            o.write_text(json.dumps(_stamp(json.loads(f.read_text()), stamp)))
    out = {}
    for name, rule in rules.items():
        v = f"{base}_{name}"
        if not (wo / v).exists():
            (wo / v).symlink_to((ov / base).resolve())
        for f in sorted((runs / base).glob("*/*.json")):
            o = wr / v / f.parent.name / f.name
            o.parent.mkdir(parents=True, exist_ok=True)
            j = apply_rule(_stamp(json.loads(f.read_text()), stamp), rule)
            j["variant"] = v
            o.write_text(json.dumps(j))
        out[name] = {"rule": rule, "vs_base": compare(wr, wo, list_file, sets, base, v), "vs_ref": compare(wr, wo, list_file, sets, ref, v)}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["diagnose", "rules"])
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--ov", type=Path, required=True)
    ap.add_argument("--arm", default="C1")
    ap.add_argument("--list", type=Path)
    ap.add_argument("--sets", default="gtrain,gval,v3train,v3val")
    ap.add_argument("--ref", default="C0")
    ap.add_argument("--work", type=Path)
    ap.add_argument("--rules", type=Path, help="JSON {name: rule}")
    ap.add_argument("--stamp", default=None, help="replay_commit label to write into rows that lack one (old cluster pulls)")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "diagnose":
        res = diagnose(a.runs, a.ov, a.arm)
    else:
        res = rules_replay(a.runs, a.ov, a.list, a.sets.split(","), a.arm, a.ref, a.work, json.loads(a.rules.read_text()), a.stamp)
    a.out.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
