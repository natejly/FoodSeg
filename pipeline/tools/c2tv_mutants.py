"""c2tv_mutants: hand-made mutants of the sealed-mode replay (pipeline/eval/c2_threevol.py and the scripts/bouchet/frz_c2_tv* job scripts; track MAIN/confirm2), each of which must be killed by the tests of
pipeline/tests/test_c2_threevol.py (module) or pipeline/tests/test_c2_tv_scripts.py (scripts).

    PYTHONPATH=pipeline:. python3 -m tools.c2tv_mutants [--out results/fullplates/c2tv/mutants_c2tv.json] [--only ID,ID] [--check] [--timeout S]

A copy of `pipeline/` and `scripts/` is made in a temporary directory ONCE (the working tree is never touched); for every mutant ONE exact source replacement is applied to the copy of its file (the old text must
occur; `nth` picks the occurrence), the tests of the mutant's file are run on the copy (`pytest -x`, no bytecode written) and the file is restored.  A mutant is CAUGHT when pytest ends with test failures (exit code 1)
and names a failing test; a mutant that makes the module unimportable (a collection error) is INVALID and counts as not caught; the unmutated copy must pass first.  `--check` only verifies that every old text occurs.
The result file lists every mutant, whether it was caught and the first failing test; exit code 0 iff every mutant is caught.  The counts are reported as they are.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from tools.s3deasy_mutants import REPO

MOD = "pipeline/eval/c2_threevol.py"
MOD_TESTS = ["pipeline/tests/test_c2_threevol.py"]
SCRIPT_TESTS = ["pipeline/tests/test_c2_tv_scripts.py"]
SUBMIT = "scripts/bouchet/frz_c2_tv_submit.sh"
SBATCH = "scripts/bouchet/frz_c2_tv.sbatch"
FETCH = "scripts/bouchet/frz_c2_tv_fetch.sh"


@dataclass
class Mutant:
    id: str
    desc: str
    file: str
    old: str
    new: str
    tests: list[str] = field(default_factory=list)
    nth: int = 1


def M(mid, desc, old, new, nth=1):
    return Mutant(mid, desc, MOD, old, new, list(MOD_TESTS), nth)


def S(mid, desc, file, old, new, nth=1):
    return Mutant(mid, desc, file, old, new, list(SCRIPT_TESTS), nth)


MUTANTS = [
    # ---- the seal: missing, malformed
    M("no_seal_path_accepted", "an empty or missing seal path is not refused as such", '    if path is None or str(path) == "":', "    if False:"),
    M("missing_seal_file_not_refused", "a seal file that does not exist is not refused", '    if not p.is_file():\n        raise SealRefused(f"REFUSED: the seal {str(p)!r} does not exist', '    if False:\n        raise SealRefused(f"REFUSED: the seal {str(p)!r} does not exist'),
    M("seal_not_json_not_refused", "a seal that is not JSON crashes instead of being refused", "    except ValueError as e:\n        raise SealRefused(f\"REFUSED: the seal {str(p)!r} is not JSON", "    except KeyError as e:\n        raise SealRefused(f\"REFUSED: the seal {str(p)!r} is not JSON"),
    M("seal_not_an_object_accepted", "a JSON list is taken for a seal", "    if not isinstance(seal, dict):", "    if False:"),
    M("schema_key_dropped", "the seal's scene_list_sha256 is no longer required", 'REQUIRED_KEYS = ("files", "lists", "scene_ids", "scene_list_sha256", "meta_sha256", "commit")', 'REQUIRED_KEYS = ("files", "lists", "scene_ids", "meta_sha256", "commit")'),
    M("schema_meta_key_dropped", "the seal's meta_sha256 is no longer required", 'REQUIRED_KEYS = ("files", "lists", "scene_ids", "scene_list_sha256", "meta_sha256", "commit")', 'REQUIRED_KEYS = ("files", "lists", "scene_ids", "scene_list_sha256", "commit")'),
    M("seal_without_files_accepted", "a seal that hashes no file is accepted", 'if not isinstance(seal["files"], dict) or not seal["files"]:', 'if not isinstance(seal["files"], dict):'),
    M("seal_without_lists_accepted", "a seal that names no list is accepted", 'if not isinstance(seal["lists"], dict) or not seal["lists"]:', 'if not isinstance(seal["lists"], dict):'),
    M("empty_scene_ids_accepted", "a seal with no scene id is accepted", "if not isinstance(ids, list) or not ids or not all(", "if not isinstance(ids, list) or not all("),
    M("non_string_scene_ids_accepted", "a seal whose scene ids are not strings is accepted", " or not all(isinstance(i, str) and i for i in ids):", " or False:"),
    M("duplicate_scene_ids_accepted", "a seal that repeats a scene id is accepted", "    if len(set(ids)) != len(ids):", "    if False:"),
    M("seal_without_commit_accepted", "a seal that records no commit is accepted", '    if not isinstance(seal["commit"], str) or not seal["commit"].strip():', "    if False:"),
    # ---- the verification
    M("verification_result_ignored", "the problems of the verification do not stop the run", "    if probs:\n        raise SealRefused(f\"REFUSED: the seal does not verify", "    if False:\n        raise SealRefused(f\"REFUSED: the seal does not verify"),
    M("meta_missing_not_a_problem", "a missing META.json is not reported as such", "    if not meta.is_file():", "    if False:"),
    M("meta_path_wrong", "META.json is looked for under another name", 'Path(seal_path).parent / "META.json"', 'Path(seal_path).parent / "META2.json"'),
    M("unreadable_root_lists_crash", "an unreadable list of the root is a traceback, not a refusal", "    except (OSError, ValueError) as e:\n        return [f\"the root's lists T0 / T2 cannot be read", "    except KeyError as e:\n        return [f\"the root's lists T0 / T2 cannot be read"),
    M("os_error_in_verification_crashes", "an unreadable file during the verification is a traceback, not a refusal", "    except OSError as e:                                                                        # a file of the seal that cannot be read", "    except KeyError as e:                                                                        # a file of the seal that cannot be read"),
    M("lists_of_the_root_not_passed", "the verification gets an empty T0 list", 'lists = {c: FS.read_list(root / "lists" / f"{c}.txt") for c in ("T0", "T2")}', 'lists = {c: ({} if c == "T0" else FS.read_list(root / "lists" / f"{c}.txt")) for c in ("T0", "T2")}'),
    # ---- the root, the name, the variant, the bases
    M("variant_not_checked", "any sensor variant is accepted", "    if variant not in VARIANTS:", "    if False:"),
    M("variant_set_widened", "main is a sensor variant", 'VARIANTS = ("iphone_v2", "v3b_nom", "v3b_high")', 'VARIANTS = ("iphone_v2", "v3b_nom", "v3b_high", "main")'),
    M("unknown_root_name_accepted", "a root that the seal does not list (or lists without a T2 list) is not refused as such", "    if not isinstance(entry, dict) or CAP not in entry:", "    if False:"),
    M("root_not_under_the_base_accepted", "a root anywhere is accepted", "    if root_r.name != name or root_r.parent != base:", "    if False:"),
    M("root_name_not_compared", "the root's directory name need not be the name", "    if root_r.name != name or root_r.parent != base:", "    if root_r.parent != base:"),
    M("root_parent_not_compared", "the root need not be a child of the base", "    if root_r.name != name or root_r.parent != base:", "    if root_r.name != name:"),
    M("root_symlink_not_followed", "a root that is a link out of the base passes", "    root_r = Path(root).resolve()", "    root_r = Path(root).absolute()"),
    M("overlapping_bases_accepted", "the output base may overlap the sealed base", "    if _inside(tv_base, base) or _inside(base, tv_base):", "    if False:"),
    M("overlap_checked_one_way_only", "an output base above the sealed base is accepted", "    if _inside(tv_base, base) or _inside(base, tv_base):", "    if _inside(tv_base, base):"),
    M("equal_bases_accepted", "the output base may be the sealed base itself", "    return a == b or b in a.parents", "    return b in a.parents"),
    # ---- the commit
    M("commit_not_required", "an empty PTV_COMMIT is accepted as such", "    if not env_commit:", "    if False:"),
    M("commit_not_compared", "any deployed commit is accepted", '    if not _same_commit(seal["commit"], env_commit):', "    if False:"),
    M("commit_prefix_one_character", "a one-character commit is a commit", "MIN_COMMIT_CHARS = 7", "MIN_COMMIT_CHARS = 1"),
    M("commit_compared_on_four_characters", "only the first four characters of the commits are compared", "    return a[:n] == b[:n]", "    return a[:4] == b[:4]"),
    M("commit_hex_not_required", "a commit that is not hex (unknown) equals itself", '    if len(a) < MIN_COMMIT_CHARS or len(b) < MIN_COMMIT_CHARS or not re.fullmatch(r"[0-9a-f]+", a) or not re.fullmatch(r"[0-9a-f]+", b):', "    if len(a) < MIN_COMMIT_CHARS or len(b) < MIN_COMMIT_CHARS:"),
    # ---- the list of the root, read once
    M("list_hash_not_pinned", "the bytes that are parsed need not be the sealed list", "    if h != want:", "    if False:"),
    M("list_scene_ids_not_checked", "a scene of the list that is not a scene id of the seal is accepted", "    outside = [s for s in scenes if s not in ids]", "    outside = []"),
    M("list_duplicates_not_checked", "a scene listed twice is accepted", "    if len(set(scenes)) != len(scenes):", "    if False:"),
    M("empty_list_accepted", "a list without a scene is accepted", "    if not scenes:", "    if False:"),
    M("list_line_without_scan_dir_accepted", "a list line without a scan directory is accepted", "        if len(parts) < 2 or not parts[1].strip():", "        if False:"),
    M("scan_dirs_forgotten", "no scan directory is allowed by the sealed context", "frozenset(seal[\"scene_ids\"]), tuple(scenes), frozenset(dirs), list_sha,", "frozenset(seal[\"scene_ids\"]), tuple(scenes), frozenset(), list_sha,"),
    # ---- the guards
    M("scene_guard_accepts_all", "every scene id passes the scene guard", "        if str(name) not in self.ids:", "        if False:"),
    M("scan_directory_guard_accepts_all", "every scan directory passes the path guard", "            ok = p in self.scan_dirs", "            ok = True"),
    M("chain_root_guard_accepts_all", "every chain root passes the path guard", "            ok = p.resolve() == self.root", "            ok = True"),
    M("output_root_guard_accepts_all", "every output root passes the path guard", "            ok = p.resolve() == self.tv_root", "            ok = True"),
    M("unknown_path_kind_accepted", "a path of an unknown kind passes the path guard", "        else:\n            ok = False", "        else:\n            ok = True"),
    M("refusal_is_not_a_forbidden_scene", "the seal's refusal is not the driver's own class: its stage loop would write an error cell and go on", "class SealRefused(P.ForbiddenScene):", "class SealRefused(Exception):"),
    M("guards_not_installed", "the driver keeps its own guards inside the sealed context", "    P.guard_scene, P.guard_path = ctx.guard_scene, ctx.guard_path", "    pass"),
    M("only_the_scene_guard_installed", "the path guard of the driver is not replaced", "    P.guard_scene, P.guard_path = ctx.guard_scene, ctx.guard_path", "    P.guard_scene = ctx.guard_scene"),
    M("guards_not_restored", "the sealed guards stay installed after the context", "    finally:\n        P.guard_scene, P.guard_path = saved", "    finally:\n        pass"),
    M("guards_restored_only_without_an_exception", "an exception inside the context leaves the sealed guards installed", "    try:\n        yield ctx\n    finally:\n        P.guard_scene, P.guard_path = saved\n", "    yield ctx\n    P.guard_scene, P.guard_path = saved\n"),
    # ---- the entry points
    M("run_after_collection_allowed", "a cell may be (re)run after the rows are collected", "    present = outputs_present(ctx.tv_root)\n    if present:\n        raise OutputsExist(f\"REFUSED: {ctx.tv_root} holds {present}: the rows are collected", "    present = outputs_present(ctx.tv_root)\n    if False:\n        raise OutputsExist(f\"REFUSED: {ctx.tv_root} holds {present}: the rows are collected"),
    M("second_collection_allowed", "a collection may overwrite an earlier one", "    present = outputs_present(ctx.tv_root)\n    if present:\n        raise OutputsExist(f\"REFUSED: {ctx.tv_root} holds {present} already", "    present = outputs_present(ctx.tv_root)\n    if False:\n        raise OutputsExist(f\"REFUSED: {ctx.tv_root} holds {present} already"),
    M("existing_record_not_noticed", "an existing tv.sha256 does not count as an output", "for n in (ROWS_NAME, MANIFEST_NAME, RECORD_NAME) if (root / n).exists()]", "for n in (ROWS_NAME, MANIFEST_NAME) if (root / n).exists()]"),
    M("existing_rows_not_noticed", "an existing rows.csv does not count as an output", "for n in (ROWS_NAME, MANIFEST_NAME, RECORD_NAME) if (root / n).exists()]", "for n in (MANIFEST_NAME, RECORD_NAME) if (root / n).exists()]"),
    M("existing_manifest_not_noticed", "an existing manifest.json does not count as an output", "for n in (ROWS_NAME, MANIFEST_NAME, RECORD_NAME) if (root / n).exists()]", "for n in (ROWS_NAME, RECORD_NAME) if (root / n).exists()]"),
    M("record_not_written", "the collector does not write tv.sha256", "    P.write_outputs(rows, man, ctx.tv_root / ROWS_NAME, ctx.tv_root / MANIFEST_NAME)\n    write_record(ctx.tv_root)\n", "    P.write_outputs(rows, man, ctx.tv_root / ROWS_NAME, ctx.tv_root / MANIFEST_NAME)\n"),
    M("record_written_before_the_rows", "tv.sha256 is written before rows.csv exists", "    P.write_outputs(rows, man, ctx.tv_root / ROWS_NAME, ctx.tv_root / MANIFEST_NAME)\n    write_record(ctx.tv_root)\n", "    write_record(ctx.tv_root)\n    P.write_outputs(rows, man, ctx.tv_root / ROWS_NAME, ctx.tv_root / MANIFEST_NAME)\n"),
    M("collect_without_the_scene_list", "the collector gets no scene list (the manifest would not say how many scenes were requested)", "P.collect(ctx.root, ARM, CAP, ctx.tv_root, ctx.name, ctx.variant, list(ctx.scenes), job_ids, ctx.verify_text)", "P.collect(ctx.root, ARM, CAP, ctx.tv_root, ctx.name, ctx.variant, None, job_ids, ctx.verify_text)"),
    M("run_without_the_scene_list", "the stage gets no scene list", "P.stage_run(ctx.root, ARM, CAP, list(ctx.scenes), ctx.tv_root, POSES, shard, nshards, retry_errors, commit=ctx.code_commit)", "P.stage_run(ctx.root, ARM, CAP, None, ctx.tv_root, POSES, shard, nshards, retry_errors, commit=ctx.code_commit)"),
    M("shard_and_count_swapped", "the stage gets the shard count as the shard index", "ctx.tv_root, POSES, shard, nshards, retry_errors, commit=ctx.code_commit)", "ctx.tv_root, POSES, nshards, shard, retry_errors, commit=ctx.code_commit)"),
    M("retry_errors_not_passed", "the option to redo error cells never reaches the driver", "ctx.tv_root, POSES, shard, nshards, retry_errors, commit=ctx.code_commit)", "ctx.tv_root, POSES, shard, nshards, False, commit=ctx.code_commit)"),
    M("commit_not_passed_to_the_stage", "the stage is not given the commit (its marker would come from the environment)", "ctx.tv_root, POSES, shard, nshards, retry_errors, commit=ctx.code_commit)", "ctx.tv_root, POSES, shard, nshards, retry_errors)"),
    M("tag_and_variant_swapped", "the root tag column holds the variant and the variant column the tag", "ctx.tv_root, ctx.name, ctx.variant, list(ctx.scenes), job_ids, ctx.verify_text)", "ctx.tv_root, ctx.variant, ctx.name, list(ctx.scenes), job_ids, ctx.verify_text)"),
    M("verify_line_not_passed", "the manifest does not carry the seal verification line", "list(ctx.scenes), job_ids, ctx.verify_text)", 'list(ctx.scenes), job_ids, "")'),
    M("poses_changed", "the replay runs with other poses than the chain", 'ARM, CAP, POSES = "FROZEN1", "T2", "arkit"', 'ARM, CAP, POSES = "FROZEN1", "T2", "gt"'),
    M("arm_changed", "the replay covers another arm", 'ARM, CAP, POSES = "FROZEN1", "T2", "arkit"', 'ARM, CAP, POSES = "SEG", "T2", "arkit"'),
    # ---- tv.sha256
    M("record_without_the_rows", "rows.csv is not part of the record", "    names += [n for n in (ROWS_NAME, MANIFEST_NAME, MARKER_NAME) if (root / n).is_file()]", "    names += [n for n in (MANIFEST_NAME, MARKER_NAME) if (root / n).is_file()]"),
    M("record_without_the_manifest", "manifest.json is not part of the record", "    names += [n for n in (ROWS_NAME, MANIFEST_NAME, MARKER_NAME) if (root / n).is_file()]", "    names += [n for n in (ROWS_NAME, MARKER_NAME) if (root / n).is_file()]"),
    M("record_without_the_code_marker", "CODE_COMMIT is not part of the record", "    names += [n for n in (ROWS_NAME, MANIFEST_NAME, MARKER_NAME) if (root / n).is_file()]", "    names += [n for n in (ROWS_NAME, MANIFEST_NAME) if (root / n).is_file()]"),
    M("record_without_the_cells", "the cell files are not part of the record", 'sorted((root / "automatic").rglob("*.json"))', 'sorted((root / "automatic").rglob("*.jsonl"))'),
    M("record_names_not_sorted", "the names of the record are not in a fixed order", "    return sorted(names)", "    return names"),
    M("record_is_overwritten", "a second record replaces the first", "        os.link(tmp, rec)                                                                       # fails when the record exists", "        os.replace(tmp, rec)                                                                    # fails when the record exists"),
    M("record_needs_no_rows", "the record is written even when rows.csv is not there", '    for need in (ROWS_NAME, MANIFEST_NAME):\n        if need not in hashes:\n            raise SealRefused', '    for need in ():\n        if need not in hashes:\n            raise SealRefused'),
    M("record_hash_is_sha1", "the hashes of the record are sha1", "    h = hashlib.sha256()\n    with open(p, \"rb\") as f:", "    h = hashlib.sha1()\n    with open(p, \"rb\") as f:"),
    M("record_line_format_lax", "an upper-case hash is a hash", 'r"([0-9a-f]{64})  (\\S+)"', 'r"([0-9a-fA-F]{64})  (\\S+)"'),
    M("record_malformed_line_not_flagged", "a malformed line of the record crashes or passes", "        if not m:\n            probs.append", "        if False:\n            probs.append"),
    M("record_duplicate_name_not_flagged", "a name listed twice in the record is accepted", "        if n in out:", "        if False:"),
    M("record_escaping_name_accepted", "a name that leaves the folder is accepted", '        if Path(n).is_absolute() or ".." in parts or n.startswith("./"):', "        if False:"),
    M("verify_missing_file_not_flagged", "a recorded file that is not on disk is not a problem", "        if not f.is_file():\n            probs.append(f\"{n}: recorded but not on disk\")", "        if False:\n            probs.append(f\"{n}: recorded but not on disk\")"),
    M("verify_hash_not_compared", "a recorded file whose hash differs is not a problem", "        elif _sha256_file(f) != h:", "        elif False:"),
    M("verify_extra_file_not_flagged", "a file on disk that the record does not name is not a problem", "        if n not in want:\n            probs.append(f\"{n}: on disk but not in the record\")", "        if False:\n            probs.append(f\"{n}: on disk but not in the record\")"),
    M("verify_coverage_not_checked", "a record that does not cover rows.csv or manifest.json is accepted", "        if need not in want:", "        if False:"),
    M("verify_without_a_record_accepted", "a missing record is not a problem", "    if not rec.is_file():\n        return [f\"{rec} does not exist", "    if False:\n        return [f\"{rec} does not exist"),
    M("verify_exit_code_always_zero", "verify-rows exits 0 whatever it found", "            return 0 if not probs else (EXIT_NO_RECORD if not (Path(a.tv_root) / RECORD_NAME).is_file() else EXIT_PROBLEM)", "            return 0"),
    M("verify_exit_code_no_record_is_1", "a missing record is the same exit code as a mismatch", "EXIT_NO_RECORD if not (Path(a.tv_root) / RECORD_NAME).is_file() else EXIT_PROBLEM", "EXIT_PROBLEM"),
    # ---- the command line
    M("flagged_collection_exits_zero", "a collection that is not a clean pass exits 0", "        return 0 if man[\"ok_all\"] else EXIT_FLAGGED", "        return 0"),
    M("refusal_exits_zero", "a refusal exits 0", "    except SealRefused as e:\n        print(str(e), file=sys.stderr)\n        return EXIT_REFUSED", "    except SealRefused as e:\n        print(str(e), file=sys.stderr)\n        return 0"),
    M("existing_outputs_exit_like_a_refusal", "existing outputs exit like any refusal", "        return EXIT_EXISTS\n", "        return EXIT_REFUSED\n"),
    M("check_goes_on_to_run", "the check command runs the cells", '        if a.cmd == "check":\n            return 0\n', ""),
    M("job_ids_not_recorded", "the job ids are not given to the collector", "        rows, man = collect_sealed(ctx, a.job_ids)", "        rows, man = collect_sealed(ctx)"),
    M("shard_options_not_passed", "the shard options are not passed to the stage", "            run_sealed(ctx, a.shard, a.nshards, a.retry_errors)", "            run_sealed(ctx, 0, 1, a.retry_errors)"),
    M("retry_option_not_passed", "the retry option is not passed", "            run_sealed(ctx, a.shard, a.nshards, a.retry_errors)", "            run_sealed(ctx, a.shard, a.nshards, False)"),
    # ---- frz_c2_tv_submit.sh
    S("sub_array_does_not_wait", "the array does not wait for the root's last chain job", SUBMIT, 'DEPARG="--dependency=afterany:$AFTER"', 'DEPARG=""'),
    S("sub_array_waits_for_success_only", "the array waits with afterok (a failed chain job would leave it pending for ever)", SUBMIT, 'DEPARG="--dependency=afterany:$AFTER"', 'DEPARG="--dependency=afterok:$AFTER"'),
    S("sub_none_still_depends", "the word none still gives a dependency", SUBMIT, 'DEPARG=""; [ "$AFTER" != none ] && DEPARG="--dependency=afterany:$AFTER"', 'DEPARG="--dependency=afterany:$AFTER"'),
    S("sub_collector_does_not_wait", "the collector does not wait for the array", SUBMIT, "RUN_JOB=$RUNJ --dependency=afterany:$RUNJ ", "RUN_JOB=$RUNJ "),
    S("sub_collector_waits_for_success_only", "the collector waits with afterok", SUBMIT, "RUN_JOB=$RUNJ --dependency=afterany:$RUNJ ", "RUN_JOB=$RUNJ --dependency=afterok:$RUNJ "),
    S("sub_stdout_has_two_ids", "stdout holds the array id before the collector's", SUBMIT, '\necho "$COLJ"\n', '\necho "$RUNJ $COLJ"\n'),
    S("sub_array_one_too_long", "the array has one task more than shards", SUBMIT, '--array=0-$((NS - 1)) --job-name=frz_c2_tv_run_$NAME', '--array=0-$NS --job-name=frz_c2_tv_run_$NAME'),
    S("sub_default_array_size", "the default array is 60 tasks", SUBMIT, "NS=${NSHARD:-40}", "NS=${NSHARD:-60}"),
    S("sub_v3b_nom_is_iphone", "the v3b_nom root is labelled iphone_v2", SUBMIT, "  v3b_nom)        VARIANT=v3b_nom ;;", "  v3b_nom)        VARIANT=iphone_v2 ;;"),
    S("sub_v3b_high_is_nominal", "the v3b_high root is labelled v3b_nom", SUBMIT, "  v3b_high)       VARIANT=v3b_high ;;", "  v3b_high)       VARIANT=v3b_nom ;;"),
    S("sub_any_root_name", "any root name is accepted", SUBMIT, "  *) die \"ROOT_NAME must be main, rep2, rep3, v3b_nom or v3b_high (got '$NAME')\" ;;", "  *) VARIANT=iphone_v2 ;;"),
    S("sub_root_dir_name_not_compared", "the root's directory need not carry the root's name", SUBMIT, '[ "$(basename "$ROOT_DIR")" = "$NAME" ] || die', "true || die"),
    S("sub_nshard_not_validated", "any array size is accepted", SUBMIT, '[[ "$NS" =~ ^[1-9][0-9]*$ ]] || die', "true || die"),
    S("sub_after_not_validated", "any text is accepted as the job to wait for", SUBMIT, '[[ "$AFTER" =~ ^[0-9]+$ || "$AFTER" = none ]] || die', "true || die"),
    S("sub_commit_not_required", "a code dir without COMMIT is accepted", SUBMIT, '[ -s "$CODE/COMMIT" ] || die', "true || die"),
    S("sub_module_not_required", "a code dir without the sealed-mode module is accepted", SUBMIT, '[ -s "$CODE/pipeline/eval/c2_threevol.py" ] && [ -s "$CODE/scripts/bouchet/frz_c2_tv.sbatch" ] || die', "true || die"),
    S("sub_list_not_required", "a root without its sealed list is accepted", SUBMIT, '[ -s "$ROOT_DIR/lists/T2.txt" ] || die', "true || die"),
    S("sub_seal_not_required", "a run without a seal file is submitted", SUBMIT, '[ -s "$SEAL" ] || die', "true || die"),
    S("sub_second_launch_not_refused_early", "an existing output root is noticed only after the logs folder was created", SUBMIT, '  [ ! -e "$TV" ] || die "$TV exists: one run per root (a second launch is refused; an infrastructure re-run is RERUN=1, logged beforehand)" 3\n', ""),
    S("sub_mkdir_not_atomic", "the output root is created with mkdir -p (two launches could both pass)", SUBMIT, '  mkdir "$TV" || die "$TV exists: one run per root" 3', '  mkdir -p "$TV"'),
    S("sub_rerun_without_first_run", "a re-run of a root that never ran is submitted", SUBMIT, '  [ -d "$TV" ] || die "RERUN=1 but $TV does not exist: nothing to re-run" 3', "  true"),
    S("sub_rerun_limit_ignored", "any number of re-runs is allowed", SUBMIT, '  [ "$NRE" -lt 2 ] || die', "  true || die"),
    S("sub_rerun_without_retry_flag", "a re-run does not redo error cells", SUBMIT, '  XRUN=",EXTRA=--retry-errors"', '  XRUN=""'),
    S("sub_retry_flag_for_the_collector", "the collector gets the retry option too", SUBMIT, "--export=ALL,$COMMON,KIND=collect", "--export=ALL,$COMMON$XRUN,KIND=collect", nth=2),
    S("sub_retry_flag_for_the_collector_in_the_dry_run", "the dry run's collector line gets the retry option too", SUBMIT, "--export=ALL,$COMMON,KIND=collect", "--export=ALL,$COMMON$XRUN,KIND=collect"),
    S("sub_rerun_not_recorded", "a re-run leaves no line in SUBMITTED", SUBMIT, '  echo "RERUN $(date -Is) code=$COMMIT', '  true "RERUN $(date -Is) code=$COMMIT'),
    S("sub_failed_collector_leaves_the_array", "a failed collector submission leaves the array running", SUBMIT, 'scancel "$RUNJ" >&2 || true', "true"),
    S("sub_dry_run_submits", "a dry run goes on to submit", SUBMIT, '  echo "DRYRUN_COL_$NAME"\n  exit 0\nfi', '  echo "DRYRUN_COL_$NAME"\nfi'),
    S("sub_dry_run_last_line_is_the_array", "the last line of a dry run is the array's placeholder", SUBMIT, '  echo "DRYRUN_COL_$NAME"', '  echo "DRYRUN_RUN_$NAME"'),
    S("sub_tv_base_wrong", "the replay's output base is another folder", SUBMIT, '$(dirname "$BASE")/tv}; TV_LOGS=', '$(dirname "$BASE")/tvx}; TV_LOGS='),
    S("sub_logs_wrong", "the logs go to another folder", SUBMIT, 'TV_LOGS=${TV_LOGS:-$(dirname "$BASE")/logs}', 'TV_LOGS=${TV_LOGS:-$(dirname "$BASE")/log}'),
    S("sub_jobs_not_logged", "the job ids are not logged", SUBMIT, '>> "$TV_LOGS/tv_jobs.txt"', '>> /dev/null'),
    S("sub_seal_not_passed", "the seal is not handed to the jobs", SUBMIT, 'COMMON="CODE=$CODE,ROOT_DIR=$ROOT_DIR,ROOT_NAME=$NAME,SEAL=$SEAL,', 'COMMON="CODE=$CODE,ROOT_DIR=$ROOT_DIR,ROOT_NAME=$NAME,'),
    S("sub_array_memory", "the array's tasks get 4 GB", SUBMIT, "MEM=${MEM:-12G}", "MEM=${MEM:-4G}"),
    # ---- frz_c2_tv.sbatch
    S("sb_threads", "BLAS runs on two threads", SBATCH, "export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1", "export OMP_NUM_THREADS=2 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1"),
    S("sb_commit_not_exported", "the code state is not exported", SBATCH, 'PTV_COMMIT=$(cat "$CODE/COMMIT")', "PTV_COMMIT="),
    S("sb_commit_file_not_required", "a code dir without COMMIT runs", SBATCH, 'test -s "$CODE/COMMIT" || {', "true || {"),
    S("sb_pythonpath_without_pipeline", "the pipeline folder is not on the path", SBATCH, "PYTHONPATH=$CODE:$CODE/pipeline", "PYTHONPATH=$CODE"),
    S("sb_shard_index_zero", "every task runs shard 0", SBATCH, "--shard $IDX --nshards $NSHARD $EXTRA", "--shard 0 --nshards $NSHARD $EXTRA"),
    S("sb_extra_dropped", "the retry option does not reach the task", SBATCH, "--shard $IDX --nshards $NSHARD $EXTRA", "--shard $IDX --nshards $NSHARD"),
    S("sb_name_dropped", "the root name is not passed", SBATCH, "--name $ROOT_NAME ", ""),
    S("sb_base_is_the_root", "the sealed base is the root itself", SBATCH, 'BASE=$(dirname "$ROOT_DIR")', 'BASE=$ROOT_DIR'),
    S("sb_tv_base_dropped", "the output base is not passed", SBATCH, " --tv-base $TV_BASE", ""),
    S("sb_variant_dropped", "the sensor variant is not passed", SBATCH, " --variant $VARIANT\"", '"'),
    S("sb_job_ids_dropped", "the job ids are not passed to the collector", SBATCH, "--job-ids run=$RUN_JOB,collect=${SLURM_JOB_ID:-}", "--job-ids none"),
    S("sb_record_not_checked", "the record the collector wrote is not checked", SBATCH, 'if [ "$KIND" = collect ] && {', 'if false && {'),
    S("sb_record_failure_ignored", "a record that does not verify does not change the exit code", SBATCH, '|| RC=9', "|| true"),
    S("sb_record_checked_after_a_refusal", "the record is checked also after a refusal", SBATCH, "{ [ $RC -eq 0 ] || [ $RC -eq 6 ]; }", "true"),
    S("sb_exit_always_zero", "the job exits 0 whatever happened", SBATCH, "\nexit $RC\n", "\nexit 0\n"),
    S("sb_unknown_kind_runs", "an unknown job kind runs something", SBATCH, '*) echo "unknown KIND $KIND"; exit 2 ;;', '*) CMD="true" ;;'),
    S("sb_status_not_logged", "the end of a task is not logged", SBATCH, '| tee -a "$LOGS/tv_status.log"', ""),
    # ---- frz_c2_tv_fetch.sh
    S("fe_sha_not_compared", "a transfer is not compared with the remote sha256", FETCH, 'if [ "$want" != "$got" ]; then', "if false; then"),
    S("fe_record_check_skipped", "the fetched files are not checked against the record", FETCH, 'if bad or "rows.csv" not in rec or "manifest.json" not in rec:', "if False:"),
    S("fe_extra_cell_not_flagged", "a fetched cell that the record does not name passes", FETCH, ' + [f"{n}: fetched but not in the record" for n in got if n not in rec]', " + []"),
    S("fe_missing_cell_not_flagged", "a cell of the record that was not fetched passes", FETCH, "for n in rec if got.get(n) != rec[n]]", "for n in rec if n in got and got[n] != rec[n]]"),
    S("fe_rows_taken_from_the_record", "the rows' hash is taken from the record, not from the fetched file", FETCH, 'got = {"rows.csv": hashlib.sha256((out / f"tv_rows_{name}.csv").read_bytes()).hexdigest(),', 'got = {"rows.csv": rec.get("rows.csv"),'),
    S("fe_any_root_name", "any root name is fetched", FETCH, 'case "$NAME" in main|rep2|rep3|v3b_nom|v3b_high) ;; *) echo "ROOT_NAME must be main, rep2, rep3, v3b_nom or v3b_high" >&2; exit 2 ;; esac', 'case "$NAME" in *) ;; esac'),
    S("fe_default_remote_base", "the remote base has a default", FETCH, 'TVB=${C2TV_BASE:?env C2TV_BASE: the remote folder that holds <ROOT_NAME> (the tv folder beside the sealed output base)}', 'TVB=${C2TV_BASE:-/x/tv}'),
    S("fe_tarball_without_cells", "the tarball holds no cell file", FETCH, "tar -czf - -C $TV automatic CODE_COMMIT", "tar -czf - -C $TV CODE_COMMIT"),
    S("fe_record_not_fetched", "the record is not fetched", FETCH, 'fetch "$TV/tv.sha256" "$OUT/tv_$NAME.sha256"\n', ': > "$OUT/tv_$NAME.sha256"\n'),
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


def copy_tree(dst: Path) -> None:
    shutil.copytree(REPO / "pipeline", dst / "pipeline", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    shutil.copytree(REPO / "scripts", dst / "scripts", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    os.symlink(REPO / "results", dst / "results")
    if (REPO / ".git").exists():
        os.symlink(REPO / ".git", dst / ".git")


def run_pytest(root: Path, tests: list[str], timeout: int) -> tuple[int, str, str | None]:
    env = {**os.environ, "PYTHONPATH": f"{root / 'pipeline'}:{root}", "PYTHONDONTWRITEBYTECODE": "1"}
    p = subprocess.run([sys.executable, "-B", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests], cwd=root, env=env, capture_output=True, text=True, timeout=timeout)
    lines = (p.stdout + p.stderr).strip().splitlines()
    failed = [ln for ln in lines if ln.startswith("FAILED ")]
    return p.returncode, "\n".join(lines[-4:]), (failed[0][7:].split(" - ")[0] if failed else None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "results/fullplates/c2tv/mutants_c2tv.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true", help="only verify that every old text occurs in its file")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)
    ids = [m.id for m in MUTANTS]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate mutant ids")
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    files = sorted({m.file for m in MUTANTS})
    texts = {f: (REPO / f).read_text() for f in files}
    for m in MUTANTS:
        apply(texts[m.file], m)
        if m.new == m.old:
            raise SystemExit(f"mutant {m.id} changes nothing")
    if a.check:
        print(f"{len(todo)} of {len(MUTANTS)} mutants: every old text occurs ({len(files)} files)")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="c2tv_mut_"))
    results = []
    try:
        copy_tree(tmp)
        base = {}
        for tests in (MOD_TESTS, SCRIPT_TESTS):
            if not (REPO / tests[0]).exists():
                continue
            rc, tail, _ = run_pytest(tmp, tests, a.timeout)
            base[tests[0]] = {"rc": rc, "tail": tail}
            if rc != 0:
                print(f"the unmutated copy fails {tests[0]}: no mutant can be decided\n" + tail, file=sys.stderr)
                return 3
        for m in todo:
            t0 = time.time()
            target = tmp / m.file
            target.write_text(apply(texts[m.file], m))
            try:
                rc, tail, first = run_pytest(tmp, m.tests, a.timeout)
            except subprocess.TimeoutExpired:
                rc, tail, first = None, f"TIMEOUT after {a.timeout} s", None
            finally:
                target.write_text(texts[m.file])
            r = {"id": m.id, "file": m.file, "desc": m.desc, "old": m.old, "new": m.new, "rc": rc, "caught": (True if (rc == 1 and first) else None if rc is None else False), "invalid": rc == 2,
                 "first_failure": first, "seconds": round(time.time() - t0, 1)}
            results.append(r)
            print(f"{'CAUGHT' if r['caught'] else 'MISSED' if r['caught'] is False else 'UNDECIDED'} {m.id}" + (f"  <- {first}" if first else ""), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out = {"files": {f: fp(REPO / f) for f in files}, "tests": {t[0]: fp(REPO / t[0]) for t in (MOD_TESTS, SCRIPT_TESTS) if (REPO / t[0]).exists()}, "baseline": base, "n_mutants": len(results),
           "n_caught": sum(1 for r in results if r["caught"] is True), "missed": [r["id"] for r in results if r["caught"] is False], "undecided": [r["id"] for r in results if r["caught"] is None],
           "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught; missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == out["n_mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
