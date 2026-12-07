"""pipeline/tools/c2_log_audit.py: the check of what the logs of the CONFIRM-2 run may show (8.2 item 3): clean logs pass, every planted kind of forbidden content is found, and the report never echoes a line."""
from __future__ import annotations

import pytest

from tools import c2_log_audit as A

CLEAN = """2026-12-08T09:00:00-06:00 c2tv start kind run root main task 3/40 host n01 job 7001_3 code 4133ae32 python 3.12.0 numpy 2.0.0 mem 12288M cpus 2
cmd: python -u -m eval.c2_threevol run --seal /x/SEAL2.json --root /x/main --name main --base /x --tv-base /y --variant iphone_v2 --shard 3 --nshards 40
cell s996000 FROZEN1/T2: status ok, kept items 4, items with a name 3, wall 41s
2026-12-08T09:20:00-06:00 c2tv end kind run root main task 3/40 job 7001_3 rc=0 wall 1200s
RESULT=ALL_COMPLETED jobs_not_completed=0 gpu_partitions=gpu_h200=17 gpu_pin=gpu_h200:ok
7001_3|frz_c2_tv_run_main|day|node01|COMPLETED|0:0|00:20:00|1200|billing=2,cpu=2,mem=12G,node=1
"""


def rules(text, names=("rice", "salad")):
    return {r for _, r in A.audit_text(text, names)}


def test_a_log_with_status_wall_time_and_counts_only_is_clean():
    assert A.audit_text(CLEAN, ["rice", "salad"]) == []


@pytest.mark.parametrize("name", list(A.CAP_NAMES))
def test_every_name_of_the_cap_class_is_found_in_any_case(name):
    assert "name" in rules(f"cell s996000 named {name} here") and "name" in rules(f"CELL {name.upper()}")


@pytest.mark.parametrize("line,rule", [("rice: 12", "count_by_name"), ("kept rice=12", "count_by_name"), ("rice 12", "count_by_name"), ("12 salad", "count_by_name"), ("{'noodles': 3, 'soup bowl': 9}", "count_by_name"),
                                       ("tortilla chips: 4", "count_by_name"), ("a salad", "name"), ("volume 123.4 ml", "volume"), ("V_STOCK=55.1", "volume"), ("12 cm3", "volume"), ("kcal 250", "calorie"),
                                       ("total 250 calories", "calorie"), ("APE 12.3", "error"), ("median error 17.8", "error"), ("signed item error -5", "error")])
def test_every_planted_kind_of_forbidden_content_is_found(line, rule):
    assert rule in rules(CLEAN + line + "\n"), line
    hits = A.audit_text(CLEAN + line + "\n", ["rice", "salad"])
    assert all(n == len(CLEAN.splitlines()) + 1 for n, _ in hits)                 # only the planted line is reported


def test_a_name_in_the_names_list_is_found_and_one_outside_the_list_is_not():
    assert rules("a rice bowl", names=("rice",)) == {"name"} and rules("a rice bowl", names=()) == set()


def test_the_command_line_reads_files_and_directories_skips_binary_files_and_never_echoes_content(tmp_path, capsys):
    d = tmp_path / "logs"
    (d / "sub").mkdir(parents=True)
    (d / "a.out").write_text(CLEAN)
    (d / "sub" / "b.out").write_text(CLEAN + "tortilla chips: 4\n")
    (d / "sub" / "c.bin").write_bytes(b"\0\0 tortilla chips: 4")
    (tmp_path / "names.txt").write_text("# the table\nrice\n\n")
    assert A.main([str(d / "a.out")]) == 0
    capsys.readouterr()
    assert A.main([str(d), "--names", str(tmp_path / "names.txt")]) == 1
    out = capsys.readouterr().out
    assert "b.out:7: name" in out and "b.out:7: count_by_name" in out and "c.bin" not in out and "tortilla" not in out and "1 finding" not in out and "2 finding(s)" in out
    assert A.main([str(tmp_path / "missing")]) == 2


# ---- version 6: the class of the cap has exactly the names of the text (a test over the module's own list cannot notice a name that was dropped from it)
def test_the_class_of_the_cap_has_exactly_the_five_names_of_the_text():
    assert tuple(A.CAP_NAMES) == ("crisps", "potato chips", "potato crisps", "taco shell", "tortilla chips")


@pytest.mark.parametrize("name", ["crisps", "potato chips", "potato crisps", "taco shell", "tortilla chips"])
def test_each_of_the_five_names_of_the_cap_class_is_found_wherever_it_stands(name):
    assert "name" in rules(f"cell s996000 named {name} here") and "name" in rules(f"CELL {name.upper()}")


# ---- final text, 8.2 item 3: the ids of failing plates and which comparison failed, the keys and identity flags of their rows, the scheduler's record of a job; everything else stays found
PERMITTED_LINES = [
    "stage 1 root main: FAIL plates s996012, s996031; comparison failed: median error of R0 differs from the published one",
    "plate s996012: comparison v_stock differs from V_hat",
    "plate s996012: comparison kcal of T2(C1) failed",
    "item s996012 gid 3: identity_pass=false; v_stock differs from V_hat",
    "row s996012 chain_item_id 7 identity_conflict=true identity_pass=False inputs_ok=1",
    "item s996012 gid 3: identity_pass=0 carve_available=1 inputs_ok=1; v_stock differs from V_hat",      # an identity flag in its numeric form next to a volume word: only the flag shape keeps this line clean
    "7001_3|frz_c2_tv_run_main|day|node01|TIMEOUT|0:15|05:00:00|18000|billing=2,cpu=2,mem=12G,node=1",
    "7002|frz_c2_arms|day|node07|NODE_FAIL|0:0|00:41:12|2472|billing=8,cpu=8,mem=64G,node=1",
]


@pytest.mark.parametrize("line", PERMITTED_LINES)
def test_the_lines_that_the_final_text_allows_are_clean(line):
    assert A.audit_text(CLEAN + line + "\n", ["rice", "salad"]) == []


@pytest.mark.parametrize("line,rule", [
    ("plate s996012: comparison v_stock 123.4 ml differs", "volume"), ("plate s996012: comparison failed, kcal 250", "calorie"), ("plate s996012 gid 3: APE 12.3", "error"),
    ("row s996012 gid 3 identity_pass=false volume 55.1", "volume"), ("plate s996012: rice 12", "count_by_name"), ("plate s996012: a salad", "name"),
    ("R0 volume 123.4", "volume"), ("T2(C1) median error 17.8", "error"), ("gid 123.4 volume", "volume"), ("volume s9960123", "volume"), ("volume s99601", "volume"),
    ("stage 1: s996012 R0 v_stock=55.1", "volume"), ("identity_pass=0.5 volume", "volume"), ("identity_conflict=12 volume", "volume"), ("chain_item_id 7.25 kcal", "calorie"),
])
def test_a_value_next_to_an_allowed_shape_is_still_found(line, rule):
    assert rule in rules(CLEAN + line + "\n"), line
    assert all(n == len(CLEAN.splitlines()) + 1 for n, _ in A.audit_text(CLEAN + line + "\n", ["rice", "salad"]))


def test_the_text_of_the_audit_lists_exactly_the_allowed_classes():
    d = A.__doc__
    for phrase in ("the ids of failing plates and which comparison failed", "the keys and identity flags of their rows", "the scheduler's record of a job (state, node, times)", "the exit status, the wall time"):
        assert phrase in d, phrase
