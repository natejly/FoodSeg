"""Tests of the CONFIRM-2 launcher and its helper scripts (scripts/bouchet/frz_c2_*.sh, scripts/c2_seal_check.py).  No cluster call, no sealed data: a sandbox plays scratch and project space, a stub `sbatch` records every
submission, the SEAL2 the launcher reads is written by the real kit (eval.c2_seal) on a synthetic tree, and the chains are the REAL scripts/bouchet/frz_all.sh (two path assignments patched to the sandbox).  The ssh helpers run
through the test hook C2_SSH (`bash -c`), never through the owner's socket."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import test_c2_seal as T
from eval import c2_seal as K

REPO = Path(__file__).resolve().parents[2]
SCR = REPO / "scripts" / "bouchet"
ALL_ROOTS = ["main", "rep2", "rep3", "v3b_nom", "v3b_high", "s9"]
DOC_EXTRAS = [f"--extra docs/{d}.md" for d in ("VAL_REPEAT", "FULL_PLATES_CHAIN", "FULL_PLATES_THIN", "FULL_PLATES_KCAL", "CONFIRM_ANATOMY", "CONFIRM_PREREG")] + ["--extra docs/CONFIRM_RESULTS.md", "--extra results/confirm/sealed/SEAL.json", "--extra results/confirm/main/summary.json"]
S_P_LINE = "P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"

STUB_SBATCH = r'''#!/bin/bash
D=${STUB_DIR:?}; mkdir -p "$D"
for a in "$@"; do
  if [ "$a" = --test-only ]; then echo "$*" >> "$D/testonly.log"; [ -z "${STUB_TESTONLY_FAIL:-}" ] || exit 1; exit 0; fi
done
n=$(cat "$D/counter" 2>/dev/null || echo 1000); n=$((n + 1))
if [ -n "${STUB_FAIL_AT:-}" ] && [ "$n" -ge "$STUB_FAIL_AT" ]; then echo "stub sbatch: refused at $n" >&2; exit 1; fi
echo "$n" > "$D/counter"
printf '%s@@%s@@STAGES=%s ARMS=%s MODE=%s CAPS=%s ROOT=%s NSH=%s CODE=%s BASE=%s SEAL=%s NOORACLE=%s SCORE_ARGS=%s\n' "$n" "$*" "${STAGES:-}" "${ARMS:-}" "${MODE:-}" "${CAPS:-}" "${ROOT:-}" "${NSH:-}" "${CODE:-}" "${BASE:-}" "${SEAL:-}" "${NOORACLE:-}" "${SCORE_ARGS:-}" >> "$D/sbatch.log"
echo "$n"
'''
STUB_TV = r'''#!/bin/bash
echo "$*" >> "$STUB_DIR/tv.log"
if [ -n "${STUB_TV_FAIL:-}" ] && [ "$3" = "$STUB_TV_FAIL" ]; then echo "stub tv failure" >&2; exit 1; fi
id=$(sbatch --parsable --dependency=afterany:$5 --job-name=tvstub_$3 --wrap true)
echo "submitted the replay array and collector of $3"
echo "$id"
'''


ARMS_STUB = '#!/bin/bash\n# stub of the arm scorer: it sources frz_c2_once.sh, takes $BASE/ARMS.ONCE, finishes stage 1 and takes the one stage 2\n. "$CODE/scripts/bouchet/frz_c2_once.sh"\nc2_once_take "$BASE/ARMS.ONCE" "FIRST" "the arm scorer"\nc2_stage1_done "$BASE/ARMS.ONCE" "verdict"\nc2_stage2_take "$BASE/ARMS.ONCE" "same job" "the arm scorer"\n'
STUB_SQUEUE4 = r'''#!/bin/bash
D=${STUB_DIR:?}
canc=" $(cat "$D/scancel.ids" 2>/dev/null | tr '\n' ' ') "
fmt=""; while [ $# -gt 0 ]; do [ "$1" = -o ] && fmt=$2; shift; done
{ [ -f "$D/sbatch.log" ] && awk -F"@@" '{ n = ""; d = "(null)"; if (match($2, /--job-name=[^ ]+/)) n = substr($2, RSTART + 11, RLENGTH - 11); if (match($2, /--dependency=[a-z]+:[0-9:]+/)) { d = substr($2, RSTART + 13, RLENGTH - 13); sub(/^[a-z]+:/, "", d) } print $1 "|" n "|PENDING|" d }' "$D/sbatch.log"; cat "$D/extra_queue.txt" 2>/dev/null; } | while IFS='|' read -r i n s d; do
  case "$canc" in *" $i "*) continue;; esac
  case "$fmt" in '%i|%T') echo "$i|$s";; '%i %j') echo "$i $n";; *) case "$d" in "(null)"|"") echo "$i|$n|$s|(null)";; afterany:*|afterok:*) echo "$i|$n|$s|$d";; *) echo "$i|$n|$s|afterany:${d}(unfulfilled)";; esac;; esac
done
exit 0
'''
STUB_SCANCEL = '''#!/bin/bash
for a in "$@"; do
  [ "$a" = "${STUB_NO_CANCEL:-}" ] && continue
  if [ "$a" = "${STUB_NO_CANCEL_ONCE:-}" ] && [ ! -e "$STUB_DIR/once.$a" ]; then touch "$STUB_DIR/once.$a"; continue; fi
  echo "$a" >> "$STUB_DIR/scancel.ids"
done
echo "$*" >> "$STUB_DIR/scancel.log"
'''


def place(path: Path, text: str, mode: int | None = 0o755) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)                                       # the template is hard-linked: never write through
    path.write_text(text)
    if mode:
        path.chmod(mode)


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    return T.build_world(tmp_path_factory.mktemp("lc2") / "w")


class Box:
    def __init__(self, template, tmp: Path, no_s9: bool = False, edit_launcher=None, extra_scripts: dict | None = None, no_once: bool = False, no_env: bool = False, no_gate: bool = False, no_vlm: bool = False, no_release: bool = False):
        self.tmp = tmp
        self.W = T.World(template, tmp / "w")
        self.S, self.P = tmp / "S", tmp / "P"
        self.S.mkdir()
        self.bin, self.stub = tmp / "bin", tmp / "stub"
        self.code = self.W.p["code"]
        sb = self.code / "scripts" / "bouchet"
        real_all = (SCR / "frz_all.sh").read_text()
        assert real_all.count(S_P_LINE) == 1, "frz_all.sh no longer has the one line the sandbox patches"
        place(sb / "frz_all.sh", real_all.replace(S_P_LINE, f"P={self.P}; S={self.S}"))
        self.patched_all = (sb / "frz_all.sh").read_text()
        for f in ("frz_cpu.sbatch", "frz_gpu.sbatch", "frz_score.sbatch", "frz_c2_sbatch_shim.sh", "frz_c2_done.sh", *(() if no_once else ("frz_c2_once.sh",)), *(() if no_gate else ("frz_c2_gate.sbatch",)), *(() if no_release else ("frz_c2_arms_release.sh",)), "frz_c2_resubmit.sh"):
            place(sb / f, (SCR / f).read_text())
        launcher = (SCR / "frz_c2_confirm.sh").read_text()
        place(sb / "frz_c2_confirm.sh", edit_launcher(launcher) if edit_launcher else launcher)
        place(sb / "frz_c2_tv_submit.sh", STUB_TV)
        place(sb / "frz_c2_arms.sbatch", ARMS_STUB, 0o644)
        for name, text in (extra_scripts or {}).items():
            place(sb / name, text)
        (self.code / "data" / "c1").mkdir(parents=True, exist_ok=True)
        lines = []
        for i in range(808):
            f = self.code / "data" / "c1" / f"f{i}.txt"
            place(f, f"c1 {i}\n", None)
            lines.append(f"{K.FS.sha256_file(f)}  data/c1/f{i}.txt")
        place(self.code / "SEAL1_HASHES.txt", "\n".join(lines) + "\n", None)
        place(self.code / "SEAL1_ABSENT.txt", "data/densities.csv\ndata/name_overrides.csv\n", None)
        place(self.code / "DEPLOY_VERIFY.txt", "seal verified (810 files)\n", None)
        kw = {"--no-s9": None, "--require-roots": "main,rep2,rep3,v3b_nom,v3b_high"} if no_s9 else {}
        self.wts = tmp / "wts"
        self.wts.mkdir()
        weights = {}
        for n in ("a.bin", "b.bin"):
            (self.wts / n).write_bytes((f"weights {n} " * 300).encode())
            weights[str(self.wts / n)] = K.FS.sha256_file(self.wts / n)
        (tmp / "freeze.txt").write_text("pkg-a==1.0\npkg-b==2.0\n")
        self.vlm_py = tmp / "vlm_python"                                                         # stub of the vlm environment's python (version 6: the record names both environments of the chain)
        place(self.vlm_py, '#!/bin/bash\ncase "$1" in -m) cat "$(dirname "$0")/vlm_freeze.txt";; -c) cat "$(dirname "$0")/vlm_version.txt";; *) exit 9;; esac\n')
        (tmp / "vlm_freeze.txt").write_text("vpkg-a==1.0\nvpkg-b==2.0\n")
        (tmp / "vlm_version.txt").write_text("3.12.1 (vlm stub)\n")
        self.env_rec = tmp / "env_record.json"
        self.env_rec.write_text(json.dumps(K.make_env_record(weights, "pkg-a==1.0\npkg-b==2.0\n", K.sys.version.replace("\n", " "), None if no_vlm else {"vlm": {"freeze": "vpkg-a==1.0\nvpkg-b==2.0\n", "python": "3.12.1 (vlm stub)", "executable": str(self.vlm_py)}})))
        if not no_env:
            kw["--env-record"] = self.env_rec
        self.sealdir = self.W.seal(tmp / "sealed", **kw)
        place(self.code / "SEAL2_VERIFY.txt", "seal2 verified (synthetic)\n", None)
        self.bin.mkdir()
        place(self.bin / "sbatch", STUB_SBATCH)
        place(self.bin / "scontrol", '#!/bin/bash\necho "$*" >> "$STUB_DIR/scontrol.log"\n')
        place(self.bin / "scancel", '#!/bin/bash\necho "$*" >> "$STUB_DIR/scancel.log"\n')
        place(self.bin / "sacct", '#!/bin/bash\nt="$STUB_DIR/sacct.table"; [ -f "$t" ] || exit 1\nids=""; while [ $# -gt 0 ]; do [ "$1" = -j ] && ids=$2; shift; done\nif [ -z "$ids" ]; then cat "$t"; else awk -F"|" -v ids=",$ids," \'index(ids, "," $1 ",")\' "$t"; fi\n')
        place(self.bin / "squeue", '#!/bin/bash\n[ -f "$STUB_DIR/sbatch.log" ] && awk -F"@@" \'{ n = ""; if (match($2, /--job-name=[^ ]+/)) n = substr($2, RSTART + 11, RLENGTH - 11); print $1 " " n }\' "$STUB_DIR/sbatch.log"\nexit 0\n')
        self.base = self.S / "frozen2" / "c2"
        self.env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", "S": str(self.S), "STUB_DIR": str(self.stub)}
        for v in ("FROM", "SCORE_ARGS", "NOORACLE", "AFTER", "ARMSET", "ROOTNAME", "VARIANT", "CAPS", "JOBPFX", "NSH", "CPU_TIME", "GPUA_TIME", "GPUB_TIME", "KFB_TIME", "GPU_PART", "BASE", "CONFIG", "HOOKS", "DRYRUN"):
            self.env.pop(v, None)

    def launcher(self) -> Path:
        return self.code / "scripts" / "bouchet" / "frz_c2_confirm.sh"

    def run(self, env: dict | None = None, args=None, script=None):
        e = {**self.env, **(env or {})}
        a = args or [str(self.code), str(self.sealdir)]
        return subprocess.run(["bash", str(script or self.launcher()), *a], env=e, capture_output=True, text=True, cwd=str(self.tmp))

    def calls(self) -> list[dict]:
        f = self.stub / "sbatch.log"
        out = []
        for ln in (f.read_text().splitlines() if f.exists() else []):
            i, argv, envs = ln.split("@@")
            m = re.search(r"--dependency=(\w+):(\S+)", argv)
            head, _, score_args = envs.partition(" SCORE_ARGS=")
            out.append({"id": i, "argv": argv, "env": {**dict(kv.split("=", 1) for kv in head.split(" ") if "=" in kv), "SCORE_ARGS": score_args}, "name": (re.search(r"--job-name=(\S+)", argv) or [None, ""])[1],
                        "dep": [m.group(1), m.group(2)] if m else ["", ""], "partition": re.findall(r"--partition=(\S+)", argv)})
        return out

    def log(self, name: str) -> list[str]:
        f = self.stub / name
        return f.read_text().splitlines() if f.exists() else []


@pytest.fixture()
def box(template, tmp_path):
    return Box(template, tmp_path)


def graph_of(text: str) -> str:
    return text[text.index("== JOB GRAPH"):]


# ------------------------------------------------------------------------------------------------------------------------------ the sealed scripts are used as they are
def test_the_sandbox_patches_exactly_one_line_of_frz_all(box):
    real = (SCR / "frz_all.sh").read_text()
    assert box.patched_all == real.replace(S_P_LINE, f"P={box.P}; S={box.S}") and box.patched_all != real
    assert (SCR / "frz_all.sh").stat().st_size > 0


def test_every_script_the_launcher_calls_has_a_frz_name_so_that_the_seal_hashes_it():
    text = (SCR / "frz_c2_confirm.sh").read_text()
    names = set(re.findall(r"scripts/bouchet/([A-Za-z0-9_.]+)", text)) | set(re.findall(r"\b(frz_[a-z0-9_]+\.(?:sh|sbatch))\b", text))
    assert names and all(n.startswith("frz_") for n in names), names
    assert {"frz_all.sh", "frz_c2_tv_submit.sh", "frz_c2_arms.sbatch", "frz_c2_done.sh", "frz_c2_sbatch_shim.sh"} <= names
    for n in ("frz_c2_seal.sh", "frz_c2_seal.sbatch", "frz_c2_deploy.sh", "frz_c2_confirm.sh", "frz_c2_done.sh", "frz_c2_sbatch_shim.sh"):
        assert (SCR / n).is_file() and n.startswith("frz_c2_")


# ------------------------------------------------------------------------------------------------------------------------------ DRYRUN graphs
def expected_real(b: Box) -> str:
    c, s, base = b.code, b.sealdir, b.base
    L = ["== JOB GRAPH (DRYRUN: nothing is created or submitted; J.. are symbolic ids, X.last = the last job of root X) ==",
         "gate      J01 held job fz2_gate (frz_c2_gate.sbatch: env-check of the weights and of the environment against SEAL2.json; cancels the whole launch on a difference); every chain depends on it; released after the last submission"]

    def chain(name, arm, var, rn, caps, lists, seal, pfx, after):
        L.append(f"chain     {name} armset={arm} variant={var} rootname={rn} caps={caps} nsh=- lists={s}/{lists} seal={s}/{seal} root={base}/{name} jobprefix={pfx} after={after}")
    chain("main", "all", "iphone_v2", "-", "T0,T2", "lists/main", "SEAL2.json", "fz2m", "J01")
    chain("rep2", "variant", "iphone_v2", "rep2", "T0,T2", "lists/rep2", "SEAL2.json", "fz2r2", "J01")
    chain("rep3", "variant", "iphone_v2", "rep3", "T0,T2", "lists/rep3", "SEAL2.json", "fz2r3", "J01")
    chain("v3b_nom", "variant", "v3b_nom", "-", "T0,T2", "lists/v3b_nom", "SEAL2.json", "fz2vn", "J01")
    chain("v3b_high", "variant", "v3b_high", "-", "T0,T2", "lists/v3b_high", "SEAL2.json", "fz2vh", "J01")
    chain("s9", "base", "iphone_v2", "-", "T0", "s9seal/lists/main", "s9seal/SEAL2_S9.json", "fz2s9", "J01:main.last")
    for r in ("main", "rep2", "rep3", "v3b_nom", "v3b_high"):
        L.append(f"replay    {r} after={r}.last: bash {c}/scripts/bouchet/frz_c2_tv_submit.sh {c} {base}/{r} {r} {s}/SEAL2.json {r}.last")
    ids = "main.last,tv_main.last,rep2.last,tv_rep2.last,rep3.last,tv_rep3.last,v3b_nom.last,tv_v3b_nom.last,v3b_high.last,tv_v3b_high.last,s9.last"
    L.append(f"arms      after=afterany:{ids}: sbatch --parsable --hold --dependency=afterany:<ids> {c}/scripts/bouchet/frz_c2_arms.sbatch  env CODE={c} BASE={base} SEAL={s}/SEAL2.json")
    L.append(f"marker    fz2_done after=afterany:{ids},arms: writes {base}/RUN_DONE (states, partitions, nodes of every job)")
    L += ["release   J01 after the last submission", "== END OF GRAPH (DRYRUN: nothing was created or submitted) =="]
    return "\n".join(L) + "\n"


def test_dryrun_graph_of_the_real_configuration_matches_the_expected_graph(box):
    r = box.run({"DRYRUN": "1"})
    assert r.returncode == 0, r.stderr
    assert graph_of(r.stdout) == expected_real(box)
    assert "THE SEAL IS THE AUTHORITY" in r.stdout.splitlines()[0] and "DO_NOT_SCORE" in r.stdout.splitlines()[0]
    assert not box.base.exists() and not (box.stub / "sbatch.log").exists() and not (box.stub / "scontrol.log").exists()          # nothing created, nothing submitted
    assert not (box.S / "frozen").exists()


def test_dryrun_graph_of_the_rehearsal_configuration_matches_the_expected_graph(box):
    r = box.run({"DRYRUN": "1", "CONFIG": "rehearsal", "HOOKS": "none"})
    assert r.returncode == 0, r.stderr
    b = box.S / "frozen2" / "rehearsal" / "c2"
    c, s = box.code, box.sealdir
    want = ["== JOB GRAPH (DRYRUN: nothing is created or submitted; J.. are symbolic ids, X.last = the last job of root X) ==",
            "gate      J01 held job fr2_gate (frz_c2_gate.sbatch: env-check of the weights and of the environment against SEAL2.json; cancels the whole launch on a difference); every chain depends on it; released after the last submission",
            f"chain     main armset=all variant=iphone_v2 rootname=- caps=T0,T2 nsh=8 lists={s}/lists/main seal={s}/SEAL2.json root={b}/main jobprefix=fr2m after=J01",
            f"chain     rep2 armset=variant variant=iphone_v2 rootname=rep2 caps=T0,T2 nsh=8 lists={s}/lists/rep2 seal={s}/SEAL2.json root={b}/rep2 jobprefix=fr2r2 after=J01",
            f"chain     rep3 armset=variant variant=iphone_v2 rootname=rep3 caps=T0,T2 nsh=8 lists={s}/lists/rep3 seal={s}/SEAL2.json root={b}/rep3 jobprefix=fr2r3 after=J01",
            f"marker    fr2_done after=afterany:main.last,rep2.last,rep3.last: writes {b}/RUN_DONE (states, partitions, nodes of every job)",
            "release   J01 after the last submission", "== END OF GRAPH (DRYRUN: nothing was created or submitted) =="]
    assert graph_of(r.stdout) == "\n".join(want) + "\n"
    assert c.exists() and not b.exists()


def test_dryrun_of_the_rehearsal_with_the_hooks_lists_the_replay_of_the_three_roots(box):
    r = box.run({"DRYRUN": "1", "CONFIG": "rehearsal"})
    g = graph_of(r.stdout)
    assert r.returncode == 0 and g.count("\nreplay    ") == 3 and "\narms      after=afterany:main.last,tv_main.last,rep2.last,tv_rep2.last,rep3.last,tv_rep3.last:" in g


def test_dryrun_still_refuses_what_a_live_launch_refuses(box):
    (box.base / "rep2").mkdir(parents=True)
    r = box.run({"DRYRUN": "1"})
    assert r.returncode == 2 and "the output directory" in r.stderr and "rep2" in r.stderr and "JOB GRAPH" not in r.stdout


# ------------------------------------------------------------------------------------------------------------------------------ the live launch (stub sbatch, real frz_all.sh)
def test_live_launch_of_the_real_configuration_builds_the_expected_graph(box):
    r = box.run()
    assert r.returncode == 0, r.stderr + r.stdout
    cs = box.calls()
    gate = cs[0]
    assert gate["name"] == "fz2_gate" and "--hold" in gate["argv"] and gate["argv"].endswith(f"{box.code}/scripts/bouchet/frz_c2_gate.sbatch") and "--wrap" not in gate["argv"] and not gate["dep"][0]
    assert (gate["env"]["CODE"], gate["env"]["BASE"], gate["env"]["SEAL"]) == (str(box.code), str(box.base), str(box.sealdir / "SEAL2.json"))
    assert box.log("scontrol.log") == [f"release {gate['id']}"] and not box.log("scancel.log")
    chain_jobs = [c for c in cs if re.match(r"fz2(m|r2|r3|vn|vh|s9)_", c["name"])]
    by_root = {}
    for c in chain_jobs:
        by_root.setdefault(c["name"].split("_")[0], []).append(c)
    assert {k: len(v) for k, v in by_root.items()} == {"fz2m": 8, "fz2r2": 8, "fz2r3": 8, "fz2vn": 8, "fz2vh": 8, "fz2s9": 6}            # frz_all.sh: 8 stages, base arm set 6
    last = {}
    for pfx, jobs in by_root.items():
        stages = [j["name"].split("_", 1)[1] for j in jobs]
        assert stages == (["verify", "prep", "gpu_a", "mid", "gpu_b", "fin", "kfb", "score"] if pfx != "fz2s9" else ["verify", "prep", "gpu_a", "mid", "kfb", "score"]), pfx
        last[pfx] = jobs[-1]
        assert jobs[0]["dep"] == ["afterany", gate["id"]] or (pfx in ("fz2s9",) and jobs[0]["dep"][0] == "afterany" and jobs[0]["dep"][1] == f"{gate['id']}:{by_root['fz2m'][-1]['id']}")
        assert jobs[1]["dep"] == ["afterok", jobs[0]["id"]]
    for pfx in ("fz2s9",):
        assert by_root[pfx][0]["dep"][1] == f"{gate['id']}:{last['fz2m']['id']}"                                                        # after main's scorer
    for pfx in ("fz2m", "fz2r2", "fz2r3", "fz2vn", "fz2vh"):
        assert by_root[pfx][0]["dep"][1] == gate["id"]
    # the seal argument, the meta, the root name and the variant on EVERY root's chain
    sealdir = box.sealdir
    want = {"fz2m": ("SEAL2.json", "iphone_v2", None, "all"), "fz2r2": ("SEAL2.json", "iphone_v2", "rep2", "variant"), "fz2r3": ("SEAL2.json", "iphone_v2", "rep3", "variant"), "fz2vn": ("SEAL2.json", "v3b_nom", None, "variant"),
            "fz2vh": ("SEAL2.json", "v3b_high", None, "variant"), "fz2s9": ("s9seal/SEAL2_S9.json", "iphone_v2", None, "base")}
    roots = dict(zip(["fz2m", "fz2r2", "fz2r3", "fz2vn", "fz2vh", "fz2s9"], ["main", "rep2", "rep3", "v3b_nom", "v3b_high", "s9"]))
    for pfx, (seal, var, rn, arm) in want.items():
        sc = by_root[pfx][-1]["env"]["SCORE_ARGS"]
        sealdir_of = sealdir / Path(seal).parent
        assert f"--seal {sealdir / seal}" in sc and f"--meta {sealdir_of / 'META.json'}" in sc and f"--variant {var}" in sc, (pfx, sc)
        assert (f"--root-name {rn}" in sc) == (rn is not None), (pfx, sc)
        am = re.search(r"--arms (\S+)", sc)
        assert (am.group(1) if am else None) == {"all": None, "variant": "BASE,FROZEN1", "base": "BASE"}[arm], (pfx, sc)
        verify = by_root[pfx][0]["argv"]
        assert f"frozen_seal verify {sealdir / seal}" in verify and f"--lists-dir {sealdir_of / 'lists'}" in verify and f"--meta {sealdir_of / 'META.json'}" in verify, (pfx, verify)
        rootdir = box.base / roots[pfx]
        assert (rootdir / "RUN_MARKER").is_file() and (rootdir / "lists" / "T0.txt").read_bytes() == (sealdir_of / "lists" / ("main" if pfx == "fz2s9" else roots[pfx]) / "T0.txt").read_bytes()
        assert (rootdir / "LAST_JOB").read_text().strip() == by_root[pfx][-1]["id"]
        assert by_root[pfx][1]["env"]["CAPS"] == ("T0" if pfx == "fz2s9" else "T0,T2")
        assert by_root[pfx][1]["env"]["NOORACLE"] == ("" if arm == "all" else "1")
    # the GPU jobs, and only they, are pinned to one partition, in front of the script
    gpu = [c for c in cs if re.search(r"_(gpu_a|gpu_b|kfb)$", c["name"])]
    assert len(gpu) == 17 and all(c["partition"] == ["gpu_h200"] and c["argv"].startswith("--partition=gpu_h200 --parsable") for c in gpu)
    assert not [c for c in cs if c not in gpu and any("gpu" in p for p in c["partition"])]
    assert len(box.log("../S/frozen2/rehearsal/c2/x")) == 0 and len((box.base / "gpu_pin.log").read_text().splitlines()) == 17
    # the replay hook: the fixed form, one per root, behind the root's scorer
    tv = [ln.split() for ln in box.log("tv.log")]
    assert [t[2] for t in tv] == ["main", "rep2", "rep3", "v3b_nom", "v3b_high"]
    for t in tv:
        assert t[0] == str(box.code) and t[1] == str(box.base / t[2]) and t[3] == str(sealdir / "SEAL2.json") and t[4] == last[{v: k for k, v in roots.items()}[t[2]]]["id"]
    tvc = [c for c in cs if c["name"].startswith("tvstub_")]
    assert len(tvc) == 5 and [c["dep"][1] for c in tvc] == [t[4] for t in tv]
    # the arm scorer: ONE job, the fixed command line, behind every scorer and every collector; the marker behind everything
    arms = [c for c in cs if c["argv"].endswith("frz_c2_arms.sbatch")]
    assert len(arms) == 1
    a = arms[0]
    scorers = [last[p]["id"] for p in last]
    assert a["argv"] == f"--parsable --hold --dependency=afterany:{':'.join(sorted(set(a['dep'][1].split(':')), key=a['dep'][1].split(':').index))} {box.code}/scripts/bouchet/frz_c2_arms.sbatch"
    assert sorted(a["dep"][1].split(":")) == sorted(scorers + [c["id"] for c in tvc])
    assert (a["env"]["CODE"], a["env"]["BASE"], a["env"]["SEAL"]) == (str(box.code), str(box.base), str(sealdir / "SEAL2.json"))
    mk = cs[-1]
    assert mk["name"] == "fz2_done" and set(mk["dep"][1].split(":")) == set(scorers + [c["id"] for c in tvc] + [a["id"]]) and cs.index(a) < cs.index(mk)
    allj = [c["id"] for c in cs if c["id"] != mk["id"]]
    assert re.search(r"frz_c2_done\.sh \S+ (\S+)", mk["argv"]).group(1).split(",") == allj and mk["partition"] == ["day"]
    # bookkeeping files, the release comes last, the record names every job
    lj = json.loads((box.base / "LAUNCH.json").read_text())
    assert lj["gate"] == gate["id"] and lj["marker"] == mk["id"] and lj["gpu_part"] == "gpu_h200" and lj["config"] == "real" and lj["hooks"] == "all" and lj["all_jobs"].split() == allj + [mk["id"]]
    assert lj["launcher_sha256"] == K.FS.sha256_file(box.launcher()) and lj["seal_sha256"] == K.FS.sha256_file(sealdir / "SEAL2.json")
    assert (box.base / "LAUNCH.begin").is_file() and not (box.base / "LAUNCH_FAILED").exists() and (box.base / "LAST_JOBS").read_text().split()[-1] == mk["id"]
    status = (box.S / "frozen" / "STATUS.md").read_text()
    assert status.count("chain: verify") == 6 and "armset base" in status
    assert not (box.base / "arms").exists() and not (box.base / "RUN_DONE").exists()
    assert "cluster_wait.sh --marker" in r.stdout and "released" in r.stdout


def test_live_rehearsal_launch_without_hooks_and_without_pin(box):
    r = box.run({"CONFIG": "rehearsal", "HOOKS": "none", "GPU_PART": "none"})
    assert r.returncode == 0, r.stderr + r.stdout
    cs = box.calls()
    b = box.S / "frozen2" / "rehearsal" / "c2"
    names = [c["name"] for c in cs]
    assert names[0] == "fr2_gate" and names[-1] == "fr2_done" and not [n for n in names if n.startswith("tvstub")] and not [c for c in cs if c["argv"].endswith("frz_c2_arms.sbatch")]
    assert len([n for n in names if n.startswith("fr2m_")]) == 8
    assert not [c for c in cs if c["partition"] and any("gpu" in p for p in c["partition"])] and not (b / "gpu_pin.log").exists() and not (b / ".shim").exists()
    assert (b / "main" / "RUN_MARKER").is_file() and (b / "rep3" / "RUN_MARKER").is_file() and not (b / "v3b_nom").exists() and not box.base.exists()
    assert box.calls()[1]["env"].get("NSH") == "8" or "NSH=8" in (box.stub / "sbatch.log").read_text()
    assert json.loads((b / "LAUNCH.json").read_text())["gpu_part"] == "none"


def test_a_seal_without_the_s9_root_is_refused(template, tmp_path):
    refused_with(Box(template, tmp_path, no_s9=True), "the seal holds no root s9")


def test_an_optional_root_the_seal_does_not_hold_is_skipped(template, tmp_path):
    b = Box(template, tmp_path, no_s9=True, edit_launcher=lambda t: t.replace('|fz2s9|0"', '|fz2s9|1"'))      # the table's `optional` flag: no root of the real table is optional (s9 is registered)
    r = b.run({"DRYRUN": "1"})
    assert r.returncode == 0 and "skip root s9: the seal holds no such root" in r.stdout and "chain     s9" not in r.stdout
    assert "after=J01:main.last" not in graph_of(r.stdout) and "s9" not in graph_of(r.stdout)


def test_one_more_table_line_is_one_more_job(template, tmp_path):
    n1 = '#!/bin/bash\nsbatch --parsable --dependency=afterany:$1 --job-name=n1stub --wrap true\n'
    add = "  'extra|n1|main|bash $CODE/scripts/bouchet/frz_c2_n1stub.sh $C2_AFTER $BASE'\n"
    b = Box(template, tmp_path, edit_launcher=lambda t: t.replace('  "chain|s9|', add + '  "chain|s9|'), extra_scripts={"frz_c2_n1stub.sh": n1})
    d = b.run({"DRYRUN": "1"})
    assert d.returncode == 0 and f"extra     n1 after=main.last: bash {b.code}/scripts/bouchet/frz_c2_n1stub.sh $C2_AFTER {b.base}" in d.stdout
    assert "n1" in graph_of(d.stdout).split("arms      after=afterany:")[1].split("\n")[0]
    r = b.run()
    assert r.returncode == 0, r.stderr
    cs = b.calls()
    n1c = [c for c in cs if c["name"] == "n1stub"]
    main_last = [c for c in cs if c["name"] == "fz2m_score"][0]["id"]
    assert len(n1c) == 1 and n1c[0]["dep"] == ["afterany", main_last]
    arms = [c for c in cs if c["argv"].endswith("frz_c2_arms.sbatch")][0]
    assert n1c[0]["id"] in arms["dep"][1].split(":") and n1c[0]["id"] in cs[-1]["dep"][1].split(":")


# ------------------------------------------------------------------------------------------------------------------------------ refusals: nothing is submitted, nothing is created
def refuse(b: Box, want: str, env: dict | None = None, args=None, script=None):
    r = b.run(env, args, script)
    assert r.returncode == 2, (r.returncode, r.stderr, r.stdout[-300:])
    assert want in r.stderr, (want, r.stderr)
    assert not (b.stub / "sbatch.log").exists() and not (b.stub / "scontrol.log").exists() and not b.base.exists()
    return r


def test_refuses_an_existing_output_directory_marker_or_earlier_launch(box):
    for x, want in (("main", "the output directory"), ("v3b_high", "the output directory"), ("s9", "the output directory"), ("arms", "exists (one launch only"), ("RUN_DONE", "exists (one launch only"),
                    ("LAUNCH.begin", "exists (one launch only"), ("LAUNCH.json", "exists (one launch only"), ("LAUNCH_FAILED", "exists (one launch only")):
        (box.base / x).mkdir(parents=True, exist_ok=True) if x in ALL_ROOTS or x == "arms" else (box.base.mkdir(parents=True, exist_ok=True), (box.base / x).write_text("x"))
        r = box.run()
        assert r.returncode == 2 and want in r.stderr and not (box.stub / "sbatch.log").exists(), (x, r.stderr)
        shutil.rmtree(box.base)
    assert box.run({"DRYRUN": "1"}).returncode == 0


def test_refuses_an_existing_replay_directory_before_anything_is_submitted(box):
    """Decision A2: the replay (frz_c2_tv_submit.sh) writes to <dir of BASE>/tv/<root> and refuses, with exit 3, a directory that exists; that has to be found BEFORE the first submission (found in the middle,
    the launch would be cancelled half way)."""
    tv = box.S / "frozen2" / "tv"
    for name in ("main", "rep2", "rep3", "v3b_nom", "v3b_high"):                                       # the roots that get a replay
        (tv / name).mkdir(parents=True)
        r = refuse(box, f"the replay directory {tv / name} exists")
        assert "before the first submission" in r.stderr and box.run({"DRYRUN": "1"}).returncode == 2   # the dry run refuses it too
        shutil.rmtree(tv)
    tv.mkdir(parents=True)
    (tv / "main").write_text("a file of that name")                                                    # a file counts as well
    refuse(box, "the replay directory")
    shutil.rmtree(tv)
    for name in ("s9",):                                                                      # no replay on these roots: their tv directories do not stop the launch
        (tv / name).mkdir(parents=True)
    assert box.run({"DRYRUN": "1"}).returncode == 0
    (tv / "main").mkdir()
    assert box.run({"DRYRUN": "1", "HOOKS": "none"}).returncode == 0                                   # HOOKS=none runs no replay
    assert box.run({"DRYRUN": "1", "CONFIG": "rehearsal", "HOOKS": "all"}).returncode == 0            # the rehearsal looks beside ITS base: <S>/frozen2/rehearsal/tv
    (box.S / "frozen2" / "rehearsal" / "tv" / "rep2").mkdir(parents=True)
    r = box.run({"DRYRUN": "1", "CONFIG": "rehearsal", "HOOKS": "all"})
    assert r.returncode == 2 and f"the replay directory {box.S / 'frozen2' / 'rehearsal' / 'tv' / 'rep2'} exists" in r.stderr
    assert box.run({"DRYRUN": "1", "HOOKS": "all"}).returncode == 2                                    # the real tv/main is still there
    assert not (box.stub / "sbatch.log").exists() and not box.base.exists()


def test_the_replay_script_refuses_the_very_directory_the_launcher_refuses(box):
    """The launcher's up-front refusal is only worth something while it looks where the REAL replay script looks: the real frz_c2_tv_submit.sh, run on a sandbox root, refuses (exit 3) exactly <dir of BASE>/tv/<root>."""
    sb = box.code / "scripts" / "bouchet"
    place(sb / "frz_c2_tv_submit.sh", (SCR / "frz_c2_tv_submit.sh").read_text())
    place(sb / "frz_c2_tv.sbatch", "#!/bin/bash\n# stub of the replay job\n", 0o644)
    place(box.code / "pipeline" / "eval" / "c2_threevol.py", "# stub of the replay module\n", 0o644)
    place(box.base / "main" / "lists" / "T2.txt", "confirm\t/x/s1\n", 0o644)                         # the chain root of main exists
    args = ["bash", str(sb / "frz_c2_tv_submit.sh"), str(box.code), str(box.base / "main"), "main", str(box.sealdir / "SEAL2.json"), "none"]
    env = {**box.env, "DRYRUN": "1"}
    tv = box.S / "frozen2" / "tv" / "main"
    r = subprocess.run(args, env=env, capture_output=True, text=True)
    assert r.returncode == 0 and not tv.exists(), (r.returncode, r.stderr)                             # without the directory it goes on (the dry run prints its two sbatch lines)
    tv.mkdir(parents=True)
    r = subprocess.run(args, env=env, capture_output=True, text=True)
    assert r.returncode == 3 and f"{tv} exists: one run per root" in r.stderr, (r.returncode, r.stderr)
    shutil.rmtree(box.S / "frozen2" / "tv")
    (box.S / "frozen2" / "tv" / "elsewhere").mkdir(parents=True)                                       # a directory of another name does not stop it
    assert subprocess.run(args, env=env, capture_output=True, text=True).returncode == 0


