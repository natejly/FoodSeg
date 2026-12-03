"""Automatic QA gate for synthetic food scenes: orchestrator over synth.qa_geom (3-D geometry checks) and
synth.qa_image (structure / image / render-health checks).

    python -m synth.qa_gate SCENE_DIR... --out QA_DIR [--assets INDEX.jsonl] [--sheet] [--list FILE]
                            [--slice I/N] [--summarize-only] [--no-resume] [--workers N] [--fail-exit]

SCENE_DIR is a scene (has gt.json), or a directory containing scenes (its `scans/` or its children). A scene dir that
is named explicitly but has no gt.json is still run (the structure checks A1/A3 fail it). --list FILE: one scene dir
per line (a `tag<TAB>path` line contributes its last column). --slice I/N: take scenes I::N (cluster CPU array: each
task writes its QA_DIR/<scene>.json only; a final `--summarize-only` pass aggregates every QA_DIR/*.json into
summary.json / summary.md / passed.txt / failed.txt / thresholds.json).

Verdict: a scene FAILS iff any check has status "fail" (a check that crashes is itself a fail, "<fn>_crashed");
"warn" is recorded and counted but passes; "na" never fails.

Pipeline use: `passed, failed = gate_scenes(scene_dirs)`. Importable without Blender / torch / open3d.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

try:
    from . import qa_colour, qa_geom, qa_image
    from .qa_common import STATUS_ORDER, SceneData
except ImportError as e:      # pragma: no cover - loud on purpose
    try:
        from synth import qa_colour, qa_geom, qa_image          # noqa: F811  (run as a script / other package root)
        from synth.qa_common import STATUS_ORDER, SceneData     # noqa: F811
    except ImportError:
        raise ImportError(f"synth.qa_gate needs the sibling modules synth.qa_geom and synth.qa_image "
                          f"(GEOM_THRESH/IMAGE_THRESH + CHECKS): {e}") from e

__all__ = ["run_scene", "run_set", "merge_summaries", "load_assets", "THRESHOLDS", "GATE_POLICY", "gate_scenes",
           "thresholds_markdown", "expand_scene_dirs", "main"]

# The single documented threshold dict: every entry is commented with its rationale in qa_geom / qa_image.
THRESHOLDS: dict = {**qa_geom.GEOM_THRESH, **qa_image.IMAGE_THRESH, **qa_colour.COLOUR_THRESH}

GATE_POLICY: dict = {
    "fail_statuses": ("fail",),     # the gate fails a scene iff some check is "fail"; warns are recorded only, because
                                    # warn bands are tuned to flag borderline scenes for a human look, not to discard data
    "worst_n": 10,                  # size of the worst-offenders table in summary.json / summary.md
    "sheet_statuses": ("fail", "warn"),    # per-scene contact sheets are written for these verdicts / any warned check
}
_META_FILES = {"summary.json", "thresholds.json"}


# ------------------------------------------------------------------------------------------------------- helpers
def _jsonable(o):
    """Recursively convert numpy / Path / tuple / non-finite floats so json.dumps(strict) works."""
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [_jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return _jsonable(o.tolist())
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        f = float(o)
        return f if math.isfinite(f) else None
    if isinstance(o, Path):
        return str(o)
    return o


def load_assets(path) -> dict | None:
    """Assets index (jsonl, one JSON with "id" per line) -> {id: record}; None if path is None."""
    if path is None:
        return None
    out = {}
    for ln in Path(path).read_text().splitlines():
        ln = ln.strip()
        if ln:
            r = json.loads(ln)
            out[r["id"]] = r
    return out


def _all_checks() -> list:
    out = list(qa_image.CHECKS) + list(qa_geom.CHECKS) + list(qa_colour.CHECKS)
    if os.environ.get("QA_PLATING"):             # opt-in exact-mesh checks for plated scenes (synth.qa_plating)
        from . import qa_plating
        out += list(qa_plating.CHECKS)
    return out


def _volume_summary(scene: SceneData) -> dict:
    items = scene.items
    per = []
    for it in items:
        v = it.get("volume_ml")
        env = it.get("volume_envelope_ml")
        per.append({"id": it.get("id"), "name": it.get("name"), "volume_ml": v,
                    "scene_volume_ml": it.get("scene_volume_ml"), "volume_envelope_ml": env,
                    "hull_volume_ml": it.get("hull_volume_ml"), "envelope_ratio_gt": it.get("envelope_ratio"),
                    "envelope_ratio": (env / v) if (isinstance(v, (int, float)) and v and isinstance(env, (int, float))) else None})
    vols = [p["volume_ml"] for p in per if isinstance(p["volume_ml"], (int, float))]
    return {"total_volume_ml": float(sum(vols)) if vols else 0.0, "per_item": per,
            "envelope_ratios": [p["envelope_ratio"] for p in per if p["envelope_ratio"] is not None]}


def run_scene(scene_dir, assets=None, thresh=None, checks=None) -> dict:
    """Run every check on one scene dir. Never raises: a crashing check is recorded as a FAIL `<fn>_crashed`."""
    t0 = time.time()
    scene = SceneData(scene_dir)
    th = {**THRESHOLDS, **thresh} if thresh else None
    results: dict = {}
    for fn in (checks if checks is not None else _all_checks()):
        name = getattr(fn, "__name__", str(fn))
        try:
            out = fn(scene, assets, th)
            for k, v in out.items():
                results[k] = v
        except Exception as e:      # noqa: BLE001
            tb = "".join(traceback.format_exception_only(type(e), e)).strip()
            tail = " | ".join(traceback.format_exc().strip().splitlines()[-4:])
            results[f"{name}_crashed"] = {"status": "fail", "value": None, "threshold": None,
                                          "msg": f"check crashed: {tb}", "traceback": tail}
    results = _jsonable(results)
    failed = sorted(k for k, v in results.items() if v.get("status") in GATE_POLICY["fail_statuses"])
    warned = sorted(k for k, v in results.items() if v.get("status") == "warn")
    try:
        ck = ((scene.gt or {}).get("container") or {}).get("kind")
        vs = _volume_summary(scene)
    except Exception:       # noqa: BLE001  (malformed gt.json: the structure checks already fail the scene)
        ck, vs = None, {"total_volume_ml": 0.0, "per_item": [], "envelope_ratios": []}
    return _jsonable({"scene": scene.id, "path": str(Path(scene_dir).resolve()),
                      "status": "fail" if failed else "pass", "failed": failed, "warned": warned,
                      "checks": results, "elapsed_s": round(time.time() - t0, 3), "n_items": len(scene.items),
                      "container_kind": ck, "volume_summary": vs})


# ------------------------------------------------------------------------------------------------------- scene dirs
def expand_scene_dirs(paths) -> list[Path]:
    """Scene dirs and/or directories containing scenes -> scene dirs (a named dir without any child scene is kept)."""
    out: list[Path] = []
    for p in map(Path, paths):
        if (p / "gt.json").exists():
            out.append(p)
            continue
        kids: list[Path] = []
        if p.is_dir():
            for pat in ("scans/*", "*", "*/scans/*"):
                kids = sorted(k for k in p.glob(pat) if (k / "gt.json").exists())
                if kids:
                    break
        out.extend(kids or [p])
    seen, uniq = set(), []
    for p in out:
        if str(p) not in seen:
            seen.add(str(p))
            uniq.append(p)
    return uniq


def _read_list(path) -> list[str]:
    out = []
    for ln in Path(path).read_text().splitlines():
        ln = ln.rstrip("\n")
        if ln.strip() and not ln.lstrip().startswith("#"):
            out.append(ln.split("\t")[-1].strip())
    return out


# ------------------------------------------------------------------------------------------------------- thresholds
def _threshold_comments() -> dict:
    """name -> rationale comment, scraped from the trailing `# ...` of the threshold dict lines in the sources."""
    com = {}
    for mod in (qa_geom, qa_image):
        try:
            src = Path(mod.__file__).read_text().splitlines()
        except Exception:       # noqa: BLE001
            continue
        for ln in src:
            m = re.match(r'\s*"([A-Za-z0-9_]+)"\s*:.*?#\s*(.*)$', ln)
            if m:
                com[m.group(1)] = m.group(2).strip()
    return com


def thresholds_markdown(out_dir=None) -> str:
    """Markdown table of every threshold (+ gate policy); writes out_dir/thresholds.json when out_dir is given."""
    com = _threshold_comments()
    rows = ["| threshold | warn | fail / value | rationale |", "|---|---|---|---|"]
    for k, v in THRESHOLDS.items():
        if isinstance(v, dict) and ("warn" in v or "fail" in v):
            w, f = v.get("warn", ""), v.get("fail", "")
        else:
            w, f = "", v
        rows.append(f"| `{k}` | {_jsonable(w) if w != '' else ''} | {_jsonable(f)} | {com.get(k, '')} |")
    rows += ["", "Gate policy:", ""] + [f"- `{k}` = {_jsonable(v)}" for k, v in GATE_POLICY.items()]
    if out_dir is not None:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "thresholds.json").write_text(json.dumps(
            _jsonable({"thresholds": THRESHOLDS, "gate_policy": GATE_POLICY, "rationale": com}), indent=1))
    return "\n".join(rows)


# ------------------------------------------------------------------------------------------------------- set level
def _load_results(out_dirs) -> list[dict]:
    out = []
    for d in out_dirs:
        for p in sorted(Path(d).glob("*.json")):
            if p.name in _META_FILES:
                continue
            try:
                r = json.loads(p.read_text())
            except Exception:       # noqa: BLE001
                continue
            if isinstance(r, dict) and "checks" in r and "scene" in r:
                out.append(r)
    return out


def _dist(vals) -> dict | None:
    v = np.array([x for x in vals if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)], float)
    if not len(v):
        return None
    return {"n": int(len(v)), "median": float(np.median(v)), "p90": float(np.percentile(v, 90)), "max": float(v.max())}


def _reasons(r: dict) -> list[dict]:
    return [{"check": k, "msg": r["checks"][k].get("msg", ""), "value": r["checks"][k].get("value")}
            for k in r.get("failed", [])]


def _summary_md(s: dict) -> str:
    L = [f"# QA gate summary", "",
         f"{s['n_scenes']} scenes: **{s['n_pass']} pass**, {s['n_fail']} fail "
         f"(pass rate {100 * s['pass_rate']:.1f} %); {s['n_warned_scenes']} scenes carry warnings.", "",
         "## Per check", "", "| check | pass | warn | fail | na | median | p90 | max |", "|---|---|---|---|---|---|---|---|"]
    for k, c in s["per_check"].items():
        d = c.get("value") or {}
        f = lambda x: "" if x is None else f"{x:.4g}"      # noqa: E731
        L.append(f"| {k} | {c['pass']} | {c['warn']} | {c['fail']} | {c['na']} | {f(d.get('median'))} | "
                 f"{f(d.get('p90'))} | {f(d.get('max'))} |")
    L += ["", f"## {len(s['worst'])} worst scenes", "", "| scene | failed checks | reasons |", "|---|---|---|"]
    for w in s["worst"]:
        why = "; ".join(f"{x['check']}: {str(x['msg'])[:80]}" for x in w["reasons"][:4]).replace("|", "/")
        L.append(f"| {w['scene']} | {len(w['failed'])} | {why} |")
    L += ["", "## Thresholds", "", thresholds_markdown(), ""]
    return "\n".join(L)


def merge_summaries(out_dirs, write_to=None) -> dict:
    """Set-level summary from the per-scene JSON files in out_dirs (never re-runs a check). When `write_to` is a
    dir, also writes summary.json, summary.md, passed.txt, failed.txt, thresholds.json there."""
    if isinstance(out_dirs, (str, Path)):
        out_dirs = [out_dirs]
    rs = _load_results(out_dirs)
    per: dict = {}
    for r in rs:
        for k, c in r["checks"].items():
            e = per.setdefault(k, {"pass": 0, "warn": 0, "fail": 0, "na": 0, "_vals": []})
            e[c.get("status", "na") if c.get("status") in ("pass", "warn", "fail", "na") else "na"] += 1
            e["_vals"].append(c.get("value"))
    per_check = {}
    for k in sorted(per):
        e = per[k]
        per_check[k] = {s: e[s] for s in ("pass", "warn", "fail", "na")} | {"value": _dist(e["_vals"])}
    bad = [r for r in rs if r["status"] == "fail"]
    worst = sorted(bad, key=lambda r: (-len(r["failed"]), -len(r.get("warned", [])), r["scene"]))[:GATE_POLICY["worst_n"]]
    s = {"n_scenes": len(rs), "n_pass": len(rs) - len(bad), "n_fail": len(bad),
         "pass_rate": (len(rs) - len(bad)) / len(rs) if rs else 0.0,
         "n_warned_scenes": sum(1 for r in rs if r.get("warned")),
         "per_check": per_check,
         "failed_by_check": {k: sorted(r["scene"] for r in bad if k in r["failed"]) for k in
                             sorted({k for r in bad for k in r["failed"]})},
         "worst": [{"scene": r["scene"], "path": r.get("path"), "failed": r["failed"], "warned": r.get("warned", []),
                    "reasons": _reasons(r)} for r in worst],
         "elapsed_s_total": float(sum(r.get("elapsed_s", 0) for r in rs))}
    s = _jsonable(s)
    if write_to is not None:
        w = Path(write_to)
        w.mkdir(parents=True, exist_ok=True)
        (w / "summary.json").write_text(json.dumps(s, indent=1))
        (w / "summary.md").write_text(_summary_md(s))
        (w / "passed.txt").write_text("".join(f"{r.get('path') or r['scene']}\n" for r in rs if r["status"] == "pass"))
        (w / "failed.txt").write_text("".join(f"{r.get('path') or r['scene']}\n" for r in bad))
        thresholds_markdown(w)
    return s


def _run_one(args) -> dict:
    path, out_dir, assets, thresh = args
    r = run_scene(path, assets, thresh)
    (Path(out_dir) / f"{r['scene']}.json").write_text(json.dumps(r, indent=1))
    return r


def _write_sheets(rs, out_dir: Path, sheet) -> None:
    sheets = out_dir / "sheets"
    sheets.mkdir(parents=True, exist_ok=True)
    entries = []
    for r in rs:
        want = sheet == "all" or r["status"] in GATE_POLICY["sheet_statuses"] or r.get("warned")
        p = sheets / f"{r['scene']}.jpg"
        if r["status"] == "fail":
            entries.append((SceneData(r["path"]), r))
        if want and not p.exists():
            try:
                qa_image.make_scene_sheet(SceneData(r["path"]), r, p)
            except Exception as e:      # noqa: BLE001
                print(f"[qa_gate] sheet failed for {r['scene']}: {e}", file=sys.stderr)
    try:
        qa_image.make_set_sheet(entries, sheets / "_failed_scenes.jpg")
    except Exception as e:      # noqa: BLE001
        print(f"[qa_gate] set sheet failed: {e}", file=sys.stderr)


def run_set(scene_dirs, out_dir, assets=None, sheet=False, workers=1, thresh=None, resume=True,
            summarize=True) -> dict:
    """Run the gate on many scenes; per-scene JSON in out_dir (existing ones are kept when `resume`), then the
    set summary (summary.json/.md, passed.txt, failed.txt, thresholds.json) and optional sheets (sheet=True: failing
    / warned scenes + the failed-scenes set sheet; sheet="all": every scene)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dirs = expand_scene_dirs(scene_dirs)
    todo, mine = [], []
    for d in dirs:
        p = out_dir / f"{d.name}.json"
        if resume and p.exists():
            try:
                r = json.loads(p.read_text())
                if "checks" in r:
                    mine.append(r)
                    continue
            except Exception:       # noqa: BLE001
                pass
        todo.append((str(d), str(out_dir), assets, thresh))
    if workers and workers > 1 and len(todo) > 1:
        with ProcessPoolExecutor(workers) as ex:
            mine += list(ex.map(_run_one, todo))
    else:
        mine += [_run_one(t) for t in todo]
    if sheet:
        _write_sheets(mine, out_dir, sheet)
    if summarize:
        # the summary covers exactly the scenes of this call when out_dir holds nothing else
        return merge_summaries([out_dir], write_to=out_dir)
    thresholds_markdown(out_dir)
    return {"n_scenes": len(mine), "n_fail": sum(r["status"] == "fail" for r in mine)}


