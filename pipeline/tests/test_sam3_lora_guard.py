"""The strict scorer must refuse run rows that are not SAM 3 / SAM 3 + LoRA masks (guards against GT masks leaking into a "SAM" arm)."""
import pytest

from eval.honest_metric import scene_rows
from tests.test_honest_metric import _run


@pytest.mark.parametrize("src", ["gt", "oracle", "", None, "sam"])
def test_bad_mask_source_raises(src):
    with pytest.raises(ValueError, match="mask_source"):
        scene_rows({**_run(), "mask_source": src}, "s", require_source=True)


@pytest.mark.parametrize("src", ["gt", "oracle"])
def test_bad_mask_source_raises_even_without_require(src):
    with pytest.raises(ValueError, match="mask_source"):
        scene_rows({**_run(), "mask_source": src}, "s")


def test_missing_mask_source_raises_when_required():
    with pytest.raises(ValueError, match="mask_source"):
        scene_rows(_run(), "s", require_source=True)


@pytest.mark.parametrize("src", ["sam3", "sam3_lora"])
def test_sam_sources_pass(src):
    rows, _ = scene_rows({**_run(), "mask_source": src}, "s", require_source=True)
    assert len(rows) == 4


def test_legacy_rows_without_field_still_score_by_default():
    assert len(scene_rows(_run(), "s")[0]) == 4
