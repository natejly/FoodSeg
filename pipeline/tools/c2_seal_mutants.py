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
    M("s9_stock_check_off", "the stock scans of the s9 scenes are not checked", '            for p in FS.check_scan(stock(s), FS.N_STOCK):\n                add(s, f"s9 stock: {p}")', '            for p in []:\n                add(s, f"s9 stock: {p}")'),
    M("s9_missing_qa_passes", "an s9 scene without a QA record passes", '                if not q.is_file():\n                    add(s, "s9: no QA json")', '                if False:\n                    add(s, "s9: no QA json")'),
    M("s9_stock_flag_not_read", "an s9 scene whose stock failed QA passes", 'elif json.loads(q.read_text()).get("stock_ok") is not True:', "elif False:"),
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
    M("data_tree_not_hashed", "data/ is not among the hashed files", "    files = C.defining_files(code, data_tree=True)", "    files = C.defining_files(code, data_tree=False)"),
    M("extras_not_hashed", "the extra files are not hashed", "    files.update(hash_extras(code, extras))", "    pass"),
    M("trees_not_digested", "the scan trees are not digested", "    trees = {} if a.no_trees else digest_trees(layout, plan, a.workers)", "    trees = {}"),
    M("companion_without_trees", "the companion seal carries no s9 digest", '"trees": {k: v for k, v in trees.items() if k.startswith("s9_")}', '"trees": {}'),
    M('seal_lists_without_missing', "the variant root's missing scenes are not recorded", '        if r.get("missing"):\n            lists[name]["missing"] = r["missing"]', '        pass'),
    M("flat_commit_cut", "the flat file carries a short commit", """f"commit {seal['commit']}",""", """f"commit {seal['commit'][:8]}","""),
    M("flat_without_list_hash", "the flat file lacks the list hashes", '            L.append(f"list {root} {cap} {seal[\'lists\'][root][cap]}")', "            pass"),
    M("sha_lines_include_absent", "absent files are listed as present for sha256sum", '    present = [f"{files[k]}  {k}" for k in sorted(files) if files[k]]', '    present = [f"{files[k]}  {k}" for k in sorted(files)]'),
    M("by_recipe_from_all_scenes", "by_recipe counts the s9 scenes too", '"by_recipe": by_counts(meta, ids, "recipe")', '"by_recipe": by_counts(meta, ids + S9_PLACEHOLDER, "recipe")'.replace("S9_PLACEHOLDER", "plan['s9']")),
    # ---- verification
    M("verify_main_equality_off", "main may hold other scenes than scene_ids", '            if sc != ids:\n                probs.append("root main: the scenes are not scene_ids")', '            if False:\n                probs.append("root main: the scenes are not scene_ids")'),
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
    M('commit_diff_allow_ignored', 'known differences are still reported', '        elif k in allow:', '        elif False:'),
    M("commit_diff_unsealed_not_listed", "an unsealed pipeline file at the commit is not reported", "    unsealed = sorted(n for n in names if n not in seal and", "    unsealed = sorted(n for n in names if False and n not in seal and"),
    M("commit_diff_frz_prefix_dropped", "every script in scripts/bouchet is reported as unsealed", 'and Path(n).name.startswith("frz_") and Path(n).suffix in C.HASH_TREE_EXT)))', "and Path(n).suffix in C.HASH_TREE_EXT)))"),
    M("check_commit_ignores_differences", "check-commit exits 0 on a different sealed file", "            if d[\"different\"] or d[\"unsealed\"]:\n                rc = 1", "            if d[\"unsealed\"]:\n                rc = 1"),
    M("check_commit_path_exit_ok", "check-commit exits 0 for a sealed path", "        rc = 1 if bad else rc", "        rc = rc"),
    # ---- decision B4: the list of required paths (data), the refusals of `seal` and `check-commit` (exit code 4)
    M("required_comment_lines_kept", "a comment line of the list is read as a path", '        if not ln or ln.startswith("#"):\n            continue', '        if not ln:\n            continue'),
    M("required_blank_lines_kept", "a blank line of the list is read as a path", '        if not ln or ln.startswith("#"):\n            continue', '        if ln.startswith("#"):\n            continue'),
    M("required_dotdot_allowed", "a path with a .. part is accepted", 'for part in ln.split("/")', 'for part in ln.split("/") if part != ".."'),
    M("required_dot_allowed", "a path with a . part is accepted", 'for part in ln.split("/")', 'for part in ln.split("/") if part != "."'),
    M("required_empty_part_allowed", "an absolute path, a// path or a trailing slash is accepted", 'for part in ln.split("/")', 'for part in ln.split("/") if part != ""'),
    M("required_backslash_allowed", "a path with a backslash is accepted", r'        if "\\" in ln or any(ord(c) < 32', '        if any(ord(c) < 32'),
    M("required_control_chars_allowed", "a path with a control character is accepted", 'or any(ord(c) < 32 for c in ln) or any(part', 'or any(part'),
    M("required_duplicates_allowed", "a path listed twice is accepted", '        if ln in out:\n            raise ValueError', '        if False:\n            raise ValueError'),
    M("required_missing_list_is_empty_list", "a missing list is reported as an empty one", '    if text is None:\n        return [f"the list of required paths {REQUIRED_LIST} is missing in the commit"]', '    if text is None:\n        text = ""'),
    M("required_unusable_list_ignored", "an unusable list is reported as an empty one", '    except ValueError as e:\n        return [f"the list of required paths {REQUIRED_LIST} is unusable: {e}"]', '    except ValueError as e:\n        paths = []'),
    M("required_empty_list_allowed", "an empty list lets every commit through", '    if not paths:\n        return [f"the list', '    if False:\n        return [f"the list'),
    M("required_missing_paths_allowed", "a listed path that is missing in the commit is not reported", '    if gone:\n        probs.append(', '    if False:\n        probs.append('),
    M("required_hash_not_asked", "a listed path that the seal does not hash is not reported", '    if hashed is not None:\n        loose', '    if False:\n        loose'),
    M("required_list_itself_not_asked", "the list file itself need not be hashed", 'for p in [*paths, REQUIRED_LIST] if exists(p)', 'for p in paths if exists(p)'),
    M("required_missing_also_unhashed", "a missing path is also reported as not hashed", 'if exists(p) and not hashed(p)]', 'if not hashed(p)]'),
    M("required_more_than_ten_named", "all the missing paths are named", 'gone[:10]', 'gone[:100]'),
    M("refuse_required_wrong_exit_code", "the refusal about the required paths exits 2", '    sys.exit(EXIT_REQUIRED)', '    sys.exit(2)'),
    M("refuse_required_does_not_exit", "the refusal about the required paths lets the seal go on", '    sys.exit(EXIT_REQUIRED)', '    return'),
    M("refuse_required_no_stderr", "the refusal about the required paths prints nothing on stderr", '        print(f"REFUSED (required paths): {p}", file=sys.stderr)', '        pass'),
    M("seal_list_not_hashed_implicitly", "the list file is not added to the hashed files", '    if REQUIRED_LIST not in extras:\n        extras.append(REQUIRED_LIST)', '    if False:\n        extras.append(REQUIRED_LIST)'),
    M("seal_first_required_check_dropped", "the required paths are only checked after the extras are hashed", '    refuse_required(required_problems(req_text, lambda p: (code / p).is_file()))\n', '    pass\n'),
    M("seal_second_required_check_dropped", "a required path that the seal does not hash is accepted", '    refuse_required(required_problems(req_text, lambda p: (code / p).is_file(), lambda p: bool(files.get(p))))', '    pass'),
    M("seal_required_check_after_mkdir", "the seal directory is made before the required paths are checked", '    # decision B4, before anything is written: the list', '    out.mkdir(parents=True, exist_ok=True)\n    # decision B4, before anything is written: the list'),
    M("would_hash_ignores_extras", "the prediction of the hashed files ignores --extra", 'ex = [str(Path(x)) for x in extras] + [REQUIRED_LIST]', 'ex = [REQUIRED_LIST]'),
    M("would_hash_list_not_implicit", "the prediction does not hash the list file", 'for x in extras] + [REQUIRED_LIST]', 'for x in extras]'),
    M("would_hash_directory_prefix_loose", "an extra directory also takes files of a directory whose name starts the same way", '(n.startswith(x + "/") and not cached)', '(n.startswith(x) and not cached)'),
    M("would_hash_caches_in_extra_directories", "an extra directory also takes cache files", '(n.startswith(x + "/") and not cached)', 'n.startswith(x + "/")'),
    M("would_hash_frz_prefix_dropped", "the prediction hashes every script of scripts/bouchet", 'or (n.startswith("scripts/bouchet/") and p.name.startswith("frz_"))', 'or n.startswith("scripts/bouchet/")'),
    M("would_hash_suffix_ignored", "the prediction hashes every file type of pipeline/", 'not cached and p.suffix in C.HASH_TREE_EXT and (', 'not cached and ('),
    M("would_hash_caches_hashed", "the prediction hashes cache files of pipeline/", 'cached = any(x in p.parts for x in C.SKIP_PARTS) or p.name.endswith(".pyc")', 'cached = False'),
    M("would_hash_config_files_dropped", "the prediction leaves out the documented data files", 'n in C.CODE_FILES or n in C.CONFIG_FILES or n in C.HASH_SINGLE or (', 'n in C.CODE_FILES or n in C.HASH_SINGLE or ('),
    M("would_hash_single_files_dropped", "the prediction leaves out the documented single files", 'n in C.CONFIG_FILES or n in C.HASH_SINGLE or (', 'n in C.CONFIG_FILES or ('),
    M("commit_required_reads_work_tree_list", "check-commit reads the list from the work tree, not the commit", '    blob = git_blobs(repo, rev, [REQUIRED_LIST])[REQUIRED_LIST]', '    blob = (Path(repo) / REQUIRED_LIST).read_bytes() if (Path(repo) / REQUIRED_LIST).is_file() else None'),
    M("commit_required_exists_in_work_tree", "check-commit accepts a path that is only in the work tree", 'lambda p: p in names, hashed)', 'lambda p: (Path(repo) / p).is_file(), hashed)'),
    M("commit_required_every_seal_asked", "check-commit asks a CONFIRM-1 seal what it hashes", 'if d.get("schema") == SCHEMA]', 'if True]'),
    M("commit_required_seal_not_consulted", "check-commit predicts even when a CONFIRM-2 seal is given", 'hashed = (lambda p: all(bool(f.get(p)) for f in c2)) if c2 else (lambda p: p in predicted)', 'hashed = lambda p: p in predicted'),
    M("commit_required_one_seal_is_enough", "check-commit accepts a path that only one of the CONFIRM-2 seals hashes", 'all(bool(f.get(p)) for f in c2)', 'any(bool(f.get(p)) for f in c2)'),
    M("commit_required_null_hash_counts", "check-commit counts a file the seal records as absent as hashed", 'all(bool(f.get(p)) for f in c2)', 'all(p in f for f in c2)'),
    M("check_commit_required_not_run", "check-commit does not read the list of required paths", '        req = commit_required_problems(repo, a.commit, seals, getattr(a, "extra", None) or [])', '        req = []'),
    M("check_commit_required_exit_code", "check-commit exits 1 for a required-paths problem", '        if req:\n            rc = EXIT_REQUIRED', '        if req:\n            rc = 1'),
    M("check_commit_required_does_not_win", "a difference (exit 1) hides a required-paths problem (exit 4)", '            rc = EXIT_REQUIRED\n        else:', '            rc = rc or EXIT_REQUIRED\n        else:'),
    M("check_commit_extra_dropped", "check-commit ignores --extra", 'commit_required_problems(repo, a.commit, seals, getattr(a, "extra", None) or [])', 'commit_required_problems(repo, a.commit, seals, [])'),
    M('s9_range_not_checked', 'an s9 id outside the id range passes', '    for s in out_of_range(s9, parse_range(a.sid_range)):', '    for s in out_of_range([], parse_range(a.sid_range)):'),
    M('unregistered_root_allowed', 'a root outside the registered roots passes verification', '        if root not in ROOTS_REGISTERED:', '        if False:'),
    M('unowned_list_file_allowed', 'a list file that no root of the seal owns passes verification', '            if rel not in owned:', '            if False:'),
    M('list_scene_outside_registered_allowed', 'a scene outside the registered lists in a list file passes verification', '            if bad:\n                probs.append(f"list file {rel} names scenes', '            if False:\n                probs.append(f"list file {rel} names scenes'),
    M('first_seal_docs_unchecked_at_seal', "a document that is not the first seal's version is sealed", '    fprobs = first_seal_doc_problems(files, read_first_files(code)) if any(x in files for x in FIRST_SEAL_DOCS) else []', '    fprobs = []'),
    M('first_seal_docs_unchecked_at_verify', "verify does not compare the first seal's documents with the first seal", '        probs += first_seal_doc_problems(seal["files"], read_first_files(code))', '        pass'),
    M('first_seal_unreadable_passes', 'a missing first seal lets any version of the documents through', '    if first_files is None:\n        return [f"the first seal', '    if first_files is None:\n        return [] and [f"the first seal'),
    M('first_seal_doc_mismatch_not_reported', "a document that differs from the first seal's is not reported", 'for p in FIRST_SEAL_DOCS if files.get(p) and files[p] != first_files.get(p)]', 'for p in FIRST_SEAL_DOCS if files.get(p) and False]'),
    M('commit_diff_allows_any_document_difference', "a first-seal document at another version than the first seal's is no difference", '        elif first is not None and k in FIRST_SEAL_DOCS and seal[k] == first.get(k):', '        elif k in FIRST_SEAL_DOCS:'),
    M('commit_diff_allowance_for_the_first_seal_itself', 'the first seal gets the allowance for its own documents too', '    if sj.get("schema") == SCHEMA:', '    if True:'),
    M('env_package_digest_not_checked', 'a package list that does not hash to its digest passes', '!= rec.get("pip_freeze_sha256"):', '== rec.get("pip_freeze_sha256"):'),
    M('env_missing_weight_accepted', 'a record with a weight file that was not found passes', 'if not (isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h))]', 'if False]'),
    M('env_python_difference_ignored', 'a different Python version is no difference', '    if sealed.get("python") != found.get("python"):', '    if False:'),
    M('env_changed_weight_ignored', 'a changed weight file is no difference', 'if p in fw and fw[p] != sw[p] and fw[p] is not None]', 'if False]'),
    M('env_missing_weight_ignored', 'a missing weight file is no difference', 'for p in sorted(sw) if fw.get(p) is None]', 'for p in sorted(sw) if False]'),
    M('env_package_added_ignored', 'a new package is no difference', '[f"package new now: {x}" for x in sorted(b - a)]', '[]'),
    M('env_package_missing_ignored', 'a missing package is no difference', '[f"package missing now: {x}" for x in sorted(a - b)] +', '[] +'),
    M('env_record_not_hashed_in_the_seal', "SEAL2.json does not hold the record's sha256", '"env_record_sha256": env_sha, "env"', '"env_record_sha256": None, "env"'),
    M('env_record_not_checked_by_verify', 'verify does not look at the record', '    if seal.get("env_record_sha256"):\n        probs += env_verify_problems', '    if False:\n        probs += env_verify_problems'),
    M('env_record_not_in_the_flat_file', "the flat file does not say the record's sha256", '    if seal.get("env_record_sha256"):\n        L.append', '    if False:\n        L.append'),
    M('env_record_malformed_accepted', 'a malformed record is sealed', '        if eprobs:\n            raise SystemExit("REFUSED (environment record): "', '        if False:\n            raise SystemExit("REFUSED (environment record): "'),
    M('env_check_exit_zero', 'env-check reports success with differences', 'return EXIT_ENV if probs else 0', 'return 0'),
    M('env_record_blocks_one_byte_short', 'the weight files are not read to the end', 'for chunk in iter(lambda: f.read(8 << 20), b""):', 'for chunk in [f.read(8 << 20)]:'),
]