def test_refuses_a_missing_or_incomplete_seal(box):
    for f in ("SEAL2.json", "META.json", "SEAL2.flat", "SEAL2.files.sha256", "SEAL2.json.sha256", "SEAL2.absent"):
        p = box.sealdir / f
        keep = p.read_bytes()
        p.unlink()
        r = box.run()
        assert r.returncode == 2 and "is missing" in r.stderr and f in r.stderr, (f, r.stderr)
        p.write_bytes(keep)
    p = box.sealdir / "SEAL2.flat"
    keep = p.read_bytes()
    p.write_bytes(b"")
    assert box.run().returncode == 2
    p.write_bytes(keep)
    assert box.run({"DRYRUN": "1"}).returncode == 0 and not box.base.exists()


def test_refuses_a_list_whose_hash_differs(box):
    for root in ("main", "rep3", "v3b_high"):
        f = box.sealdir / "lists" / root / "T2.txt"
        keep = f.read_bytes()
        f.write_bytes(keep + b"confirm\t/x/s999999\n")
        r = box.run()
        assert r.returncode == 2 and f"does not hash to the sealed list {root}/T2" in r.stderr, (root, r.stderr)
        f.write_bytes(keep)
    f = box.sealdir / "s9seal" / "lists" / "main" / "T0.txt"
    keep = f.read_bytes()
    f.write_bytes(keep + b"x\n")
    assert "does not hash to the sealed list s9/T0" in box.run().stderr
    f.write_bytes(keep)
    (box.sealdir / "lists" / "rep2" / "T0.txt").write_bytes(b"")
    assert "is empty" in box.run().stderr
    assert not (box.stub / "sbatch.log").exists() and not box.base.exists()


