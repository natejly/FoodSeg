"""Benchmark-mode scoring: coverage / provenance assertions, v5 freeze marker, missing overlap files (PREREG Amendment 5)."""
import json

import pytest

from eval.sam3_lora.freeze import check_freeze
from eval.sam3_lora.score import score

@pytest.fixture(autouse=True)
def small_boot(monkeypatch):
    monkeypatch.setattr("eval.sam3_lora.score.N_BOOT", 20)      # speed only; the real run uses 10,000 (recorded in the JSON)


META = {"mask_source": "sam3", "git_commit": "c0ffee", "numerics": {"tf32_matmul": True}, "weights_sha256": "w", "pipeline_version": "p", "replay_commit": "rc0ffee", "arm": "stock", "adapter_sha256": None}


def run_json(scene, **kw):
    g = lambda i, v, o: {"id": i, "name": "x", "scored": True, "volume_ml": v, "status": "matched", "owner": o, "touch": 0.0}  # noqa: E731
    j = {"scene": scene, "items": [{"id": 1, "volume_ml": 100.0}, {"id": 2, "volume_ml": 55.0}], "gt_match": {
        "gt_items": [g(1, 60, 1), g(2, 40, 1), g(3, 50, 2)], "scored_total_ml": 150.0,
        "items": {"1": {"n_gt": 2, "gt_ids": [1, 2], "target_ml": 100.0}, "2": {"n_gt": 1, "gt_ids": [3], "target_ml": 50.0}}}}
    return {**j, **META, **kw}


def build(tmp_path, arms=("stock",), scenes=("a", "b", "c"), sets=("dev",), meta=None, skip=(), ov=True, extra=None):
    runs, ovr = tmp_path / "runs", tmp_path / "ov"
    for arm in arms:
        for s in sets:
            for sc in scenes:
                if (arm, sc) in skip:
                    continue
                m = {**(meta or {}).get(arm, {}), "arm": arm}
                if arm == "lora":
                    m = {"mask_source": "sam3_lora", "adapter_sha256": "ad", **m}
                for root, body in ((runs, run_json(sc, **m)), (ovr, {"cnt": {"1,1": 50, "2,1": 50, "3,2": 40}})):
                    if root is ovr and not ov:
                        continue
                    f = root / arm / s / f"{sc}.json"
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(json.dumps(body))
    lst = tmp_path / "list.txt"
    lst.write_text("".join(f"{s}\t/x/{sc}\n" for s in sets for sc in scenes))
    return runs, ovr, lst


def test_clean_two_arms_pass(tmp_path):
    runs, ov, lst = build(tmp_path, arms=("stock", "lora"))
    r = score(runs, ov, lst, ["dev"], "stock", "lora")
    assert r["paired_items"] == 9 and r["stock"]["errors"] == 0 and r["bootstrap"] == {"seed": 0, "n_boot": 20}


def test_arm_missing_a_scene_raises(tmp_path):
    runs, ov, lst = build(tmp_path, arms=("stock", "lora"), skip={("lora", "c")})
    with pytest.raises(ValueError, match="missing"):
        score(runs, ov, lst, ["dev"], "stock", "lora")


def test_errored_scene_raises(tmp_path):
    runs, ov, lst = build(tmp_path)
    (runs / "stock/dev/b.json").write_text(json.dumps({"scene": "b", "error": "boom"}))
    with pytest.raises(ValueError, match="errored"):
        score(runs, ov, lst, ["dev"], "stock")


def test_scene_not_in_split_list_raises(tmp_path):
    runs, ov, lst = build(tmp_path)
    lst.write_text("dev\t/x/a\ndev\t/x/b\n")
    with pytest.raises(ValueError, match="not in the split list"):
        score(runs, ov, lst, ["dev"], "stock")


def test_missing_overlap_raises(tmp_path):
    runs, ov, lst = build(tmp_path)
    (ov / "stock/dev/b.json").unlink()
    with pytest.raises(ValueError, match="overlap file missing"):
        score(runs, ov, lst, ["dev"], "stock")


@pytest.mark.parametrize("key,val", [("git_commit", "other"), ("numerics", {"tf32_matmul": False}), ("weights_sha256", "z")])
def test_arms_must_share_provenance(tmp_path, key, val):
    runs, ov, lst = build(tmp_path, arms=("stock", "lora"), meta={"lora": {key: val}})
    with pytest.raises(ValueError, match=key):
        score(runs, ov, lst, ["dev"], "stock", "lora")


def test_rows_of_one_arm_must_not_mix_commits(tmp_path):
    runs, ov, lst = build(tmp_path)
    j = json.loads((runs / "stock/dev/a.json").read_text())
    (runs / "stock/dev/a.json").write_text(json.dumps({**j, "git_commit": "zzz"}))
    with pytest.raises(ValueError, match="mix git_commit"):
        score(runs, ov, lst, ["dev"], "stock")


def test_gt_mask_source_raises(tmp_path):
    runs, ov, lst = build(tmp_path, meta={"stock": {"mask_source": "gt"}})
    with pytest.raises(ValueError, match="mask_source"):
        score(runs, ov, lst, ["dev"], "stock")


def test_v5_needs_valid_freeze_marker(tmp_path):
    runs, ov, lst = build(tmp_path, sets=("v5h",))
    with pytest.raises(ValueError, match="freeze marker"):
        score(runs, ov, lst, ["v5h"], "stock")                               # no marker
    mk = tmp_path / "FREEZE.json"
    mk.write_text(json.dumps({"commit": "other", "adapter_sha256": "aa"}))
    with pytest.raises(ValueError, match="commit"):
        score(runs, ov, lst, ["v5h"], "stock", freeze=mk)                    # wrong commit
    mk.write_text(json.dumps({"commit": "c0ffee", "adapter_sha256": "aa"}))
    assert score(runs, ov, lst, ["v5h"], "stock", freeze=mk)["stock"]["n_gt"] == 9      # valid marker


def test_v5_lora_adapter_sha_must_match(tmp_path):
    runs, ov, lst = build(tmp_path, arms=("lora",), sets=("v5h",), meta={"lora": {"adapter_sha256": "bb"}})
    mk = tmp_path / "FREEZE.json"
    mk.write_text(json.dumps({"commit": "c0ffee", "adapter_sha256": "aa"}))
    with pytest.raises(ValueError, match="adapter_sha256"):
        score(runs, ov, lst, ["v5h"], "lora", freeze=mk)
    mk.write_text(json.dumps({"commit": "c0ffee", "adapter_sha256": "bb"}))
    score(runs, ov, lst, ["v5h"], "lora", freeze=mk)


def test_check_freeze_missing_file(tmp_path):
    with pytest.raises(ValueError):
        check_freeze(tmp_path / "nope.json", "c", None)


def test_lora_arm_needs_adapter_sha(tmp_path):
    runs, ov, lst = build(tmp_path, arms=("lora",), meta={"lora": {"adapter_sha256": None}})
    with pytest.raises(ValueError, match="adapter_sha256"):
        score(runs, ov, lst, ["dev"], "lora")
    runs, ov, lst = build(tmp_path / "s", arms=("stock",), meta={"stock": {"adapter_sha256": "ad"}})
    with pytest.raises(ValueError, match="adapter_sha256"):
        score(runs, ov, lst, ["dev"], "stock")