LSRC = "scripts/bouchet/frz_c2_confirm.sh"
LTESTS = ["pipeline/tests/test_frz_c2_confirm.py"]


def L(mid: str, desc: str, old: str, new: str, nth: int = 1) -> Mutant:
    return Mutant(mid, desc, LSRC, old, new, list(LTESTS), nth)


LMUTANTS = [
    L("gate_not_held", "the gate job is not held", "sbatch --parsable --hold --job-name=${PFX}_gate", "sbatch --parsable --job-name=${PFX}_gate"),
    L("gate_never_released", "the gate is not released after the last submission", 'scontrol release "$GATE" || {', 'true "$GATE" || {'),
    L("chains_not_behind_the_gate", "the independent chains do not wait for the gate", '  dep=$GATE; [ "$after" = "-" ] || dep="$GATE:${LAST[$after]:?the root $after is not run before $name}"', '  dep=""; [ "$after" = "-" ] || dep="${LAST[$after]:?the root $after is not run before $name}"'),
    L("after_main_forgotten", "e2only and s9 do not wait for main", 'dep="$GATE:${LAST[$after]:?the root $after is not run before $name}"', 'dep="$GATE"'),
    L("seal_argument_dropped", "frz_all.sh is called without the seal", '"$SEALDIR/$listdir" "$SEALDIR/$sealrel") ||', '"$SEALDIR/$listdir") ||'),
    L("list_dir_always_main", "every chain reads the main lists", '"$BASE/$name" "$SEALDIR/$listdir" "$SEALDIR/$sealrel")', '"$BASE/$name" "$SEALDIR/lists/main" "$SEALDIR/$sealrel")'),
    L("rep2_runs_all_arms", "the rep2 root runs the all arm set", '"chain|rep2|lists/rep2|SEAL2.json|variant|', '"chain|rep2|lists/rep2|SEAL2.json|all|'),
    L("rep2_rootname_dropped", "the rep2 root has no root name for the scorer", '"chain|rep2|lists/rep2|SEAL2.json|variant|iphone_v2|rep2|', '"chain|rep2|lists/rep2|SEAL2.json|variant|iphone_v2||'),
    L("s9_gets_both_captures", "the s9 root runs both captures", 'base|iphone_v2||T0|-|main|0|fz2s9|0"', 'base|iphone_v2||T0,T2|-|main|0|fz2s9|0"'),
    L("s9_without_companion", "the s9 root runs under the primary seal", '"chain|s9|s9seal/lists/main|s9seal/SEAL2_S9.json|', '"chain|s9|s9seal/lists/main|SEAL2.json|'),
    L("shim_not_in_path", "the sbatch shim is not put first in PATH", '    export PATH="$SHIM:$PATH"', "    true"),
    L("replay_ids_not_awaited", "the arm scorer does not wait for the collectors", 'SUBMITTED="$SUBMITTED $tvid"; IDS="$IDS:$tvid"', 'SUBMITTED="$SUBMITTED $tvid"'),
    L("arms_without_seal_env", "the arm scorer gets no SEAL variable", "ARMS=$(CODE=$CODE BASE=$BASE SEAL=$SEAL sbatch", "ARMS=$(CODE=$CODE BASE=$BASE sbatch"),
    L("arms_with_extra_option", "the arm scorer line is not the fixed one", 'sbatch --parsable --dependency=afterany:${IDS#:} "$CODE/scripts/bouchet/frz_c2_arms.sbatch")', 'sbatch --parsable --export=ALL --dependency=afterany:${IDS#:} "$CODE/scripts/bouchet/frz_c2_arms.sbatch")'),
    L("marker_does_not_wait_for_arms", "the marker does not wait for the arm scorer", 'JOBLINES+=("arms last $ARMS after ${IDS#:}"); IDS="$IDS:$ARMS"', 'JOBLINES+=("arms last $ARMS after ${IDS#:}")'),
    L("existing_root_dir_allowed", "an existing output directory does not stop the launch", '  [ ! -e "$BASE/$name" ] || die "the output directory', '  true || die "the output directory'),
    L('earlier_launch_allowed', "an earlier launch's files do not stop the launch", 'for x in arms ARMS.ONCE RUN_DONE LAUNCH.begin LAUNCH.json LAUNCH_FAILED; do [ ! -e "$BASE/$x" ] ||', 'for x in arms ARMS.ONCE RUN_DONE LAUNCH.begin LAUNCH.json LAUNCH_FAILED; do true ||'),
    L("launch_lock_not_noclobber", "two launches may begin at once", '( set -o noclobber; echo "$(date -Is) $USER code=$CODE seal=$SEAL" > "$BASE/LAUNCH.begin" )', '( echo "$(date -Is) $USER code=$CODE seal=$SEAL" > "$BASE/LAUNCH.begin" )'),
    L("list_hash_not_compared", "a list that differs from the sealed one passes", '    [ "$(sha_of "$SEALDIR/$listdir/$c.txt")" = "$(flat "$key $c")" ] ||', "    true ||"),
    L("meta_hash_not_compared", "META.json is not compared with the seal", '[ "$(sha_of "$SEALDIR/META.json")" = "$(flat meta_sha256)" ] ||', "true ||"),
    L("code_dir_not_compared_with_seal", "the code dir is not compared with the files of SEAL2", '(cd "$CODE" && sha256sum -c --quiet "$SEALDIR/SEAL2.files.sha256" >/dev/null 2>&1) ||', "true ||"),
    L("confirm1_files_not_compared", "the 810 files of CONFIRM-1 are not compared", '(cd "$CODE" && sha256sum -c --quiet SEAL1_HASHES.txt >/dev/null 2>&1) ||', "true ||"),
    L("confirm1_count_not_checked", "the CONFIRM-1 record may hold another number of files", ' = 810 ] || die "the CONFIRM-1 record does not hold 810 files"', ' = 810 ] || true'),
    L("deploy_verify_not_read", "the python verification record is not read", 'grep -q "seal verified (810 files)" "$CODE/DEPLOY_VERIFY.txt" ||', "true ||"),
    L("seal2_verify_not_read", "the SEAL2 verification record is not read", 'grep -q "seal2 verified" "$CODE/SEAL2_VERIFY.txt" ||', "true ||"),
    L("commit_not_compared", "a code dir of another commit is accepted", '[ -n "$CODE_COMMIT" ] && [ "${SEAL_COMMIT#"$CODE_COMMIT"}" != "$SEAL_COMMIT" ] ||', "true ||"),
    L("purge_check_inverted", "the purge date check refuses before the date", '[ "$TODAY" \\< "$PURGE_DEADLINE" ] ||', '[ "$TODAY" \\> "$PURGE_DEADLINE" ] ||'),
    L("stray_variables_allowed", "a stray FROM / SCORE_ARGS does not stop the launch", '  [ -z "${!v+x}" ] || die', "  true || die"),
    L("foreign_launcher_allowed", "the launcher may be run from another copy", '[ "$(readlink -f "$0")" = "$CODE/scripts/bouchet/frz_c2_confirm.sh" ] ||', "true ||"),
    L("forbidden_path_allowed", "a path with a forbidden substring is accepted", '  case "$p" in *frozen/confirm*|*confirmcap*|*seal2*|*confirm2*) die', '  case "$p" in *NEVERMATCH*) die'),
    L("test_only_not_run", "the GPU partition is not tested before the launch", '    sbatch --test-only --partition="$GPU_PART"', '    true --test-only --partition="$GPU_PART"'),
    L("gate_cancelled_on_failure", "a failed launch cancels the gate first", 'KNOWN=""; for j in $SUBMITTED; do [ "$j" = "${GATE:-}" ] || KNOWN="$KNOWN $j"; done', 'KNOWN=""; for j in $SUBMITTED; do KNOWN="$KNOWN $j"; done'),
    L("no_sweep_on_failure", "a half-submitted chain's jobs are not cancelled", "    SWEEP=$(squeue", "    SWEEP=$(true #"),
    L("chain_ids_duplicated", "repeated ids of skipped stages are not removed", "| awk '!seen[$0]++' | tr", "| tr"),
    L("failure_does_not_write_record", "a failed launch leaves no LAUNCH_FAILED", '    { echo "$(date -Is) $*"; echo "cancelled: $ALLC"; echo "gate ${GATE:-none} left held on purpose"; } > "$BASE/LAUNCH_FAILED"', "    true"),
    L("optional_root_is_required", "a root the seal does not hold stops the launch even when optional", '    [ "$optional" = 1 ] || die "the seal holds no root $name"', '    die "the seal holds no root $name"'),
    L("replay_for_every_root", "the replay also runs on e2only and s9", '  [ "$replay" = 1 ] && [ "$HOOKS" = all ] || continue\n  if [ "$DRYRUN" = 1 ]; then\n    echo "replay', '  [ "$HOOKS" = all ] || continue\n  if [ "$DRYRUN" = 1 ]; then\n    echo "replay'),
    # ---- decision A2: the replay directory <dir of BASE>/tv/<root> is refused up front (and the replay variables are stray variables)
    L("replay_dir_check_dropped", "an existing replay directory does not stop the launch", '    [ ! -e "$TVB/$name" ] || die "the replay directory', '    true || die "the replay directory'),
    L("replay_dir_checked_for_every_root", "the replay directory is also refused for the roots without a replay (e2only, s9)", '  if [ "$replay" = 1 ] && [ "$HOOKS" = all ]; then\n    [ ! -e "$TVB/$name" ]', '  if true; then\n    [ ! -e "$TVB/$name" ]'),
    L("replay_dir_checked_without_the_replay", "an existing replay directory stops a launch that runs no replay (HOOKS=none)", '  if [ "$replay" = 1 ] && [ "$HOOKS" = all ]; then\n    [ ! -e "$TVB/$name" ]', '  if [ "$replay" = 1 ]; then\n    [ ! -e "$TVB/$name" ]'),
    L("replay_dir_in_the_wrong_place", "the replay directory is looked for inside the base instead of beside it", 'TVB=$(dirname "$BASE")/tv ', 'TVB=$BASE/tv '),
    L('replay_variables_allowed', 'TV_BASE, TV_LOGS and the re-run variables do not stop the launch', ' KFB_TIME TV_BASE TV_LOGS RERUN RERUN_JOB RERUN_LOG ARMS_RERUN ARMS_RERUN_JOB ARMS_RERUN_LOG; do', ' KFB_TIME; do'),
    L('registered_roots_check_off', 'a root outside the registered roots in the seal does not stop the launch', '*) die "the seal holds a root $r that is not one of the registered roots', '*) echo "the seal holds a root $r that is not one of the registered roots'),
    L('replay_marker_not_checked', 'an existing replay marker does not stop the launch', '[ ! -e "$TVB/$name.ONCE" ] || die "the replay marker', '[ ! -e "$TVB/$name.ONCE" ] || echo "the replay marker'),
    L('arms_marker_not_in_launch_check', 'an existing ARMS.ONCE does not stop the launch', 'for x in arms ARMS.ONCE RUN_DONE', 'for x in arms RUN_DONE'),
    L('arms_script_contract_not_checked', 'an arm scorer script without the once rules is accepted', '  grep -q \'frz_c2_once.sh\' "$CODE/scripts/bouchet/frz_c2_arms.sbatch" && grep -q \'ARMS.ONCE\' "$CODE/scripts/bouchet/frz_c2_arms.sbatch" || die', '  true || die'),
    L('arms_marker_name_not_checked', 'an arm scorer script that sources the helper but never takes ARMS.ONCE is accepted', ' && grep -q \'ARMS.ONCE\' "$CODE/scripts/bouchet/frz_c2_arms.sbatch"', ''),
    L('once_file_not_required', 'a code dir without frz_c2_once.sh is accepted', 'for f in frz_c2_tv_submit.sh frz_c2_arms.sbatch frz_c2_once.sh; do', 'for f in frz_c2_tv_submit.sh frz_c2_arms.sbatch; do'),
    L('rerun_variables_not_stray', 'the re-run variables of the replay and of the arm scorer are accepted by the launcher', 'TV_BASE TV_LOGS RERUN RERUN_JOB RERUN_LOG ARMS_RERUN ARMS_RERUN_JOB ARMS_RERUN_LOG; do', 'TV_BASE TV_LOGS RERUN; do'),
    L('e2only_root_back', 'the root e2only is in the table again', '|fz2s9|0"\n', '|fz2s9|0"\n  "chain|e2only|lists/e2only|SEAL2.json|all|iphone_v2|e2only|T0,T2|-|main|0|fz2e2|1"\n'),
]