def test_refuses_meta_companion_and_seal_file_that_differ(box):
    m = box.sealdir / "META.json"
    keep = m.read_bytes()
    m.write_bytes(keep + b" ")
    assert "META.json does not hash to the sealed value" in box.run().stderr
    m.write_bytes(keep)
    m = box.sealdir / "s9seal" / "META.json"
    keep = m.read_bytes()
    m.write_bytes(keep + b" ")
    assert "the companion META.json does not hash to the sealed value" in box.run().stderr
    m.write_bytes(keep)
    c = box.sealdir / "s9seal" / "SEAL2_S9.json"
    keep = c.read_bytes()
    c.write_bytes(keep + b" ")
    assert "does not hash to the value in SEAL2.flat" in box.run().stderr
    c.write_bytes(keep)
    s = box.sealdir / "SEAL2.json"
    keep = s.read_bytes()
    s.write_bytes(keep + b" ")
    assert "SEAL2.json does not hash to SEAL2.json.sha256" in box.run().stderr
    s.write_bytes(keep)
    f = box.sealdir / "SEAL2.flat"
    keep = f.read_text()
    f.write_text(keep.replace("schema c2_seal/1", "schema c2_seal/2"))
    assert "unknown schema" in box.run().stderr
    f.write_text(keep)
    assert not (box.stub / "sbatch.log").exists() and box.run({"DRYRUN": "1"}).returncode == 0


def test_refuses_a_code_dir_that_differs_from_the_seal_or_from_the_confirm1_record(box):
    p = box.code / "pipeline" / "eval" / "m.py"
    keep = p.read_text()
    p.unlink()
    p.write_text("m = 2\n")
    assert "the code dir differs from the files of SEAL2" in box.run().stderr
    p.unlink()
    p.write_text(keep)
    q = box.code / "data" / "c1" / "f7.txt"
    keepq = q.read_text()
    q.unlink()
    q.write_text("changed\n")
    r = box.run()
    assert r.returncode == 2 and "differs from the files of SEAL2" in r.stderr                                           # the same file is in SEAL2's data tree
    h = box.code / "SEAL1_HASHES.txt"
    keeph = h.read_text()
    h.unlink()
    h.write_text(keeph.replace(K.FS.sha256_file(box.code / "data/c1/f8.txt"), "0" * 64))
    q.unlink()
    q.write_text(keepq)
    assert "the code dir differs from the 810 files of the CONFIRM-1 seal" in box.run().stderr
    h.unlink()
    h.write_text("\n".join(keeph.splitlines()[:-1]) + "\n")
    assert "the CONFIRM-1 record does not hold 810 files" in box.run().stderr
    h.unlink()
    h.write_text(keeph)
    a = box.code / "SEAL1_ABSENT.txt"
    keepa = a.read_text()
    a.unlink()
    a.write_text(keepa + "pipeline/eval/m.py\n")
    assert "exists in the code dir but the CONFIRM-1 seal records it as absent" in box.run().stderr
    a.unlink()
    a.write_text(keepa)
    f = box.sealdir / "SEAL2.absent"
    keepf = f.read_text()
    f.write_text(keepf + "pipeline/eval/m.py\n")
    assert "exists in the code dir but the seal records it as absent" in box.run().stderr
    f.write_text(keepf)
    assert not (box.stub / "sbatch.log").exists() and box.run({"DRYRUN": "1"}).returncode == 0


def test_refuses_without_the_verification_records(box):
    for f, want in (("DEPLOY_VERIFY.txt", "seal verified (810 files)"), ("SEAL2_VERIFY.txt", "seal2 verified")):
        p = box.code / f
        keep = p.read_text()
        p.unlink()
        assert f in box.run().stderr and "is missing" in box.run().stderr
        p.write_text("1 mismatches\n")
        assert want in box.run().stderr
        p.write_text(keep)
    assert box.run({"DRYRUN": "1"}).returncode == 0


def test_refuses_a_commit_mismatch_a_forbidden_path_a_foreign_launcher_and_stray_variables(box, tmp_path):
    (box.code / "COMMIT").unlink()
    (box.code / "COMMIT").write_text("deadbeef\n")
    assert "the code dir holds commit 'deadbeef'" in box.run().stderr
    (box.code / "COMMIT").unlink()
    (box.code / "COMMIT").write_text("")
    assert "the code dir holds commit ''" in box.run().stderr
    (box.code / "COMMIT").unlink()
    (box.code / "COMMIT").write_text(T.COMMIT[:8] + "\n")
    for bad in ("frozen/confirm", "confirmcap", "seal2", "confirm2"):
        link = tmp_path / f"x_{bad.replace('/', '_')}"
        if "/" in bad:
            (tmp_path / "frozen").mkdir(exist_ok=True)
            link = tmp_path / "frozen" / "confirm_x" if bad == "frozen/confirm" else link
        link.symlink_to(box.code)
        assert "contains a substring the guards of the sealed trees refuse" in box.run(args=[str(link), str(box.sealdir)]).stderr, bad
    assert "contains a substring" in box.run({"BASE": str(tmp_path / "base_seal2")}).stderr
    assert "this script is not the copy inside" in box.run(script=SCR / "frz_c2_confirm.sh").stderr
    for v in ("FROM", "SCORE_ARGS", "NOORACLE", "AFTER", "ARMSET", "ROOTNAME", "VARIANT", "CAPS", "JOBPFX", "NSH", "CPU_TIME", "GPUA_TIME", "GPUB_TIME", "KFB_TIME", "TV_BASE", "TV_LOGS", "RERUN"):
        assert f"the environment variable {v} is set" in box.run({v: "x"}).stderr, v
    assert "CONFIG must be" in box.run({"CONFIG": "other"}).stdout and "HOOKS must be" in box.run({"HOOKS": "some"}).stdout
    assert not (box.stub / "sbatch.log").exists() and not box.base.exists()


def test_refuses_after_the_purge_date_and_when_the_pin_or_a_script_is_missing(box):
    assert "on or after 2027-01-02" in box.run({"C2_TODAY": "2027-01-02"}).stderr and "on or after 2027-01-02" in box.run({"C2_TODAY": "2028-05-01"}).stderr
    assert box.run({"C2_TODAY": "2027-01-01", "DRYRUN": "1"}).returncode == 0
    assert box.run({"C2_TODAY": "2030-01-01", "PURGE_DEADLINE": "none", "DRYRUN": "1"}).returncode == 0
    assert "sbatch --test-only refuses the GPU partition gpu_h200" in box.run({"STUB_TESTONLY_FAIL": "1"}).stderr
    assert not (box.stub / "sbatch.log").exists()
    assert box.run({"STUB_TESTONLY_FAIL": "1", "GPU_PART": "none"}).returncode == 0
    shutil.rmtree(box.base)
    shutil.rmtree(box.stub)
    for f in ("frz_c2_tv_submit.sh", "frz_c2_arms.sbatch", "frz_c2_done.sh", "frz_gpu.sbatch"):
        p = box.code / "scripts" / "bouchet" / f
        keep = p.read_bytes()
        p.unlink()
        r = box.run({"DRYRUN": "1"})
        assert r.returncode == 2 and ("is missing" in r.stderr and f in r.stderr or "differs from the files of SEAL2" in r.stderr), (f, r.stderr)        # a sealed script that is gone is caught by the seal first
        p.write_bytes(keep)


def test_a_second_launch_is_refused_after_a_complete_one(box):
    assert box.run().returncode == 0
    n = len(box.calls())
    r = box.run()
    assert r.returncode == 2 and "the output directory" in r.stderr and len(box.calls()) == n
    r = box.run({"DRYRUN": "1"})
    assert r.returncode == 2


def test_two_launches_that_pass_the_pre_flight_together_cannot_both_begin(box):
    """The existence check of LAUNCH.begin is made long before the file is written; only the noclobber redirection of the write decides a RACE.  A stub `date` plays the other launch: when the launcher asks for the
    time to write LAUNCH.begin (`date -Is`, expanded by bash BEFORE it opens the redirection) the stub creates the file first."""
    race = box.base / "LAUNCH.begin"
    place(box.bin / "date", f'#!/bin/bash\nif [ "$1" = -Is ] && [ ! -e "{race}" ]; then mkdir -p "{race.parent}"; echo "the other launch" > "{race}"; fi\nexec {shutil.which("date")} "$@"\n')
    r = box.run()
    assert r.returncode == 2 and "LAUNCH.begin exists (a launch is under way or was made)" in r.stderr, (r.returncode, r.stderr)
    assert race.read_text() == "the other launch\n"                                                    # the file of the other launch is not overwritten
    assert not (box.stub / "sbatch.log").exists() and not (box.stub / "scontrol.log").exists() and not (box.base / "LAUNCH.json").exists()
    place(box.bin / "date", f'#!/bin/bash\nexec {shutil.which("date")} "$@"\n')                        # control: the same stub without the race lets the launch through
    shutil.rmtree(box.base)
    assert box.run().returncode == 0 and " code=" in (box.base / "LAUNCH.begin").read_text()


def test_a_failed_submission_cancels_everything_releases_nothing_and_leaves_the_markers(box):
    r = box.run({"STUB_FAIL_AT": "1020"})
    assert r.returncode == 1 and "FATAL" in r.stderr and "frz_all.sh failed" in r.stderr
    ids = [c["id"] for c in box.calls()]
    gate = ids[0]
    assert len(ids) == 19 and box.log("scontrol.log") == []
    cancelled = box.log("scancel.log")
    assert len(cancelled) == 1 and set(cancelled[0].split()) == set(ids) - {gate}              # every job but the gate, including the two jobs of the chain whose frz_all.sh failed half way
    assert gate not in cancelled[0].split() and "left held on purpose" in (box.base / "LAUNCH_FAILED").read_text()
    assert (box.base / "LAUNCH_FAILED").is_file() and (box.base / "main" / "RUN_MARKER").is_file() and not (box.base / "LAUNCH.json").exists()
    assert box.run().returncode == 2                                                                                  # a failed launch is not repeated silently


def test_a_failed_replay_submission_cancels_everything_too(box):
    r = box.run({"STUB_TV_FAIL": "rep3"})
    assert r.returncode == 1 and "the replay submission failed for the root rep3" in r.stderr
    ids = [c["id"] for c in box.calls()]
    assert box.log("scontrol.log") == [] and len(box.log("scancel.log")) == 1 and set(box.log("scancel.log")[0].split()) == set(ids) - {ids[0]}
    assert not [c for c in box.calls() if c["argv"].endswith("frz_c2_arms.sbatch")] and not [c for c in box.calls() if c["name"] == "fz2_done"]


def test_a_failed_arm_scorer_or_marker_submission_cancels_everything(box):
    n_before_arms = 1 + 46 + 5
    r = box.run({"STUB_FAIL_AT": str(1000 + n_before_arms + 1)})
    assert r.returncode == 1 and "the arm scorer could not be submitted" in r.stderr and box.log("scontrol.log") == [] and len(box.log("scancel.log")) == 1
    shutil.rmtree(box.base)
    shutil.rmtree(box.stub)
    r = box.run({"STUB_FAIL_AT": str(1000 + n_before_arms + 2)})
    assert r.returncode == 1 and "the marker job could not be submitted" in r.stderr and box.log("scontrol.log") == []


def test_the_gate_stays_held_when_it_cannot_be_released(box):
    place(box.bin / "scontrol", '#!/bin/bash\necho "$*" >> "$STUB_DIR/scontrol.log"\nexit 1\n')
    r = box.run()
    assert r.returncode == 1 and "the jobs stay HELD" in r.stderr and "scontrol release" in r.stderr and (box.base / "LAUNCH.json").is_file()


# ------------------------------------------------------------------------------------------------------------------------------ the shim, the marker job
def shim_run(tmp_path, args, **env):
    real = tmp_path / "real_sbatch"
    place(real, '#!/bin/bash\necho "$@" >> "$REAL_LOG"\n')
    e = {**os.environ, "REAL_LOG": str(tmp_path / "real.log"), "C2_REAL_SBATCH": str(real), **env}
    r = subprocess.run(["bash", str(SCR / "frz_c2_sbatch_shim.sh"), *args], env=e, capture_output=True, text=True)
    log = tmp_path / "real.log"
    return r, (log.read_text().splitlines() if log.exists() else [])


def test_shim_pins_only_frz_gpu_submissions(tmp_path):
    r, log = shim_run(tmp_path, ["--parsable", "--export=ALL", "--dependency=afterany:5", "--time=10:00:00", "--job-name=x_gpu_a", "/c/scripts/bouchet/frz_gpu.sbatch"], C2_GPU_PART="gpu_h200", C2_SHIM_LOG=str(tmp_path / "pin.log"))
    assert r.returncode == 0 and log == ["--partition=gpu_h200 --parsable --export=ALL --dependency=afterany:5 --time=10:00:00 --job-name=x_gpu_a /c/scripts/bouchet/frz_gpu.sbatch"]
    assert "pinned to gpu_h200" in (tmp_path / "pin.log").read_text()
    r, log = shim_run(tmp_path, ["--parsable", "--array=0-7", "/c/scripts/bouchet/frz_cpu.sbatch"], C2_GPU_PART="gpu_h200", C2_SHIM_LOG=str(tmp_path / "pin.log"))
    assert log[-1] == "--parsable --array=0-7 /c/scripts/bouchet/frz_cpu.sbatch" and len((tmp_path / "pin.log").read_text().splitlines()) == 1
    r, log = shim_run(tmp_path, ["--parsable", "--wrap", "frz_gpu.sbatch is only text here"], C2_GPU_PART="gpu_h200")
    assert log[-1] == "--parsable --wrap frz_gpu.sbatch is only text here"
    r, log = shim_run(tmp_path, ["--parsable", "--partition=day", "/c/scripts/bouchet/frz_score.sbatch"], C2_GPU_PART="gpu_h200")
    assert log[-1] == "--parsable --partition=day /c/scripts/bouchet/frz_score.sbatch"


