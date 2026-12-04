"""TRAIN capture: the consistency checks of the final files and the completion marker `FINAL_OK` (docs/TRAIN_DEV.md section 3; model: tools.valcap_finalize).  Numbers and scene ids only.

Reads the train-only manifest snapshot (and the LIVE manifest, to prove that the snapshot is complete), the QA records, the lists and the sensor-variant tree and checks: every accepted plate train scene has a verdict (QA record
or dead marker); the lists are subsets of the accepted scenes (strict <= both <= accepted; the E2-only list <= the failures); no CONFIRM or validation id appears anywhere and every id is in the train range; the snapshot holds
exactly the accepted train scenes of the live manifest; the chain's own accepted-plate list agrees with the manifest rule; the metadata join is ok; every family of every listed item is a TRAIN family of plan/families.json;
the sensor variants (lidar_v3b nominal and high, stock and T2) exist for every listed scene with equal `lidar_params`.  `FINAL_OK` (JSON: counts, sha256 of every list, GPU hours of the renders) is written only when no check
failed and nothing is pending; otherwise `FINAL_FAILED.json` says why (the controller reports it).
    python -m tools.traincap_finalize --out $S/traincap --lists $S/traincap/lists --manifest $S/traincap/manifest_train.jsonl --live $S/nightgen2/manifest.jsonl [--families plan/families.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_ids(p) -> list[str]:
    return [ln.split("\t")[0].strip() for ln in Path(p).read_text().splitlines() if ln.strip()]


def gpu_hours(out: Path) -> float | None:
    f = out / "state" / "render_times.tsv"
    if not f.exists():
        return None
    return round(sum(float(ln.split("\t")[3]) for ln in f.read_text().splitlines() if ln.strip() and len(ln.split("\t")) > 3) / 3600, 2)


def check(out: Path, lists: Path, manifest: Path, live: Path | None = None, families: Path | None = None, arm: str = "T2") -> dict:
    from eval import confirmcap as cc
    from eval import traincap as tc
    with tc.patched():
        acc = [r["scene"] for r in tc.accepted_plate_train(cc.read_jsonl(manifest))]
    sm = json.loads((lists / "traincap_summary.json").read_text())
    both, strict = read_ids(lists / "train_plates_both.txt"), read_ids(lists / "train_plates_strict.txt")
    e2 = read_ids(lists / "train_plates_e2only.txt") if (lists / "train_plates_e2only.txt").exists() else []
    probs: list[str] = []
    A = set(acc)
    if not A:
        probs.append("no accepted train scene in the manifest snapshot")
    if sm["n_accepted_plate_confirm"] != len(acc):
        probs.append(f"summary counts {sm['n_accepted_plate_confirm']} accepted scenes, manifest rule {len(acc)}")
    if sm["n_pending"]:
        probs.append(f"{sm['n_pending']} scenes pending: {sm['pending'][:5]}")
    if not set(both) <= A or not set(strict) <= set(both):
        probs.append("list is not a subset chain strict <= both <= accepted")
    fails = set(sm["failures"])
    if set(both) & fails or set(both) | fails != A - set(sm["pending"]):
        probs.append("both-list and failures do not partition the scenes with a verdict")
    if not set(e2) <= fails:
        probs.append("E2-only list contains a scene that is not a failure")
    bad = [s for s in A | set(both) | set(e2) if cc.is_confirm_sid(s) or not tc.is_train_sid(s)]
    if bad:
        probs.append(f"CONFIRM / validation / non-train ids present: {bad[:3]}")
    if live is not None:
        with tempfile.TemporaryDirectory() as td:
            tc.snapshot_manifest(live, Path(td) / "live_train.jsonl")
            with tc.patched():
                live_acc = {r["scene"] for r in tc.accepted_plate_train(cc.read_jsonl(Path(td) / "live_train.jsonl"))}
        if live_acc != A:
            probs.append(f"the snapshot is not the live manifest's accepted train set: only live {sorted(live_acc - A)[:3]}, only snapshot {sorted(A - live_acc)[:3]}")
    cx = sm.get("cross_check_ng2_list") or {}
    if cx.get("only_in_manifest_rule") or cx.get("only_in_chain_list"):
        probs.append(f"cross-check with the chain's accepted-plate list: {cx}")
    if not (sm.get("join_check") or {}).get("ok"):
        probs.append(f"metadata join check not ok: {(sm.get('join_check') or {}).get('mesh_not_in_pool_index', [])[:3]}")
    if families is not None and Path(families).exists():
        ft = json.loads(Path(families).read_text())
        notrain = sorted({it["family"] for s in sm["scenes"].values() for it in s.get("items") or [] if (ft.get(it["family"]) or {}).get("split") != "train"})
        if notrain:
            probs.append(f"items of families that are not train families of plan/families.json: {notrain[:5]}")
    sv = sm.get("sensor_variants") or {}
    for k in ("v3b_nom/stock", "v3b_nom/T2", "v3b_high/stock", "v3b_high/T2", "v3b_nom/lidar_params_equal", "v3b_high/lidar_params_equal"):
        if sv.get(k) != len(both):
            probs.append(f"sensor variants {k}: {sv.get(k)} of {len(both)} listed scenes")
    mj = lists / "meta_join_check.json"
    if mj.exists():
        j = json.loads(mj.read_text())
        if not j.get("ok", j.get("n_problems", 0) == 0):
            probs.append(f"scorer metadata join check reports problems: {str(j)[:200]}")
    else:
        probs.append("meta_join_check.json missing")
    if (lists / "e2_causes.json").exists():
        ec = json.loads((lists / "e2_causes.json").read_text())
        e2_failed = {s for s, v in ec["scenes"].items() if v["e2_failed"]}
        in_summary = {s for s, v in (sm.get("failure_detail") or {}).items() if v["class"] in ("e2_only", "e2_plus_other")}
        if e2_failed != in_summary:
            probs.append(f"E2 cause analysis covers {len(e2_failed)} scenes, the summary lists {len(in_summary)} E2 failures")
    else:
        probs.append("e2_causes.json missing")
    return {"ok": not probs, "problems": probs, "n_accepted": len(acc), "n_both": len(both), "n_strict": len(strict), "n_failed": len(fails), "n_e2only": len(e2), "classes": (sm.get("failure_breakdown") or {}).get("classes"),
            "by_recipe": sm.get("by_recipe"), "by_family_status": (sm.get("by_family_status") or {}).get("scenes"), "sensor_variants": sv, "render_gpu_hours": gpu_hours(out),
            "sha256": {n: sha(lists / n) for n in ("train_plates_both.txt", "train_plates_strict.txt", "train_plates_e2only.txt", "traincap_summary.json", "e2_causes.json") if (lists / n).exists()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lists", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--live", default=None)
    ap.add_argument("--families", default=None)
    ap.add_argument("--arm", default="T2")
    a = ap.parse_args(argv)
    lists = Path(a.lists)
    for n in ("FINAL_OK", "FINAL_FAILED.json"):
        (lists / n).unlink(missing_ok=True)
    try:
        r = check(Path(a.out), lists, Path(a.manifest), Path(a.live) if a.live else None, Path(a.families) if a.families else None, a.arm)
    except Exception as e:      # noqa: BLE001
        r = {"ok": False, "problems": [f"finalize crashed: {type(e).__name__}: {e}"]}
    (lists / ("FINAL_OK" if r["ok"] else "FINAL_FAILED.json")).write_text(json.dumps(r, indent=1, sort_keys=True) + "\n")
    print(("FINAL_OK " if r["ok"] else "FINAL_FAILED ") + json.dumps({k: r.get(k) for k in ("n_accepted", "n_both", "n_strict", "n_failed", "n_e2only", "problems")}))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
