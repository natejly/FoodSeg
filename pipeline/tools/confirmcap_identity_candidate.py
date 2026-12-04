"""CONFIRM capture: the CANDIDATE list for a tolerance decision on the identity checks (docs/CONFIRM_CAPTURE.md section 6).  NOT the primary list and never applied by itself.

The QA of the capture pair requires the stock and the T2 capture to carry identical `pose_noise` blocks and bit-identical exported poses of the 24 shared frames (tolerance 0).  In the production run
41 recipe-v2 scenes differ only at float64 round-off (`eval.confirmcap`'s `identity_diag.json`: pose_noise differs by <= 1 ULP, exported shared poses by <= 2.3e-16, no non-numeric difference), and every
other check of those scenes passes.  This tool lists which failing scenes would pass if (and only if) the identity checks accepted round-off (|diff| <= TOL_ABS, relative <= TOL_REL on the config block):

  candidate = confirm_plates_both  +  failing scenes whose every reason is a pose_identity / sensor_identity reason AND whose numbers in identity_diag.json are within tolerance
  e2only_if_tolerated = failing scenes whose every reason is identity (within tolerance) or the single synth.qa_gate check E2_near_plane, with at least one E2 reason (superset of confirm_plates_e2only)

Inputs: results/confirmcap/confirmcap_summary.json + identity_diag.json (numbers only).  Output: identity_ulp_candidate.json / .txt.  Pure function of its inputs.
    python -m tools.confirmcap_identity_candidate --summary S.json --diag D.json --out DIR
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

TOL_ABS = 1e-12            # absolute difference of any number in the pose_noise block / of the shared-frame pose records
TOL_REL = 1e-12            # relative difference of the pose_noise block
IDENTITY_PREFIX = ("pose_identity:", "sensor_identity:")
E2_TEXT = "['E2_near_plane']"


def reason_class(r: str) -> str:
    if r.startswith(IDENTITY_PREFIX):
        return "identity"
    if r.startswith("qa_gate_t2:") and r.rstrip().endswith(E2_TEXT):
        return "e2"
    return "other"


def within_tolerance(d: dict) -> bool:
    keys = d.get("gt_keys_differ") or {}
    return (not d.get("frames_nonnumeric") and all(not v.get("non_numeric") and v["max_abs"] <= TOL_ABS and v["max_rel"] <= TOL_REL for v in keys.values())
            and float(d.get("frames_shared_max_abs") or 0.0) <= TOL_ABS)


def candidate(summary: dict, diag: dict, both: list[str] | None = None) -> dict:
    scenes = summary["scenes"]
    both = sorted(both if both is not None else [s for s, m in scenes.items() if m.get("in_both_list")])
    ds = diag.get("scenes", {})
    ident, e2tol = [], []
    for sid, reasons in sorted(summary["failures"].items()):
        classes = []
        for r in reasons:
            # one QA record can carry several reasons: "x; y" strings are split by the summary already (one list entry per reason)
            classes.append(reason_class(r))
        if "other" in classes or sid not in ds or not within_tolerance(ds[sid]):
            continue
        if "identity" in classes and "e2" not in classes:
            ident.append(sid)
        elif "identity" in classes and "e2" in classes:
            e2tol.append(sid)
    cand = sorted(set(both) | set(ident))
    rec = lambda ids: {k: sum(1 for s in ids if scenes[s]["recipe"] == k) for k in ("v1", "v2")}      # noqa: E731
    return {"rule": __doc__.strip().split("\n\n")[1], "tolerance": {"abs": TOL_ABS, "rel": TOL_REL}, "n_primary": len(both), "n_identity_roundoff_only": len(ident), "identity_roundoff_only": ident,
            "n_candidate": len(cand), "candidate_by_recipe": rec(cand), "primary_by_recipe": rec(both), "e2_plus_identity_roundoff": e2tol,
            "n_e2only_if_tolerated": None, "inputs_digest": summary.get("inputs_digest"), "candidate": cand}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--diag", required=True)
    ap.add_argument("--e2only", default=None, help="results/confirmcap/confirm_plates_e2only.txt (to count e2only_if_tolerated)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    res = candidate(json.loads(Path(a.summary).read_text()), json.loads(Path(a.diag).read_text()))
    if a.e2only:
        e2 = {ln.split("\t")[0] for ln in Path(a.e2only).read_text().splitlines() if ln.strip()}
        res["n_e2only_if_tolerated"] = len(e2 | set(res["e2_plus_identity_roundoff"]))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "identity_ulp_candidate.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    (out / "identity_ulp_candidate.txt").write_text("".join(s + "\n" for s in res["candidate"]))
    print({k: v for k, v in res.items() if k.startswith("n_") or k.endswith("by_recipe")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
