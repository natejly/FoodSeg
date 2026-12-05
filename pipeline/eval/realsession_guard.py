"""Amendment A6 of docs/REAL_SESSION_PREREG.md (a crash guard in the registered scoring; track MAIN/idmatch).

The registered matcher (`realsession_score.match_items`, sealed; mode "hybrid" in an end-to-end run, which is the session) pairs the items that the names leave over with the foods that remain by minimising
the sum of |log(V_pipeline / V_truth)| (`_assign`).  `_assign` already ignores an item without a volume or with volume 0 (`p.get("volume_ml")` is false), but an item of NEGATIVE volume makes `math.log`
raise "math domain error", and the scoring of the whole session stops.

Rule of A6: an item whose volume is not a positive finite number takes no part in the pairing of the leftover items by volume; it is an extra item with the flag "non-positive volume".  Nothing else changes:
an item that the registered matcher assigns by name keeps its food (and its volume), and for every scan on which the unguarded matcher does not raise the guarded one gives the same assignment (the
guard only removes from the volume pairing what the pairing ignored already or could not evaluate).  That sentence holds for every volume that the adapter can hand over (a positive number, zero, a negative
number, None or absent); NaN and infinity cannot arrive (`realsession_driver._num` maps them to None), and for such a volume the sealed matcher can give no pairing at all while the guard, which hides the
item like any other flagged one, pairs the others (clarification A6.1; a test pins it).

`realsession_score.py` is in the seal of results/confirm/sealed/SEAL.json and is not edited.  The guarded matcher calls the sealed `match_items` unchanged on an item list in which the items of the rule
have no volume (a copy; `_assign` skips them) and gives back the ORIGINAL item for every match.  `installed()` puts it in place of `RS.match_items` for the duration of one `build_rows` call (the lookup of
`match_items` in the sealed module is replaced and always restored: the technique `realsession_idmatch.patched_match` uses); `match_items` here is the guarded matcher for direct calls (the cell comparison
of the sensitivity row, the join of the three-volume readout, the development comparison).
"""
from __future__ import annotations

import contextlib
import math
from collections import defaultdict

import numpy as np

from eval import realsession_score as RS

FLAG = "non-positive volume"
_SEALED = RS.match_items                      # the registered matcher as the sealed file defines it, taken at import (a later patch of the module attribute does not change it)
COLUMNS = ["combination", "pipeline", "order", "scan_folder", "plate_id", "mode", "arm", "item_id", "name", "volume_ml", "role", "flag"]


def positive_finite(v) -> bool:
    """True for a real number that is finite and greater than 0 (not a bool, not a string, not None)."""
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating)):
        return False
    return bool(math.isfinite(float(v)) and float(v) > 0.0)


def flagged(item: dict) -> bool:
    """Rule 1 of A6: the item's volume is not a positive finite number (absent, None, NaN, infinite, zero or negative)."""
    return not positive_finite(item.get("volume_ml"))


def guarded(inner):
    """`inner(truth, pred, how)` (a matcher with the signature of `match_items`) with rule 1 of A6.  The items of the rule are replaced, for the call, by copies without a volume, which the volume pairing of
    the registered matcher skips; every match is given back as the original item.  Idempotent (a guarded matcher is returned as it is).  With no such item the call is `inner(truth, pred, how)` itself."""
    if getattr(inner, "a6_guarded", False):
        return inner

    def match(truth, pred, how):
        hidden: dict[int, dict] = {}
        shadow = []
        for p in pred:
            if flagged(p):
                q = dict(p, volume_ml=None)
                hidden[id(q)] = p
                shadow.append(q)
            else:
                shadow.append(p)
        if not hidden:
            return inner(truth, pred, how)
        res = inner(truth, shadow, how)
        return {k: (None if v is None else hidden.get(id(v), v)) for k, v in res.items()}

    match.a6_guarded = True
    match.__doc__ = "the registered matcher with amendment A6 (realsession_guard)"
    return match


