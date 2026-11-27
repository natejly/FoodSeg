"""v6h (fresh held-out set of the segmentation-upgrade confirmation) is reserved like v5h; split_check also checks test vs dev."""
import json

import pytest

from eval.sam3_lora import split_check as sc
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
    mk = tmp_path / "FREEZE_v6.json"
    mk.write_text(json.dumps({"commit": "other", "adapter_sha256": "aa"}))
    with pytest.raises(ValueError, match="commit"):
        score(runs, ov, lst, ["v6h"], "stock", freeze=mk)
    mk.write_text(json.dumps({"commit": "c0ffee", "adapter_sha256": "aa"}))
    assert score(runs, ov, lst, ["v6h"], "stock", freeze=mk)["stock"]["n_gt"] == 9


def test_test_dev_overlap_raises():
    inv = {"a": _rec("a", asset="m1"), "d": _rec("d", asset="m2"), "t": _rec("t", asset="m2")}
    with pytest.raises(sc.LeakageError, match="dev / test"):
        sc.check(["a"], [], ["d"], ["t"], inv=inv)