ASRC = "pipeline/tools/c2_log_audit.py"
ATESTS = ["pipeline/tests/test_c2_log_audit.py"]


def A(mid: str, desc: str, old: str, new: str, nth: int = 1) -> Mutant:
    return Mutant(mid, desc, ASRC, old, new, list(ATESTS), nth)


AMUTANTS = [
    A('cap_name_dropped', "one name of the cap's class is not looked for", '"potato crisps", "taco shell", "tortilla chips")', '"potato crisps", "tortilla chips")'),
    A('name_match_case_sensitive', 'a name in capitals passes', 'return (re.compile(rf"\\b(?:{alt})\\b", re.I),', 'return (re.compile(rf"\\b(?:{alt})\\b"),'),
    A('names_file_ignored', 'the names of the list are not looked for', 'name_rules([*CAP_NAMES, *names])', 'name_rules([*CAP_NAMES])'),
    A('count_by_name_off', 'a name with a number is not a finding of its own', '("count_by_name", count_re), ', ''),
    A('dict_count_off', 'a mapping of quoted names to counts is not found', '("count_by_name", DICT_COUNT), ', ''),
    A('volume_off', 'a volume in a log is not found', '("volume", VOLUME), ', ''),
    A('calorie_off', 'a calorie figure in a log is not found', '("calorie", CALORIE), ', ''),
    A('error_off', 'an error figure in a log is not found', '("error", ERROR)', ''),
    A('exit_code_zero_with_findings', 'the command line reports success with findings', 'return 1 if found else 0', 'return 0'),
    A('missing_path_not_refused', 'a path that does not exist is skipped', '            return 2\n        files +=', '            continue\n        files +='),
]
OSRC = "scripts/bouchet/frz_c2_once.sh"
RSRC = "scripts/bouchet/frz_c2_tv_submit.sh"
OTESTS = ["pipeline/tests/test_c2_tv_scripts.py"]


