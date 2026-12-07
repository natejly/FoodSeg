"""Skip table for the sealed test files that need a library which some machines lack (pytest loads this file for everything under pipeline/).

Why this file exists.  The first sealed test (CONFIRM-1) hashed 810 files (results/confirm/sealed/SEAL.json), among them 184 files of pipeline/tests and
pipeline/synth_learn/tests.  Rule R1: those files are never edited; the second sealed test re-runs the same configuration and refuses to start unless
all 810 hashes agree.  On 2026-12-06 the commits 4edb36ba and 9800e3df added `pytest.importorskip(...)` lines to 30 of those test files, so that a machine
without open3d, torch, scikit-learn or a working cv2 skips them with a reason instead of stopping at collection.  That edited sealed files.  The 30 files
are restored byte for byte, and the skipping lives here, in a file that is not sealed.  docs/ and results/provenance/seal1_restore_20261207.md have the record.

What it does.  TABLE maps a sealed test file to the one requirement the removed lines expressed (the library named by the removed `importorskip`, with the
commit's own reason).  When a table file is collected and its requirement is not met on this machine, the collection of that file is reported as SKIPPED
with a reason that names the file (visible with `-rs`, counted in the summary), never ignored and never an error.  When the requirement is met nothing
happens: pytest collects the file exactly as it does without this conftest.  A file that is not in the table is never touched.

How the check relates to the removed lines.  The check runs when pytest collects the file (not earlier), so it sees the same sys.modules as the removed line
did; eval.lidarsim_labelfree leaves a fake `open3d` module in sys.modules when the library is missing, and `pytest.importorskip("open3d")` is satisfied by it,
so in a combined run the files collected after the first import of that module are collected, as in the commit's state.  A table module that another test imports by name
while it runs (test_plated_stack.py: `from synth_learn.tests.test_rm import fake_result`) raised Skipped from the removed line, which skipped the importing test; the restored file
no longer does, so a meta-path finder (installed in pytest_configure, removed in pytest_unconfigure) raises the same Skipped for the table modules whose requirement is not met.  Requirement kinds:

* INSTALLED  skip when the module is neither in sys.modules nor found by importlib.util.find_spec (no import by this file).  Used where the removed
  lines said the library is "not installed on every machine": open3d, torch, scikit-learn.
* IMPORT     skip when `pytest.importorskip(module)` skips: the commit's own check, an import.  Used for cv2, which the removed line described as "missing or
  built for another numpy" (installed but not importable counts).
* REAL       INSTALLED, and also skip when sys.modules holds a module without `__file__` (the fake): the two extra lines of test_pose_drift.py.
* TOLERATE   never skip; while the file is imported, importlib.util.find_spec("open3d") answers None instead of raising ValueError when a fake open3d sits in
  sys.modules (find_spec raises on a module whose __spec__ is None): the `_real_open3d()` of test_posefix_arm_level.py.  The tests that need open3d are
  skipped one by one by the file's own skipif marker, as before.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import sys
from collections import Counter
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]                  # this file is pipeline/conftest.py

INSTALLED, IMPORT, REAL, TOLERATE = "installed", "import", "real", "tolerate"

_O3D = "open3d is a cluster-environment library (not installed on every machine)"
_TORCH = "torch is a cluster-environment library (not installed on every machine)"
_SKL = "scikit-learn is not installed on every machine"
_RM = "synth_learn.rm_model imports scikit-learn; without it the module cannot be collected"
_CV2 = "cv2 is missing or built for another numpy on some machines"
_FAKE = "open3d is the fake that eval.lidarsim_labelfree leaves in sys.modules, not the library"
_TOL = "tolerates the fake open3d that eval.lidarsim_labelfree leaves in sys.modules (find_spec raises on it)"

# repository-relative path of the sealed test file -> (kind, module, why)
TABLE = {
    "pipeline/tests/test_carve_shell.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_container_synthetic.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_determinism.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_dish_subtract.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_dishfit_arms.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_hull_excess.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_labels_synthetic.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_level_plane.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_lidar_profiles.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_lift_touching.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_mask_evidence.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_mass_step.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_partition.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_plated_stack.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_pose_drift.py": (REAL, "open3d", _FAKE),
    "pipeline/tests/test_pose_refine.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_posefix_arm_level.py": (TOLERATE, "open3d", _TOL),
    "pipeline/tests/test_robust_fallback.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_underside.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_view_policy_dish.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_volume_carve.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_volume_fixes.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_volume_synthetic.py": (INSTALLED, "open3d", _O3D),
    "pipeline/tests/test_pose_correct.py": (IMPORT, "cv2", _CV2),
    "pipeline/tests/test_sam3_lora_convert.py": (INSTALLED, "torch", _TORCH),
    "pipeline/tests/test_seg3d_item_filter.py": (INSTALLED, "torch", _TORCH),
    "pipeline/tests/test_seg3d_koc.py": (INSTALLED, "torch", _TORCH),
    "pipeline/tests/test_seg3d_anchored.py": (INSTALLED, "sklearn", _SKL),
    "pipeline/tests/test_seg3d_cluster_metrics.py": (INSTALLED, "sklearn", _SKL),
    "pipeline/synth_learn/tests/test_rm.py": (INSTALLED, "sklearn", _RM),
}

_skipped_here: list = []                                     # (path, module) of the files this session skipped through the table


def _is_fake(name):
    """A module in sys.modules without __file__ (what eval.lidarsim_labelfree leaves for open3d); the commit's test."""
    mod = sys.modules.get(name)
    return mod is not None and getattr(mod, "__file__", None) is None


