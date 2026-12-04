#!/usr/bin/env python3
"""Read-only inventory of the tracked tree for docs/CLEANUP_PLAN.md (track MAIN/cleanup).

    python3 pipeline/tools/cleanup_inventory.py [--commit HEAD] [--out results/cleanup/inventory.tsv] [--report /tmp/cleanup_report.json]

Reads `git ls-tree` of --commit (written into the TSV header), the working tree's untracked files, the sealed file list of
results/confirm/sealed/SEAL.json and the text of every tracked document, script and python file.  It writes the TSV (and, with
--report, one JSON) and moves, deletes and edits nothing.  Pure standard library; no pipeline import.  Sealed rule: the class of a
sealed file is computed like any other; the plan only schedules sealed files for the phase after the sealed analyses.

Columns: path, size, last_commit, track, referenced_by, sealed, class, reason.
  referenced_by = "D<n> R<n> T<n> I<n> J<n> ex=<one example>" where
    D = documents (docs/**.md, root *.md, results/*.md), R = reports (results/<track>/**.md), T = tests, I = python imports (or `-m`/path strings in
    python code), J = job scripts (scripts/**, server/**), C = /home/nate/Thesis/COORDINATION.md (outside the repo; protects, never evidences).  A suffix "d" on a count (D3d) means the reference is through a cited
    DIRECTORY of depth >= 3 (results/<track>/<sub>/), never through the bare results/<track>/.
Classes: CORE, EVIDENCE, ARCHIVE, REMOVE, UNSURE (definitions at the top of docs/CLEANUP_PLAN.md).
"""
from __future__ import annotations

import argparse
import ast
import bisect
import collections
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEAL = "results/confirm/sealed/SEAL.json"
TOP = ("pipeline", "scripts", "docs", "results", "capture-app", "data", "server")


def git(*a: str, z: bool = False) -> str:
    return subprocess.run(["git", "-c", "core.quotepath=off", "-C", str(ROOT), *a], capture_output=True, text=True, check=True).stdout


# ---------------------------------------------------------------------------------------------------------------- tracked files
def load_tree(commit: str):
    out = git("ls-tree", "-r", "-l", "-z", commit)
    files = {}
    for rec in out.split("\0"):
        if not rec:
            continue
        meta, path = rec.split("\t", 1)
        mode, typ, sha, size = meta.split()
        if typ != "blob":
            continue
        files[path] = (int(size) if size != "-" else 0, sha, mode)
    return files


def last_dates(commit: str) -> dict[str, str]:
    out = git("log", commit, "--format=@@%ad", "--date=short", "--name-only", "--no-renames")
    d, cur = {}, ""
    for line in out.splitlines():
        if line.startswith("@@"):
            cur = line[2:]
        elif line and line not in d:
            d[line] = cur
    return d


def untracked() -> list[str]:
    out = git("status", "--porcelain", "--untracked-files=all")
    return sorted(l[3:] for l in out.splitlines() if l.startswith("??"))