def O(mid: str, desc: str, old: str, new: str, nth: int = 1) -> Mutant:
    return Mutant(mid, desc, OSRC, old, new, list(OTESTS), nth)


def R(mid: str, desc: str, old: str, new: str, nth: int = 1) -> Mutant:
    return Mutant(mid, desc, RSRC, old, new, list(OTESTS), nth)


OMUTANTS = [
    O('once_check_off', 'an existing marker does not refuse', '  [ ! -e "$1" ] || c2_refuse "the marker $1 exists: $2 was started before', '  [ ! -e "$1" ] || echo "the marker $1 exists: $2 was started before'),
    O('once_take_writes_no_marker', 'the marker is not written', '( set -o noclobber; echo "$2" > "$1" ) 2>/dev/null', '( set -o noclobber; echo "$2" > /dev/null ) 2>/dev/null'),
    O('once_take_without_check', 'the marker is taken without looking for it first (the refusal text is lost)', '  c2_once_check "$1" "$3"\n  mkdir -p', '  mkdir -p'),
    O('rerun_log_not_required', 'a re-run without the logged decision starts', '|| c2_refuse "the re-run log (RERUN_LOG)', '|| echo "the re-run log (RERUN_LOG)'),
    O('rerun_job_not_checked', 'a re-run without a job id goes on', '|| c2_refuse "the re-run job (RERUN_JOB)', '|| echo "the re-run job (RERUN_JOB)'),
    O('rerun_without_first_run', 'a re-run without a first run (no marker) goes on', '|| c2_refuse "RERUN needs the marker', '|| echo "RERUN needs the marker'),
    O('sacct_failure_ignored', 'an unreadable scheduler record is not a refusal of its own', '|| c2_refuse "sacct could not read job', '|| echo "sacct could not read job'),
    O('infra_states_widened', 'FAILED and CANCELLED count as infrastructure failures', "/^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/' | tr", "/^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE|FAILED|CANCELLED)/' | tr"),
    O('no_ground_not_refused', 'a record without an infrastructure state does not refuse', '|| c2_refuse "the scheduler\'s record of job', '|| echo "the scheduler\'s record of job'),
    O('attempt_limit_off', 'a task may be re-run any number of times', '[ "$n" -lt 2 ] || c2_refuse "task $t was re-run', '[ "$n" -lt 99 ] || c2_refuse "task $t was re-run'),
    O('attempts_counted_in_the_wrong_field', 'the attempts of a task are never counted', '$i ~ /^tasks=/', '$i ~ /^task=/'),
    O('task_numbers_not_stripped', 'an array task keeps its job id in the list', 'sub(/^[0-9]+_/, "", n)', 'sub(/^[0-9]+x/, "", n)'),
    O('plain_job_not_task_zero', 'a plain job is not task 0', 'else { n = 0 }', 'else { n = 1 }'),
    O('rerun_note_not_written', 'the re-run line is not written into the marker', 'record=${RECORD// /_} log=$3" >> "$1"', 'record=${RECORD// /_} log=$3" >> /dev/null'),
]
RMUTANTS = [
    R('submit_marker_check_dropped', 'a deleted replay directory with its marker still there is not noticed in a dry run', '  c2_once_check "$ONCE" "a replay of the root $NAME"\n', '  :\n'),
    R('submit_marker_not_taken', 'the replay takes no marker', '  c2_once_take "$ONCE" "FIRST $(date -Is)', '  : "$ONCE" "FIRST $(date -Is)'),
    R('submit_rerun_gate_dropped', 'a re-run needs no evidence', '  c2_rerun_gate "$ONCE" "${RERUN_JOB:-}" "${RERUN_LOG:-}"', '  TASKS=0; RECORD=x; : "$ONCE" "${RERUN_JOB:-}" "${RERUN_LOG:-}"'),
    R('submit_retry_errors_back', 'the array runs with --retry-errors again', 'XRUN=""; ARRAY="0-$((NS - 1))"', 'XRUN=",EXTRA=--retry-errors"; ARRAY="0-$((NS - 1))"'),
    R('submit_array_all_tasks', 'a re-run covers the whole array, not the failed tasks', '  ARRAY=$TASKS\n', '  ARRAY="0-$((NS - 1))"\n'),
    R('submit_rerun_note_dropped', 'a re-run is not recorded in the marker', '  c2_rerun_note "$ONCE" "$RERUN_JOB" "$RERUN_LOG"\n', '  :\n'),
]
# ---- version 4 (M4): the gate comparison, the two-stage arm marker, the gate job, the second issue
MUTANTS += [
    M('env_check_comparison_error_passes', 'a comparison that cannot be made counts as a pass', r'''            probs = [f"the comparison could not be made: {type(e).__name__}: {e}"]''', '            probs = []'),
    M('env_check_seal_without_record_passes', 'a seal that holds no record is not refused by env-check', r'''    probs = [] if seal.get("env_record_sha256") else ["SEAL2.json holds no env_record_sha256: the seal has no record of the weights and of the environment"]''', '    probs = []'),
    M('env_check_record_outcome_always_pass', 'the record says PASS whatever was found', r'''"outcome": "FAIL" if probs else "PASS"''', '"outcome": "PASS"'),
    M('env_check_record_not_written', 'env-check writes no record', r'''    if getattr(a, "out", None):''', '    if False:'),
    M('env_check_record_without_bytes', 'the record does not count the bytes hashed', r'''"weight_bytes": sum(Path(p).stat().st_size for p in rec["weights"] if Path(p).is_file())''', '"weight_bytes": 0'),
    M('env_check_record_without_seal_hash', 'the record does not name the seal it compared with', r'''"seal_sha256": FS.sha256_file(seal_path), "record": str(rp)''', '"seal_sha256": "", "record": str(rp)'),
    M('env_check_differences_dropped', 'the differences are not looked for', r'''            probs = env_differences(rec, found)''', '            probs = []'),
    M('env_check_record_without_package_count', 'the record does not count the packages found', r'''"n_packages_found": len(found["pip_freeze"])''', '"n_packages_found": 0'),
]
OMUTANTS += [
    O('stage2_without_marker_text', 'stage 2 without a marker is refused by another rule', r'''  [ -s "$1" ] || c2_refuse "no stage 2 without stage 1: the marker $1 is missing" 3''', '  [ -s "$1" ] || echo "no stage 2 without stage 1: the marker $1 is missing"'),
    O('stage2_without_stage1_allowed', 'stage 2 starts although stage 1 did not finish', r'''  grep -q '^STAGE1_DONE ' "$1" || c2_refuse "stage 1 did not finish ($1 has no STAGE1_DONE line): no stage 2" 3''', '''  grep -q '^STAGE1_DONE ' "$1" || echo "stage 1 did not finish ($1 has no STAGE1_DONE line): no stage 2"'''),
    O('stage2_lock_not_taken', 'stage 2 takes no lock', r'''( set -o noclobber; echo "$(date -Is) $2" > "$1.STAGE2" ) 2>/dev/null''', '( set -o noclobber; echo "$(date -Is) $2" > /dev/null ) 2>/dev/null'),
    O('stage2_lock_overwritten', 'the stage 2 lock is overwritten by a second stage 2', r'''( set -o noclobber; echo "$(date -Is) $2" > "$1.STAGE2" )''', '( echo "$(date -Is) $2" > "$1.STAGE2" )'),
    O('stage2_second_allowed', 'a second stage 2 only prints the refusal', r'''|| c2_refuse "the stage 2 lock $1.STAGE2 exists:''', '|| echo "the stage 2 lock $1.STAGE2 exists:'),
    O('stage1_done_twice', 'stage 1 may be finished twice', r'''  ! grep -q '^STAGE1_DONE ' "$1" || c2_refuse "stage 1 was finished before: $1 has a STAGE1_DONE line" 3''', '''  ! grep -q '^STAGE1_DONE ' "$1" || echo "stage 1 was finished before: $1 has a STAGE1_DONE line"'''),
    O('stage1_done_not_written', 'the end of stage 1 is not written into the marker', r'''  echo "STAGE1_DONE $(date -Is) $2" >> "$1"''', '  echo "STAGE1_DONE $(date -Is) $2" >> /dev/null'),
    O('stage1_done_without_marker', 'stage 1 may end without a marker', r'''  [ -s "$1" ] || c2_refuse "stage 1 cannot be finished: there is no marker $1 (c2_once_take first)" 3''', '  [ -s "$1" ] || echo "stage 1 cannot be finished: there is no marker $1"'),
    O('stage2_line_not_written', 'the start of stage 2 is not written into the marker', r'''  echo "STAGE2 $(date -Is) $2" >> "$1"''', '  echo "STAGE2 $(date -Is) $2" >> /dev/null'),
]
LMUTANTS += [
    L('gate_script_not_submitted', 'the gate is the old no-op job again', r'''"$CODE/scripts/bouchet/frz_c2_gate.sbatch") || fail_launch "the gate job could not be submitted"''', '--wrap true) || fail_launch "the gate job could not be submitted"'),
    L('gate_without_seal_variable', 'the gate job gets no SEAL variable', r'''GATE=$(CODE=$CODE BASE=$BASE SEAL=$SEAL sbatch''', 'GATE=$(CODE=$CODE BASE=$BASE sbatch'),
    L('env_record_not_required_in_flat', 'a seal without a record of the environment is accepted', r'''[ -n "$(flat env_record_sha256)" ] || die "the seal holds no record''', '[ -n "$(flat env_record_sha256)" ] || echo "the seal holds no record'),
    L('env_record_file_not_required', 'a missing ENV_RECORD.json is not noticed first', 'need "$SEALDIR/ENV_RECORD.json"\n', ': "$SEALDIR/ENV_RECORD.json"\n'),
    L('env_record_hash_not_checked', 'an altered ENV_RECORD.json is accepted', r'''|| die "ENV_RECORD.json does not hash to the sealed value''', '|| echo "ENV_RECORD.json does not hash to the sealed value'),
    L('gate_script_not_required', 'a code dir without the gate script is accepted', r'''frz_c2_done.sh frz_c2_gate.sbatch; do''', 'frz_c2_done.sh; do'),
    L('stage2_lock_not_refused', 'an existing stage 2 lock does not stop the launch', r'''[ ! -e "$BASE/ARMS.ONCE.STAGE2" ] || die''', '[ ! -e "$BASE/ARMS.ONCE.STAGE2" ] || echo'),
    L('stage2_rule_not_required', 'an arm scorer script without the stage 2 rule is accepted', r'''grep -q 'c2_stage2_take' "$CODE/scripts/bouchet/frz_c2_arms.sbatch" || die''', '''grep -q 'c2_stage2_take' "$CODE/scripts/bouchet/frz_c2_arms.sbatch" || echo'''),
    L('closure_not_cancelled', 'a failed launch does not cancel the jobs behind the gate that it never recorded', r'''    ALLC=$(echo "$KNOWN $SWEEP $CLOS" |''', '    ALLC=$(echo "$KNOWN $SWEEP" |'),
    L('closure_seed_wrong', 'the closure starts from no job', r'''CLOS=$(dependents_of "${GATE:-0}"''', 'CLOS=$(dependents_of "0"'),
    L('relaunch_log_not_required', 'the second issue needs no logged decision', r'''\  ]] || die "RELAUNCH=1 needs RELAUNCH_LOG=''', '''\  ]] || echo "RELAUNCH=1 needs RELAUNCH_LOG='''),
    L('relaunch_marker_not_required', 'the second issue does not ask for the gate job\'s marker', r'''[ -s "$LJ" ] && [ -s "$BASE/GATE_CANCELLED" ] && grep -q''', '[ -s "$LJ" ] && grep -q'),
    L('relaunch_outcome_not_required', 'the second issue does not ask for the outcome FAIL', r'''&& grep -q '"outcome": "FAIL"' "$BASE/GATE_CHECK.json" 2>/dev/null ||''', '||'),
    L('relaunch_after_launcher_failure', 'a launcher failure is no obstacle to the second issue', r'''[ ! -e "$BASE/LAUNCH_FAILED" ] || die "$BASE/LAUNCH_FAILED exists: a launch''', '''[ ! -e "$BASE/LAUNCH_FAILED" ] || echo "$BASE/LAUNCH_FAILED exists: a launch'''),
    L('relaunch_third_issue_allowed', 'a third issue is not refused', r'''[ ! -e "$BASE/cancelled_launch_1" ] || die "the launcher was issued twice''', '''[ ! -e "$BASE/cancelled_launch_1" ] || echo "the launcher was issued twice'''),
    L('relaunch_seal_not_compared', 'another seal is accepted', r'''[ "$(jget seal_sha256)" = "$(sha_of "$SEAL")" ] && ''', 'true && '),
    L('relaunch_code_not_compared', 'another code dir is accepted', r'''[ "$(jget code)" = "$CODE" ] && ''', 'true && '),
    L('relaunch_launcher_not_compared', 'another launcher is accepted', r'''[ "$(jget launcher_sha256)" = "$(sha_of "$0")" ] || die "the cancelled launch used another''', '''true || die "the cancelled launch used another'''),
    L('relaunch_empty_sacct_accepted', 'an empty scheduler record counts as evidence', r'''&& [ -n "$SA" ] || die "sacct cannot read''', '|| die "sacct cannot read'),
    L('relaunch_ran_job_only_printed', 'a job that ran does not stop the second issue', r'''[ -z "$BAD" ] || die "jobs of the cancelled launch are not''', '''[ -z "$BAD" ] || echo "jobs of the cancelled launch are not'''),
    L('relaunch_state_not_checked', 'a job that is not cancelled passes', r'''$2 ~ /^CANCELLED/ && ''', ''),
    L('relaunch_elapsed_not_checked', 'a job that ran for some time passes', r'''$3 == "00:00:00" && ''', ''),
    L('relaunch_node_not_checked', 'a job that was given a node passes', r''' && $4 ~ /^None/''', ''),
    L('relaunch_gate_and_marker_not_exempt', 'the gate and the marker job must be cancelled too', r'''$1 != g && $1 != m && !(''', '!('),
    L('relaunch_files_not_moved', 'the files of the cancelled launch stay where they are', r'''    mv "$e" "$BASE/cancelled_launch_1/" && MOVED+=(''', '    : "$e" "$BASE/cancelled_launch_1/" && MOVED+=('),
    L('relaunch_replay_marker_not_moved', 'the replay markers stay where they are', r'''for t in "$TVB/$name" "$TVB/$name.ONCE"; do''', 'for t in "$TVB/$name"; do'),
    L('relaunch_replay_dir_not_moved', 'the replay directories stay where they are', r'''for t in "$TVB/$name" "$TVB/$name.ONCE"; do''', 'for t in "$TVB/$name.ONCE"; do'),
    L('refusal_does_not_move_back', 'a refusal after the move leaves the files moved', r'''die() { echo "REFUSED: $*" >&2; undo_moves; exit 2; }''', 'die() { echo "REFUSED: $*" >&2; exit 2; }'),
    L('relaunch_dryrun_moves', 'a dry run of the second issue moves the files', r'''if [ "$DRYRUN" = 1 ]; then echo "RELAUNCH validated''', '''if [ "$DRYRUN" = 2 ]; then echo "RELAUNCH validated'''),
    L('relaunch_not_recorded', 'the new LAUNCH.json does not name the logged decision', r'''[ -z "$RELINE" ] || echo "$RELINE"''', '[ -z "$RELINE" ] || :'),
    L('relaunch_value_not_checked', 'RELAUNCH=2 counts as 1', r'''[ "$RELAUNCH" = 1 ] || die "RELAUNCH must be 1''', '''[ "$RELAUNCH" = 1 ] || echo "RELAUNCH must be 1'''),
]
GSRC = "scripts/bouchet/frz_c2_gate.sbatch"
GTESTS = ["pipeline/tests/test_frz_c2_confirm.py"]