def gate_scenes(scene_dirs, out_dir=None, assets=None, thresh=None, checks=None) -> tuple[list[Path], list[Path]]:
    """Pipeline hook: (passed scene dirs, failed scene dirs). Writes per-scene JSONs when out_dir is given."""
    passed, failed = [], []
    for d in expand_scene_dirs(scene_dirs):
        r = run_scene(d, assets, thresh, checks)
        if out_dir is not None:
            Path(out_dir).mkdir(parents=True, exist_ok=True)
            (Path(out_dir) / f"{r['scene']}.json").write_text(json.dumps(r, indent=1))
        (passed if r["status"] == "pass" else failed).append(Path(d))
    return passed, failed


# ------------------------------------------------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scene_dirs", nargs="*")
    ap.add_argument("--out", required=True)
    ap.add_argument("--assets", default=None, help="assets index jsonl (one JSON per line with an id)")
    ap.add_argument("--sheet", action="store_true", help="contact sheets for failed/warned scenes + failed-scenes sheet")
    ap.add_argument("--sheet-all", action="store_true", help="a contact sheet for every scene")
    ap.add_argument("--list", default=None, help="file of scene dirs (a `tag<TAB>path` line: last column)")
    ap.add_argument("--slice", default=None, help="I/N: take scenes I::N (writes per-scene JSON only)")
    ap.add_argument("--summarize-only", action="store_true", help="aggregate QA_DIR/*.json, run nothing")
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--fail-exit", action="store_true", help="exit status 1 if any scene fails")
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.summarize_only:
        s = merge_summaries([out], write_to=out)
        print(f"[qa_gate] {s['n_scenes']} scenes: {s['n_pass']} pass, {s['n_fail']} fail -> {out}/summary.md")
        return 1 if (a.fail_exit and s["n_fail"]) else 0
    paths = list(a.scene_dirs) + (_read_list(a.list) if a.list else [])
    dirs = expand_scene_dirs(paths)
    if a.slice:
        i, n = (int(x) for x in a.slice.split("/"))
        dirs = dirs[i::n]
    if not dirs:
        print("[qa_gate] no scene dirs given", file=sys.stderr)
        return 2
    s = run_set(dirs, out, assets=load_assets(a.assets), sheet="all" if a.sheet_all else a.sheet,
                workers=a.workers, resume=not a.no_resume, summarize=a.slice is None)
    print(f"[qa_gate] {s['n_scenes']} scenes, {s['n_fail']} failed -> {out}"
          + ("  (slice: run --summarize-only to aggregate)" if a.slice else ""))
    return 1 if (a.fail_exit and s["n_fail"]) else 0


if __name__ == "__main__":
    sys.exit(main())