match_items = guarded(_SEALED)


@contextlib.contextmanager
def installed():
    """`realsession_score.build_rows` looks `match_items` up in its module at call time: for the duration of the block the matcher in place (the sealed one, or an assignment installed by the sensitivity row
    of A5) is wrapped by `guarded`; the attribute is always restored."""
    saved = RS.match_items
    RS.match_items = guarded(saved)
    try:
        yield
    finally:
        RS.match_items = saved


def scan_report(truths: list[dict], items: list[dict], how: str) -> list[dict]:
    """The items of one scan that rule 1 flags, each with its role under the registered matcher: "matched by name" when the registered name match gave it a food (modes name and hybrid), else "extra"."""
    bad = [it for it in items if flagged(it)]
    if not bad:
        return []
    m = match_items(truths, items, how) if truths else {}
    used = {id(v) for v in m.values() if v is not None}
    return [{"item_id": it.get("item_id"), "name": it.get("name"), "volume_ml": it.get("volume_ml"), "role": "matched by name" if id(it) in used else "extra", "flag": FLAG} for it in bad]


def session_report(session: dict, results: dict[str, dict], how: str, arm_guided: str, arm_free: str) -> list[dict]:
    """The flagged items of every scan of one combination (registered matcher): rows with scan_folder, plate_id, mode, arm, item_id, name, volume_ml, role, flag.  `session` is the validated session under its
    TRUE modes; `results` is `read_session_results_real`'s dict."""
    pairs: dict[str, list[dict]] = defaultdict(list)
    for p in session["pairs"]:
        pairs[p["scan_folder"]].append(p)
    out: list[dict] = []
    for sc in session["scans"]:
        res = results.get(sc["scan_folder"])
        if res is None or res.get("error") or not res.get("items"):
            continue
        truths = [dict(p, vol_truth_ml=p["vol_truth_ml"]) for p in pairs.get(sc["scan_folder"], [])]
        for r in scan_report(truths, res["items"], how):
            out.append(dict(r, scan_folder=sc["scan_folder"], plate_id=sc["plate_id"], mode=sc["mode"], arm=arm_guided if sc["mode"] == "guided" else arm_free))
    return out


def _fmt_volume(v) -> str:
    if v is None:
        return "none"
    try:
        return f"{float(v):.3f}"
    except (TypeError, ValueError):
        return str(v)


def section_markdown(rows: list[dict]) -> str:
    """The section "Items of non-positive volume (amendment A6)" of SUMMARY.md (rows of `session_report` over the four combinations, with `combination`, `pipeline` and `order` added)."""
    head = "\n## Items of non-positive volume (amendment A6)\n\n"
    if not rows:
        return head + ("No pipeline item has a volume that is not a positive finite number (a volume that is zero, negative, absent, NaN or infinite): the rule of A6 changed nothing in this session. "
                       "`nonpositive_items.csv` is empty.\n")
    by_role: dict[str, int] = defaultdict(int)
    for r in rows:
        by_role[r["role"]] += 1
    L = [f"{len(rows)} item(s) of {len({(r['pipeline'], r['order'], r['scan_folder']) for r in rows})} result(s) have a volume that is not a positive finite number. By amendment A6 each takes no part in the pairing of the leftover items by "
         f"volume of the registered matcher and is an **extra item with the flag \"{FLAG}\"**, unless the registered name match gave it a food (then its volume is used as registered). Nothing else is changed. "
         f"Roles: " + ", ".join(f"{k} {v}" for k, v in sorted(by_role.items())) + ". Full list: `nonpositive_items.csv`.", "",
         "| pipeline / order | scan | plate | mode | arm | item id | name | volume mL | role |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['pipeline']} / {r['order']} | {r['scan_folder']} | {r['plate_id']} | {r['mode']} | {r['arm']} | {r['item_id']} | {str(r['name']).replace('|', '/')} | {_fmt_volume(r['volume_ml'])} | {r['role']} |")
    return head + "\n".join(L) + "\n"
