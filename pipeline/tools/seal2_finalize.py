"""CONFIRM-2 capture: the consistency checks of the final files and the completion marker `FINAL_OK` (docs/CONFIRM2_CAPTURE.md; model: tools.traincap_finalize).  Numbers and scene ids only.

Reads the manifest snapshot (and the LIVE generation manifest, to prove that the snapshot is complete), the QA records, the lists, the sensor-variant tree and the metadata-join / readiness results, and checks: every accepted plate scene
has a verdict for all three captures (QA record or dead marker; nothing pending, nothing open in the generation chain); the lists are exactly what the rule says (all4 = stock + capture 1 + both repeats; the primary list = the first N of
all4 in the plan's queue order); every id is a CONFIRM-2 id (the first sealed set's ids, validation and train ids appear nowhere); the snapshot holds exactly the accepted plate scenes of the live manifest; the chain's own accepted-plate
list agrees with the manifest rule; the metadata join (summary vs pool index / families, and the scorer's join on the gt.json items of all three captures) is ok; the sensor variants (lidar_v3b nominal and high) exist for the stock scan and
capture 1 of every scene that passes both, and for the repeats of every scene in all4, with equal `lidar_params` across the four captures; the frozen runner's layout check accepts every scan; the DO_NOT_SCORE marker is in place.
`FINAL_OK` (JSON: counts, sha256 of every list, GPU hours of the renders, `target_met`) is written only when no check failed and nothing is pending; otherwise `FINAL_FAILED.json` says why.  `target_met` (all4 >= N) is reported,
not a consistency check: a shortfall is the controller's `SHORTFALL` ending.
    python -m tools.seal2_finalize --out $S/seal2 --lists $S/seal2/lists --manifest $S/seal2/manifest_c2.jsonl --live $S/seal2/ng/manifest.jsonl --queue $S/seal2/plan/queue.jsonl --nd $S/seal2/ng [--families F]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

LIST_FILES = ("confirm2_t2_both.txt", "confirm2_rep2_ok.txt", "confirm2_rep3_ok.txt", "confirm2_plates_all4.txt", "confirm2_plates_primary.txt")


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_ids(p) -> list[str]:
    return [ln.split("\t")[0].strip() for ln in Path(p).read_text().splitlines() if ln.strip()]


def gpu_hours(out: Path) -> float | None:
    f = out / "state" / "render_times.tsv"
    if not f.exists():
        return None
    return round(sum(float(ln.split("\t")[3]) for ln in f.read_text().splitlines() if ln.strip() and len(ln.split("\t")) > 3) / 3600, 2)


def check(out: Path, lists: Path, manifest: Path, live: Path | None = None, queue: Path | None = None, families: Path | None = None, n_primary: int | None = None, nd: Path | None = None) -> dict:
    from eval import confirmcap as cc
    from eval import seal2cap as S2
    with S2.patched():
        acc = [r["scene"] for r in cc.accepted_plate_confirm(cc.read_jsonl(manifest))]
    sm = json.loads((lists / "confirm2cap_summary.json").read_text())
    L = {n: read_ids(lists / n) for n in LIST_FILES}
    n_primary = n_primary or sm.get("n_primary_target") or S2.N_PRIMARY
    probs: list[str] = []
    A = set(acc)
    if not A:
        probs.append("no accepted plate scene in the manifest snapshot")
    if sm["n_accepted_plate_confirm"] != len(acc):
        probs.append(f"summary counts {sm['n_accepted_plate_confirm']} accepted scenes, manifest rule {len(acc)}")
    if sm["n_pending"] or sm.get("pending"):
        probs.append(f"{sm['n_pending']} scenes pending: {sm['pending'][:5]}")
    chain_ended = False
    if nd is not None:
        sd = Path(nd) / "sets_done"
        chain_ended = (sd.exists() and "confirm" in sd.read_text().split()) or (Path(nd) / "STOP").exists()
    n_open = (sm.get("generation") or {}).get("open") or 0
    if n_open and not chain_ended:
        probs.append(f"{n_open} scenes still open in the generation chain")
    both, r2, r3, all4, prim = (L[n] for n in LIST_FILES)
    if not (set(all4) == set(both) & set(r2) & set(r3)):
        probs.append("all4 is not the intersection of the stock+T2, rep2 and rep3 lists")
    if not (set(both) <= A and set(r2) <= A and set(r3) <= A):
        probs.append("a list holds a scene that is not an accepted plate scene")
    order = S2.plan_order(queue) if queue else {}
    first = sorted(sorted(all4, key=lambda s: (order.get(s, 10 ** 9), s))[:n_primary])
    if prim != first or len(prim) != min(n_primary, len(all4)):
        probs.append(f"the primary list is not the first {n_primary} scenes of all4 in queue order")
    if any(L[n] != sorted(L[n]) for n in LIST_FILES):
        probs.append("a list is not sorted by scene id")
    fails = {f["scene"] for f in sm["failures"]}
    if A - set(all4) != fails - set(sm["pending"]) or (fails & set(all4)):
        probs.append("all4 and the failure table do not partition the accepted scenes")
    bad = sorted(s for s in A | set(all4) | set(prim) if not S2.is_c2_sid(s))
    if bad:
        probs.append(f"non CONFIRM-2 ids present: {bad[:3]}")
    if live is not None:
        with tempfile.TemporaryDirectory() as td:
            S2.snapshot_manifest(live, Path(td) / "live_c2.jsonl")
            with S2.patched():
                live_acc = {r["scene"] for r in cc.accepted_plate_confirm(cc.read_jsonl(Path(td) / "live_c2.jsonl"))}
        if live_acc != A:
            probs.append(f"the snapshot is not the live manifest's accepted set: only live {sorted(live_acc - A)[:3]}, only snapshot {sorted(A - live_acc)[:3]}")
    cx = sm.get("cross_check_ng2_list") or {}
    if cx.get("only_in_manifest_rule") or cx.get("only_in_chain_list"):
        probs.append(f"cross-check with the chain's accepted-plate list: {cx}")
    if not (sm.get("join_check") or {}).get("ok"):
        probs.append("metadata join check (summary vs pool index / families) not ok")
    for lab in ("T2", "rep2", "rep3"):
        f = lists / f"meta_join_check_{lab}.json"
        if not f.exists():
            probs.append(f"meta_join_check_{lab}.json missing")
        elif not json.loads(f.read_text()).get("ok"):
            probs.append(f"scorer metadata join check reports problems for {lab}")
    if families is not None and Path(families).exists():
        ft = json.loads(Path(families).read_text())
        notest = sorted({it["family"] for s in sm["scenes"].values() for it in s.get("items") or [] if (ft.get(it["family"]) or {}).get("split") != "test"})
        if notest:
            probs.append(f"items of families that are not held-out (test) families of plan/families.json: {notest[:5]}")
    sv = sm.get("sensor_variants") or {}
    exp = sm.get("sensor_variants_expected") or {}
    for v in ("v3b_nom", "v3b_high"):
        for lab in ("stock", "T2", "rep2", "rep3"):
            if sv.get(f"{v}/{lab}") != exp.get(lab):
                probs.append(f"sensor variants {v}/{lab}: {sv.get(f'{v}/{lab}')} of {exp.get(lab)} scenes")
        if sv.get(f"{v}/lidar_params_equal_all4_labels") != len(all4):
            probs.append(f"sensor variants {v}: lidar_params equal across the four captures in {sv.get(f'{v}/lidar_params_equal_all4_labels')} of {len(all4)} scenes")
    rd = lists / "readiness.json"
    if rd.exists():
        j = json.loads(rd.read_text())
        if not j.get("ok"):
            probs.append(f"readiness check reports problems: {str(j.get('problems'))[:200]}")
    else:
        probs.append("readiness.json missing")
    for n in ("confirm2_e2only_T2.txt", "confirm2_e2only_rep2.txt", "confirm2_e2only_rep3.txt"):
        if not (lists / n).exists():
            probs.append(f"{n} missing")
    if not (out / "DO_NOT_SCORE").exists():
        probs.append("the DO_NOT_SCORE marker is missing at the root of the set")
    return {"ok": not probs, "problems": probs, "n_accepted": len(acc), "n_stock_t2_both": len(both), "n_rep2": len(r2), "n_rep3": len(r3), "n_all4": len(all4), "n_primary": len(prim), "n_primary_target": n_primary,
            "target_met": len(all4) >= n_primary, "n_failed_scenes": len(fails), "open_scenes_after_the_chain_ended": n_open if chain_ended else 0, "acceptance_table": sm.get("acceptance_table"), "by_recipe_all4": sm.get("by_recipe_all4"), "sensor_variants": sv,
            "render_gpu_hours": gpu_hours(out), "sha256": {n: sha(lists / n) for n in LIST_FILES + ("confirm2cap_summary.json", "confirm2_failures.tsv", "confirm2_plan_order.tsv") if (lists / n).exists()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lists", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--live", default=None)
    ap.add_argument("--queue", default=None)
    ap.add_argument("--families", default=None)
    ap.add_argument("--n-primary", type=int, default=None)
    ap.add_argument("--nd", default=None, help="the generation chain's root ($OUT/ng): its sets_done / STOP tell whether the chain has ended (scenes still open then are reported, not a failure: a retry that was never run)")
    a = ap.parse_args(argv)
    lists = Path(a.lists)
    lists.mkdir(parents=True, exist_ok=True)
    for n in ("FINAL_OK", "FINAL_FAILED.json"):
        (lists / n).unlink(missing_ok=True)
    try:
        r = check(Path(a.out), lists, Path(a.manifest), Path(a.live) if a.live else None, Path(a.queue) if a.queue else None, Path(a.families) if a.families else None, a.n_primary, Path(a.nd) if a.nd else None)
    except Exception as e:      # noqa: BLE001
        r = {"ok": False, "problems": [f"finalize crashed: {type(e).__name__}: {e}"]}
    (lists / ("FINAL_OK" if r["ok"] else "FINAL_FAILED.json")).write_text(json.dumps(r, indent=1, sort_keys=True) + "\n")
    print(("FINAL_OK " if r["ok"] else "FINAL_FAILED ") + json.dumps({k: r.get(k) for k in ("n_accepted", "n_all4", "n_primary", "target_met", "problems")}))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
