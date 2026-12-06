"""s3deasy_leak: the leak guard of docs/S3D_EASY.md 0.7 check (2), as code that runs INSIDE the fit job and again offline on its receipts.

    No GT mesh, GT volume or GT mask enters an arm run with the chain's masks; no true volume enters any S arm at all.

`LeakGuard(masks)` is a context manager around the computation of ONE item row of the S arms (eval.s3deasy_fit_run wraps `fit_cell` in it).  While it is active, every file the process opens (Python's audit event `open`: `open`,
`io.open`, `np.load`, `PIL.Image.open`, `trimesh.load` ... all pass through it) is classified by `classify(path, masks)`:

    masks == "gt"     the item's own mask source is the ground-truth label maps: `<scan>/gt/masks/*.png` and `instances.json` may be read (they are the INPUT of that arm); every other path of the truth set is forbidden
    masks == "sam"    the chain's masks: nothing under a `gt/` directory, no `gt__*` / `zadd_gt__*` view file and nothing of the truth set may be opened
    masks == "oracle" the oracle runs (O_ext of amendment A2): the item's `gt/points.npz` and `gt.json` may be read, nothing else of the truth set (it is not an S arm; it never feeds one)

The truth set (forbidden on every S-arm path): a scan's `gt.json`, anything below a scan's `gt/` (except the GT masks of the `gt` source), the round-1 item rows (`r1_items`), the object tables (`easy_objects`,
`easy_split`), the harness cell JSONs `stock/cells/` (they hold the true volume), `results/voldial/`, dataset meshes (`metafood3d`, `.obj .ply .glb ...`), any file whose name contains `truth`.  The capture file
`run.json` is read through `eval.s3deasy_fit.load_run`, which keeps only the pipeline's own item rows (its `gt_match` record, which does hold true volumes, is dropped on load; a unit test pins that).

A forbidden open raises `LeakError` (a PermissionError) and is recorded; the receipt (`LeakGuard.receipt()`) lists every data file the computation opened, so the check can be repeated offline on the stored JSON
(`audit_receipt`), independently of the run.  Python and library files are not data and are not listed.
"""
from __future__ import annotations

import re
import sys
import threading
from pathlib import Path

CODE_SUFFIXES = (".py", ".pyc", ".pyo", ".so", ".pyd", ".dll", ".dylib", ".pth", ".typed", ".pyi")
SYSTEM_PREFIXES = tuple(sorted({str(Path(p).resolve()) for p in (sys.prefix, sys.base_prefix, sys.exec_prefix) if p} | {"/usr/lib", "/usr/local/lib", "/lib", "/proc", "/sys", "/dev", "/etc"}, key=len, reverse=True))

# the truth set: (reason, regex on the normalised absolute posix path); every pattern needs a path-component boundary
TRUTH_ALWAYS = (
    ("scene gt.json", re.compile(r"/gt\.json$")),
    ("round-1 item rows", re.compile(r"/r1_items[^/]*$")),
    ("object table", re.compile(r"/easy_(objects|split)[^/]*$")),
    ("scans table", re.compile(r"/scans\.json$")),
    ("harness cell json (true volume)", re.compile(r"/stock/cells/")),
    ("results/voldial", re.compile(r"/results/voldial/")),
    ("dataset mesh", re.compile(r"(/metafood3d[^/]*/|\.(obj|ply|glb|gltf|off|stl|fbx)$)")),
    ("file named truth", re.compile(r"/[^/]*truth[^/]*$")),
)
# the truth of the second TEST event (docs/S3D_EASY.md A3.w, A4.w 6): the harness cell JSONs of the TEST stock cells (they hold the first event's true volumes), everything of the first event under results/voldial/test and its
# per-item files by name; forbidden on every S-arm path, listed here on their own so that a change of the general patterns above cannot re-open them (the general ones already cover `/stock/cells/` and `/results/voldial/`)
TRUTH_TEST = (
    ("TEST harness cell json (the first event's true volumes)", re.compile(r"/s3deasy/test/stock/cells(/|$)")),
    ("results/voldial/test (the first TEST event)", re.compile(r"/results/voldial/test(/|$)")),
    ("per-item arm-volume file of the first event (true volumes)", re.compile(r"/(test|dev|dev_added)_arm_volumes[^/]*$")),
)
GT_DIR = re.compile(r"/gt/")
GT_MASKS = re.compile(r"/gt/masks/([^/]+\.png|instances\.json)$")
GT_VIEWS = re.compile(r"/(zadd_)?gt__[^/]*$")
ORACLE_OK = re.compile(r"/gt/(points\.npz)$|/gt\.json$")


