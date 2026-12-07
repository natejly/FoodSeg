"""pipeline/eval/c2_threevol.py: the sealed-mode entry point of the three-volume replay for the second sealed plate test (CONFIRM-2; track MAIN/confirm2).

Everything is checked on a SYNTHETIC seal (a seal of the schema of results/confirm/sealed/SEAL.json over a tiny synthetic code tree, a META.json, the lists of one root) and SYNTHETIC chain roots (the fabricated chain
files of the development tests of the replay; the re-run itself is replaced by the same stand-in as there).  What is tested: the development entry point still refuses the second set; the sealed entry point refuses
without a seal, with a malformed seal, with a seal that fails verification (a changed code file, an unsealed file, a changed META.json, a changed list), with a scene outside the seal, with a root outside the base, with
a wrong sensor variant, a wrong root name, a wrong or missing code commit; with everything right it runs the SAME driver code as the development path (same rows on the same synthetic cells; the driver's own
functions are the ones called, with the arguments the CLI was given); the driver's guards are the seal's for the lifetime of one call and restored afterwards (also after an exception); tv.sha256 names and hashes every
cell file, rows.csv, manifest.json and CODE_COMMIT, is written after the rows, is never overwritten, and `verify_rows` finds every kind of change; a collection refuses when its outputs exist; no cell runs once the
rows are collected.  The mutants of pipeline/tools/c2tv_mutants.py must all be caught by this file."""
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
    for k in ("cells_expected", "cells_by_state", "cells_identity_pass", "cells_identity_fail", "rows", "rows_expected_from_chain", "rows_identity_pass", "rows_identity_fail", "rows_by_status", "rows_by_gate_path",
              "code_commits", "ok_all", "scene_list_size", "chain_list_size", "failed_cells", "arm", "capture", "variant", "root_tag", "order", "stamp_version", "environments"):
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