def G(mid: str, desc: str, old: str, new: str, nth: int = 1) -> Mutant:
    return Mutant(mid, desc, GSRC, old, new, list(GTESTS), nth)


GMUTANTS = [
    G('gate_first_cancel_dropped', 'the gate does not cancel the jobs it knows from LAUNCH.json', r'''  if [ -n "${ALL// /}" ]; then scancel $ALL 2>/dev/null; fi''', '  :'),
    G('gate_closure_dropped', 'the gate does not look for the jobs that wait behind it', r'''  closure=$(dependents_of "$ME" "${PFX}_done" | tr '\n' ' ')''', '  closure=""'),
    G('gate_cancels_the_marker', 'the marker job is cancelled too', r'''grep -vx "$ME" | grep -vx "${marker:-0}" | sort -u''', 'grep -vx "$ME" | sort -u'),
    G('gate_cancels_itself', 'the gate job cancels itself', r'''grep -E '^[0-9]+$' | grep -vx "$ME" |''', "grep -E '^[0-9]+$' |"),
    G('gate_marker_not_spared_by_name', 'without LAUNCH.json the marker job is not spared', r'''id[i] != seed && nm[i] != keep''', 'id[i] != seed'),
    G('gate_hold_dropped', 'a job that will not go is not held', r'''then scontrol hold $UNC 2>/dev/null; fi''', 'then :; fi'),
    G('gate_unverified_cancel_exit_lost', 'an unverified cancellation ends with the exit code of a plain failure', r'''final=7;''', 'final=6;'),
    G('gate_pass_never_set', 'a matching environment is not a pass', r'''if [ "$RC" = 0 ]; then PASS=1; fi''', 'if [ "$RC" = 0 ]; then PASS=0; fi'),
    G('gate_always_passes', 'a difference is a pass', r'''if [ "$RC" = 0 ]; then PASS=1; fi''', 'PASS=1'),
    G('gate_signal_ignored', 'a signal does not end the gate job', r'''trap 'exit 143' TERM INT HUP USR1''', "trap '' TERM INT HUP USR1"),
    G('gate_record_not_written', 'the gate writes no record', r'''  } > "$BASE/GATE_CHECK.json" 2>/dev/null''', '  } > /dev/null 2>/dev/null'),
    G('gate_cancelled_marker_not_written', 'the gate leaves no marker of a cancelled launch', r'''( set -o noclobber; echo "$(date -Is) gate job $ME cancelled the launch: $REASON" > "$BASE/GATE_CANCELLED" ) 2>/dev/null || true''', 'true'),
    G('gate_difference_exit_code_lost', 'a difference ends with the exit code of a failed check', r'''    5) final=5;''', '    5) final=6;'),
    G('gate_failed_check_exit_code_lost', 'a check that could not be completed ends with the exit code of a difference', r'''    *) final=6;''', '    *) final=5;'),
    G('gate_env_record_not_asked_for', 'env-check is not asked for its record', r'''--out "$BASE/GATE_ENV_CHECK.json" ''', ''),
    G('gate_cancel_not_repeated', 'a cancel that did not take is not repeated', r'''    left=$(still_queued); [ -n "${left// /}" ] || break''', '    left=""; [ -n "${left// /}" ] || break'),
    G('gate_leftover_not_looked_for', 'the queue is not looked at after the cancel', r'''  UNC=$(still_queued)''', '  UNC=""'),
    G('gate_pass_writes_no_record', 'a pass leaves no record', r'''    write_record PASS 0''', '    :'),
    G('gate_failure_exits_zero', 'a cancelled launch ends with exit code 0', '  exit "$final"\n}', '  exit 0\n}'),
]


