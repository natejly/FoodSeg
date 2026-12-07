"""pipeline/eval/c2_threevol.py: the sealed-mode entry point of the three-volume replay for the second sealed plate test (CONFIRM-2; track MAIN/confirm2).

Everything is checked on a SYNTHETIC seal (a seal of the schema of results/confirm/sealed/SEAL.json over a tiny synthetic code tree, a META.json, the lists of one root) and SYNTHETIC chain roots (the fabricated chain
files of the development tests of the replay; the re-run itself is replaced by the same stand-in as there).  What is tested: the development entry point still refuses the second set; the sealed entry point refuses
without a seal, with a malformed seal, with a seal that fails verification (a changed code file, an unsealed file, a changed META.json, a changed list), with a scene outside the seal, with a root outside the base, with
a wrong sensor variant, a wrong root name, a wrong or missing code commit; with everything right it runs the SAME driver code as the development path (same rows on the same synthetic cells; the driver's own
functions are the ones called, with the arguments the CLI was given); the driver's guards are the seal's for the lifetime of one call and restored afterwards (also after an exception); tv.sha256 names and hashes every
cell file, rows.csv, manifest.json and CODE_COMMIT, is written after the rows, is never overwritten, and `verify_rows` finds every kind of change; a collection refuses when its outputs exist; no cell runs once the
rows are collected; the exit code of `collect` (decision A1 of confirm2/DECISIONS_2.md): 0 for a clean root and for a root whose only failures are of the registered kind (amendment A1, plane path), 6 for a failure of
another kind, a cell without a result, a conflict, inputs not ok and a geometry mismatch, recorded in manifest["sealed_mode"]["exit"], with the registered kind checked against the stage-2 verdict on the committed rows of
the five development roots and on 6000 random rows.  The mutants of pipeline/tools/c2tv_mutants.py must all be caught by this file."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import c2_threevol as C2  # noqa: E402
from eval import frozen_config as C  # noqa: E402
from eval import frozen_run as FR  # noqa: E402
from eval import plates_threevol as P  # noqa: E402
from eval import realsession_threevol as T  # noqa: E402
from test_plates_threevol import Replay, chain_file, citem  # noqa: E402   (fixtures of the development tests of the replay, not its tests)

SEALED_RANGE = ("s996000", "s996001", "s996002")        # synthetic names only: no scan of the second sealed set exists in this file
DEV_RANGE = ("s990000", "s990001", "s990002")
COMMIT = "c0ffee1122334455667788990011223344556677"
SCAN_ROOT = "/scratch/synthetic/T2"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class World:
    """One synthetic sealed world: a code tree, a seal beside its META.json and lists, a chain root BASE/NAME, a TV base."""

    def __init__(self, tmp: Path, name="main", scenes=DEV_RANGE, t2_scenes=None, extra_roots=()):
        self.tmp, self.name, self.scenes = tmp, name, tuple(scenes)
        self.code = tmp / "code"
        (self.code / "pipeline" / "eval").mkdir(parents=True)
        (self.code / "pipeline" / "eval" / "a.py").write_text("x = 1\n")
        (self.code / "scripts" / "bouchet").mkdir(parents=True)
        (self.code / "scripts" / "bouchet" / "frz_a.sh").write_text("echo a\n")
        (self.code / "data").mkdir()
        (self.code / "data" / "d.csv").write_text("a,b\n1,2\n")
        self.base, self.tv_base = tmp / "c2", tmp / "tv"
        self.sealdir = tmp / "sealed"
        self.sealdir.mkdir()
        (self.sealdir / "META.json").write_text(json.dumps({"scenes": sorted(scenes)}))
        self.root = self.base / name
        (self.root / "lists").mkdir(parents=True)
        t2s = tuple(scenes) if t2_scenes is None else tuple(t2_scenes)
        self.t0_text = "".join(f"val\t/scratch/synthetic/stock/{s}\n" for s in scenes)
        self.t2_text = "".join(f"val\t{SCAN_ROOT}/{s}\n" for s in t2s)
        (self.root / "lists" / "T0.txt").write_text(self.t0_text)
        (self.root / "lists" / "T2.txt").write_text(self.t2_text)
        for s in t2s:                                                                                  # the chain's run files (set `val`: the stand-in A5 reader looks there)
            body = chain_file(s, [citem(0, "kiwi", 100.0, 120.0), citem(1, "potato", 250.0, 300.0)], used=(int(s[-1]) % 2 == 0), scan_root=SCAN_ROOT)
            f = self.root / "runs" / "FROZEN1" / "val" / f"{s}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(body))
        lists = {name: {"n": len(scenes), "T0": sha(self.t0_text), "T2": sha(self.t2_text)}}
        for other in extra_roots:                                                                      # another root of the seal with the very same lists: only the NAME check can tell it from this one
            lists[other] = dict(lists[name])
        self.seal = {"files": C.defining_files(self.code, data_tree=True), "lists": lists, "scene_ids": sorted(scenes), "scene_list_sha256": sha("\n".join(sorted(scenes)) + "\n"),
                     "meta_sha256": hashlib.sha256((self.sealdir / "META.json").read_bytes()).hexdigest(), "commit": COMMIT, "n_scenes": len(scenes), "sset": "val",
                     "summary_sha256": None, "qa_digest": "x", "trees": {}, "command": "synthetic", "sealed_at": "synthetic"}
        self.seal_path = self.sealdir / "SEAL2.json"
        self.write_seal()

    def write_seal(self):
        self.seal_path.write_text(json.dumps(self.seal, indent=1, sort_keys=True))

    def rewrite_lists(self, t0=None, t2=None, reseal=False):
        if t0 is not None:
            (self.root / "lists" / "T0.txt").write_text(t0)
        if t2 is not None:
            (self.root / "lists" / "T2.txt").write_text(t2)
        if reseal:
            self.seal["lists"][self.name] = {"n": 0, "T0": sha((self.root / "lists" / "T0.txt").read_text()), "T2": sha((self.root / "lists" / "T2.txt").read_text())}
            self.write_seal()

    def kw(self, **over):
        k = dict(seal_path=self.seal_path, root=self.root, name=self.name, base=self.base, tv_base=self.tv_base, variant="iphone_v2")
        k.update(over)
        return k

    def open(self, **over):
        return C2.open_sealed(**self.kw(**over))

    @property
    def tv_root(self):
        return self.tv_base / self.name

    def argv(self, cmd, *extra, **over):
        k = self.kw(**over)
        return [cmd, "--seal", str(k["seal_path"]), "--root", str(k["root"]), "--name", k["name"], "--base", str(k["base"]), "--tv-base", str(k["tv_base"]), "--variant", k["variant"], *extra]


@pytest.fixture
def world(tmp_path, monkeypatch):
    """the synthetic world of the development scenes (s990000 to s990002); the stand-in re-run and A5 reader of the development tests, the code tree of the world as the code root, the commit of the seal in the environment"""
    return make_world(tmp_path, monkeypatch)


def make_world(tmp_path, monkeypatch, **kw):
    w = World(tmp_path, **kw)
    rp = Replay()
    monkeypatch.setattr(T, "rerun_automatic", rp)
    monkeypatch.setattr(FR, "a5_name_list", lambda root, cap, scene: (lambda ch: (ch["name_list"], ch["name_counts"], {}))(json.loads((Path(root) / "runs" / "FROZEN1" / "val" / f"{scene}.json").read_text())))
    monkeypatch.setattr(C, "ROOT", w.code)
    monkeypatch.setenv("PTV_COMMIT", COMMIT[:8])
    w.replay = rp
    return w


def read_rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def run_and_collect(w, **over):
    ctx = w.open(**over)
    C2.run_sealed(ctx)
    return ctx, C2.collect_sealed(ctx, "run=1,collect=2")


# ------------------------------------------------------------------------------------------------------------ the development entry point still refuses
def test_the_development_entry_point_still_refuses_the_second_set_with_this_module_imported(tmp_path):
    from test_plates_threevol import make_root
    assert C2.P is P and P.forbidden_scene("s996000") and P.forbidden_scene("s997999") and not P.forbidden_scene("s995999") and not P.forbidden_scene("s998000")
    with pytest.raises(P.ForbiddenScene, match="second sealed set"):
        P.guard_scene("s996500")
    for bad in (tmp_path / "seal2" / "x", tmp_path / "confirm2cap" / "y"):
        with pytest.raises(P.ForbiddenScene, match="second sealed set"):
            P.guard_path(bad)
    root = make_root(tmp_path, {"s990000": None, "s996001": None})
    assert P.main(["cells", "--root", str(root), "--arm", "FROZEN1", "--cap", "T2"]) == 2
    assert P.main(["run", "--root", str(root), "--arm", "FROZEN1", "--cap", "T2", "--tv-root", str(tmp_path / "tv")]) == 2
    assert not (tmp_path / "tv").exists()


def test_the_development_parser_has_no_seal_or_base_option_and_the_sealed_parser_has_no_arm_cap_or_guard_switch():
    dev = {o for sp in P.build_parser()._subparsers._group_actions[0].choices.values() for a in sp._actions for o in a.option_strings}
    assert not ({"--seal", "--base", "--tv-base", "--name"} & dev)
    sealed = {o for sp in C2.build_parser()._subparsers._group_actions[0].choices.values() for a in sp._actions for o in a.option_strings}
    assert not ({"--arm", "--cap", "--scenes", "--poses", "--tv-root", "--tag", "--rows", "--manifest"} & sealed - {"--tv-root"})
    assert not any(w in o for o in sealed for w in ("force", "allow", "guard", "forbid", "skip", "ignore", "bypass", "unsafe", "no-seal", "overwrite"))


# ------------------------------------------------------------------------------------------------------------ the seal: missing, malformed, not verified
def test_no_seal_path_no_run(world):
    for none in (None, ""):
        with pytest.raises(C2.SealRefused, match="needs a SEAL2 path"):
            C2.open_sealed(**world.kw(seal_path=none))
    with pytest.raises(C2.SealRefused, match="does not exist"):
        C2.open_sealed(**world.kw(seal_path=Path("")))                                                 # the empty path is the current directory: not a seal file
    with pytest.raises(SystemExit):                                                                    # the command line cannot even be parsed without --seal
        C2.main(["run", "--root", str(world.root), "--name", "main", "--base", str(world.base), "--tv-base", str(world.tv_base), "--variant", "iphone_v2"])
    assert not world.tv_base.exists()


def test_a_seal_that_does_not_exist_or_is_not_json_or_not_an_object_is_refused(world, tmp_path):
    with pytest.raises(C2.SealRefused, match="does not exist"):
        world.open(seal_path=tmp_path / "nope.json")
    with pytest.raises(C2.SealRefused, match="does not exist"):
        world.open(seal_path=tmp_path)                                                                 # a directory is not a seal
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    with pytest.raises(C2.SealRefused, match="not JSON"):
        world.open(seal_path=bad)
    bad.write_text("[1, 2]")
    with pytest.raises(C2.SealRefused, match="not a JSON object"):
        world.open(seal_path=bad)


@pytest.mark.parametrize("key", ["files", "lists", "scene_ids", "scene_list_sha256", "meta_sha256", "commit"])
def test_every_key_of_the_confirm1_schema_is_required(world, key):
    assert key in C2.REQUIRED_KEYS and len(C2.REQUIRED_KEYS) == 6
    del world.seal[key]
    world.write_seal()
    with pytest.raises(C2.SealRefused, match=f"lacks the key.*{key}"):
        world.open()


@pytest.mark.parametrize("change,match", [
    (("files", {}), "hashes no file"), (("files", ["a"]), "hashes no file"),
    (("lists", {}), "names no list"), (("lists", []), "names no list"),
    (("scene_ids", []), "non-empty list"), (("scene_ids", "s990000"), "non-empty list"), (("scene_ids", ["s990000", 7]), "non-empty list"), (("scene_ids", ["s990000", ""]), "non-empty list"),
    (("scene_ids", ["s990000", "s990000"]), "repeats"), (("commit", ""), "no commit"), (("commit", "  "), "no commit"), (("commit", 7), "no commit")])
def test_a_seal_with_unusable_content_is_refused(world, change, match):
    world.seal[change[0]] = change[1]
    world.write_seal()
    with pytest.raises(C2.SealRefused, match=match):
        world.open()


def test_a_seal_that_fails_the_verification_is_refused_and_nothing_is_written(world):
    ok = world.open()                                                                                   # the unmodified world verifies
    assert ok.name == "main" and ok.n_files == len(world.seal["files"]) and "seal verified" in ok.verify_text
    # (a) a code file changed after the seal
    (world.code / "pipeline" / "eval" / "a.py").write_text("x = 2\n")
    with pytest.raises(C2.SealRefused, match="does not verify.*a.py"):
        world.open()
    (world.code / "pipeline" / "eval" / "a.py").write_text("x = 1\n")
    world.open()
    # (b) a file of pipeline/ that the seal does not know (an added module changes none of the sealed hashes)
    (world.code / "pipeline" / "eval" / "new.py").write_text("y = 1\n")
    with pytest.raises(C2.SealRefused, match="UNSEALED FILE pipeline/eval/new.py"):
        world.open()
    (world.code / "pipeline" / "eval" / "new.py").unlink()
    (world.code / "scripts" / "bouchet" / "frz_new.sh").write_text("echo\n")                           # ... or a frz_ script
    with pytest.raises(C2.SealRefused, match="UNSEALED FILE scripts/bouchet/frz_new.sh"):
        world.open()
    (world.code / "scripts" / "bouchet" / "frz_new.sh").unlink()
    # (c) a data file changed
    (world.code / "data" / "d.csv").write_text("a,b\n9,9\n")
    with pytest.raises(C2.SealRefused, match="does not verify.*d.csv"):
        world.open()
    (world.code / "data" / "d.csv").write_text("a,b\n1,2\n")
    # (d) META.json changed
    meta = world.sealdir / "META.json"
    good = meta.read_text()
    meta.write_text(good + " ")
    with pytest.raises(C2.SealRefused, match="META.json does not hash"):
        world.open()
    meta.write_text(good)
    meta.unlink()
    with pytest.raises(C2.SealRefused, match="META.json is missing next to the seal"):
        world.open()
    meta.write_text(good)
    # (e) a list of the root changed, either list
    for cap in ("T0", "T2"):
        f = world.root / "lists" / f"{cap}.txt"
        text = f.read_text()
        f.write_text(text + "\n")
        with pytest.raises(C2.SealRefused, match=f"does not hash to the sealed list main/{cap}"):
            world.open()
        f.write_text(text)
    world.open()
    assert not world.tv_base.exists() and not world.tv_root.exists()                                    # no refusal wrote anything


def test_the_real_confirm1_seal_does_not_verify_against_a_tree_that_is_not_its_commit(tmp_path, monkeypatch):
    """the first seal, against a tree that is not its commit (a synthetic one): the module refuses it: files differ and its lists / META are not there"""
    w = make_world(tmp_path, monkeypatch)
    real = Path(__file__).resolve().parents[2] / "results" / "confirm" / "sealed" / "SEAL.json"
    if not real.is_file():
        pytest.skip("the committed CONFIRM-1 seal is not in this checkout")
    monkeypatch.setenv("PTV_COMMIT", "c07844f3")                                                       # the commit the first seal names: the refusal must come from the verification
    with pytest.raises(C2.SealRefused, match="does not verify"):
        w.open(seal_path=real, name="main")


# ------------------------------------------------------------------------------------------------------------ scenes outside the seal
def test_a_scene_in_the_chains_list_that_is_not_a_scene_id_of_the_seal_is_refused(tmp_path, monkeypatch):
    # the root's T0 list is the sealed one; its T2 list holds one more scene and hashes to the (re-sealed) T2 hash: only the scene-id check of the T2 list can refuse it
    w = make_world(tmp_path, monkeypatch, name="rep2", scenes=DEV_RANGE, t2_scenes=DEV_RANGE + ("s990009",))
    with pytest.raises(C2.SealRefused, match=r"not scene ids of the seal.*s990009"):
        w.open()
    ok = World(tmp_path / "w2", name="rep2", scenes=DEV_RANGE)
    monkeypatch.setattr(C, "ROOT", ok.code)
    ok.open()                                                                                             # the same world without the extra scene opens


def test_a_scene_outside_the_seal_never_reaches_a_cell_not_even_through_the_guard(world, monkeypatch):
    ctx = world.open()
    monkeypatch.setattr(T, "run_cell", lambda *a, **k: pytest.fail("the wrapper must not be reached for a scene outside the seal"))
    with C2.sealed_guards(ctx):
        with pytest.raises(C2.SealRefused, match="not a scene id of the seal"):
            P.run_plate_cell("FROZEN1", "T2", "val", Path(SCAN_ROOT) / "s990099", ctx.root, ctx.tv_root)
        with pytest.raises(C2.SealRefused):
            P.guard_scene("s996000")                                                                      # the second set's own ids are not the seal's unless the seal names them
    assert not world.tv_root.exists()


def test_the_sealed_guards_accept_exactly_the_roots_and_scan_directories_of_the_seal(world):
    ctx = world.open()
    sd = Path(f"{SCAN_ROOT}/s990000")
    with C2.sealed_guards(ctx):
        P.guard_scene("s990001")
        P.guard_path(ctx.root, "chain root")
        P.guard_path(ctx.tv_root, "output root")
        P.guard_path(sd, "scan directory")
        for what, bad in (("chain root", world.base / "other"), ("chain root", world.tv_root), ("output root", ctx.root), ("output root", world.tv_base / "other"),
                          ("scan directory", Path(SCAN_ROOT) / "s990099"), ("scan directory", Path("/scratch/synthetic/stock/s990000")), ("path", ctx.root), ("path", sd), ("", sd)):
            with pytest.raises(C2.SealRefused, match="not one the seal"):
                P.guard_path(bad, what)


def test_the_guard_exception_is_the_drivers_own_class_so_that_the_stage_loop_stops(world, monkeypatch):
    assert issubclass(C2.SealRefused, P.ForbiddenScene) and issubclass(C2.OutputsExist, C2.SealRefused)
    ctx = world.open()
    monkeypatch.setattr(P, "select_cells", lambda *a, **k: [("T2", "val", Path(SCAN_ROOT) / "s990099")])      # the selection bypassed: a scene outside the seal reaches the loop
    with C2.sealed_guards(ctx):
        with pytest.raises(C2.SealRefused):
            P.stage_run(ctx.root, "FROZEN1", "T2", None, ctx.tv_root)
    assert not world.tv_root.exists() or not list(world.tv_root.rglob("*.json"))                        # no cell file, in particular no error cell


# ------------------------------------------------------------------------------------------------------------ roots, names, variants, commits
def test_a_root_outside_the_sealed_base_is_refused(world, tmp_path):
    other_base = tmp_path / "elsewhere"
    shutil.copytree(world.root, other_base / "main")
    with pytest.raises(C2.SealRefused, match="only roots under the sealed output base"):
        world.open(root=other_base / "main")                                                           # a perfect copy of the root, outside the base
    nested = world.base / "deeper" / "main"
    shutil.copytree(world.root, nested)
    with pytest.raises(C2.SealRefused, match="only roots under the sealed output base"):
        world.open(root=nested)                                                                        # below the base but not directly under it
    link = tmp_path / "linkbase"
    link.mkdir()
    (link / "main").symlink_to(other_base / "main")
    with pytest.raises(C2.SealRefused, match="only roots under the sealed output base"):
        world.open(root=link / "main", base=link)                                                      # a symlink out of the base is followed
    with pytest.raises(C2.SealRefused, match="only roots under the sealed output base"):
        world.open(base=other_base)                                                                    # the right root against the wrong base
    assert not world.tv_base.exists() and not (other_base / "tv").exists()


def test_the_name_must_be_the_roots_directory_name_and_a_root_of_the_seal(tmp_path, monkeypatch):
    w = make_world(tmp_path, monkeypatch, name="main", extra_roots=("rep2",))
    with pytest.raises(C2.SealRefused, match="is not .*/c2/rep2"):
        w.open(name="rep2")                                                                            # a root of the seal with identical lists, but not this directory
    shutil.copytree(w.root, w.base / "rep9")
    with pytest.raises(C2.SealRefused, match="no T2 list for a root named 'rep9'"):
        w.open(root=w.base / "rep9", name="rep9")                                                      # a directory that is not a root of the seal
    w.seal["lists"]["rep2"] = {"n": 3, "T0": "0" * 64}
    w.write_seal()
    with pytest.raises(C2.SealRefused, match="no T2 list for a root named 'rep2'"):
        w.open(root=w.base / "main", name="rep2")
    assert w.open().name == "main"


def test_the_two_bases_must_be_separate_trees(world):
    for tv_base in (world.base, world.base / "tv", world.base.parent, world.root, world.root / "tv"):
        with pytest.raises(C2.SealRefused, match="separate trees"):
            world.open(tv_base=tv_base)
    world.open(tv_base=world.tmp / "elsewhere" / "tv")
    assert not world.tv_root.exists()


@pytest.mark.parametrize("variant", ["", "iphone", "v3b", "v3b_NOM", "main", None])
def test_only_the_closed_set_of_sensor_variants_is_accepted(world, variant):
    with pytest.raises(C2.SealRefused, match="sensor variant"):
        world.open(variant=variant)
    for v in ("iphone_v2", "v3b_nom", "v3b_high"):
        assert world.open(variant=v).variant == v


def test_the_deployed_code_must_be_the_seals_commit(world, monkeypatch):
    for bad in ("", "  "):
        monkeypatch.setenv("PTV_COMMIT", bad)
        with pytest.raises(C2.SealRefused, match="PTV_COMMIT is not set"):
            world.open()
    monkeypatch.delenv("PTV_COMMIT")
    with pytest.raises(C2.SealRefused, match="PTV_COMMIT is not set"):
        world.open()
    for bad in ("deadbeef", COMMIT[:6], "c0ffee12", "c0ffee11zz", "not-hex-1"):                      # another commit, too short, one digit off, not hex
        monkeypatch.setenv("PTV_COMMIT", bad)
        with pytest.raises(C2.SealRefused, match="deployed code is commit"):
            world.open()
    for good in (COMMIT[:7], COMMIT[:8], COMMIT, COMMIT.upper()):
        monkeypatch.setenv("PTV_COMMIT", good)
        assert world.open().code_commit == good
    world.seal["commit"] = COMMIT[:8]                                                                  # a seal with a short commit (frozen_seal.git_commit reads COMMIT) works the same
    world.write_seal()
    monkeypatch.setenv("PTV_COMMIT", COMMIT)
    assert world.open().seal_commit == COMMIT[:8]
    world.seal["commit"] = "unknown"
    world.write_seal()
    with pytest.raises(C2.SealRefused, match="deployed code is commit"):
        world.open()


# ------------------------------------------------------------------------------------------------------------ with everything right: the same code as the development path
def test_with_everything_right_the_sealed_run_accepts_what_the_development_entry_point_refuses(tmp_path, monkeypatch):
    w = make_world(tmp_path, monkeypatch, scenes=SEALED_RANGE)                                           # synthetic names in the second set's id range
    assert P.main(["cells", "--root", str(w.root), "--arm", "FROZEN1", "--cap", "T2"]) == 2               # the development entry point refuses this very root
    guards = (P.guard_scene, P.guard_path)
    ctx, (rows, man) = run_and_collect(w)
    assert (P.guard_scene, P.guard_path) == guards                                                       # restored
    assert [r["scene"] for r in rows] == sorted(SEALED_RANGE, key=SEALED_RANGE.index) * 0 + [s for s in SEALED_RANGE for _ in range(2)]
    assert man["cells_by_state"] == {"ok": 3} and man["rows"] == 6 and man["rows_identity_pass"] == 6 and man["ok_all"] is True
    assert P.main(["cells", "--root", str(w.root), "--arm", "FROZEN1", "--cap", "T2"]) == 2               # and still refuses it afterwards
    with pytest.raises(P.ForbiddenScene):
        P.guard_scene("s996001")


DEV_MANIFEST_KEYS = ("cells_expected", "cells_by_state", "cells_identity_pass", "cells_identity_fail", "rows", "rows_expected_from_chain", "rows_identity_pass", "rows_identity_fail", "rows_by_status", "rows_by_gate_path",
                     "code_commits", "ok_all", "scene_list_size", "chain_list_size", "failed_cells", "arm", "capture", "variant", "root_tag", "order", "stamp_version", "environments")   # the development manifest's fields that the sealed one must carry unchanged


def run_dev_path(w, tmp, tag):
    """the development path on the same world, by the driver's own functions"""
    tv = tmp / "devtv"
    P.stage_run(w.root, "FROZEN1", "T2", list(w.scenes), tv, "arkit", 0, 1, False, commit=os.environ["PTV_COMMIT"])
    return P.collect(w.root, "FROZEN1", "T2", tv, tag, "iphone_v2", list(w.scenes), "run=1,collect=2", "seal verified (dev)")