def test_shim_without_a_partition_or_with_none_changes_nothing_and_needs_the_real_sbatch(tmp_path):
    for part in ({}, {"C2_GPU_PART": ""}, {"C2_GPU_PART": "none"}):
        r, log = shim_run(tmp_path, ["--parsable", "/c/scripts/bouchet/frz_gpu.sbatch"], **part)
        assert r.returncode == 0 and log[-1] == "--parsable /c/scripts/bouchet/frz_gpu.sbatch"
    e = {k: v for k, v in os.environ.items() if k != "C2_REAL_SBATCH"}
    r = subprocess.run(["bash", str(SCR / "frz_c2_sbatch_shim.sh"), "x"], env=e, capture_output=True, text=True)
    assert r.returncode != 0 and "C2_REAL_SBATCH" in r.stderr


def done_run(tmp_path, table: str, part=None, twice=False):
    bindir = tmp_path / "bin"
    place(bindir / "sacct", f'#!/bin/bash\ncat <<\'EOT\'\n{table}EOT\n')
    base = tmp_path / "base"
    base.mkdir(exist_ok=True)
    e = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}"}
    if part is not None:
        e["C2_GPU_PART"] = part
    cmd = ["bash", str(SCR / "frz_c2_done.sh"), str(base), "1,2,3"]
    r = subprocess.run(cmd, env=e, capture_output=True, text=True)
    r2 = subprocess.run(cmd, env=e, capture_output=True, text=True) if twice else None
    return r, r2, base / "RUN_DONE"


OK_TABLE = "1|fz2m_verify|day|c01|COMPLETED|0:0|00:01:00|60|cpu=2\n2|fz2m_gpu_a|gpu_h200|gpu01|COMPLETED|0:0|01:00:00|3600|gres/gpu=1\n3|fz2m_kfb|gpu_h200|gpu02|COMPLETED|0:0|00:10:00|600|gres/gpu=1\n"


def test_marker_job_writes_run_done_with_the_pin_verdict(tmp_path):
    r, _, f = done_run(tmp_path / "a", OK_TABLE, "gpu_h200")
    first = f.read_text().splitlines()[0]
    assert r.returncode == 0 and "RESULT=ALL_COMPLETED jobs_not_completed=0" in first and "gpu_partitions=gpu_h200=2" in first and first.endswith("gpu_pin=gpu_h200:ok arms_release=none arms_release_log=none")
    assert len(f.read_text().splitlines()) == 4 and "fz2m_gpu_a|gpu_h200|gpu01" in f.read_text()
    r, _, f = done_run(tmp_path / "b", OK_TABLE.replace("gpu_h200|gpu02", "gpu_h100|gpu02"), "gpu_h200")
    assert f.read_text().splitlines()[0].endswith("gpu_pin=gpu_h200:VIOLATED arms_release=none arms_release_log=none") and "gpu_h100=1" in f.read_text().splitlines()[0]
    r, _, f = done_run(tmp_path / "c", OK_TABLE.replace("COMPLETED|0:0|00:10:00", "FAILED|1:0|00:10:00"), "none")
    first = f.read_text().splitlines()[0]
    assert "RESULT=NOT_ALL_COMPLETED jobs_not_completed=1" in first and first.endswith("gpu_pin=none:off arms_release=none arms_release_log=none")
    r, _, f = done_run(tmp_path / "d", OK_TABLE)
    assert f.read_text().splitlines()[0].endswith("gpu_pin=none:off arms_release=none arms_release_log=none")
    r, _, f = done_run(tmp_path / "e", "1|fz2m_verify|day|c01|COMPLETED|0:0|00:01:00|60|cpu=2\n", "gpu_h200")
    assert "gpu_partitions=none" in f.read_text().splitlines()[0] and f.read_text().splitlines()[0].endswith("gpu_pin=gpu_h200:ok arms_release=none arms_release_log=none")


def test_marker_job_never_overwrites_run_done(tmp_path):
    r, r2, f = done_run(tmp_path, OK_TABLE, "gpu_h200", twice=True)
    assert r.returncode == 0 and r2.returncode == 1 and "RUN_DONE exists" in r2.stderr and f.read_text().count("RESULT=") == 1


# ------------------------------------------------------------------------------------------------------------------------------ deploy and seal scripts (ssh replaced by `bash -c`)
def git_head() -> str:
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def deploy_env(tmp: Path, **kw):
    S, P = tmp / "S", tmp / "P"
    (P / "volseg" / "code_9e778e70").mkdir(parents=True)
    shutil.copytree(REPO / "data", P / "volseg" / "code_9e778e70" / "data", ignore=shutil.ignore_patterns("*.zip"), copy_function=os.link) if (REPO / "data").is_dir() else None
    bindir = tmp / "bin"
    place(bindir / "sbatch", STUB_SBATCH)
    home = tmp / "home"
    home.mkdir()
    return {**os.environ, "S": str(S), "P": str(P), "C2_SSH": "bash -c", "HOME": str(home), "PATH": f"{bindir}:{os.environ['PATH']}", "STUB_DIR": str(tmp / "stub"), **kw}, S


def run_script(name, args, env, cwd=REPO):
    return subprocess.run(["bash", str(SCR / name), *args], env=env, capture_output=True, text=True, cwd=str(cwd))


def test_deploy_script_refuses_head_branch_names_and_short_shas(tmp_path):
    env, S = deploy_env(tmp_path)
    for bad in ("HEAD", "main", "worktree-state-of-work-and-fixes", "abc", "HEAD~1", "zzzzzzzz"):
        r = run_script("frz_c2_deploy.sh", [bad], env)
        assert r.returncode == 2 and "hexadecimal sha" in r.stdout, bad
    assert not (S / "frozen2").exists()


def test_deploy_and_seal_scripts_make_no_ssh_call_without_the_socket(tmp_path):
    env, S = deploy_env(tmp_path)
    env.pop("C2_SSH")
    sha = git_head()
    for name, args in (("frz_c2_deploy.sh", [sha]), ("frz_c2_seal.sh", [sha, "rehearsal"]), ("frz_c2_seal.sh", ["--fetch", "real"])):
        r = run_script(name, args, env)
        assert r.returncode == 3 and "no ssh socket" in r.stdout and "no cluster call is made" in r.stdout, name
    assert not (S / "frozen2").exists()


def test_deploy_script_deploys_a_named_commit_and_the_810_files_verify_on_the_deployed_copy(tmp_path):
    if not (REPO / "data").is_dir():
        pytest.skip("no local data/ tree to play the volseg data copy")
    env, S = deploy_env(tmp_path)
    env["DEPLOY_PATHS"] = "pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/confirm/sealed/SEAL.json results/confirm2cap/lists"      # the pre-registration is not committed yet
    sha = git_head()
    diff = K.commit_diff(REPO / "results" / "confirm" / "sealed" / "SEAL.json", REPO, sha, allow=["docs/CONFIRM_PREREG.md", "docs/FROZEN_CONFIG.md"])["different"]
    if any("/tests/" not in d for d in diff):
        pytest.skip(f"a sealed non-test file differs at HEAD: {diff[:3]}")
    if diff:                                                                                       # sealed test files were edited ("test hygiene" commit): without the overlay the deployment refuses
        r0 = run_script("frz_c2_deploy.sh", [sha], env, cwd=REPO)
        assert r0.returncode == 2 and "sealed TEST files of the CONFIRM-1 seal differ" in r0.stdout and not (S / "frozen2").exists()
        env["OVERLAY_SEALED_TESTS"] = "1"
    r = run_script("frz_c2_deploy.sh", [sha], env, cwd=REPO)
    assert r.returncode == 0, r.stdout[-600:] + r.stderr[-600:]
    code = S / "frozen2" / f"code_{sha[:8]}"
    assert "SEAL1 VERIFIED (sha256sum on the login node): 810 files" in r.stdout and r.stdout.strip().splitlines()[-1] == str(code) and (not diff or f"OVERLAY: {len(diff) - 0} sealed test files" in r.stdout)
    assert (code / "COMMIT").read_text().strip() == sha[:8] and (code / "COMMIT_FULL").read_text().strip() == sha
    assert len((code / "SEAL1_HASHES.txt").read_text().splitlines()) == 808 and (code / "SEAL1_ABSENT.txt").read_text().split() == ["data/densities.csv", "data/name_overrides.csv"]
    assert (code / "pipeline" / "eval" / "frozen_seal.py").is_file() and (code / "scripts" / "bouchet" / "frz_all.sh").is_file() and (code / "docs" / "CONFIRM_PREREG.md").is_file()
    assert (code / "results" / "confirm" / "sealed" / "SEAL.json").is_file()
    sb = [ln for ln in (tmp_path / "stub" / "sbatch.log").read_text().splitlines()]
    assert len(sb) == 1 and "--job-name=fz2_verify" in sb[0] and "frozen_config verify" in sb[0] and "DEPLOY_VERIFY.txt" in sb[0] and "frozen_seal verify" not in sb[0]
    r2 = run_script("frz_c2_deploy.sh", [sha], env, cwd=REPO)                                               # a deployment is never overwritten
    assert r2.returncode != 0 and (code / "COMMIT").is_file()
    sd = tmp_path / "sealed_x"
    r3 = run_script("frz_c2_deploy.sh", [sha, str(sd)], {**env, "VERIFY_SEAL2": "1"}, cwd=REPO)
    assert r3.returncode == 0
    last = (tmp_path / "stub" / "sbatch.log").read_text().splitlines()[-1]
    assert "fz2_verify2" in last and f"frozen_seal verify {sd}/SEAL2.json --code {code} --lists-dir {sd}/lists --meta {sd}/META.json" in last and f"eval.c2_seal verify {sd}/SEAL2.json" in last and "SEAL2_VERIFY.txt" in last


def test_deploy_script_reports_a_mismatch_of_the_810_files(tmp_path):
    env, S = deploy_env(tmp_path)
    sha = git_head()
    r = run_script("frz_c2_deploy.sh", [sha], {**env, "OVERLAY_SEALED_TESTS": "1", "DEPLOY_PATHS": "results/heat/names/frozen.json results/frozen/model_hashes.txt results/confirm/sealed/SEAL.json"}, cwd=REPO)
    assert r.returncode == 1 and "SEAL1 MISMATCH on the login node" in r.stdout and "SEAL1 VERIFIED" not in r.stdout
    assert not (tmp_path / "stub" / "sbatch.log").exists()                                                 # no verification job is submitted for a deployment that failed the first check


def test_seal_script_builds_the_arguments_of_both_presets(tmp_path):
    env, S = deploy_env(tmp_path)
    rec = tmp_path / "rec"
    place(tmp_path / "fakessh", f'#!/bin/bash\necho "$1" >> {rec}\n')
    env["C2_SSH"] = f"bash {tmp_path / 'fakessh'}"
    sha = git_head()
    r = run_script("frz_c2_seal.sh", [sha], {**env, "EXTRA_SEAL": "results/x/prior.csv results/x/answers.jsonl", "EXTRA_ABS": "mirror=/m/sha256_cluster.txt"})
    assert r.returncode == 0, r.stdout + r.stderr
    real = rec.read_text().splitlines()[-1]
    code = f"{S}/frozen2/code_{sha[:8]}"
    for want in (f"--ids {code}/results/confirm2cap/lists/confirm2_plates_primary.txt", f"--stock-root {S}/seal2/ng/gen/scans", f"--t2-root {S}/seal2/T2/scans", f"--rep-root rep2={S}/seal2/rep2/scans", f"--rep-root rep3={S}/seal2/rep3/scans",
                 f"--rep-ok rep2={code}/results/confirm2cap/lists/confirm2_rep2_ok.txt", f"--var-root {S}/seal2/var", f"--qa-dir {S}/seal2/qa", f"--qa-rep-dir {S}/seal2/qa_rep", "--sset confirm", "--min-n 100", "--sid-range 996000:998000",
                 "--require-roots main,rep2,rep3,v3b_nom,v3b_high,s9", "--extra docs/CONFIRM2_PREREG.md", "--extra results/confirm2cap/lists", *DOC_EXTRAS,
                 "--extra results/x/prior.csv", "--extra results/x/answers.jsonl", "--extra-abs mirror=/m/sha256_cluster.txt", f"--commit {sha}", "--workers 16", f"OUT={S}/frozen2/sealed", "frz_c2_seal.sbatch"):
        assert want in real, want
    assert "--allow-underpowered" not in real and "--forbid-paths" not in real and "--no-s9" not in real and "rehearsal" not in real
    assert "test -f " + code + "/COMMIT" in real
    r = run_script("frz_c2_seal.sh", [sha, "rehearsal"], env)
    reh = rec.read_text().splitlines()[-1]
    for want in (f"--ids {code}/results/valcap/val_plates_both.txt", f"--stock-root {S}/nightgen2/gen/scans", f"--t2-root {S}/valcap/T2/scans", f"--rep-root rep2={S}/valrep/rep2/scans", f"--qa-dir {S}/valcap/qa", f"--qa-rep-dir {S}/valrep/qa",
                 "--sset val", "--allow-underpowered", "--allow-partial-repeats", "--no-s9", "--forbid-paths seal2,confirm2", "--require-roots main,rep2,rep3", "--extra docs/CONFIRM2_PREREG.md", "--extra results/valcap/val_plates_both.txt", *DOC_EXTRAS, f"OUT={S}/frozen2/rehearsal/sealed", f"--commit {sha}"):
        assert want in reh, want
    assert "seal2" not in reh.replace("--forbid-paths seal2,confirm2", "") and "e2only" not in real and "e2only" not in reh
    r = run_script("frz_c2_seal.sh", [sha, "other"], env)
    assert r.returncode == 2 and "PRESET must be" in r.stdout
    r = run_script("frz_c2_seal.sh", ["HEAD", "real"], env)
    assert r.returncode == 2 and "hexadecimal sha" in r.stdout


def test_seal_script_fetch_copies_only_the_small_outputs(tmp_path):
    env, S = deploy_env(tmp_path)
    out = S / "frozen2" / "rehearsal" / "sealed"
    (out / "lists" / "main").mkdir(parents=True)
    (out / "s9seal").mkdir()
    (out / "derived" / "T2" / "s1").mkdir(parents=True)
    for f in ("SEAL2.json", "META.json", "CHECK.json", "SEAL2.flat", "SEAL2.files.sha256", "SEAL2.absent", "SEAL2.json.sha256", "lists/main/T0.txt", "s9seal/META.json"):
        (out / f).write_text("x")
    (out / "derived" / "T2" / "s1" / "big.bin").write_text("y")
    dest = tmp_path / "dest"
    r = run_script("frz_c2_seal.sh", ["--fetch", "rehearsal", str(dest)], env)
    assert r.returncode == 0, r.stderr
    got = sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file())
    assert "SEAL2.json" in got and "lists/main/T0.txt" in got and "s9seal/META.json" in got and not [g for g in got if g.startswith("derived")]
    shutil.rmtree(out / "s9seal")                                                                            # a seal without the s9 root (the rehearsal) has no companion directory
    dest2 = tmp_path / "dest2"
    r = run_script("frz_c2_seal.sh", ["--fetch", "rehearsal", str(dest2)], env)
    assert r.returncode == 0, r.stderr
    assert (dest2 / "SEAL2.json").is_file() and not (dest2 / "s9seal").exists()
    assert run_script("frz_c2_seal.sh", ["--fetch", "rehearsal"], env).returncode != 0                      # the rehearsal needs an explicit local directory


# ------------------------------------------------------------------------------------------------------------------------------ the pre-commit guard script
def test_c2_seal_check_script(tmp_path):
    s1, s2 = tmp_path / "S1.json", tmp_path / "S2.json"
    s1.write_text(json.dumps({"files": {"pipeline/eval/frozen_seal.py": "1" * 64}}))
    s2.write_text(json.dumps({"files": {"docs/CONFIRM2_PREREG.md": "2" * 64, "results/confirm2cap/lists/a.txt": "3" * 64}}))
    guard = REPO / "scripts" / "c2_seal_check.py"

    def g(*a):
        return subprocess.run(["python3", str(guard), *a], capture_output=True, text=True, cwd=str(REPO))
    r = g("--seal", str(s1), "--seal", str(s2), "docs/CONFIRM2_PREREG.md", "docs/other.md")
    assert r.returncode == 1 and "IN THE SEAL (S2.json): docs/CONFIRM2_PREREG.md" in r.stdout and "docs/other.md" not in r.stdout.split("checked")[0]
    r = g("--seal", str(s1), "--seal", str(s2), "pipeline/eval/c2_seal.py", "scripts/c2_seal_check.py")
    assert r.returncode == 0 and "none of them is sealed" in r.stdout
    r = g("--seal", str(s2), "results/confirm2cap/lists")
    assert r.returncode == 0 or "IN THE SEAL" in r.stdout                                                   # a directory is expanded to its files
    r = g("pipeline/eval/frozen_seal.py")
    assert r.returncode == 1 and "IN THE SEAL (SEAL.json): pipeline/eval/frozen_seal.py" in r.stdout and "810 sealed files" in r.stdout
    r = g("pipeline/eval/c2_seal.py", "pipeline/tests/test_c2_seal.py", "scripts/bouchet/frz_c2_confirm.sh")
    assert r.returncode == 0
    assert g().returncode == 2 and g("--seal").returncode == 2 and g("--seal", str(tmp_path / "nope.json"), "x").returncode != 0


