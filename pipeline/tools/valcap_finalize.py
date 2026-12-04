"""VAL capture: the consistency checks of the final files and the completion marker `FINAL_OK` (docs/VAL_CAPTURE.md).  Numbers and scene ids only.

Reads the val-only manifest snapshot, the QA records, the lists and the sensor-variant tree and checks: every accepted plate val scene has a verdict (QA record or dead marker); the lists are subsets of the accepted
scenes (strict subset of both subset of accepted; the E2-only list subset of the failures); no CONFIRM id appears anywhere; the chain's own accepted-plate list agrees with the manifest rule; the metadata join is ok;
the sensor variants (lidar_v3b nominal and high, stock and T2) exist for every listed scene with equal `lidar_params`.  `FINAL_OK` (JSON: counts, sha256 of every list) is written only when no check failed
and nothing is pending; otherwise `FINAL_FAILED.json` says why (the controller reports it).
    python -m tools.valcap_finalize --out $S/valcap --lists $S/valcap/lists --manifest $S/valcap/manifest_val.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_ids(p) -> list[str]:
    return [ln.split("\t")[0].strip() for ln in Path(p).read_text().splitlines() if ln.strip()]


def check(out: Path, lists: Path, manifest: Path, arm: str = "T2") -> dict:
    from eval import confirmcap as cc
    from eval import valcap as vc
    with vc.patched():
        acc = [r["scene"] for r in vc.accepted_plate_val(cc.read_jsonl(manifest))]
    sm = json.loads((lists / "valcap_summary.json").read_text())
    both, strict = read_ids(lists / "val_plates_both.txt"), read_ids(lists / "val_plates_strict.txt")
    e2 = read_ids(lists / "val_plates_e2only.txt") if (lists / "val_plates_e2only.txt").exists() else []
    probs: list[str] = []
    A = set(acc)
    if not A:
        probs.append("no accepted val scene in the manifest snapshot")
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
    bad = [s for s in set(acc) | set(both) | set(e2) if cc.is_confirm_sid(s)]
    if bad:
        probs.append(f"CONFIRM ids present: {bad[:3]}")
    cx = sm.get("cross_check_ng2_list") or {}
    if cx.get("only_in_manifest_rule") or cx.get("only_in_chain_list"):
        probs.append(f"cross-check with the chain's accepted-plate list: {cx}")
    if not (sm.get("join_check") or {}).get("ok"):
        probs.append(f"metadata join check not ok: {(sm.get('join_check') or {}).get('mesh_not_in_pool_index', [])[:3]}")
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
            "by_recipe": sm.get("by_recipe"), "by_family_status": (sm.get("by_family_status") or {}).get("scenes"), "sensor_variants": sv,
            "sha256": {n: sha(lists / n) for n in ("val_plates_both.txt", "val_plates_strict.txt", "val_plates_e2only.txt", "valcap_summary.json", "e2_causes.json") if (lists / n).exists()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--lists", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--arm", default="T2")
    a = ap.parse_args(argv)
    lists = Path(a.lists)
    for n in ("FINAL_OK", "FINAL_FAILED.json"):
        (lists / n).unlink(missing_ok=True)
    try:
        r = check(Path(a.out), lists, Path(a.manifest), a.arm)
    except Exception as e:      # noqa: BLE001
        r = {"ok": False, "problems": [f"finalize crashed: {type(e).__name__}: {e}"]}
    (lists / ("FINAL_OK" if r["ok"] else "FINAL_FAILED.json")).write_text(json.dumps(r, indent=1, sort_keys=True) + "\n")
    print(("FINAL_OK " if r["ok"] else "FINAL_FAILED ") + json.dumps({k: r.get(k) for k in ("n_accepted", "n_both", "n_strict", "n_failed", "n_e2only", "problems")}))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
