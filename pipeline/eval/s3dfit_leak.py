"""s3dfit_leak: the leak guard of track MAIN/s3dfit (docs/S3D_FIT.md 0.9 (1) and 0.12 (f)), an extension of `eval.s3deasy_leak`.

    An ORACLE cell (the true shape put through a composition, a SAM 3D mesh aligned to the true shape, the extent diagnostics) uses the truth on purpose.  It may open, of the truth set, exactly `gt/points.npz`
    (the true surface samples) and `gt.json` (the true volume and item id) of its scene and nothing else: not `gt/underside.npz`, not `gt/masks`, not the harness cell JSONs `stock/cells/`, nothing under
    `results/voldial/`, no `r1_items`, no item rows with true volumes.  `eval.s3deasy_leak.classify(path, "oracle")` already forbids the truth set of the earlier track except those two files, but leaves every
    other file under a `gt/` directory open (the oracle of the earlier track, O_ext, read only the two); this module closes the rest of `gt/` as well.

`LeakGuard(label)` is the context manager of one cell (the same audit hook as `eval.s3deasy_leak.LeakGuard`, whose stack it uses); `receipt()` lists every data file the computation opened and `audit_receipt` repeats
the check offline on the stored JSON.  Limit (as in the earlier track): the guard sees what Python opens, not a truth value already in memory.
"""
from __future__ import annotations

import re

from eval import s3deasy_leak as L

LeakError = L.LeakError
GT_DIR = re.compile(r"/gt/")
ORACLE_GT_OK = re.compile(r"/gt/points\.npz$|/gt\.json$")
MASKS = "oracle"


def classify(path) -> str | None:
    """None if an oracle cell of this track may open `path`, else the reason it may not."""
    p = L.normalise(path)
    if not L.is_data(p):
        return None
    why = L.classify(p, MASKS)
    if why:
        return why
    if GT_DIR.search(p) and not ORACLE_GT_OK.search(p):
        return "ground-truth file other than gt/points.npz and gt.json"
    return None


class LeakGuard(L.LeakGuard):
    """The guard of one oracle cell of this track (see the module docstring)."""

    def __init__(self, label: str = "", strict: bool = True):
        super().__init__(MASKS, label, strict)

    def _on_open(self, path) -> None:
        p = L.normalise(path)
        if not L.is_data(p):
            return
        self.files.add(p)
        why = classify(p)
        if why:
            self.violations.append((p, why))
            if self.strict:
                raise LeakError(f"leak guard (s3dfit oracle{' ' + self.label if self.label else ''}): {p} is forbidden on this path: {why}")


def audit_receipt(rec: dict | None) -> dict:
    """The offline re-check of a stored receipt with this module's rules (a second pass of the same classification)."""
    if not rec or rec.get("guard") != "on":
        return {"ok": False, "why": "guard not on"}
    bad = [(f, classify(f)) for f in rec.get("files_read", [])]
    bad = [(f, w) for f, w in bad if w]
    if rec.get("violations", 1) != 0:
        return {"ok": False, "why": f"{rec.get('violations')} violation(s) recorded", "bad": bad[:5]}
    if bad:
        return {"ok": False, "why": "listed file is forbidden", "bad": bad[:5]}
    if rec.get("masks") != MASKS:
        return {"ok": False, "why": f"receipt masks {rec.get('masks')!r} != {MASKS!r}"}
    return {"ok": True, "n_files": len(rec.get("files_read", []))}