def read_blobs(items: dict[str, str], limit: int = 4_000_000) -> dict[str, str]:
    """{path: blob sha} -> {path: text} through one `git cat-file --batch` process."""
    proc = subprocess.Popen(["git", "-C", str(ROOT), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    out = {}
    assert proc.stdin and proc.stdout
    for path, sha in items.items():
        proc.stdin.write(sha.encode() + b"\n")
        proc.stdin.flush()
        head = proc.stdout.readline().split()
        n = int(head[2])
        data = proc.stdout.read(n)
        proc.stdout.read(1)
        out[path] = data[:limit].decode("utf-8", "replace")
    proc.stdin.close()
    proc.wait()
    return out


# ---------------------------------------------------------------------------------------------------------------- python modules
def module_names(path: str) -> list[str]:
    """Dotted names under which a tracked .py file can be imported (pipeline/ is on sys.path; tests dir for bare test helpers)."""
    p = Path(path)
    if p.suffix != ".py":
        return []
    parts = list(p.with_suffix("").parts)
    names = []
    if parts[0] == "pipeline":
        rel = parts[1:]
        if rel and rel[-1] == "__init__":
            rel = rel[:-1]
        if rel:
            names += [".".join(rel), ".".join(["pipeline"] + rel)]
        if len(rel) == 2 and rel[0] == "tests":
            names.append(rel[1])  # pytest rootdir insertion: tests/ helpers import bare (`from _data_gate import ...`)
    elif parts[0] in ("scripts", "server"):
        rel = parts[:-1] if parts[-1] == "__init__" else parts
        names.append(".".join(rel))
        if parts[0] == "scripts" and len(parts) >= 3:
            names.append(parts[-1])  # sibling bare imports inside scripts/<dir>/
    return names


class ModuleIndex:
    def __init__(self, pyfiles: list[str]):
        self.m2f: dict[str, list[str]] = collections.defaultdict(list)
        for f in pyfiles:
            for n in module_names(f):
                self.m2f[n].append(f)

    def resolve(self, name: str, importer: str) -> list[str]:
        c = self.m2f.get(name, [])
        if len(c) <= 1:
            return c
        d = str(Path(importer).parent)  # ambiguity (bare names): prefer the importer's directory
        near = [x for x in c if str(Path(x).parent) == d]
        return near or c


def _top_level_nodes(tree: ast.AST):
    """Statements executed at import time: module body including if / try / with / for blocks and class bodies, but not function bodies."""
    stack = list(getattr(tree, "body", []))
    while stack:
        n = stack.pop()
        yield n
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        for ch in ast.iter_child_nodes(n):
            if isinstance(ch, ast.stmt):
                stack.append(ch)


def py_imports(src: str, importer: str, idx: ModuleIndex, texts: dict[str, str] | None = None, top_only: bool = False) -> tuple[set[str], list[str]]:
    """(resolved imported files, unresolved internal module names); top_only = only imports that run at import time (not inside functions)."""
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return set(), []
    pkg = [p for p in Path(importer).with_suffix("").parts[:-1]]
    if pkg and pkg[0] == "pipeline":
        pkg = pkg[1:]
    got: set[str] = set()
    unresolved: list[str] = []
    internal_top = {"eval", "foodscan", "synth", "synth_learn", "seg3d", "tools", "tests", "amodal", "pipeline", "server"}

    def add(name: str):
        r = idx.resolve(name, importer)
        got.update(r)
        return bool(r)

    for node in (_top_level_nodes(tree) if top_only else ast.walk(tree)):
        if isinstance(node, ast.Import):
            for a in node.names:
                ok = add(a.name)
                if not ok and a.name.split(".")[0] in internal_top and a.name.split(".")[0] != "tests":
                    unresolved.append(a.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = pkg[: len(pkg) - (node.level - 1)] if node.level > 1 else pkg
                mod = ".".join(base + ([node.module] if node.module else []))
            else:
                mod = node.module or ""
            if not mod:
                continue
            ok = add(mod)
            pkg_inits = [x for x in idx.resolve(mod, importer) if x.endswith("__init__.py")]
            for a in node.names:
                if add(f"{mod}.{a.name}"):
                    ok = True
                elif pkg_inits and a.name != "*" and texts is not None and not re.search(r"\b%s\b" % re.escape(a.name), texts.get(pkg_inits[0], "")):
                    unresolved.append(f"{mod}.{a.name}")  # `from pkg import name`: no such submodule and the package does not define it
            top = mod.split(".")[0]
            if not ok and (top in internal_top or node.level) and top != "tests":
                unresolved.append(mod)
        elif isinstance(node, ast.Call):
            f = node.func
            nm = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            if nm in ("import_module", "__import__") and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                add(node.args[0].value)
    return got, unresolved


# ---------------------------------------------------------------------------------------------------------------- text references
TOKEN = re.compile(r"[\w$./{},*\-+?]+")
ROOT_RE = re.compile(r"(?:^|[^\w])((?:%s)/[^\s`'\"()<>\[\]|;]*)" % "|".join(TOP))


def brace_expand(s: str, limit: int = 64) -> list[str]:
    m = re.search(r"\{([^{}]*)\}", s)
    if not m or limit <= 1:
        return [s]
    out = []
    for alt in m.group(1).split(","):
        out += brace_expand(s[: m.start()] + alt + s[m.end():], limit // max(1, len(m.group(1).split(","))))
    return out[:limit]


def candidates(text: str):
    """Yield normalised path-ish candidates found in a text: ('path', p) rooted at a top dir, ('mod', dotted), ('base', name.ext)."""
    for raw in TOKEN.findall(text):
        t = raw.strip(".,:;)(=+-")
        if len(t) < 4:
            continue
        pieces = brace_expand(t) if "{" in t else ([x for x in t.split(",") if x] if "," in t and "{" not in t else [t])
        for p in pieces:
            p = p.strip(".,:;")
            m = ROOT_RE.search(p) if "/" in p else None
            if m:
                q = m.group(1).rstrip(".,:;")
                yield ("path", q)
                continue
            if re.fullmatch(r"[A-Za-z_][\w]*(\.[A-Za-z_]\w*)+", p) and not re.search(r"\.(py|md|json|csv|txt|sh|sbatch|pkl|npz|jsonl|png|jpg|out|log|yaml|tsv|swift)$", p):
                yield ("mod", p)
            if re.fullmatch(r"[\w\-.]+\.(py|sh|sbatch|json|csv|txt|yaml|b64|bin|npz|pkl|log)", p):
                yield ("base", p)
            if "/" in p:
                q = p.lstrip("./")
                if re.match(r"(eval|foodscan|synth|synth_learn|seg3d|tools|tests|amodal)/", q):
                    yield ("path", "pipeline/" + q)
                elif re.match(r"(bouchet)/", q):
                    yield ("path", "scripts/" + q)


class RefIndex:
    def __init__(self, tracked: set[str]):
        self.tracked = tracked
        self.sorted = sorted(tracked)
        self.dirs: set[str] = set()
        for f in tracked:
            parts = f.split("/")
            for i in range(1, len(parts)):
                self.dirs.add("/".join(parts[:i]))
        base = collections.defaultdict(list)
        for f in tracked:
            base[os.path.basename(f)].append(f)
        self.base = base
        self.mod = collections.defaultdict(list)
        for f in tracked:
            for n in module_names(f):
                self.mod[n].append(f)
        self.exact = collections.defaultdict(lambda: collections.defaultdict(set))   # file -> cat -> sources
        self.dirref = collections.defaultdict(lambda: collections.defaultdict(set))  # dir  -> cat -> sources
        self.dangling = collections.defaultdict(set)                                # missing path -> sources
        self.by_source = collections.defaultdict(set)                               # source -> files it names (exact / glob / module)
        self._globcache: dict[str, list[str]] = {}

    def glob(self, pat: str) -> list[str]:
        if pat in self._globcache:
            return self._globcache[pat]
        lit = re.split(r"[*?\[]", pat, 1)[0]
        lo = bisect.bisect_left(self.sorted, lit)
        hi = bisect.bisect_left(self.sorted, lit + "￿")
        rx = re.compile(fnmatch.translate(pat))
        res = [f for f in self.sorted[lo:hi] if rx.match(f)]
        self._globcache[pat] = res
        return res

    def add_text(self, text: str, cat: str, source: str):
        seen = set()
        for kind, v in candidates(text):
            if (kind, v) in seen:
                continue
            seen.add((kind, v))
            if kind == "path":
                v = v.rstrip("/")
                if "*" in v or "?" in v:
                    for f in self.glob(v):
                        self.exact[f][cat].add(source)
                        self.by_source[source].add(f)
                elif v in self.tracked:
                    self.exact[v][cat].add(source)
                    self.by_source[source].add(v)
                elif v in self.dirs:
                    self.dirref[v][cat].add(source)
                else:
                    hit = False
                    # a cited prefix such as results/x/run_ (pattern fragment) or a name without extension
                    if len(v) > 12:
                        lo = bisect.bisect_left(self.sorted, v)
                        for f in self.sorted[lo:lo + 3]:
                            if f.startswith(v):
                                self.exact[f][cat].add(source)
                                self.by_source[source].add(f)
                                hit = True
                        if not hit and "." in os.path.basename(v):
                            self.dangling[v].add(source)
            elif kind == "mod":
                names = [v, v[len("pipeline."):]] if v.startswith("pipeline.") else [v]
                for n in names:
                    for f in self.mod.get(n, []):
                        self.exact[f][cat].add(source)
                        self.by_source[source].add(f)
            elif kind == "base":
                fs = self.base.get(v, [])
                if len(fs) == 1 and len(v) >= (6 if v.endswith((".py", ".sh", ".sbatch")) else 10):
                    self.exact[fs[0]][cat].add(source)
                    self.by_source[source].add(fs[0])


# ---------------------------------------------------------------------------------------------------------------- tracks
# prefix of the file stem (text before the first underscore) -> track.  Order of resolution: directory rules first, then prefix.
PREFIX_TRACK = {
    # frozen path / confirmation
    "frozen": "frozen", "frz": "frozen", "prereg": "frozen", "audit": "frozen", "confirmcap": "confirm", "confirm": "confirm",
    "valcap": "valcap", "famm": "famm", "heldout": "frozen",
    # capture generators
    "lowring": "lowring", "realsession": "realkit", "coverage": "realkit", "realkit": "realkit",
    # studies
    "bayes": "bayes", "corrfit": "corrfit", "cropname": "cropname", "densagent": "densagent", "dishfit": "dish", "surfbias": "surfbias",
    "gsr": "gsrecon", "heat": "heat", "kcalpath": "kcalpath", "kcalgoal": "kcalgoal", "kcal": "kcal", "lidarsim": "lidarsim", "lidar": "lidarsim",
    "madima": "madima", "zoo": "modelzoo", "name3d": "name3d", "ng2": "name3d", "nightgen": "nightgen", "openassets": "openassets",
    "plating": "plating", "poolwide": "poolwide", "posefix": "posefix", "posecorr": "posefix", "realcheck": "realcheck", "rmask": "realmask",
    "sp2": "samprompt2", "splat": "splatfuse", "tdsim": "tdsim", "mvsgeo": "mvsgeo", "volmodel": "volmodel", "volseg": "volseg",
    "simv2": "simv2", "mf3dplate": "mf3dplate", "mf3d": "metafood3d", "n5k": "n5k", "nv3d": "nv3d", "synthstack": "plated_stack",
    "synthv5": "synth_v5", "synthv6": "synth_v6", "synthv7": "plated_stack", "synthqa": "synth_qa", "v7": "plated_stack", "v5": "synth_v5",
    "samlift": "samlift", "sam3d": "sam3d", "sam3": "sam3_lora", "segb": "segbench", "segbench": "segbench", "seg": "segbench", "sb": "segbench",
    "plated": "plated_stack", "stack": "plated_stack", "food": "food_matching", "fm": "food_matching", "fndds": "food_matching",
    "matching": "food_matching", "multisource": "food_matching", "naming": "food_matching", "gpt": "agentic_food", "agentic": "agentic_food",
    "user": "user_hints", "mass": "mass_model", "honest": "error_budget", "errbudget": "error_budget", "verify2": "error_budget",
    "carvefix": "error_budget", "carve": "error_budget", "hull": "error_budget", "partition": "error_budget", "level": "error_budget",
    "drift": "posefix", "pose": "posefix", "mask": "mask_postproc", "boundary": "boundary_refine", "label": "labelling", "labels": "labelling",
    "lift": "lift", "instance": "lift", "underside": "underside", "robust": "robustness", "nutrition5k": "n5k", "density": "density",
    "runmeal": "main_path", "main": "main_path", "real": "realcheck", "truedepth": "tdsim", "make": "tests_infra", "mesh": "synth_gen",
    "view": "tests_infra", "sensor": "lidarsim", "synth": "synth_gen", "segmethods": "segmethods", "segment": "seg_upgrade", "valcap": "valcap",
    "determinism": "foodscan_core", "container": "foodscan_core", "loader": "foodscan_core", "qa": "synth_gen", "dish": "dish", "sam": "sam3_lora",
    "samprompt": "samprompt", "kcalfb": "kcal", "amodal": "amodal_scene", "volume": "foodscan_core", "data": "tests_infra", "lift": "lift",
    "posefix": "posefix", "seg3d": "seg3d", "init": "infra", "assets": "openassets", "foods": "food_matching", "name": "name3d", "mf3d": "metafood3d", "setup": "infra", "deploy": "infra", "sync": "infra",
    "download": "infra", "gpu": "infra", "fuse": "bayes", "pull": "infra", "plating_local": "plating", "valcap": "valcap", "synth_learn": "volmodel",
}
RESULTS_TRACK = {
    "agentic_food": "agentic_food", "amodal_scene": "amodal_scene", "bayes": "bayes", "confirm": "confirm", "confirmcap": "confirm",
    "corrfit": "corrfit", "corrfit_audit": "corrfit", "corrfit_dual": "corrfit", "corrfit_policy": "corrfit", "corrfit_real": "corrfit",
    "cropname": "cropname", "error_budget": "error_budget", "food_matching": "food_matching", "frozen": "frozen", "gpt_naming": "agentic_food",
    "gsr": "gsrecon", "heat": "heat", "kcalpath": "kcalpath", "lidarsim": "lidarsim", "lift_sweep": "lift", "lowring": "lowring", "madima": "madima",
    "main_path": "main_path", "mass_labels": "mass_model", "mass_model": "mass_model", "metafood3d": "metafood3d", "mvsgeo": "mvsgeo", "n5k": "n5k",
    "n5k_e2e": "n5k", "name3d": "name3d", "nv3d": "nv3d", "openassets": "openassets", "plated_volume": "plated_stack", "plating": "plating",
    "poolwide": "poolwide", "posefix": "posefix", "prereg": "frozen", "progress_figs": "midterm", "real_alt": "realcheck", "real_meals": "main_path",
    "realcheck": "realcheck", "realkit": "realkit", "realmask": "realmask", "realsession": "realkit", "robustness": "robustness", "rq1": "n5k",
    "sam3_lora": "sam3_lora", "sam3d_plated": "sam3d", "sam3d_real": "sam3d", "samlift_split": "samlift", "samprompt": "samprompt", "seg_upgrade": "seg_upgrade",
    "sp2": "samprompt2", "splat": "splatfuse", "surfbias": "surfbias", "synth_v5": "synth_v5", "tdsim": "tdsim", "user_hints": "user_hints", "v7": "plated_stack",
}
DOC_TRACK = {
    "BAYES_FUSION": "bayes", "collection_protocol": "realkit", "CONFIRM_CAPTURE": "confirm", "CONFIRM_PREREG": "confirm", "container_geometry": "foodscan_core",
    "CORRECTION_REFIT_AUDIT": "corrfit", "CORRECTION_REFIT": "corrfit", "COVERAGE_UI": "realkit", "CROP_NAMING": "cropname", "dataset_curation": "synth_gen",
    "demo_device_checklist": "app", "demo_runbook": "app", "DENSITY_AGENT": "densagent", "density": "food_matching", "DISH_SURFACE": "dish",
    "FROZEN_AUDIT": "frozen", "FROZEN_CONFIG": "frozen", "GS_RECON": "gsrecon", "HEATMAP_CONSENSUS": "heat", "implementation_cookbook": "foodscan_core",
    "KCAL_E2E_BASELINE": "kcal", "KCAL_FALLBACK": "kcal", "KCAL_PATHS": "kcalpath", "labelling": "labelling", "lidarsim_evidence_raw": "lidarsim",
    "LIDAR_SIM_V3": "lidarsim", "LOW_RING": "lowring", "MADIMA23": "madima", "model_survey": "survey", "MODEL_ZOO": "modelzoo", "n5k_preregistration": "n5k",
    "NAME_3D": "name3d", "NIGHTGEN": "nightgen", "OPEN_ASSETS": "openassets", "PLATING": "plating", "POOL_WIDENING": "poolwide",
    "POSE_DEPTH_REFINE": "posefix", "progress_report_2026-10-17": "midterm", "progress_report_2026-10-20": "midterm", "REAL_CHECK": "realcheck",
    "REAL_MASKS": "realmask", "REAL_SESSION": "realkit", "REAL_SESSION_PREREG": "realkit", "reconstruction": "foodscan_core",
    "research_pose_estimation": "survey", "research_shape_completion": "survey", "review_2026-10-14_synth_and_pipeline": "synth_gen",
    "SAM_PROMPTING": "samprompt2", "segmentation_robustness": "robustness", "SIM_V2": "simv2", "SPLAT_EXPORT": "splatfuse", "SPLAT_FUSION": "splatfuse",
    "STATE_OF_WORK": "state_of_work", "SURFACE_BIAS": "surfbias", "synthetic_data": "synth_gen", "TRUEDEPTH_CAPTURE": "app", "TRUEDEPTH_SIM": "tdsim",
    "VOLE_MVS": "mvsgeo", "VOLUME_MODEL": "volmodel", "VOLUME_ORACLE_LABELS": "volseg", "CLEANUP_PLAN": "cleanup",
}


def stem_prefix(name: str) -> str:
    s = re.sub(r"\.(py|sh|sbatch|md|json|txt)$", "", name)
    s = re.sub(r"^test_", "", s).lstrip("_")
    return s.split("_")[0].lower()


def track_of(path: str) -> str:
    p = path.split("/")
    if p[0] == "results":
        if len(p) == 2:
            return "root_docs"
        return RESULTS_TRACK.get(p[1], p[1])
    if p[0] == "docs":
        if len(p) > 2:
            return {"midterm": "midterm", "figures": "midterm", "sim_v2": "simv2", "superpowers": "plans"}.get(p[1], p[1])
        return DOC_TRACK.get(re.sub(r"\.md$", "", p[1]), "docs_other")
    if p[0] in ("capture-app", "server"):
        return "app"
    if p[0] == "data":
        return "data"
    if p[0] == "iamges":
        return "midterm"
    if p[0] == "scripts":
        if len(p) > 2 and p[1] == "plating_local":
            return "plating"
        if len(p) > 2 and p[1] == "objcap":
            return "foodscan_core"
        name = p[-1]
        if len(p) > 2 and p[1] == "bouchet":
            if len(p) > 3:
                return PREFIX_TRACK.get(p[2], "infra")
            return PREFIX_TRACK.get(stem_prefix(name), "infra")
        return PREFIX_TRACK.get(stem_prefix(name), "infra")
    if p[0] == "pipeline":
        if len(p) > 1 and p[1] == "foodscan":
            return "foodscan_core"
        if len(p) > 1 and p[1] == "seg3d":
            return "seg3d"
        if len(p) > 1 and p[1] == "amodal":
            return "amodal_scene"
        if len(p) > 1 and p[1] == "synth_learn":
            return "volmodel"
        if len(p) > 1 and p[1] == "synth":
            return "synth_gen" if not p[-1].startswith(("lowring", "plating", "truedepth", "lidar_v3", "simv2")) else PREFIX_TRACK.get(stem_prefix(p[-1]), "synth_gen")
        if len(p) > 2 and p[1] == "eval" and p[2] in ("sam3_lora", "seg_upgrade", "segmethods", "user_hints", "splat_s3d", "sam3d_real"):
            return {"sam3_lora": "sam3_lora", "seg_upgrade": "seg_upgrade", "segmethods": "segmethods", "user_hints": "user_hints", "splat_s3d": "splatfuse", "sam3d_real": "sam3d"}[p[2]]
        if len(p) > 1 and p[1] in ("eval", "tools", "tests"):
            n = p[-1]
            if n == "__init__.py":
                return "infra"
            if len(p) > 3 and p[1] == "tests" and p[2] == "fixtures":
                return {"coverage": "realkit"}.get(p[3], "tests_infra")
            return PREFIX_TRACK.get(stem_prefix(n), "unassigned")
        return "pipeline_other"
    if len(p) == 1:
        return "repo_root"
    return "unassigned"


# ---------------------------------------------------------------------------------------------------------------- track status
# (verdict, status).  verdict: adopted | infra | null (no effect / rejected) | withdrawn | diagnosis | protocol | reference | superseded
# status: live (sealed run, side analyses, or another agent edits it today) | closed.  Read from docs/RESEARCH_HISTORY.md, the study
# documents and COORDINATION.md; "null" tracks are the ones whose code may be archived once nothing else imports it.
TRACK_STATUS = {
    "foodscan_core": ("adopted", "live"), "frozen": ("adopted", "live"), "confirm": ("protocol", "live"), "valcap": ("protocol", "live"),
    "famm": ("protocol", "live"), "lowring": ("adopted", "live"), "realkit": ("protocol", "live"), "app": ("adopted", "live"),
    "main_path": ("adopted", "live"), "data": ("infra", "live"), "synth_gen": ("infra", "live"), "nightgen": ("infra", "closed"),
    "mf3dplate": ("infra", "closed"), "openassets": ("infra", "closed"), "poolwide": ("infra", "closed"), "simv2": ("infra", "closed"),
    "plating": ("null", "closed"), "lidarsim": ("adopted", "closed"), "tdsim": ("infra", "closed"), "segbench": ("infra", "closed"),
    "synth_v5": ("infra", "closed"), "synth_v6": ("infra", "closed"), "synth_qa": ("infra", "closed"), "plated_stack": ("adopted", "closed"),
    "error_budget": ("adopted", "closed"), "food_matching": ("adopted", "closed"), "kcal": ("adopted", "closed"), "kcalpath": ("null", "closed"),
    "kcalgoal": ("null", "closed"), "n5k": ("null", "closed"), "nv3d": ("infra", "closed"), "metafood3d": ("infra", "closed"),
    "user_hints": ("adopted", "live"), "agentic_food": ("null", "closed"), "bayes": ("null", "closed"), "corrfit": ("withdrawn", "closed"),
    "cropname": ("adopted", "closed"), "densagent": ("protocol", "closed"), "dish": ("null", "closed"), "gsrecon": ("null", "closed"),
    "heat": ("null", "live"), "mvsgeo": ("null", "closed"), "modelzoo": ("null", "closed"), "name3d": ("null", "closed"),
    "posefix": ("null", "closed"), "realcheck": ("diagnosis", "closed"), "realmask": ("diagnosis", "closed"), "samprompt2": ("adopted", "closed"),
    "samprompt": ("null", "closed"), "splatfuse": ("null", "closed"), "surfbias": ("null", "closed"), "volmodel": ("null", "closed"),
    "volseg": ("infra", "closed"), "sam3_lora": ("null", "closed"), "sam3d": ("null", "closed"), "seg3d": ("null", "closed"),
    "segmethods": ("null", "closed"), "seg_upgrade": ("adopted", "closed"), "samlift": ("null", "closed"), "lift": ("adopted", "closed"),
    "amodal_scene": ("null", "closed"), "boundary_refine": ("null", "closed"), "mask_postproc": ("null", "closed"), "robustness": ("diagnosis", "closed"),
    "rq1": ("null", "closed"), "mass_model": ("null", "closed"), "underside": ("null", "closed"), "madima": ("diagnosis", "closed"),
    "midterm": ("superseded", "closed"), "plans": ("superseded", "closed"), "labelling": ("infra", "closed"), "density": ("adopted", "closed"), "survey": ("reference", "closed"),
    "tests_infra": ("infra", "live"), "infra": ("infra", "live"), "state_of_work": ("superseded", "closed"), "cleanup": ("protocol", "live"),
}
NULLISH = {"null", "withdrawn", "superseded", "diagnosis"}

# documents: verdict and one line (the proposed docs/INDEX.md row); `banner` = superseded or contradicted claims -> banner proposal
DOC_INFO = {
    "BAYES_FUSION": ("null", "belief fusion is sound, does not improve volume or tell when to stop"),
    "collection_protocol": ("superseded", "2026-10-03 weighing protocol, replaced by REAL_SESSION.md"),
    "CONFIRM_CAPTURE": ("protocol", "CONFIRM low-ring capture generation and QA; sealed set (live)"),
    "CONFIRM_PREREG": ("protocol", "pre-registration of the one FROZEN-1 scoring; sealed, append-only (live)"),
    "container_geometry": ("reference", "2026-09-28 literature notes on containers"),
    "CORRECTION_REFIT": ("withdrawn", "recipe-refit 9.7 % headline withdrawn by the audit; small_gbm 17.2 vs 24.7 stands; box at top already points to the audit"),
    "CORRECTION_REFIT_AUDIT": ("adopted", "independent audit of CORRECTION_REFIT, accepted"),
    "COVERAGE_UI": ("adopted", "scan-coverage guide: core tested on Linux, Apple glue never compiled"),
    "CROP_NAMING": ("adopted", "per-instance crop naming, frozen, TEST once (see doc for the numbers)"),
    "dataset_curation": ("superseded", "2026-10-13 draft, overtaken by NIGHTGEN / POOL_WIDENING / OPEN_ASSETS"),
    "demo_device_checklist": ("adopted", "on-device checklist of the demo app"),
    "demo_runbook": ("adopted", "iPhone-to-calories demo runbook"),
    "DENSITY_AGENT": ("protocol", "pre-registration of an LLM density agent; check RESULTS before citing"),
    "density": ("superseded", "2026-10-16 bulk-density table note, extended by food_matching L1b and the multi-source table"),
    "DISH_SURFACE": ("null", "a_p70 helps bowls only (out of scope), nothing for plates; banner: its gravity-fallback text predates the simulator-artefact correction in SURFACE_BIAS / POSE_DEPTH_REFINE 6.4"),
    "FROZEN_AUDIT": ("adopted", "independent audit of FROZEN-1, accepted"),
    "FROZEN_CONFIG": ("adopted", "FROZEN-1 definition; section 7 table superseded by SEAL.json"),
    "GS_RECON": ("null", "better poses do not move volume (paired -0.8 [-5.0, +1.8])"),
    "HEATMAP_CONSENSUS": ("null", "heatmap consensus does not beat the baseline; H6 follow-up still modified today (live)"),
    "implementation_cookbook": ("reference", "2026-09-28 pycolmap / PromptDA / SAM3 source notes"),
    "KCAL_E2E_BASELINE": ("adopted", "end-to-end plated baseline measured on 69 scenes"),
    "KCAL_FALLBACK": ("adopted", "LLM ingredient breakdown fallback, in the shipped main path"),
    "KCAL_PATHS": ("null", "no alternative conversion beats P1"),
    "labelling": ("superseded", "2026-10-16 labelling tool note for real scans"),
    "lidarsim_evidence_raw": ("reference", "published iPhone LiDAR characterisations"),
    "LIDAR_SIM_V3": ("adopted", "lidar_v3b sensor model (opt-in); banner: sections 4-5 (v3 plate preset) superseded by 8-12"),
    "LOW_RING": ("adopted", "low-ring second capture (T2) used by FROZEN-1 / CONFIRM"),
    "MADIMA23": ("diagnosis", "Madima23 is a single-frame set: the fusion pipeline cannot run on it"),
    "model_survey": ("reference", "2026-09-28 model survey; numbers move fast"),
    "MODEL_ZOO": ("null", "zero-shot screen of open models: nothing adopted"),
    "n5k_preregistration": ("superseded", "2026-10-17 Nutrition5k Phase 2 pre-registration; code removed 12-01"),
    "NAME_3D": ("null", "3D scene input does not name foods better than B0"),
    "NIGHTGEN": ("adopted", "overnight scene generation harness (infra)"),
    "OPEN_ASSETS": ("adopted", "open-licence asset pools and Foodkit validation data (infra, opt-in)"),
    "PLATING": ("null", "untidy plating makes the pipeline ~5 points worse; no touching penalty restored"),
    "POOL_WIDENING": ("adopted", "mesh pool widened to 345 meshes / 75 categories (infra)"),
    "POSE_DEPTH_REFINE": ("null", "H_anchor not supported; banner: sections 1-3 'fused frame 2 deg off up' and '4.4 mm dish height' corrected in 6.4 / 8"),
    "progress_report_2026-10-17": ("superseded", "early progress report; claims superseded (STATE_OF_WORK 2.3)"),
    "progress_report_2026-10-20": ("superseded", "early progress report; claims superseded (STATE_OF_WORK 2.3)"),
    "REAL_CHECK": ("diagnosis", "real-scan check of simulated findings on 2 scans (N = 4 items)"),
    "REAL_MASKS": ("diagnosis", "masks are not the cause of the 11-13 % low volume on the towel scan"),
    "REAL_SESSION": ("protocol", "real capture session checklist, plates only (not yet run)"),
    "REAL_SESSION_PREREG": ("protocol", "pre-registration of the real capture session (not yet run)"),
    "reconstruction": ("superseded", "2026-10-03 reconstruction notes (Object Capture, box scan); pipeline moved to TSDF + carve"),
    "research_pose_estimation": ("reference", "2026-10-17 pose estimation literature notes"),
    "research_shape_completion": ("reference", "2026-10-18 shape completion literature notes"),
    "review_2026-10-14_synth_and_pipeline": ("superseded", "2026-10-14 read-only review of code on a removed branch"),
    "SAM_PROMPTING": ("adopted", "SAM 3 prompting study; P8a frozen into FROZEN-1 (see FROZEN_CONFIG audit ruling)"),
    "segmentation_robustness": ("reference", "2026-09-28 robustness literature and plan"),
    "SIM_V2": ("adopted", "opt-in realism fixes of the generator (recipe v2)"),
    "SPLAT_EXPORT": ("adopted", "splat point sets exported for CLS (other session consumes them)"),
    "SPLAT_FUSION": ("null", "no arm adopted; S24 harmful by the letter of the rule"),
    "STATE_OF_WORK": ("superseded", "2026-12-01 audit snapshot; partly stale (documents the midterm's stale claims)"),
    "SURFACE_BIAS": ("null", "hidden-volume fix arm is a compensation, not a fix"),
    "synthetic_data": ("superseded", "2026-09-28 options note, overtaken by the generator docs"),
    "TRUEDEPTH_CAPTURE": ("adopted", "front TrueDepth capture mode (never compiled)"),
    "TRUEDEPTH_SIM": ("adopted", "simulated TrueDepth vs LiDAR paired comparison"),
    "VOLE_MVS": ("null", "VolE paper's 1.2 % not reproduced (14.5 %)"),
    "VOLUME_MODEL": ("null", "nothing new beats the frozen stack_sam_v2 correction"),
    "VOLUME_ORACLE_LABELS": ("adopted", "error with perfect labels comes from sensor terms, not segmentation"),
    "CLEANUP_PLAN": ("protocol", "this clean-up plan"),
    "PUSH": ("protocol", "clean-push procedure for the public remote (no attribution lines)"),
}
CORE_DOCS = {"FROZEN_CONFIG", "FROZEN_AUDIT", "CONFIRM_PREREG", "CONFIRM_CAPTURE", "REAL_SESSION", "REAL_SESSION_PREREG", "COVERAGE_UI",
             "TRUEDEPTH_CAPTURE", "demo_runbook", "demo_device_checklist", "LOW_RING", "KCAL_FALLBACK"}

CORE_ROOT_RE = re.compile(
    r"^(pipeline/foodscan/|pipeline/eval/(frozen_[a-z0-9_]+|confirmcap|coverage_reader|realsession_[a-z0-9_]+)\.py$|pipeline/synth/lowring(_batch)?\.py$|pipeline/tools/confirmcap_[a-z_]+\.py$|server/|capture-app/)"
)
CORE_JOB_RE = re.compile(r"^scripts/bouchet/(frz_|confirmcap_)")
CORE_RESULT_RE = re.compile(r"^results/(frozen|confirm|confirmcap)/|^results/plated_volume/frozen/stack_sam_v2\.pkl$")
LOG_RE = re.compile(r"\.(out|log|stdout|err)$")
IMG_RE = re.compile(r"\.(png|jpe?g|gif)$", re.I)
LISTERS = {"results/main_path/HISTORY_CUT.md", "results/main_path/MERGE_VERIFY.md"}  # list thousands of paths: not evidence for a single file
OTHER_BRANCHES = {"CLS": "thesis-classical-to-modern-3b34", "FARFIX": "fix/far-flying-pixels"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="results/cleanup/inventory.tsv")
    ap.add_argument("--report", default=None, help="optional JSON with the aggregates used by docs/CLEANUP_PLAN.md")
    ap.add_argument("--coordination", default="/home/nate/Thesis/COORDINATION.md")
    ap.add_argument("--commit", default="HEAD", help="commit whose tree is inventoried (default HEAD; the hash is written into the TSV header)")
    a = ap.parse_args(argv)

    commit = git("rev-parse", a.commit).strip()
    files = load_tree(commit)
    tracked = set(files)
    dates = last_dates(commit)
    seal_obj = json.loads((ROOT / SEAL).read_text())["files"] if (ROOT / SEAL).exists() else {}
    sealed = set(seal_obj)
    seal_null = sorted(k for k, v in seal_obj.items() if v is None)

    # ---- texts
    want = {}
    for p, (sz, sha, mode) in files.items():
        if mode == "120000" or sz > 4_000_000:
            continue
        if p.endswith((".md", ".py", ".sh", ".sbatch")) and not p.startswith("pipeline/seg3d/_vendor"):
            want[p] = sha
    texts = read_blobs(want)
    coord = ""
    if os.path.exists(a.coordination):
        coord = Path(a.coordination).read_text(errors="replace")

    def cat(s: str) -> str | None:
        if s.endswith(".md"):
            return "D" if (not s.startswith("results/") or s.count("/") == 1) else "R"
        if s.endswith(".py"):
            return "T" if "/tests/" in s else "I"
        if s.endswith((".sh", ".sbatch")):
            return "J"
        return None

    R = RefIndex(tracked)
    for s_, t in texts.items():
        c = cat(s_)
        if c:
            R.add_text(t, c, s_)
    if coord:
        R.add_text(coord, "C", "COORDINATION.md")

    pyfiles = [p for p in files if p.endswith(".py") and p.startswith(("pipeline/", "scripts/", "server/"))]
    idx = ModuleIndex(pyfiles)
    imp: dict[str, set[str]] = {}
    imp_top: dict[str, set[str]] = {}
    unresolved: dict[str, list[str]] = {}
    for f in pyfiles:
        if f in texts:
            g, u = py_imports(texts[f], f, idx, texts)
            g.discard(f)
            imp[f] = g
            gt, _ = py_imports(texts[f], f, idx, texts, top_only=True)
            gt.discard(f)
            imp_top[f] = gt
            if u:
                unresolved[f] = sorted(set(u))
    importers = collections.defaultdict(set)
    for f, g in imp.items():
        for h in g:
            importers[h].add(f)

    # ---- other sessions: what their added files import from this checkout
    other_import: dict[str, set[str]] = collections.defaultdict(set)
    other_owned: set[str] = set()
    for who, br in OTHER_BRANCHES.items():
        try:
            base = git("merge-base", commit, br).strip()
            added = [x for x in git("diff", "--name-only", "--diff-filter=A", f"{base}...{br}").splitlines() if x.endswith(".py")]
        except subprocess.CalledProcessError:
            continue
        specs = {}
        for x in added:
            try:
                specs[x] = git("rev-parse", f"{br}:{x}").strip()
            except subprocess.CalledProcessError:
                pass
        bt = read_blobs(specs)
        for x, t in bt.items():
            g, _ = py_imports(t, x, idx, texts)
            for h in g:
                other_import[h].add(who)
            for kind, v in candidates(t):
                if kind == "path" and v in tracked:
                    other_import[v].add(who)
        other_owned |= {x for x in added if x in tracked}

    # ---- CORE closure
    core: dict[str, str] = {}
    queue = collections.deque()
    for f in sorted(tracked):
        if CORE_ROOT_RE.match(f) or CORE_JOB_RE.match(f) or CORE_RESULT_RE.match(f) or f.startswith("data/") or f in (".gitignore", "CLAUDE.md", "README.md"):
            core[f] = "root"
            queue.append(f)
    CMD_MOD = re.compile(r"-m\s+([A-Za-z_][\w.]*)")
    CMD_PY = re.compile(r"python3?\s+(?:-\w+\s+)*([\w$\{\}./\-]+\.py)")
    SCRIPT_TOK = re.compile(r"([\w$\{\}./\-]+\.(?:sh|sbatch))")

    def job_targets(f: str) -> set[str]:
        """Python modules / scripts a job script starts (explicit `-m`, `python x.py`, `bash|sbatch x.sh` tokens; never docstring mentions)."""
        t = texts.get(f, "")
        out = set()
        for m in CMD_MOD.finditer(t):
            out.update(idx.m2f.get(m.group(1), [])[:1])
        for m in CMD_PY.finditer(t):
            cand = [x for x in tracked if x.endswith("/" + os.path.basename(m.group(1))) and x.startswith(("pipeline/", "scripts/"))]
            if m.group(1).startswith(("$", "{")) or "/" in m.group(1):
                tail = re.sub(r"^.*?(pipeline/|scripts/)", r"\1", m.group(1))
                if tail in tracked:
                    cand = [tail]
            out.update(cand if len(cand) == 1 else [])
        for m in SCRIPT_TOK.finditer(t):
            b = os.path.basename(m.group(1))
            cand = [x for x in tracked if x.startswith("scripts/") and os.path.basename(x) == b]
            if len(cand) == 1:
                out.add(cand[0])
        out.discard(f)
        return out

    def run_bfs():
        while queue:
            f = queue.popleft()
            nxt = set(imp.get(f, ()))
            if f.endswith((".sh", ".sbatch")):
                nxt |= job_targets(f)
            if f.endswith((".py", ".sh", ".sbatch")) and not f.startswith("pipeline/tests/"):
                for t in R.by_source.get(f, ()):
                    # CORE code reads data it needs (never documents, other code or arbitrary results)
                    if t.endswith((".md", ".pdf", ".png", ".jpg", ".py", ".sh", ".sbatch", ".swift")):
                        continue
                    if t.startswith(("data/", "pipeline/")) or CORE_RESULT_RE.match(t):
                        nxt.add(t)
            for t in nxt:
                if t in tracked and t not in core and not t.startswith("pipeline/tests/"):
                    core[t] = f"imported/read by {f}"
                    queue.append(t)

    run_bfs()
    # registry loaders: a CORE module that imports every `eval.<prefix>*` module found by pkgutil (posefix_harness.load_arm_modules)
    for f in sorted(k for k in core if k.endswith(".py")):
        t = texts.get(f, "")
        if "iter_modules" in t and "import_module" in t:
            for pref in re.findall(r"startswith\(\"([a-z0-9_]+)\"\)", t):
                for g in sorted(tracked):
                    if g.startswith(f"pipeline/eval/{pref}") and g.endswith(".py") and g not in core:
                        core[g] = f"loaded by the pkgutil registry of {f} (prefix {pref})"
                        queue.append(g)
    run_bfs()
    # job scripts that start a CORE root module directly, tests of CORE
    core_modules = {f for f in core if f.endswith(".py")}
    for f in sorted(tracked):
        if f in core:
            continue
        if f.startswith("scripts/") and f.endswith((".sh", ".sbatch")):
            hit = [t for t in job_targets(f) if CORE_ROOT_RE.match(t) and t.endswith(".py")]
            if hit:
                core[f] = f"starts CORE module {hit[0]}"
    def test_subjects(f: str) -> list[str]:
        tgt = sorted(t for t in imp.get(f, ()) if not t.startswith("pipeline/tests/") and Path(t).name != "__init__.py")
        same = [t for t in tgt if track_of(t) == track_of(f)]
        return same or tgt

    for f in sorted(tracked):
        if f.startswith(("pipeline/tests/", "server/tests/", "pipeline/synth_learn/tests/")) and f.endswith(".py") and f not in core:
            hit = [t for t in test_subjects(f) if t in core_modules]
            if hit:
                core[f] = f"test of CORE module {hit[0]}"
    for f in sorted(tracked):
        if f.startswith("docs/") and f.count("/") == 1 and f.endswith(".md") and Path(f).stem in CORE_DOCS and f not in core:
            core[f] = "document of the frozen path / app / real-session kit"

    # ---- duplicates (identical blobs)
    byblob = collections.defaultdict(list)
    for p, (sz, sha, mode) in files.items():
        if sz > 1024 and mode != "120000":
            byblob[sha].append(p)
    dup_of: dict[str, str] = {}

    def ref_count(p: str) -> int:
        d = R.exact.get(p, {})
        return sum(len(v - {p}) for k, v in d.items())

    # ---- reference summary per file
    def refs_of(p: str):
        out = {c: set() for c in "DRTIJC"}
        dirflag = {c: True for c in "DRTIJC"}
        for c, v in R.exact.get(p, {}).items():
            out[c] |= v - {p}
            if v - {p}:
                dirflag[c] = False
        parts = p.split("/")
        for i in range(3, len(parts)):  # cited directories of depth >= 3 only (results/<track>/<sub>/)
            d = "/".join(parts[:i])
            for c, v in R.dirref.get(d, {}).items():
                out[c] |= v - {p}
        return out, dirflag

    def ref_string(p: str):
        out, dirflag = refs_of(p)
        out["R"] -= LISTERS
        bits = []
        ex = ""
        for c in "DRTIJC":
            n = len(out[c])
            if n:
                bits.append(f"{c}{n}{'d' if dirflag[c] else ''}")
        for c in "DTIJRC":
            if out[c]:
                ex = sorted(out[c])[0]
                break
        return " ".join(bits) if bits else "none", ex, out, dirflag

    # bulk directories: >= 100 tracked files below one directory of depth <= 5
    dircount = collections.Counter()
    for p in tracked:
        parts = p.split("/")
        for i in range(2, min(len(parts), 6)):
            dircount["/".join(parts[:i])] += 1
    def bulk_dir(p: str) -> str:
        parts = p.split("/")
        best = ""
        for i in range(3, min(len(parts), 6)):
            d = "/".join(parts[:i])
            if dircount[d] >= 100 and p.startswith("results/"):
                best = d
        return best

    # ---- inventory rows
    cross_in = collections.defaultdict(lambda: collections.defaultdict(set))
    for f, g in imp.items():
        tf = track_of(f)
        for h in g:
            th = track_of(h)
            if th != tf and h not in core and f not in core and not f.startswith("pipeline/tests/"):
                cross_in[th][h].add(f)

    klass: dict[str, tuple[str, str]] = {}

    deadcalls: dict[str, list[str]] = {}
    for f in tracked:
        if f.startswith("scripts/") and f.endswith((".sh", ".sbatch")) and f in texts:
            t = texts[f]
            dead = []
            for m in re.finditer(r"-m\s+((?:eval|synth|tools|foodscan|seg3d|synth_learn|amodal)\.[A-Za-z0-9_.]+)", t):
                name = m.group(1)
                if not idx.m2f.get(name):
                    dead.append(name)
            for m in re.finditer(r"python3?\s+(?:-u\s+)?((?:pipeline/)?(?:eval|tools|synth|seg3d|synth_learn|amodal)/[A-Za-z0-9_/]+\.py)", t):
                q = m.group(1)
                q = q if q.startswith("pipeline/") else "pipeline/" + q
                if q not in tracked:
                    dead.append(q)
            if dead:
                deadcalls[f] = sorted(set(dead))

    big_text = "\n".join(texts.values()) + "\n" + coord
    dir_files = collections.defaultdict(list)
    for q in tracked:
        dir_files[os.path.dirname(q)].append(q)
    VER = re.compile(r"^(?P<b>.+?)(?:_v\d+|\d)$")

    def version_note(q: str) -> str:
        stem = Path(q).stem
        m = VER.match(stem)
        base_ = m.group("b") if m else stem
        sibs = sorted(x for x in dir_files[os.path.dirname(q)] if x.endswith(Path(q).suffix) and (Path(x).stem == base_ or (VER.match(Path(x).stem) and VER.match(Path(x).stem).group("b") == base_)))
        return f"; version family: {', '.join(os.path.basename(x) for x in sibs)}" if len(sibs) > 1 else ""

    MANUAL_DUP_REMOVE = {"docs/midterm/figures/RESULTS.md": "docs/midterm/RESULTS.md"}
    TRANSPORT_RE = re.compile(r"(sync|deploy|collect|pull)", re.I)

    for p in sorted(tracked):
        sz, sha, mode = files[p]
        tr = track_of(p)
        verdict, status = TRACK_STATUS.get(tr, ("unknown", "closed"))
        rs, ex, out, dirflag = ref_string(p)
        exact_D = bool(R.exact.get(p, {}).get("D", set()) - {p})
        exact_any = any((v - {p} - LISTERS) for c, v in R.exact.get(p, {}).items())
        n_strong = len(out["D"]) + len(out["T"]) + len(out["I"]) + len(out["J"]) + len(out["C"])
        named = exact_any
        near = any((v - {p}) for v in R.dirref.get(os.path.dirname(p), {}).values())
        oth = other_import.get(p)
        ext = os.path.splitext(p)[1].lower()
        is_test = p.startswith(("pipeline/tests/", "server/tests/", "pipeline/synth_learn/tests/")) and ext == ".py"
        base = os.path.basename(p)
        c = None
        why = ""

        # 1. fixed CORE / protected
        if p in core:
            c, why = "CORE", core[p] if core[p] != "root" else "frozen path / app / shipped pipeline / data tree / repo config"
            if p.startswith("docs/") and p.count("/") == 1 and p.endswith(".md"):
                vv, line = DOC_INFO.get(Path(p).stem, ("unknown", "not described"))
                why = f"{core[p]}; verdict={vv}; {line}" + (" [banner proposed]" if vv == "superseded" or "banner" in line else "")
            if p.startswith("data/"):
                why = "data tree hashed by the seal and read by foodscan (data/ is gitignored; this file was force-added)"
            elif p.startswith("results/") and CORE_RESULT_RE.match(p):
                why = "frozen-path result: DEV dry run, rehearsal, seal / CONFIRM capture lists, or the fingerprint-guarded stack"
        elif p == "RESEARCH_HISTORY.md":
            c, why = "EVIDENCE", "record of every dead end; the thesis 'what did not work' table is built from it"
        elif base.startswith("requirements") and base.endswith(".txt"):
            c, why = "CORE", "dependency manifest (README / deploy scripts install from it)"
        # 2. strays
        elif LOG_RE.search(p) and not named and not near and base not in big_text:
            c, why = "REMOVE", "job log of a finished run; neither the file nor its directory is named by any doc, test, script or import; the summary tables hold the numbers; regenerable"
        elif LOG_RE.search(p):
            c, why = "EVIDENCE" if (named or base in big_text) else "ARCHIVE", (f"log named in a doc / script / code ({rs})" if (named or base in big_text) else f"job log whose directory is cited ({rs}); drop only together with the citation")
        elif p.startswith("iamges/"):
            c, why = ("REMOVE", "tracked although `iamges/` is in .gitignore (demo-app snapshot); misspelt directory; nothing references it") if rs == "none" else ("UNSURE", f"in .gitignore but referenced ({rs})")
        elif p in MANUAL_DUP_REMOVE:
            c, why = "REMOVE", f"byte-identical stray copy of {MANUAL_DUP_REMOVE[p]} (git blob equal); nothing but a directory-level citation of docs/midterm/figures/"
        elif base.startswith("Senior_Thesis_FALL2026") and p.startswith("docs/"):
            c, why = "REMOVE", "byte-identical stray copy of the root-level 'Senior_Thesis_FALL2026__Ly__Nate (1).pdf' (both tracked; git blob equal); nothing but a directory-level citation of docs/midterm/figures/"
        elif base.startswith("Senior_Thesis_FALL2026"):
            c, why = "UNSURE", "the thesis proposal PDF (owner's document; *.pdf is in .gitignore, force-added; the repo is public): keep, move to docs/ (rename, drop ' (1)') or untrack"
        elif p.startswith("docs/") and p.count("/") == 1 and ext == ".md":
            stem = Path(p).stem
            vv, line = DOC_INFO.get(stem, ("unknown", "not described"))
            c = "EVIDENCE"
            why = f"verdict={vv}; {line}" + (" [banner proposed]" if vv == "superseded" or "banner" in line else "")
        elif ext in (".pdf", ".pptx") and p.startswith("docs/midterm/"):
            c, why = "UNSURE", "submitted midterm artefact (binary of a gitignored type, force-added); decide whether it moves to a release asset"
        elif tr == "midterm" and p.startswith("docs/midterm/"):
            c, why = "ARCHIVE", "frozen midterm snapshot (stale: main.tex 'Advisor: TODO', volume method superseded); keep in place, add banner"
        elif tr == "midterm":
            c, why = ("ARCHIVE", "figure of the midterm / early progress reports; keep in place") if rs != "none" else ("UNSURE", "figure with no reference (regenerable? check the pptx / thesis sources)")
        elif p.startswith("docs/superpowers/"):
            c, why = "ARCHIVE", "executed agent plan / design spec; outcome recorded in RESEARCH_HISTORY.md; keep in place or docs/archive/"
        elif p.startswith("docs/"):
            c, why = ("EVIDENCE", f"figure / table of study track {tr} ({rs})") if (rs != "none" or tr in TRACK_STATUS and tr != "midterm") else ("UNSURE", "docs asset with no reference")
        # 4. results
        elif p.startswith("results/"):
            if p.count("/") == 1:
                c, why = "EVIDENCE", "top-level results summary (cited by documents; some paths in it point to code removed on 12-01)"
            elif ext == ".py":
                c, why = ("EVIDENCE", f"analysis script kept beside its outputs, named by {ex}") if named else ("UNSURE", f"script inside results/ that no document names ({rs}); decide with the owning track's doc")
            else:
                bd = bulk_dir(p)
                if sz > 1024 and len(byblob.get(sha, [])) > 1:
                    group = sorted(byblob[sha])
                    dup_of[p] = max(group, key=lambda q: (ref_count(q), -len(q), q))
                n_dup = len(byblob.get(sha, [])) if sz >= 20_000 else 0
                tag = f" [byte-identical to {dup_of[p]}]" if p in dup_of and dup_of[p] != p and sz >= 20_000 else ""
                named_code = named or out["T"] or out["I"] or out["J"]
                if n_dup > 1 and not named_code and not p.startswith("results/frozen") and dup_of.get(p) != p:
                    c, why = "UNSURE", f"byte-identical copy of {dup_of[p]}; neither is named: confirm that equality is expected (copy error?)"
                elif named_code:
                    c, why = "EVIDENCE", f"cited result of track {tr} ({rs}){tag}"
                elif near and any((v - {p}) for k_, v in R.dirref.get(os.path.dirname(p), {}).items() if k_ in "DRIJT"):
                    c, why = "EVIDENCE", f"result of track {tr} in a directory that a document / script cites ({rs}); file not named (weak){tag}"
                elif bd or verdict in NULLISH:
                    c, why = "ARCHIVE", (f"raw / intermediate dump inside {bd}/ ({dircount[bd]} files)" if bd else f"intermediate of closed {verdict} track {tr}") + f"; not named by any doc ({rs}); stays in place (docs cite the paths), optional tarball{tag}"
                else:
                    c, why = "EVIDENCE", f"result of track {tr} ({rs}); file not named, its directory is cited (weak){tag}"
        # 5. scripts
        elif p.startswith("scripts/"):
            dead = deadcalls.get(p)
            if dead and n_strong == 0 and not exact_D:
                c, why = "REMOVE", f"dead entry point: calls code removed on 12-01 ({', '.join(dead[:2])}); no doc, test or script names it"
            elif dead:
                c, why = "ARCHIVE", f"calls removed code ({', '.join(dead[:2])}) but is cited ({rs}); the doc's rerun command is already broken; keep for the record"
            elif n_strong == 0 and not out["R"] and tr != "infra":
                if ext == ".md":
                    c, why = "UNSURE", "README of a job family that no document names; fold into the track's doc or archive"
                elif TRANSPORT_RE.search(base) and status == "closed" and ext in (".sh", ".sbatch"):
                    c, why = "REMOVE", "per-track rsync / deploy / collect helper of a closed track; superseded by the git-archive deploy of CLAUDE.md and frz_deploy.sh; no doc, test or script names it"
                else:
                    c, why = "UNSURE", "no reference found (path, module, basename); orchestration / analysis helper that may have produced a table, or be started by hand: decide with the track's doc"
            elif ext == ".md":
                c, why = "EVIDENCE", f"README of the job family of track {tr}, cited ({rs})"
            elif status == "live":
                c, why = "EVIDENCE", f"job / helper script of live track {tr} ({rs})"
            elif verdict in NULLISH:
                c, why = "ARCHIVE", f"job script of closed {verdict} track {tr} ({rs})"
            else:
                c, why = "EVIDENCE", f"job script that produced cited numbers of track {tr} ({rs})"
        # 6. pipeline
        elif p.startswith("pipeline/tests/fixtures/"):
            c, why = ("CORE", "fixture of a CORE test") if tr in ("realkit", "frozen", "confirm") else ("EVIDENCE", f"fixture of track {tr}")
        elif p.startswith("pipeline/"):
            if is_test:
                c, why = "EVIDENCE", "test (class settled in the second pass)"
            elif ext == ".py":
                inb = importers.get(p, set()) - {p}
                has_main = "__main__" in texts.get(p, "")
                if oth:
                    c, why = "EVIDENCE", f"other session ({'/'.join(sorted(oth))}) imports or reads it: leave"
                elif not inb and n_strong == 0 and not out["R"] and base != "__init__.py":  # n_strong includes COORDINATION mentions
                    c, why = "REMOVE", ("dead entry point: has a __main__ block" if has_main else "library module nothing imports") + "; no doc, test, script, import or COORDINATION entry names it (path, module, basename checked)"
                elif verdict in NULLISH and status == "closed" and not cross_in.get(tr, {}).get(p):
                    c, why = "ARCHIVE", f"experiment code of closed {verdict} track {tr}; no other track imports it ({rs})"
                elif cross_in.get(tr, {}).get(p):
                    f0 = sorted(cross_in[tr][p])[0]
                    c, why = "EVIDENCE", f"shared: imported by another track ({track_of(f0)}: {os.path.basename(f0)}); stays in place"
                else:
                    c, why = "EVIDENCE", f"code of {verdict} / {status} track {tr} that produced cited numbers ({rs})"
            else:
                if rs != "none":
                    c, why = ("EVIDENCE" if status == "live" or verdict not in NULLISH else "ARCHIVE"), f"non-code file of track {tr} ({rs})"
                else:
                    c, why = "UNSURE", "non-code file under pipeline/ with no reference found (path or basename)"
        elif p.startswith(("capture-app/", "server/")):
            c, why = "CORE", "capture app / demo server"
        else:
            c, why = "UNSURE", "uncategorised"
        if c in ("REMOVE", "ARCHIVE") and ext in (".py", ".sh", ".sbatch"):
            vn = version_note(p)
            if vn and c == "REMOVE":
                fam = [x for x in dir_files[os.path.dirname(p)] if x.endswith(ext) and VER.match(Path(x).stem) and VER.match(Path(x).stem).group("b") == (VER.match(Path(p).stem).group("b") if VER.match(Path(p).stem) else "")]
                def vnum(x):
                    m_ = re.search(r"_v(\d+)$|(\d)$", Path(x).stem)
                    return int(m_.group(1) or m_.group(2)) if m_ else 1
                if fam and vnum(p) >= max(vnum(x) for x in fam):
                    c, why = "UNSURE", why.replace("dead entry point", "newest version of its family, unreferenced (unfinished? superseded by nothing)").replace("library module nothing imports", "newest version of its family, nothing imports it")
                elif fam:
                    why += f"; superseded by {os.path.basename(max(fam, key=vnum))}"
            why += vn
        klass[p] = (c, why)

    # second pass: tests follow the class of the code they exercise; then demote ARCHIVE code that a non-archived file imports (fixpoint)
    test_files = [p for p in sorted(tracked) if p not in core and p.startswith(("pipeline/tests/", "server/tests/", "pipeline/synth_learn/tests/")) and p.endswith(".py")]

    def settle_tests():
        for p in test_files:
            tgt = test_subjects(p)
            cl = [klass[t][0] for t in tgt if t in klass]
            tr = track_of(p)
            verdict, status = TRACK_STATUS.get(tr, ("unknown", "closed"))
            if tgt and cl and all(x == "ARCHIVE" for x in cl):
                klass[p] = ("ARCHIVE", f"tests only ARCHIVE code ({os.path.basename(tgt[0])}); moves with the track")
            elif tgt and cl and all(x in ("ARCHIVE", "REMOVE") for x in cl):
                klass[p] = ("ARCHIVE", f"tests code classed ARCHIVE / REMOVE ({os.path.basename(tgt[0])})")
            elif not tgt and verdict in NULLISH and status == "closed":
                klass[p] = ("ARCHIVE", f"test helper / fixture of closed track {tr}")
            else:
                klass[p] = ("EVIDENCE", f"tests {os.path.basename(tgt[0]) if tgt else 'a helper'} (its class: {cl[0] if cl else '?'})")

    for _ in range(12):
        settle_tests()
        changed = False
        for f in sorted(k for k, (c_, _) in klass.items() if c_ == "ARCHIVE" and k.endswith(".py") and k.startswith("pipeline/") and "/tests/" not in k):
            bad = sorted(g for g in importers.get(f, ()) if g != f and klass.get(g, ("EVIDENCE", ""))[0] not in ("ARCHIVE", "REMOVE"))
            named_by = sorted(g for c_ in "ITJ" for g in R.exact.get(f, {}).get(c_, ()) if g != f and g.endswith((".py", ".sh", ".sbatch")) and klass.get(g, ("EVIDENCE", ""))[0] not in ("ARCHIVE", "REMOVE") and track_of(g) != track_of(f))
            if bad:
                klass[f] = ("EVIDENCE", f"imported by non-archived {os.path.basename(bad[0])} ({klass[bad[0]][0]}); stays in place")
                changed = True
            elif named_by:
                klass[f] = ("EVIDENCE", f"named (path / module string) by non-archived {os.path.basename(named_by[0])} of track {track_of(named_by[0])}; stays in place")
                changed = True
        if not changed:
            break
    settle_tests()

    # ---- write rows
    seal_none = sorted(sealed - tracked)
    header = ["path", "size", "last_commit", "track", "referenced_by", "sealed", "class", "reason"]
    lines = []
    for p in sorted(tracked):
        sz, sha, mode = files[p]
        rs, ex, out, dirflag = ref_string(p)
        c, why = klass[p]
        ref = rs + (f" ex={ex}" if ex else "")
        lines.append([p, str(sz), dates.get(p, ""), track_of(p), ref, "yes" if p in sealed else "no", c, why.replace("\t", " ").replace("\n", " ")])
    # untracked
    unt = untracked()
    ulines = []
    for p in unt:
        fp = ROOT / p
        sz = fp.stat().st_size if fp.is_file() else 0
        base = os.path.basename(p)
        if base.startswith("__tracked_surface"):
            c, why = "REMOVE", "stray STL (written Dec 3 00:33 into the current directory; the writer is not in tracked code); not tracked, not referenced: delete from the working tree and add to .gitignore"
        elif p in ("pipeline/tools/cleanup_inventory.py", "results/cleanup/inventory.tsv", "docs/CLEANUP_PLAN.md"):
            c, why = "UNSURE", "this task's own file (committed with explicit paths)"
        elif p.startswith("results/confirm/"):
            c, why = "UNSURE", "rehearsal outputs of the sealed layout under results/confirm (CORE area); uncommitted work of another agent: leave"
        elif p.startswith("scripts/tools/push_clean"):
            c, why = "UNSURE", "MAIN/push work in progress (clean-push script); leave"
        else:
            c, why = "UNSURE", f"uncommitted outputs of live track {track_of(p)} (another agent / session is writing them): leave"
        ulines.append([p, str(sz), "", track_of(p), "n/a", "no", c, why])

    outp = ROOT / a.out
    outp.parent.mkdir(parents=True, exist_ok=True)
    with open(outp, "w", encoding="utf-8") as fh:
        fh.write(f"# cleanup inventory; HEAD {commit}; tracked files {len(lines)}; untracked {len(ulines)}; sealed files in SEAL.json {len(sealed)} (of which {len(seal_none)} are not tracked: {', '.join(seal_none)}; {len(seal_null)} of the sealed paths have hash null = absent at sealing: {', '.join(seal_null)})\n")
        fh.write("# referenced_by: D=documents R=reports in results/ T=tests I=python imports J=job scripts (n distinct sources; suffix d = through a cited directory of depth>=3 only); ex= one example source\n")
        fh.write("# SECTION tracked\n")
        fh.write("\t".join(header) + "\n")
        for l in lines:
            fh.write("\t".join(l) + "\n")
        fh.write("# SECTION untracked (working tree, not in git)\n")
        fh.write("\t".join(header) + "\n")
        for l in ulines:
            fh.write("\t".join(l) + "\n")

    # ---- aggregates
    rep = {"commit": commit}
    agg = collections.defaultdict(lambda: [0, 0])
    agg_sealed = collections.defaultdict(lambda: [0, 0])
    for l in lines:
        agg[l[6]][0] += 1
        agg[l[6]][1] += int(l[1])
        if l[5] == "yes":
            agg_sealed[l[6]][0] += 1
            agg_sealed[l[6]][1] += int(l[1])
    rep["by_class"] = dict(agg)
    rep["by_class_sealed"] = dict(agg_sealed)
    topdir = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    for l in lines:
        t = l[0].split("/")[0] if "/" in l[0] else "(root)"
        topdir[t][l[6]][0] += 1
        topdir[t][l[6]][1] += int(l[1])
    rep["by_topdir"] = {k: dict(v) for k, v in topdir.items()}
    # phase-1 candidates: REMOVE and not sealed
    rep["phase1"] = [(l[0], int(l[1]), l[7]) for l in lines if l[6] == "REMOVE" and l[5] == "no"]
    rep["later_remove_sealed"] = [(l[0], int(l[1]), l[7]) for l in lines if l[6] == "REMOVE" and l[5] == "yes"]
    # per-track move table (ARCHIVE code of pipeline/)
    doc_lines = collections.defaultdict(list)
    for s_, t in texts.items():
        if cat(s_) in ("D", "R", "J"):
            doc_lines[cat(s_)].append((s_, t))
    tr_rep = {}
    for tr in sorted({track_of(f) for f in tracked}):
        arch_code = sorted(f for f in tracked if track_of(f) == tr and klass[f][0] == "ARCHIVE" and f.endswith(".py") and f.startswith("pipeline/") and "/tests/" not in f)
        arch_tests = sorted(f for f in tracked if track_of(f) == tr and klass[f][0] == "ARCHIVE" and f.endswith(".py") and "/tests/" in f)
        arch_jobs = sorted(f for f in tracked if track_of(f) == tr and klass[f][0] == "ARCHIVE" and f.startswith("scripts/"))
        if not (arch_code or arch_tests or arch_jobs):
            continue
        mv = set(arch_code) | set(arch_tests)
        intra = sum(1 for f in mv for g in imp.get(f, ()) if g in mv)
        outbound = sorted({g for f in mv for g in imp.get(f, ()) if g not in mv})
        stems = {Path(f).stem for f in arch_code}
        pure_from = mixed_from = plain_import = 0
        for f in sorted(mv):
            try:
                tree_ = ast.parse(texts.get(f, ""))
            except SyntaxError:
                continue
            pkg_ = [x for x in Path(f).with_suffix("").parts[:-1]]
            if pkg_ and pkg_[0] == "pipeline":
                pkg_ = pkg_[1:]
            for node in ast.walk(tree_):
                if isinstance(node, ast.Import):
                    flags = [any(t in mv for t in idx.resolve(a_.name, f)) for a_ in node.names]
                    if any(flags):
                        plain_import += 1
                elif isinstance(node, ast.ImportFrom):
                    if node.level:
                        base_ = pkg_[: len(pkg_) - (node.level - 1)] if node.level > 1 else pkg_
                        mod_ = ".".join(base_ + ([node.module] if node.module else []))
                    else:
                        mod_ = node.module or ""
                    flags = []
                    for a_ in node.names:
                        tg = idx.resolve(f"{mod_}.{a_.name}", f) or idx.resolve(mod_, f)
                        flags.append(any(t in mv for t in tg))
                    if flags and all(flags):
                        pure_from += 1
                    elif any(flags):
                        mixed_from += 1
        pat = re.compile(r"(?:eval|tools|synth|seg3d|synth_learn)\.(%s)\b|/(%s)\.py\b" % ("|".join(map(re.escape, stems)) or "^$", "|".join(map(re.escape, stems)) or "^$"))
        d_sites = j_sites = 0
        d_docs = set()
        for c_, key in (("D", "docs"), ("R", "docs"), ("J", "jobs")):
            for s_, t in doc_lines[c_]:
                if s_ in mv or s_ in arch_jobs:
                    continue
                n = len(pat.findall(t))
                if n:
                    if c_ == "J":
                        j_sites += n
                    else:
                        d_sites += n
                        d_docs.add(s_)
        tr_rep[tr] = {
            "code_files": len(arch_code), "test_files": len(arch_tests), "job_files": len(arch_jobs),
            "mb": round(sum(files[f][0] for f in arch_code + arch_tests + arch_jobs) / 1e6, 3),
            "sealed": sum(1 for f in arch_code + arch_tests + arch_jobs if f in sealed),
            "intra_import_edges": intra, "from_imports_to_rewrite": pure_from, "from_imports_to_split_by_hand": mixed_from, "plain_imports_to_rewrite": plain_import,
            "imports_out_to_staying_code": len(outbound), "doc_command_sites": d_sites, "docs_to_edit": len(d_docs),
            "job_script_sites_outside_track": j_sites,
            "stays_core_files_of_track": sum(1 for f in tracked if track_of(f) == tr and klass[f][0] == "CORE" and f.startswith("pipeline/")),
            "stays_evidence_code_of_track": sum(1 for f in tracked if track_of(f) == tr and klass[f][0] == "EVIDENCE" and f.endswith(".py") and f.startswith("pipeline/") and "/tests/" not in f),
            "verdict": TRACK_STATUS.get(tr, ("?", "?"))[0],
        }
    rep["tracks"] = tr_rep
    # tests that fail on import / skip because their target is gone: unresolved internal imports
    rep["unresolved_imports"] = unresolved
    # largest tracked files and directories
    rep["largest_files"] = sorted(((files[p][0], p) for p in tracked), reverse=True)[:25]
    dsz = collections.Counter()
    for p in tracked:
        parts = p.split("/")
        for i in range(1, min(len(parts), 3)):
            dsz["/".join(parts[:i])] += files[p][0]
    rep["largest_dirs"] = dsz.most_common(25)
    rep["dangling_refs"] = {k: sorted(v)[:2] for k, v in list(R.dangling.items())}
    ddoc = collections.defaultdict(set)
    for k, v in R.dangling.items():
        if k.startswith(("pipeline/", "scripts/")) and k.endswith((".py", ".sh", ".sbatch")):
            for src in v:
                if src != "COORDINATION.md" and cat(src) in ("D", "R"):
                    ddoc[src].add(k)
    rep["docs_citing_removed_code"] = {k: len(v) for k, v in sorted(ddoc.items(), key=lambda kv: -len(kv[1]))}
    rep["n_removed_code_paths_cited"] = len({k for v in ddoc.values() for k in v})
    rep["seal_not_tracked"] = seal_none
    rep["tracked_but_ignored"] = [x for x in git("ls-files", "-ci", "--exclude-standard").splitlines()]
    if a.report:
        json.dump(rep, open(a.report, "w"), indent=1, default=list)
    print(f"wrote {outp} ({len(lines)} tracked + {len(ulines)} untracked rows) at HEAD {commit[:8]}")
    c = collections.Counter(l[6] for l in lines)
    print(dict(c))
    return 0


if __name__ == "__main__":
    sys.exit(main())
