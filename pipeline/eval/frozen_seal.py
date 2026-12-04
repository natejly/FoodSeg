"""Sealing kit of the CONFIRM scoring (docs/CONFIRM_PREREG.md 8.2 / 8.3, docs/FROZEN_AUDIT.md).  NOTHING HERE RUNS A METHOD OR READS A SCAN'S PIXELS, DEPTH OR GROUND TRUTH:
it lists, counts, checks that files exist and QA JSONs say ok, and hashes bytes.

    python -m eval.frozen_seal seal   --code CODE --out SEALDIR  (--ids confirm_plates_both.txt --stock-root R0 --t2-root R2 [--var-root VAR] | --t0-list T0.txt --t2-list T2.txt)
                                      [--summary confirmcap_summary.json] [--qa-dir QA] [--sset confirm] [--min-n 100] [--allow-underpowered] [--no-trees] [--commit SHA]
    python -m eval.frozen_seal verify SEAL.json --code CODE [--lists-dir LISTS] [--meta META.json]        (first job of the confirm command: exit 1 on ANY mismatch)

`seal` writes SEALDIR/{SEAL.json, META.json, CHECK.json, lists/<root>/{T0,T2}.txt} and prints one JSON line.  `verify` re-hashes what the seal says (every file of the deployed tree, the lists, the metadata),
and fails when a file of pipeline/ or of the frz_ scripts exists now that the seal does not list.

Roots (one `frz_all.sh` chain each): `main` = iphone_v2, stock capture (T0) and low-ring capture (T2) of every listed scene; `v3b_nom` / `v3b_high` = the sensor variants (docs/CONFIRM_PREREG.md S1 / S2), only the
scenes whose stock AND T2 variant exist (and carry the same lidar_params when gt.json is read, not here: eval.confirmcap QA already gated sensor identity).
Scan-tree digests: sorted (relative path, size, sha256) of every file of every listed scan, per capture and variant; `gt/` digested separately (8.3).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from eval import frozen_config as C

ROOTS = ("main", "v3b_nom", "v3b_high")
VARIANTS = ("v3b_nom", "v3b_high")
N_STOCK, N_T2 = 24, 32
FRAME_DIRS = ("rgb", "depth", "conf", "smooth_depth")
MIN_N_DEFAULT = 100                                     # docs/CONFIRM_PREREG.md 6.4: N < 100 is declared UNDERPOWERED


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_text(s: str) -> str:
    return sha256_bytes(s.encode())


def read_ids(path) -> list[str]:
    """Scene ids of a list file: first whitespace / tab separated field of every non-empty, non-comment line; duplicates are an error."""
    ids = [ln.split()[0] for ln in Path(path).read_text().splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path}: duplicate scene ids")
    return ids


def read_two_col(path) -> dict[str, tuple[str, str]]:
    """{scene: (set, scan dir)} of a `set<TAB>dir` list (the format of the frz_all.sh lists)."""
    out = {}
    for ln in Path(path).read_text().splitlines():
        if ln.strip():
            sset, d = ln.split("\t")[:2]
            out[Path(d.strip()).name] = (sset, d.strip())
    return out


def n_files(d: Path, ext: str | None = None) -> int:
    return sum(1 for p in d.iterdir() if p.is_file() and (ext is None or p.suffix == ext)) if d.is_dir() else 0


def check_scan(d: Path, n_expected: int) -> list[str]:
    """Existence and counts only (the confirmcap QA decoded the files): gt.json, meta.json, frames.jsonl, the four frame directories hold n_expected files, gt/ exists."""
    probs = []
    if not d.is_dir():
        return [f"scan dir missing: {d}"]
    for f in ("gt.json", "meta.json", "frames.jsonl"):
        if not (d / f).is_file():
            probs.append(f"{f} missing")
    for sub in FRAME_DIRS:
        k = n_files(d / sub)
        if k != n_expected:
            probs.append(f"{sub}: {k} files, expected {n_expected}")
    if not (d / "gt").is_dir():
        probs.append("gt/ missing")
    if (d / "frames.jsonl").is_file():
        k = sum(1 for ln in (d / "frames.jsonl").read_text().splitlines() if ln.strip())
        if k != n_expected:
            probs.append(f"frames.jsonl: {k} rows, expected {n_expected}")
    return probs


def check_qa(qa_dir, sid: str) -> list[str]:
    f = Path(qa_dir) / f"{sid}.json"
    if not f.is_file():
        return ["no QA json"]
    q = json.loads(f.read_text())
    return [] if q.get("ok") and q.get("stock_ok", True) and q.get("t2_ok", True) else [f"QA not ok: {q.get('reasons')}"]


def e2_only_reason(r) -> bool:
    """One QA reason string is a near-plane-only failure: it names E2_near_plane and no other synth.qa_gate check.  The production reason is `qa_gate_t2: synth.qa_gate on the T2 scan: ['E2_near_plane']`;
    a reason that lists another gate in the same bracket (`['E2_near_plane', 'F3_depth_vs_clean']`) is NOT near-plane-only (the substring test of the first version of the kit took it for one).  A reason without a
    bracketed gate list (the synthetic forms of the tests) counts when it contains the gate name."""
    t = str(r)
    if "E2_near_plane" not in t:
        return False
    if "[" in t:
        return re.findall(r"'([^']+)'", t[t.index("["):]) == ["E2_near_plane"]
    return True


def check_e2only_qa(qa_dir, sid: str) -> list[str]:
    """An E2-only scene failed the automatic QA for the near-plane gate (synth.qa_gate E2_near_plane) and for NOTHING else, and its stock capture passed."""
    f = Path(qa_dir) / f"{sid}.json"
    if not f.is_file():
        return ["no QA json"]
    q = json.loads(f.read_text())
    reasons = [str(r) for r in (q.get("reasons") or [])]
    if q.get("ok"):
        return ["QA is ok: not an E2-only scene"]
    probs = []
    if not q.get("stock_ok", True):
        probs.append("stock capture failed QA")
    other = [r for r in reasons if not e2_only_reason(r)]
    if not reasons or other:
        probs.append(f"fails for more than E2_near_plane: {other[:3] or reasons[:3]}")
    return probs


def check_scenes(ids: list[str], stock_dir, t2_dir, qa_dir=None, n_stock: int = N_STOCK, n_t2: int = N_T2) -> dict:
    """{scene: [problems]} for the scenes with a problem (empty dict = every listed scene has both captures and, when qa_dir is given, a QA pass)."""
    bad = {}
    for s in ids:
        pr = [f"stock: {p}" for p in check_scan(stock_dir(s), n_stock)] + [f"t2: {p}" for p in check_scan(t2_dir(s), n_t2)]
        if qa_dir:
            pr += check_qa(qa_dir, s)
        if pr:
            bad[s] = pr
    return bad


def build_meta(ids: list[str], summary: dict | None) -> dict:
    """META.json for `frozen_score --meta`: per scene {recipe, family_status, any_mass_suspect, any_mesh_in_old_pool, volume_source, variant, identity_exact (amendment B19: True = the stock and T2 shared-frame records are bit-identical,
    False = identical up to float64 round-off only, None = unknown)} and per item `scene:id` {mesh, category, family, family_fresh,
    mesh_in_old_pool, mass_suspect, volume_source}, all copied from confirmcap_summary.json (= the nightgen2 manifest rows of the accepted attempts); metadata only.  Scene `volume_source` is
    `mesh_repaired_meshfix` when any item is a repaired mesh, else `mesh_weld` (docs/CONFIRM_PREREG.md S8).  Without a summary the dict holds only the scene ids (DEV: eval.frozen_score dev-meta)."""
    meta: dict = {"scenes": {}, "items": {}}
    sc = (summary or {}).get("scenes", {})
    for s in ids:
        if s not in sc:
            if summary is not None:
                raise KeyError(f"scene {s} is in the list but not in the summary's `scenes` (metadata join impossible)")
            meta["scenes"][s] = {"variant": "iphone_v2"}
            continue
        m = sc[s]
        its = m.get("items") or []
        vsrc = [it.get("volume_source") for it in its if it.get("volume_source")]
        meta["scenes"][s] = {"recipe": m.get("recipe"), "family_status": m.get("family_status"), "any_mass_suspect": bool(m.get("any_mass_suspect")), "any_mesh_in_old_pool": bool(m.get("any_mesh_in_old_pool")),
                             "volume_source": ("mesh_repaired_meshfix" if "mesh_repaired_meshfix" in vsrc else ("mesh_weld" if vsrc else "")), "variant": "iphone_v2",
                             "family_fresh": None if m.get("family_status") is None else m.get("family_status") == "fresh_only",
                             "identity_exact": m.get("identity_exact")}
        for it in its:
            meta["items"][f"{s}:{it['id']}"] = {k: it.get(k) for k in ("mesh", "category", "family", "family_fresh", "mesh_in_old_pool", "mass_suspect", "volume_source")}
    return meta


def tree_digest(dirs: list[Path], sub: str | None = None, skip_sub: str | None = None, workers: int = 8) -> tuple[str, int]:
    """sha256 over the sorted lines `relative path<TAB>size<TAB>sha256` of every file under each dir (the dir name is part of the path); `sub` = only that subdirectory (gt/), `skip_sub` = everything but it."""
    files = []
    for d in dirs:
        base = d / sub if sub else d
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if p.is_file():
                rel = p.relative_to(d.parent)
                if skip_sub and rel.parts[1:2] == (skip_sub,):
                    continue
                files.append((str(rel), p))
    files.sort()

    def one(t):
        return f"{t[0]}\t{t[1].stat().st_size}\t{C.sha256_file(t[1])}"

    with ThreadPoolExecutor(workers) as ex:
        lines = list(ex.map(one, files))
    return sha256_text("\n".join(lines) + "\n"), len(files)


def variant_scenes(ids: list[str], var_root, variant: str, n_stock: int = N_STOCK, n_t2: int = N_T2) -> list[str]:
    """Scenes whose variant exists for BOTH captures with the right frame counts (stock 24, T2 32)."""
    ok = []
    for s in ids:
        a, b = Path(var_root) / variant / "stock" / s, Path(var_root) / variant / "T2" / s
        if not check_scan(a, n_stock) and not check_scan(b, n_t2):
            ok.append(s)
    return ok


PER_FRAME_DIRS = ("rgb", "depth", "conf", "smooth_depth", "depth_hr", "gt/depth_clean", "gt/masks", "gt/seg_ids", "gt/container")      # directories holding one file per frame (numeric stem)


def read_e2only(path) -> dict[str, list[int]]:
    """The capture track's confirm_plates_e2only.txt: one scene per line, `scene<TAB or space>frame,frame,...` (the offending LOW frame indices of the T2 capture; commas, spaces or colons separate them).
    A scene without indices is an error (nothing to drop would make the 'E2-only' scene identical to a passing one)."""
    out: dict[str, list[int]] = {}
    for ln in Path(path).read_text().splitlines():
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        sid, *rest = ln.replace(":", " ").replace(",", " ").split()
        idx = sorted({int(x) for x in rest})
        if not idx:
            raise ValueError(f"{path}: scene {sid} has no frame indices")
        if any(i < N_STOCK or i >= N_T2 for i in idx):
            raise ValueError(f"{path}: scene {sid}: frame indices {idx} outside the low frames {N_STOCK}..{N_T2 - 1}")
        out[sid] = idx
    return out


def make_derived_scan(src: Path, dst: Path, drop: list[int]) -> dict:
    """A scan directory made of symlinks to `src` with the frames `drop` REMOVED and the rest renumbered 0..n-1 in their original order (nothing in the pipeline has to know: rgb / depth / conf / smooth_depth,
    the per-frame ground-truth directories and frames.jsonl / meta.json all describe n frames).  Everything that is not per-frame (gt.json, gt/points.npz, gt/underside.npz, ...) is linked unchanged.
    No file of `src` is modified.  Returns {"kept": [old indices], "dropped": [...]}."""
    src, dst = Path(src), Path(dst)
    rows = [ln for ln in (src / "frames.jsonl").read_text().splitlines() if ln.strip()]
    n = len(rows)
    if any(i < 0 or i >= n for i in drop):
        raise ValueError(f"drop indices {drop} outside 0..{n - 1}")
    kept = [i for i in range(n) if i not in set(drop)]
    new_of = {old: new for new, old in enumerate(kept)}
    dst.mkdir(parents=True, exist_ok=True)
    handled = {"frames.jsonl", "meta.json", "gt"} | {d for d in PER_FRAME_DIRS if "/" not in d}
    for p in sorted(src.iterdir()):
        if p.name not in handled:
            (dst / p.name).symlink_to(p.resolve())
    out_rows = []
    for old in kept:
        r = json.loads(rows[old])
        r["index"] = new_of[old]
        out_rows.append(json.dumps(r))
    (dst / "frames.jsonl").write_text("\n".join(out_rows) + "\n")
    meta = json.loads((src / "meta.json").read_text())
    meta["savedFrames"] = len(kept)
    meta["derived_from"] = {"scan": str(src), "dropped_frames": sorted(drop)}
    (dst / "meta.json").write_text(json.dumps(meta))
    gt_dst = dst / "gt"
    gt_dst.mkdir(exist_ok=True)
    for p in sorted((src / "gt").iterdir()):
        if f"gt/{p.name}" not in PER_FRAME_DIRS:
            (gt_dst / p.name).symlink_to(p.resolve())
    for d in PER_FRAME_DIRS:
        sdir = src / d
        if not sdir.is_dir():
            continue
        ddir = dst / d
        ddir.mkdir(parents=True, exist_ok=True)
        for f in sorted(sdir.iterdir()):
            if f.stem.isdigit():
                old = int(f.stem)
                if old in new_of:
                    (ddir / f"{new_of[old]:06d}{f.suffix}").symlink_to(f.resolve())
            else:
                (ddir / f.name).symlink_to(f.resolve())
    return {"kept": kept, "dropped": sorted(drop)}


def write_lists(out: Path, name: str, sset: str, ids: list[str], stock_dir, t2_dir) -> dict:
    d = out / "lists" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "T0.txt").write_text("".join(f"{sset}\t{stock_dir(s)}\n" for s in ids))
    (d / "T2.txt").write_text("".join(f"{sset}\t{t2_dir(s)}\n" for s in ids))
    return {"n": len(ids), "T0": sha256_file(d / "T0.txt"), "T2": sha256_file(d / "T2.txt")}


def sha256_file(p) -> str:
    return C.sha256_file(Path(p))


def git_commit(code: Path, given: str | None) -> str:
    if given:
        return given
    f = Path(code) / "COMMIT"
    return f.read_text().strip() if f.is_file() else "unknown"


def seal(a) -> dict:
    code, out = Path(a.code), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = json.loads(Path(a.summary).read_text()) if a.summary else None
    if a.ids:
        ids = sorted(read_ids(a.ids))
        stock_dir = lambda s: Path(a.stock_root) / s                    # noqa: E731
        t2_dir = lambda s: Path(a.t2_root) / s                          # noqa: E731
    else:                                                               # explicit two-column lists (DEV: $S/frozen/dev_lists)
        t0, t2 = read_two_col(a.t0_list), read_two_col(a.t2_list)
        if set(t0) != set(t2):
            raise SystemExit(f"T0 and T2 lists hold different scenes: {sorted(set(t0) ^ set(t2))}")
        ids = sorted(t0)
        stock_dir = lambda s: Path(t0[s][1])                            # noqa: E731
        t2_dir = lambda s: Path(t2[s][1])                               # noqa: E731
    bad = check_scenes(ids, stock_dir, t2_dir, a.qa_dir)
    n = len(ids)
    check = {"n_scenes": n, "min_n": a.min_n, "underpowered": n < a.min_n, "problems": bad, "qa_dir": str(a.qa_dir) if a.qa_dir else None}
    if summary is not None:
        in_both = {s for s, m in summary.get("scenes", {}).items() if m.get("in_both_list")}
        check["listed_not_in_summary_both"] = sorted(set(ids) - in_both)
        check["summary_both_not_listed"] = sorted(in_both - set(ids))
        check["summary_inputs_digest"] = summary.get("inputs_digest")
        fails = summary.get("failures", {})
        only_e2 = sorted(s for s, rs in fails.items() if rs and all(e2_only_reason(r) for r in rs))
        check["failure_classes"] = {"total": len(fails), "only_E2_near_plane": len(only_e2), "other": len(fails) - len(only_e2), "only_E2_near_plane_scenes": only_e2}
        fd = summary.get("failure_detail")
        if fd is not None:      # the capture track's per-scene record: S9 = the stock capture passes and the T2 capture fails (a dead scene, whose stock capture is inconsistent with its manifest row, is not a T2 failure)
            tfail = sorted(s for s in fails if (fd.get(s) or {}).get("stock_ok") is True and (fd.get(s) or {}).get("t2_ok") is False and not (fd.get(s) or {}).get("dead"))
        else:                   # summaries without it (DEV, rehearsal): any failure reason that mentions the T2 capture
            tfail = [s for s, rs in fails.items() if any("t2" in str(r).lower() or "T2" in str(r) for r in rs)]
        n_acc = summary.get("n_accepted_plate_confirm", n)
        check["s9"] = {"accepted": n_acc, "absent_with_t2_failure": len(tfail), "share": len(tfail) / max(n_acc, 1), "triggered": len(tfail) / max(n_acc, 1) > 0.05, "scenes": sorted(tfail)}
    (out / "CHECK.json").write_text(json.dumps(check, indent=1))
    fatal = bool(bad) or (check["underpowered"] and not a.allow_underpowered) or bool(check.get("listed_not_in_summary_both")) or bool(check.get("summary_both_not_listed"))
    if fatal:
        print(json.dumps({"sealed": False, "n_scenes": n, "underpowered": check["underpowered"], "problems": {k: v[:3] for k, v in list(bad.items())[:10]}, "n_problem_scenes": len(bad),
                          "listed_not_in_summary_both": check.get("listed_not_in_summary_both", [])[:5], "summary_both_not_listed": check.get("summary_both_not_listed", [])[:5]}))
        sys.exit(2)
    e2: dict[str, list[int]] = {}
    if getattr(a, "e2only_list", None):                                   # sensitivity S10: the scenes that fail ONLY the near-plane gate, T2 re-made without the offending low frames
        e2 = read_e2only(a.e2only_list)
        e2bad = {}
        for s, idx in e2.items():
            pr = check_scan(stock_dir(s), N_STOCK) + check_scan(t2_dir(s), N_T2)
            if a.qa_dir:
                pr += check_e2only_qa(a.qa_dir, s)
            if s in ids:
                pr.append("is in the primary list")
            if pr:
                e2bad[s] = pr
        fc = check.get("failure_classes")
        if fc is not None and set(fc["only_E2_near_plane_scenes"]) != set(e2):          # the capture track's list and the summary's failure reasons must say the same
            e2bad["(list vs summary)"] = [f"e2only list only: {sorted(set(e2) - set(fc['only_E2_near_plane_scenes']))[:5]}; summary only: {sorted(set(fc['only_E2_near_plane_scenes']) - set(e2))[:5]}"]
        check["e2only"] = {"n": len(e2), "problems": e2bad}
        (out / "CHECK.json").write_text(json.dumps(check, indent=1))
        if e2bad:
            print(json.dumps({"sealed": False, "e2only_problems": {k: v[:3] for k, v in list(e2bad.items())[:10]}}))
            sys.exit(2)
    meta = build_meta(ids + sorted(e2), summary)
    (out / "META.json").write_text(json.dumps(meta, indent=1, sort_keys=True))
    lists = {"main": write_lists(out, "main", a.sset, ids, stock_dir, t2_dir)}
    if a.var_root:
        for v in VARIANTS:
            vs = variant_scenes(ids, a.var_root, v)
            lists[v] = write_lists(out, v, a.sset, vs, lambda s, v=v: Path(a.var_root) / v / "stock" / s, lambda s, v=v: Path(a.var_root) / v / "T2" / s)
            lists[v]["missing"] = sorted(set(ids) - set(vs))
    if e2:
        derived = {}
        for s, idx in sorted(e2.items()):
            derived[s] = make_derived_scan(t2_dir(s), out / "derived" / "T2" / s, idx)
            probs = check_scan(out / "derived" / "T2" / s, N_T2 - len(idx))
            if probs:
                raise SystemExit(f"derived scan of {s} is wrong: {probs}")
        lists["e2only"] = write_lists(out, "e2only", a.sset, sorted(e2), stock_dir, lambda s: out / "derived" / "T2" / s)
        lists["e2only"]["dropped_frames"] = {s: e2[s] for s in sorted(e2)}
    s9 = check.get("s9")
    if s9 and s9["triggered"] and a.ids:                                  # S9: BASE alone on the scenes absent only for a T2 failure (stock scans; T2.txt repeats T0.txt, the chain runs CAPS=T0)
        s9ids = [s for s in sorted(s9["scenes"]) if not check_scan(stock_dir(s), N_STOCK)]
        s9["missing_stock"] = sorted(set(s9["scenes"]) - set(s9ids))
        lists["s9"] = write_lists(out, "s9", a.sset, s9ids, stock_dir, stock_dir)
    trees: dict = {}
    if not a.no_trees:
        dirs0, dirs2 = [stock_dir(s) for s in ids], [t2_dir(s) for s in ids]
        trees["stock_scans"] = dict(zip(("sha256", "n_files"), tree_digest(dirs0, skip_sub="gt")))
        trees["t2_scans"] = dict(zip(("sha256", "n_files"), tree_digest(dirs2, skip_sub="gt")))
        trees["stock_gt"] = dict(zip(("sha256", "n_files"), tree_digest(dirs0, sub="gt")))
        trees["t2_gt"] = dict(zip(("sha256", "n_files"), tree_digest(dirs2, sub="gt")))
        if a.var_root:
            for v in VARIANTS:
                for lab in ("stock", "T2"):
                    ds = [Path(a.var_root) / v / lab / s for s in variant_scenes(ids, a.var_root, v)]
                    trees[f"{v}/{lab}"] = dict(zip(("sha256", "n_files"), tree_digest(ds)))
    qa_dig = None
    if a.qa_dir:
        qa_dig = sha256_text("\n".join(f"{s}\t{sha256_file(Path(a.qa_dir) / f'{s}.json')}" for s in ids) + "\n")
    ids_text = "\n".join(ids) + "\n"
    s_ = {
        "sealed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z") + " (cluster clock; EST = CST + 1 h)", "commit": git_commit(code, a.commit), "n_scenes": n, "underpowered": check["underpowered"],
        "scene_list_sha256": sha256_text(ids_text), "scene_ids": ids, "lists": lists, "meta_sha256": sha256_file(out / "META.json"),
        "summary_sha256": sha256_file(a.summary) if a.summary else None, "summary_inputs_digest": (summary or {}).get("inputs_digest"), "qa_digest": qa_dig, "trees": trees,
        "files": C.defining_files(code, data_tree=True), "sset": a.sset, "s9": check.get("s9"), "e2only_ids": sorted(e2), "e2only_dropped_frames": {s: e2[s] for s in sorted(e2)},
        "by_recipe": (summary or {}).get("by_recipe"), "by_family_status": ((summary or {}).get("by_family_status") or {}).get("scenes"),
        "command": f"bash scripts/bouchet/frz_confirm.sh {code} {out}",
    }
    (out / "SEAL.json").write_text(json.dumps(s_, indent=1, sort_keys=True))
    line = {"sealed": True, "n_scenes": n, "underpowered": check["underpowered"], "commit": s_["commit"], "scene_list_sha256": s_["scene_list_sha256"], "n_files_hashed": len(s_["files"]),
            "variant_scenes": {v: lists[v]["n"] for v in lists if v != "main"}, "s9_triggered": (check.get("s9") or {}).get("triggered")}
    print(json.dumps(line))
    return s_


def unsealed_files(seal_files: dict, code: Path) -> list[str]:
    """Files of pipeline/ and of the frz_ scripts that exist now but are not in the seal (an added module changes nothing the hashes say, so the SET is compared as well)."""
    now = C.tree_hashes(code, "pipeline", C.HASH_TREE_EXT)
    now.update(C.tree_hashes(code, "scripts/bouchet", C.HASH_TREE_EXT, prefix_filter=lambda r: Path(r).name.startswith("frz_")))
    return sorted(k for k in now if k not in seal_files)


def file_problems(seal: dict, code: Path) -> list[str]:
    """Every file of the seal re-hashed under `code`, plus the files of pipeline/ and of the frz_ scripts that are not in the seal."""
    bad = []
    for k, want in seal["files"].items():
        f = Path(code) / k
        got = C.sha256_file(f) if f.is_file() else None
        if got != want:
            bad.append(f"FILE {k}: sealed {want} now {got}")
    bad += [f"UNSEALED FILE {k}" for k in unsealed_files(seal["files"], Path(code))]
    return bad


def verify(a) -> int:
    seal = json.loads(Path(a.seal).read_text())
    code = Path(a.code)
    seal_dir = Path(a.seal).parent
    bad = file_problems(seal, code)
    if a.meta:
        if sha256_file(a.meta) != seal["meta_sha256"]:
            bad.append("META.json does not hash to the sealed meta_sha256")
    ld = Path(a.lists_dir) if a.lists_dir else seal_dir / "lists"
    for root, h in seal["lists"].items():
        for cap in ("T0", "T2"):
            f = ld / root / f"{cap}.txt"
            if not f.is_file():
                bad.append(f"list {root}/{cap}.txt missing")
            elif sha256_file(f) != h[cap]:
                bad.append(f"list {root}/{cap}.txt does not hash to the sealed value")
    ids_main = [Path(ln.split("\t")[1]).name for ln in (ld / "main" / "T0.txt").read_text().splitlines() if ln.strip()] if (ld / "main" / "T0.txt").is_file() else []
    if sha256_text("\n".join(sorted(ids_main)) + "\n") != seal["scene_list_sha256"]:
        bad.append("the scenes of lists/main/T0.txt do not hash to the sealed scene_list_sha256")
    for b in bad:
        print("SEAL MISMATCH:", b)
    print("seal verified" if not bad else f"{len(bad)} mismatches", f"({len(seal['files'])} files, {seal['n_scenes']} scenes)")
    return 1 if bad else 0


def coordination_entry(seal: dict, check: dict | None = None, seal_sha: str | None = None) -> str:
    """The text of the 'CONFIRM SEALED' entry for COORDINATION.md (docs/CONFIRM_PREREG.md 8.2 step 1 and appendix A)."""
    L = [f"## {time.strftime('%Y-%m-%d %H:%M')} (local) MAIN/seal - CONFIRM SEALED (docs/CONFIRM_PREREG.md 8.2; SEAL.json below)",
         f"- commit {seal['commit']}; N plate scenes in the frozen list = {seal['n_scenes']}" + (" (UNDERPOWERED: N < 100)" if seal["underpowered"] else "") + f"; by recipe {seal.get('by_recipe')}; by family status {seal.get('by_family_status')}.",
         f"- scene list sha256 {seal['scene_list_sha256']}; metadata (META.json) sha256 {seal['meta_sha256']}; confirmcap summary sha256 {seal.get('summary_sha256')} (inputs digest {seal.get('summary_inputs_digest')}); QA digest {seal.get('qa_digest')}.",
         "- variant roots (scenes with both variants): " + ", ".join(f"{k} {v['n']}" for k, v in seal["lists"].items()) + ".",
         "- scan-tree digests: " + "; ".join(f"{k} {v['sha256'][:16]}... ({v['n_files']} files)" for k, v in seal.get("trees", {}).items()) + ".",
         f"- {len(seal['files'])} files hashed (whole pipeline/ tree, frz_ scripts, data/ tree of the deployment, frozen A1 config, the two documents); SEAL.json sha256 {seal_sha or '(compute it: sha256sum SEAL.json)'}.",
         f"- S9 (selection check, > 5 % absent for a T2 failure): {seal.get('s9')}",
         f"- E2-only scenes (S10; fail ONLY the near-plane gate; scored with the offending low frames removed): {len(seal.get('e2only_ids', []))} scenes, dropped frames {seal.get('e2only_dropped_frames')}.",
         "- attestations C1 (no image of a CONFIRM scan opened) and C2 (no method run / no error computed on CONFIRM) by MAIN/poolwide and MAIN/confirmcap: TO BE ENTERED BY THEM BEFORE THE RUN (the run may not start before they exist).",
         f"- the one command: `{seal['command']}`; the scorer is part of the same chain (last job per root); no scene is added after this entry."]
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("seal")
    s.add_argument("--code", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--ids", type=Path, default=None)
    s.add_argument("--stock-root", type=Path, default=None)
    s.add_argument("--t2-root", type=Path, default=None)
    s.add_argument("--var-root", type=Path, default=None)
    s.add_argument("--t0-list", type=Path, default=None)
    s.add_argument("--t2-list", type=Path, default=None)
    s.add_argument("--summary", type=Path, default=None)
    s.add_argument("--qa-dir", type=Path, default=None)
    s.add_argument("--sset", default="confirm")
    s.add_argument("--min-n", type=int, default=MIN_N_DEFAULT)
    s.add_argument("--allow-underpowered", action="store_true")
    s.add_argument("--no-trees", action="store_true")
    s.add_argument("--e2only-list", type=Path, default=None, help="confirm_plates_e2only.txt of the capture track: scenes failing ONLY synth.qa_gate E2_near_plane with their offending low frame indices (sensitivity S10)")
    s.add_argument("--commit", default=None)
    v = sub.add_parser("verify")
    v.add_argument("seal", type=Path)
    v.add_argument("--code", type=Path, required=True)
    v.add_argument("--lists-dir", type=Path, default=None)
    v.add_argument("--meta", type=Path, default=None)
    e = sub.add_parser("entry")
    e.add_argument("seal", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "seal":
        if not a.ids and not (a.t0_list and a.t2_list):
            raise SystemExit("give --ids (+ --stock-root --t2-root) or --t0-list and --t2-list")
        if a.ids and not (a.stock_root and a.t2_root):
            raise SystemExit("--ids needs --stock-root and --t2-root")
        seal(a)
    elif a.cmd == "verify":
        sys.exit(verify(a))
    else:
        print(coordination_entry(json.loads(a.seal.read_text())))


if __name__ == "__main__":
    main()
