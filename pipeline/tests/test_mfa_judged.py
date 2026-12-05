"""eval.mfa_judged: the judged name levels of the MF3D arms (track MAIN/mf3d-arms).  A synthetic cache (runs j1a / j2 of a temporary judges.json, never the committed files), synthetic rows of nine arms
over five DEV scenes in four categories: the five levels and their outcome classes, the intervals as the scorer's boot1 draws them with the category as the cluster, the identity check against a
category-clustered summary.json (refused when it differs: nothing written), a missing verdict (nothing defaulted), a TEST scene (refused), no key read; and, when the committed files are present, the run
of the real arms: the identity check against results/mf3d/arms/cat/summary.json and the committed levels.json rebuilt.  The request audit (what a paid call sent) on a synthetic request cache and ledger:
a clean call passes; a path-like name, a second message, an extra field, another rubric, a missing or a repeated pair each fail."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import frozen_score as FS  # noqa: E402
from eval import mfa_judged as MJ  # noqa: E402
from eval import name_judge as NJ  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SPLIT_ROWS = [("apple", "o1", "s998000", "DEV"), ("apple", "o2", "s998001", "DEV"), ("bread", "o3", "s998002", "DEV"), ("cheese", "o4", "s998003", "DEV"), ("grape", "o5", "s998004", "DEV"),
              ("melon", "o6", "s998005", "TEST")]
TRUE = {"s998000": "apple", "s998001": "apple", "s998002": "bread", "s998003": "cheese", "s998004": "grape"}
# arm -> {scene: (given name, found, exact, price)}
GIVEN = {"BASE": {"s998000": ("apple", 1, 1, 1), "s998001": ("apple pie", 1, 0, 0), "s998002": ("toast", 1, 0, 0), "s998003": ("butter", 1, 0, 1), "s998004": ("raisin", 1, 0, 0)},
         "CAP": {"s998000": ("apple", 1, 1, 1), "s998001": ("apple", 1, 1, 1), "s998002": ("bread", 1, 1, 1), "s998003": ("butter", 1, 0, 1), "s998004": ("raisin", 1, 0, 0)},
         "SEG": {"s998000": ("apple", 1, 1, 1), "s998001": ("apple", 1, 1, 1), "s998002": ("bread", 1, 1, 1), "s998003": ("butter", 1, 0, 1), "s998004": ("raisin", 1, 0, 0)},
         "FROZEN1": {"s998000": ("apple", 1, 1, 1), "s998001": ("apple", 1, 1, 1), "s998002": ("bread", 1, 1, 1), "s998003": ("cheddar cheese", 1, 0, 1), "s998004": ("", 0, 0, 0)},
         "NAM8": {"s998000": ("apple", 1, 1, 1), "s998001": ("apple", 1, 1, 1), "s998002": ("bread", 1, 1, 1), "s998003": ("cheese", 1, 1, 1), "s998004": ("raisin", 1, 0, 0)}}
for oracle in MJ.ORACLE:
    GIVEN[oracle] = {s: (t, 1, 1, 1) for s, t in TRUE.items()}
# (reference, predicted) -> (relation of J1, relation of J2)
VERDICTS = {("apple", "apple pie"): ("narrower", "different"), ("bread", "toast"): ("same", "same"), ("cheese", "butter"): ("different", "different"), ("grape", "raisin"): ("broader", "broader"),
            ("cheese", "cheddar cheese"): ("narrower", "narrower")}


def rec(run, ref, pred, rel, model):
    return dict(ref=ref, pred=pred, relation=rel, confidence="high", model=model, req_model=model, rubric=NJ.RUBRIC_HASH, run=run)


def role(run, model, seed):
    return dict(effort="low", model=model, models_returned=[model], pairs=len(VERDICTS), rubric=NJ.RUBRIC_HASH, run=run, seed=seed)


@pytest.fixture()
def world(tmp_path, monkeypatch):
    """A synthetic committed cache, rows, split and category-clustered summary in tmp_path; the real cache, judges.json and key file are unreachable (a key read fails the test)."""
    def no_key(*a, **k):
        raise AssertionError("the key was read")
    monkeypatch.setattr(NJ, "load_key", no_key)
    monkeypatch.setattr(NJ, "JUDGES", tmp_path / "judges.json")
    monkeypatch.setattr(NJ, "JUDG", tmp_path / "judgments.jsonl")
    monkeypatch.setattr(NJ, "KEY_FILE", str(tmp_path / "no_such_key.env"))
    lines = []
    for (ref, pred), (r1, r2) in VERDICTS.items():
        lines += [rec("j1a", ref, pred, r1, "gpt-6-luna"), rec("j2", ref, pred, r2, "gpt-6.2-sol")]
    NJ.JUDG.write_text("".join(json.dumps(x) + "\n" for x in lines))
    NJ.JUDGES.write_text(json.dumps({"J1": role("j1a", "gpt-6-luna", 1), "J2": role("j2", "gpt-6.2-sol", 3)}, indent=1, sort_keys=True))
    src = tmp_path / "src"
    (src / "cat").mkdir(parents=True)
    rows = [{"arm": arm, "scene": s, "gid": 1, "true_name": TRUE[s], "found": f, "pred_name": g, "exact": e, "price": p} for arm, d in GIVEN.items() for s, (g, f, e, p) in d.items()]
    with open(src / "rows_items.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    split = tmp_path / "split.tsv"
    split.write_text("category\tobject\tscene_id\tsplit\n" + "".join("\t".join(r) + "\n" for r in SPLIT_ROWS))
    summary = write_cat_summary(src)
    return {"src": src, "split": split, "summary": summary, "tmp": tmp_path}


def write_cat_summary(src: Path, shift: float = 0.0) -> Path:
    """What the scorer's summary.json of the category-relabelled rows holds for these fields (FS.boot1 on the exact / price vectors, the category as the cluster); `shift` falsifies one point."""
    cat = {t[2]: t[0] for t in SPLIT_ROWS}
    rows = list(csv.DictReader(open(src / "rows_items.csv")))
    out = {"absolute": {}}
    for arm in {r["arm"] for r in rows}:
        it = sorted((r for r in rows if r["arm"] == arm), key=lambda r: r["scene"])
        lab = [cat[r["scene"]] for r in it]
        ex, pr = FS.boot1(np.array([float(r["exact"]) for r in it]), lab, np.mean, 200), FS.boot1(np.array([float(r["price"]) for r in it]), lab, np.mean, 200)
        out["absolute"][arm] = {"rnri_exact": [ex[0] + shift, ex[1], ex[2]], "rnri_price": list(pr), "n_items": len(it), "n_scenes": len(set(lab))}
    p = src / "cat" / "summary.json"
    p.write_text(json.dumps(out))
    return p


