"""Task 3 preparation: v6 gate in seg_upgrade_eval.sbatch, compare under the freeze marker, and the mechanical verdict."""
import json
import pathlib
import subprocess

import pytest

from eval.seg_upgrade.compare import compare
from eval.seg_upgrade.verdict import verdict
from tests.test_seg_upgrade import _asym
from tests.test_sam3_lora_score import small_boot  # noqa: F401

SB = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "bouchet" / "seg_upgrade_eval.sbatch"


def test_sbatch_v5_is_spent(tmp_path):
    (tmp_path / "COMMIT").write_text("abc\n")
    r = subprocess.run(["bash", str(SB)], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "STAGE": "run", "SET": "v5", "CODE": str(tmp_path)})
    assert r.returncode == 2 and "v5 is spent" in r.stdout


def test_sbatch_v6_refuses_overrides():
    s = SB.read_text()
    assert "LISTF" in s[s.index("v6 runs take no overrides") - 400:s.index("v6 runs take no overrides")] and "exit 4" in s[s.index("v6 runs take no overrides"):][:80]
    assert s.index("v6 runs take no overrides") < s.index("mkdir -p $R/runs")


def test_sbatch_v6_gate_text():
    s = SB.read_text()
    gate = s[s.index('if [ "$SET" = v6 ]'):s.index("R=$SROOT/$SET")]
    assert "exit 4" in gate and "--set v6h" in gate and "--adapter" in gate and "FREEZE_MARKER" in gate
    assert s.index("exit 4") < s.index("mkdir -p $R/runs")                     # gate before any output is written
    assert "splits/v6.txt" in s and "SETS=v6h" in s
    assert sum("--freeze" in ln for ln in s.splitlines() if not ln.lstrip().startswith("#")) == 1 and "$FREEZE_ARG" in s                      # --freeze only through the variable set by the gate
    assert s.index("FREEZE_ARG=\"--freeze") > s.index("--set v6h")              # assigned only after the check
    assert "--look" not in s


def test_compare_v6h_needs_marker(tmp_path):
    runs, ov, lst = _asym(tmp_path)
    for arm in "AB":                                                            # relabel the fixture as v6h rows
        (runs / arm / "v6h").mkdir()
        for f in (runs / arm / "dev").glob("*.json"):
            f.rename(runs / arm / "v6h" / f.name)
        (ov / arm / "v6h").mkdir()
        for f in (ov / arm / "dev").glob("*.json"):
            f.rename(ov / arm / "v6h" / f.name)
    lst.write_text("".join(f"v6h\t/x/{c}\n" for c in "abc"))
    with pytest.raises(ValueError, match="freeze marker"):
        compare(runs, ov, lst, ["v6h"], "A", "B")
    mk = tmp_path / "F.json"
    mk.write_text(json.dumps({"commit": "c0ffee", "adapter_sha256": "aa", "set": "v6h"}))
    r = compare(runs, ov, lst, ["v6h"], "A", "B", mk)                           # stock arms: commit + set only
    for k in ("own_item_rate_diff", "paired_median_diff", "mean_capped_diff", "bootstrap", "meta", "dish_total_median", "dish_total_median_ci", "sets"):
        assert k in r
    assert r["dish_total_median"]["diff"] == pytest.approx(r["dish_total_median"]["B"] - r["dish_total_median"]["A"])
    assert {"git_commit", "replay_commit", "combine_commit", "pipeline_version", "numerics", "weights_sha256", "adapter_sha256"} <= set(r["meta"]["B"])
    assert r["bootstrap"]["seed"] == 0
    mk.write_text(json.dumps({"commit": "c0ffee", "adapter_sha256": "aa"}))     # v5-style marker
    with pytest.raises(ValueError, match="not 'v6h'"):
        compare(runs, ov, lst, ["v6h"], "A", "B", mk)