def test_the_sealed_path_gives_the_same_rows_and_cell_files_as_the_development_path(tmp_path, monkeypatch):
    w = make_world(tmp_path, monkeypatch, scenes=DEV_RANGE)
    w.replay.dev[("s990001", 1)] = {"volume_envelope_ml": 301.0}                                         # a flagged item, so that the identity columns are not all trivially alike
    dev_rows, dev_man = run_dev_path(w, tmp_path, "main")
    ctx, (rows, man) = run_and_collect(w)
    assert len(rows) == len(dev_rows) == 6
    for a, b in zip(rows, dev_rows):
        a, b = dict(a), dict(b)
        for k in ("seconds",):                                                                           # wall time of a fabricated cell
            a.pop(k), b.pop(k)
        assert a == b
    for k in DEV_MANIFEST_KEYS:
        assert man[k] == dev_man[k], k
    assert man["seal_verify"] == ctx.verify_text and man["job_ids"] == "run=1,collect=2" and man["sealed_mode"]["seal_sha256"] == ctx.seal_sha256 and man["sealed_mode"]["root_name"] == "main"
    assert man["sealed_mode"]["seal_commit"] == COMMIT and man["sealed_mode"]["list_sha256"] == ctx.list_sha256 == sha(w.t2_text) and man["sealed_mode"]["scenes_in_seal"] == 3
    csv_rows = read_rows(w.tv_root / "rows.csv")
    assert len(csv_rows) == 6 and list(csv_rows[0]) == P.ROW_FIELDS and {r["root_tag"] for r in csv_rows} == {"main"} and {r["variant"] for r in csv_rows} == {"iphone_v2"}
    dev_cells = sorted((tmp_path / "devtv" / "automatic").rglob("*.json"))
    new_cells = sorted((w.tv_root / "automatic").rglob("*.json"))
    assert [p.name for p in dev_cells] == [p.name for p in new_cells] and len(new_cells) == 3
    for a, b in zip(dev_cells, new_cells):
        ja, jb = json.loads(a.read_text()), json.loads(b.read_text())
        for j in (ja, jb):
            j.pop("seconds"), j.pop("chain_result"), j["plates_tv"].pop("host")
        assert ja == jb