# ------------------------------------------------------------------------------------------------------------------------------ version 3: registered roots only, once markers, the arm scorer's contract, no re-run by the launcher
def refused_with(box, text, **env):
    r = box.run({"DRYRUN": "1", **env})
    assert r.returncode == 2 and text in r.stderr, (r.returncode, r.stderr[-300:])
    return r


def test_the_launcher_names_no_root_outside_the_registered_ones():
    text = (SCR / "frz_c2_confirm.sh").read_text()
    names = re.findall(r'^\s+"chain\|([a-z0-9_]+)\|', text, re.M)
    assert sorted(set(names)) == sorted(ALL_ROOTS) and "e2only" not in text


def test_refuses_a_seal_that_holds_a_root_outside_the_registered_ones(box):
    f = box.sealdir / "SEAL2.flat"
    f.write_text(f.read_text() + "list e2only T0 " + "0" * 64 + "\n")
    refused_with(box, "not one of the registered roots")
    assert not box.base.exists()


def test_refuses_when_a_replay_marker_or_the_arm_scorers_marker_exists(box):
    tv = box.base.parent / "tv"
    tv.mkdir(parents=True)
    (tv / "main.ONCE").write_text("FIRST x\n")                                  # the replay directory is gone, its marker is not
    refused_with(box, "the replay marker")
    (tv / "main.ONCE").unlink()
    box.base.mkdir(parents=True)
    (box.base / "ARMS.ONCE").write_text("FIRST x\n")
    refused_with(box, "ARMS.ONCE exists")


@pytest.mark.parametrize("script", ["#!/bin/bash\n# no marker, no helper\n", '. "$CODE/scripts/bouchet/frz_c2_once.sh"\n# the helper but not the marker\n'])
def test_refuses_an_arm_scorer_script_that_does_not_take_the_marker(template, tmp_path, script):
    refused_with(Box(template, tmp_path, extra_scripts={"frz_c2_arms.sbatch": script}), "does not use frz_c2_once.sh and the marker ARMS.ONCE")


def test_refuses_when_the_once_rules_file_is_missing(template, tmp_path):
    refused_with(Box(template, tmp_path, no_once=True), "frz_c2_once.sh is missing")


@pytest.mark.parametrize("var", ["RERUN", "RERUN_JOB", "RERUN_LOG", "ARMS_RERUN", "ARMS_RERUN_JOB", "ARMS_RERUN_LOG"])
def test_the_launcher_never_starts_a_rerun(box, var):
    refused_with(box, f"the environment variable {var} is set", **{var: "1"})
    assert not box.base.exists()


def test_the_launchers_own_output_and_the_marker_jobs_record_pass_the_log_audit(box):
    from tools import c2_log_audit as A
    r = box.run()
    assert r.returncode == 0, r.stderr
    texts = [r.stdout, r.stderr, (box.base / "launch.log").read_text(), (box.base / "LAUNCH.json").read_text(), box.run({"DRYRUN": "1", "BASE": str(box.base.parent / "other")}).stdout]
    place(box.bin / "sacct", '#!/bin/bash\necho "1001|fz2_gate|day|node01|COMPLETED|0:0|00:00:01|1|billing=1,cpu=1,mem=1G,node=1"\necho "1002|fz2m_verify|day|node02|FAILED|1:0|00:00:09|9|billing=1,cpu=2,mem=8G,node=1"\n', 0o755)
    d = box.base / "doneprobe"
    d.mkdir(parents=True)
    rr = subprocess.run(["bash", str(box.code / "scripts" / "bouchet" / "frz_c2_done.sh"), str(d), "1001,1002"], env=box.env, capture_output=True, text=True)
    assert rr.returncode == 0, rr.stderr
    texts += [(d / "RUN_DONE").read_text(), rr.stdout, rr.stderr]
    assert "NOT_ALL_COMPLETED" in texts[-3]
    for x in texts:
        assert A.audit_text(x, ["rice", "salad"]) == []


# ------------------------------------------------------------------------------------------------------------------------------ version 4: the gate job (8.3), the second issue (RELAUNCH), the stage-2 lock
def launched(box: Box) -> dict:
    r = box.run()
    assert r.returncode == 0, r.stderr + r.stdout
    main_last = (box.base / "main" / "LAST_JOB").read_text().strip()
    (box.stub / "extra_queue.txt").write_text(f"1999|frz_c2_tv_run_main|PENDING|afterany:{main_last}(unfulfilled)\n")       # a replay array: the launcher never lists it, it waits for a chain job
    return json.loads((box.base / "LAUNCH.json").read_text())


def run_gate(box: Box, lj: dict, **over):
    gb = box.tmp / "gbin"
    place(gb / "squeue", STUB_SQUEUE4)
    place(gb / "scancel", STUB_SCANCEL)
    e = {**box.env, "PATH": f"{gb}:{box.env['PATH']}", "CODE": str(box.code), "BASE": str(box.base), "SEAL": str(box.sealdir / "SEAL2.json"), "SLURM_JOB_ID": lj["gate"], "SLURM_JOB_NAME": "fz2_gate",
         "C2_GATE_NO_CONDA": "1", "C2_GATE_PYTHON": sys.executable, "C2_GATE_MODULE_DIR": str(REPO / "pipeline"), "C2_FREEZE_CMD": f"cat {box.tmp / 'freeze.txt'}", "C2_GATE_SLEEP": "0", **over}
    return subprocess.run(["bash", str(box.code / "scripts" / "bouchet" / "frz_c2_gate.sbatch")], env=e, capture_output=True, text=True, cwd=str(box.tmp), timeout=120)


def behind_the_gate(lj: dict) -> set:
    return (set(lj["all_jobs"].split()) - {lj["gate"], lj["marker"]}) | {"1999"}


def test_the_gate_job_passes_when_the_weights_and_the_environment_are_the_sealed_ones(box):
    lj = launched(box)
    r = run_gate(box, lj)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "GATE CHECK PASS" in r.stdout and "env verified (2 weight files" in r.stdout and not (box.stub / "scancel.ids").exists() and not (box.base / "GATE_CANCELLED").exists() and not box.log("scontrol.log")[1:]
    rec, env = (json.loads((box.base / n).read_text()) for n in ("GATE_CHECK.json", "GATE_ENV_CHECK.json"))
    assert rec["outcome"] == "PASS" and rec["rc"] == 0 and rec["gate_job"] == lj["gate"] and rec["seal_sha256"] == K.FS.sha256_file(box.sealdir / "SEAL2.json") and rec["cancelled"] == "" and rec["uncancelled"] == ""
    assert env["outcome"] == "PASS" and env["n_weight_files"] == 2 and env["weight_bytes"] > 0 and env["problems"] == [] and env["n_packages_found"] == 2 and env["env_record_sha256_sealed"] == K.FS.sha256_file(box.env_rec)


def seal_without_record(box, lj):
    d = json.loads((box.sealdir / "SEAL2.json").read_text())
    d["env_record_sha256"] = None
    (box.tmp / "SEAL2_norecord.json").write_text(json.dumps(d))
    return {"SEAL": str(box.tmp / "SEAL2_norecord.json")}


def alter_record(box, lj):
    p = box.sealdir / "ENV_RECORD.json"
    p.write_text(p.read_text() + " ")


GATE_FAILS = [("a weight file differs", lambda b, lj: (b.wts / "a.bin").write_bytes((b.wts / "a.bin").read_bytes() + b"x"), 5, "weight file changed"),
              ("a weight file is missing", lambda b, lj: (b.wts / "b.bin").unlink(), 5, "weight file missing now"),
              ("the package list differs", lambda b, lj: (b.tmp / "freeze.txt").write_text("pkg-a==1.0\npkg-b==2.1\n"), 5, "package new now: pkg-b==2.1"),
              ("the record is missing", lambda b, lj: (b.sealdir / "ENV_RECORD.json").unlink(), 5, "ENV_RECORD.json is missing"),
              ("the record was altered", alter_record, 5, "does not hash to env_record_sha256"),
              ("the seal holds no record", seal_without_record, 5, "holds no env_record_sha256"),
              ("python fails", lambda b, lj: {"C2_GATE_PYTHON": "false"}, 6, "could not be completed")]


@pytest.mark.parametrize("what,change,rc,text", GATE_FAILS, ids=[x[0] for x in GATE_FAILS])
def test_the_gate_job_cancels_the_whole_launch_on_any_difference_or_failure(box, what, change, rc, text):
    lj = launched(box)
    over = change(box, lj)
    r = run_gate(box, lj, **(over if isinstance(over, dict) else {}))
    assert r.returncode == rc, (r.returncode, r.stdout[-400:], r.stderr[-300:])
    assert f"GATE CHECK FAIL (exit {rc})" in r.stdout and text in r.stdout and "cancelled: " in r.stdout
    gone = set((box.stub / "scancel.ids").read_text().split())
    assert gone == behind_the_gate(lj) and lj["gate"] not in gone and lj["marker"] not in gone               # everything behind the gate, the unlisted replay array too; never the gate or the marker job
    rec = json.loads((box.base / "GATE_CHECK.json").read_text())
    assert rec["outcome"] == "FAIL" and rec["rc"] == rc and set(rec["cancelled"].split()) == gone and rec["uncancelled"] == "" and text in rec["reason"] + r.stdout
    assert (box.base / "GATE_CANCELLED").read_text().startswith("20") and not [ln for ln in box.log("scontrol.log") if ln.startswith("hold")]
    if what != "python fails":
        assert json.loads((box.base / "GATE_ENV_CHECK.json").read_text())["outcome"] == "FAIL"


def test_a_signal_during_the_check_still_cancels_the_launch(box):
    lj = launched(box)
    place(box.tmp / "sigpy", '#!/bin/bash\n[ "$1" = -V ] && { echo "Python 3.12.0"; exit 0; }\nkill -TERM $PPID\nsleep 3\n')
    r = run_gate(box, lj, C2_GATE_PYTHON=str(box.tmp / "sigpy"))
    assert r.returncode == 6 and "GATE CHECK FAIL (exit 6)" in r.stdout and set((box.stub / "scancel.ids").read_text().split()) == behind_the_gate(lj) and (box.base / "GATE_CANCELLED").is_file()


def test_the_gate_job_holds_a_job_it_cannot_cancel_and_says_so(box):
    lj = launched(box)
    stubborn = sorted(behind_the_gate(lj) - {"1999"})[1]
    r = run_gate(box, lj, C2_GATE_PYTHON="false", STUB_NO_CANCEL=stubborn)
    assert r.returncode == 7 and "GATE CHECK FAIL (exit 7)" in r.stdout and f"hold {stubborn}" in box.log("scontrol.log")
    rec = json.loads((box.base / "GATE_CHECK.json").read_text())
    assert rec["rc"] == 7 and rec["outcome"] == "FAIL" and rec["uncancelled"] == stubborn and stubborn in rec["reason"] and (box.base / "GATE_CANCELLED").is_file()


def test_the_launcher_refuses_a_seal_without_the_environment_record_or_with_one_that_does_not_match(template, tmp_path, box):
    (tmp_path / "a").mkdir()
    refused_with(Box(template, tmp_path / "a", no_env=True), "the seal holds no record of the weights and of the environment")
    alter_record(box, None)
    refused_with(box, "ENV_RECORD.json does not hash to the sealed value")
    (box.sealdir / "ENV_RECORD.json").unlink()
    refused_with(box, "ENV_RECORD.json is missing")


def test_the_launcher_refuses_a_code_dir_without_the_gate_script(template, tmp_path):
    refused_with(Box(template, tmp_path, no_gate=True), "frz_c2_gate.sbatch is missing")


def test_the_launcher_refuses_a_stage_two_lock_and_an_arm_scorer_without_the_stage_two_rule(template, tmp_path, box):
    box.base.mkdir(parents=True)
    (box.base / "ARMS.ONCE.STAGE2").write_text("x\n")
    refused_with(box, "ARMS.ONCE.STAGE2 exists")
    (tmp_path / "a").mkdir()
    refused_with(Box(template, tmp_path / "a", extra_scripts={"frz_c2_arms.sbatch": '. "$CODE/scripts/bouchet/frz_c2_once.sh"\nc2_once_take "$BASE/ARMS.ONCE" x y\n'}), "does not use c2_stage2_take")


def test_a_failed_submission_also_cancels_a_job_the_launcher_never_recorded(box):
    gb = box.tmp / "gbin"
    place(gb / "squeue", STUB_SQUEUE4)
    place(gb / "scancel", STUB_SCANCEL)
    (box.stub).mkdir(exist_ok=True)
    (box.stub / "extra_queue.txt").write_text("1999|frz_c2_tv_run_main|PENDING|afterany:1003(unfulfilled)\n")      # waits for the second job of the first chain; the launcher never saw its id
    r = box.run({"STUB_FAIL_AT": "1012", "PATH": f"{gb}:{box.env['PATH']}"})
    assert r.returncode == 1 and (box.base / "LAUNCH_FAILED").is_file()
    gone = set((box.stub / "scancel.ids").read_text().split())
    assert "1999" in gone and "1001" not in gone and "1003" in gone and not [ln for ln in box.log("scontrol.log") if ln.startswith("release")]


RELOG = "2026-12-08 09:30 CST MAIN/confirm2 - the gate check cancelled the launch: a weight file was unreadable on the node, remedied outside the sealed files"


def cancelled_launch(box: Box) -> dict:
    """A real launch (stub scheduler), then what the gate job leaves when its check cancels it, and the scheduler's record of that."""
    lj = launched(box)
    (box.base / "GATE_CHECK.json").write_text('{\n "outcome": "FAIL",\n "rc": 5\n}\n')
    (box.base / "GATE_CANCELLED").write_text("2026-12-08T09:00:00-06:00 gate job cancelled the launch\n")
    tv = box.base.parent / "tv"
    (tv / "main").mkdir(parents=True)
    (tv / "main" / "x").write_text("x\n")
    (tv / "main.ONCE").write_text("FIRST x\n")
    rows = [f"{i}|CANCELLED by 1000|00:00:00|None assigned" for i in sorted(set(lj["all_jobs"].split()) - {lj["gate"], lj["marker"]})]
    (box.stub / "sacct.table").write_text("\n".join(rows + [f"{lj['gate']}|COMPLETED|00:00:03|c05", f"{lj['marker']}|COMPLETED|00:00:01|c01"]) + "\n")
    return lj


def edit_launch_json(box, key, value):
    p = box.base / "LAUNCH.json"
    p.write_text(re.sub(rf'("{key}": ")[^"]*"', rf'\g<1>{value}"', p.read_text()))


def edit_sacct(box, lj, row):
    victim = sorted(set(lj["all_jobs"].split()) - {lj["gate"], lj["marker"]})[3]
    t = (box.stub / "sacct.table").read_text().splitlines()
    (box.stub / "sacct.table").write_text("\n".join(row_ if not row_.startswith(victim + "|") else f"{victim}|{row}" for row_ in t) + "\n")


def old_launch_dir(box, lj):
    (box.base / "cancelled_launch_1").mkdir()
    (box.base / "cancelled_launch_1" / "LAUNCH.json").write_text("{}\n")


RELAUNCH_REFUSALS = [("no log", lambda b, lj: {"RELAUNCH_LOG": ""}, "needs RELAUNCH_LOG"),
                     ("a log without a date", lambda b, lj: {"RELAUNCH_LOG": "the gate failed, remedied"}, "needs RELAUNCH_LOG"),
                     ("a value other than 1", lambda b, lj: {"RELAUNCH": "2"}, "RELAUNCH must be 1"),
                     ("no marker of a cancelled launch", lambda b, lj: (b.base / "GATE_CANCELLED").unlink(), "no launch that the gate check cancelled"),
                     ("a gate that passed", lambda b, lj: (b.base / "GATE_CHECK.json").write_text('{\n "outcome": "PASS"\n}\n'), "no launch that the gate check cancelled"),
                     ("a failure of the launcher itself", lambda b, lj: (b.base / "LAUNCH_FAILED").write_text("x\n"), "LAUNCH_FAILED exists"),
                     ("a launch that was already issued twice", old_launch_dir, "issued twice already"),
                     ("another seal", lambda b, lj: edit_launch_json(b, "seal_sha256", "0" * 64), "another seal, code dir or launcher"),
                     ("another code dir", lambda b, lj: edit_launch_json(b, "code", "/elsewhere/code"), "another seal, code dir or launcher"),
                     ("another launcher", lambda b, lj: edit_launch_json(b, "launcher_sha256", "1" * 64), "another seal, code dir or launcher"),
                     ("a job that ran", lambda b, lj: edit_sacct(b, lj, "RUNNING|00:05:00|c07"), "something ran"),
                     ("a job that is not cancelled", lambda b, lj: edit_sacct(b, lj, "PENDING|00:00:00|None assigned"), "something ran"),
                     ("a job that ran for some time", lambda b, lj: edit_sacct(b, lj, "CANCELLED by 1|00:02:00|None assigned"), "something ran"),
                     ("a job that was given a node", lambda b, lj: edit_sacct(b, lj, "CANCELLED by 1|00:00:00|c07"), "something ran"),
                     ("an empty scheduler record", lambda b, lj: (b.stub / "sacct.table").write_text(""), "sacct cannot read"),
                     ("no scheduler record", lambda b, lj: (b.stub / "sacct.table").unlink(), "sacct cannot read")]