RESRC = "scripts/bouchet/frz_c2_resubmit.sh"


def X(mid: str, desc: str, old: str, new: str, nth: int = 1) -> Mutant:
    return Mutant(mid, desc, RESRC, old, new, list(LTESTS), nth)


XMUTANTS = [
    X('resubmit_log_not_required', 'a second submission needs no logged decision', r'''\  ]] || die "the second submission of a root needs RESUBMIT_LOG=''', '''\  ]] || echo "the second submission of a root needs RESUBMIT_LOG='''),
    X('resubmit_seal_not_compared', 'another seal is accepted', r'''[ "$(jget seal_sha256)" = "$(sha_of "$SEAL")" ] && ''', 'true && '),
    X('resubmit_code_not_compared', 'another code dir is accepted', r'''[ "$(jget code)" = "$CODE" ] && ''', 'true && '),
    X('resubmit_launcher_not_compared', 'another launcher is accepted', r'''[ "$(jget launcher_sha256)" = "$(sha_of "$CODE/scripts/bouchet/frz_c2_confirm.sh")" ] || die "another seal''', '''true || die "another seal'''),
    X('resubmit_seal_files_not_checked', 'a code dir that differs from SEAL2 is accepted', r'''SEAL2.files.sha256" >/dev/null 2>&1) || die "the code dir differs from the files of SEAL2''', '''SEAL2.files.sha256" >/dev/null 2>&1) || echo "the code dir differs from the files of SEAL2'''),
    X('resubmit_first_seal_not_checked', 'a code dir that differs from the first seal is accepted', r'''SEAL1_HASHES.txt >/dev/null 2>&1) || die''', '''SEAL1_HASHES.txt >/dev/null 2>&1) || echo'''),
    X('resubmit_unknown_root_accepted', 'a root that is not in the table is not refused as such', r'''[ -n "$ROW" ] || die "$R is not a chain root''', '''[ -n "$ROW" ] || echo "$R is not a chain root'''),
    X('resubmit_second_submission_allowed', 'a second submission of the same root is not refused first', r'''[ ! -e "$BASE/$R.RESUBMITTED" ] || die "$BASE/$R.RESUBMITTED exists''', '''[ ! -e "$BASE/$R.RESUBMITTED" ] || echo "$BASE/$R.RESUBMITTED exists'''),
    X('resubmit_after_the_arm_scorer_ran', 'an arm scorer that has run does not stop the second submission', r'''do [ ! -e "$BASE/$x" ] || die "$BASE/$x exists: the arm scorer''', '''do [ ! -e "$BASE/$x" ] || echo "$BASE/$x exists: the arm scorer'''),
    X('resubmit_empty_sacct_accepted', 'an empty scheduler record counts as evidence', r'''&& [ -n "$SA" ] || die "sacct cannot read the jobs of the root''', '''|| die "sacct cannot read the jobs of the root'''),
    X('resubmit_failed_state_not_checked', 'a first job that did not fail passes', r'''$1 == v && $2 ~ /^FAILED/ && $3 != "0:0"''', '''$1 == v && $3 != "0:0"'''),
    X('resubmit_exit_code_not_checked', 'a first job that failed with exit code 0 passes', r'''$1 == v && $2 ~ /^FAILED/ && $3 != "0:0"''', '''$1 == v && $2 ~ /^FAILED/'''),
    X('resubmit_later_state_not_checked', 'a later job in another state passes', r'''!($2 ~ /^(PENDING|CANCELLED)/ && $4 == "00:00:00"''', '''!($4 == "00:00:00"'''),
    X('resubmit_later_elapsed_not_checked', 'a later job that ran for some time passes', r'''&& $4 == "00:00:00" && $5 ~ /^None/)''', '''&& $5 ~ /^None/)'''),
    X('resubmit_later_node_not_checked', 'a later job that was given a node passes', r'''&& $4 == "00:00:00" && $5 ~ /^None/)''', '''&& $4 == "00:00:00")'''),
    X('resubmit_started_jobs_only_printed', 'jobs that started do not stop the second submission', r'''[ -z "$BAD" ] || die "jobs behind the first job''', '''[ -z "$BAD" ] || echo "jobs behind the first job'''),
    X('resubmit_running_arm_scorer_accepted', 'a running arm scorer does not stop the second submission', r'''$2 !~ /^PENDING/ { print $1 }')" ] || die''', '''$2 !~ /^PENDING/ { print $1 }')" ] || echo'''),
    X('resubmit_dryrun_changes_things', 'a dry run goes on', r'''if [ "$DRYRUN" = 1 ]; then echo "PLAN''', '''if [ "$DRYRUN" = 2 ]; then echo "PLAN'''),
    X('resubmit_right_not_recorded', 'the right is taken without a record', r'''log=$RESUBMIT_LOG" > "$BASE/$R.RESUBMITTED" )''', '''log=$RESUBMIT_LOG" > /dev/null )'''),
    X('resubmit_root_dir_not_moved', 'the first attempt stays where it is', r'''move_aside "$BASE/$R" "$BASE/resubmitted/$R.attempt1"''', ''': "$BASE/$R" "$BASE/resubmitted/$R.attempt1"'''),
    X('resubmit_replay_dir_not_moved', 'the first replay directory and marker stay where they are', r'''for t in "$TVB/$R" "$TVB/$R.ONCE"; do if [ -e "$t" ]; then move_aside''', '''for t in; do if [ -e "$t" ]; then move_aside'''),
    X('resubmit_no_new_replay', 'the replay is not submitted again', r'''if [ -n "$OLDCOL" ]; then''', '''if false; then'''),
    X('resubmit_arm_scorer_not_repointed', 'the arm scorer keeps waiting for the old jobs', r'''  scontrol update JobId="$ARMS" Dependency="afterany:$ADEP" ||''', '''  : update JobId="$ARMS" Dependency="afterany:$ADEP" ||'''),
    X('resubmit_marker_not_repointed', 'the marker job keeps waiting for the old jobs', r'''  scontrol update JobId="$MARK" Dependency="afterany:$ADEP:$ARMS" ||''', '''  : update JobId="$MARK" Dependency="afterany:$ADEP:$ARMS" ||'''),
    X('resubmit_followers_not_repointed', 'a root that waits for this one keeps waiting for the old last job', r'''for f in $SEC; do scontrol update''', '''for f in; do scontrol update'''),
    X('resubmit_old_jobs_not_cancelled', 'what is left of the first attempt is not cancelled', r'''if [ -n "${OLDCLOSE// /}" ]; then scancel $OLDCLOSE 2>/dev/null || true; fi''', ''':'''),
    X('resubmit_dependents_cancelled_too', 'the arm scorer, the marker job and the followers are cancelled with the old jobs', r'''dependents_of "$OLDIDS $OLDCOL" "$KEEP $NEWIDS"''', '''dependents_of "$OLDIDS $OLDCOL" "$NEWIDS"'''),
    X('resubmit_failure_keeps_the_right', 'a failed second submission uses up the right', r'''  rm -f "$BASE/$R.RESUBMITTED"; rmdir''', '''  rmdir'''),
    X('resubmit_failure_does_not_put_back', 'a failed second submission leaves the first attempt moved', 'mv "${MOVED[$i]#*|}" "${MOVED[$i]%%|*}" 2>/dev/null || true; done\n  rm -f', ': ; done\n  rm -f'),
    X('resubmit_failure_keeps_new_jobs', 'a failed second submission leaves its new jobs queued', r'''  if [ -n "${ALLN// /}" ]; then scancel $ALLN 2>/dev/null || true; fi''', '''  :'''),
    X('resubmit_record_not_written', 'no record of the second submission', r'''echo "}"; } > "$BASE/RESUBMIT_$R.json"''', '''echo "}"; } > /dev/null'''),
]


