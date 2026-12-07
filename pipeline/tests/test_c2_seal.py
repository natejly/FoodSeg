"""Tests of the CONFIRM-2 seal kit (eval.c2_seal) on SYNTHETIC trees: no real scan, no sealed data.  The central tests run the two CONFIRM-1 code paths that read a seal (`eval.frozen_seal.verify` and
`eval.frozen_score.seal_problems`) on a SEAL2 written by the kit, unchanged, for every root; the rest exercises every refusal and every digest of the kit."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from eval import c2_seal as K
from eval import frozen_config as C
from eval import frozen_score as FSC
from eval import frozen_seal as FS

IDS = ["s996000", "s996001", "s996002", "s996003"]
S9 = ["s996500", "s996501"]          # accepted, not all four (s996500 fails ONLY the near-plane gate on capture 1: there is no e2only root, it is an s9 scene like the other)
COMMIT = "0123456789abcdef0123456789abcdef01234567"
DOCS_CITED = ("docs/VAL_REPEAT.md", "docs/FULL_PLATES_CHAIN.md", "docs/FULL_PLATES_THIN.md", "docs/FULL_PLATES_KCAL.md", "docs/CONFIRM_ANATOMY.md", "docs/CONFIRM_PREREG.md", "docs/CONFIRM_RESULTS.md", "results/confirm/sealed/SEAL.json", "results/confirm/main/summary.json")
DOC, FIRST = "docs/CONFIRM_PREREG.md", "results/confirm/sealed/SEAL.json"
ROOTS_ALL = ["main", "rep2", "rep3", "s9", "v3b_high", "v3b_nom"]
E2_REASON = "qa_gate_t2: synth.qa_gate on the T2 scan: ['E2_near_plane']"
# the list of required paths of the synthetic commit: a pipeline file and a frz_ script (hashed by the rules) and the pre-registration (hashed only through --extra, which the world's flags pass)
REQUIRED_TEXT = "# the required paths of the synthetic commit\npipeline/eval/m.py\nscripts/bouchet/frz_c2_confirm.sh\n\ndocs/CONFIRM2_PREREG.md\n"


def scan(d: Path, n: int, tag: str = "") -> None:
    for sub in FS.FRAME_DIRS:
        (d / sub).mkdir(parents=True)
        for i in range(n):
            (d / sub / f"{i:06d}.x").write_text(f"{tag}{sub}{i}")
    (d / "gt").mkdir()
    (d / "gt" / "points.npz").write_text(f"gt{tag}")
    (d / "gt.json").write_text("{}")
    (d / "meta.json").write_text("{}")
    (d / "frames.jsonl").write_text("".join('{"index": %d}\n' % i for i in range(n)))


def qa_json(p: Path, **kw) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(kw))


def summary_for() -> dict:
    def item(i):
        return {"id": i, "mesh": f"m{i}", "category": "Apple", "family": "apple", "family_fresh": i == 2, "mesh_in_old_pool": False, "mass_suspect": False, "volume_source": "mesh_repaired_meshfix" if i == 2 else "mesh_weld", "pool_status": "x"}
    scenes = {}
    for k, s in enumerate(IDS):
        scenes[s] = {"recipe": "v1" if k % 2 == 0 else "v2", "family_status": "mixed", "any_mass_suspect": False, "any_mesh_in_old_pool": False, "all4": True, "in_primary": True, "rep2_ok": True, "rep3_ok": True,
                     "in_both_list": True, "identity_exact": True, "items": [item(1), item(2)]}
    for s in S9:
        scenes[s] = {"recipe": "v1", "family_status": "fresh_only", "any_mass_suspect": False, "any_mesh_in_old_pool": False, "all4": False, "in_primary": False, "rep2_ok": True, "rep3_ok": True, "in_both_list": False,
                     "identity_exact": None, "items": [item(1)]}
    fails = [{"scene": S9[1], "capture": "rep2", "class": "e2_only", "reasons": ["x"]},
                                                                                                                {"scene": S9[1], "capture": "T2+stock", "class": "other", "reasons": ["y"]}]
    return {"scenes": scenes, "failures": fails, "inputs_digest": "abc", "pending": [], "n_accepted_plate_confirm": len(scenes)}


def build_world(root: Path) -> dict:
    root.mkdir(parents=True)
    w = {"root": root}
    for k in ("stock", "t2", "rep2", "rep3", "var", "qa", "qarep", "code"):
        w[k] = root / k
    for s in IDS + S9:
        scan(w["stock"] / s, FS.N_STOCK, "st")
    for s in IDS:
        scan(w["t2"] / s, FS.N_T2, "t2")
    for rep in K.REPS:
        for s in IDS:
            scan(w[rep] / s, FS.N_T2, rep)
    for v in K.VARIANTS:
        for s in IDS:
            scan(w["var"] / v / "stock" / s, FS.N_STOCK, v + "st")
            for lab in ("T2", "rep2", "rep3"):
                scan(w["var"] / v / lab / s, FS.N_T2, v + lab)
    for s in IDS:
        qa_json(w["qa"] / f"{s}.json", ok=True, stock_ok=True, t2_ok=True)
        for rep in K.REPS:
            qa_json(w["qarep"] / rep / f"{s}.json", ok=True, reasons=[])
    for s in S9:
        qa_json(w["qa"] / f"{s}.json", ok=False, stock_ok=True, t2_ok=False, reasons=[E2_REASON])
    (root / "ids.txt").write_text("\n".join(IDS) + "\n")
    for rep in K.REPS:
        (root / f"{rep}_ok.txt").write_text("\n".join(IDS + ["s999999"]) + "\n")
    (root / "summary.json").write_text(json.dumps(summary_for()))
    code = w["code"]
    (code / "pipeline" / "eval").mkdir(parents=True)
    (code / "pipeline" / "eval" / "m.py").write_text("m = 1\n")
    (code / "scripts" / "bouchet").mkdir(parents=True)
    (code / "scripts" / "bouchet" / "frz_all.sh").write_text("#!/bin/bash\n")
    (code / "scripts" / "bouchet" / "frz_c2_confirm.sh").write_text("#!/bin/bash\n")
    (code / "scripts" / "bouchet" / "other.sh").write_text("#!/bin/bash\n")
    (code / K.REQUIRED_LIST).write_text(REQUIRED_TEXT)
    (code / "data").mkdir()
    (code / "data" / "x.csv").write_text("a,b\n")
    (code / "docs").mkdir()
    (code / "docs" / "CONFIRM2_PREREG.md").write_text("prereg\n")
    (code / "results" / "confirm2cap" / "lists").mkdir(parents=True)
    (code / "results" / "confirm2cap" / "lists" / "a.txt").write_text("a\n")
    (code / "results" / "confirm2cap" / "lists" / "FINAL_OK").write_text("ok\n")
    (code / "COMMIT").write_text(COMMIT[:8] + "\n")
    return w


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    return build_world(tmp_path_factory.mktemp("c2tpl") / "w")


class World:
    """A hard-link copy of the template (a test that changes a file must unlink it first: `put`)."""

    def __init__(self, template, dst: Path):
        shutil.copytree(template["root"], dst, copy_function=os.link, symlinks=True)
        self.root = dst
        self.p = {k: dst / k for k in ("stock", "t2", "rep2", "rep3", "var", "qa", "qarep", "code")}
        self.ids, self.s9 = list(IDS), list(S9)
        first = {k: FS.sha256_file(dst / "code" / k) for k in K.FIRST_SEAL_DOCS if (dst / "code" / k).is_file()}          # the deploy puts the first seal and, from it, the two documents into the code dir
        (dst / "code" / K.FIRST_SEAL).parent.mkdir(parents=True, exist_ok=True)
        (dst / "code" / K.FIRST_SEAL).write_text(json.dumps({"files": first}))

    def put(self, p: Path, text: str) -> None:
        p.unlink(missing_ok=True)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def drop(self, p: Path) -> None:
        shutil.rmtree(p) if p.is_dir() else p.unlink()

    def flags(self, out: Path, **over) -> list[str]:
        d = {"--ids": self.root / "ids.txt", "--stock-root": self.p["stock"], "--t2-root": self.p["t2"], "--rep-ok": None, "--var-root": self.p["var"], "--qa-dir": self.p["qa"], "--qa-rep-dir": self.p["qarep"],
             "--summary": self.root / "summary.json", "--min-n": "3", "--sid-range": "996000:998000", "--require-roots": ",".join(ROOTS_ALL), "--out": out,
             "--code": self.p["code"], "--commit": COMMIT, "--extra": "docs/CONFIRM2_PREREG.md", "--workers": "2"}
        d.update(over)
        argv: list[str] = []
        for k, v in d.items():
            if v is False:
                continue
            if isinstance(v, list):
                for x in v:
                    argv += [k, str(x)]
            elif k == "--rep-ok":
                argv += ["--rep-ok", f"rep2={self.root / 'rep2_ok.txt'}", "--rep-ok", f"rep3={self.root / 'rep3_ok.txt'}"]
            elif v is None:
                argv.append(k)
            else:
                argv += [k, str(v)]
        argv += ["--rep-root", f"rep2={self.p['rep2']}", "--rep-root", f"rep3={self.p['rep3']}"]
        return argv

    def seal(self, out: Path | None = None, cmd: str = "seal", **over):
        out = out or self.root / "sealed"
        argv = self.flags(out, **over)
        if cmd == "lists":
            i = 0
            clean = []
            while i < len(argv):
                if argv[i] in ("--code", "--commit", "--workers", "--extra"):
                    i += 2
                    continue
                clean.append(argv[i])
                i += 1
            argv = clean
        K.main([cmd] + argv)
        return out

    def seal_ok(self, **over) -> tuple[Path, dict]:
        out = self.seal(**over)
        return out, json.loads((out / K.SEAL_NAME).read_text())


@pytest.fixture()
def W(template, tmp_path):
    return World(template, tmp_path / "w")


def refused(W, out_name="sealed", **over):
    """Run the seal expecting a refusal; returns (exit code, CHECK.json problems or None)."""
    out = W.root / out_name
    with pytest.raises(SystemExit) as e:
        W.seal(out, **over)
    chk = out / "CHECK.json"
    assert not (out / K.SEAL_NAME).exists(), "a refused seal must not leave a SEAL2.json"
    return e.value.code, (json.loads(chk.read_text())["problems"] if chk.exists() else None)


def fs_verify(seal_path: Path, code: Path) -> int:
    d = Path(seal_path).parent
    return FS.verify(SimpleNamespace(seal=seal_path, code=code, lists_dir=d / "lists", meta=d / "META.json"))


# ------------------------------------------------------------------------------------------------------------------------------ the happy path
def test_seal_writes_every_artifact_and_roots(W, capsys):
    out, s = W.seal_ok()
    for f in (K.SEAL_NAME, "META.json", "CHECK.json", K.FLAT_NAME, K.FILES_SHA_NAME, K.ABSENT_NAME, f"{K.SEAL_NAME}.sha256", f"{K.COMPANION_DIR}/{K.COMPANION_NAME}", f"{K.COMPANION_DIR}/META.json"):
        assert (out / f).is_file(), f
    assert sorted(s["lists"]) == ROOTS_ALL and s["roots"] == ROOTS_ALL
    assert {k: v["n"] for k, v in s["lists"].items()} == {"main": 4, "rep2": 4, "rep3": 4, "v3b_nom": 4, "v3b_high": 4, "s9": 2}
    assert s["scene_ids"] == IDS and s["n_scenes"] == 4 and s["underpowered"] is False
    assert s["commit"] == COMMIT and s["s9"] == {"n": 2, "scenes": S9} and "e2only" not in json.dumps(s)
    assert all(k in s for k in K.CONFIRM1_KEYS) and s["schema"] == K.SCHEMA
    assert s["by_recipe"] == {"v1": 2, "v2": 2} and s["by_family_status"] == {"mixed": 4}
    assert s["sset"] == "confirm" and s["command"].startswith("bash ") and "frz_c2_confirm.sh" in s["command"] and str(out) in s["command"]
    assert s["summary_inputs_digest"] == "abc" and s["summary_sha256"] == FS.sha256_file(W.root / "summary.json")
    assert s["meta_sha256"] == FS.sha256_file(out / "META.json") and s["scene_list_sha256"] == K.ids_digest(IDS)
    line = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert line["sealed"] is True and line["n_scenes"] == 4 and line["s9_companion"] is True and line["roots"]["main"] == 4


def test_lists_point_at_the_right_scans(W):
    out, s = W.seal_ok()

    def dirs(root, cap):
        return [ln.split("\t")[1] for ln in (out / "lists" / root / f"{cap}.txt").read_text().splitlines()]
    assert dirs("main", "T0") == [str(W.p["stock"] / i) for i in IDS] and dirs("main", "T2") == [str(W.p["t2"] / i) for i in IDS]
    for rep in K.REPS:
        assert dirs(rep, "T0") == dirs("main", "T0") and dirs(rep, "T2") == [str(W.p[rep] / i) for i in IDS]
    for v in K.VARIANTS:
        assert dirs(v, "T0") == [str(W.p["var"] / v / "stock" / i) for i in IDS] and dirs(v, "T2") == [str(W.p["var"] / v / "T2" / i) for i in IDS]
    assert dirs("s9", "T0") == dirs("s9", "T2") == [str(W.p["stock"] / i) for i in S9]
    assert not (out / "lists" / "e2only").exists() and not (out / "derived").exists()
    assert (out / "lists" / "main" / "T0.txt").read_text().startswith(f"confirm\t{W.p['stock'] / 's996000'}")
    assert (out / "lists" / "s9" / "T0.txt").read_bytes() == (out / K.COMPANION_DIR / "lists" / "main" / "T0.txt").read_bytes()
    assert (out / "lists" / "s9" / "T2.txt").read_bytes() == (out / K.COMPANION_DIR / "lists" / "main" / "T2.txt").read_bytes()
    for r, h in s["lists"].items():
        assert FS.sha256_file(out / "lists" / r / "T0.txt") == h["T0"] and FS.sha256_file(out / "lists" / r / "T2.txt") == h["T2"]


def test_frozen_seal_verify_accepts_seal2_unchanged_for_the_seal_and_the_companion(W, capsys):
    out, s = W.seal_ok()
    capsys.readouterr()
    assert fs_verify(out / K.SEAL_NAME, W.p["code"]) == 0
    assert "seal verified" in capsys.readouterr().out
    c = out / K.COMPANION_DIR
    assert fs_verify(c / K.COMPANION_NAME, W.p["code"]) == 0


def root_dir(tmp: Path, out: Path, name: str, seal_root: str | None = None, tag: str = "") -> Path:
    """A chain root as frz_all.sh makes it: lists/T0.txt and T2.txt copied from the sealed list dir."""
    r = tmp / f"chain_{name}{tag}"
    (r / "lists").mkdir(parents=True)
    for cap in ("T0", "T2"):
        shutil.copy(out / "lists" / (seal_root or name) / f"{cap}.txt", r / "lists" / f"{cap}.txt")
    return r


def score_problems(seal_path: Path, code: Path, root: Path, variant, root_name):
    meta = seal_path.parent / "META.json"
    lists = {c: FSC.read_list(root / "lists" / f"{c}.txt") for c in ("T0", "T2")}
    old = C.ROOT
    try:
        C.ROOT = code                                                      # seal_problems verifies the files under frozen_config.ROOT
        return FSC.seal_problems(seal_path, root, meta, lists, variant, root_name)
    finally:
        C.ROOT = old


@pytest.mark.parametrize("name,variant,root_name", [("main", "iphone_v2", None), ("main", "iphone_v2", "main"), ("rep2", "iphone_v2", "rep2"), ("rep3", "iphone_v2", "rep3"), ("v3b_nom", "v3b_nom", None),
                                                    ("v3b_nom", "v3b_nom", "v3b_nom"), ("v3b_high", "v3b_high", "v3b_high")])
def test_frozen_score_seal_problems_accept_every_root_of_seal2(W, tmp_path, name, variant, root_name):
    out, s = W.seal_ok()
    r = root_dir(tmp_path, out, name)
    assert score_problems(out / K.SEAL_NAME, W.p["code"], r, variant, root_name) == []


def test_the_companion_seal_makes_the_s9_root_pass_and_the_primary_seal_cannot(W, tmp_path):
    out, s = W.seal_ok()
    c = out / K.COMPANION_DIR
    r = root_dir(tmp_path, c, "s9", "main")
    assert score_problems(c / K.COMPANION_NAME, W.p["code"], r, "iphone_v2", None) == []
    r2 = root_dir(tmp_path, out, "s9", tag="_primary")
    p = score_problems(out / K.SEAL_NAME, W.p["code"], r2, "iphone_v2", "s9")
    assert any("not in the sealed list" in x for x in p)                   # why the companion exists: the s9 scenes are outside scene_ids


def test_score_refuses_a_chain_root_whose_list_is_not_the_sealed_one(W, tmp_path):
    out, s = W.seal_ok()
    r = root_dir(tmp_path, out, "rep2")
    (r / "lists" / "T2.txt").write_text((r / "lists" / "T2.txt").read_text().replace("s996000", "s996001", 1))
    assert any("does not hash to the sealed list" in x for x in score_problems(out / K.SEAL_NAME, W.p["code"], r, "iphone_v2", "rep2"))
    r = root_dir(tmp_path, out, "rep3")
    assert any("has no list for root" in x for x in score_problems(out / K.SEAL_NAME, W.p["code"], r, "iphone_v2", "rep9"))


def test_module_verify_passes_and_prints(W, capsys):
    out, s = W.seal_ok()
    assert K.verify_seal(out / K.SEAL_NAME, W.p["code"], ROOTS_ALL) == []
    capsys.readouterr()
    with pytest.raises(SystemExit) as e:
        K.main(["verify", str(out / K.SEAL_NAME), "--code", str(W.p["code"]), "--require-roots", ",".join(ROOTS_ALL)])
    assert e.value.code == 0 and "seal2 verified" in capsys.readouterr().out


def test_the_seal_is_a_function_of_its_inputs(W, tmp_path):
    out1, s1 = W.seal_ok(out=tmp_path / "a")
    out2, s2 = W.seal_ok(out=tmp_path / "b")
    for k in ("scene_list_sha256", "trees", "files_digest", "qa_digest", "qa_rep_digest", "by_recipe", "meta_sha256", "s9"):
        assert s1[k] == s2[k], k
    for r in ROOTS_ALL:
        assert s1["lists"][r] == s2["lists"][r], r


# ------------------------------------------------------------------------------------------------------------------------------ verify catches every kind of change
def sealed(W):
    out, s = W.seal_ok()
    return out, W.p["code"]


def vprobs(out, code, roots=ROOTS_ALL):
    return K.verify_seal(out / K.SEAL_NAME, code, roots)


def test_verify_catches_a_changed_new_and_removed_code_file(W):
    out, code = sealed(W)
    W.put(code / "pipeline" / "eval" / "m.py", "m = 2\n")
    assert any(p.startswith("FILE pipeline/eval/m.py") for p in vprobs(out, code))
    W.put(code / "pipeline" / "eval" / "m.py", "m = 1\n")
    assert vprobs(out, code) == []
    W.put(code / "pipeline" / "eval" / "new.py", "n = 1\n")
    assert "UNSEALED FILE pipeline/eval/new.py" in vprobs(out, code)
    (code / "pipeline" / "eval" / "new.py").unlink()
    W.put(code / "scripts" / "bouchet" / "frz_c2_new.sh", "#!/bin/bash\n")
    assert "UNSEALED FILE scripts/bouchet/frz_c2_new.sh" in vprobs(out, code)
    (code / "scripts" / "bouchet" / "frz_c2_new.sh").unlink()
    W.put(code / "scripts" / "bouchet" / "other.sh", "changed\n")                      # a script without the frz_ prefix is not hashed: the seal does not see it
    assert vprobs(out, code) == []
    (code / "pipeline" / "eval" / "m.py").unlink()
    assert any(p.startswith("FILE pipeline/eval/m.py") for p in vprobs(out, code))


def test_verify_catches_a_changed_extra_and_data_file(W):
    out, code = sealed(W)
    W.put(code / "docs" / "CONFIRM2_PREREG.md", "edited\n")
    assert any("docs/CONFIRM2_PREREG.md" in p for p in vprobs(out, code))
    W.put(code / "docs" / "CONFIRM2_PREREG.md", "prereg\n")
    W.put(code / "data" / "x.csv", "changed\n")
    assert any("data/x.csv" in p for p in vprobs(out, code))


@pytest.mark.parametrize("what", ["meta", "list_main_T0", "list_rep2_T2", "list_missing", "companion_list", "companion_meta", "companion_file"])
def test_verify_catches_changed_lists_meta_and_companion(W, what):
    out, code = sealed(W)
    c = out / K.COMPANION_DIR
    target = {"meta": out / "META.json", "list_main_T0": out / "lists" / "main" / "T0.txt", "list_rep2_T2": out / "lists" / "rep2" / "T2.txt",
              "list_missing": out / "lists" / "v3b_nom" / "T2.txt", "companion_list": c / "lists" / "main" / "T0.txt", "companion_meta": c / "META.json", "companion_file": c / K.COMPANION_NAME}[what]
    if what == "list_missing":
        target.unlink()
    else:
        W.put(target, target.read_text() + "\n# x\n")
    probs = vprobs(out, code)
    want = {"meta": "META.json does not hash to the sealed meta_sha256", "list_main_T0": "list main/T0.txt does not hash to the sealed value", "list_rep2_T2": "list rep2/T2.txt does not hash to the sealed value",
            "list_missing": "list v3b_nom/T2.txt missing", "companion_list": "frozen_seal.verify fails on the s9 companion seal",
            "companion_meta": "frozen_seal.verify fails on the s9 companion seal", "companion_file": "the s9 companion seal does not hash to the value in SEAL2.json"}[what]
    assert any(want in p for p in probs), (what, probs)


def test_verify_catches_tampered_seal_fields(W):
    out, code = sealed(W)
    p = out / K.SEAL_NAME
    cases = [(lambda d: d.__setitem__("scene_ids", d["scene_ids"][:-1]), ["scene_ids do not hash to scene_list_sha256", "root main: the scenes are not scene_ids"]),
             (lambda d: d.__setitem__("files_digest", "0" * 64), ["files_digest does not match the files of the seal", f"{K.FLAT_NAME} does not say"]),
             (lambda d: d.__setitem__("extras", ["nope/x"]), ["extra nope/x is not among the hashed files"]),
             (lambda d: d.pop("by_recipe"), ["missing key by_recipe"]),
             (lambda d: d["files"].__setitem__("pipeline/eval/zzz.py", "1" * 64), ["FILE pipeline/eval/zzz.py", "files_digest does not match"]),
             (lambda d: d["s9"].__setitem__("scenes", ["s996500"]), ["root s9: the scenes are not the s9 scenes of the seal", "the companion's scenes are not the s9 scenes of SEAL2.json"])]
    for k, (edit, wants) in enumerate(cases):
        t = json.loads(p.read_text())
        edit(t)
        q = out.parent / f"tampered{k}"
        q.mkdir()
        for f in (K.FLAT_NAME, K.FILES_SHA_NAME, K.ABSENT_NAME, "META.json"):
            shutil.copy(out / f, q / f)
        shutil.copytree(out / "lists", q / "lists")
        shutil.copytree(out / K.COMPANION_DIR, q / K.COMPANION_DIR)
        (q / K.SEAL_NAME).write_text(json.dumps(t, indent=1, sort_keys=True))
        probs = K.verify_seal(q / K.SEAL_NAME, code, ROOTS_ALL)
        for want in wants:
            assert any(want in x for x in probs), (k, want, probs)
    assert json.loads(p.read_text())["scene_ids"] == IDS


def rewrite_companion(out: Path, mutate) -> None:
    """Change the companion seal (valid JSON) and keep every OTHER record consistent (SEAL2.json's hash of it, the flat file), so that only the check under test can fire."""
    cp = out / K.COMPANION_DIR / K.COMPANION_NAME
    c = json.loads(cp.read_text())
    mutate(c)
    cp.unlink()
    cp.write_text(json.dumps(c, indent=1, sort_keys=True))
    sp = out / K.SEAL_NAME
    s = json.loads(sp.read_text())
    s["s9_companion"]["sha256"] = FS.sha256_file(cp)
    sp.unlink()
    sp.write_text(json.dumps(s, indent=1, sort_keys=True))
    fp = out / K.FLAT_NAME
    fp.unlink()
    fp.write_text("\n".join(K.flat_lines(s, c, s["s9_companion"]["sha256"])) + "\n")


def test_verify_checks_the_companion_against_the_primary_seal(W):
    out, code = sealed(W)
    assert vprobs(out, code) == []
    cp = out / K.COMPANION_DIR / K.COMPANION_NAME
    original = cp.read_text()
    # (a) the companion changed but SEAL2.json still carries the old hash
    c = json.loads(original)
    c["n_scenes"] = 99
    cp.unlink()
    cp.write_text(json.dumps(c, indent=1, sort_keys=True))
    assert "the s9 companion seal does not hash to the value in SEAL2.json" in vprobs(out, code)
    cp.unlink()
    cp.write_text(original)
    assert vprobs(out, code) == []
    rewrite_companion(out, lambda c: c.__setitem__("commit", "f" * 40))
    assert vprobs(out, code) == ["the s9 companion seal is for a different commit"]
    rewrite_companion(out, lambda c: c.__setitem__("commit", COMMIT))
    rewrite_companion(out, lambda c: c.__setitem__("files_digest", "1" * 64))
    assert vprobs(out, code) == ["the s9 companion seal hashes different files than SEAL2.json"]
    rewrite_companion(out, lambda c: c.__setitem__("files_digest", json.loads((out / K.SEAL_NAME).read_text())["files_digest"]))
    rewrite_companion(out, lambda c: c["files"].__setitem__("pipeline/eval/m.py", "2" * 64))
    assert "the s9 companion seal hashes different files than SEAL2.json" in vprobs(out, code)
    rewrite_companion(out, lambda c: c["files"].__setitem__("pipeline/eval/m.py", json.loads((out / K.SEAL_NAME).read_text())["files"]["pipeline/eval/m.py"]))
    assert vprobs(out, code) == []
    rewrite_companion(out, lambda c: c.__setitem__("scene_ids", c["scene_ids"][:1]))
    p = vprobs(out, code)
    assert "the companion's scenes are not the s9 scenes of SEAL2.json" in p and "root main: the scenes are not scene_ids" in p
    rewrite_companion(out, lambda c: c.__setitem__("scene_ids", S9))
    c2 = json.loads(cp.read_text())
    assert K.verify_seal(out / K.SEAL_NAME, code, ROOTS_ALL) == []
    (out / K.COMPANION_DIR / "META.json").unlink()
    assert any("frozen_seal.verify fails on the s9 companion seal" in x for x in vprobs(out, code)) and c2["scene_ids"] == S9
    cp.unlink()
    assert "the s9 companion seal file is missing" in vprobs(out, code)


def test_qa_digest_does_not_depend_on_the_order_of_the_scenes(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text("1")
    b.write_text("2")
    assert K.qa_digest({"b": b, "a": a}) == K.qa_digest({"a": a, "b": b}) != K.qa_digest({"a": b, "b": a})


def test_verify_checks_the_flat_files_and_the_required_roots(W):
    out, code = sealed(W)
    W.put(out / K.FLAT_NAME, (out / K.FLAT_NAME).read_text().replace("commit ", "commit x", 1))
    assert any(K.FLAT_NAME in p for p in vprobs(out, code))
    W.put(out / K.FLAT_NAME, (out / K.FLAT_NAME).read_text().replace("commit x", "commit ", 1))
    assert vprobs(out, code) == []
    W.put(out / K.FILES_SHA_NAME, (out / K.FILES_SHA_NAME).read_text() + "0  zzz\n")
    assert any(K.FILES_SHA_NAME in p for p in vprobs(out, code))
    W.put(out / K.FILES_SHA_NAME, "\n".join(K.files_sha_lines(json.loads((out / K.SEAL_NAME).read_text())["files"])[0]) + "\n")
    absent_text = (out / K.ABSENT_NAME).read_text()
    W.put(out / K.ABSENT_NAME, absent_text + "data/zzz.csv\n")
    assert any(K.ABSENT_NAME in p for p in vprobs(out, code))
    W.put(out / K.ABSENT_NAME, absent_text)
    assert vprobs(out, code) == []
    assert "required root nonesuch is not in the seal" in vprobs(out, code, ROOTS_ALL + ["nonesuch"])


def test_verify_checks_the_scene_relations_of_the_roots(W):
    out, code = sealed(W)
    q = out / "lists" / "rep2"
    txt = (q / "T0.txt").read_text()
    s = json.loads((out / K.SEAL_NAME).read_text())
    for name, want in (("main", "root main: the scenes are not scene_ids"), ("rep2", "root rep2: scenes outside scene_ids"), ("s9", "root s9: the scenes are not the s9 scenes of the seal")):
        d = out.parent / f"rel_{name}"
        shutil.copytree(out / "lists", d)
        for cap in ("T0", "T2"):
            f = d / name / f"{cap}.txt"
            lines = f.read_text().splitlines()
            lines[0] = lines[0].rsplit("/", 1)[0] + "/s999999"
            f.write_text("\n".join(lines) + "\n")
        assert want in K.seal_scene_problems(s, d), name
    assert K.seal_scene_problems(s, out / "lists") == []
    assert txt


# ------------------------------------------------------------------------------------------------------------------------------ every refusal of the seal
def test_a_second_seal_in_the_same_dir_is_refused(W):
    out, s = W.seal_ok()
    with pytest.raises(SystemExit) as e:
        W.seal(out)
    assert "already exists" in str(e.value.code)


def test_a_missing_or_short_scan_is_refused_with_the_scene_and_the_capture(W):
    W.drop(W.p["stock"] / "s996001")
    code, probs = refused(W)
    assert code == 2 and any(p.startswith("stock:") for p in probs["s996001"])


def test_a_short_capture_one_scan_is_refused(W):
    W.drop(W.p["t2"] / "s996002" / "rgb" / "000031.x")
    code, probs = refused(W)
    assert any(p.startswith("t2: rgb: 31 files, expected 32") for p in probs["s996002"])


def test_a_missing_or_failed_qa_record_is_refused(W):
    (W.p["qa"] / "s996000.json").unlink()
    _, probs = refused(W)
    assert "qa: no QA json" in probs["s996000"]
    W.put(W.p["qa"] / "s996000.json", json.dumps({"ok": False, "stock_ok": True, "t2_ok": False, "reasons": ["x"]}))
    _, probs = refused(W)
    assert any(p.startswith("qa: QA not ok") for p in probs["s996000"])


def test_a_repeat_with_a_missing_scan_or_failed_qa_is_refused(W):
    W.drop(W.p["rep2"] / "s996003")
    _, probs = refused(W)
    assert any(p.startswith("rep2:") for p in probs["s996003"])
    W2 = W
    W2.put(W2.p["qarep"] / "rep3" / "s996001.json", json.dumps({"ok": False, "reasons": ["x"]}))
    _, probs = refused(W2)
    assert any(p.startswith("rep3 qa: QA not ok") for p in probs["s996001"])


def test_a_primary_scene_without_a_valid_repeat_is_refused_unless_partial_is_allowed(W):
    W.put(W.root / "rep3_ok.txt", "\n".join(IDS[:3]) + "\n")
    _, probs = refused(W)
    assert any("1 primary scenes have no valid rep3" in p for p in probs["rep3"])
    out, s = W.seal_ok(**{"--allow-partial-repeats": None})
    assert s["lists"]["rep3"]["n"] == 3 and s["lists"]["rep2"]["n"] == 4
    assert K.verify_seal(out / K.SEAL_NAME, W.p["code"], ROOTS_ALL) == []


def test_a_missing_variant_scan_is_refused_unless_partial_is_allowed(W):
    W.drop(W.p["var"] / "v3b_nom" / "T2" / "s996002")
    _, probs = refused(W)
    assert any("1 primary scenes lack a complete v3b_nom" in p for p in probs["v3b_nom"])
    out, s = W.seal_ok(**{"--allow-partial-variants": None})
    assert s["lists"]["v3b_nom"]["n"] == 3 and s["lists"]["v3b_nom"]["missing"] == ["s996002"] and s["lists"]["v3b_high"]["n"] == 4
    assert "missing" not in s["lists"]["v3b_high"]


def test_a_missing_variant_repeat_scan_is_refused(W):
    W.drop(W.p["var"] / "v3b_high" / "rep2" / "s996001")
    _, probs = refused(W)
    assert any(p.startswith("v3b_high/rep2:") for p in probs["s996001"])


def test_a_missing_s9_stock_scan_or_qa_is_refused(W):
    W.drop(W.p["stock"] / "s996501")
    _, probs = refused(W)
    assert any(p.startswith("s9 stock:") for p in probs["s996501"])
    W.drop(W.p["stock"] / "s996500")
    _, probs = refused(W)
    assert any(p.startswith("s9 stock:") for p in probs["s996500"])
    W.p["stock"].joinpath("s996500").mkdir()
    scan(W.p["stock"] / "s996500x", FS.N_STOCK)
    shutil.rmtree(W.p["stock"] / "s996500")
    os.rename(W.p["stock"] / "s996500x", W.p["stock"] / "s996500")
    W2 = W
    (W2.p["qa"] / "s996500.json").unlink()
    _, probs = refused(W2)
    assert "s9: no QA json" in probs["s996500"]
    W2.put(W2.p["qa"] / "s996500.json", json.dumps({"ok": False, "stock_ok": False}))
    _, probs = refused(W2)
    assert "s9: the QA record does not say stock_ok" in probs["s996500"]


def test_the_summary_is_held_against_the_list(W):
    f = json.loads((W.root / "summary.json").read_text())
    f["scenes"]["s996001"]["all4"] = False
    f["scenes"]["s996002"]["in_primary"] = False
    f["scenes"]["s996003"]["rep2_ok"] = False
    f["scenes"]["s999000"] = dict(f["scenes"]["s996500"], in_primary=True, all4=True)
    W.put(W.root / "summary.json", json.dumps(f))
    with pytest.raises(SystemExit):
        W.seal(**{"--no-s9": None, "--require-roots": "main"})
    probs = json.loads((W.root / "sealed" / "CHECK.json").read_text())["problems"]["(summary)"]
    for want in ("s996001: the summary says it does not pass all four captures", "s996002: the summary says it is not in the primary list", "s996003: the summary says rep2 is not ok",
                 "the summary's primary scenes are not all in the list: ['s999000']"):
        assert want in probs


def test_a_scene_missing_from_the_summary_is_refused(W):
    f = json.loads((W.root / "summary.json").read_text())
    del f["scenes"]["s996003"]
    W.put(W.root / "summary.json", json.dumps(f))
    with pytest.raises(SystemExit):
        W.seal(**{"--no-s9": None, "--require-roots": "main"})
    assert "s996003: not in the summary's scenes" in json.loads((W.root / "sealed" / "CHECK.json").read_text())["problems"]["(summary)"]


def test_not_all4_scenes_in_the_primary_list_are_refused(W):
    f = json.loads((W.root / "summary.json").read_text())
    f["scenes"]["s996000"]["all4"] = False
    W.put(W.root / "summary.json", json.dumps(f))
    with pytest.raises(SystemExit) as e:
        W.seal()
    assert "flagged not-all4 are in the primary list" in str(e.value.code)


def test_ids_outside_the_range_or_duplicated_or_empty_are_refused(W):
    W.put(W.root / "ids.txt", "\n".join(IDS + ["s992000"]) + "\n")
    with pytest.raises(SystemExit) as e:
        W.seal()
    assert "outside s996000-s997999" in str(e.value.code)
    W.put(W.root / "ids.txt", "\n".join(IDS + ["s997999x"]) + "\n")
    with pytest.raises(SystemExit) as e:
        W.seal()
    assert "outside s996000-s997999" in str(e.value.code)
    W.put(W.root / "ids.txt", "\n".join(IDS + [IDS[0]]) + "\n")
    with pytest.raises(SystemExit) as e:
        W.seal()
    assert "duplicate" in str(e.value.code)
    W.put(W.root / "ids.txt", "")
    with pytest.raises(SystemExit) as e:
        W.seal()
    assert "no scene ids" in str(e.value.code)
    W.put(W.root / "ids.txt", "\n".join(IDS + ["s998000"]) + "\n")
    with pytest.raises(SystemExit) as e:
        W.seal()
    assert "outside s996000-s997999" in str(e.value.code)
    W.put(W.root / "ids.txt", "\n".join(["s996000"] + ["s997999"]) + "\n")                # both ends of the range are inside it
    assert K.read_primary(W.root / "ids.txt", (996000, 998000)) == ["s996000", "s997999"]


def test_underpowered_is_refused_unless_allowed_and_is_recorded(W):
    code, _ = refused(W, **{"--min-n": "5"})
    assert code == 2
    out, s = W.seal_ok(**{"--min-n": "5", "--allow-underpowered": None})
    assert s["underpowered"] is True and json.loads((out / "CHECK.json").read_text())["underpowered"] is True
    assert json.loads((out / K.COMPANION_DIR / K.COMPANION_NAME).read_text())["underpowered"] is True        # 2 s9 scenes < 5
    out2, s2 = W.seal_ok(out=W.root / "sealed2", **{"--min-n": "4"})
    assert s2["underpowered"] is False                                                                      # n == min_n is not underpowered


def test_the_commit_must_be_given_and_must_match_the_code_dir(W):
    with pytest.raises(SystemExit) as e:
        W.seal(**{"--commit": False})
    assert "(the full sha of the sealed commit) is required" in str(e.value.code)
    with pytest.raises(SystemExit) as e:
        W.seal(**{"--commit": "unknown"})
    assert "(the full sha of the sealed commit) is required" in str(e.value.code)
    with pytest.raises(SystemExit) as e:
        W.seal(**{"--commit": "ffffffff" + COMMIT[8:]})
    assert "holds commit" in str(e.value.code)
    assert not (W.root / "sealed" / K.SEAL_NAME).exists()


def test_forbidden_path_substrings_are_refused_for_every_path(W):
    for key in ("--stock-root", "--out"):
        bad = W.root / "has_seal2_inside"
        shutil.copytree(W.p["stock"], bad, copy_function=os.link) if key == "--stock-root" else None
        with pytest.raises(SystemExit) as e:
            W.seal(**{key: bad, "--forbid-paths": "seal2,confirm2"})
        assert "forbidden" in str(e.value.code)
    out, s = W.seal_ok(**{"--forbid-paths": "seal2,confirm2"})
    assert s["n_scenes"] == 4


def test_required_roots_must_all_be_built(W):
    with pytest.raises(SystemExit):
        W.seal(**{"--var-root": False})
    assert json.loads((W.root / "sealed" / "CHECK.json").read_text())["problems"]["(roots)"] == ["required root v3b_high was not built (missing input?)", "required root v3b_nom was not built (missing input?)"]
    out, s = W.seal_ok(**{"--var-root": False, "--require-roots": "main,rep2,rep3,s9"})
    assert sorted(s["lists"]) == ["main", "rep2", "rep3", "s9"] and not [k for k in s["trees"] if k.startswith("v3b")]


def test_extra_files_are_hashed_and_a_missing_extra_is_refused(W):
    out, s = W.seal_ok(**{"--extra": ["docs/CONFIRM2_PREREG.md", "results/confirm2cap/lists"]})
    f = s["files"]
    assert f["docs/CONFIRM2_PREREG.md"] == FS.sha256_file(W.p["code"] / "docs" / "CONFIRM2_PREREG.md")
    assert f["results/confirm2cap/lists/a.txt"] == FS.sha256_file(W.p["code"] / "results/confirm2cap/lists/a.txt") and "results/confirm2cap/lists/FINAL_OK" in f
    assert s["extras"] == ["docs/CONFIRM2_PREREG.md", "results/confirm2cap/lists", K.REQUIRED_LIST]                  # the list of required paths is an implicit extra (.txt is not hashed by the rules)
    with pytest.raises(SystemExit) as e:
        W.seal(out=W.root / "s3", **{"--extra": "docs/NOPE.md"})
    assert "does not exist" in str(e.value.code)
    (W.root / "code" / "empty").mkdir()
    with pytest.raises(SystemExit) as e:
        W.seal(out=W.root / "s4", **{"--extra": "empty"})
    assert "holds no file" in str(e.value.code)


def test_extra_abs_is_hashed_as_bytes_and_must_exist(W):
    ex = W.root / "sha256_cluster.txt"
    ex.write_text("abc\n")
    out, s = W.seal_ok(**{"--extra-abs": f"mirror={ex}"})
    assert s["extra_abs"] == {"mirror": {"path": str(ex), "sha256": FS.sha256_file(ex), "size": 4}}
    with pytest.raises(SystemExit) as e:
        W.seal(out=W.root / "s5", **{"--extra-abs": f"mirror={W.root / 'nope.txt'}"})
    assert "is not a file" in str(e.value.code)


# ------------------------------------------------------------------------------------------------------------------------------ files, digests, flat files
def test_the_hashed_files_cover_pipeline_frz_scripts_data_and_extras_but_not_other_scripts(W):
    out, s = W.seal_ok()
    f = s["files"]
    assert "pipeline/eval/m.py" in f and "scripts/bouchet/frz_c2_confirm.sh" in f and "scripts/bouchet/frz_all.sh" in f and "data/x.csv" in f and "docs/CONFIRM2_PREREG.md" in f
    assert "scripts/bouchet/other.sh" not in f and "COMMIT" not in f
    assert f["data/densities.csv"] is None and f["docs/CONFIRM_PREREG.md"] is None                      # absent single files are recorded as absent, as in CONFIRM-1
    assert s["files_digest"] == K.files_digest(f) and (out / K.ABSENT_NAME).read_text().split() == sorted(k for k, v in f.items() if v is None)


def test_the_sha256sum_file_verifies_the_code_dir_with_the_real_tool(W):
    out, s = W.seal_ok()
    r = subprocess.run(["sha256sum", "-c", "--quiet", "--strict", str(out / K.FILES_SHA_NAME)], cwd=W.p["code"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    lines = (out / K.FILES_SHA_NAME).read_text().splitlines()
    files = json.loads((out / K.SEAL_NAME).read_text())["files"]
    assert len(lines) == sum(1 for v in files.values() if v) and all(re.fullmatch(r"[0-9a-f]{64}  \S+", ln) for ln in lines) and "None" not in "".join(lines)
    W.put(W.p["code"] / "pipeline" / "eval" / "m.py", "tampered\n")
    r = subprocess.run(["sha256sum", "-c", "--quiet", str(out / K.FILES_SHA_NAME)], cwd=W.p["code"], capture_output=True, text=True)
    assert r.returncode != 0 and "m.py" in r.stdout


def test_the_flat_file_has_the_values_the_launcher_reads(W):
    out, s = W.seal_ok()
    kv = {}
    for ln in (out / K.FLAT_NAME).read_text().splitlines():
        kv[ln.rsplit(" ", 1)[0]] = ln.rsplit(" ", 1)[1]
    assert kv["commit"] == COMMIT and kv["n_scenes"] == "4" and kv["scene_list_sha256"] == s["scene_list_sha256"] and kv["meta_sha256"] == s["meta_sha256"] and kv["files_digest"] == s["files_digest"]
    assert kv["n_files"] == str(len(s["files"])) and kv["schema"] == K.SCHEMA
    for r in ROOTS_ALL:
        assert kv[f"list {r} T0"] == s["lists"][r]["T0"] and kv[f"list {r} T2"] == s["lists"][r]["T2"]
    c = s["s9_companion"]
    assert kv["s9seal_sha256"] == c["sha256"] == FS.sha256_file(out / K.COMPANION_DIR / K.COMPANION_NAME) and kv["s9seal_meta_sha256"] == c["meta_sha256"]
    assert kv["s9seal list main T0"] == c["lists"]["main"]["T0"] and kv["s9seal list main T2"] == c["lists"]["main"]["T2"]
    assert (out / f"{K.SEAL_NAME}.sha256").read_text().split()[0] == FS.sha256_file(out / K.SEAL_NAME)


def digests(W, **over):
    out, s = W.seal_ok(out=W.root / f"d{len(list(W.root.glob('d*')))}", **over)
    return s


def test_tree_digest_keys_and_counts(W):
    s = digests(W)
    t = s["trees"]
    want = {"stock_scans", "stock_gt", "t2_scans", "t2_gt", "rep2_scans", "rep2_gt", "rep3_scans", "rep3_gt", "s9_stock_scans", "s9_stock_gt"}
    want |= {f"{v}/{lab}" for v in K.VARIANTS for lab in ("stock", "T2", "rep2", "rep3")}
    assert set(t) == want
    assert t["stock_gt"]["n_files"] == 4 and t["t2_gt"]["n_files"] == 4 and t["s9_stock_gt"]["n_files"] == 2
    assert t["stock_scans"]["n_files"] == 4 * (4 * FS.N_STOCK + 3) and t["t2_scans"]["n_files"] == 4 * (4 * FS.N_T2 + 3) and t["rep2_scans"]["n_files"] == t["t2_scans"]["n_files"]
    assert t["v3b_nom/stock"]["n_files"] == 4 * (4 * FS.N_STOCK + 4) and t["v3b_high/rep3"]["n_files"] == 4 * (4 * FS.N_T2 + 4)
    assert t["s9_stock_scans"]["n_files"] == 2 * (4 * FS.N_STOCK + 3)


@pytest.mark.parametrize("path,keys", [("stock/s996001/rgb/000003.x", ["stock_scans", "v3b_nom/stock"]), ("stock/s996001/gt/points.npz", ["stock_gt"]), ("t2/s996002/depth/000030.x", ["t2_scans"]), ("rep2/s996000/rgb/000000.x", ["rep2_scans"]),
                                       ("rep3/s996003/gt/points.npz", ["rep3_gt"]), ("var/v3b_high/T2/s996000/conf/000001.x", ["v3b_high/T2"]), ("var/v3b_nom/rep2/s996002/gt/points.npz", ["v3b_nom/rep2"]),
                                       ("stock/s996501/rgb/000000.x", ["s9_stock_scans"])])
def test_changing_one_byte_changes_exactly_the_digests_that_cover_it(W, path, keys):
    base = digests(W)["trees"]
    W.put(W.root / path, "CHANGED")
    new = digests(W)["trees"]
    changed = sorted(k for k in base if base[k]["sha256"] != new[k]["sha256"])
    if path.startswith("stock/s996001/rgb"):
        # variant stock scans share nothing here (synthetic copies): only the iphone_v2 stock tree and the variant that links it would change in the real tree
        assert changed == ["stock_scans"]
    else:
        assert changed == sorted(keys)


def test_qa_digests_cover_the_records_of_every_capture(W):
    s0 = digests(W)
    W.put(W.p["qa"] / "s996001.json", json.dumps({"ok": True, "stock_ok": True, "t2_ok": True, "x": 1}))
    s1 = digests(W)
    assert s1["qa_digest"] != s0["qa_digest"] and s1["qa_rep_digest"] == s0["qa_rep_digest"] and s1["qa_s9_digest"] == s0["qa_s9_digest"]
    W.put(W.p["qarep"] / "rep3" / "s996000.json", json.dumps({"ok": True, "reasons": [], "x": 1}))
    s2 = digests(W)
    assert s2["qa_rep_digest"]["rep3"] != s1["qa_rep_digest"]["rep3"] and s2["qa_rep_digest"]["rep2"] == s1["qa_rep_digest"]["rep2"] and s2["qa_digest"] == s1["qa_digest"]
    W.put(W.p["qa"] / "s996501.json", json.dumps({"ok": False, "stock_ok": True, "t2_ok": False, "x": 1}))
    s3 = digests(W)
    assert s3["qa_s9_digest"] != s2["qa_s9_digest"] and s3["qa_digest"] == s2["qa_digest"]
    W.put(W.p["qa"] / "s996500.json", json.dumps({"ok": False, "stock_ok": True, "t2_ok": False, "reasons": [E2_REASON], "x": 1}))
    s4 = digests(W)
    assert s4["qa_s9_digest"] != s3["qa_s9_digest"]


def test_no_trees_skips_the_digests_and_the_spare_scenes_are_in_no_list(W):
    out, s = W.seal_ok(**{"--no-trees": None})
    assert s["trees"] == {}
    for r in s["lists"]:
        assert "s996999" not in (out / "lists" / r / "T0.txt").read_text()
    assert set(s["scene_ids"]) == set(IDS) and not set(S9) & set(s["scene_ids"])


def test_companion_seal_content(W):
    out, s = W.seal_ok()
    c = json.loads((out / K.COMPANION_DIR / K.COMPANION_NAME).read_text())
    assert c["files"] == s["files"] and c["files_digest"] == s["files_digest"] and c["parent"] == K.SEAL_NAME and c["parent_files_digest"] == s["files_digest"] and c["commit"] == COMMIT
    assert c["scene_ids"] == S9 and c["n_scenes"] == 2 and c["scene_list_sha256"] == K.ids_digest(S9) and list(c["lists"]) == ["main"] and all(k in c for k in K.CONFIRM1_KEYS)
    meta = json.loads((out / K.COMPANION_DIR / "META.json").read_text())
    assert sorted(meta["scenes"]) == S9 and c["meta_sha256"] == FS.sha256_file(out / K.COMPANION_DIR / "META.json")
    assert set(c["trees"]) == {"s9_stock_scans", "s9_stock_gt"} and c["qa_digest"] == s["qa_s9_digest"] and c["by_recipe"] == {"v1": 2} and c["by_family_status"] == {"fresh_only": 2}
    assert s["s9_companion"]["path"] == f"{K.COMPANION_DIR}/{K.COMPANION_NAME}" and s["s9_companion"]["lists"] == c["lists"]
    main_meta = json.loads((out / "META.json").read_text())
    assert sorted(main_meta["scenes"]) == sorted(IDS)                                       # META.json: the primary scenes only


def test_no_s9_and_no_summary_variants(W):
    out, s = W.seal_ok(**{"--no-s9": None, "--require-roots": "main,rep2"})
    assert "s9" not in s["lists"] and s["s9"] is None and s["s9_companion"] is None and not (out / K.COMPANION_DIR).exists()
    assert K.verify_seal(out / K.SEAL_NAME, W.p["code"], ["main"]) == []
    out2, s2 = W.seal_ok(out=W.root / "nosum", **{"--summary": False, "--no-s9": None, "--require-roots": "main"})
    meta = json.loads((out2 / "META.json").read_text())
    assert meta["scenes"]["s996000"] == {"variant": "iphone_v2"} and s2["summary_sha256"] is None and s2["by_recipe"] == {"None": 4}


# ------------------------------------------------------------------------------------------------------------------------------ lists / meta commands, entry, guards
def test_lists_command_writes_lists_and_check_but_no_seal(W):
    out = W.seal(cmd="lists")
    assert (out / "CHECK.json").is_file() and (out / "lists" / "main" / "T0.txt").is_file()
    assert not (out / K.SEAL_NAME).exists() and not (out / "META.json").exists()
    W.drop(W.p["stock"] / "s996000")
    with pytest.raises(SystemExit) as e:
        W.seal(out=W.root / "l2", cmd="lists")
    assert e.value.code == 2 and "stock:" in "".join(json.loads((W.root / "l2" / "CHECK.json").read_text())["problems"]["s996000"])


def test_meta_command(W, capsys):
    o = W.root / "m" / "META.json"
    K.main(["meta", "--ids", str(W.root / "ids.txt"), "--summary", str(W.root / "summary.json"), "--out", str(o)])
    meta = json.loads(o.read_text())
    assert sorted(meta["scenes"]) == sorted(IDS) and "s996000:2" in meta["items"] and meta["scenes"]["s996000"]["volume_source"] == "mesh_repaired_meshfix"
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["scenes"] == 4


def test_entry_text(W, capsys):
    out, s = W.seal_ok()
    capsys.readouterr()
    K.main(["entry", str(out / K.SEAL_NAME)])
    t = capsys.readouterr().out
    assert COMMIT in t and s["scene_list_sha256"] in t and "CONFIRM-2 SEALED" in t and s["files_digest"] in t and FS.sha256_file(out / K.SEAL_NAME) in t and "UNDERPOWERED" not in t


def git(repo, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo), *a], capture_output=True, text=True, check=True).stdout


def test_check_commit_path_guard_and_commit_compare(tmp_path):
    repo = tmp_path / "repo"
    (repo / "pipeline" / "eval").mkdir(parents=True)
    (repo / "scripts" / "bouchet").mkdir(parents=True)
    (repo / "docs").mkdir()
    (repo / "pipeline" / "eval" / "a.py").write_text("a = 1\n")
    (repo / "pipeline" / "eval" / "b.py").write_text("b = 1\n")
    (repo / "scripts" / "bouchet" / "frz_x.sh").write_text("x\n")
    (repo / "docs" / "D.md").write_text("d\n")
    (repo / K.REQUIRED_LIST).write_text("pipeline/eval/a.py\nscripts/bouchet/frz_x.sh\n")                      # `check-commit --commit` also reads the list of required paths (decision B4)
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "c1")
    seal = {"files": {k: FS.sha256_file(repo / k) for k in ("pipeline/eval/a.py", "pipeline/eval/b.py", "scripts/bouchet/frz_x.sh", "docs/D.md")} | {"data/absent.csv": None}}
    sp = tmp_path / "S.json"
    sp.write_text(json.dumps(seal))
    assert K.path_guard([sp], ["pipeline/eval/a.py"], repo) == ["pipeline/eval/a.py"]
    assert K.path_guard([sp], ["pipeline"], repo) == ["pipeline/eval/a.py", "pipeline/eval/b.py"]
    assert K.path_guard([sp], ["pipeline/eval/new.py", "docs/other.md"], repo) == []
    assert K.path_guard([sp], ["data/absent.csv"], repo) == ["data/absent.csv"]
    d = K.commit_diff(sp, repo, "HEAD")
    assert d["same"] == 4 and d["different"] == [] and d["not_in_commit"] == ["data/absent.csv"] and d["unsealed"] == []
    (repo / "pipeline" / "eval" / "a.py").write_text("a = 2\n")
    (repo / "pipeline" / "eval" / "c.py").write_text("c = 1\n")
    (repo / "scripts" / "bouchet" / "frz_y.sh").write_text("y\n")
    (repo / "scripts" / "bouchet" / "plain.sh").write_text("p\n")
    (repo / "docs" / "D.md").write_text("changed\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "c2")
    d = K.commit_diff(sp, repo, "HEAD")
    assert d["different"] == ["docs/D.md", "pipeline/eval/a.py"] and d["unsealed"] == ["pipeline/eval/c.py", "scripts/bouchet/frz_y.sh"] and d["same"] == 2
    assert K.commit_diff(sp, repo, "HEAD", allow=["docs/D.md"])["different"] == ["pipeline/eval/a.py"]
    assert K.commit_diff(sp, repo, "HEAD~1")["different"] == []
    assert K.run_check_commit(SimpleNamespace(seal=[sp], paths=["pipeline/eval/c.py"], commit=None, repo=repo, allow=[])) == 0
    assert K.run_check_commit(SimpleNamespace(seal=[sp], paths=["pipeline/eval/a.py"], commit=None, repo=repo, allow=[])) == 1
    assert K.run_check_commit(SimpleNamespace(seal=[sp], paths=[], commit="HEAD", repo=repo, allow=[])) == 1
    assert K.run_check_commit(SimpleNamespace(seal=[sp], paths=[], commit="HEAD~1", repo=repo, allow=[])) == 0
    with pytest.raises(SystemExit):
        K.run_check_commit(SimpleNamespace(seal=[sp], paths=[], commit=None, repo=repo, allow=[]))
    both = tmp_path / "S3.json"                                                                              # every file at HEAD sealed, one of them different: no unsealed file, exit 1 for the difference alone
    both.write_text(json.dumps({"files": {**seal["files"], "pipeline/eval/c.py": FS.sha256_file(repo / "pipeline/eval/c.py"), "scripts/bouchet/frz_y.sh": FS.sha256_file(repo / "scripts/bouchet/frz_y.sh")}}))
    assert K.commit_diff(both, repo, "HEAD")["unsealed"] == [] and K.commit_diff(both, repo, "HEAD")["different"] == ["docs/D.md", "pipeline/eval/a.py"]
    assert K.run_check_commit(SimpleNamespace(seal=[both], paths=[], commit="HEAD", repo=repo, allow=[])) == 1
    assert K.run_check_commit(SimpleNamespace(seal=[both], paths=[], commit="HEAD", repo=repo, allow=["docs/D.md", "pipeline/eval/a.py"])) == 0
    sp2 = tmp_path / "S2.json"
    sp2.write_text(json.dumps({"files": {"docs/other.md": "0" * 64}}))
    assert K.path_guard([sp, sp2], ["docs/other.md"], repo) == ["docs/other.md"] and K.sealed_paths([sp, sp2]) >= {"docs/other.md", "docs/D.md"}


def test_the_real_confirm1_seal_is_never_touched_by_the_kit_paths():
    """The 810 files of the CONFIRM-1 seal: none of the files of this kit is among them (new files only)."""
    seal = Path(__file__).resolve().parents[2] / "results" / "confirm" / "sealed" / "SEAL.json"
    if not seal.is_file():
        pytest.skip("no CONFIRM-1 seal in this checkout")
    hashed = json.loads(seal.read_text())["files"]
    for f in ("pipeline/eval/c2_seal.py", "pipeline/tests/test_c2_seal.py", "pipeline/tools/c2_seal_mutants.py", "scripts/c2_seal_check.py", "scripts/bouchet/frz_c2_seal.sh", "scripts/bouchet/frz_c2_confirm.sh",
              "scripts/bouchet/frz_c2_deploy.sh", "scripts/bouchet/frz_c2_seal.sbatch", "scripts/bouchet/frz_c2_sbatch_shim.sh", "scripts/bouchet/frz_c2_done.sh"):
        assert f not in hashed, f
    assert len(hashed) == 810


# ------------------------------------------------------------------------------------------------------------------------------ added after the first mutation run (each closes a survivor or a gap)
def test_rep_root_arguments_must_be_name_equals_path_and_unique(W):
    with pytest.raises(SystemExit) as e:
        K.kv_paths(["rep2"], "--rep-root")
    assert "expected NAME=PATH" in str(e.value)
    with pytest.raises(SystemExit) as e:
        K.kv_paths(["rep2=a", "rep2=b"], "--rep-root")
    assert "given twice" in str(e.value)
    assert K.kv_paths(["rep2=a=b", "rep3=c"], "x") == {"rep2": Path("a=b"), "rep3": Path("c")} and K.kv_paths(None, "x") == {}


def test_ids_are_sorted_and_the_digest_does_not_depend_on_order(W):
    W.put(W.root / "ids.txt", "\n".join(reversed(IDS)) + "\n")
    out, s = W.seal_ok()
    assert s["scene_ids"] == IDS and [Path(ln.split("\t")[1]).name for ln in (out / "lists/main/T0.txt").read_text().splitlines()] == IDS
    assert K.ids_digest(["b", "a"]) == K.ids_digest(["a", "b"]) != K.ids_digest(["a"])
    assert K.parse_range(None) is None and K.parse_range("5:9") == (5, 9)


def test_s9_scenes_are_only_the_scenes_flagged_not_all4(W):
    f = json.loads((W.root / "summary.json").read_text())
    f["scenes"]["s996900"] = {"recipe": "v1"}                                    # a scene without the flag (the validation summary has none) is no s9 scene
    f["scenes"]["s996901"] = {"recipe": "v1", "all4": True}
    assert K.s9_scenes(f, IDS) == S9
    assert K.s9_scenes({"scenes": {}}, IDS) == []


def test_check_json_records_the_counts_and_the_inputs(W):
    out, s = W.seal_ok()
    c = json.loads((out / "CHECK.json").read_text())
    assert c["n_scenes"] == 4 and c["min_n"] == 3 and c["underpowered"] is False and c["problems"] == {} and c["n_s9"] == 2 and c["sid_range"] == "996000:998000"
    assert c["roots"] == {"main": 4, "rep2": 4, "rep3": 4, "v3b_nom": 4, "v3b_high": 4, "s9": 2} and c["qa_dir"] == str(W.p["qa"]) and c["qa_rep_dir"] == str(W.p["qarep"])


def test_the_forbidden_substrings_apply_to_the_ids_file_and_the_code_dir(W):
    bad_ids = W.root / "ids_seal2.txt"
    shutil.copy(W.root / "ids.txt", bad_ids)
    with pytest.raises(SystemExit) as e:
        W.seal(**{"--ids": bad_ids, "--forbid-paths": "seal2"})
    assert "forbidden" in str(e.value.code)
    bad_code = W.root / "code_confirm2"
    shutil.copytree(W.p["code"], bad_code, copy_function=os.link)
    with pytest.raises(SystemExit) as e:
        W.seal(**{"--code": bad_code, "--forbid-paths": "confirm2"})
    assert "forbidden" in str(e.value.code)
    for key, sub in (("--qa-dir", "qa"), ("--t2-root", "t2"), ("--var-root", "var"), ("--qa-rep-dir", "qarep")):
        bad = W.root / f"x_seal2_{sub}"
        shutil.copytree(W.p[sub], bad, copy_function=os.link)
        with pytest.raises(SystemExit) as e:
            W.seal(**{key: bad, "--forbid-paths": "seal2"})
        assert "forbidden" in str(e.value.code), key


def test_sealed_at_is_a_timestamp_with_the_clock_note(W):
    import re
    out, s = W.seal_ok()
    assert re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d{4} \(cluster clock; EST = CST \+ 1 h\)$", s["sealed_at"])
    c = json.loads((out / K.COMPANION_DIR / K.COMPANION_NAME).read_text())
    assert c["sealed_at"] == s["sealed_at"] and c["sset"] == s["sset"] == "confirm" and c["command"] == s["command"] and c["summary_sha256"] == s["summary_sha256"] and c["underpowered"] is True        # 2 s9 scenes < min_n 3


def test_the_seal_file_is_written_last_and_a_crash_leaves_no_seal(W, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("digest crashed")
    monkeypatch.setattr(K, "digest_trees", boom)
    out = W.root / "sealed"
    with pytest.raises(RuntimeError):
        W.seal(out)
    assert not (out / K.SEAL_NAME).exists() and not (out / f"{K.SEAL_NAME}.sha256").exists() and not (out / K.FLAT_NAME).exists() and not (out / K.COMPANION_DIR / K.COMPANION_NAME).exists()
    monkeypatch.undo()
    out2, s = W.seal_ok(out=out)                                              # a failed attempt leaves nothing that blocks the next one
    assert s["n_scenes"] == 4


def test_the_run_verify_cli_reports_a_mismatch_with_exit_1_and_a_malformed_list_is_a_mismatch_not_a_crash(W, capsys):
    out, s = W.seal_ok()
    capsys.readouterr()
    W.put(out / "lists" / "rep3" / "T0.txt", "# no tab here\n")
    with pytest.raises(SystemExit) as e:
        K.main(["verify", str(out / K.SEAL_NAME), "--code", str(W.p["code"])])
    txt = capsys.readouterr().out
    assert e.value.code == 1 and "SEAL2 MISMATCH" in txt and "mismatches" in txt and "seal2 verified" not in txt
    W.put(out / "lists" / "rep3" / "T0.txt", "")
    assert K.lists_scenes(out / "lists", "rep3", "T0") == [] and K.lists_scenes(out / "lists", "nonesuch", "T0") == []
    assert K.lists_scenes(out / "lists", "main", "T0") == IDS
    W.put(out / "lists" / "rep3" / "T0.txt", "\n\nconfirm\t/x/y/s1\nbad line\n")
    assert K.lists_scenes(out / "lists", "rep3", "T0") == ["s1", "<malformed line: bad line>"]


def test_a_seal_that_is_not_json_or_lacks_keys_is_reported(W):
    out, s = W.seal_ok()
    bad = out.parent / "bad.json"
    bad.write_text("{ nope")
    assert "is not valid JSON" in K.verify_seal(bad, W.p["code"])[0]
    d = json.loads((out / K.SEAL_NAME).read_text())
    d.pop("files_digest")
    d.pop("trees")
    bad.write_text(json.dumps(d))
    assert K.verify_seal(bad, W.p["code"]) == ["missing key trees", "missing key files_digest"]


def test_main_scenes_must_equal_the_scene_ids_and_the_digest_of_scene_ids_must_match(W):
    out, code = sealed(W)
    q = out.parent / "tamp"
    shutil.copytree(out, q)
    d = json.loads((q / K.SEAL_NAME).read_text())
    d["scene_ids"] = d["scene_ids"][:-1]
    d["scene_list_sha256"] = K.ids_digest(d["scene_ids"])
    (q / K.SEAL_NAME).write_text(json.dumps(d))
    p = K.verify_seal(q / K.SEAL_NAME, code)
    assert "root main: the scenes are not scene_ids" in p and any("lists/main/T0.txt do not hash" in x for x in p)
    d["scene_list_sha256"] = "0" * 64
    (q / K.SEAL_NAME).write_text(json.dumps(d))
    assert any("scene_ids do not hash to scene_list_sha256" in x for x in K.verify_seal(q / K.SEAL_NAME, code))


def test_t0_and_t2_lists_of_a_root_must_hold_the_same_scenes(W):
    out, s = W.seal_ok()
    f = out / "lists" / "rep2" / "T2.txt"
    lines = f.read_text().splitlines()
    f.unlink()
    f.write_text("\n".join(lines[:-1]) + "\n")
    assert "root rep2: T0 and T2 hold different scenes" in K.seal_scene_problems(s, out / "lists")


def test_a_companion_alone_in_the_seal_dir_blocks_a_new_seal(W):
    c = W.root / "sealed" / K.COMPANION_DIR
    c.mkdir(parents=True)
    (c / K.COMPANION_NAME).write_text("{}")
    with pytest.raises(SystemExit) as e:
        W.seal()
    assert "already exists" in str(e.value.code)


def test_the_verify_command_fails_when_only_frozen_seal_verify_fails(W, monkeypatch, capsys):
    """frozen_seal.verify fails on SEAL2.json ALONE.  (A patch that fails every call would also fail the verification of the s9 companion inside verify_seal, which calls frozen_seal.verify too, and the kit would
    find a problem by itself: the exit code of frozen_seal.verify would never be the only witness.  That was the survivor `verify_exit_code_ignores_frozen_seal` of the first mutation run.)"""
    out, s = W.seal_ok()
    capsys.readouterr()
    real = K.FS.verify
    monkeypatch.setattr(K.FS, "verify", lambda a: 1 if Path(a.seal).name == K.SEAL_NAME else real(a))
    ns = SimpleNamespace(seal=out / K.SEAL_NAME, code=W.p["code"], lists_dir=None, meta=None, require_roots="")
    assert K.verify_seal(out / K.SEAL_NAME, W.p["code"]) == []                                                # the kit's own checks (companion included) find nothing
    assert K.run_verify(ns) == 1
    txt = capsys.readouterr().out
    assert "frozen_seal.verify rc 1" in txt and "seal2 verified" not in txt and "SEAL2 MISMATCH" not in txt
    monkeypatch.undo()
    assert K.run_verify(ns) == 0 and "seal2 verified" in capsys.readouterr().out


def test_the_verify_command_exits_1_when_only_the_kit_finds_a_problem(W, capsys):
    out, s = W.seal_ok()
    capsys.readouterr()
    W.put(out / K.FLAT_NAME, (out / K.FLAT_NAME).read_text().replace("commit ", "commit x", 1))           # frozen_seal.verify does not read the flat file
    assert FS.verify(SimpleNamespace(seal=out / K.SEAL_NAME, code=W.p["code"], lists_dir=out / "lists", meta=out / "META.json")) == 0
    with pytest.raises(SystemExit) as e:
        K.main(["verify", str(out / K.SEAL_NAME), "--code", str(W.p["code"])])
    assert e.value.code == 1 and "SEAL2 MISMATCH" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------------------------------------ decision B4: the list of required paths (data, committed with the code)
def required_repo(tmp_path: Path, list_text: str | None, name: str = "repo", files=("pipeline/eval/a.py", "scripts/bouchet/frz_x.sh", "docs/D.md")) -> Path:
    repo = tmp_path / name
    for f in files:
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        (repo / f).write_text(f"{f}\n")
    if list_text is not None:
        (repo / K.REQUIRED_LIST).write_text(list_text)
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "c")
    return repo


def cc(repo, seals=(), commit="HEAD", extra=(), paths=()) -> int:
    return K.run_check_commit(SimpleNamespace(seal=list(seals), paths=list(paths), commit=commit, repo=repo, allow=[], extra=list(extra)))


def seal2_json(tmp_path: Path, repo: Path, name: str, drop=(), none=(), keys=("pipeline/eval/a.py", "scripts/bouchet/frz_x.sh", "docs/D.md", K.REQUIRED_LIST)) -> Path:
    files = {k: FS.sha256_file(repo / k) for k in keys if k not in drop}
    files.update({k: None for k in none})
    p = tmp_path / name
    p.write_text(json.dumps({"schema": K.SCHEMA, "files": files}))
    return p


def required_refusal(W, capsys, want: str, out_name: str = "sealed", **over) -> dict:
    capsys.readouterr()
    with pytest.raises(SystemExit) as e:
        W.seal(W.root / out_name, **over)
    cap = capsys.readouterr()
    assert e.value.code == K.EXIT_REQUIRED == 4
    j = json.loads(cap.out.strip().splitlines()[-1])
    assert j["sealed"] is False and j["refused"] == "required paths" and any(want in p for p in j["problems"]), j
    assert all(f"REFUSED (required paths): {p}" in cap.err for p in j["problems"])
    assert not (W.root / out_name).exists(), "a refused seal writes nothing"
    return j


def test_the_required_list_is_parsed_exactly():
    assert K.parse_required("# c\n\n  a/b.py  \n   # indented comment\nc.sh\n") == ["a/b.py", "c.sh"]
    assert K.parse_required("") == [] and K.parse_required("# only\n\n") == []
    for bad in ("/abs/x.py", "../x.py", "a/../b.py", "./a.py", "a//b.py", "a/b/", "a\\b.py", "a\tb.py", "a/./b.py"):
        with pytest.raises(ValueError):
            K.parse_required("ok.py\n" + bad + "\n")
    with pytest.raises(ValueError) as e:
        K.parse_required("a.py\nb.py\na.py\n")
    assert "line 3" in str(e.value) and "listed twice" in str(e.value)
    with pytest.raises(ValueError) as e:
        K.parse_required("# c\n\n../x\n")
    assert "line 3" in str(e.value)


def test_the_list_of_required_paths_is_hashed_like_any_other_file(W):
    out, s = W.seal_ok()
    f = W.p["code"] / K.REQUIRED_LIST
    assert s["files"][K.REQUIRED_LIST] == FS.sha256_file(f) and s["extras"].count(K.REQUIRED_LIST) == 1
    assert {"pipeline/eval/m.py", "scripts/bouchet/frz_c2_confirm.sh", "docs/CONFIRM2_PREREG.md"} <= set(s["files"])
    assert K.verify_seal(out / K.SEAL_NAME, W.p["code"]) == []
    out2 = W.seal(W.root / "sealed2", **{"--extra": ["docs/CONFIRM2_PREREG.md", K.REQUIRED_LIST]})              # named by hand: still hashed once
    assert json.loads((out2 / K.SEAL_NAME).read_text())["extras"].count(K.REQUIRED_LIST) == 1
    W.put(f, f.read_text() + "pipeline/eval/another.py\n")                                                      # a list changed after the seal is a changed file
    assert any(K.REQUIRED_LIST in p for p in K.verify_seal(out / K.SEAL_NAME, W.p["code"]))


def test_the_seal_refuses_a_commit_without_the_list_or_with_an_empty_or_unusable_one(W, capsys):
    lst = W.p["code"] / K.REQUIRED_LIST
    saved = lst.read_text()
    W.drop(lst)
    required_refusal(W, capsys, f"the list of required paths {K.REQUIRED_LIST} is missing in the commit")
    W.put(lst, "# nothing but comments\n\n")
    required_refusal(W, capsys, "is empty")
    W.put(lst, "pipeline/eval/m.py\n../etc/passwd\n")
    required_refusal(W, capsys, "is unusable")
    W.put(lst, "pipeline/eval/m.py\npipeline/eval/m.py\n")
    required_refusal(W, capsys, "listed twice")
    W.put(lst, saved)
    out, s = W.seal_ok()                                                                                         # the refusals left nothing behind: the same output directory takes the seal once the list is right
    assert (out / K.SEAL_NAME).is_file()


def test_the_seal_refuses_a_required_path_that_is_missing_or_not_hashed(W, capsys):
    lst = W.p["code"] / K.REQUIRED_LIST
    W.put(lst, REQUIRED_TEXT + "pipeline/eval/gone.py\npipeline/tests/test_gone.py\n")
    j = required_refusal(W, capsys, "2 required path(s) are missing in the commit: pipeline/eval/gone.py, pipeline/tests/test_gone.py")
    assert len(j["problems"]) == 1
    W.put(lst, REQUIRED_TEXT)
    W.drop(W.p["code"] / "docs" / "CONFIRM2_PREREG.md")                                                         # --extra names it too: exit 4 (not the 1 of "the extra path does not exist")
    required_refusal(W, capsys, "1 required path(s) are missing in the commit: docs/CONFIRM2_PREREG.md")
    W.put(W.p["code"] / "docs" / "CONFIRM2_PREREG.md", "prereg\n")
    required_refusal(W, capsys, "not among the files the seal hashes (a file outside pipeline/ and scripts/bouchet/frz_* needs --extra): docs/CONFIRM2_PREREG.md", **{"--extra": False})
    W.put(lst, REQUIRED_TEXT + "scripts/bouchet/other.sh\n")                                                     # exists, is not a frz_ script: not hashed
    j = required_refusal(W, capsys, "1 required path(s) are not among the files the seal hashes (a file outside pipeline/ and scripts/bouchet/frz_* needs --extra): scripts/bouchet/other.sh")
    assert "docs/CONFIRM2_PREREG.md" not in j["problems"][0]                                                    # (it is hashed through --extra)
    W.put(lst, "".join(f"pipeline/eval/gone{i}.py\n" for i in range(12)))
    j = required_refusal(W, capsys, "12 required path(s) are missing in the commit")
    assert "gone9.py" in j["problems"][0] and "gone10.py" not in j["problems"][0] and j["problems"][0].endswith(" ...")


def test_the_required_paths_are_checked_before_any_other_refusal_and_before_anything_is_written(W, capsys):
    W.drop(W.p["code"] / K.REQUIRED_LIST)
    required_refusal(W, capsys, "is missing in the commit", **{"--min-n": "100"})                                # underpowered would be exit 2 after CHECK.json was written
    W.put(W.p["code"] / K.REQUIRED_LIST, REQUIRED_TEXT)
    code, probs = refused(W, **{"--min-n": "100"})
    assert code == 2


def test_check_commit_reads_the_list_from_the_commit_and_refuses_with_exit_4(tmp_path, capsys):
    good = "# c\npipeline/eval/a.py\nscripts/bouchet/frz_x.sh\ndocs/D.md\n"
    repo = required_repo(tmp_path, good)
    capsys.readouterr()
    assert cc(repo, extra=["docs/D.md"]) == 0 and f"every path of {K.REQUIRED_LIST} exists at HEAD and is hashed by the seal" in capsys.readouterr().out
    assert cc(repo) == 4                                                                                         # docs/D.md is hashed only through --extra
    out = capsys.readouterr().out
    assert "REQUIRED PATHS: 1 required path(s) are not among the files the seal hashes" in out and out.rstrip().endswith("docs/D.md")
    for name, text, want in (("nolist", None, "is missing in the commit"), ("empty", "# x\n", "is empty"), ("bad", "a.py\n../b.py\n", "is unusable")):
        assert cc(required_repo(tmp_path, text, name=name)) == 4 and f"REQUIRED PATHS: the list of required paths {K.REQUIRED_LIST} {want}" in capsys.readouterr().out, name
    r = required_repo(tmp_path, good + "pipeline/eval/zzz.py\n", name="untracked")
    (r / "pipeline" / "eval" / "zzz.py").write_text("in the work tree, not in the commit\n")
    assert cc(r, extra=["docs/D.md"]) == 4
    out = capsys.readouterr().out
    assert "REQUIRED PATHS: 1 required path(s) are missing in the commit: pipeline/eval/zzz.py" in out and "not among the files" not in out                  # a missing path is reported once
    (repo / K.REQUIRED_LIST).write_text("../garbage\n")                                                          # the list of the WORK TREE is not the list of the commit
    assert cc(repo, extra=["docs/D.md"]) == 0
    (repo / K.REQUIRED_LIST).unlink()
    assert cc(repo, extra=["docs/D.md"]) == 0
    capsys.readouterr()
    assert cc(repo, extra=["docs/D.md"], commit="nonesuch") == 4 and "is missing in the commit" in capsys.readouterr().out


def test_check_commit_asks_a_confirm2_seal_what_it_hashes_and_leaves_a_confirm1_seal_alone(tmp_path, capsys):
    repo = required_repo(tmp_path, "pipeline/eval/a.py\nscripts/bouchet/frz_x.sh\ndocs/D.md\n")
    c1 = tmp_path / "c1.json"
    c1.write_text(json.dumps({"files": {k: FS.sha256_file(repo / k) for k in ("pipeline/eval/a.py", "scripts/bouchet/frz_x.sh")}}))   # no schema: a CONFIRM-1 style seal, it does not hash docs/D.md and is not asked
    s2 = seal2_json(tmp_path, repo, "s2.json")
    capsys.readouterr()
    assert cc(repo, seals=[s2]) == 0                                                                             # the seal says it hashes docs/D.md: no --extra needed
    assert cc(repo, seals=[c1, s2]) == 0
    assert cc(repo, seals=[c1]) == 4 and cc(repo, seals=[c1], extra=["docs/D.md"]) == 0                          # without a CONFIRM-2 seal: the rules of `seal` plus --extra
    capsys.readouterr()
    for drop, none, want in (("docs/D.md", (), "docs/D.md"), ("pipeline/eval/a.py", (), "pipeline/eval/a.py"), ("scripts/bouchet/frz_x.sh", (), "scripts/bouchet/frz_x.sh"), (K.REQUIRED_LIST, (), K.REQUIRED_LIST)):
        bad = seal2_json(tmp_path, repo, "bad.json", drop=(drop,))                                               # the seal does not hash it, though the rules would for most of them
        assert cc(repo, seals=[bad], extra=["docs/D.md"]) == 4, drop
        out = capsys.readouterr().out
        assert "are not among the files the seal hashes" in out and out.rstrip().endswith(want), (drop, out)
    bad = seal2_json(tmp_path, repo, "bad.json", drop=("docs/D.md",), none=("docs/D.md",))                       # a recorded-absent file (null hash) is not hashed either
    assert cc(repo, seals=[bad]) == 4
    companion = seal2_json(tmp_path, repo, "comp.json", drop=("docs/D.md",))
    assert cc(repo, seals=[s2, companion]) == 4                                                                  # every CONFIRM-2 seal given (the primary and the companion) must hash it


def test_check_commit_exit_4_wins_over_the_other_findings_and_the_cli_wires_extra(tmp_path, capsys):
    repo = required_repo(tmp_path, "pipeline/eval/a.py\nscripts/bouchet/frz_x.sh\ndocs/D.md\n")
    other = required_repo(tmp_path, None, name="nolist")
    sp = tmp_path / "S.json"
    sp.write_text(json.dumps({"files": {"pipeline/eval/a.py": "0" * 64}}))                                       # the sealed a.py differs from the commit's
    assert cc(repo, seals=[sp], extra=["docs/D.md"]) == 1                                                        # a difference alone: 1
    assert cc(other, seals=[sp]) == 4                                                                            # with a required problem as well: 4
    assert cc(other, seals=[sp], paths=["pipeline/eval/a.py"]) == 4                                              # also over the path guard's 1
    assert cc(repo, seals=[sp], paths=["pipeline/eval/a.py"], commit=None) == 1                                  # no --commit: the list is not read at all
    assert cc(other, seals=[sp], paths=["pipeline/eval/zz.py"], commit=None) == 0
    capsys.readouterr()
    with pytest.raises(SystemExit) as e:
        K.main(["check-commit", "--seal", str(sp), "--commit", "HEAD", "--repo", str(other)])
    assert e.value.code == K.EXIT_REQUIRED
    good_seal = tmp_path / "S2.json"
    good_seal.write_text(json.dumps({"files": {k: FS.sha256_file(repo / k) for k in ("pipeline/eval/a.py", "scripts/bouchet/frz_x.sh")}}))
    with pytest.raises(SystemExit) as e:
        K.main(["check-commit", "--seal", str(good_seal), "--commit", "HEAD", "--repo", str(repo)])
    assert e.value.code == 4                                                                                     # docs/D.md is not predicted to be hashed
    with pytest.raises(SystemExit) as e:
        K.main(["check-commit", "--seal", str(good_seal), "--commit", "HEAD", "--repo", str(repo), "--extra", "docs/D.md"])
    assert e.value.code == 0


def test_would_hash_agrees_with_what_the_seal_hashes(tmp_path):
    """`check-commit` predicts the hashed files of a commit that has no seal yet by the rules of `seal`; here the prediction is held against the real functions on a tree that has every kind of file."""
    root = tmp_path / "t"
    names = ["pipeline/eval/x.py", "pipeline/eval/y.txt", "pipeline/eval/__pycache__/z.pyc", "pipeline/eval/__pycache__/z.py", "pipeline/sub/w.json", "pipeline/foodscan/f.py", "pipeline/tests/t.sh", "pipeline/notes.md",
             "scripts/bouchet/frz_a.sh", "scripts/bouchet/frz_b.txt", "scripts/bouchet/plain.sh", "scripts/bouchet/sub/frz_c.sh", "scripts/other.py", "docs/FROZEN_CONFIG.md", "docs/CONFIRM_PREREG.md", "docs/other.md",
             "results/heat/names/frozen.json", "results/lists/a.txt", "results/lists/__pycache__/q.pyc", "results/lists2/b.txt", "results/lists.txt", "data/nutrition_local.csv", "data/x.bin", "README.md", K.REQUIRED_LIST]
    for n in names:
        (root / n).parent.mkdir(parents=True, exist_ok=True)
        (root / n).write_text(n + "\n")
    extras = ["docs/other.md", "results/lists"]
    want = {k for k, v in {**C.defining_files(root), **K.hash_extras(root, [*extras, K.REQUIRED_LIST])}.items() if v}
    assert K.would_hash(names, extras) == want
    assert {"pipeline/eval/x.py", "scripts/bouchet/sub/frz_c.sh", "data/nutrition_local.csv", "results/lists/a.txt", K.REQUIRED_LIST} <= want                  # the cases the comparison is about are in it
    assert not ({"pipeline/eval/y.txt", "scripts/bouchet/plain.sh", "results/lists2/b.txt", "results/lists.txt", "data/x.bin", "pipeline/eval/__pycache__/z.py", "results/lists/__pycache__/q.pyc"} & want)
    assert K.would_hash(names) == {k for k, v in {**C.defining_files(root), **K.hash_extras(root, [K.REQUIRED_LIST])}.items() if v}


def test_the_committed_list_of_the_second_test_is_usable_and_consistent_with_the_real_seal_arguments():
    f = Path(__file__).resolve().parents[2] / K.REQUIRED_LIST
    listed = K.parse_required(f.read_text())
    must = ("pipeline/eval/c2_seal.py", "pipeline/tests/test_c2_seal.py", "pipeline/tests/test_frz_c2_confirm.py", "scripts/bouchet/frz_c2_confirm.sh", "scripts/bouchet/frz_c2_seal.sh", "scripts/bouchet/frz_c2_deploy.sh",
            "pipeline/eval/c2_threevol.py", "scripts/bouchet/frz_c2_tv_submit.sh", "scripts/bouchet/frz_c2_tv.sbatch", "scripts/bouchet/frz_c2_tv_fetch.sh", "pipeline/eval/c2_arms.py", "pipeline/tests/test_c2_arms.py",
            "scripts/bouchet/frz_c2_arms.sbatch", "docs/CONFIRM2_PREREG.md", "pipeline/tools/c2_recompute.py", "pipeline/tools/c2_results_doc.py", "pipeline/eval/c2_s18.py", "pipeline/eval/c2_s18_adapt.py", "results/frozen2/hold_families.txt", "scripts/bouchet/frz_c2_once.sh", "scripts/bouchet/frz_c2_arms_release.sh", *DOCS_CITED)
    assert set(must) <= set(listed) and len(listed) == len(set(listed))
    preset = [x for x in re.findall(r'--extra ([^\s"]+)', (Path(__file__).resolve().parents[2] / "scripts" / "bouchet" / "frz_c2_seal.sh").read_text().split("\n  rehearsal)")[0]) if not x.startswith("$")]      # the extras of the REAL preset
    assert preset[:2] == ["docs/CONFIRM2_PREREG.md", "results/confirm2cap/lists"] and set(DOCS_CITED) <= set(preset)
    assert set(listed) <= K.would_hash(listed, preset), sorted(set(listed) - K.would_hash(listed, preset))            # every listed path is hashed by the seal that the real preset makes
    assert all(Path(p).suffix in (".py", ".sh", ".sbatch", ".md", ".json", ".txt") for p in listed)


# ------------------------------------------------------------------------------------------------------------------------------ version 3: no root e2only, only registered lists, the first seal's documents
def test_a_list_file_outside_the_registered_roots_is_refused_by_verify(W):
    out, code = sealed(W)
    for cap in ("T0", "T2"):
        W.put(out / "lists" / "e2only" / f"{cap}.txt", f"confirm\t{W.p['stock'] / 's996000'}\n")
    probs = vprobs(out, code)
    assert any("list file e2only/T0.txt belongs to no root of the seal" in p for p in probs) and any("list file e2only/T2.txt belongs to no root of the seal" in p for p in probs)


def test_a_list_naming_a_scene_outside_the_registered_lists_is_refused_by_verify(W):
    out, code = sealed(W)
    for cap in ("T0", "T2"):
        f = out / "lists" / "rep2" / f"{cap}.txt"
        W.put(f, f.read_text() + f"confirm\t{W.p['stock'] / 's996777'}\n")
    assert any("list file rep2/T0.txt names scenes outside the registered lists: ['s996777']" in p for p in vprobs(out, code))


def test_a_seal_that_lists_the_root_e2only_is_refused_by_verify(W):
    out, code = sealed(W)
    s = json.loads((out / K.SEAL_NAME).read_text())
    s["lists"]["e2only"] = dict(s["lists"]["rep2"])
    W.put(out / K.SEAL_NAME, json.dumps(s))
    assert any("root e2only is not a registered root" in p for p in K.verify_seal(out / K.SEAL_NAME, W.p["code"], []))


def put_first_seal(W, doc_text: str, first_text: str | None = None):
    code = W.p["code"]
    W.put(code / DOC, doc_text)
    first = {k: FS.sha256_file(code / k) for k in K.FIRST_SEAL_DOCS if (code / k).is_file()}
    first[DOC] = hashlib.sha256((first_text or doc_text).encode()).hexdigest()
    W.put(code / FIRST, json.dumps({"files": first}))


def test_the_second_seal_holds_exactly_the_first_seals_version_of_the_documents_the_deploy_takes_from_the_first_commit(W):
    put_first_seal(W, "as the first seal has it\n")
    out, s = W.seal_ok(out=W.root / "fs_ok", **{"--extra": ["docs/CONFIRM2_PREREG.md", DOC]})
    assert s["files"][DOC] == hashlib.sha256(b"as the first seal has it\n").hexdigest() and K.verify_seal(out / K.SEAL_NAME, W.p["code"], ["main"]) == []
    W.put(W.p["code"] / DOC, "a later version\n")                                                           # the deploy did not take it from the first commit
    with pytest.raises(SystemExit) as ei:
        W.seal(out=W.root / "fs_bad", **{"--extra": ["docs/CONFIRM2_PREREG.md", DOC]})
    assert "REFUSED (first-seal documents)" in str(ei.value) and DOC in str(ei.value) and not (W.root / "fs_bad" / K.SEAL_NAME).exists()
    put_first_seal(W, "as the first seal has it\n")
    (W.p["code"] / FIRST).unlink()                                                                           # no first seal in the code dir: nothing to compare with
    with pytest.raises(SystemExit) as ei:
        W.seal(out=W.root / "fs_none", **{"--extra": ["docs/CONFIRM2_PREREG.md", DOC]})
    assert "cannot be read" in str(ei.value)


def test_verify_compares_the_first_seals_documents_with_the_first_seal(W):
    put_first_seal(W, "as the first seal has it\n")
    out, s = W.seal_ok(out=W.root / "fs_v", **{"--extra": ["docs/CONFIRM2_PREREG.md", DOC]})
    put_first_seal(W, "as the first seal has it\n", first_text="another version\n")                         # the first seal says something else (the code dir copy itself is unchanged)
    assert any("first seal has" in p for p in K.verify_seal(out / K.SEAL_NAME, W.p["code"], []))


def git_repo(tmp_path: Path, files: dict[str, str]) -> tuple[Path, str]:
    r = tmp_path / "repo"
    r.mkdir()
    for k, v in files.items():
        (r / k).parent.mkdir(parents=True, exist_ok=True)
        (r / k).write_text(v)
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "x"]):
        subprocess.run(["git", "-C", str(r), *cmd], check=True, env=env, capture_output=True)
    return r, subprocess.run(["git", "-C", str(r), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def test_check_commit_keeps_the_first_seals_documents_apart_but_only_for_a_second_seal(tmp_path):
    repo, rev = git_repo(tmp_path, {DOC: "a later version\n", "docs/x.md": "x\n", FIRST: json.dumps({"files": {DOC: sha("first version\n")}})})
    s2 = tmp_path / "SEAL2.json"
    s2.write_text(json.dumps({"schema": K.SCHEMA, "files": {DOC: sha("first version\n"), "docs/x.md": sha("x\n")}}))
    d = K.commit_diff(s2, repo, rev)
    assert d["first_seal_docs"] == [DOC] and d["different"] == [] and d["same"] == 1
    s2.write_text(json.dumps({"schema": K.SCHEMA, "files": {DOC: sha("a third version\n"), "docs/x.md": sha("x\n")}}))
    assert K.commit_diff(s2, repo, rev)["different"] == [DOC]                                                 # not the first seal's version: a difference
    s1 = tmp_path / "SEAL.json"
    s1.write_text(json.dumps({"files": {DOC: sha("first version\n"), "docs/x.md": sha("x\n")}}))
    d1 = K.commit_diff(s1, repo, rev)
    assert d1["different"] == [DOC] and d1["first_seal_docs"] == []                                           # the first seal itself gets no such allowance


def test_the_deploy_ships_the_cited_documents_but_takes_the_first_seals_two_from_the_first_commit():
    text = (Path(__file__).resolve().parents[2] / "scripts" / "bouchet" / "frz_c2_deploy.sh").read_text()
    paths = re.search(r'DEPLOY_PATHS=\$\{DEPLOY_PATHS:-"([^"]+)"\}', text).group(1).split()
    assert set(DOCS_CITED) - {DOC} <= set(paths) and DOC not in paths and "docs/FROZEN_CONFIG.md" not in paths
    assert "git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md" in text                         # the overlay of the first seal's two documents


# ------------------------------------------------------------------------------------------------------------------------------ version 3: the environment record (weights, packages, Python)
def stub_weights(tmp_path: Path, n: int = 2) -> dict[str, str]:
    d = tmp_path / "weights"
    d.mkdir(exist_ok=True)
    out = {}
    for i in range(n):
        (d / f"w{i}.bin").write_bytes(bytes([i + 1]) * (9 << 20 | 5))                                   # a little over one 8 MiB block: the chunked read is exercised
        out[str(d / f"w{i}.bin")] = hashlib.sha256((d / f"w{i}.bin").read_bytes()).hexdigest()
    return out


def test_the_first_seals_weight_record_is_read_and_a_malformed_line_is_refused():
    text = "# 2026-12-03T21:49:19-05:00\n" + "a" * 64 + "  /p/one.pt\n\n" + "b" * 64 + "  /p/two.safetensors\n"
    assert K.read_weight_record(text) == {"/p/one.pt": "a" * 64, "/p/two.safetensors": "b" * 64}
    for bad in ("zz  /p/x\n", "a" * 64 + " /p/x\n", "a" * 64 + "  \n"):
        with pytest.raises(ValueError):
            K.read_weight_record(bad)


def test_weights_are_hashed_in_blocks_in_parallel_and_a_missing_file_is_none(tmp_path):
    want = stub_weights(tmp_path, 3)
    got = K.hash_weights([*want, str(tmp_path / "weights" / "absent.bin")], workers=3)
    assert {p: h for p, h in got.items() if h} == want and got[str(tmp_path / "weights" / "absent.bin")] is None


def test_an_environment_record_is_checked_for_shape(tmp_path):
    w = stub_weights(tmp_path)
    rec = K.make_env_record(w, "b==2\na==1\n\na==1\n", "3.12.1")
    assert rec["pip_freeze"] == ["a==1", "b==2"] and K.env_record_problems(rec) == []
    assert any("hash" in p for p in K.env_record_problems({**rec, "pip_freeze_sha256": "0" * 64}))
    assert any("no weight file" in p for p in K.env_record_problems({**rec, "weights": {}}))
    assert any("was not found" in p for p in K.env_record_problems({**rec, "weights": {**w, "/x/y": None}}))
    assert any("no package list" in p for p in K.env_record_problems({**rec, "pip_freeze": []})) and any("Python" in p for p in K.env_record_problems({**rec, "python": ""})) and any("schema" in p for p in K.env_record_problems({**rec, "schema": "x"}))


def test_every_kind_of_difference_between_the_sealed_record_and_what_is_found_is_named(tmp_path):
    w = stub_weights(tmp_path)
    sealed = K.make_env_record(w, "a==1\nb==2\n", "3.12.1")
    assert K.env_differences(sealed, K.make_env_record(w, "a==1\nb==2\n", "3.12.1")) == []
    p0, p1 = sorted(w)
    found = K.make_env_record({p0: "f" * 64, p1: None, "/new/w.bin": "e" * 64}, "a==1\nc==3\n", "3.12.2")
    d = K.env_differences(sealed, found)
    assert any(x.startswith("python:") for x in d) and f"package missing now: b==2" in d and "package new now: c==3" in d
    assert f"weight file changed: {p0}" in d and f"weight file missing now: {p1}" in d and "weight file new now: /new/w.bin" in d


def env_world(W, tmp_path, freeze="a==1\nb==2\n"):
    w = stub_weights(tmp_path)
    rec = tmp_path / "rec.json"
    rec.write_text(json.dumps(K.make_env_record(w, freeze, K.sys.version.replace("\n", " "))))
    (tmp_path / "freeze.txt").write_text(freeze)
    return w, rec


def test_the_env_record_command_records_and_compares_with_the_first_seals_record(W, tmp_path, capsys):
    w = stub_weights(tmp_path)
    code = tmp_path / "code"
    W.put(code / K.WEIGHTS_RECORD, "# date\n" + "".join(f"{h}  {p}\n" for p, h in w.items()))
    (tmp_path / "freeze.txt").write_text("a==1\n")
    with pytest.raises(SystemExit) as e:
        K.main(["env-record", "--code", str(code), "--out", str(tmp_path / "rec.json"), "--freeze-cmd", f"cat {tmp_path / 'freeze.txt'}"])
    rec = json.loads((tmp_path / "rec.json").read_text())
    line = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert e.value.code == 0 and rec["weights"] == w and rec["pip_freeze"] == ["a==1"] and line["differs_from_first_seal"] == [] and line["n_weight_files"] == 2
    p0 = sorted(w)[0]
    Path(p0).write_bytes(b"changed")                                                                   # a weight file that is not the first seal's any more
    with pytest.raises(SystemExit) as e:
        K.main(["env-record", "--code", str(code), "--out", str(tmp_path / "rec2.json"), "--freeze-cmd", f"cat {tmp_path / 'freeze.txt'}"])
    assert e.value.code == K.EXIT_ENV and json.loads(capsys.readouterr().out.strip().splitlines()[-1])["differs_from_first_seal"] == [p0] and (tmp_path / "rec2.json").is_file()


def test_the_seal_hashes_the_env_record_copies_it_and_verify_checks_it(W, tmp_path):
    w, rec = env_world(W, tmp_path)
    out, s = W.seal_ok(**{"--env-record": rec})
    assert s["env_record_sha256"] == hashlib.sha256(rec.read_bytes()).hexdigest() and (out / K.ENV_NAME).read_bytes() == rec.read_bytes()
    assert s["env"] == {"python": K.sys.version.replace("\n", " "), "pip_freeze_sha256": json.loads(rec.read_text())["pip_freeze_sha256"], "n_packages": 2, "n_weight_files": 2}
    assert f"env_record_sha256 {s['env_record_sha256']}" in (out / K.FLAT_NAME).read_text().splitlines()
    assert K.verify_seal(out / K.SEAL_NAME, W.p["code"], ["main"]) == []
    (out / K.ENV_NAME).write_text((out / K.ENV_NAME).read_text() + " ")
    assert any("does not hash to env_record_sha256" in p for p in K.verify_seal(out / K.SEAL_NAME, W.p["code"], []))
    (out / K.ENV_NAME).unlink()
    assert any("ENV_RECORD.json is missing" in p for p in K.verify_seal(out / K.SEAL_NAME, W.p["code"], []))
    out2, s2 = W.seal_ok(out=W.root / "noenv")                                                         # the option is optional for the kit (the real preset always passes it)
    assert s2["env_record_sha256"] is None and K.verify_seal(out2 / K.SEAL_NAME, W.p["code"], ["main"]) == []


def test_a_malformed_env_record_stops_the_seal_before_anything_is_written(W, tmp_path):
    w, rec = env_world(W, tmp_path)
    bad = json.loads(rec.read_text())
    bad["weights"][sorted(w)[0]] = None
    rec.write_text(json.dumps(bad))
    with pytest.raises(SystemExit) as ei:
        W.seal(out=W.root / "bad_env", **{"--env-record": rec})
    assert "REFUSED (environment record)" in str(ei.value) and not (W.root / "bad_env").exists()


def test_env_check_compares_the_sealed_record_with_what_it_finds(W, tmp_path, capsys):
    w, rec = env_world(W, tmp_path)
    out, s = W.seal_ok(**{"--env-record": rec})
    cmd = ["env-check", str(out / K.SEAL_NAME), "--freeze-cmd", f"cat {tmp_path / 'freeze.txt'}"]
    with pytest.raises(SystemExit) as e:
        K.main(cmd)
    assert e.value.code == 0 and "env verified" in capsys.readouterr().out
    p0 = sorted(w)[0]
    Path(p0).write_bytes(Path(p0).read_bytes()[:-1] + b"\x07")
    (tmp_path / "freeze.txt").write_text("a==1\nb==3\n")
    with pytest.raises(SystemExit) as e:
        K.main(cmd)
    text = capsys.readouterr().out
    assert e.value.code == K.EXIT_ENV and f"ENV MISMATCH: weight file changed: {p0}" in text and "ENV MISMATCH: package missing now: b==2" in text and "ENV MISMATCH: package new now: b==3" in text
    (out / K.ENV_NAME).write_text("{}")                                                                # a record that is not the sealed one
    with pytest.raises(SystemExit) as e:
        K.main(cmd)
    assert e.value.code == K.EXIT_ENV and "does not hash to env_record_sha256" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------------------------------------ version 4: the gate job's comparison writes its record, and never passes on a failed comparison
def test_env_check_writes_the_record_of_what_it_compared_and_never_passes_on_a_failed_comparison(W, tmp_path, capsys):
    w, rec = env_world(W, tmp_path)
    out, s = W.seal_ok(**{"--env-record": rec})
    with pytest.raises(SystemExit) as e:
        K.main(["env-check", str(out / K.SEAL_NAME), "--freeze-cmd", f"cat {tmp_path / 'freeze.txt'}", "--out", str(tmp_path / "chk.json")])
    r = json.loads((tmp_path / "chk.json").read_text())
    assert e.value.code == 0 and r["schema"] == K.GATE_SCHEMA and r["outcome"] == "PASS" and r["problems"] == [] and r["n_weight_files"] == 2 and r["weight_bytes"] == sum(Path(p).stat().st_size for p in w)
    assert r["n_packages_found"] == 2 == r["n_packages_sealed"] and r["python_found"] == r["python_sealed"] and r["seal_sha256"] == K.FS.sha256_file(out / K.SEAL_NAME) and r["env_record_sha256_sealed"] == s["env_record_sha256"] and r["hash_seconds"] >= 0
    assert "env verified (2 weight files" in capsys.readouterr().out
    with pytest.raises(SystemExit) as e:                                                               # a package list that cannot be read: the comparison cannot be made, which is a failure and never a pass
        K.main(["env-check", str(out / K.SEAL_NAME), "--freeze-cmd", "false", "--out", str(tmp_path / "chk2.json")])
    r2 = json.loads((tmp_path / "chk2.json").read_text())
    assert e.value.code == K.EXIT_ENV and r2["outcome"] == "FAIL" and r2["problems"][0].startswith("the comparison could not be made")
    out2, s2 = W.seal_ok(out=W.root / "noenv")                                                         # a seal that holds no record cannot be checked
    with pytest.raises(SystemExit) as e:
        K.main(["env-check", str(out2 / K.SEAL_NAME), "--out", str(tmp_path / "chk3.json")])
    r3 = json.loads((tmp_path / "chk3.json").read_text())
    assert e.value.code == K.EXIT_ENV and r3["outcome"] == "FAIL" and "holds no env_record_sha256" in r3["problems"][0] and "n_weight_files" not in r3
    Path(sorted(w)[0]).write_bytes(b"changed")
    with pytest.raises(SystemExit) as e:
        K.main(["env-check", str(out / K.SEAL_NAME), "--freeze-cmd", f"cat {tmp_path / 'freeze.txt'}", "--out", str(tmp_path / "chk4.json")])
    r4 = json.loads((tmp_path / "chk4.json").read_text())
    assert e.value.code == K.EXIT_ENV and r4["outcome"] == "FAIL" and r4["problems"] == [f"weight file changed: {sorted(w)[0]}"] and r4["n_weight_files"] == 2


# ------------------------------------------------------------------------------------------------------------------------------ version 5: every file of the model directories is hashed, the unnamed ones are listed, the gate looks for new ones
def model_world(tmp_path):
    """Two model directories like the first seal's: m1 (a.bin, b.json) and m2 (c.safetensors), and b0 (vocab.json and a development list, no weights); the first seal's record names these four files; README.md in m1 is in use but not named."""
    d1, d2 = tmp_path / "models" / "m1", tmp_path / "models" / "m2"
    d1.mkdir(parents=True)
    d2.mkdir(parents=True)
    named = {}
    for d, n, body in ((d1, "a.bin", b"A" * 1000), (d1, "b.json", b"{}"), (d2, "c.safetensors", b"C" * 3000)):
        (d / n).write_bytes(body)
        named[str(d / n)] = hashlib.sha256(body).hexdigest()
    d3 = tmp_path / "models" / "b0"
    d3.mkdir()
    (d3 / "vocab.json").write_bytes(b"{}")
    (d3 / "scenes_dev.txt").write_bytes(b"dev")
    named[str(d3 / "vocab.json")] = hashlib.sha256(b"{}").hexdigest()
    code = tmp_path / "code"
    (code / K.WEIGHTS_RECORD).parent.mkdir(parents=True)
    (code / K.WEIGHTS_RECORD).write_text("# date\n" + "".join(f"{h}  {p}\n" for p, h in named.items()))
    (tmp_path / "freeze.txt").write_text("a==1\n")
    (d1 / "README.md").write_bytes(b"readme")
    return named, code, d1 / "README.md", d1, d2


def test_env_record_hashes_every_file_of_the_model_directories_and_lists_what_the_first_seal_does_not_name(tmp_path, capsys):
    named, code, extra, d1, d2 = model_world(tmp_path)
    freeze = f"cat {tmp_path / 'freeze.txt'}"

    def record(name):
        with pytest.raises(SystemExit) as e:
            K.main(["env-record", "--code", str(code), "--out", str(tmp_path / name), "--freeze-cmd", freeze])
        return e.value.code, json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    rc, line = record("rec.json")
    rec = json.loads((tmp_path / "rec.json").read_text())
    unnamed = {str(extra): {"sha256": hashlib.sha256(b"readme").hexdigest(), "bytes": 6}}
    assert rc == 0 and line["differs_from_first_seal"] == [] and line["n_weight_files"] == 5 and line["n_named_by_first_seal"] == 4 and line["not_in_first_seal"] == unnamed          # no refusal for an unnamed file alone
    assert rec["not_in_first_seal"] == unnamed and rec["weight_dirs"] == sorted([str(d1), str(d2)]) and rec["weights"][str(extra)] == unnamed[str(extra)]["sha256"] and set(rec["weights"]) == set(named) | {str(extra)}
    assert K.env_record_problems(rec) == [] and rec["n_named_by_first_seal"] == 4 and rec["first_seal_record"] == K.WEIGHTS_RECORD
    p = sorted(named)[0]
    Path(p).write_bytes(b"changed")                                                                    # a file that the record names and that differs: the sealing refuses
    rc, line = record("rec2.json")
    assert rc == K.EXIT_ENV and line["differs_from_first_seal"] == [p] and (tmp_path / "rec2.json").is_file()
    Path(p).unlink()                                                                                   # a named file that is gone: the sealing refuses as well
    rc, line = record("rec3.json")
    assert rc == K.EXIT_ENV and line["differs_from_first_seal"] == [p] and line["problems"] and json.loads((tmp_path / "rec3.json").read_text())["weights"][p] is None


def test_env_check_compares_every_file_of_the_record_and_looks_for_new_ones_in_the_directories(W, tmp_path, capsys):
    named, code, extra, d1, d2 = model_world(tmp_path)
    freeze = f"cat {tmp_path / 'freeze.txt'}"
    with pytest.raises(SystemExit):
        K.main(["env-record", "--code", str(code), "--out", str(tmp_path / "rec.json"), "--freeze-cmd", freeze])
    capsys.readouterr()
    out, s = W.seal_ok(**{"--env-record": tmp_path / "rec.json"})

    def check():
        with pytest.raises(SystemExit) as e:
            K.main(["env-check", str(out / K.SEAL_NAME), "--freeze-cmd", freeze])
        return e.value.code, capsys.readouterr().out
    assert check()[0] == 0
    (d1.parent / "b0" / "scenes_dev.txt").write_bytes(b"dev changed")                                 # a directory without weights is not a model directory: a list in it is not compared
    assert check()[0] == 0
    extra.write_bytes(b"README changed")                                                               # a file that the first seal's record does not name is compared too
    rc, text = check()
    assert rc == K.EXIT_ENV and f"ENV MISMATCH: weight file changed: {extra}" in text
    extra.write_bytes(b"readme")
    (d2 / "new.bin").write_bytes(b"new")                                                               # a new file in a model directory
    rc, text = check()
    assert rc == K.EXIT_ENV and f"ENV MISMATCH: weight file new now: {d2 / 'new.bin'}" in text
    (d2 / "new.bin").unlink()
    assert check()[0] == 0
    extra.unlink()
    rc, text = check()
    assert rc == K.EXIT_ENV and f"ENV MISMATCH: weight file missing now: {extra}" in text


# ------------------------------------------------------------------------------------------------------------------------------ version 6: every Python environment of the chain, recorded and compared by name
def vlm_stub(tmp_path, freeze="v1==1\nv2==2\n", version="3.12.1 (vlm stub)"):
    p = tmp_path / "vlmpy"
    p.write_text('#!/bin/bash\ncase "$1" in -m) cat "$(dirname "$0")/vlm_freeze.txt";; -c) cat "$(dirname "$0")/vlm_version.txt";; *) exit 9;; esac\n')
    p.chmod(0o755)
    (tmp_path / "vlm_freeze.txt").write_text(freeze)
    (tmp_path / "vlm_version.txt").write_text(version + "\n")
    return p


def vlm_extra(py, freeze="v1==1\nv2==2\n", version="3.12.1 (vlm stub)"):
    return {"vlm": {"freeze": freeze, "python": version, "executable": str(py)}}


def test_the_record_names_every_environment_of_the_chain_by_name_and_each_one_is_checked(tmp_path):
    w = stub_weights(tmp_path)
    py = vlm_stub(tmp_path)
    rec = K.make_env_record(w, "a==1\nb==2\n", K.sys.version.replace("\n", " "), vlm_extra(py))
    assert sorted(rec["environments"]) == ["thesis", "vlm"] and rec["environments"]["thesis"]["pip_freeze"] == rec["pip_freeze"] == ["a==1", "b==2"] and rec["environments"]["thesis"]["executable"] == K.sys.executable
    assert rec["environments"]["vlm"] == {"python": "3.12.1 (vlm stub)", "executable": str(py), "pip_freeze": ["v1==1", "v2==2"], "pip_freeze_sha256": hashlib.sha256(b"v1==1\nv2==2").hexdigest()}
    assert K.env_record_problems(rec) == []

    def spoiled(env="vlm", **kw):
        r = json.loads(json.dumps(rec))
        r["environments"][env].update(kw)
        return K.env_record_problems(r)
    assert any("environment vlm: no Python version" in p for p in spoiled(python="")) and any("environment vlm: no executable" in p for p in spoiled(executable=""))
    assert any("environment vlm: no package list" in p for p in spoiled(pip_freeze=[])) and any("environment vlm: pip_freeze does not hash to pip_freeze_sha256" in p for p in spoiled(pip_freeze_sha256="0" * 64))
    assert any("environment thesis differs from the top level" in p for p in spoiled("thesis", python="3.9")) and any("environment thesis differs from the top level" in p for p in spoiled("thesis", pip_freeze=["z==9"], pip_freeze_sha256=hashlib.sha256(b"z==9").hexdigest()))
    r2 = json.loads(json.dumps(rec))
    r2["environments"]["vlm"] = "x"
    assert any("environment vlm: not a record" in p for p in K.env_record_problems(r2))
    r3 = json.loads(json.dumps(rec))
    del r3["environments"]["thesis"]
    assert any("no environments" in p for p in K.env_record_problems(r3)) and any("no environments" in p for p in K.env_record_problems({**rec, "environments": {}}))
    assert K.env_required_problems(rec, ["thesis", "vlm"]) == [] and K.env_required_problems(rec, None) == [] and "names no environment sam" in K.env_required_problems(rec, ["sam"])[0]


def test_differences_are_found_in_every_environment_by_name(tmp_path):
    w = stub_weights(tmp_path)
    py = vlm_stub(tmp_path)
    ver = K.sys.version.replace("\n", " ")
    sealed = K.make_env_record(w, "a==1\nb==2\n", ver, vlm_extra(py))
    assert K.env_differences(sealed, K.make_env_record(w, "a==1\nb==2\n", ver, vlm_extra(py))) == []
    found = K.make_env_record(w, "a==1\nb==2\n", ver, vlm_extra(py, "v1==1\nv3==3\n", "3.12.2 (vlm stub)"))
    assert K.env_differences(sealed, found) == ["environment vlm: python: sealed '3.12.1 (vlm stub)', found '3.12.2 (vlm stub)'", "environment vlm: package missing now: v2==2", "environment vlm: package new now: v3==3"]
    assert K.env_differences(sealed, K.make_env_record(w, "a==1\nb==2\n", ver)) == ["environment vlm: not compared (not found now)"]
    assert K.env_differences(sealed, K.make_env_record(w, "a==1\nb==3\n", ver, vlm_extra(py))) == ["package missing now: b==2", "package new now: b==3"]        # the running interpreter: the top-level messages, once


def test_env_record_runs_the_interpreter_of_every_named_environment(tmp_path, capsys):
    named, code, extra, d1, d2 = model_world(tmp_path)
    py = vlm_stub(tmp_path)
    freeze = f"cat {tmp_path / 'freeze.txt'}"

    def record(*more, name="rec.json"):
        with pytest.raises(SystemExit) as e:
            K.main(["env-record", "--code", str(code), "--out", str(tmp_path / name), "--freeze-cmd", freeze, *more])
        out = capsys.readouterr().out.strip().splitlines()
        return e.value.code, (json.loads(out[-1]) if out else None)
    rc, line = record("--env", f"vlm={py}", "--require-env", "thesis", "--require-env", "vlm")
    rec = json.loads((tmp_path / "rec.json").read_text())
    assert rc == 0 and line["environments"] == ["thesis", "vlm"] and rec["environments"]["vlm"]["pip_freeze"] == ["v1==1", "v2==2"] and rec["environments"]["vlm"]["python"] == "3.12.1 (vlm stub)" and rec["environments"]["vlm"]["executable"] == str(py)
    assert rec["environments"]["thesis"]["pip_freeze"] == ["a==1"] and K.env_record_problems(rec) == []
    rc, line = record("--require-env", "vlm", name="r2.json")                                         # the record must name every environment that is required
    assert rc == K.EXIT_ENV and any("names no environment vlm" in p for p in line["problems"])
    for bad in (f"thesis={py}", "vlm", "vlm=", f"={py}"):                                              # the running interpreter's name, no path, no path, no name
        rc, line = record("--env", bad, name="r3.json")
        assert rc == 2 and "--env wants NAME=PYTHON" in line["error"], bad
    rc, line = record("--env", f"vlm={py}", "--env", f"vlm={py}", name="r4.json")                      # one name twice
    assert rc == 2 and "--env wants NAME=PYTHON" in line["error"]
    broken = tmp_path / "brokenpy"
    broken.write_text("#!/bin/bash\nexit 1\n")
    broken.chmod(0o755)
    for exe in (broken, tmp_path / "no_such_python"):                                                  # an interpreter that fails or is not there: nothing is recorded as if it were
        rc, line = record("--env", f"vlm={exe}", name="r5.json")
        assert rc == K.EXIT_ENV and "could not be recorded" in line["error"], exe


def test_env_check_compares_every_environment_by_name_and_writes_what_it_compared(W, tmp_path, capsys):
    w = stub_weights(tmp_path)
    py = vlm_stub(tmp_path)
    (tmp_path / "freeze.txt").write_text("a==1\nb==2\n")
    rec = tmp_path / "rec.json"
    rec.write_text(json.dumps(K.make_env_record(w, "a==1\nb==2\n", K.sys.version.replace("\n", " "), vlm_extra(py))))
    out, s = W.seal_ok(**{"--env-record": rec})
    cmd = ["env-check", str(out / K.SEAL_NAME), "--freeze-cmd", f"cat {tmp_path / 'freeze.txt'}", "--require-env", "thesis", "--require-env", "vlm", "--out", str(tmp_path / "chk.json")]

    def check():
        with pytest.raises(SystemExit) as e:
            K.main(cmd)
        return e.value.code, capsys.readouterr().out, json.loads((tmp_path / "chk.json").read_text())
    rc, text, info = check()
    assert rc == 0 and "env verified" in text and "environments compared: thesis, vlm" in text and info["outcome"] == "PASS"
    vlm = info["environments"]["vlm"]
    assert vlm == {"executable": str(py), "python_sealed": "3.12.1 (vlm stub)", "python_found": "3.12.1 (vlm stub)", "n_packages_sealed": 2, "n_packages_found": 2, "pip_freeze_sha256_sealed": hashlib.sha256(b"v1==1\nv2==2").hexdigest(), "pip_freeze_sha256_found": hashlib.sha256(b"v1==1\nv2==2").hexdigest()}
    assert info["environments"]["thesis"]["n_packages_found"] == 2 and info["environments"]["thesis"]["executable"] == K.sys.executable
    (tmp_path / "vlm_freeze.txt").write_text("v1==1\nv2==3\n")                                           # a package of the Qwen server's environment changed
    rc, text, info = check()
    assert rc == K.EXIT_ENV and "ENV MISMATCH: environment vlm: package missing now: v2==2" in text and "ENV MISMATCH: environment vlm: package new now: v2==3" in text and info["outcome"] == "FAIL" and "package missing now: b==2" not in text
    (tmp_path / "vlm_freeze.txt").write_text("v1==1\nv2==2\n")
    (tmp_path / "vlm_version.txt").write_text("3.12.9 (vlm stub)\n")                                     # its Python version changed
    rc, text, info = check()
    assert rc == K.EXIT_ENV and "ENV MISMATCH: environment vlm: python: sealed '3.12.1 (vlm stub)', found '3.12.9 (vlm stub)'" in text
    (tmp_path / "vlm_version.txt").write_text("3.12.1 (vlm stub)\n")
    py.unlink()                                                                                         # its interpreter is gone: the comparison cannot be made, which is a failed comparison
    rc, text, info = check()
    assert rc == K.EXIT_ENV and "the comparison could not be made" in text and info["outcome"] == "FAIL"


def test_env_check_requires_the_environments_the_caller_names(W, tmp_path, capsys):
    w, rec = env_world(W, tmp_path)                                                                     # a record of the running interpreter only
    out, s = W.seal_ok(**{"--env-record": rec})
    base = ["env-check", str(out / K.SEAL_NAME), "--freeze-cmd", f"cat {tmp_path / 'freeze.txt'}"]
    with pytest.raises(SystemExit) as e:
        K.main(base)
    assert e.value.code == 0 and "environments compared: thesis" in capsys.readouterr().out
    with pytest.raises(SystemExit) as e:
        K.main([*base, "--require-env", "thesis"])
    assert e.value.code == 0
    with pytest.raises(SystemExit) as e:
        K.main([*base, "--require-env", "thesis", "--require-env", "vlm"])
    assert e.value.code == K.EXIT_ENV and "ENV MISMATCH: the record names no environment vlm" in capsys.readouterr().out


def test_a_record_of_the_old_shape_names_no_environment(W, tmp_path, capsys):
    w, rec = env_world(W, tmp_path)
    legacy = json.loads(rec.read_text())                                                                # a record of the old shape: no environments at all
    del legacy["environments"]
    leg = tmp_path / "legacy.json"
    leg.write_text(json.dumps(legacy))
    out, s = W.seal_ok(**{"--env-record": leg})
    base = ["env-check", str(out / K.SEAL_NAME), "--freeze-cmd", f"cat {tmp_path / 'freeze.txt'}"]
    with pytest.raises(SystemExit) as e:
        K.main(base)
    assert e.value.code == 0
    with pytest.raises(SystemExit) as e:
        K.main([*base, "--require-env", "thesis"])
    assert e.value.code == K.EXIT_ENV and "ENV MISMATCH: the record names no environment thesis" in capsys.readouterr().out


def test_an_s9_scene_outside_the_id_range_is_refused(W, capsys):
    with pytest.raises(SystemExit) as e:
        W.seal(**{"--sid-range": "996000:996100"})                                                      # the primary scenes are inside, the s9 scenes (s996500, s996501) are not
    out = capsys.readouterr().out
    assert e.value.code == 2 and "s9: scene id outside the id range 996000:996100" in out and "s996500" in out and "s996501" in out and "s996000" not in json.loads(out.strip().splitlines()[-1])["problems"]


def test_a_model_directory_is_read_without_its_subdirectories_and_with_its_hidden_files(tmp_path):
    d = tmp_path / "model"
    (d / "sub").mkdir(parents=True)
    (d / "w.bin").write_bytes(b"x")
    (d / ".hidden").write_bytes(b"y")
    (d / "sub" / "deep.bin").write_bytes(b"z")
    assert K.files_in_dirs([d, tmp_path / "absent"]) == sorted([str(d / ".hidden"), str(d / "w.bin")])
    assert K.model_dirs([str(d), str(d / "sub")]) == [str(d), str(d / "sub")] and K.model_dirs([str(tmp_path / "absent")]) == []
