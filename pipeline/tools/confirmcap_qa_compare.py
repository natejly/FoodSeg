"""CONFIRM capture: compare two QA directories of the SAME scenes, the production one (identity checks bit for bit) and a re-run with an identity tolerance (amendment B19 of docs/CONFIRM_PREREG.md).
Numbers and scene ids only; no image, no pixel.

The re-run may change ONLY the verdicts of `pose_identity` and `sensor_identity` (and add the fields `identity_tolerance`, `identity_exact`, `exact`, `tolerance`).  Every other check of every scene must be
identical to the production record, and a scene that was ok must stay ok and exact.  The output says which scenes changed from not ok to ok, which of those had ONLY identity reasons (the round-off scenes), and
lists every other difference (there must be none).  Pure function of the two directories.

    python -m tools.confirmcap_qa_compare --old QA_STRICT --new QA_TOL --out FILE.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

IDENTITY_CHECKS = ("pose_identity", "sensor_identity")
IDENTITY_PREFIX = tuple(f"{c}:" for c in IDENTITY_CHECKS)
ADDED_KEYS = {"exact", "tolerance"}


def _j(o) -> str:
    return json.dumps(o, sort_keys=True)


def compare(old: dict, new: dict) -> dict:
    """{sid: QA record} x2 -> the comparison record."""
    out = {"n_old": len(old), "n_new": len(new), "only_old": sorted(set(old) - set(new)), "only_new": sorted(set(new) - set(old)), "other_check_differences": {}, "top_level_differences": {},
           "ok_to_not_ok": [], "not_ok_to_ok": [], "not_ok_to_ok_identity_reasons_only": [], "not_ok_to_ok_other_reasons": [], "still_not_ok": [], "unchanged_ok": 0, "ok_but_not_exact_in_old": []}
    for sid in sorted(set(old) & set(new)):
        o, n = old[sid], new[sid]
        diffs = [c for c in sorted(set(o.get("checks", {})) | set(n.get("checks", {}))) if c not in IDENTITY_CHECKS and _j(o["checks"].get(c)) != _j(n["checks"].get(c))]
        if diffs:
            out["other_check_differences"][sid] = diffs
        for c in IDENTITY_CHECKS:                     # the identity checks may differ only by the added keys and, for a tolerated scene, by their verdict
            a, b = o.get("checks", {}).get(c) or {}, n.get("checks", {}).get(c) or {}
            if b.get("ok") and not a.get("ok"):
                continue
            if _j({k: v for k, v in a.items() if k not in ADDED_KEYS}) != _j({k: v for k, v in b.items() if k not in ADDED_KEYS}):
                out["other_check_differences"].setdefault(sid, []).append(c)
        if o.get("stock_ok") != n.get("stock_ok"):
            out["top_level_differences"][sid] = ["stock_ok"]
        if o.get("ok") and not n.get("ok"):
            out["ok_to_not_ok"].append(sid)
        elif o.get("ok") and n.get("ok"):
            out["unchanged_ok"] += 1
            if n.get("identity_exact") is not True:
                out["ok_but_not_exact_in_old"].append(sid)
        elif not o.get("ok") and n.get("ok"):
            out["not_ok_to_ok"].append(sid)
            if all(str(r).startswith(IDENTITY_PREFIX) for r in o.get("reasons") or []):
                out["not_ok_to_ok_identity_reasons_only"].append(sid)
            else:
                out["not_ok_to_ok_other_reasons"].append(sid)
        else:
            out["still_not_ok"].append(sid)
    out["consistent"] = not (out["only_old"] or out["only_new"] or out["other_check_differences"] or out["top_level_differences"] or out["ok_to_not_ok"] or out["not_ok_to_ok_other_reasons"]
                             or out["ok_but_not_exact_in_old"])
    return out


def load_dir(d) -> dict:
    return {p.stem: json.loads(p.read_text()) for p in sorted(Path(d).glob("*.json"))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    res = compare(load_dir(a.old), load_dir(a.new))
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in res.items()})
    return 0 if res["consistent"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