def test_the_sealed_run_calls_the_drivers_own_functions_with_the_arguments_it_was_given(world, monkeypatch):
    calls = {}
    real_run, real_col = P.stage_run, P.collect
    monkeypatch.setattr(P, "stage_run", lambda *a, **k: calls.setdefault("run", (a, k)) and real_run(*a, **k))
    monkeypatch.setattr(P, "collect", lambda *a, **k: calls.setdefault("collect", (a, k)) and real_col(*a, **k))
    ctx = world.open()
    C2.run_sealed(ctx, shard=1, nshards=2, retry_errors=True)
    (a, k) = calls["run"]
    assert a == (ctx.root, "FROZEN1", "T2", list(DEV_RANGE), ctx.tv_root, "arkit", 1, 2, True) and k == {"commit": COMMIT[:8]}
    ctx2 = world.open()
    C2.run_sealed(ctx2, shard=0, nshards=2)
    C2.collect_sealed(ctx2, "j=7")
    (a, k) = calls["collect"]
    assert a == (ctx.root, "FROZEN1", "T2", ctx.tv_root, "main", "iphone_v2", list(DEV_RANGE), "j=7", ctx.verify_text) and k == {}


def test_the_guards_are_restored_also_after_an_exception_and_hold_only_inside(world, monkeypatch):
    saved = (P.guard_scene, P.guard_path)
    ctx = world.open()
    with pytest.raises(RuntimeError, match="boom"):
        with C2.sealed_guards(ctx) as inner:
            assert inner is ctx and P.guard_scene != saved[0] and P.guard_path != saved[1]
            raise RuntimeError("boom")
    assert (P.guard_scene, P.guard_path) == saved
    P.guard_path(world.root / "anything", "chain root")                                                  # the development guards again: nothing named seal2 / confirm2cap here
    with pytest.raises(P.ForbiddenScene):
        P.guard_scene("s996000")
    monkeypatch.setattr(P, "stage_run", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("stage failed")))
    with pytest.raises(RuntimeError, match="stage failed"):
        C2.run_sealed(ctx)
    assert (P.guard_scene, P.guard_path) == saved