class LeakError(PermissionError):
    """A forbidden file was opened on the path of an S arm."""


def normalise(path) -> str:
    if isinstance(path, bytes):
        path = path.decode("utf-8", "surrogateescape")
    p = str(path).replace("\\", "/")
    return p if p.startswith("/") else "/" + p.lstrip("./")


def is_data(path: str) -> bool:
    """True for a file the computation reads as data (not Python / library / system files)."""
    if path.endswith(CODE_SUFFIXES) or "/site-packages/" in path or "/dist-packages/" in path or "/__pycache__/" in path:
        return False
    return not any(path.startswith(s + "/") or path == s for s in SYSTEM_PREFIXES)


def classify(path, masks: str) -> str | None:
    """None if the open is allowed for an S-arm computation on `masks`, else the reason it is forbidden."""
    p = normalise(path)
    if not is_data(p):
        return None
    if masks == "oracle":
        if ORACLE_OK.search(p):
            return None
    elif masks == "gt":
        if GT_MASKS.search(p):
            return None
    elif masks != "sam":
        raise ValueError(f"unknown mask source {masks!r}")
    for why, rx in TRUTH_TEST + TRUTH_ALWAYS:
        if rx.search(p):
            return why
    if masks == "oracle":
        return None
    if masks == "sam" and (GT_DIR.search(p) or GT_VIEWS.search(p)):
        return "ground-truth file on the path of a chain-mask arm"
    if masks == "gt" and GT_DIR.search(p):
        return "ground-truth file other than the GT masks"
    return None


_state: dict = {"installed": False, "stack": []}
_lock = threading.Lock()


def _hook(event, args):
    if event != "open" or not _state["stack"]:
        return
    path = args[0]
    if isinstance(path, int):                                    # a file descriptor: nothing to classify
        return
    _state["stack"][-1]._on_open(path)


class LeakGuard:
    """Context manager (see the module docstring).  `strict=False` only records (used by the offline audit tests)."""

    def __init__(self, masks: str, label: str = "", strict: bool = True):
        self.masks, self.label, self.strict = masks, label, strict
        self.files: set[str] = set()
        self.violations: list[tuple[str, str]] = []

    def __enter__(self):
        with _lock:
            if not _state["installed"]:
                sys.addaudithook(_hook)
                _state["installed"] = True
            _state["stack"].append(self)
        return self

    def __exit__(self, *exc):
        with _lock:
            if self in _state["stack"]:
                _state["stack"].remove(self)
        return False

    def _on_open(self, path) -> None:
        p = normalise(path)
        if not is_data(p):
            return
        self.files.add(p)
        why = classify(p, self.masks)
        if why:
            self.violations.append((p, why))
            if self.strict:
                raise LeakError(f"leak guard ({self.masks}{' ' + self.label if self.label else ''}): {p} is forbidden on this path: {why}")

    def receipt(self) -> dict:
        return {"guard": "on", "masks": self.masks, "violations": len(self.violations), "violating": [list(v) for v in self.violations][:20], "n_files": len(self.files), "files_read": sorted(self.files)}


def audit_receipt(rec: dict | None, masks: str) -> dict:
    """The offline re-check of a stored receipt: the guard was on, no violation was recorded, and re-classifying every listed file gives no violation either (an independent second pass of the same rules)."""
    if not rec or rec.get("guard") != "on":
        return {"ok": False, "why": "guard not on"}
    bad = [(f, classify(f, masks)) for f in rec.get("files_read", [])]
    bad = [(f, w) for f, w in bad if w]
    if rec.get("violations", 1) != 0:
        return {"ok": False, "why": f"{rec.get('violations')} violation(s) recorded", "bad": bad[:5]}
    if bad:
        return {"ok": False, "why": "listed file is forbidden", "bad": bad[:5]}
    if rec.get("masks") != masks:
        return {"ok": False, "why": f"receipt masks {rec.get('masks')!r} != {masks!r}"}
    return {"ok": True, "n_files": len(rec.get("files_read", []))}