# ------------------------------------------------------------------------------------------------------------------ levels, outcomes, intervals
def test_levels_outcomes_and_intervals_of_the_synthetic_arms(world):
    res = MJ.build(world["src"], world["split"], 200)
    assert res["n_items"] == 5 and res["n_clusters"] == 4 and res["checks"]["identity"]["ok"]
    b, f = res["arms"]["BASE"], res["arms"]["FROZEN1"]
    # BASE: exact 1, price 2 (apple, butter), J1 ok = exact + apple pie + toast + raisin, J2 = exact + toast + raisin, both = exact + toast + raisin
    assert b["counts"] == {"exact": 1, "price": 2, "judge_j1": 4, "judge_j2": 3, "both_ok": 3}
    assert b["outcomes"] == {"exact": 1, "both_same": 1, "both_other": 1, "one": 1, "none": 1, "missed": 0}
    assert b["price_vs_both"] == {"price1_both1": 1, "price1_both0": 1, "price0_both1": 2, "price0_both0": 1}      # the price level and the judge levels are not nested
    # FROZEN1: three exact, cheddar cheese accepted by both (narrower), the last scene missed (wrong at every level)
    assert f["counts"] == {"exact": 3, "price": 4, "judge_j1": 4, "judge_j2": 4, "both_ok": 4}
    assert f["outcomes"] == {"exact": 3, "both_same": 0, "both_other": 1, "one": 0, "none": 0, "missed": 1}
    for arm in MJ.ORACLE:
        assert res["arms"][arm]["counts"] == {lv: 5 for lv in MJ.LEVELS}
    labels = ["apple", "apple", "bread", "cheese", "grape"]
    want = FS.boot1(np.array([1.0, 0, 0, 0, 0]), labels, np.mean, 200)
    assert res["arms"]["BASE"]["share"]["exact"] == pytest.approx(list(want), abs=1e-12)
    want = FS.boot1(np.array([1.0, 1, 1, 1, 0]), labels, np.mean, 200)
    assert res["arms"]["FROZEN1"]["share"]["both_ok"] == pytest.approx(list(want), abs=1e-12)
    for arm in MJ.AUTO:                                                                        # point inside its own interval; ends in [0, 1]
        for lv in MJ.LEVELS:
            p, lo, hi = res["arms"][arm]["share"][lv]
            assert 0 <= lo <= p <= hi <= 1
            assert res["arms"][arm]["counts"][lv] / 5 == pytest.approx(p)