def test_the_sealed_cells_write_only_below_the_tv_root_and_the_chain_root_is_only_read(world):
    snap = lambda r: sorted((str(p), p.stat().st_mtime_ns) for p in Path(r).rglob("*"))      # noqa: E731
    before = snap(world.root)
    ctx, _ = run_and_collect(world)
    assert snap(world.root) == before
    assert sorted(p.name for p in world.tv_base.iterdir()) == ["main"]
    assert (world.tv_root / "CODE_COMMIT").read_text().strip() == COMMIT[:8]
    assert {p.name for p in world.tv_root.iterdir()} == {"CODE_COMMIT", "automatic", "rows.csv", "manifest.json", "tv.sha256", "work"}


def test_a_failing_cell_is_an_error_row_and_the_collector_is_flagged_not_clean(world):
    world.replay.raise_for.add("s990001")
    ctx = world.open()
    n = C2.run_sealed(ctx)
    assert (n["ok"], n["error"]) == (2, 1)
    rows, man = C2.collect_sealed(ctx)
    assert man["cells_by_state"] == {"error": 1, "ok": 2} and man["ok_all"] is False and len(rows) == 6 and man["rows"] == man["rows_expected_from_chain"]
    assert C2.verify_rows(world.tv_root) == []                                                           # a flagged collection is recorded like a clean one


# ------------------------------------------------------------------------------------------------------------ tv.sha256 and verify-rows
def test_the_record_names_and_hashes_every_cell_file_the_rows_the_manifest_and_the_code_marker(world):
    ctx, _ = run_and_collect(world)
    text = (world.tv_root / "tv.sha256").read_text()
    lines = text.splitlines()
    want = sorted([f"automatic/FROZEN1/val/{s}.json" for s in DEV_RANGE] + ["rows.csv", "manifest.json", "CODE_COMMIT"])
    assert [ln.split("  ", 1)[1] for ln in lines] == want and text.endswith("\n")
    for ln in lines:
        h, n = ln.split("  ", 1)
        assert len(h) == 64 and h == hashlib.sha256((world.tv_root / n).read_bytes()).hexdigest()
    assert C2.verify_rows(world.tv_root) == [] and C2.record_files(world.tv_root) == want
    assert C2.format_record(C2.record_hashes(world.tv_root)) == text
    assert "tv.sha256" not in want and not any(n.endswith(".tmp") for n in os.listdir(world.tv_root))


def test_the_record_is_written_after_the_rows_so_it_holds_the_final_rows_hash(world, monkeypatch):
    order = []
    real_write, real_record = P.write_outputs, C2.write_record
    monkeypatch.setattr(P, "write_outputs", lambda *a, **k: order.append("outputs") or real_write(*a, **k))
    monkeypatch.setattr(C2, "write_record", lambda *a, **k: order.append("record") or real_record(*a, **k))
    run_and_collect(world)
    assert order == ["outputs", "record"]
    rec = dict(reversed(ln.split("  ", 1)) for ln in (world.tv_root / "tv.sha256").read_text().splitlines())
    assert rec["rows.csv"] == hashlib.sha256((world.tv_root / "rows.csv").read_bytes()).hexdigest() and rec["manifest.json"] == hashlib.sha256((world.tv_root / "manifest.json").read_bytes()).hexdigest()
    assert json.loads((world.tv_root / "manifest.json").read_text())["sealed_mode"]["record"] == "tv.sha256"


def test_verify_rows_finds_every_kind_of_change(world):
    run_and_collect(world)
    tv = world.tv_root
    cell = tv / "automatic" / "FROZEN1" / "val" / "s990001.json"
    for rel, mutate, word in (("rows.csv", lambda f: f.write_text(f.read_text().replace("kiwi", "kiwi ", 1)), "rows.csv: does not hash"),
                              ("manifest.json", lambda f: f.write_text(f.read_text() + " "), "manifest.json: does not hash"),
                              ("CODE_COMMIT", lambda f: f.write_text("other\n"), "CODE_COMMIT: does not hash"),
                              ("automatic/FROZEN1/val/s990001.json", lambda f: f.write_text(f.read_text() + " "), "s990001.json: does not hash")):
        f = tv / rel
        good = f.read_bytes()
        mutate(f)
        probs = C2.verify_rows(tv)
        assert len(probs) == 1 and word in probs[0], probs
        f.write_bytes(good)
        assert C2.verify_rows(tv) == []
    good = cell.read_bytes()
    cell.unlink()
    assert C2.verify_rows(tv) == ["automatic/FROZEN1/val/s990001.json: recorded but not on disk"]
    cell.write_bytes(good)
    extra = tv / "automatic" / "FROZEN1" / "val" / "s990009.json"
    extra.write_text("{}")
    assert C2.verify_rows(tv) == ["automatic/FROZEN1/val/s990009.json: on disk but not in the record"]
    extra.unlink()
    assert C2.verify_rows(tv) == []
    (tv / "rows.csv").unlink()
    assert any("rows.csv: recorded but not on disk" in p for p in C2.verify_rows(tv))