@pytest.mark.parametrize("what,change,text", RELAUNCH_REFUSALS, ids=[x[0] for x in RELAUNCH_REFUSALS])
def test_the_second_issue_is_refused_unless_every_condition_holds(box, what, change, text):
    lj = cancelled_launch(box)
    over = change(box, lj)
    over = over if isinstance(over, dict) else {}
    n = len(box.calls())
    r = box.run({"RELAUNCH": "1", "RELAUNCH_LOG": RELOG, **over})
    assert r.returncode == 2 and text in r.stderr, (r.returncode, r.stderr[-400:])
    assert len(box.calls()) == n and (box.base / "main" / "RUN_MARKER").is_file() and (box.base / "LAUNCH.json").is_file() and (box.base.parent / "tv" / "main.ONCE").is_file()
    assert not (box.base / "cancelled_launch_1" / "main").exists() and not (box.base / "cancelled_launch_1" / "tv").exists()


def test_a_launch_that_the_gate_cancelled_can_be_issued_once_more_and_only_once(box):
    lj = cancelled_launch(box)
    n1 = len(box.calls())
    r = box.run({"RELAUNCH": "1", "RELAUNCH_LOG": RELOG})
    assert r.returncode == 0, r.stderr + r.stdout
    old = box.base / "cancelled_launch_1"
    assert all((old / p).exists() for p in ("LAUNCH.json", "GATE_CHECK.json", "GATE_CANCELLED", "launch.log", "main/RUN_MARKER", "rep2/RUN_MARKER", "tv/main/x", "tv/main.ONCE")), sorted(p.name for p in old.iterdir())
    new = json.loads((box.base / "LAUNCH.json").read_text())
    assert new["relaunch_log"] == RELOG and new["cancelled_launch"] == str(old) and new["gate"] != lj["gate"] and int(new["gate"]) > int(lj["marker"]) and len(box.calls()) > n1
    assert (box.base / "main" / "RUN_MARKER").is_file() and not (box.base / "GATE_CANCELLED").exists() and not (box.base.parent / "tv" / "main.ONCE").exists() and (old / "tv" / "main.ONCE").read_text() == "FIRST x\n"
    assert box.log("scontrol.log")[-1] == f"release {new['gate']}" and "relaunch_log" not in (old / "LAUNCH.json").read_text()
    (box.base / "GATE_CHECK.json").write_text('{\n "outcome": "FAIL"\n}\n')                                # the new launch is cancelled by its gate as well: the second issue was the last
    (box.base / "GATE_CANCELLED").write_text("x\n")
    r = box.run({"RELAUNCH": "1", "RELAUNCH_LOG": RELOG})
    assert r.returncode == 2 and "issued twice already" in r.stderr and (box.base / "main" / "RUN_MARKER").is_file() and (old / "LAUNCH.json").is_file()
    r = box.run()
    assert r.returncode == 2 and "exists" in r.stderr


def test_a_refusal_after_the_move_puts_everything_back(box):
    cancelled_launch(box)
    r = box.run({"RELAUNCH": "1", "RELAUNCH_LOG": RELOG, "C2_TODAY": "2027-01-03"})
    assert r.returncode == 2 and "purge age" in r.stderr and "RELAUNCH: the first launch" in r.stdout
    assert all(p.exists() for p in (box.base / "LAUNCH.json", box.base / "GATE_CANCELLED", box.base / "main" / "RUN_MARKER", box.base.parent / "tv" / "main" / "x", box.base.parent / "tv" / "main.ONCE")) and not (box.base / "cancelled_launch_1").exists()


def test_a_dry_run_of_the_second_issue_validates_and_moves_nothing(box):
    cancelled_launch(box)
    r = box.run({"RELAUNCH": "1", "RELAUNCH_LOG": RELOG, "DRYRUN": "1"})
    assert r.returncode == 0 and "RELAUNCH validated" in r.stdout and (box.base / "LAUNCH.json").is_file() and not (box.base / "cancelled_launch_1").exists()


def test_the_gate_job_cancels_the_launch_json_jobs_even_when_squeue_is_unusable(box):
    lj = launched(box)
    place(box.tmp / "gbin2" / "squeue", "#!/bin/bash\nexit 1\n")
    place(box.tmp / "gbin2" / "scancel", STUB_SCANCEL)
    r = run_gate(box, lj, C2_GATE_PYTHON="false", PATH=f"{box.tmp / 'gbin2'}:{box.env['PATH']}")
    assert r.returncode == 6 and set((box.stub / "scancel.ids").read_text().split()) == set(lj["all_jobs"].split()) - {lj["gate"], lj["marker"]}


def test_the_gate_job_finds_the_jobs_behind_it_without_launch_json(box):
    lj = launched(box)
    (box.base / "LAUNCH.json").unlink()
    r = run_gate(box, lj, C2_GATE_PYTHON="false")
    assert r.returncode == 6 and set((box.stub / "scancel.ids").read_text().split()) == behind_the_gate(lj)             # the marker job is spared by its name, the gate by its own id


def test_the_gate_job_repeats_a_cancel_that_did_not_take(box):
    lj = launched(box)
    flaky = sorted(behind_the_gate(lj) - {"1999"})[2]
    r = run_gate(box, lj, C2_GATE_PYTHON="false", STUB_NO_CANCEL_ONCE=flaky)
    assert r.returncode == 6 and set((box.stub / "scancel.ids").read_text().split()) == behind_the_gate(lj) and json.loads((box.base / "GATE_CHECK.json").read_text())["uncancelled"] == ""
    assert not [ln for ln in box.log("scontrol.log") if ln.startswith("hold")]


# ------------------------------------------------------------------------------------------------------------------------------ version 4: the second submission of one root (frz_c2_resubmit.sh)
def launch_with_a_refused_root(box: Box, root: str = "rep2"):
    """A real launch (stub scheduler), then what the scheduler shows when the first job of one root refused: it FAILED, the rest of the root's chain, the arm scorer and the marker job are PENDING."""
    lj = launched(box)
    log = (box.base / "launch.log").read_text()

    def chain_ids(r):
        m = re.search(rf"chain: verify (\S+) prep (\S+) gpu_a (\S+) mid (\S+) gpu_b (\S+) fin (\S+) kfb (\S+) score (\S+) \(last job[^)]*\) root {re.escape(str(box.base / r))} armset", log)
        return list(m.groups())
    ids = chain_ids(root)
    jobs = " ".join(lj["jobs"])
    arms, armsdep = re.search(r"arms last (\d+) after ([0-9:]+)", jobs).groups()
    oldcol = re.search(rf"replay {root} last (\d+) after (\d+)", jobs).group(1)

    def pend(i):
        return f"{i}|PENDING|0:0|00:00:00|None assigned"
    rows = [f"{ids[0]}|FAILED|1:0|00:00:04|c03"] + [pend(i) for i in dict.fromkeys(ids[1:])] + [pend(arms), pend(lj["marker"])]
    follow = []
    if root == "main":
        follow = [chain_ids("s9")[0]]
        rows.append(pend(follow[0]))
    (box.stub / "sacct.table").write_text("\n".join(rows) + "\n")
    tv = box.base.parent / "tv"
    (tv / root).mkdir(parents=True)
    (tv / root / "x").write_text("x\n")
    (tv / f"{root}.ONCE").write_text("FIRST x\n")
    return lj, ids, arms, armsdep, oldcol, follow


def run_resubmit(box: Box, root: str, **over):
    gb = box.tmp / "gbin"
    place(gb / "squeue", STUB_SQUEUE4)
    place(gb / "scancel", STUB_SCANCEL)
    e = {**box.env, "PATH": f"{gb}:{box.env['PATH']}", "RESUBMIT_LOG": RELOG, **over}
    return subprocess.run(["bash", str(box.code / "scripts" / "bouchet" / "frz_c2_resubmit.sh"), str(box.code), str(box.sealdir), root], env=e, capture_output=True, text=True, cwd=str(box.tmp), timeout=120)


@pytest.mark.parametrize("root", ["rep2", "main"])
def test_a_root_whose_first_job_refused_is_submitted_once_more_and_only_once(box, root):
    lj, ids, arms, armsdep, oldcol, follow = launch_with_a_refused_root(box, root)
    n = len(box.calls())
    r = run_resubmit(box, root)
    assert r.returncode == 0, r.stdout + r.stderr
    new = box.calls()[n:]
    pfx = {"rep2": "fz2r2", "main": "fz2m"}[root]
    chain = [c for c in new if c["name"].startswith(pfx + "_")]
    assert [c["name"].split("_", 1)[1] for c in chain] == ["verify", "prep", "gpu_a", "mid", "gpu_b", "fin", "kfb", "score"] and not chain[0]["dep"][0] and chain[1]["dep"] == ["afterok", chain[0]["id"]]
    tv = [c for c in new if c["name"] == f"tvstub_{root}"]
    assert len(tv) == 1 and tv[0]["dep"] == ["afterany", chain[-1]["id"]] and not [c for c in new if c["name"].startswith("fz2_")]               # no new gate, no new arm scorer, no new marker job
    want = ":".join(chain[-1]["id"] if i == ids[-1] else tv[0]["id"] if i == oldcol else i for i in armsdep.split(":"))
    upd = [ln for ln in box.log("scontrol.log") if ln.startswith("update")]
    assert upd == [f"update JobId={arms} Dependency=afterany:{want}", f"update JobId={lj['marker']} Dependency=afterany:{want}:{arms}"] + [f"update JobId={f} Dependency=afterany:{chain[-1]['id']}" for f in follow]
    gone = set((box.stub / "scancel.ids").read_text().split())
    assert gone == set(ids) | {oldcol} | ({"1999"} if root == "main" else set()) and not ({arms, lj["marker"], *follow} & gone)                  # the old chain and the old replay (for main also the replay array that was never listed); never the dependents that were re-pointed
    old = box.base / "resubmitted"
    assert (box.base / root / "RUN_MARKER").is_file() and (old / f"{root}.attempt1" / "RUN_MARKER").is_file() and RELOG in (box.base / f"{root}.RESUBMITTED").read_text()
    assert (old / "tv" / f"{root}.attempt1" / "x").is_file() and (old / "tv" / f"{root}.ONCE.attempt1").read_text() == "FIRST x\n" and not (box.base.parent / "tv" / f"{root}.ONCE").exists()
    rec = json.loads((box.base / f"RESUBMIT_{root}.json").read_text())
    assert rec["root"] == root and rec["old_verify"] == ids[0] and rec["log"] == RELOG and rec["new_last"] == chain[-1]["id"] and set(rec["cancelled"].split()) == gone and rec["arm_dependency"] == want and rec["repointed_roots"] == " ".join(["s9"] * len(follow))
    n2 = len(box.calls())
    r2 = run_resubmit(box, root)
    assert r2.returncode == 2 and "submitted once more already" in r2.stderr and len(box.calls()) == n2                                              # a third submission is refused


def set_row(box, jid, row):
    t = (box.stub / "sacct.table").read_text().splitlines()
    (box.stub / "sacct.table").write_text("\n".join(f"{jid}|{row}" if ln.startswith(jid + "|") else ln for ln in t) + "\n")


def spoil_first_seal_record(box, s):
    p = box.code / "SEAL1_HASHES.txt"
    p.write_text(p.read_text().replace("\n", "x\n", 1) if False else "0" * 64 + p.read_text()[64:])


RESUBMIT_REFUSALS = [("no log", lambda b, s: {"RESUBMIT_LOG": ""}, "needs RESUBMIT_LOG"),
                     ("a log without a date", lambda b, s: {"RESUBMIT_LOG": "retry please"}, "needs RESUBMIT_LOG"),
                     ("a root that is not in the table", lambda b, s: {"root": "s7"}, "is not a chain root"),
                     ("a first job that was cancelled", lambda b, s: set_row(b, s["ids"][0], "CANCELLED by 5|1:0|00:00:04|c03"), "is not FAILED"),
                     ("a first job that failed with exit code 0", lambda b, s: set_row(b, s["ids"][0], "FAILED|0:0|00:00:04|c03"), "is not FAILED with a non-zero exit code"),
                     ("a later job that started", lambda b, s: set_row(b, s["ids"][3], "RUNNING|0:0|00:01:00|c07"), "have started or are in another state"),
                     ("a later job that ran for some time", lambda b, s: set_row(b, s["ids"][3], "CANCELLED|0:0|00:00:09|None assigned"), "have started or are in another state"),
                     ("a later job that was given a node", lambda b, s: set_row(b, s["ids"][3], "CANCELLED|0:0|00:00:00|c07"), "have started or are in another state"),
                     ("a later job in another state", lambda b, s: set_row(b, s["ids"][3], "COMPLETED|0:0|00:00:00|None assigned"), "have started or are in another state"),
                     ("an arm scorer that is running", lambda b, s: set_row(b, s["arms"], "RUNNING|0:0|00:00:09|c07"), "is not PENDING"),
                     ("a marker job that is running", lambda b, s: set_row(b, s["lj"]["marker"], "RUNNING|0:0|00:00:09|c07"), "is not PENDING"),
                     ("an arm scorer marker", lambda b, s: (b.base / "ARMS.ONCE").write_text("FIRST x\n"), "ARMS.ONCE exists"),
                     ("a RUN_DONE file", lambda b, s: (b.base / "RUN_DONE").write_text("x\n"), "RUN_DONE exists"),
                     ("a second submission already made", lambda b, s: (b.base / "rep2.RESUBMITTED").write_text("x\n"), "submitted once more already"),
                     ("another seal", lambda b, s: edit_launch_json(b, "seal_sha256", "0" * 64), "another seal, code dir or launcher"),
                     ("another code dir", lambda b, s: edit_launch_json(b, "code", "/elsewhere/code"), "another seal, code dir or launcher"),
                     ("another launcher", lambda b, s: edit_launch_json(b, "launcher_sha256", "1" * 64), "another seal, code dir or launcher"),
                     ("a code dir that differs from the seal", lambda b, s: (b.code / "scripts/bouchet/frz_cpu.sbatch").write_text((b.code / "scripts/bouchet/frz_cpu.sbatch").read_text() + "# x\n"), "differs from the files of SEAL2"),
                     ("a code dir that differs from the first seal", spoil_first_seal_record, "810 files of the CONFIRM-1 seal"),
                     ("no scheduler record", lambda b, s: (b.stub / "sacct.table").unlink(), "sacct cannot read"),
                     ("an empty scheduler record", lambda b, s: (b.stub / "sacct.table").write_text(""), "sacct cannot read"),
                     ("a stray variable", lambda b, s: {"RERUN": "1"}, "the environment variable RERUN is set")]


@pytest.mark.parametrize("what,change,text", RESUBMIT_REFUSALS, ids=[x[0] for x in RESUBMIT_REFUSALS])
def test_the_second_submission_of_a_root_is_refused_unless_every_condition_holds(box, what, change, text):
    lj, ids, arms, armsdep, oldcol, follow = launch_with_a_refused_root(box)
    over = change(box, {"ids": ids, "arms": arms, "lj": lj})
    over = over if isinstance(over, dict) else {}
    root = over.pop("root", "rep2")
    n = len(box.calls())
    r = run_resubmit(box, root, **over)
    assert r.returncode == 2 and text in r.stderr, (r.returncode, r.stderr[-400:])
    assert len(box.calls()) == n and not [ln for ln in box.log("scontrol.log") if ln.startswith("update")] and not (box.stub / "scancel.ids").exists()
    assert (box.base / "rep2" / "RUN_MARKER").is_file() and not (box.base / "resubmitted").exists() and (box.base.parent / "tv" / "rep2.ONCE").is_file()


def test_a_dry_run_of_the_second_submission_prints_the_plan_and_changes_nothing(box):
    launch_with_a_refused_root(box)
    n = len(box.calls())
    r = run_resubmit(box, "rep2", DRYRUN="1")
    assert r.returncode == 0 and "PLAN (DRYRUN" in r.stdout and len(box.calls()) == n and not (box.base / "rep2.RESUBMITTED").exists() and (box.base / "rep2" / "RUN_MARKER").is_file() and not (box.base / "resubmitted").exists()


def test_a_failed_second_submission_puts_the_first_attempt_back_and_changes_nothing_else(box):
    lj, ids, arms, armsdep, oldcol, follow = launch_with_a_refused_root(box)
    old_marker = (box.base / "rep2" / "RUN_MARKER").read_text()
    nxt = int((box.stub / "counter").read_text())
    r = run_resubmit(box, "rep2", STUB_FAIL_AT=str(nxt + 3))
    assert r.returncode == 1 and "FATAL" in r.stderr
    assert (box.base / "rep2" / "RUN_MARKER").read_text() == old_marker and (box.base.parent / "tv" / "rep2.ONCE").is_file() and not (box.base / "rep2.RESUBMITTED").exists() and not [ln for ln in box.log("scontrol.log") if ln.startswith("update")]
    gone = set((box.stub / "scancel.ids").read_text().split())
    assert len(gone) == 2 and gone.isdisjoint(set(ids) | {oldcol, arms, lj["marker"]}) and (box.base / "resubmitted" / "rep2.failed_second_attempt" / "RUN_MARKER").is_file()


# ------------------------------------------------------------------------------------------------------------------------------ version 6: the second environment, the second issue (exits 5 and 6), a new seal, the marker job's gate record, the messages
VLM_GATE_FAILS = [("a vlm package differs", lambda b, lj: (b.tmp / "vlm_freeze.txt").write_text("vpkg-a==1.0\nvpkg-b==2.1\n"), 5, "environment vlm: package new now: vpkg-b==2.1"),
                  ("a vlm package is gone", lambda b, lj: (b.tmp / "vlm_freeze.txt").write_text("vpkg-a==1.0\n"), 5, "environment vlm: package missing now: vpkg-b==2.0"),
                  ("the vlm python version differs", lambda b, lj: (b.tmp / "vlm_version.txt").write_text("3.12.2 (vlm stub)\n"), 5, "environment vlm: python: sealed"),
                  ("the vlm interpreter is gone", lambda b, lj: b.vlm_py.unlink(), 5, "the comparison could not be made")]