def test_pair_tables_list_the_rejected_and_the_split_pairs(world):
    res = MJ.build(world["src"], world["split"], 50)
    assert res["arms"]["BASE"]["rejected_pairs"] == [{"true": "cheese", "pred": "butter", "items": 1, "price_items": 1, "J1": "different", "J2": "different", "scenes": ["s998003"]}]
    assert res["arms"]["BASE"]["split_pairs"] == [{"true": "apple", "pred": "apple pie", "items": 1, "price_items": 0, "J1": "narrower", "J2": "different", "scenes": ["s998001"]}]
    assert res["arms"]["CAP"]["rejected_pairs"][0]["items"] == 1 and res["arms"]["FROZEN1"]["rejected_pairs"] == [] and res["arms"]["FROZEN1"]["split_pairs"] == []
    md = MJ.levels_md(res, "BASE")
    assert "n = 5 scored items in 4 food categories" in md and "| 1 | cheese | butter | different | different | 1 |" in md and "| FROZEN1 | 5 | 4 |" in md
    assert "BASE: the name pairs that both judges reject" in md and "BASE: the pairs the judges split" in md
    assert "BASE: the names both judges accept although they are not exact (2 items, 2 pairs" in md and "| 1 | bread | toast | same | same | 0 |" in md
    assert [(p["true"], p["pred"]) for p in res["arms"]["BASE"]["accepted_pairs"]] == [("bread", "toast"), ("grape", "raisin")]
    for arm in MJ.AUTO:                                                                        # the three pair lists partition the items that are not exact; the classes add up to the items
        a = res["arms"][arm]
        o = a["outcomes"]
        assert sum(p["items"] for p in a["rejected_pairs"]) == o["none"] and sum(p["items"] for p in a["split_pairs"]) == o["one"]
        assert sum(p["items"] for p in a["accepted_pairs"]) == o["both_same"] + o["both_other"]
        assert sum(o.values()) == a["n_items"] == 5
        assert a["n_items"] - o["exact"] - o["missed"] == sum(p["items"] for k in ("rejected_pairs", "split_pairs", "accepted_pairs") for p in a[k])