def test_verify_rows_needs_a_wellformed_record_that_covers_the_rows_and_the_manifest(world):
    run_and_collect(world)
    tv = world.tv_root
    rec = tv / "tv.sha256"
    good = rec.read_text()
    lines = good.splitlines()
    h = lines[0].split("  ")[0]
    cases = [("not a hash line\n" + good, "is not '<sha256>  <name>'"), (good + h + " rows.csv\n", "is not '<sha256>  <name>'"), (good + h.upper() + "  x.json\n", "is not '<sha256>  <name>'"),
             (good + lines[0] + "\n", "listed twice"), (good + h + "  ../escape.json\n", "not a plain relative path"), (good + h + "  /abs/path.json\n", "not a plain relative path"),
             (good + h + "  ./x.json\n", "not a plain relative path"),
             ("".join(ln + "\n" for ln in lines if not ln.endswith("  rows.csv")), "does not cover rows.csv"),
             ("".join(ln + "\n" for ln in lines if not ln.endswith("  manifest.json")), "does not cover manifest.json")]
    for text, word in cases:
        rec.write_text(text)
        assert any(word in p for p in C2.verify_rows(tv)), (word, C2.verify_rows(tv))
    rec.write_text(good)
    assert C2.verify_rows(tv) == []
    rec.unlink()
    probs = C2.verify_rows(tv)
    assert len(probs) == 1 and "does not exist" in probs[0]
    assert C2.parse_record("") == ({}, [])


def test_verify_rows_on_the_command_line(world, capsys):
    run_and_collect(world)
    tv = str(world.tv_root)
    assert C2.main(["verify-rows", "--tv-root", tv]) == 0
    assert "tv.sha256 verified (6 files)" in capsys.readouterr().out
    (world.tv_root / "rows.csv").write_text("changed")
    assert C2.main(["verify-rows", "--tv-root", tv]) == 1
    assert "TV MISMATCH: rows.csv: does not hash to the record" in capsys.readouterr().out
    (world.tv_root / "tv.sha256").unlink()
    assert C2.main(["verify-rows", "--tv-root", tv]) == 3
    assert "does not exist" in capsys.readouterr().out


@pytest.mark.parametrize("existing", ["rows.csv", "manifest.json", "tv.sha256"])
def test_a_collection_refuses_when_one_of_its_outputs_exists_and_changes_nothing(world, existing):
    ctx = world.open()
    C2.run_sealed(ctx)
    f = world.tv_root / existing
    f.write_text("earlier\n")
    snap = {p.name: p.read_bytes() for p in world.tv_root.iterdir() if p.is_file()}
    with pytest.raises(C2.OutputsExist, match="one collection per root"):
        C2.collect_sealed(ctx)
    assert {p.name: p.read_bytes() for p in world.tv_root.iterdir() if p.is_file()} == snap
    assert f.read_text() == "earlier\n"
    assert C2.main(world.argv("collect")) == 7


def test_a_second_collection_after_a_complete_one_is_refused_and_the_record_stays(world):
    ctx, _ = run_and_collect(world)
    rec = (world.tv_root / "tv.sha256").read_bytes()
    rows = (world.tv_root / "rows.csv").read_bytes()
    with pytest.raises(C2.OutputsExist):
        C2.collect_sealed(world.open())
    assert (world.tv_root / "tv.sha256").read_bytes() == rec and (world.tv_root / "rows.csv").read_bytes() == rows
    with pytest.raises(C2.OutputsExist, match="exists already"):                                          # the record itself cannot be written twice
        C2.write_record(world.tv_root)
    assert (world.tv_root / "tv.sha256").read_bytes() == rec and not list(world.tv_root.glob("tv.sha256.*"))


@pytest.mark.parametrize("existing", ["rows.csv", "manifest.json", "tv.sha256"])
def test_no_cell_runs_once_the_rows_of_the_root_are_collected(world, existing):
    ctx = world.open()
    C2.run_sealed(ctx, shard=0, nshards=2)
    (world.tv_root / existing).write_text("x")
    calls = len(world.replay.calls)
    with pytest.raises(C2.OutputsExist, match="no cell may be"):
        C2.run_sealed(ctx, shard=1, nshards=2)
    assert len(world.replay.calls) == calls
    assert C2.main(world.argv("run", "--shard", "1", "--nshards", "2")) == 7


def test_the_record_needs_the_rows_and_the_manifest_to_exist_first(world):
    ctx = world.open()
    C2.run_sealed(ctx)
    with pytest.raises(C2.SealRefused, match="rows.csv does not exist"):
        C2.write_record(world.tv_root)
    (world.tv_root / "rows.csv").write_text("x")
    with pytest.raises(C2.SealRefused, match="manifest.json does not exist"):
        C2.write_record(world.tv_root)
    assert not (world.tv_root / "tv.sha256").exists()


# ------------------------------------------------------------------------------------------------------------ the command line
def test_the_command_line_runs_shards_collects_and_reports_the_exit_codes(world, capsys):
    assert C2.main(world.argv("check")) == 0
    out = capsys.readouterr().out
    assert "seal verified" in out and "3 scenes" in out and not world.tv_root.exists() and not world.tv_base.exists()
    assert C2.main(world.argv("run", "--shard", "0", "--nshards", "2")) == 0
    assert sorted(c[3] for c in world.replay.calls) == ["s990000", "s990002"]                            # the stride shard 0 of 2: the first and the third cell, not all of them
    assert C2.main(world.argv("run", "--shard", "1", "--nshards", "2")) == 0
    assert sorted(c[3] for c in world.replay.calls) == list(DEV_RANGE)                                   # every cell exactly once, over the two shards
    assert C2.main(world.argv("collect", "--job-ids", "run=11,collect=12")) == 0
    out = capsys.readouterr().out
    assert "ok_all True" in out and "tv.sha256 written" in out
    man = json.loads((world.tv_root / "manifest.json").read_text())
    assert man["job_ids"] == "run=11,collect=12" and man["rows"] == 6 and man["root_tag"] == "main" and man["variant"] == "iphone_v2"
    assert C2.verify_rows(world.tv_root) == []


def test_the_collector_exits_6_when_the_collection_is_not_a_clean_pass_and_still_writes_everything(world):
    world.replay.dev[("s990000", 0)] = {"volume_envelope_ml": 999.0}
    assert C2.main(world.argv("run")) == 0
    assert C2.main(world.argv("collect")) == C2.EXIT_FLAGGED == 6
    assert (world.tv_root / "rows.csv").is_file() and (world.tv_root / "tv.sha256").is_file() and C2.verify_rows(world.tv_root) == []
    assert json.loads((world.tv_root / "manifest.json").read_text())["ok_all"] is False


def test_the_retry_errors_option_reaches_the_driver(world):
    world.replay.raise_for.add("s990002")
    assert C2.main(world.argv("run")) == 0
    f = world.tv_root / "automatic" / "FROZEN1" / "val" / "s990002.json"
    assert json.loads(f.read_text())["status"] == "error"
    world.replay.raise_for.clear()
    assert C2.main(world.argv("run")) == 0 and json.loads(f.read_text())["status"] == "error"            # an error cell stays without the option
    assert C2.main(world.argv("run", "--retry-errors")) == 0 and json.loads(f.read_text())["status"] == "ok"


def test_every_refusal_on_the_command_line_is_exit_2_with_the_reason_on_stderr_and_nothing_written(world, capsys, tmp_path):
    bad = [("no such seal", dict(seal_path=tmp_path / "nope.json")), ("sensor variant", dict(variant="x")), ("only roots under the sealed output base", dict(base=tmp_path / "elsewhere"))]
    for word, over in bad:
        for cmd in ("check", "run", "collect"):
            assert C2.main(world.argv(cmd, **over)) == 2
            assert word.split()[-1] in capsys.readouterr().err or word == "no such seal"
    assert not world.tv_base.exists()
    unknown = world.argv("run") + ["--force"]
    with pytest.raises(SystemExit):
        C2.main(unknown)
    for flag in ("--allow-forbidden", "--no-seal", "--arm", "--cap"):
        with pytest.raises(SystemExit):
            C2.main(world.argv("run") + [flag, "x"])


def test_an_unreadable_or_missing_root_list_is_a_refusal_not_a_crash(world):
    (world.root / "lists" / "T2.txt").unlink()
    with pytest.raises(C2.SealRefused, match="does not verify"):
        world.open()
    world.rewrite_lists(t2="no tab here\n")
    with pytest.raises(C2.SealRefused):
        world.open()
    world.rewrite_lists(t2="val\t/x/s990000\nval\t/y/s990000\n", reseal=True)
    with pytest.raises(C2.SealRefused, match="lists a scene twice"):
        world.open()
    world.rewrite_lists(t2="\n\n", reseal=True)
    with pytest.raises(C2.SealRefused, match="lists no scene"):
        world.open()