MUTANTS += [
    M('env_record_unnamed_file_refuses', 'a file in use that the first seal does not name refuses the sealing', r'''    changed = [p for p in sorted(first) if weights.get(p) != first[p]]''', '''    changed = [p for p, h in weights.items() if first.get(p) != h]'''),
    M('env_record_named_file_not_refused', 'a file the first seal names and that differs does not refuse', r'''    changed = [p for p in sorted(first) if weights.get(p) != first[p]]''', '''    changed = []'''),
    M('env_record_unnamed_not_listed', 'the files that the first seal does not name are not listed', r'''    unnamed = {p: {"sha256": weights[p], "bytes": Path(p).stat().st_size} for p in in_use if p not in first}''', '''    unnamed = {}'''),
    M('env_record_only_named_files_hashed', 'only the files the first seal names are hashed', r'''    weights = hash_weights(sorted(set(first) | set(in_use)), a.workers)''', '''    weights = hash_weights(sorted(first), a.workers)\n    in_use = [p for p in in_use if p in weights]'''),
    M('env_record_dirs_not_recorded', 'the model directories are not recorded', r'''rec.update({"weight_dirs": mdirs,''', '''rec.update({"weight_dirs": [],'''),
    M('env_check_new_files_not_looked_for', 'a new file in a model directory is not noticed by env-check', r'''set(files_in_dirs(rec.get("weight_dirs") or []))''', '''set()'''),
    M('env_record_every_directory_searched', 'a directory without weights is searched too', r'''    in_use = files_in_dirs(mdirs)''', '''    in_use = files_in_dirs(dirs)'''),
    M('model_dirs_accepts_any_directory', 'every directory counts as a model directory', r'''if any(Path(f).suffix in WEIGHT_SUFFIXES for f in files_in_dirs([d])))''', '''if True)'''),
    M('files_in_dirs_goes_below', 'a model directory is read with its subdirectories', r'''out |= {str(f) for f in Path(d).iterdir() if f.is_file()}''', '''out |= {str(f) for f in Path(d).rglob("*") if f.is_file()}'''),
]


