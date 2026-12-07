"""Tests of the skip table in pipeline/conftest.py, which replaces the importorskip lines that were removed from 30 sealed test files (rule R1).

The behaviour is tested in a scratch project (a copy of the real conftest.py with its table replaced) that is run by a pytest subprocess, because the
mechanism acts at collection time:  a file whose library is missing is SKIPPED with a reason that names the file, a file whose library exists is collected
exactly as without the conftest, a file that is not in the table is never touched, and the fake open3d that eval.lidarsim_labelfree leaves in sys.modules is
handled the way the removed lines handled it.  The last test ties the real table to the real seal.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONFTEST = ROOT / "pipeline" / "conftest.py"

FILES = {
    "test_a_fake_maker.py": "import sys, types\nsys.modules.setdefault('seal1fakelib', types.ModuleType('seal1fakelib'))\n\n\ndef test_a():\n    assert True\n",
    "test_b_missing_in_table.py": "import seal1_missing_lib_xyz\n\n\ndef test_b():\n    assert True\n",
    "test_c_present_in_table.py": "import json\n\n\ndef test_c1():\n    assert json\n\n\ndef test_c2():\n    assert True\n",
    "test_d_missing_not_in_table.py": "import seal1_missing_lib_xyz\n\n\ndef test_d():\n    assert True\n",
    "test_e_real_with_fake.py": "def test_e():\n    assert True\n",
    "test_f_installed_with_fake.py": "def test_f():\n    assert True\n",
    "test_g_tolerate.py": "import importlib.util\nSPEC = importlib.util.find_spec('seal1fakelib')\n\n\ndef test_g():\n    assert SPEC is None\n",
    "test_i_importer.py": (
        "def test_i1_imports_a_table_module_whose_library_is_missing():\n    import test_b_missing_in_table\n\n\n"
        "def test_i2_imports_a_table_module_whose_library_exists():\n    import test_c_present_in_table\n    assert test_c_present_in_table.json\n\n\n"
        "def test_i3_imports_a_module_that_is_not_in_the_table():\n    import test_d_missing_not_in_table\n"
    ),
    "test_h_tolerate_not_in_table.py": "import importlib.util\nSPEC = importlib.util.find_spec('seal1fakelib')\n\n\ndef test_h():\n    assert SPEC is None\n",
}
TABLE = """
TABLE.clear()
TABLE.update({
    "pipeline/tests/test_b_missing_in_table.py": (INSTALLED, "seal1_missing_lib_xyz", "stand-in for a library missing here"),
    "pipeline/tests/test_c_present_in_table.py": (INSTALLED, "json", "stand-in for a library that exists"),
    "pipeline/tests/test_e_real_with_fake.py": (REAL, "seal1fakelib", "fake check"),
    "pipeline/tests/test_f_installed_with_fake.py": (INSTALLED, "seal1fakelib", "a fake satisfies importorskip"),
    "pipeline/tests/test_g_tolerate.py": (TOLERATE, "seal1fakelib", "tolerates the fake"),
})
"""


@pytest.fixture(scope="module")
def scratch_run(tmp_path_factory):
    proj = tmp_path_factory.mktemp("seal1_skip_table")
    (proj / "pipeline" / "tests").mkdir(parents=True)
    (proj / "pipeline" / "conftest.py").write_text(CONFTEST.read_text() + "\n" + TABLE)
    for name, text in FILES.items():
        (proj / "pipeline" / "tests" / name).write_text(text)
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTEST_ADDOPTS")}
    run = subprocess.run([sys.executable, "-m", "pytest", "pipeline/tests", "-v", "-rs", "-p", "no:cacheprovider", "--continue-on-collection-errors"],
                         cwd=proj, env=env, capture_output=True, text=True, timeout=300)
    return run.stdout + run.stderr


def test_a_file_whose_library_is_missing_is_skipped_with_a_reason_that_names_it(scratch_run):
    line = [l for l in scratch_run.splitlines() if l.startswith("SKIPPED") and "test_b_missing_in_table.py" in l]
    assert len(line) == 2, scratch_run                                                                 # one at collection, one where test_i_importer imports the module
    assert all("No module named 'seal1_missing_lib_xyz'" in l and "stand-in for a library missing here" in l for l in line), scratch_run


def test_a_file_whose_library_exists_is_collected_and_run_as_without_the_conftest(scratch_run):
    assert "test_c_present_in_table.py" not in "\n".join(l for l in scratch_run.splitlines() if l.startswith(("SKIPPED", "ERROR")))
    assert re.search(r"\b6 passed\b", scratch_run), scratch_run                        # a 1 + c 2 + f 1 + g 1 + i2 1


def test_a_file_that_is_not_in_the_table_is_never_touched(scratch_run):
    errors = [l for l in scratch_run.splitlines() if l.startswith("ERROR") or "ERROR collecting" in l]
    assert any("test_d_missing_not_in_table.py" in l for l in errors) and any("test_h_tolerate_not_in_table.py" in l for l in errors), scratch_run
    assert re.search(r"\b2 errors?\b", scratch_run) and re.search(r"\b3 skipped\b", scratch_run) and re.search(r"\b1 failed\b", scratch_run), scratch_run


def test_a_table_module_that_another_test_imports_skips_that_test_when_its_library_is_missing(scratch_run):
    lines = scratch_run.splitlines()
    assert any("test_i_importer.py::test_i1" in l and "SKIPPED" in l for l in lines), scratch_run      # the removed importorskip line did this at import
    assert any("test_i_importer.py::test_i2" in l and "PASSED" in l for l in lines), scratch_run       # library exists: imported as without the conftest
    assert any("test_i_importer.py::test_i3" in l and "FAILED" in l for l in lines), scratch_run       # not in the table: the module's own ModuleNotFoundError


def test_a_fake_module_is_real_for_installed_and_not_for_real_and_find_spec_is_tolerated(scratch_run):
    skipped = [l for l in scratch_run.splitlines() if l.startswith("SKIPPED")]
    assert any("test_e_real_with_fake.py" in l and "fake" in l for l in skipped), scratch_run          # REAL: the fake is not the library
    assert not any("test_f_installed_with_fake.py" in l for l in skipped)                              # INSTALLED: the fake satisfies it, as importorskip did
    assert not any("test_g_tolerate.py" in l for l in skipped)                                         # TOLERATE: collected, find_spec did not raise


def test_the_real_table_names_only_sealed_test_files_that_exist():
    spec = importlib.util.spec_from_file_location("seal1_conftest_copy", CONFTEST)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    seal = ROOT / "results" / "confirm" / "sealed" / "SEAL.json"
    if not seal.is_file():
        pytest.skip("results/confirm/sealed/SEAL.json is not in this tree (a deployment without results/)")
    files = json.loads(seal.read_text())["files"]
    assert len(mod.TABLE) == 30
    for key, (kind, module, why) in mod.TABLE.items():
        assert files.get(key), f"{key} is not a sealed file"
        assert (ROOT / key).is_file() and key.startswith(("pipeline/tests/test_", "pipeline/synth_learn/tests/test_")), key
        assert kind in (mod.INSTALLED, mod.IMPORT, mod.REAL, mod.TOLERATE) and module and why, key