def test_the_scan_directories_of_the_sealed_list_are_the_only_ones_a_cell_may_use(world, monkeypatch):
    """the chain's own list is read again by the driver: a scan directory that is not the sealed one is refused even for a scene id of the seal"""
    ctx = world.open()
    world.rewrite_lists(t2="".join(f"val\t/elsewhere/{s}\n" for s in DEV_RANGE))                  # the list changed after the seal was verified (a race the single read cannot see)
    with pytest.raises(C2.SealRefused, match="scan directory"):
        C2.run_sealed(ctx)
    assert not world.tv_root.exists() or not list(world.tv_root.rglob("*.json"))


def test_an_unreadable_file_during_the_verification_is_a_refusal_not_a_traceback(world, monkeypatch):
    from eval import frozen_score as FS
    monkeypatch.setattr(FS, "seal_problems", lambda *a, **k: (_ for _ in ()).throw(OSError("disk gone")))
    with pytest.raises(C2.SealRefused, match="the seal cannot be verified"):
        world.open()


def test_the_list_is_read_once_and_its_bytes_are_the_sealed_ones_even_if_the_verification_were_passed(world, monkeypatch):
    """the verification and the parse of the list are two reads in the scorer's function; this module pins the bytes it parses: a list that changed in between is refused by its own check"""
    monkeypatch.setattr(C2, "seal_problems", lambda *a, **k: [])
    (world.root / "lists" / "T2.txt").write_text(world.t2_text + "val\t/more/s990003\n")
    with pytest.raises(C2.SealRefused, match="does not hash to the sealed list main/T2"):
        world.open()
    world.rewrite_lists(t2="no tab here\n", reseal=True)
    with pytest.raises(C2.SealRefused, match="is not '<set><TAB><scan dir>'"):
        world.open()
    world.rewrite_lists(t2="val\t \n", reseal=True)
    with pytest.raises(C2.SealRefused, match="is not '<set><TAB><scan dir>'"):
        world.open()


def test_a_commit_that_is_not_hex_is_never_the_seals_commit(world, monkeypatch):
    world.seal["commit"] = "unknown"                                                                   # what frozen_seal.git_commit records when the deployment had no COMMIT file
    world.write_seal()
    monkeypatch.setenv("PTV_COMMIT", "unknown")
    with pytest.raises(C2.SealRefused, match="deployed code is commit"):
        world.open()
    assert not C2._same_commit("unknown", "unknown") and not C2._same_commit("c0ffee1", "c0ffee1x") and C2._same_commit("c0ffee1", "c0ffee1") and not C2._same_commit(None, "c0ffee11")


def test_the_scorers_own_function_is_the_one_that_verifies(world, monkeypatch):
    """no copy of the verification: `eval.frozen_score.seal_problems` is called, with the root's own lists and the META.json beside the seal"""
    from eval import frozen_score as FS
    seen = {}
    real = FS.seal_problems
    monkeypatch.setattr(FS, "seal_problems", lambda *a, **k: seen.setdefault("args", a) and real(*a, **k))
    world.open()
    seal_path, root, meta, lists, variant, name = seen["args"]
    assert (Path(seal_path), Path(root), Path(meta), variant, name) == (world.seal_path, world.root.resolve(), world.sealdir / "META.json", None, "main")
    assert sorted(lists) == ["T0", "T2"] and sorted(lists["T2"]) == sorted(DEV_RANGE)


# ------------------------------------------------------------------------------------------------------------ the exit code of the collector (decision A1 of confirm2/DECISIONS_2.md)
# In sealed mode `collect` ends 0 when the three files are written and either every row passes (case ok_all) or every failing row is of the REGISTERED kind (amendment A1 of docs/FULL_PLATES_CHAIN.md on the
# plane path: no plane-closing volume, envelope not above 0, the chain's volume is that envelope) and nothing else is wrong (case registered_only); anything else ends 6 (case flagged).  The manifest says which.
REPO = Path(__file__).resolve().parents[2]
REGISTERED_ROW = {"identity_pass": False, "gate_path": "plane", "v_plane": None, "v_env": -1.2864, "v_stock": -1.2864, "v_carve": -1.5437, "row_status": "ok", "cell_status": "ok", "inputs_ok": True,
                  "identity_conflict": False}


def add_item(w, scene, iid, vol, env, **raw):
    """one more item in the chain's run file of `scene` (the plane-path plate of the world is s990001, its carve-path plates s990000 and s990002); `raw` overrides keys of the stand-in re-run's item
    (volume_plane_ml=None: the replay stores no plane-closing volume)"""
    f = w.root / "runs" / "FROZEN1" / "val" / f"{scene}.json"
    body = json.loads(f.read_text())
    body["items"].append(citem(iid, "bread", vol, env))
    f.write_text(json.dumps(body))
    if raw:
        w.replay.dev[(scene, iid)] = raw


def add_registered(w, n=1, scene="s990001"):
    """n items (ids 2, 3, ...) of the registered kind on the plane-path plate: the chain's volume is the raw envelope, not above 0 (the numbers of the validation plate s992241 of the first test, then an envelope of
    exactly 0, which A1 counts), and the replay has no plane-closing volume for them"""
    for i, v in zip(range(2, 2 + n), (-1.2864, -0.6655, -0.4257, 0.0, -2.5)):
        add_item(w, scene, i, v, v, volume_plane_ml=None)


def collect_cli(w, *shards):
    """the sealed command line as the job script runs it: `run` (every cell, or the given (shard, nshards) strides), then `collect`; (the exit code of collect, the manifest it wrote); the exit code is always the
    manifest's own"""
    for sh in shards or ((0, 1),):
        assert C2.main(w.argv("run", "--shard", str(sh[0]), "--nshards", str(sh[1]))) == 0
    rc = C2.main(w.argv("collect"))
    man = json.loads((w.tv_root / "manifest.json").read_text())
    assert rc == man["sealed_mode"]["exit"]["code"]
    return rc, man


def assert_everything_written(w):
    for n in ("rows.csv", "manifest.json", "tv.sha256"):
        assert (w.tv_root / n).is_file(), n
    assert C2.verify_rows(w.tv_root) == []


def test_a_root_whose_only_failures_are_of_the_registered_kind_ends_0_and_the_manifest_says_so(world, capsys):
    add_registered(world, 4)
    rc, man = collect_cli(world)
    out = capsys.readouterr().out
    assert rc == 0
    assert man["ok_all"] is False and man["rows"] == man["rows_expected_from_chain"] == 10 and man["rows_identity_pass"] == 6 and man["rows_identity_fail"] == 4          # ok_all as the development collector writes it
    assert man["rows_identity_conflict"] == man["rows_inputs_not_ok"] == man["rows_geom_unequal"] == man["cells_failed"] == 0 and man["cells_by_state"] == {"ok": 3}
    assert man["sealed_mode"]["exit"] == {"case": "registered_only", "code": 0, "registered_identity_failures": 4, "other_identity_failures": 0, "blocking": []}
    bad = [r for r in read_rows(world.tv_root / "rows.csv") if r["identity_pass"] == "False"]
    assert [(r["scene"], r["chain_item_id"], r["gate_path"], r["v_plane"], r["v_env"]) for r in bad] == [("s990001", str(i), "plane", "", v) for i, v in zip((2, 3, 4, 5), ("-1.2864", "-0.6655", "-0.4257", "0.0"))]
    assert_everything_written(world)
    assert "ok_all False" in out and "registered_only" in out and "4 of the registered kind" in out and "tv.sha256 written" in out


def test_a_clean_root_ends_0_and_the_case_is_ok_all(world, capsys):
    rc, man = collect_cli(world)
    assert rc == 0 and man["ok_all"] is True and man["rows_identity_fail"] == 0
    assert man["sealed_mode"]["exit"] == {"case": "ok_all", "code": 0, "registered_identity_failures": 0, "other_identity_failures": 0, "blocking": []}
    assert_everything_written(world)
    assert "ok_all True" in capsys.readouterr().out


def test_a_carve_path_item_without_plane_volume_and_with_an_envelope_not_above_0_passes_the_collector_so_it_is_no_failure_at_all(world):
    add_item(world, "s990000", 9, -1.29, -1.29, volume_plane_ml=None)           # the 8 + 8 carve-path A1 rows of the first test's roots (docs/FULL_PLATES_CHAIN.md) pass the collector's identity
    rc, man = collect_cli(world)
    assert rc == 0 and man["ok_all"] is True and man["rows_identity_fail"] == 0
    assert man["sealed_mode"]["exit"] == {"case": "ok_all", "code": 0, "registered_identity_failures": 0, "other_identity_failures": 0, "blocking": []}
    r = [x for x in read_rows(world.tv_root / "rows.csv") if x["chain_item_id"] == "9"][0]
    assert (r["gate_path"], r["v_plane"], r["v_env"], r["identity_pass"]) == ("carve", "", "-1.29", "True")