# ---------------------------------------------------------------- verdict
def cmp_(arm, ref, own_lo=0.1, med_hi=-1.0, mcd_hi=1.0, extra=0.0, dish=0.0, sets=("v6h",), prov=None):
    pv = {"git_commit": "g", "replay_commit": "r", "pipeline_version": "p", **(prov or {})}
    return {"arm": arm, "ref": ref, "sets": list(sets), "meta": {arm: dict(pv), ref: dict(pv)}, "own_item_rate_diff": [own_lo + 0.1, own_lo, own_lo + 0.2], "paired_median_diff": [med_hi - 1, med_hi - 2, med_hi],
            "mean_capped_diff": [mcd_hi - 1, mcd_hi - 2, mcd_hi], "extra_items_per_scene": {ref: 1.0, arm: 1.0 + extra, "diff": [extra, extra - 1, extra + 1]},
            "dish_total_median": {ref: 10.0, arm: 10.0 + dish, "diff": dish}}


def test_outcome_cand():
    v = verdict(cmp_("C1", "C0"), cmp_("C4", "C1"), "C4")
    assert v["test_A"]["pass"] and v["test_B"]["pass"] and not v["test_B"]["descriptive"] and v["adopt"] == "C4"


def test_outcome_c1():
    assert verdict(cmp_("C1", "C0"), cmp_("C4", "C1", own_lo=-0.01), "C4")["adopt"] == "C1"       # B fails
    v = verdict(cmp_("C1", "C0"), None, None)
    assert v["adopt"] == "C1" and v["test_B"] is None                                                 # CAND = C1


def test_outcome_c0_and_b_descriptive():
    v = verdict(cmp_("C1", "C0", med_hi=0.5), cmp_("C4", "C1"), "C4")                                  # A(b) fails, B would pass
    assert v["adopt"] == "C0" and v["test_B"]["pass"] and v["test_B"]["descriptive"] is True
    assert verdict(cmp_("C1", "C0", med_hi=0.5), None, None)["adopt"] == "C0"


@pytest.mark.parametrize("kw,passes", [
    ({"own_lo": 0.0}, False), ({"own_lo": 1e-12}, True),             # strict >
    ({"med_hi": 0.0}, False), ({"med_hi": -1e-12}, True),            # strict <
    ({"extra": 0.25}, True), ({"extra": 0.2500001}, False),          # <= passes at equality
    ({"dish": 1.0}, True), ({"dish": 1.0000001}, False)])
def test_ties_test_a(kw, passes):
    assert verdict(cmp_("C1", "C0", **kw), None, None)["test_A"]["pass"] is passes


@pytest.mark.parametrize("kw,passes", [
    ({"own_lo": 0.0}, False), ({"mcd_hi": 2.0}, False), ({"mcd_hi": 1.9999999}, True),
    ({"extra": 0.25}, True), ({"extra": 0.26}, False), ({"dish": 1.0}, True), ({"dish": 1.01}, False)])
def test_ties_test_b(kw, passes):
    assert verdict(cmp_("C1", "C0"), cmp_("C4", "C1", **kw), "C4")["test_B"]["pass"] is passes


def test_missing_or_nan_fails_and_units():
    c = cmp_("C1", "C0")
    c["own_item_rate_diff"] = [0.1, float("nan"), 0.3]
    assert not verdict(c, None, None)["test_A"]["pass"]
    del c["dish_total_median"]
    assert not verdict(cmp_("C1", "C0") | {"dish_total_median": {}}, None, None)["test_A"]["pass"]
    v = verdict(cmp_("C1", "C0"), None, None)
    assert "fraction" in v["units"]
    # own-item rate as emitted by compare is a fraction: a 5-point gain (+0.05) with lo95 0.01 passes, a percent-style 1.0 is not special
    assert verdict(cmp_("C1", "C0", own_lo=0.01), None, None)["test_A"]["pass"]


def test_identity_checks():
    swapped = cmp_("C0", "C1")
    with pytest.raises(ValueError, match="swapped"):
        verdict(swapped, None, None)
    with pytest.raises(ValueError, match="arm='C4' ref='C1'"):
        verdict(cmp_("C1", "C0"), cmp_("C4", "C0"), "C4")                  # B with ref C0
    with pytest.raises(ValueError, match="arm='C3'"):
        verdict(cmp_("C1", "C0"), cmp_("C3", "C1"), "C4")                  # arm differs from --cand
    with pytest.raises(ValueError, match="--cand"):
        verdict(cmp_("C1", "C0"), cmp_("C4", "C1"), None)                  # --b needs --cand