@pytest.mark.parametrize("what,change,rc,text", VLM_GATE_FAILS, ids=[x[0] for x in VLM_GATE_FAILS])
def test_the_gate_job_compares_the_vlm_environment_too(box, what, change, rc, text):
    lj = launched(box)
    change(box, lj)
    r = run_gate(box, lj)
    assert r.returncode == rc and f"GATE CHECK FAIL (exit {rc})" in r.stdout and text in r.stdout, (r.returncode, r.stdout[-500:])
    assert set((box.stub / "scancel.ids").read_text().split()) == behind_the_gate(lj)
    env = json.loads((box.base / "GATE_ENV_CHECK.json").read_text())
    assert env["outcome"] == "FAIL" and any(text in p for p in env["problems"])


def test_the_gate_job_passes_both_environments_and_names_them(box):
    lj = launched(box)
    r = run_gate(box, lj)
    assert r.returncode == 0 and "environments compared: thesis, vlm" in r.stdout
    env = json.loads((box.base / "GATE_ENV_CHECK.json").read_text())
    assert sorted(env["environments"]) == ["thesis", "vlm"] and env["environments"]["vlm"]["n_packages_found"] == 2 and env["environments"]["vlm"]["python_found"] == "3.12.1 (vlm stub)"


def test_a_seal_whose_record_lacks_the_vlm_environment_is_refused_by_the_launcher_and_by_the_gate(template, tmp_path):
    b = Box(template, tmp_path, no_vlm=True)
    r = b.run()
    assert r.returncode == 2 and "records no environment 'vlm'" in r.stderr and "[verification of SEAL2]" in r.stderr and not b.calls()
    b.base.mkdir(parents=True)                                                                          # the gate job on its own: it requires both environments of the record
    r = run_gate(b, {"gate": "1001", "marker": "1002", "all_jobs": "1001 1002"})
    assert r.returncode == 5 and "ENV MISMATCH: the record names no environment vlm" in r.stdout


# ---- the second issue after a gate that found a difference (5) or could not complete its check (6), and after nothing else
@pytest.mark.parametrize("rc", [5, 6])
def test_the_second_issue_follows_a_gate_that_found_a_difference_or_could_not_complete_its_check(box, rc):
    cancelled_launch(box)
    (box.base / "GATE_CHECK.json").write_text('{\n "outcome": "FAIL",\n "rc": %d\n}\n' % rc)
    r = box.run({"RELAUNCH": "1", "RELAUNCH_LOG": RELOG})
    assert r.returncode == 0 and (box.base / "cancelled_launch_1" / "LAUNCH.json").is_file(), r.stderr


@pytest.mark.parametrize("rc", ["7", "0", "", "55"])
def test_the_second_issue_refuses_every_other_exit_of_the_gate(box, rc):
    cancelled_launch(box)
    (box.base / "GATE_CHECK.json").write_text('{\n "outcome": "FAIL"' + (f',\n "rc": {rc}' if rc else "") + "\n}\n")
    r = box.run({"RELAUNCH": "1", "RELAUNCH_LOG": RELOG})
    assert r.returncode == 2 and "names exit" in r.stderr and (box.base / "LAUNCH.json").is_file() and not (box.base / "cancelled_launch_1").exists()


# ---- a new seal after two cancelled issues
NEWLOG = "2026-12-09 09:30 CST MAIN/confirm2 - the gate cancelled both issues: the record of the environment was out of date; a new seal with a corrected record"


def set_table_row(box, row, first=False):
    d = box.base / "cancelled_launch_1" if first else box.base
    lj = json.loads((d / "LAUNCH.json").read_text())
    victim = sorted(set(lj["all_jobs"].split()) - {lj["gate"], lj["marker"]})[3]
    t = (box.stub / "sacct.table").read_text().splitlines()
    (box.stub / "sacct.table").write_text("\n".join(f"{victim}|{row}" if x.startswith(victim + "|") else x for x in t) + "\n")


def twice_cancelled(box: Box):
    """Two issues that the gate cancelled (a first launch, its gate's record, the second issue by RELAUNCH, its gate's record), the scheduler's record of both (nothing ever started), and a NEW seal in another directory (another record of the environment)."""
    cancelled_launch(box)
    r = box.run({"RELAUNCH": "1", "RELAUNCH_LOG": RELOG})
    assert r.returncode == 0, r.stderr
    lj2 = json.loads((box.base / "LAUNCH.json").read_text())
    (box.base / "GATE_CHECK.json").write_text('{\n "outcome": "FAIL",\n "rc": 6\n}\n')
    (box.base / "GATE_CANCELLED").write_text("2026-12-08T10:00:00-06:00 gate job cancelled the launch\n")
    rows = []
    for d in (box.base, box.base / "cancelled_launch_1"):
        lj = json.loads((d / "LAUNCH.json").read_text())
        rows += [f"{i}|CANCELLED by 1000|00:00:00|None assigned" for i in sorted(set(lj["all_jobs"].split()) - {lj["gate"], lj["marker"]})] + [f"{lj['gate']}|COMPLETED|00:00:03|c05", f"{lj['marker']}|COMPLETED|00:00:01|c01"]
    (box.stub / "sacct.table").write_text("\n".join(rows) + "\n")
    rec2 = box.tmp / "env_record2.json"
    rec2.write_text(json.dumps(K.make_env_record(json.loads(box.env_rec.read_text())["weights"], "pkg-a==1.0\npkg-b==2.1\n", K.sys.version.replace("\n", " "), {"vlm": {"freeze": "vpkg-a==1.0\nvpkg-b==2.0\n", "python": "3.12.1 (vlm stub)", "executable": str(box.vlm_py)}})))
    new = box.W.seal(box.tmp / "sealed_2", **{"--env-record": rec2})
    return lj2, new


def run_new(box, new, env=None, args=None):
    return box.run({"NEWSEAL": "1", "NEWSEAL_LOG": NEWLOG, **(env or {})}, args=args or [str(box.code), str(new)])


def test_a_new_seal_is_issued_after_two_cancelled_issues_and_the_old_base_is_kept_aside(box):
    lj2, new = twice_cancelled(box)
    tv = box.base.parent / "tv"
    (tv / "main").mkdir(parents=True)
    (tv / "main" / "x").write_text("x\n")
    (tv / "main.ONCE").write_text("FIRST y\n")
    old_sha = K.FS.sha256_file(box.sealdir / "SEAL2.json")
    n = len(box.calls())
    r = run_new(box, new)
    assert r.returncode == 0, r.stderr + r.stdout
    aside = box.base.parent / "c2_superseded_1"
    assert all((aside / p).exists() for p in ("LAUNCH.json", "GATE_CHECK.json", "GATE_CANCELLED", "cancelled_launch_1/LAUNCH.json", "cancelled_launch_1/GATE_CANCELLED", "tv/main/x", "tv/main.ONCE", "SUPERSEDED.txt", "main/RUN_MARKER")), sorted(p.name for p in aside.iterdir())
    note = (aside / "SUPERSEDED.txt").read_text()
    assert NEWLOG in note and old_sha in note and str(new / "SEAL2.json") in note
    newlj = json.loads((box.base / "LAUNCH.json").read_text())
    new_sha = K.FS.sha256_file(new / "SEAL2.json")
    assert new_sha != old_sha and newlj["newseal_log"] == NEWLOG and newlj["superseded_launch"] == str(aside) and newlj["seal_sha256"] == new_sha and newlj["sealdir"] == str(new)
    assert len(box.calls()) > n and not (box.base / "cancelled_launch_1").exists() and not (box.base / "GATE_CANCELLED").exists() and not (tv / "main.ONCE").exists() and (box.base / "main" / "RUN_MARKER").is_file()
    assert box.log("scontrol.log")[-1] == f"release {newlj['gate']}" and int(newlj["gate"]) > int(lj2["marker"])
    shutil.rmtree(box.base)                                                                             # the old seal can never be issued again, not even on a fresh base
    r = box.run()
    assert r.returncode == 2 and "was superseded" in r.stderr and not box.base.exists()
    r = box.run(args=[str(box.code), str(new)])                                                         # the new seal on the fresh base: an ordinary first issue
    assert r.returncode == 0, r.stderr


NEWSEAL_LAUNCHER_REFUSALS = [
    ("no log", lambda b, lj, new: {"NEWSEAL_LOG": ""}, "needs NEWSEAL_LOG"),
    ("a log without a date", lambda b, lj, new: {"NEWSEAL_LOG": "both gates failed"}, "needs NEWSEAL_LOG"),
    ("a value other than 1", lambda b, lj, new: {"NEWSEAL": "2"}, "NEWSEAL must be 1"),
    ("a new seal made before", lambda b, lj, new: (b.base.parent / "c2_superseded_1").mkdir(), "a new seal was made once already"),
    ("only one issue", lambda b, lj, new: shutil.rmtree(b.base / "cancelled_launch_1"), "does not hold a launch that the gate check cancelled"),
    ("the second issue was not cancelled by the gate", lambda b, lj, new: (b.base / "GATE_CANCELLED").unlink(), "does not hold a launch that the gate check cancelled"),
    ("the second gate's exit is 7", lambda b, lj, new: (b.base / "GATE_CHECK.json").write_text('{\n "outcome": "FAIL",\n "rc": 7\n}\n'), "names exit '7'"),
    ("a root job of the first issue ran", lambda b, lj, new: set_table_row(b, "COMPLETED|00:05:00|c07", first=True), "something ran"),
    ("a root job of the second issue ran", lambda b, lj, new: set_table_row(b, "RUNNING|00:05:00|c07"), "something ran"),
    ("no scheduler record", lambda b, lj, new: (b.stub / "sacct.table").unlink(), "sacct cannot read"),
    ("the same seal again", lambda b, lj, new: {"__args": [str(b.code), str(b.sealdir)]}, "this is the seal of the cancelled launch"),
    ("the same seal in another directory", lambda b, lj, new: {"__args": [str(b.code), str(shutil.copytree(b.sealdir, b.tmp / "sealed_copy"))]}, "this is the seal of the cancelled launch"),
    ("another code dir", lambda b, lj, new: edit_launch_json(b, "code", "/elsewhere/code"), "another code dir or launcher"),
    ("another launcher", lambda b, lj, new: edit_launch_json(b, "launcher_sha256", "1" * 64), "another code dir or launcher"),
]


@pytest.mark.parametrize("what,change,text", NEWSEAL_LAUNCHER_REFUSALS, ids=[x[0] for x in NEWSEAL_LAUNCHER_REFUSALS])
def test_a_new_seal_is_refused_unless_every_condition_holds_and_then_everything_stays_where_it_was(box, what, change, text):
    lj2, new = twice_cancelled(box)
    over = change(box, lj2, new)
    over = dict(over) if isinstance(over, dict) else {}
    args = over.pop("__args", [str(box.code), str(new)])
    n = len(box.calls())
    r = box.run({"NEWSEAL": "1", "NEWSEAL_LOG": NEWLOG, **over}, args=args)
    assert r.returncode == 2 and text in r.stderr, (r.returncode, r.stderr[-400:])
    assert len(box.calls()) == n and (box.base / "LAUNCH.json").is_file() and (box.base / "main" / "RUN_MARKER").is_file() and not (box.base.parent / "c2_superseded_1" / "LAUNCH.json").exists()


def test_a_new_seal_and_a_second_issue_are_two_decisions_and_never_one_issue(box):
    cancelled_launch(box)
    r = box.run({"RELAUNCH": "1", "RELAUNCH_LOG": RELOG, "NEWSEAL": "1", "NEWSEAL_LOG": NEWLOG})
    assert r.returncode == 2 and "two different decisions" in r.stderr and (box.base / "main" / "RUN_MARKER").is_file() and not (box.base / "cancelled_launch_1").exists()


def test_a_dry_run_of_a_new_seal_validates_and_moves_nothing(box):
    lj2, new = twice_cancelled(box)
    r = run_new(box, new, {"DRYRUN": "1"})
    assert r.returncode == 0 and "NEWSEAL validated" in r.stdout and (box.base / "LAUNCH.json").is_file() and not (box.base.parent / "c2_superseded_1").exists()


def test_a_refusal_after_the_move_of_a_new_seal_puts_everything_back(box):
    lj2, new = twice_cancelled(box)
    tv = box.base.parent / "tv"
    (tv / "main").mkdir(parents=True)
    (tv / "main.ONCE").write_text("FIRST y\n")
    r = run_new(box, new, {"C2_TODAY": "2027-01-03"})
    assert r.returncode == 2 and "purge age" in r.stderr and "NEWSEAL: the launcher was issued twice" in r.stdout
    assert all(p.exists() for p in (box.base / "LAUNCH.json", box.base / "GATE_CANCELLED", box.base / "cancelled_launch_1" / "LAUNCH.json", box.base / "main" / "RUN_MARKER", tv / "main", tv / "main.ONCE")) and not (box.base.parent / "c2_superseded_1").exists()


# ---- every refusal of a seal says which verification refused
VERIFICATIONS = [
    ("SEAL2.json.sha256", lambda b: (b.sealdir / "SEAL2.json.sha256").write_text("0" * 64 + "  SEAL2.json\n"), "does not hash to SEAL2.json.sha256 [verification of SEAL2]"),
    ("META.json", lambda b: (b.sealdir / "META.json").write_text("{}\n"), "[verification of SEAL2]"),
    ("a sealed list", lambda b: (b.sealdir / "lists" / "main" / "T0.txt").write_text("x\n"), "does not hash to the sealed list main/T0 [verification of SEAL2]"),
    ("SEAL2_VERIFY.txt", lambda b: (b.code / "SEAL2_VERIFY.txt").write_text("no\n"), "does not say 'seal2 verified'"),
    ("the 810 files", lambda b: (b.code / "SEAL1_HASHES.txt").write_text("0" * 64 + "  data/c1/f0.txt\n" + (b.code / "SEAL1_HASHES.txt").read_text().split("\n", 1)[1]), "the 810 files of the CONFIRM-1 seal (sha256sum -c) [verification of the CONFIRM-1 seal's 810 files]"),
    ("DEPLOY_VERIFY.txt", lambda b: (b.code / "DEPLOY_VERIFY.txt").write_text("no\n"), "does not say 'seal verified (810 files)'"),
]


@pytest.mark.parametrize("what,change,text", VERIFICATIONS, ids=[x[0] for x in VERIFICATIONS])
def test_every_refusal_of_a_seal_says_which_verification_refused(box, what, change, text):
    change(box)
    r = box.run()
    assert r.returncode == 2 and text in r.stderr, (r.returncode, r.stderr[-400:])
    want = "[verification of the CONFIRM-1 seal's 810 files]" if "810" in what or what == "DEPLOY_VERIFY.txt" else "[verification of SEAL2]"
    assert want in r.stderr and not box.calls()


# ---- the marker job writes which of the three the gate's record was
def test_the_marker_job_says_whether_the_gates_record_was_pass_missing_or_fail(tmp_path):
    sha = "a" * 64
    launch = '{\n "seal_sha256": "%s"\n}\n' % sha
    ok = '{\n "outcome": "PASS",\n "rc": 0,\n "seal_sha256": "%s"\n}\n' % sha

    def first(name, files):
        (tmp_path / name / "base").mkdir(parents=True)
        for f, t in files.items():
            (tmp_path / name / "base" / f).write_text(t)
        r, _, f = done_run(tmp_path / name, OK_TABLE, "gpu_h200")
        assert r.returncode == 0, r.stderr
        return f.read_text().splitlines()[0]
    assert " gate_record=missing gpu_pin=gpu_h200:ok" in first("a", {})                                  # the gate was lost
    assert " gate_record=PASS gpu_pin=gpu_h200:ok" in first("b", {"LAUNCH.json": launch, "GATE_CHECK.json": ok})
    assert " gate_record=FAIL gpu_pin=" in first("c", {"LAUNCH.json": launch, "GATE_CHECK.json": ok.replace("PASS", "FAIL")})
    assert " gate_record=FAIL gpu_pin=" in first("d", {"LAUNCH.json": launch, "GATE_CHECK.json": ok, "GATE_CANCELLED": "x\n"})
    assert " gate_record=FAIL gpu_pin=" in first("e", {"LAUNCH.json": launch.replace("a" * 64, "c" * 64), "GATE_CHECK.json": ok})
    lone = tmp_path / "lone"                                                                             # without the rules file beside it the marker job still writes RUN_DONE, and says it did not look
    lone.mkdir()
    shutil.copy(SCR / "frz_c2_done.sh", lone / "frz_c2_done.sh")
    place(tmp_path / "lbin" / "sacct", f"#!/bin/bash\ncat <<'EOT'\n{OK_TABLE}EOT\n")
    (tmp_path / "lbase").mkdir()
    r = subprocess.run(["bash", str(lone / "frz_c2_done.sh"), str(tmp_path / "lbase"), "1,2,3"], env={**os.environ, "PATH": f"{tmp_path / 'lbin'}:{os.environ['PATH']}"}, capture_output=True, text=True)
    assert r.returncode == 0 and " gate_record=unknown gpu_pin=" in (tmp_path / "lbase" / "RUN_DONE").read_text().splitlines()[0]