TARGETS = {"module": (SRC, TESTS, MUTANTS, "results/confirm2/kit/mutants_c2_seal.json"), "launcher": (LSRC, LTESTS, LMUTANTS, "results/confirm2/kit/mutants_frz_c2_confirm.json"),
           "once": (OSRC, OTESTS, OMUTANTS, "results/confirm2/kit/mutants_frz_c2_once.json"), "replay": (RSRC, OTESTS, RMUTANTS, "results/confirm2/kit/mutants_frz_c2_tv_submit.json"),
           "audit": (ASRC, ATESTS, AMUTANTS, "results/confirm2/kit/mutants_c2_log_audit.json"),
           "gate": (GSRC, GTESTS, GMUTANTS, "results/confirm2/kit/mutants_frz_c2_gate.json"),
           "resubmit": (RESRC, LTESTS, XMUTANTS, "results/confirm2/kit/mutants_frz_c2_resubmit.json")}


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


def run_parallel(a, todo, T) -> int:
    """Split the mutants over `a.jobs` child processes of this same module (round robin), wait for all, merge their result files into a.out."""
    shards = [todo[k::a.jobs] for k in range(a.jobs) if todo[k::a.jobs]]
    tmp = Path(tempfile.mkdtemp(prefix="c2seal_par_"))
    procs = []
    for k, sh in enumerate(shards):
        procs.append((subprocess.Popen([sys.executable, "-m", "tools.c2_seal_mutants", "--target", a.target, "--only", ",".join(m.id for m in sh), "--out", str(tmp / f"s{k}.json"), "--timeout", str(a.timeout)],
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
    order = {m.id: i for i, m in enumerate(T[2])}
    results.sort(key=lambda r: order[r["id"]])
    out = {"module": T[0], "module_sha256": fp(REPO / T[0]), "tests": T[1], "tests_sha256": fp(REPO / T[1][0]), "baseline": base, "n_mutants": len(results), "n_caught": sum(1 for r in results if r["caught"] is True),
           "missed": [r["id"] for r in results if r["caught"] is False], "undecided": [r["id"] for r in results if r["caught"] is None], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    for r in results:
        print(f"{'CAUGHT' if r['caught'] else 'MISSED' if r['caught'] is False else 'UNDECIDED'} {r['id']}" + (f"  <- {r['first_failure']}" if r["first_failure"] else ""))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught (of {len(todo)} asked); missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == len(todo) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--target", choices=sorted(TARGETS), default="module", help="module = pipeline/eval/c2_seal.py against test_c2_seal.py; launcher = scripts/bouchet/frz_c2_confirm.sh against test_frz_c2_confirm.py; once = frz_c2_once.sh and replay = frz_c2_tv_submit.sh against test_c2_tv_scripts.py")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true", help="only verify that every old text occurs in the module")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--jobs", type=int, default=1, help="run the mutants in this many parallel processes (each with its own copy of pipeline/) and merge the result files")
    a = ap.parse_args(argv)
    T = TARGETS[a.target]
    SRC_, TESTS_, MUTS_ = T[0], T[1], T[2]
    if a.out is None:
        a.out = REPO / T[3]
    todo = [m for m in MUTS_ if not a.only or m.id in a.only.split(",")]
    if a.jobs > 1 and not a.check:
        return run_parallel(a, todo, T)
    ids = [m.id for m in MUTS_]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate mutant ids")
    src = REPO / SRC_
    text = src.read_text()
    for m in MUTS_:
        apply(text, m)
        if m.new == m.old:
            raise SystemExit(f"mutant {m.id} changes nothing")
    if a.check:
        print(f"{len(todo)} of {len(MUTS_)} mutants: every old text occurs")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="c2seal_mut_"))
    results = []
    try:
        copy_tree(tmp)
        import shutil as _sh
        _sh.copytree(REPO / "scripts", tmp / "scripts")                # every target: the tests of the module read the committed list and the presets from scripts/ too
        if (REPO / "data").is_dir():
            os.symlink(REPO / "data", tmp / "data")
        target = tmp / SRC_
        rc, tail, _ = run_pytest(tmp, TESTS_, a.timeout)
        base = {"rc": rc, "tail": tail}
        if rc != 0:
            print("the unmutated copy fails its tests: no mutant can be decided\n" + tail, file=sys.stderr)
            return 3
        for m in todo:
            t0 = time.time()
            target.write_text(apply(text, m))
            try:
                rc, tail, first = run_pytest(tmp, TESTS_, a.timeout)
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
    out = {"module": SRC_, "module_sha256": fp(src), "tests": TESTS_, "tests_sha256": fp(REPO / TESTS_[0]), "baseline": base, "n_mutants": len(results), "n_caught": sum(1 for r in results if r["caught"] is True),
           "missed": [r["id"] for r in results if r["caught"] is False], "undecided": [r["id"] for r in results if r["caught"] is None], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught; missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == out["n_mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