def test_cand_without_b_raises():
    with pytest.raises(ValueError, match="needs the CAND-vs-C1 file"):
        verdict(cmp_("C1", "C0"), None, "C4")
    assert verdict(cmp_("C1", "C0"), None, "C1")["adopt"] == "C1"


def test_sets_and_confirmatory():
    with pytest.raises(ValueError, match="sets"):
        verdict(cmp_("C1", "C0", sets=("gtrain",)), None, None)             # dev file must not give a v6 verdict
    with pytest.raises(ValueError, match="sets"):
        verdict(cmp_("C1", "C0"), cmp_("C4", "C1", sets=("gtrain",)), "C4")
    v = verdict(cmp_("C1", "C0"), None, None)
    assert v["confirmatory"] is True and v["sets"] == ["v6h"]
    d = verdict(cmp_("C1", "C0", sets=("gtrain", "gval")), None, None, ["gtrain", "gval"])
    assert d["confirmatory"] is False and d["sets"] == ["gtrain", "gval"]


def test_provenance_must_match():
    with pytest.raises(ValueError, match="differ in provenance"):
        verdict(cmp_("C1", "C0"), cmp_("C4", "C1", prov={"replay_commit": "other"}), "C4")
    a = cmp_("C1", "C0")
    a["meta"]["C0"]["pipeline_version"] = "q"
    with pytest.raises(ValueError, match="pipeline_version"):
        verdict(a, None, None)
    a = cmp_("C1", "C0")
    del a["meta"]["C1"]["git_commit"]
    with pytest.raises(ValueError, match="git_commit"):
        verdict(a, None, None)


def test_nonfinite_fails():
    for bad in (float("inf"), float("-inf"), float("nan")):
        c = cmp_("C1", "C0")
        c["extra_items_per_scene"]["diff"][0] = bad
        assert not verdict(c, None, None)["test_A"]["pass"]
        c = cmp_("C1", "C0")
        c["paired_median_diff"][2] = bad
        assert not verdict(c, None, None)["test_A"]["pass"]


def test_dry_run_compare_to_verdict_schema(tmp_path):
    """Real compare.py output (asymmetric fixture relabelled v6h, valid marker) is accepted by verdict.py: key names between the two scripts are tested, not read."""
    runs, ov, lst = _asym(tmp_path)
    for arm in "AB":
        (runs / arm / "v6h").mkdir()
        (ov / arm / "v6h").mkdir()
        for root in (runs, ov):
            for f in (root / arm / "dev").glob("*.json"):
                f.rename(root / arm / "v6h" / f.name)
    lst.write_text("".join(f"v6h\t/x/{c}\n" for c in "abc"))
    mk = tmp_path / "F.json"
    mk.write_text(json.dumps({"commit": "c0ffee", "adapter_sha256": "aa", "set": "v6h"}))
    # fixture arms are called A and B: build files that carry the C-names the verdict requires, from the real compare output
    r = compare(runs, ov, lst, ["v6h"], "A", "B", mk)
    def rename(j, new_arm, new_ref):
        txt = json.dumps(j).replace('"B"', json.dumps(new_arm)).replace('"A"', json.dumps(new_ref))
        return json.loads(txt)
    ca = rename(r, "C1", "C0")
    assert ca["arm"] == "C1" and ca["ref"] == "C0" and ca["sets"] == ["v6h"]
    v = verdict(ca, None, None)
    assert v["confirmatory"] and v["provenance"]["replay_commit"] == "rc0ffee"
    assert [c["value"] is not None for c in v["test_A"]["conditions"]] == [True] * 4
    assert v["test_A"]["conditions"][0]["value"] == ca["own_item_rate_diff"][1]
    cb = rename(compare(runs, ov, lst, ["v6h"], "B", "A", mk), "C1", "C4")   # ref B -> C1, arm A -> C4
    assert verdict(ca, cb, "C4")["test_B"]["conditions"][1]["value"] == cb["mean_capped_diff"][2]