# ---- the seal scripts: a new seal goes to sealed_2, only with a logged decision, and the sealing job refuses it unless both issues were cancelled by the gate
def test_the_seal_script_makes_a_new_seal_only_in_another_directory_and_only_with_a_logged_decision(tmp_path):
    env, S = deploy_env(tmp_path)
    rec = tmp_path / "rec"
    place(tmp_path / "fakessh", f'#!/bin/bash\necho "$1" >> {rec}\n')
    env["C2_SSH"] = f"bash {tmp_path / 'fakessh'}"
    sha = git_head()
    r = run_script("frz_c2_seal.sh", [sha], {**env, "NEWSEAL_LOG": NEWLOG})
    assert r.returncode == 0, r.stdout + r.stderr
    cmd = rec.read_text().splitlines()[-1]
    assert f" OUT={S}/frozen2/sealed_2 " in cmd and f"NEWSEAL_LOG='{NEWLOG}'" in cmd and "ENV_RECORD=1" in cmd
    r = run_script("frz_c2_seal.sh", [sha], env)
    cmd = rec.read_text().splitlines()[-1]
    assert f" OUT={S}/frozen2/sealed " in cmd and "NEWSEAL_LOG=''" in cmd
    n = len(rec.read_text().splitlines())
    r = run_script("frz_c2_seal.sh", [sha, "rehearsal"], {**env, "NEWSEAL_LOG": NEWLOG})
    assert r.returncode == 2 and "real preset only" in r.stdout and len(rec.read_text().splitlines()) == n
    r = run_script("frz_c2_seal.sh", [sha], {**env, "NEWSEAL_LOG": "2026-12-09 it's"})
    assert r.returncode == 2 and "holds a quote" in r.stdout and len(rec.read_text().splitlines()) == n
    run_script("frz_c2_seal.sh", ["--fetch", "real2", str(tmp_path / "dest")], env)
    assert f"cd {S}/frozen2/sealed_2 " in rec.read_text().splitlines()[-1]


def seal_job(tmp_path, out_rel, env_extra=None, two_issues_state=False, out_exists=False):
    """frz_c2_seal.sbatch with its two path constants patched into a sandbox, a python stub that logs its arguments, the real frz_c2_once.sh beside it."""
    S, P, code = tmp_path / "S", tmp_path / "P", tmp_path / "code"
    (S / "frozen2").mkdir(parents=True)
    (code / "scripts" / "bouchet").mkdir(parents=True)
    if out_exists:
        (S / out_rel).mkdir(parents=True)
    (code / "pipeline").mkdir()
    place(code / "scripts" / "bouchet" / "frz_c2_once.sh", (SCR / "frz_c2_once.sh").read_text())
    sb = (SCR / "frz_c2_seal.sbatch").read_text()
    assert sb.count(S_P_LINE) == 1
    place(tmp_path / "seal.sbatch", sb.replace(S_P_LINE, f"P={P}; S={S}"))
    bin_ = tmp_path / "bin"
    log = tmp_path / "python.log"
    place(bin_ / "python", f'#!/bin/bash\necho "python $*" >> {log}\nexit 0\n')
    place(bin_ / "module", "#!/bin/bash\nexit 0\n")
    place(bin_ / "activate", "return 0\n", 0o644)
    place(bin_ / "sacct", '#!/bin/bash\nids=""; while [ $# -gt 0 ]; do [ "$1" = -j ] && ids=$2; shift; done\n[ -f "$STUB_SACCT_FILE" ] || exit 1\nawk -F"|" -v ids=",$ids," \'index(ids, "," $1 ",")\' "$STUB_SACCT_FILE"\n')
    rows = []
    if two_issues_state:
        base = S / "frozen2" / "c2"
        for d, ids, gate, marker in ((base / "cancelled_launch_1", "1001 1002 1003 1004", "1001", "1004"), (base, "2001 2002 2003 2004", "2001", "2004")):
            d.mkdir(parents=True, exist_ok=True)
            (d / "LAUNCH.json").write_text('{\n "seal_sha256": "x", "gate": "%s", "marker": "%s", "all_jobs": "%s"\n}\n' % (gate, marker, ids))
            (d / "GATE_CHECK.json").write_text('{\n "outcome": "FAIL",\n "rc": 5\n}\n')
            (d / "GATE_CANCELLED").write_text("x\n")
            rows += [f"{j}|COMPLETED|00:00:03|c05" if j in (gate, marker) else f"{j}|CANCELLED by 1000|00:00:00|None assigned" for j in ids.split()]
    (tmp_path / "sacct.txt").write_text("\n".join(rows) + "\n")
    e = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "CODE": str(code), "OUT": f"{S}/{out_rel}", "SEAL_ARGS": "--x y", "STUB_SACCT_FILE": str(tmp_path / "sacct.txt"), **(env_extra or {})}
    r = subprocess.run(["bash", str(tmp_path / "seal.sbatch")], env=e, capture_output=True, text=True, cwd=str(tmp_path), timeout=60)
    return r, (log.read_text() if log.exists() else ""), S


def test_the_sealing_job_records_both_environments_and_refuses_a_new_seal_unless_both_issues_were_cancelled(tmp_path):
    r, log, S = seal_job(tmp_path / "a", "frozen2/sealed", {"ENV_RECORD": "1"})
    assert r.returncode == 0, r.stderr
    first, second = log.splitlines()
    assert "-m eval.c2_seal env-record" in first and "--env vlm=" + str(tmp_path / "a" / "P") + "/envs/vlm/bin/python" in first and "--require-env thesis --require-env vlm" in first and "-m eval.c2_seal seal" in second and "--env-record" in second
    r, log, S = seal_job(tmp_path / "b", "frozen2/sealed", {"NEWSEAL_LOG": NEWLOG})
    assert r.returncode == 3 and "NEWSEAL_LOG is set for the standard seal directory" in r.stderr and log == ""
    r, log, S = seal_job(tmp_path / "c", "frozen2/other", {"NEWSEAL_LOG": NEWLOG})
    assert r.returncode == 3 and "the directory of a new seal is" in r.stderr and log == ""
    r, log, S = seal_job(tmp_path / "d", "frozen2/sealed_2", {})
    assert r.returncode == 3 and "needs NEWSEAL_LOG" in r.stderr and log == ""
    r, log, S = seal_job(tmp_path / "e", "frozen2/sealed_2", {"NEWSEAL_LOG": NEWLOG})
    assert r.returncode == 3 and "does not hold a launch that the gate check cancelled" in r.stderr and log == ""            # no launch at all
    r, log, S = seal_job(tmp_path / "f", "frozen2/sealed_2", {"NEWSEAL_LOG": NEWLOG}, two_issues_state=True)
    assert r.returncode == 0, r.stderr
    assert "-m eval.c2_seal seal" in log and f"--out {S}/frozen2/sealed_2" in log
    r, log, S = seal_job(tmp_path / "g", "frozen2/sealed_2", {"NEWSEAL_LOG": NEWLOG, "ENV_RECORD": "1"}, two_issues_state=True)
    assert r.returncode == 0 and "env-record" in log.splitlines()[0]
    r, log, S = seal_job(tmp_path / "i", "frozen2/sealed_2", {"NEWSEAL_LOG": NEWLOG}, two_issues_state=True, out_exists=True)                # the directory of the new seal exists already
    assert r.returncode == 3 and "the directory of the new seal" in r.stderr and "exists" in r.stderr and log == ""
    (tmp_path / "h").mkdir()
    r, log, S = seal_job(tmp_path / "h", "frozen2/sealed_2", {"NEWSEAL_LOG": NEWLOG}, two_issues_state=True)                    # a root job that ran in the second issue: no new seal
    assert r.returncode == 0                                                                                                     # (sanity of the helper: the state is valid)
    t = (tmp_path / "h" / "sacct.txt").read_text().replace("2002|CANCELLED by 1000|00:00:00|None assigned", "2002|COMPLETED|00:05:00|c07")
    (tmp_path / "h" / "sacct.txt").write_text(t)
    (S / "frozen2" / "sealed_2").parent.mkdir(exist_ok=True)
    e = {**os.environ, "PATH": f"{tmp_path / 'h' / 'bin'}:{os.environ['PATH']}", "CODE": str(tmp_path / "h" / "code"), "OUT": f"{S}/frozen2/sealed_3", "SEAL_ARGS": "x", "NEWSEAL_LOG": NEWLOG, "STUB_SACCT_FILE": str(tmp_path / "h" / "sacct.txt")}
    r = subprocess.run(["bash", str(tmp_path / "h" / "seal.sbatch")], env=e, capture_output=True, text=True, cwd=str(tmp_path / "h"), timeout=60)
    assert r.returncode == 3 and "the directory of a new seal is" in r.stderr
    e["OUT"] = f"{S}/frozen2/sealed_2"
    r = subprocess.run(["bash", str(tmp_path / "h" / "seal.sbatch")], env=e, capture_output=True, text=True, cwd=str(tmp_path / "h"), timeout=60)
    assert r.returncode == 3 and "something ran" in r.stderr


# ---- the second submission says which verification refused
def first_job_log(box, ids, text, pfx="fz2r2"):
    p = box.S / "frozen" / "logs" / f"{pfx}_verify-{ids[0]}.out"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


WHICH_CASES = [
    ("the first seal's files", "SEAL MISMATCH: FILE data/c1/f3.txt: sealed aa now bb\nSEAL MISMATCH: UNSEALED FILE data/densities.csv\n2 mismatches (900 files, 1000 scenes)\n", "the verification of the CONFIRM-1 seal's 810 files refused (2 lines"),
    ("SEAL2's own file", "SEAL MISMATCH: FILE scripts/bouchet/frz_c2_confirm.sh: sealed aa now bb\n1 mismatches (900 files, 1000 scenes)\n", "the verification of SEAL2 refused (1 lines"),
    ("an unsealed file", "SEAL MISMATCH: UNSEALED FILE scripts/new.sh\n1 mismatches (900 files, 1000 scenes)\n", "the verification of SEAL2 refused (1 lines"),
    ("META.json", "SEAL MISMATCH: META.json does not hash to the sealed meta_sha256\n", "the verification of SEAL2 refused (1 lines"),
    ("a list", "SEAL MISMATCH: list main/T0.txt does not hash to the sealed value\n", "the verification of SEAL2 refused (1 lines"),
    ("both", "SEAL MISMATCH: FILE data/c1/f3.txt: sealed aa now bb\nSEAL MISMATCH: META.json does not hash to the sealed meta_sha256\nSEAL MISMATCH: list main/T0.txt does not hash\n", "BOTH verifications refused: the CONFIRM-1 seal's 810 files (1 lines) and SEAL2 (2 lines"),
    ("no mismatch line", "seal verified (900 files, 1000 scenes)\nsomething else failed\n", "not determinable: the first job's log"),
    ("no log", None, "not determinable: the first job's log"),
]


@pytest.mark.parametrize("what,log,text", WHICH_CASES, ids=[x[0] for x in WHICH_CASES])
def test_the_second_submission_says_which_verification_of_the_first_job_refused(box, what, log, text):
    lj, ids, arms, armsdep, oldcol, follow = launch_with_a_refused_root(box, "rep2")
    if log is not None:
        first_job_log(box, ids, log)
    r = run_resubmit(box, "rep2", DRYRUN="1")
    assert r.returncode == 0, r.stderr
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("second submission of the root rep2")][0]
    assert f"first job {ids[0]} FAILED ({text}" in line, line
    assert (what != "no log" or "is missing" in line) and (what != "no mismatch line" or "shows no SEAL MISMATCH line" in line)


def test_the_record_of_the_second_submission_says_which_verification_refused(box):
    lj, ids, arms, armsdep, oldcol, follow = launch_with_a_refused_root(box, "rep2")
    first_job_log(box, ids, "SEAL MISMATCH: FILE scripts/bouchet/frz_c2_confirm.sh: sealed aa now bb\n1 mismatches (900 files, 1000 scenes)\n")
    r = run_resubmit(box, "rep2")
    assert r.returncode == 0, r.stderr + r.stdout
    rec = json.loads((box.base / "RESUBMIT_rep2.json").read_text())
    assert rec["refused_verification"].startswith("the verification of SEAL2 refused (1 lines") and "the verification of SEAL2 refused" in r.stdout


def test_a_new_seal_needs_the_rules_file_beside_the_launcher(template, tmp_path):
    b = Box(template, tmp_path, no_once=True)
    r = b.run({"NEWSEAL": "1", "NEWSEAL_LOG": NEWLOG}, args=[str(b.code), str(b.sealdir)])
    assert r.returncode == 2 and "frz_c2_once.sh is missing" in r.stderr and not b.calls()



# ---- version 7: the arm scorer's job is submitted HELD and released by its own command; the marker job records the release; the hold list and the S18 adapter are required, hashed and deployed
def test_the_arm_scorers_job_is_submitted_held_waits_for_everything_and_the_launcher_never_releases_it(template, tmp_path):
    box = Box(template, tmp_path)
    r = box.run()
    assert r.returncode == 0, r.stderr
    cs = box.calls()
    arms = [c for c in cs if c["argv"].endswith("frz_c2_arms.sbatch")]
    gate = [c for c in cs if c["name"] == "fz2_gate"][0]
    assert len(arms) == 1 and arms[0]["argv"].startswith("--parsable --hold --dependency=afterany:") and "--hold" in gate["argv"]
    lj = json.loads((box.base / "LAUNCH.json").read_text())
    mk = cs[-1]
    assert lj["arms"] == arms[0]["id"] and lj["gate"] == gate["id"] and lj["marker"] == mk["id"] and arms[0]["id"] in lj["all_jobs"].split()
    waits = set(arms[0]["dep"][1].split(":"))
    assert gate["id"] not in waits and mk["id"] not in waits and len(waits) >= 10                                      # every root's scorer and collector, nothing else
    assert arms[0]["id"] in set(mk["dep"][1].split(":")) and arms[0]["dep"][0] == "afterany" and mk["dep"][0] == "afterany"   # the marker job waits for the held job, in any end state
    assert box.log("scontrol.log") == [f"release {gate['id']}"]                                                          # the launcher releases the gate and nothing else


def test_the_launcher_refuses_without_the_release_command(template, tmp_path):
    refused_with(Box(template, tmp_path, no_release=True), "frz_c2_arms_release.sh is missing")


def test_a_lost_gate_is_not_followed_by_a_second_issue_of_the_launcher(template, tmp_path):
    box = Box(template, tmp_path)
    r = box.run()
    assert r.returncode == 0, r.stderr
    n = len(box.calls())
    assert not (box.base / "GATE_CHECK.json").exists() and not (box.base / "GATE_CANCELLED").exists()                     # the gate job was killed: it wrote nothing
    r2 = box.run({"RELAUNCH": "1", "RELAUNCH_LOG": RELOG})
    assert r2.returncode == 2 and "GATE_CANCELLED" in r2.stderr and len(box.calls()) == n, r2.stderr


def test_the_marker_job_records_when_the_held_job_was_released_and_by_which_log(tmp_path):
    d = tmp_path / "m"
    d.mkdir()
    shutil.copy(SCR / "frz_c2_done.sh", d / "frz_c2_done.sh")
    place(tmp_path / "mbin" / "sacct", f"#!/bin/bash\ncat <<'EOT'\n{OK_TABLE}EOT\n")

    def first(name, files):
        b = tmp_path / name
        b.mkdir()
        for k, v in files.items():
            (b / k).write_text(v)
        r = subprocess.run(["bash", str(d / "frz_c2_done.sh"), str(b), "1,2,3"], env={**os.environ, "PATH": f"{tmp_path / 'mbin'}:{os.environ['PATH']}"}, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return (b / "RUN_DONE").read_text().splitlines()[0]
    assert first("a", {}).endswith(" arms_release=none arms_release_log=none")
    assert first("b", {"ARMS.RELEASED": "ARMS_RELEASED 2026-12-09T14:05:00-06:00 job=9100 log=/x/y/release_log.txt header=2026-12-09_14:00_CST\n"}).endswith(" arms_release=2026-12-09T14:05:00-06:00 arms_release_log=/x/y/release_log.txt")


HOLD_LIST, S18_ADAPTER = "results/frozen2/hold_families.txt", "pipeline/eval/c2_s18_adapt.py"


def test_the_hold_family_list_and_the_s18_adapter_are_required_hashed_by_both_presets_and_deployed():
    listed = K.parse_required((SCR / "frz_c2_required_paths.txt").read_text())
    assert {HOLD_LIST, S18_ADAPTER, "pipeline/eval/c2_s18.py", "scripts/bouchet/frz_c2_arms_release.sh", "scripts/bouchet/frz_c2_stage2_release.sh"} <= set(listed) and len(listed) == len(set(listed))
    seal_sh = (SCR / "frz_c2_seal.sh").read_text()
    real, rehearsal = seal_sh.split("\n  rehearsal)")[0], seal_sh.split("\n  rehearsal)")[1]
    for name, text in (("real", real), ("rehearsal", rehearsal)):
        extras = [x for x in re.findall(r'--extra ([^\s"]+)', text) if not x.startswith("$")]
        assert HOLD_LIST in extras, name
        assert K.would_hash([HOLD_LIST, S18_ADAPTER, "scripts/bouchet/frz_c2_arms_release.sh"], extras) == {HOLD_LIST, S18_ADAPTER, "scripts/bouchet/frz_c2_arms_release.sh"}, name
    paths = re.search(r'DEPLOY_PATHS=\$\{DEPLOY_PATHS:-"([^"]*)"\}', (SCR / "frz_c2_deploy.sh").read_text()).group(1).split()
    assert HOLD_LIST in paths and "pipeline" in paths and "scripts" in paths
    for p in (HOLD_LIST, S18_ADAPTER):
        assert (SCR.parents[1] / p).is_file()
