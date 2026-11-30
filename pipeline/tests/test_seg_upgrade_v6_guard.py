"""v6h (fresh held-out set of the segmentation-upgrade confirmation) is reserved like v5h; split_check also checks test vs dev."""
import json
import pathlib
import subprocess

import pytest

from eval.sam3_lora import split_check as sc
from eval.sam3_lora.freeze import check_freeze
from eval.sam3_lora.score import score
from eval.samlift_report import RESERVED, check_sets
from tests.test_sam3_lora_score import build, small_boot  # noqa: F401  (autouse fixture)
from tests.test_sam3_lora_split import _rec


def test_v6h_reserved():
    assert {"v5h", "v6h"} <= RESERVED
    with pytest.raises(SystemExit):
        check_sets(["v6h"], False)


def test_v6_needs_valid_freeze_marker(tmp_path):
    runs, ov, lst = build(tmp_path, sets=("v6h",))
    with pytest.raises(ValueError, match="freeze marker"):
        score(runs, ov, lst, ["v6h"], "stock")
    # valid-marker pass for v6h is test_marker_bound_to_set (check_freeze with set_name="v6h").
    # ponytail: score.py calls check_freeze without set_name (v5h default); after merge pass set_name=<reserved set in sets>.
    mk = tmp_path / "FREEZE_v6.json"
    mk.write_text(json.dumps({"commit": "other", "adapter_sha256": "aa", "set": "v6h"}))
    with pytest.raises(ValueError):
        score(runs, ov, lst, ["v6h"], "stock", freeze=mk)


def test_test_dev_overlap_raises():
    inv = {"a": _rec("a", asset="m1"), "d": _rec("d", asset="m2"), "t": _rec("t", asset="m2")}
    with pytest.raises(sc.LeakageError, match="dev / test"):
        sc.check(["a"], [], ["d"], ["t"], inv=inv)


def _mk(tmp_path, **kw):
    mk = tmp_path / "F.json"
    mk.write_text(json.dumps({"commit": "c", "adapter_sha256": "a", **kw}))
    return mk


def test_marker_bound_to_set(tmp_path):
    with pytest.raises(ValueError, match="set"):
        check_freeze(_mk(tmp_path), "c", "a", "v6h")                       # v5-style marker (no set) rejected for v6h
    with pytest.raises(ValueError, match="set"):
        check_freeze(_mk(tmp_path, set="v6h"), "c", "a", "v5h")            # v6 marker rejected for v5h
    assert check_freeze(_mk(tmp_path, set="v6h"), "c", "a", "v6h")["set"] == "v6h"
    assert check_freeze(_mk(tmp_path), "c", "a")["commit"] == "c"          # legacy v5 behaviour unchanged
    with pytest.raises(ValueError, match="v6h needs"):
        check_freeze(tmp_path / "none.json", "c", "a", "v6h")


def test_bouchet_sbatch_syntax():
    root = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "bouchet"
    files = sorted(root.glob("sam3_lora_*.sbatch")) + [root / "seg_upgrade_eval.sbatch", root / "synthv6_gen.sbatch", root / "synthv6_heldout_submit.sh"]
    for f in files:
        r = subprocess.run(["bash", "-n", str(f)], capture_output=True, text=True)
        assert r.returncode == 0, f"{f.name}: {r.stderr}"


def test_v7h_reserved():
    assert "v7h" in RESERVED
    with pytest.raises(SystemExit):
        check_sets(["v7h"], False)