def _not_installed(module):
    """None when `import module` would find it (already in sys.modules, a fake included, as for importorskip), else the text importorskip would give."""
    if module in sys.modules:
        return None if sys.modules[module] is not None else f"could not import {module!r}: import of {module} halted; None in sys.modules"
    if importlib.util.find_spec(module) is None:
        return f"could not import {module!r}: No module named {module!r}"
    return None


def _unmet(kind, module, probe_import=True):
    """None when the requirement is met, else the reason text.  probe_import=False never imports (the header); IMPORT is then checked like INSTALLED."""
    if kind == TOLERATE:
        return None
    if kind == IMPORT and probe_import:
        try:
            pytest.importorskip(module)                      # the commit's own check
        except pytest.skip.Exception as exc:
            return getattr(exc, "msg", None) or str(exc)
        return None
    reason = _not_installed(module)
    if reason is None and kind == REAL and _is_fake(module):
        return _FAKE
    return reason


def _key(collector):
    """Repository-relative posix path of a Module collector, or None for anything else."""
    if not isinstance(collector, pytest.Module):
        return None
    p = getattr(collector, "path", None)                     # pytest >= 7: pathlib.Path; pytest 6: only fspath (py.path.local)
    p = Path(str(p if p is not None else collector.fspath))
    try:
        return p.resolve().relative_to(_ROOT).as_posix()
    except ValueError:
        return None


def _skip_text(key, reason, why):
    return f"{key} (sealed file, skip table in pipeline/conftest.py): {reason}; {why}"


class _TableImportFinder:
    """sys.meta_path finder: importing a table module whose requirement is not met raises Skipped (what the removed importorskip line did at import)."""

    @staticmethod
    def find_spec(fullname, path=None, target=None):
        suffix = "/" + fullname.rpartition(".")[2] + ".py"
        if not any(k.endswith(suffix) for k in TABLE):               # cheap filter: only the names of table files are looked at
            return None
        spec = importlib.machinery.PathFinder.find_spec(fullname, path)
        origin = getattr(spec, "origin", None)
        if not origin or not str(origin).endswith(".py"):
            return None
        try:
            key = Path(origin).resolve().relative_to(_ROOT).as_posix()
        except ValueError:
            return None
        entry = TABLE.get(key)
        if entry is not None:
            kind, module, why = entry
            reason = _unmet(kind, module)
            if reason is not None:
                raise pytest.skip.Exception(_skip_text(key, reason, why), allow_module_level=True)
        return None                                                  # everything else is imported by the normal finders


def pytest_configure(config):
    if _TableImportFinder not in sys.meta_path:
        sys.meta_path.insert(0, _TableImportFinder)


def pytest_unconfigure(config):
    if _TableImportFinder in sys.meta_path:
        sys.meta_path.remove(_TableImportFinder)


@pytest.hookimpl(hookwrapper=True)
def pytest_make_collect_report(collector):
    key = _key(collector)
    entry = TABLE.get(key) if key else None
    old_find_spec = None
    if entry is not None:
        kind, module, why = entry
        reason = _unmet(kind, module)
        if reason is not None:
            text = _skip_text(key, reason, why)
            _skipped_here.append((key, module))

            def collect():
                pytest.skip(text, allow_module_level=True)

            collector.collect = collect                      # pytest's own report code turns the Skipped into a SKIPPED collection report
        elif kind == TOLERATE and _is_fake(module):
            old_find_spec = importlib.util.find_spec

            def find_spec(name, package=None):
                return None if name == module and _is_fake(module) else old_find_spec(name, package)

            importlib.util.find_spec = find_spec
    try:
        yield
    finally:
        if old_find_spec is not None:
            importlib.util.find_spec = old_find_spec


def pytest_report_header(config):
    """How many table files this machine would skip, and why (no library is imported to answer)."""
    why = Counter()
    n_import = n_tol = 0
    for kind, module, _ in TABLE.values():
        if kind == TOLERATE:
            n_tol += 1
        elif _unmet(kind, module, probe_import=False) is not None:
            why[module] += 1
        elif kind == IMPORT:
            n_import += 1
    parts = ", ".join(f"{m} not installed: {n}" for m, n in sorted(why.items())) or "none"
    notes = [f"collected on its own, {sum(why.values())} would be skipped here ({parts})"]
    if n_import:
        notes.append(f"{n_import} more need an importable module that is installed here (checked by import when collected)")
    if n_tol:
        notes.append(f"{n_tol} tolerates a fake open3d (never skipped as a whole)")
    return [f"seal1 skip table (pipeline/conftest.py): {len(TABLE)} sealed test files listed; " + "; ".join(notes),
            "seal1 skip table: in a combined run a fake open3d left by eval.lidarsim_labelfree satisfies the open3d check for the files collected after it (as it did "
            "for the removed importorskip lines); the line at the end of the run counts the files really skipped"]


def pytest_terminal_summary(terminalreporter):
    if _skipped_here:
        by = Counter(m for _, m in _skipped_here)
        terminalreporter.write_line(
            f"seal1 skip table: {len(_skipped_here)} sealed test file(s) skipped at collection ({', '.join(f'{m}: {n}' for m, n in sorted(by.items()))}); the reasons are in the -rs lines")
