"""c2_seal_mutants: hand-made mutants of pipeline/eval/c2_seal.py (the CONFIRM-2 seal kit, track MAIN/confirm2 kit), each of which must be killed by pipeline/tests/test_c2_seal.py.

    PYTHONPATH=pipeline:. python3 -m tools.c2_seal_mutants [--out results/confirm2/kit/mutants_c2_seal.json] [--only ID,ID] [--check] [--timeout S]

A copy of `pipeline/` is made in a temporary directory ONCE (the working tree is never touched); for every mutant ONE exact source replacement is applied to the copy of the module (the old text must occur; `nth` picks the
occurrence), the test file is run on the copy (`pytest -x`, no bytecode written) and the module is restored.  A mutant is CAUGHT when pytest ends with test failures (exit code 1) and names a failing test; a mutant that makes the
module unimportable (a collection error) is INVALID and counts as not caught; the unmutated copy must pass first.  `--check` only verifies that every old text occurs.  The result file lists every mutant, whether it was caught and the
first failing test; exit code 0 iff every mutant is caught.  The counts are reported as they are.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tools.s3deasy_mutants import REPO, Mutant, copy_tree

SRC = "pipeline/eval/c2_seal.py"
TESTS = ["pipeline/tests/test_c2_seal.py"]


def M(mid: str, desc: str, old: str, new: str, nth: int = 1) -> Mutant:
    return Mutant(mid, desc, SRC, old, new, list(TESTS), nth)


MUTANTS = [
    # ---- argument parsing and id handling
    M("kv_duplicate_allowed", "a repeat root given twice is accepted", '        if k in out:\n            raise SystemExit(f"{what}: {k} given twice")', '        if False:\n            raise SystemExit(f"{what}: {k} given twice")'),
    M("kv_missing_equals_allowed", "NAME without =PATH is accepted", '        if "=" not in it:\n            raise SystemExit(f"{what}: expected NAME=PATH, got {it!r}")', '        if False:\n            raise SystemExit(f"{what}: expected NAME=PATH, got {it!r}")'),
    M("kv_split_on_every_equals", "a path with = in it is cut", '        k, v = it.split("=", 1)', '        k, v = it.split("=")[:2]'),
    M("range_hi_inclusive", "the id one past the range is accepted", "lo <= int(s[1:]) < hi)]", "lo <= int(s[1:]) <= hi)]"),
    M("range_lo_exclusive", "the first id of the range is refused", "lo <= int(s[1:]) < hi)]", "lo < int(s[1:]) < hi)]"),
    M("ids_digest_unsorted", "the scene digest depends on the order of the ids", '    return FS.sha256_text("\\n".join(sorted(ids)) + "\\n")', '    return FS.sha256_text("\\n".join(ids) + "\\n")'),
    M("files_digest_unsorted", "the digest of the file set depends on the insertion order", 'for k in sorted(files))', 'for k in files)'),
    M("qa_digest_unsorted", "the QA digest depends on the order of the scenes", "for s, p in sorted(paths_by_scene.items())", "for s, p in paths_by_scene.items()"),
    M("primary_not_sorted", "the primary scene ids are not sorted", "        ids = sorted(FS.read_ids(path))", "        ids = FS.read_ids(path)"),
    M("primary_empty_allowed", "an empty primary list is accepted", '    if not ids:\n        raise SystemExit(f"{path}: no scene ids")', '    if False:\n        raise SystemExit(f"{path}: no scene ids")'),
    # ---- the summary against the list
    M("summary_missing_scene_ignored", "a listed scene that the summary does not know passes", "            probs.append(f\"{s}: not in the summary's scenes\")\n            continue", "            continue"),
    M("summary_not_primary_ignored", "the summary's in_primary flag is not read", '        if m.get("in_primary") is False:', "        if False:"),
    M("summary_not_all4_ignored", "the summary's all4 flag is not read", '        if m.get("all4") is False:\n            probs.append(f"{s}: the summary says it does not pass', '        if False:\n            probs.append(f"{s}: the summary says it does not pass'),
    M("summary_rep_not_ok_ignored", "the summary's repeat flags are not read", '            if m.get(f"{rep}_ok") is False:', "            if False:"),
    M("summary_larger_primary_ignored", "scenes the summary calls primary but the list lacks pass", '        if extra:\n            probs.append(f"the summary\'s primary scenes', '        if False:\n            probs.append(f"the summary\'s primary scenes'),
    M("e2_summary_capture_filter_dropped", "a repeat failure counts as a capture-1 failure", 'f.get("capture") == "T2+stock" and f.get("class") == "e2_only"}', 'f.get("class") == "e2_only"}'),
    M("e2_summary_class_filter_dropped", "any capture-1 failure counts as an e2_only one", 'f.get("capture") == "T2+stock" and f.get("class") == "e2_only"}', 'f.get("capture") == "T2+stock"}'),
    M("e2_summary_comparison_off", "the e2only list may differ from the summary", "    if want != set(e2):", "    if False:"),
    M("e2_summary_list_type_not_checked", "a summary whose failures are not a list is read as an empty list", "    if not isinstance(fails, list):", "    if False:"),
    M("s9_flag_missing_counts", "a scene without the all4 flag is an s9 scene", '    out = sorted(s for s, m in sc.items() if m.get("all4") is False)', '    out = sorted(s for s, m in sc.items() if m.get("all4") is not True)'),
    M("s9_primary_overlap_ignored", "an s9 scene may be a primary scene", '    if inter:\n        raise SystemExit(f"scenes flagged not-all4', '    if False:\n        raise SystemExit(f"scenes flagged not-all4'),
    # ---- the plan: checks of every capture
    M("underpowered_includes_equal", "N equal to the minimum is called underpowered", '"underpowered": n < a.min_n, "problems"', '"underpowered": n <= a.min_n, "problems"'),
    M("main_stock_check_off", "the stock scans of the primary scenes are not checked", '        for p in FS.check_scan(layout.scan("stock", s), FS.N_STOCK):\n            add(s, f"stock: {p}")', '        for p in []:\n            add(s, f"stock: {p}")'),
    M("main_t2_frame_count_wrong", "capture 1 is checked for 24 frames", 'FS.check_scan(layout.scan("T2", s), FS.N_T2):\n            add(s, f"t2: {p}")', 'FS.check_scan(layout.scan("T2", s), FS.N_STOCK):\n            add(s, f"t2: {p}")'),
    M("main_qa_check_off", "the QA records of the primary scenes are not read", '            for p in FS.check_qa(layout.qa_dir, s):\n                add(s, f"qa: {p}")', '            for p in []:\n                add(s, f"qa: {p}")'),
    M("rep_ok_filter_inverted", "the repeat root holds the scenes NOT in its ok list", "rids = [s for s in ids if ok is None or s in ok]", "rids = [s for s in ids if ok is None or s not in ok]"),
    M("rep_incomplete_not_refused", "a repeat root with fewer scenes than the primary list passes", "        if len(rids) != n and not a.allow_partial_repeats:", "        if False:"),
    M("rep_partial_flag_ignored", "allow-partial-repeats does nothing", "        if len(rids) != n and not a.allow_partial_repeats:", "        if len(rids) != n:"),
    M("rep_scan_check_off", "the repeat scans are not checked", '            for p in FS.check_scan(layout.scan(rep, s), FS.N_T2):\n                add(s, f"{rep}: {p}")', '            for p in []:\n                add(s, f"{rep}: {p}")'),
    M("rep_qa_check_off", "the repeat QA records are not read", "FS.check_qa(layout.qa_rep_dir / rep, s)", "[]"),
    M("var_needs_only_one_capture", "a variant scene needs the stock OR the capture-1 scan", ' and not FS.check_scan(layout.scan("T2", s, v), FS.N_T2)]', ' or not FS.check_scan(layout.scan("T2", s, v), FS.N_T2)]'),
    M("var_incomplete_not_refused", "a variant root with missing scenes passes", "            if missing and not a.allow_partial_variants:", "            if False:"),
    M("var_partial_flag_ignored", "allow-partial-variants does nothing", "            if missing and not a.allow_partial_variants:", "            if missing:"),
    M("var_repeat_label_not_checked", "the variant repeat scans are not checked", 'if lab in ("stock", "T2") or lab not in roots or a.allow_partial_variants:', "if True:"),
    M("e2_read_error_escapes", "a malformed e2only list is a traceback, not a refusal", "        except ValueError as e:\n            raise SystemExit(str(e))\n        for s, idx in e2.items():", "        except KeyError as e:\n            raise SystemExit(str(e))\n        for s, idx in e2.items():"),
    M("e2_stock_check_off", "the stock scan of an e2only scene is not checked", '[f"e2only stock: {p}" for p in FS.check_scan(stock(s), FS.N_STOCK)]', "[]"),
    M("e2_t2_check_off", "the capture-1 scan of an e2only scene is not checked", '[f"e2only t2: {p}" for p in FS.check_scan(layout.scan("T2", s), FS.N_T2)]', "[]"),
    M("e2_qa_check_off", "the near-plane-only QA of an e2only scene is not checked", 'pr += [f"e2only qa: {p}" for p in FS.check_e2only_qa(layout.qa_dir, s)]', "pr += []"),
    M("e2_primary_overlap_allowed", "an e2only scene may be a primary scene", '            if s in ids:\n                pr.append("e2only: is in the primary list")', '            if False:\n                pr.append("e2only: is in the primary list")'),
    M("e2_summary_check_not_called", "the e2only list is not held against the summary", "            for m in e2only_summary_problems(e2, summary):", "            for m in []:"),
    M("s9_stock_check_off", "the stock scans of the s9 scenes are not checked", '            for p in FS.check_scan(stock(s), FS.N_STOCK):\n                add(s, f"s9 stock: {p}")', '            for p in []:\n                add(s, f"s9 stock: {p}")'),
    M("s9_missing_qa_passes", "an s9 scene without a QA record passes", '                if not q.is_file():\n                    add(s, "s9: no QA json")', '                if False:\n                    add(s, "s9: no QA json")'),
    M("s9_stock_flag_not_read", "an s9 scene whose stock failed QA passes", 'elif json.loads(q.read_text()).get("stock_ok") is not True:', "elif False:"),
    M("s9_range_not_checked", "an s9 or e2only id outside the range passes", '    for what, group in (("e2only", sorted(e2)), ("s9", s9)):', '    for what, group in (("e2only", []), ("s9", [])):'),
    M("s9_t2_list_is_capture_one", "the s9 T2 list holds capture 1 instead of the stock scan", 'roots["s9"] = {"ids": s9, "T0": stock, "T2": stock}', 'roots["s9"] = {"ids": s9, "T0": stock, "T2": layout.scan_t2}'.replace("layout.scan_t2", '(lambda s: layout.scan("T2", s))')),
    M("required_roots_ignored", "a missing required root is not an error", "    for r in require:\n        if r not in roots:", "    for r in []:\n        if r not in roots:"),
    # ---- guards
    M("forbid_skips_ids_file", "the ids file may sit under a forbidden path", "    paths = [a.out, *layout.all_paths(), a.ids]", "    paths = [a.out, *layout.all_paths()]"),
    M("forbid_skips_code_dir", "the code dir may sit under a forbidden path", "        paths.append(a.code)", "        pass"),
    M("forbid_skips_layout_paths", "the scan and QA roots may sit under a forbidden path", "    paths = [a.out, *layout.all_paths(), a.ids]", "    paths = [a.out, a.ids]"),
    M("commit_not_required", "a seal without a commit is written", '    if given is None or given == "unknown":', "    if False:"),
    M("commit_unknown_accepted", "the commit 'unknown' is accepted", '    if given is None or given == "unknown":', "    if given is None:"),
    M("commit_not_compared_with_code_dir", "a code dir of another commit is sealed", "    if f.is_file() and not given.startswith(f.read_text().strip()):", "    if False:"),
    M("second_seal_allowed", "an existing SEAL2.json is overwritten", "    if (out / SEAL_NAME).exists() or (out / COMPANION_DIR / COMPANION_NAME).exists():", "    if False:"),
    M("companion_alone_does_not_block", "an existing companion seal does not block a new seal", "    if (out / SEAL_NAME).exists() or (out / COMPANION_DIR / COMPANION_NAME).exists():", "    if (out / SEAL_NAME).exists():"),
    M("problems_do_not_stop_the_seal", "a seal is written although a check failed", '    if plan["problems"] or (plan["underpowered"] and not a.allow_underpowered):\n        print(json.dumps({"sealed": False', '    if False:\n        print(json.dumps({"sealed": False'),
    M("underpowered_flag_ignored", "allow-underpowered does nothing", '    if plan["problems"] or (plan["underpowered"] and not a.allow_underpowered):\n        print(json.dumps({"sealed": False', '    if plan["problems"] or plan["underpowered"]:\n        print(json.dumps({"sealed": False'),
    M("underpowered_never_stops", "an underpowered list is sealed without the flag", '    if plan["problems"] or (plan["underpowered"] and not a.allow_underpowered):\n        print(json.dumps({"sealed": False', '    if plan["problems"]:\n        print(json.dumps({"sealed": False'),
    # ---- what is written
    M("meta_without_e2only_scenes", "META.json lacks the e2only scenes", '    meta = FS.build_meta(ids + sorted(plan["e2"]), summary)', "    meta = FS.build_meta(ids, summary)"),
    M("data_tree_not_hashed", "data/ is not among the hashed files", "    files = C.defining_files(code, data_tree=True)", "    files = C.defining_files(code, data_tree=False)"),
    M("extras_not_hashed", "the extra files are not hashed", "    files.update(hash_extras(code, extras))", "    pass"),
    M("trees_not_digested", "the scan trees are not digested", "    trees = {} if a.no_trees else digest_trees(layout, plan, a.workers)", "    trees = {}"),
    M("companion_without_trees", "the companion seal carries no s9 digest", '"trees": {k: v for k, v in trees.items() if k.startswith("s9_")}', '"trees": {}'),
    M("seal_lists_without_missing", "the variant root's missing scenes are not recorded", '            if r.get("missing"):\n                lists[name]["missing"] = r["missing"]', "            pass"),
    M("derived_frame_count_fixed", "the derived scan is checked for one dropped frame only", '            probs = FS.check_scan(out / "derived" / "T2" / s, FS.N_T2 - len(idx))', '            probs = FS.check_scan(out / "derived" / "T2" / s, FS.N_T2 - 1)'),
    M("derived_dir_not_cleared", "a crashed earlier attempt blocks the next one", '    if (out / "derived").exists():', "    if False:"),
    M("flat_commit_cut", "the flat file carries a short commit", """f"commit {seal['commit']}",""", """f"commit {seal['commit'][:8]}","""),
    M("flat_without_list_hash", "the flat file lacks the list hashes", '            L.append(f"list {root} {cap} {seal[\'lists\'][root][cap]}")', "            pass"),
    M("sha_lines_include_absent", "absent files are listed as present for sha256sum", '    present = [f"{files[k]}  {k}" for k in sorted(files) if files[k]]', '    present = [f"{files[k]}  {k}" for k in sorted(files)]'),
    M("by_recipe_from_all_scenes", "by_recipe counts the s9 scenes too", '"by_recipe": by_counts(meta, ids, "recipe")', '"by_recipe": by_counts(meta, ids + S9_PLACEHOLDER, "recipe")'.replace("S9_PLACEHOLDER", "plan['s9']")),
    # ---- verification
    M("verify_main_equality_off", "main may hold other scenes than scene_ids", '            if sc != ids:\n                probs.append("root main: the scenes are not scene_ids")', '            if False:\n                probs.append("root main: the scenes are not scene_ids")'),
    M("verify_e2only_subset_off", "the e2only root may hold other scenes", '            if not sc <= set(seal.get("e2only_ids", [])):', "            if False:"),
    M("verify_other_roots_inside_off", "a variant root may hold scenes outside scene_ids", "        elif not sc <= ids:\n            probs.append", "        elif False:\n            probs.append"),
    M("verify_t0_t2_same_off", "T0 and T2 of a root may differ in scenes", '        if sc != set(lists_scenes(lists_dir, root, "T2")):', "        if False:"),
    M("verify_meta_hash_off", "META.json is not compared with the seal", '    if not mp.is_file() or FS.sha256_file(mp) != seal["meta_sha256"]:', "    if False:"),
    M("verify_list_hash_off", "the lists are not compared with the seal", '            elif FS.sha256_file(f) != h[cap]:', "            elif False:"),
    M("verify_files_digest_off", "the file digest is not recomputed", '    if files_digest(seal["files"]) != seal["files_digest"]:', "    if False:"),
    M("verify_extras_off", "the extras are not looked for among the hashed files", '        if not any(k == rel or k.startswith(rel.rstrip("/") + "/") for k in seal["files"]):', "        if False:"),
    M("verify_required_roots_off", "the required roots are not looked for", "    for r in require_roots:\n        if r not in seal[\"lists\"]:", "    for r in []:\n        if r not in seal[\"lists\"]:"),
    M("verify_scene_digest_off", "scene_ids are not hashed against scene_list_sha256", "    if ids_digest(seal[\"scene_ids\"]) != seal[\"scene_list_sha256\"]:", "    if False:"),
    M("verify_main_list_digest_off", "lists/main is not hashed against scene_list_sha256", '    if ids_digest(lists_scenes(ld, "main", "T0")) != seal["scene_list_sha256"]:', "    if False:"),
    M("verify_companion_hash_off", "the companion file is not compared with SEAL2.json", '            if FS.sha256_file(cp) != cinfo["sha256"]:', "            if False:"),
    M("verify_companion_files_off", "the companion may hash other files", '            if companion.get("files_digest") != seal["files_digest"] or companion.get("files") != seal["files"]:', "            if False:"),
    M("verify_companion_commit_off", "the companion may be for another commit", '            if companion.get("commit") != seal["commit"]:', "            if False:"),
    M("verify_companion_frozen_seal_off", "frozen_seal.verify is not run on the companion", "            rc, text = fs_verify(sub)\n            if rc != 0:", "            rc, text = 0, ''\n            if rc != 0:"),
    M("verify_companion_scenes_off", "the companion's scenes are not compared with the s9 scenes", '            if set(companion["scene_ids"]) != set((seal.get("s9") or {}).get("scenes", [])):', "            if False:"),
    M("verify_flat_off", "the flat file is not compared", '    elif fl.read_text() != "\\n".join(flat_lines(seal, companion, cinfo["sha256"] if cinfo else None)) + "\\n":', "    elif False:"),
    M("verify_files_sha_off", "the sha256sum file is not compared", "        elif f.read_text() != want:", "        elif False:"),
    M("verify_missing_key_off", "a seal with missing keys is verified further", '    probs: list[str] = [f"missing key {k}" for k in (*CONFIRM1_KEYS, "files_digest", "extras", "roots") if k not in seal]', "    probs: list[str] = []"),
    M("verify_exit_code_ignores_problems", "the verify command exits 0 although the kit found a mismatch", '    return 0 if (not probs and rc == 0) else 1', "    return 0 if rc == 0 else 1"),
    M("verify_exit_code_ignores_frozen_seal", "the verify command exits 0 although frozen_seal.verify failed", '    return 0 if (not probs and rc == 0) else 1', "    return 0 if not probs else 1"),
    M("fs_verify_crash_escapes", "a crash inside frozen_seal.verify is a traceback", "    except Exception as e:      # noqa: BLE001\n        return 1, f\"frozen_seal.verify crashed", "    except KeyError as e:      # noqa: BLE001\n        return 1, f\"frozen_seal.verify crashed"),
    M("malformed_list_line_is_a_crash", "a list line without a tab raises", '            out.append(Path(parts[1]).name if len(parts) > 1 else f"<malformed line: {ln[:30]}>")', "            out.append(Path(parts[1]).name)"),
    # ---- the commit guards
    M("guard_returns_nothing", "the path guard finds no sealed path", "    return [p for p in flat if p in hashed]", "    return []"),
    M("guard_directories_not_expanded", "a directory is not expanded to its files", "        flat += [str(q.relative_to(repo)) for q in sorted(p.rglob(\"*\")) if q.is_file()] if p.is_dir() else [str(Path(a))]", "        flat += [str(Path(a))]"),
    M("commit_diff_allow_ignored", "known differences are still reported", "        elif k not in allow:", "        elif True:"),
    M("commit_diff_unsealed_not_listed", "an unsealed pipeline file at the commit is not reported", "    unsealed = sorted(n for n in names if n not in seal and", "    unsealed = sorted(n for n in names if False and n not in seal and"),
    M("commit_diff_frz_prefix_dropped", "every script in scripts/bouchet is reported as unsealed", 'and Path(n).name.startswith("frz_") and Path(n).suffix in C.HASH_TREE_EXT)))', "and Path(n).suffix in C.HASH_TREE_EXT)))"),
    M("check_commit_ignores_differences", "check-commit exits 0 on a different sealed file", "            if d[\"different\"] or d[\"unsealed\"]:\n                rc = 1", "            if d[\"unsealed\"]:\n                rc = 1"),
    M("check_commit_path_exit_ok", "check-commit exits 0 for a sealed path", "        rc = 1 if bad else rc", "        rc = rc"),
]


def fp(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def apply(text: str, m: Mutant) -> str:
    """The text with the NTH occurrence of m.old replaced by m.new (the old text must occur at least nth times)."""
    i = -1
    for _ in range(m.nth):
        i = text.find(m.old, i + 1)
        if i < 0:
            raise ValueError(f"mutant {m.id}: the old text does not occur {m.nth} time(s) in {m.file}")
    return text[:i] + m.new + text[i + len(m.old):]


def run_pytest(root: Path, tests: list[str], timeout: int) -> tuple[int, str, str | None]:
    env = {**os.environ, "PYTHONPATH": f"{root / 'pipeline'}:{root}", "PYTHONDONTWRITEBYTECODE": "1"}
    p = subprocess.run([sys.executable, "-B", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests], cwd=root, env=env, capture_output=True, text=True, timeout=timeout)
    lines = (p.stdout + p.stderr).strip().splitlines()
    failed = [ln for ln in lines if ln.startswith("FAILED ")]
    return p.returncode, "\n".join(lines[-4:]), (failed[0][7:].split(" - ")[0] if failed else None)


def run_parallel(a, todo) -> int:
    """Split the mutants over `a.jobs` child processes of this same module (round robin), wait for all, merge their result files into a.out."""
    shards = [todo[k::a.jobs] for k in range(a.jobs) if todo[k::a.jobs]]
    tmp = Path(tempfile.mkdtemp(prefix="c2seal_par_"))
    procs = []
    for k, sh in enumerate(shards):
        procs.append((subprocess.Popen([sys.executable, "-m", "tools.c2_seal_mutants", "--only", ",".join(m.id for m in sh), "--out", str(tmp / f"s{k}.json"), "--timeout", str(a.timeout)],
                                       cwd=REPO, env={**os.environ, "PYTHONPATH": f"{REPO / 'pipeline'}:{REPO}"}, stdout=open(tmp / f"s{k}.log", "w"), stderr=subprocess.STDOUT), k))
    for p, _ in procs:
        p.wait()
    results, base = [], None
    for _, k in procs:
        f = tmp / f"s{k}.json"
        if not f.exists():
            print(f"shard {k} wrote no result file: see {tmp / f's{k}.log'}", file=sys.stderr)
            continue
        j = json.loads(f.read_text())
        results += j["mutants"]
        base = base or j["baseline"]
    order = {m.id: i for i, m in enumerate(MUTANTS)}
    results.sort(key=lambda r: order[r["id"]])
    out = {"module": SRC, "module_sha256": fp(REPO / SRC), "tests": TESTS, "tests_sha256": fp(REPO / TESTS[0]), "baseline": base, "n_mutants": len(results), "n_caught": sum(1 for r in results if r["caught"] is True),
           "missed": [r["id"] for r in results if r["caught"] is False], "undecided": [r["id"] for r in results if r["caught"] is None], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    for r in results:
        print(f"{'CAUGHT' if r['caught'] else 'MISSED' if r['caught'] is False else 'UNDECIDED'} {r['id']}" + (f"  <- {r['first_failure']}" if r["first_failure"] else ""))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught (of {len(todo)} asked); missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == len(todo) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "results/confirm2/kit/mutants_c2_seal.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true", help="only verify that every old text occurs in the module")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--jobs", type=int, default=1, help="run the mutants in this many parallel processes (each with its own copy of pipeline/) and merge the result files")
    a = ap.parse_args(argv)
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    if a.jobs > 1 and not a.check:
        return run_parallel(a, todo)
    ids = [m.id for m in MUTANTS]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate mutant ids")
    src = REPO / SRC
    text = src.read_text()
    for m in MUTANTS:
        apply(text, m)
        if m.new == m.old:
            raise SystemExit(f"mutant {m.id} changes nothing")
    if a.check:
        print(f"{len(todo)} of {len(MUTANTS)} mutants: every old text occurs")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="c2seal_mut_"))
    results = []
    try:
        copy_tree(tmp)
        target = tmp / SRC
        rc, tail, _ = run_pytest(tmp, TESTS, a.timeout)
        base = {"rc": rc, "tail": tail}
        if rc != 0:
            print("the unmutated copy fails its tests: no mutant can be decided\n" + tail, file=sys.stderr)
            return 3
        for m in todo:
            t0 = time.time()
            target.write_text(apply(text, m))
            try:
                rc, tail, first = run_pytest(tmp, TESTS, a.timeout)
            except subprocess.TimeoutExpired:
                rc, tail, first = None, f"TIMEOUT after {a.timeout} s", None
            finally:
                target.write_text(text)
            r = {"id": m.id, "desc": m.desc, "old": m.old, "new": m.new, "rc": rc, "caught": (True if (rc == 1 and first) else None if rc is None else False), "invalid": rc == 2, "first_failure": first,
                 "seconds": round(time.time() - t0, 1)}
            results.append(r)
            print(f"{'CAUGHT' if r['caught'] else 'MISSED' if r['caught'] is False else 'UNDECIDED'} {m.id}" + (f"  <- {first}" if first else ""), flush=True)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    out = {"module": SRC, "module_sha256": fp(src), "tests": TESTS, "tests_sha256": fp(REPO / TESTS[0]), "baseline": base, "n_mutants": len(results), "n_caught": sum(1 for r in results if r["caught"] is True),
           "missed": [r["id"] for r in results if r["caught"] is False], "undecided": [r["id"] for r in results if r["caught"] is None], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught; missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == out["n_mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