OTHER_KINDS = [
    ("plane_volume_empty_but_envelope_above_0", "s990001", 50.0, 60.0, {"volume_plane_ml": None}),                                  # A1 does not cover an empty plane volume with an envelope above 0
    ("carve_path_plate_that_fails", "s990000", -1.29, -1.29, {"volume_plane_ml": None, "volume_ml": -1.4}),                         # envelope not above 0 and no plane volume, but not a plane-path plate
    ("chain_volume_is_not_the_envelope", "s990001", -0.5, -1.29, {"volume_plane_ml": None}),
    ("plane_volume_present_and_wrong", "s990001", 50.0, 60.0, {"volume_plane_ml": 51.0}),
    ("replay_envelope_is_not_the_chains", "s990001", -1.29, -1.29, {"volume_plane_ml": None, "volume_envelope_ml": -1.3}),
]


@pytest.mark.parametrize("with_registered", [False, True])
@pytest.mark.parametrize("kind,scene,vol,env,raw", OTHER_KINDS, ids=[k[0] for k in OTHER_KINDS])
def test_one_failure_of_another_kind_ends_6_alone_and_next_to_registered_failures(world, kind, scene, vol, env, raw, with_registered):
    if with_registered:
        add_registered(world, 2)
    add_item(world, scene, 9, vol, env, **raw)
    rc, man = collect_cli(world)
    assert rc == 6 == C2.EXIT_FLAGGED
    assert man["sealed_mode"]["exit"] == {"case": "flagged", "code": 6, "registered_identity_failures": 2 if with_registered else 0, "other_identity_failures": 1, "blocking": ["identity_failure_not_registered"]}
    assert man["rows_identity_fail"] == (3 if with_registered else 1) and man["ok_all"] is False
    assert_everything_written(world)                                                                              # the files are written first, as in the development collector


@pytest.mark.parametrize("how,state,other,blocking", [("not_run", "missing", 4, ["cell_without_result", "identity_failure_not_registered", "inputs_not_ok"]),
                                                       ("error", "error", 2, ["cell_without_result", "identity_failure_not_registered", "inputs_not_ok"]),
                                                       ("chain_file_absent", "skipped_chain_absent", 0, ["cell_without_result"])])
def test_a_cell_without_a_result_ends_6_also_when_every_failure_is_registered(world, how, state, other, blocking):
    add_registered(world, 1)
    if how == "error":
        world.replay.raise_for.add("s990002")
    if how == "chain_file_absent":
        (world.root / "runs" / "FROZEN1" / "val" / "s990002.json").unlink()
    rc, man = collect_cli(world, *(((1, 2),) if how == "not_run" else ()))                                      # stride shard 1 of 2 is the cell s990001 alone: the other two never run
    assert rc == 6 and state in man["cells_by_state"]
    ex = man["sealed_mode"]["exit"]
    assert ex["case"] == "flagged" and ex["code"] == 6 and ex["registered_identity_failures"] == 1 and ex["other_identity_failures"] == other
    assert ex["blocking"] == blocking                                                                          # a cell with no result: its rows (if the chain has items) are failures of no registered kind, and their inputs are not ok
    assert_everything_written(world)


def test_a_conflict_between_the_wrapper_and_the_collector_ends_6_next_to_registered_failures(world):
    add_registered(world, 1)
    assert C2.main(world.argv("run")) == 0
    f = world.tv_root / "automatic" / "FROZEN1" / "val" / "s990000.json"
    rec = json.loads(f.read_text())
    rec["items"][1]["plane_ml"], rec["items"][1]["carve_ml"] = 1.0, 2.0                                         # numbers that are not the chain's, while the wrapper's flag still says identity_ok
    f.write_text(json.dumps(rec))
    rc = C2.main(world.argv("collect"))
    man = json.loads((world.tv_root / "manifest.json").read_text())
    assert rc == 6 and man["rows_identity_conflict"] == 1 and man["ok_all"] is False
    assert man["sealed_mode"]["exit"] == {"case": "flagged", "code": 6, "registered_identity_failures": 1, "other_identity_failures": 1, "blocking": ["identity_failure_not_registered", "identity_conflict"]}
    assert_everything_written(world)


def test_a_cell_that_did_not_read_the_chains_inputs_ends_6(world, monkeypatch):
    add_registered(world, 1)
    monkeypatch.setattr(FR, "a5_name_list", lambda root, cap, scene: (["kiwi", "bread"], {"kiwi": 1, "bread": 1}, {}))      # the A5 names the replay reads are not the ones the chain stored
    rc, man = collect_cli(world)
    assert rc == 6 and man["rows_inputs_not_ok"] == 7
    assert man["sealed_mode"]["exit"] == {"case": "flagged", "code": 6, "registered_identity_failures": 0, "other_identity_failures": 7, "blocking": ["identity_failure_not_registered", "inputs_not_ok"]}
    assert_everything_written(world)


@pytest.mark.parametrize("with_registered", [False, True])
def test_a_geometry_mismatch_ends_6_even_where_the_development_collector_calls_it_ok(world, with_registered):
    if with_registered:
        add_registered(world, 1)
    world.replay.dev[("s990000", 0)] = {"footprint_cm2": 41.0}                                                  # the volumes are the chain's, the footprint is not: informational for ok_all
    rc, man = collect_cli(world)
    assert man["rows_geom_unequal"] == 1 and man["ok_all"] is (not with_registered) and rc == 6
    assert man["sealed_mode"]["exit"] == {"case": "flagged", "code": 6, "registered_identity_failures": 1 if with_registered else 0, "other_identity_failures": 0, "blocking": ["geometry_mismatch"]}
    assert_everything_written(world)


def test_the_manifest_keeps_the_development_fields_and_gets_one_field_in_the_sealed_block(tmp_path, monkeypatch):
    w = make_world(tmp_path, monkeypatch)
    add_registered(w, 2)
    dev_rows, dev_man = run_dev_path(w, tmp_path, "main")
    ctx, (rows, man) = run_and_collect(w)
    assert dev_man["ok_all"] is False and man["ok_all"] is False                                                # the development collector's own verdict, unchanged
    assert set(man) == set(dev_man) | {"sealed_mode"}
    for k in DEV_MANIFEST_KEYS:
        assert man[k] == dev_man[k], k
    assert set(man["sealed_mode"]) == {"seal", "seal_sha256", "seal_commit", "list_sha256", "root_name", "scenes_in_seal", "record", "exit"}
    assert man["sealed_mode"]["exit"]["case"] == "registered_only" and man["sealed_mode"]["exit"]["registered_identity_failures"] == 2
    assert [dict(r, seconds=None) for r in rows] == [dict(r, seconds=None) for r in dev_rows]                   # the rows are the development path's, registered failures included
    assert json.loads((w.tv_root / "manifest.json").read_text())["sealed_mode"]["exit"] == man["sealed_mode"]["exit"]


@pytest.fixture
def clean(world):
    ctx, (rows, man) = run_and_collect(world)
    return rows, man


@pytest.mark.parametrize("tweak,blocking", [
    ({"cells_expected": 0}, ["no_cells"]),
    ({"cells_failed": 1}, ["cell_without_result"]),
    ({"cells_by_state": {"ok": 2, "skipped_chain_absent": 1}}, ["cell_without_result"]),
    ({"cells_by_state": {"ok": 2, "skipped_other": 1}}, ["cell_without_result"]),
    ({"rows": 7}, ["rows_differ_from_the_chains_items"]),
    ({"rows_identity_conflict": 1}, ["identity_conflict"]),
    ({"rows_inputs_not_ok": 1}, ["inputs_not_ok"]),
    ({"rows_geom_unequal": 1}, ["geometry_mismatch"]),
    ({"code_commits": {"aaaa": 1, "bbbb": 2}}, ["several_code_commits"]),
    ({"chain_units_not_requested": 1}, ["chain_cells_not_in_the_list"]),
    ({"ok_all": False}, ["ok_all_false_for_an_unlisted_reason"]),                                              # ok_all is False and no listed condition explains it (and no registered failure): never exit 0
])
def test_every_condition_of_the_exit_makes_it_6_alone(clean, tweak, blocking):
    rows, man = clean
    assert C2.exit_decision(rows, man) == {"case": "ok_all", "code": 0, "registered_identity_failures": 0, "other_identity_failures": 0, "blocking": []}
    assert C2.exit_decision(rows, {**man, **tweak}) == {"case": "flagged", "code": 6, "registered_identity_failures": 0, "other_identity_failures": 0, "blocking": blocking}


def test_a_chain_side_skip_is_a_result_and_does_not_block(clean):
    rows, man = clean
    skips = {**man, "cells_by_state": {"ok": 1, "skipped_chain_error_row": 1, "skipped_no_items": 1}}
    assert C2.exit_decision(rows, skips) == {"case": "ok_all", "code": 0, "registered_identity_failures": 0, "other_identity_failures": 0, "blocking": []}


