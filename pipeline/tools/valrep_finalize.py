"""VAL repeat captures: the consistency checks of the final files and the completion marker `FINAL_OK` (docs/VAL_REPEAT.md).  Numbers and scene ids only.

Reads the scene list, the QA records, the lists and the summary written by `eval.valrep lists` and checks: every listed scene has a verdict (QA record or dead marker) for BOTH repeats (nothing pending); the lists are subsets of
the scene list and consistent with each other (3-valid = rep2 ok AND rep3 ok; at-least-2-valid = rep2 ok OR rep3 ok; every repeat is either ok or in the failure table); every repeat in an ok list has its scan on disk; no CONFIRM or
non-validation id appears anywhere; the summary agrees with the lists.  `FINAL_OK` (JSON: counts, sha256 of every list) is written only when no check failed; otherwise `FINAL_FAILED.json` says why (the controller reports it).
    python -m tools.valrep_finalize --out $S/valrep --lists $S/valrep/lists --manifest $S/valcap/manifest_val.jsonl --ids $S/valcap/lists/val_plates_both.txt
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
    return [ln.split("\t")[0].strip() for ln in Path(p).read_text().splitlines() if ln.strip() and not ln.startswith("scene\t")]


LISTS = ("val_plates_rep2_ok.txt", "val_plates_rep3_ok.txt", "val_plates_3valid.txt", "val_plates_ge2valid.txt")


def check(out: Path, lists: Path, manifest: Path, ids_file: Path) -> dict:
    from eval import confirmcap as cc
    from eval import valcap as vc
    from eval import valrep as vr
    ids = vr.read_ids(ids_file)
    acc = {r["scene"] for r in vc.accepted_plate_val(cc.read_jsonl(manifest))}
    sm = json.loads((lists / "valrep_summary.json").read_text())
    L = {n: set(read_ids(lists / n)) for n in LISTS}
    I = set(ids)
    probs: list[str] = []
    if not I or not I <= acc:
        probs.append(f"scene list is not a subset of the accepted validation plate scenes: {sorted(I - acc)[:5]}")
    if sm["n_scenes"] != len(ids) or set(sm["scenes"]) != I:
        probs.append(f"summary covers {sm['n_scenes']} scenes, the list has {len(ids)}")
    pend = [(s, k) for s, v in sm["scenes"].items() for k in vr.REPS if v[vr.rep_arm(k)]["class"] == "pending"]
    if pend:
        probs.append(f"{len(pend)} (scene, repeat) pairs pending: {pend[:5]}")
    for n, s in L.items():
        if not s <= I:
            probs.append(f"{n} is not a subset of the scene list")
    r2, r3 = L["val_plates_rep2_ok.txt"], L["val_plates_rep3_ok.txt"]
    if L["val_plates_3valid.txt"] != r2 & r3:
        probs.append("3-valid list is not rep2-ok AND rep3-ok")
    if L["val_plates_ge2valid.txt"] != r2 | r3:
        probs.append("at-least-2-valid list is not rep2-ok OR rep3-ok")
    fails = {(f["scene"], f["rep"]) for f in sm["failures"]}
    want = {(s, 2) for s in I - r2} | {(s, 3) for s in I - r3}
    if fails != want:
        probs.append(f"failure table ({len(fails)}) does not match the complement of the ok lists ({len(want)})")
    for k in vr.REPS:
        for s in L[f"val_plates_{vr.rep_arm(k)}_ok.txt"]:
            if not (out / vr.rep_arm(k) / "scans" / s / "gt.json").exists():
                probs.append(f"{vr.rep_arm(k)} {s} is listed ok but has no scan")
                break
    bad = [s for n in L.values() for s in n if cc.is_confirm_sid(s) or not vc.is_val_sid(s)] + [s for s in ids if cc.is_confirm_sid(s)]
    if bad:
        probs.append(f"CONFIRM / non-validation ids present: {bad[:3]}")
    if sm["n_3valid"] != len(L["val_plates_3valid.txt"]) or sm["n_ge2valid"] != len(L["val_plates_ge2valid.txt"]):
        probs.append("summary counts disagree with the lists")
    return {"ok": not probs, "problems": probs, "n_scenes": len(ids), "n_rep2_ok": len(r2), "n_rep3_ok": len(r3), "n_3valid": len(L["val_plates_3valid.txt"]), "n_ge2valid": len(L["val_plates_ge2valid.txt"]),
            "n_failed_repeats": len(fails), "failure_classes": sm.get("failure_classes"), "by_recipe": sm.get("by_recipe"), "sha256": {n: sha(lists / n) for n in (*LISTS, "valrep_summary.json", "val_plates_rep_failed.tsv") if (lists / n).exists()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--lists", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--ids", required=True)
    a = ap.parse_args(argv)
    lists = Path(a.lists)
    for n in ("FINAL_OK", "FINAL_FAILED.json"):
        (lists / n).unlink(missing_ok=True)
    try:
        r = check(Path(a.out), lists, Path(a.manifest), Path(a.ids))
    except Exception as e:      # noqa: BLE001
        r = {"ok": False, "problems": [f"finalize crashed: {type(e).__name__}: {e}"]}
    (lists / ("FINAL_OK" if r["ok"] else "FINAL_FAILED.json")).write_text(json.dumps(r, indent=1, sort_keys=True) + "\n")
    print(("FINAL_OK " if r["ok"] else "FINAL_FAILED ") + json.dumps({k: r.get(k) for k in ("n_scenes", "n_rep2_ok", "n_rep3_ok", "n_3valid", "n_ge2valid", "n_failed_repeats", "problems")}))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