def test_a_repeated_pair_is_counted_per_item(world):
    rows = list(csv.DictReader(open(world["src"] / "rows_items.csv")))
    for r in rows:                                                                               # CAP: both apple scenes get the same wrong pair
        if r["arm"] == "CAP" and r["scene"] in ("s998000", "s998001"):
            r.update(pred_name="apple pie", exact=0, price=0)
    with open(world["src"] / "rows_items.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    write_cat_summary(world["src"])
    res = MJ.build(world["src"], world["split"], 50)
    sp = res["arms"]["CAP"]["split_pairs"]
    assert sp[0]["true"] == "apple" and sp[0]["pred"] == "apple pie" and sp[0]["items"] == 2 and sp[0]["scenes"] == ["s998000", "s998001"]


# ------------------------------------------------------------------------------------------------------------------ refusals
def test_main_writes_the_files_and_the_identity_check_stops_a_wrong_summary(world, capsys):
    out = world["tmp"] / "out"
    assert MJ.main(["levels", "--src", str(world["src"]), "--split", str(world["split"]), "--out", str(out), "--boot", "200"]) == 0
    assert json.loads((out / "levels.json").read_text())["checks"]["identity"]["ok"] and (out / "levels.md").read_text().startswith("Name levels")
    bad = world["tmp"] / "out_bad"
    write_cat_summary(world["src"], shift=0.01)
    assert MJ.main(["levels", "--src", str(world["src"]), "--split", str(world["split"]), "--out", str(bad), "--boot", "200"]) == 1
    assert not bad.exists() and "identity check failed" in capsys.readouterr().out


def test_a_missing_verdict_stops_and_nothing_is_defaulted_or_written(world, capsys):
    lines = [ln for ln in NJ.JUDG.read_text().splitlines() if not ('"cheddar cheese"' in ln and '"run": "j2"' in ln)]
    NJ.JUDG.write_text("\n".join(lines) + "\n")
    out = world["tmp"] / "out"
    assert MJ.main(["levels", "--src", str(world["src"]), "--split", str(world["split"]), "--out", str(out), "--boot", "50"]) == 1
    assert not out.exists() and "verdict is missing" in capsys.readouterr().out


def test_a_scene_of_a_test_category_is_refused(world):
    rows = list(csv.DictReader(open(world["src"] / "rows_items.csv")))
    rows.append({**rows[0], "scene": "s998005"})
    with open(world["src"] / "rows_items.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(SystemExit, match="not a DEV scene"):
        MJ.build(world["src"], world["split"], 50)


def test_missing_arm_is_refused(world):
    rows = [r for r in csv.DictReader(open(world["src"] / "rows_items.csv")) if r["arm"] != "NAM8"]
    with open(world["src"] / "rows_items.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(SystemExit, match="NAM8"):
        MJ.build(world["src"], world["split"], 50)


# ------------------------------------------------------------------------------------------------------------------ the request audit
SENT = [("apple", "apple pie"), ("bread", "toast"), ("cheese", "butter")]


def make_cache(tmp: Path, models=("gpt-6-luna", "gpt-6.2-sol"), pairs=SENT, mutate=None) -> tuple[Path, Path]:
    """A request cache and ledger in the layout of name_judge's: <key[:2]>/<key><rest>.json with {"request": ..., "response": ...}, ledger lines with `key` (the first 16 hex digits) and `tag`."""
    cache = tmp / "llm_cache"
    cache.mkdir(parents=True)
    ledger = [{"ts": "2026-12-05T16:30:00+00:00", "key": "0" * 16, "model": "gpt-6-luna", "tag": "nj:other:b0:n1", "usd": 0.0}]          # a line of another run: never audited
    for i, model in enumerate(models):
        user = NJ.user_text(list(pairs))                                                                   # the tool's own builder of the user message
        req = {"model": model, "instructions": NJ.INSTRUCTIONS, "input": [{"role": "user", "content": [{"type": "input_text", "text": user}]}], "messages": [{"role": "user", "content": user}],
               "max_output_tokens": 16000, "reasoning": {"effort": "low"}, "store": False, "text": {"format": {"type": "json_schema"}}}
        if mutate:
            mutate(i, req)
        key = f"{i + 1:016x}"
        (cache / key[:2]).mkdir(exist_ok=True)
        (cache / key[:2] / (key + "ab" * 24 + ".json")).write_text(json.dumps({"key": key, "request": req, "response": {"ignored": True}, "tag": f"nj:nm2-j{i + 1}:b0:n{len(pairs)}"}))
        ledger.append({"ts": "2026-12-05T16:30:0%d+00:00" % i, "key": key, "model": model, "tag": f"nj:nm2-j{i + 1}:b0:n{len(pairs)}", "usd": 0.001})
    (cache / "ledger.jsonl").write_text("".join(json.dumps(x) + "\n" for x in ledger))
    sent = tmp / "pairs_sent.tsv"
    sent.write_text("".join(f"{a}\t{b}\n" for a, b in SENT))
    return cache, sent


def test_audit_passes_a_clean_call_and_ignores_other_ledger_lines(tmp_path):
    cache, sent = make_cache(tmp_path)
    res = MJ.audit_requests(cache, sent)
    assert res["ok"] and len(res["requests"]) == 2 and res["expected_pairs"] == 3
    assert all(q["ok"] and q["pair_lines"] == 3 for q in res["requests"])
    assert res["per_model"] == {"gpt-6-luna": {"pair_lines": 3, "distinct_pairs": 3, "exactly_the_sent_pairs_once": True},
                                "gpt-6.2-sol": {"pair_lines": 3, "distinct_pairs": 3, "exactly_the_sent_pairs_once": True}}
    out = tmp_path / "audit.json"
    assert MJ.main(["requests", "--sent", str(sent), "--cache-dir", str(cache), "--out", str(out)]) == 0 and json.loads(out.read_text())["ok"]


def _breaks(mutate, tmp_path, **kw):
    cache, sent = make_cache(tmp_path, mutate=mutate, **kw)
    return MJ.audit_requests(cache, sent)


def test_audit_fails_a_path_like_name_an_extra_message_an_extra_field_and_another_rubric(tmp_path):
    def path_name(i, req):
        user = req["input"][0]["content"][0]["text"].replace("toast", "/home/x/scene_s998001")           # the name is not a food name any more
        req["input"][0]["content"][0]["text"] = req["messages"][0]["content"] = user
    r = _breaks(path_name, tmp_path / "a")
    assert not r["ok"] and not all(q["checks"]["every_pair_line_is_names_only"] for q in r["requests"])

    def second_message(i, req):
        req["messages"].append({"role": "system", "content": "project: thesis"})
    r = _breaks(second_message, tmp_path / "b")
    assert not r["ok"] and not any(q["checks"]["one_user_message"] for q in r["requests"])

    def extra_field(i, req):
        req["metadata"] = {"scene": "s998001"}
    r = _breaks(extra_field, tmp_path / "c")
    assert not r["ok"] and not any(q["checks"]["only_known_fields"] for q in r["requests"])

    def other_rubric(i, req):
        req["instructions"] = req["instructions"] + " Scene s998001."
    r = _breaks(other_rubric, tmp_path / "d")
    assert not r["ok"] and not any(q["checks"]["rubric_is_the_instructions"] for q in r["requests"])


def test_audit_fails_a_missing_or_repeated_pair_and_a_missing_cache_file(tmp_path):
    r = _breaks(None, tmp_path / "a", pairs=SENT[:2])                                                       # the call sent two of the three pairs of the sent list
    assert not r["ok"] and all(not v["exactly_the_sent_pairs_once"] for v in r["per_model"].values())
    r = _breaks(None, tmp_path / "b", pairs=SENT + [SENT[0]])                                               # a pair twice
    assert not r["ok"] and all(not v["exactly_the_sent_pairs_once"] for v in r["per_model"].values())
    cache, sent = make_cache(tmp_path / "c")
    next((cache / "00").glob("0000000000000001*.json")).unlink()                                            # the cache file of the first audited request is gone
    with pytest.raises(SystemExit, match="cache files"):
        MJ.audit_requests(cache, sent)
    with pytest.raises(SystemExit, match="no ledger line"):
        MJ.audit_requests(cache, sent, tag_prefix="nj:nothing")


# ------------------------------------------------------------------------------------------------------------------ the committed run
ARMS_DIR = ROOT / "results" / "mf3d" / "arms"
HAVE = all((ARMS_DIR / f).exists() for f in ("rows_items.csv", "cat/summary.json", "name_pairs.tsv")) and (ROOT / "results" / "voldial" / "easy_split_v2.tsv").exists()


@pytest.mark.skipif(not HAVE or not (ARMS_DIR / "names_judged" / "levels.json").exists(), reason="the committed arms files or levels.json are not present")
def test_committed_levels_json_is_rebuilt_and_the_identity_check_holds():
    res = MJ.build(ARMS_DIR, ROOT / "results" / "voldial" / "easy_split_v2.tsv", FS.B_DEFAULT)
    assert res["n_items"] == 51 and res["n_clusters"] == 22 and res["checks"]["identity"]["ok"]
    got = json.loads((ARMS_DIR / "names_judged" / "levels.json").read_text())
    assert json.loads(json.dumps(res, default=float)) == got
    assert (ARMS_DIR / "names_judged" / "levels.md").read_text() == MJ.levels_md(res)