def test_the_decision_counts_registered_and_other_failing_rows_and_needs_a_registered_one_for_the_second_case(clean):
    rows, man = clean
    n = len(rows)
    two = rows + [dict(REGISTERED_ROW), dict(REGISTERED_ROW)]
    m2 = {**man, "ok_all": False, "rows": n + 2, "rows_expected_from_chain": n + 2, "rows_identity_fail": 2}
    assert C2.exit_decision(two, m2) == {"case": "registered_only", "code": 0, "registered_identity_failures": 2, "other_identity_failures": 0, "blocking": []}
    three = two + [dict(REGISTERED_ROW, gate_path="carve")]
    m3 = {**m2, "rows": n + 3, "rows_expected_from_chain": n + 3, "rows_identity_fail": 3}
    assert C2.exit_decision(three, m3) == {"case": "flagged", "code": 6, "registered_identity_failures": 2, "other_identity_failures": 1, "blocking": ["identity_failure_not_registered"]}
    assert C2.exit_decision(rows, {**man, "ok_all": False})["case"] == "flagged"                                 # not ok, but no registered failure to account for it


NOT_REGISTERED = [
    ("a row that passes", {"identity_pass": True}),
    ("carve path", {"gate_path": "carve"}), ("no gate path", {"gate_path": ""}), ("no gate path key", {"gate_path": None}),
    ("a plane volume", {"v_plane": -1.2864}), ("a plane volume of exactly 0", {"v_plane": 0.0}),
    ("no envelope", {"v_env": None}), ("an envelope that is not finite", {"v_env": float("nan")}), ("an envelope above 0", {"v_env": 1e-9, "v_stock": 1e-9}),
    ("no chain volume", {"v_stock": None}), ("a chain volume that is not the envelope", {"v_stock": -1.2}), ("a chain volume 2e-6 (relative) off the envelope", {"v_stock": -1.2864 * (1 + 2e-6)}),
    ("a chain volume 1e-9 off an envelope of exactly 0", {"v_env": 0.0, "v_stock": 1e-9}),
    ("no forced carve volume", {"v_carve": None}),
    ("a row that is not the chain's item in the re-run", {"row_status": "item_not_in_rerun"}), ("a cell that is not ok", {"cell_status": "error"}),
    ("inputs not ok", {"inputs_ok": False}), ("inputs unknown", {"inputs_ok": None}), ("a conflict", {"identity_conflict": True}),
]
STILL_REGISTERED = [
    ("a plane volume that is NaN is empty", {"v_plane": float("nan")}), ("an envelope of exactly 0 counts", {"v_env": 0.0, "v_stock": 0.0}), ("the chain's volume 5e-7 (relative) off the envelope", {"v_stock": -1.2864 * (1 + 5e-7)}),
    ("exact zeros that differ by 1e-13", {"v_env": 0.0, "v_stock": 1e-13}), ("a plane volume given as text that is no number is empty", {"v_plane": ""}),
]


def test_the_registered_kind_is_exactly_the_plane_path_a1_row_that_fails_the_collector_identity():
    assert C2.registered_identity_failure(REGISTERED_ROW) is True
    for what, change in NOT_REGISTERED:
        assert C2.registered_identity_failure({**REGISTERED_ROW, **change}) is False, what
    for what, change in STILL_REGISTERED:
        assert C2.registered_identity_failure({**REGISTERED_ROW, **change}) is True, what
    assert C2.registered_identity_failure({}) is False


REAL_ROOTS = [("results/fullplates/stage2/tv_rows_val.csv", "results/fullplates/stage2/manifest_val.json", 3, "registered_only"),
              ("results/fullplates/stage2/tv_rows_s1_main.csv", "results/fullplates/stage2/manifest_s1_main.json", 3, "registered_only"),
              ("results/fullplates/stage2/tv_rows_s1_v3b.csv", "results/fullplates/stage2/manifest_s1_v3b.json", 2, "registered_only"),
              ("results/fullplates/stage2r/tv_rows_valrep2.csv", "results/fullplates/stage2r/manifest_valrep2.json", 0, "ok_all"),
              ("results/fullplates/stage2r/tv_rows_valrep3.csv", "results/fullplates/stage2r/manifest_valrep3.json", 3, "registered_only")]


@pytest.mark.parametrize("rows_rel,man_rel,n_registered,case", REAL_ROOTS, ids=[r[0].split("tv_rows_")[1] for r in REAL_ROOTS])
def test_on_the_committed_rows_of_the_development_roots_the_registered_kind_is_what_the_stage_2_verdict_passes_and_the_exit_is_0(rows_rel, man_rel, n_registered, case):
    pd = pytest.importorskip("pandas")
    FC = pytest.importorskip("eval.fullplates_chain")
    if not (REPO / rows_rel).is_file() or not (REPO / man_rel).is_file():
        pytest.skip(f"{rows_rel} or {man_rel} is not in this checkout")
    df = pd.read_csv(REPO / rows_rel)
    verdict = FC.row_verdict(df)                                                                                # the stage-2 identity gate: a second derivation of 'an A1 row that passes'
    rows = df.astype(object).where(df.notna(), None).to_dict("records")
    got = [C2.registered_identity_failure(r) for r in rows]
    failing = ~df["identity_pass"].astype(bool)
    assert got == (failing & (df["gate_path"] == "plane") & verdict["a1"] & verdict["id_pass"]).tolist()
    assert sum(got) == n_registered == int(failing.sum())                                                       # every failing row of these roots is of the registered kind
    man = json.loads((REPO / man_rel).read_text())
    assert man["rows"] == len(rows) and man["rows_identity_fail"] == int(failing.sum())
    ex = C2.exit_decision(rows, man)
    assert ex == {"case": case, "code": 0, "registered_identity_failures": n_registered, "other_identity_failures": 0, "blocking": []}, (man["ok_all"], ex)


def test_the_constants_of_the_registered_kind_are_the_stage_2_ones():
    FC = pytest.importorskip("eval.fullplates_chain")
    assert (C2.A1_RTOL, C2.A1_ATOL) == (FC.ID_RTOL, FC.ID_ATOL)


def random_registered_like_rows(n, seed):
    """rows that start as the registered row and have each field replaced, with probability 0.12, by one of the values that break it (or by another that does not); the chain's volume is the envelope, 5e-7 off it
    (inside the tolerance), 3e-6 off it (outside), far, missing or NaN"""
    import random
    rnd = random.Random(seed)
    nan = float("nan")
    alt = {"identity_pass": [True], "gate_path": ["carve", ""], "v_plane": [nan, -1.0, 0.0, 3.0], "v_carve": [None, nan, 2.0], "row_status": ["item_not_in_rerun", "rerun_error"],
           "cell_status": ["error", "missing", "skipped_no_items"], "inputs_ok": [False, None], "identity_conflict": [True]}
    env_alt = [None, nan, 0.0, 1e-9, 0.7, 13.0, -1e-9, -2.5]
    rows = []
    for _ in range(n):
        r = dict(REGISTERED_ROW)
        for k, xs in alt.items():
            if rnd.random() < 0.12:
                r[k] = xs[rnd.randrange(len(xs))]
        env = env_alt[rnd.randrange(len(env_alt))] if rnd.random() < 0.25 else -1.2864
        r["v_env"] = env
        base = env if env is not None and env == env else -1.0
        kind = rnd.choice(["equal"] * 12 + ["near_ok", "near_bad", "far", "none", "nan"])
        r["v_stock"] = {"equal": env, "near_ok": base * (1 + 5e-7) if base else 5e-13, "near_bad": base * (1 + 3e-6) if base else 3e-9, "far": base + 1.0, "none": None, "nan": nan}[kind]
        rows.append(r)
    return rows


def test_the_registered_kind_equals_the_stage_2_verdict_on_the_plane_path_for_thousands_of_random_rows():
    """a second derivation: `fullplates_chain.row_verdict` (the stage-2 identity gate, vectorised, written for another purpose) and `registered_identity_failure` (one row at a time) agree on every one of
    6000 combinations of the fields they read, with plenty of rows on each side"""
    pd = pytest.importorskip("pandas")
    FC = pytest.importorskip("eval.fullplates_chain")
    rows = random_registered_like_rows(6000, 20261207)
    df = pd.DataFrame(rows)
    verdict = FC.row_verdict(df)
    want = (~df["identity_pass"].astype(bool) & (df["gate_path"] == "plane") & verdict["a1"] & verdict["id_pass"]).tolist()
    got = [C2.registered_identity_failure(r) for r in rows]
    assert got == want
    assert sum(got) > 500 and len(got) - sum(got) > 500
