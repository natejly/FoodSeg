"""CONFIRM-2 capture (docs/CONFIRM2_CAPTURE.md): the three low-ring (T2) captures of every accepted plate scene of the NEW sealed plate set, with the sensor variants, the automatic QA gates and the lists.

THE SET IS SEALED (until a pre-registration is sealed by MAIN).  Nothing here shows an image, runs a segmentation / volume / naming method or computes an accuracy number: the checks are file integrity (a JPEG / PNG must decode, that is all),
counts, pose gates against the scene's own spec, numeric equality of sensor records, and the generator's own `synth.qa_gate` (no sheets).  `synth.qa_gate --sheet` and `eval.lowring_qa --sheet` write pictures: never call them here.

A THIN WRAPPER over `eval.confirmcap` (capture 1: the stock 24 frames + 8 low frames, exactly the T2 of the first sealed set) and `eval.valrep` (captures 2 and 3: the repeat scans of docs/VAL_REPEAT.md), neither edited and nothing under
`pipeline/synth` or `pipeline/foodscan` touched; this file installs the CONFIRM-2 selection into `eval.confirmcap` for the duration of a command (`patched()`, restored afterwards: importing the module changes nothing) and adds what the
two wrappers cannot do for a set that has all three captures:

  * the id range: s996000-s997999 only (the first sealed set s990000-s991999, validation, train and every earlier id are REFUSED by every command); the roots: generation tree $S/seal2/ng, plan $S/seal2/plan, captures $S/seal2/{T2,rep2,rep3},
  * `claim`: scene-major (all three captures of a scene before the next scene, in the plan's queue order); the repeat's claim-time check uses the STOCK scan only (a repeat does not depend on capture 1),
  * `batch --rep K`: a repeat render with the guards of this set (the replacements of `eval.valrep.patched_generator` are the unchanged ones),
  * `qa`: capture 1 with the stock capture (eval.confirmcap.qa_scene, identity tolerance of the sealed list) and both repeats (eval.valrep.qa_rep against capture 1); `variants`: lidar_v3b nominal and high for the stock scan (linked from the generation
    chain, built from its raw frames when missing), capture 1 (seed 0, as the first sealed set) and the repeats (the device parameters of capture 1 HELD, the per-frame noise drawn FRESH with the repeat's own seed),
  * `lists`: the acceptance table and the lists: stock + capture 1 + both repeats pass = `confirm2_plates_all4.txt`; the primary list = its first N scenes in the plan's queue order (a rule fixed before generation).

  snapshot  --src LIVE --dst SNAPSHOT                                                   atomic copy of the complete lines of the generation manifest
  rows      --manifest M [--queue Q] [--out F]                                          job table rows of the accepted plate scenes, in queue order
  claim     --manifest M --out OUT --arms "T2 rep2 rep3" --job ID                       one claimable (scene, capture) as a row + arm column (exit 1: nothing left)
  cmd       --row ROW --arm T2|rep2|rep3 --out OUT --code CODE [--settle-only]          the synth.batch arguments, NUL separated
  batch     --rep K -- <synth.batch args>                                               the render of repeat K
  finish    --sid S --arm A --out OUT --rc N                                            done / retry / dead
  qa        --manifest M --out OUT [--arms ..] [--sid S ..] --gate-dir G                QA records: OUT/qa/<sid>.json (stock + T2), OUT/qa_rep/repK/<sid>.json
  variants  --label stock|T2|rep2|rep3 --scenes F --out VAR --variants v3b_nom,v3b_high [--shard I/N] [--link-stock]
  lists     --manifest M --out OUT --dest DIR [...]                                     the lists, the acceptance table, confirm2cap_summary.{json,md}
  e2only    --manifest M --out OUT --dest DIR                                           per capture: the scenes that fail ONLY E2_near_plane and the offending low frames (numbers)
  readiness --manifest M --out OUT --dest DIR                                           the frozen runner's layout / truth checks on all three captures (existence, counts, truth equality; nothing is run on the scans)
  drycheck  --manifest M --dry DRY --dest DIR                                           camera gates of CPU replays (settle-only) of all three captures
  retry-dead --out OUT [--arm A]
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import socket
import sys
import time
from collections import Counter
from pathlib import Path

from eval import confirmcap as cc
from eval import valrep as vr

S = cc.S
OUT_DEFAULT = os.environ.get("C2_OUT", f"{S}/seal2")
ND_DEFAULT = os.environ.get("C2_ND", f"{OUT_DEFAULT}/ng")             # the generation chain's tree: manifest.jsonl, gen/{scans,specs,raw}, var/, lists/
PLAN_DEFAULT = os.environ.get("C2_PLAN", f"{OUT_DEFAULT}/plan")       # plan.json, queue.jsonl, assets_confirm.jsonl, families.json
SET = "confirm"
SID_RANGE = (996000, 998000)                                          # CONFIRM-2: s996000-s997999 (planned s996000-s996149 recipe v1, s997000-s997149 recipe v2)
ARMS = ("T2", "rep2", "rep3")
REPS = vr.REPS
N_PRIMARY = 200
ID_TOL_REL, ID_TOL_ABS = cc.IDENTITY_TOL_REL, cc.IDENTITY_TOL_ABS     # 1e-12 / 1e-12: the round-off tolerance of the sealed list (amendment B19 of docs/CONFIRM_PREREG.md)
VARIANTS = ("v3b_nom", "v3b_high")
LABELS = ("stock", "T2", "rep2", "rep3")
LABEL_FRAMES = {"stock": cc.N_STOCK, "T2": cc.N_STOCK + cc.N_LOW, "rep2": cc.N_STOCK + cc.N_LOW, "rep3": cc.N_STOCK + cc.N_LOW}

LOW_CAMERA_NOTE = ("The QA output (synth.qa_gate E2: depth_clean_min_m, depth_noisy_min_m, cam_to_gt_min_m) does not say WHICH object a low camera came close to; nothing in the sealed set was opened to find out, so the failure "
                   "rate is reported by recipe, layout, stratum and item count only.")
PRIMARY_STATEMENT = ("The lists are CONDITIONAL ON A CLEAR LOW-RING PATH in every capture they name: a scene is in confirm2_plates_all4.txt only when the stock capture, capture 1 and both repeats pass every gate, "
                     "including synth.qa_gate E2_near_plane (no frame whose nearest visible geometry is closer than 0.06 m to the camera).  The rule concerns camera geometry and file / identity checks only, was fixed before "
                     "any CONFIRM-2 scene was generated and uses no outcome; nothing was redrawn or repaired.")
RULE_PRIMARY = ("primary list = the first N scenes (N = 200) of confirm2_plates_all4.txt in the plan's queue order (plan/queue.jsonl line order: recipes alternate, strata cycle), a rule declared before generation; "
                "when fewer than N scenes pass, the primary list is all of them and the shortfall is stated")


# ------------------------------------------------------------------------------------------------------------------------ ids, roots, the patch of eval.confirmcap
def is_c2_sid(sid: str) -> bool:
    return SID_RANGE[0] <= cc.sid_num(sid) < SID_RANGE[1]


def c2_cfg(nd=None, plan_dir=None) -> dict:
    nd, plan_dir = nd or ND_DEFAULT, plan_dir or PLAN_DEFAULT
    return {"pool": "c2", "stock_root": f"{nd}/gen", "plan": f"{plan_dir}/plan.json", "assets": f"{plan_dir}/assets_{{set}}.jsonl",
            "collision": f"{S}/poolwide/collision_v2", "rejects": f"{S}/poolwide/v2/asset_rejects_v2.json"}


@contextlib.contextmanager
def patched(nd=None, plan_dir=None):
    """Install the CONFIRM-2 selection into eval.confirmcap: the id range of `is_confirm_sid` (so `accepted_plate_confirm` accepts exactly set == confirm plate scenes with a CONFIRM-2 id and raises for any other id, the first sealed set's
    included), the generation tree and its job-table defaults, the notes of the summary; restored on exit."""
    names = ("CONFIRM_SID_RANGE", "NG2", "NG2_CFG", "LOW_CAMERA_NOTE", "PRIMARY_STATEMENT")
    saved = {k: getattr(cc, k) for k in names}
    cc.CONFIRM_SID_RANGE = SID_RANGE
    cc.NG2 = nd or ND_DEFAULT
    cc.NG2_CFG = c2_cfg(nd, plan_dir)
    cc.LOW_CAMERA_NOTE, cc.PRIMARY_STATEMENT = LOW_CAMERA_NOTE, PRIMARY_STATEMENT
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(cc, k, v)


def refuse_root(path, what="--out") -> None:
    """Every write of this module goes under the CONFIRM-2 root (OUT_DEFAULT); a path elsewhere (the first set's trees included) is refused.  Tests set C2_TEST_ROOT."""
    if path is None or os.environ.get("C2_TEST_ROOT"):
        return
    real, root = os.path.realpath(str(path)), os.path.realpath(OUT_DEFAULT)
    if real != root and not real.startswith(root + os.sep):
        raise SystemExit(f"REFUSED: {what} {path} is not under {OUT_DEFAULT}")


def refuse_ids(ids) -> None:
    bad = [s for s in ids if not is_c2_sid(s)]
    if bad:
        raise SystemExit(f"REFUSED: {bad[:3]} are not CONFIRM-2 scene ids (s{SID_RANGE[0]}-s{SID_RANGE[1] - 1}); the first sealed set and every other set are never touched here")


# ------------------------------------------------------------------------------------------------------------------------ the live manifest, rows, plan order
def snapshot_manifest(src, dst) -> dict:
    """Atomic copy of the COMPLETE lines of the live generation manifest that carry the confirm marker (the finisher appends / rewrites it while the captures follow).  A parsed line of another set or outside the id range aborts;
    an unparsable line (a write in progress) is skipped and counted; a read that shows fewer accepted rows than the existing snapshot keeps the old snapshot (accepted rows never disappear)."""
    src, dst = Path(src), Path(dst)
    if not src.exists():                                   # the generation chain has not written its first row yet: an empty snapshot (an existing one is kept)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            dst.write_text("")
        return {"lines_in_source": 0, "confirm_rows": 0, "lines_without_the_marker": 0, "skipped_partial": 0, "accepted_plate": 0, "kept_old": dst.stat().st_size > 0, "source_missing": True}
    raw = src.read_bytes()
    keep, skipped, total, other = [], 0, 0, 0
    marker = b'"set": "confirm"'
    for ln in raw.split(b"\n")[:-1]:                    # [:-1]: the text after the last newline is empty or a line still being written
        total += 1
        if marker not in ln:
            other += 1
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            skipped += 1
            continue
        if r.get("set") != SET or not is_c2_sid(r["scene"]):
            raise ValueError(f"snapshot refuses a row: set {r.get('set')!r} scene {r.get('scene')!r}")
        keep.append(ln.decode())
    with patched():
        acc = cc.accepted_plate_confirm([json.loads(x) for x in keep])
        old = cc.accepted_plate_confirm([json.loads(x) for x in dst.read_text().splitlines() if x.strip()]) if dst.exists() else []
    out = {"lines_in_source": total, "confirm_rows": len(keep), "lines_without_the_marker": other, "skipped_partial": skipped, "accepted_plate": len(acc), "kept_old": False}
    if len(acc) < len(old):
        out.update(kept_old=True, accepted_plate=len(old))
        return out
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + f".tmp{socket.gethostname()}{os.getpid()}")
    tmp.write_text("".join(x + "\n" for x in keep))
    os.replace(tmp, dst)
    return out


def plan_order(queue=None) -> dict[str, int]:
    """scene id -> line index in the plan's queue (the order in which the generation chain claims the scenes and the captures follow)."""
    q = Path(queue or f"{PLAN_DEFAULT}/queue.jsonl")
    if not q.exists():
        return {}
    return {json.loads(ln)["sid"]: i for i, ln in enumerate(q.read_text().splitlines()) if ln.strip()}


def order_rows(rows: list[dict], order: dict[str, int] | None = None) -> list[dict]:
    order = order if order is not None else plan_order()
    return sorted(rows, key=lambda r: (order.get(r["sid"], 10 ** 9), r["sid"]))


def rows_c2(manifest_rows: list[dict], queue=None) -> list[dict]:
    with patched():
        rows = cc.rows_from_manifest(manifest_rows)
    return order_rows(rows, plan_order(queue))


# ------------------------------------------------------------------------------------------------------------------------ claim-time checks, claims, commands, renders
def check_row_t2(row: dict) -> str | None:
    """confirmcap's pre-render check of a row against the stock scan's own gt.json (seed, scene index, plate, recipe) plus the id range."""
    if not is_c2_sid(row["sid"]):
        return "REFUSED: not a CONFIRM-2 scene id"
    return cc.check_row_vs_stock(row)


def check_row_rep(row: dict) -> str | None:
    """Pre-render check of a repeat: the row checks of capture 1, and the replay of the stock scan's finalize stream reproduces the device parameters recorded in the stock gt.json (so no render is spent on a repeat that cannot be made with the
    same device).  The check of eval.valrep reads the existing T2 capture; a CONFIRM-2 repeat does not depend on capture 1 (both only need the settled stock scene), so the stock scan is the reference here."""
    why = check_row_t2(row)
    if why:
        return why
    try:
        from synth import simv2
        stock = Path(row["stock_root"])
        gt = cc.read_json(stock / "scans" / row["sid"] / "gt.json")
        spec = cc.read_json(stock / "specs" / row["sid"] / "spec.json")
        pv = gt.get("provenance") or {}
        return vr.check_sensor_replay(gt, row["sid"], int(row["seed"]), pv.get("noise_profile") or "iphone_v2", simv2.flags_of_spec(spec), spec["camera"]["timestamps"])
    except Exception as e:      # noqa: BLE001
        return f"sensor replay check crashed: {type(e).__name__}: {e}"


VALIDATORS = {"T2": check_row_t2, "rep2": check_row_rep, "rep3": check_row_rep}


def claim_next_c2(rows: list[dict], out_root, arms, job: str, now: float | None = None, order: dict | None = None):
    """Atomically claim the first (scene, capture) without a scan, a dead marker or a live claim, scene by scene in the plan's queue order and, inside a scene, in the order of `arms`; a row that fails its capture's claim-time
    check is marked dead with the reason instead of being rendered.  (eval.confirmcap.claim_next is capture-major; calling it per (scene, capture) keeps its claim / stale-claim rules.)"""
    for arm in arms:
        if arm not in VALIDATORS:
            raise ValueError(f"unknown capture {arm!r}")
    for row in order_rows(rows, order):
        for arm in arms:
            got = cc.claim_next([row], out_root, [arm], job, now=now, validate=VALIDATORS[arm])
            if got is not None:
                return got
    return None


def finish_c2(out, arm: str, sid: str, rc: int, max_fails: int = cc.MAX_FAILS) -> str:
    """eval.confirmcap.finish (done / retry / dead).  A render that failed once (an infrastructure death: the batch left `<arm>/failed/<sid>.log`) and then succeeded on a retry is a valid capture, but the first set's error-rows gate would
    fail it for the stale log: on `done` the log is MOVED to state/retried_logs/<arm>_<sid>.log (kept for the record, not deleted).  A deterministic failure fails again and never reaches `done`."""
    refuse_ids([sid])
    r = cc.finish(out, arm, sid, rc, max_fails)
    if r == "done":
        f = Path(out) / arm / "failed" / f"{sid}.log"
        if f.exists():
            d = Path(out) / "state" / "retried_logs"
            d.mkdir(parents=True, exist_ok=True)
            os.replace(f, d / f"{arm}_{sid}.log")
    return r


def build_cmd(row: dict, arm: str, out, code, blender: str, keep_raw: bool = True, settle_only: bool = False) -> list[str]:
    refuse_ids([row["sid"]])
    if arm == "T2":
        return cc.render_args(row, "T2", out, code, blender, keep_raw=keep_raw, settle_only=settle_only)
    return vr.render_args_rep(row, vr.rep_of_arm(arm), out, code, blender, keep_raw=keep_raw, settle_only=settle_only)


def _opt(args: list[str], name: str):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None


def batch_main(rep: int, rest: list[str]) -> int:
    """Run `synth.batch` for repeat `rep` with the unchanged replacements of eval.valrep installed; the guards are this set's (one scene per process, a CONFIRM-2 id, a root under the CONFIRM-2 root, a --lowring T2 --from-settled render)."""
    if rep not in REPS:
        raise SystemExit(f"REFUSED: repeat index {rep} (allowed {REPS})")
    if _opt(rest, "--n") != "1" or _opt(rest, "--start") is None:
        raise SystemExit("REFUSED: one scene per process (--n 1 --start N)")
    sid = f"s{int(_opt(rest, '--start')):06d}"
    if not is_c2_sid(sid):
        raise SystemExit(f"REFUSED: {sid} is not a CONFIRM-2 scene id")
    root = _opt(rest, "--root") or ""
    if not os.path.realpath(root).startswith(os.path.realpath(OUT_DEFAULT) + os.sep) and not os.environ.get("C2_TEST_ROOT"):
        raise SystemExit(f"REFUSED: --root must be under {OUT_DEFAULT} (got {root})")
    if _opt(rest, "--lowring") != "T2" or not _opt(rest, "--from-settled"):
        raise SystemExit("REFUSED: a repeat is a --lowring T2 --from-settled render")
    from synth import batch as B
    with vr.patched_generator(sid, rep):
        sys.argv = ["synth.batch"] + list(rest)
        B.main()
    return 0


# ------------------------------------------------------------------------------------------------------------------------ QA
def qa_rep_c2(row: dict, out_root, rep: int, manifest_row=None, gt_pose: bool = True, qa_gate_dir=None, identity_tol=None) -> dict:
    """QA of one repeat: eval.valrep.qa_rep against capture 1 of the same scene (OUT/T2).  When capture 1 has no scan (its render died) the repeat cannot be compared: a record that says so (class `no_reference`; the scene fails anyway)."""
    arm = vr.rep_arm(rep)
    if not (Path(out_root) / "T2" / "scans" / row["sid"] / "gt.json").exists():
        return {"sid": row["sid"], "rep": rep, "arm": arm, "recipe": row.get("recipe") or "v1", "ok": False, "no_reference": True, "checks": {},
                "reasons": ["no capture 1 (T2) scan of this scene to compare the repeat with (its render failed or is missing)"], "identity_tolerance": identity_tol}
    return vr.qa_rep(row, out_root, rep, manifest_row, gt_pose=gt_pose, qa_gate_dir=qa_gate_dir, identity_tol=identity_tol, t2_root=f"{out_root}/T2", pair=True)


def rep_class(q: dict | None, dead: bool = False) -> str:
    if q is not None and q.get("no_reference"):
        return "no_reference"
    return vr.failure_class_rep(q, dead)


def qa_paths(out_root, arm: str, sid: str) -> Path:
    return Path(out_root) / ("qa" if arm == "T2" else f"qa_rep/{arm}") / f"{sid}.json"


def gate_dir_for(gate_root, arm: str):
    return None if gate_root is None else (str(gate_root) if arm == "T2" else f"{gate_root}/{arm}")


def run_qa(rows: list[dict], mrows: dict, out_root, arms, gate_root, identity_tol, sids=None, gt_pose: bool = True, workers: int = 1) -> dict:
    """QA of every (scene, capture) that has a scan or a dead marker (and is in `sids` when given); writes the per-scene JSONs; returns {arm: [(sid, ok, first reasons)]}."""
    res: dict = {}
    for arm in arms:
        todo = [r for r in rows if (not sids or r["sid"] in set(sids)) and ((Path(out_root) / arm / "scans" / r["sid"] / "gt.json").exists() or cc.dead_path(out_root, arm, r["sid"]).exists())]
        for r in todo:
            qa_paths(out_root, arm, r["sid"]).parent.mkdir(parents=True, exist_ok=True)

        def one(r, arm=arm):
            if arm == "T2":
                q = cc.qa_scene(r, out_root, "T2", mrows.get(r["sid"]), gt_pose=gt_pose, qa_gate_dir=gate_dir_for(gate_root, arm), identity_tol=identity_tol)
            else:
                q = qa_rep_c2(r, out_root, vr.rep_of_arm(arm), mrows.get(r["sid"]), gt_pose=gt_pose, qa_gate_dir=gate_dir_for(gate_root, arm), identity_tol=identity_tol)
            qa_paths(out_root, arm, r["sid"]).write_text(json.dumps(q, indent=1, sort_keys=True, default=float))
            return r["sid"], bool(q["ok"]), q["reasons"][:2]
        if workers > 1:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(workers) as ex:
                res[arm] = list(ex.map(one, todo))
        else:
            res[arm] = [one(r) for r in todo]
    return res


# ------------------------------------------------------------------------------------------------------------------------ sensor variants
def make_variants_rep(gen_root, label: str, sids: list[str], var_root, variants, log=print) -> dict:
    """lidar_v3b variants of a REPEAT capture from its kept raw frames.  The device is HELD (the sensor parameters, the persistent bias field included, are those of seed 0, i.e. of capture 1's variants: `lidar_params` of the variants of
    all three captures are equal, the same rule as the repeat scan itself, docs/VAL_REPEAT.md section 1.2); the per-frame noise is drawn FRESH from the repeat's own seed (gt.json provenance.seed = scene seed + 1000003 x rep), so the
    three captures' noise is independent.  Capture 1 uses `eval.confirmcap.make_variants` (seed 0) unchanged, as in the first sealed set."""
    import numpy as np
    from eval.lidarsim_make import VARIANTS as VDEF
    from eval.lidarsim_refinalize import _parse_sets, build
    from synth.lidar_v3 import LidarV3Params
    gen_root = Path(gen_root)
    out = {"made": [], "skipped": [], "failed": {}}
    for sid in sids:
        try:
            gt = cc.read_json(gen_root / "scans" / sid / "gt.json")
            seed = int((gt.get("provenance") or {})["seed"])
        except Exception as e:      # noqa: BLE001     one unreadable scan must not stop the other scenes of the shard
            out["failed"][f"{sid}:gt.json"] = f"{type(e).__name__}: {e}"
            log(sid, "FAILED", out["failed"][f"{sid}:gt.json"])
            continue
        sidn = cc.sid_num(sid)
        for v in variants:
            o = cc.variant_dir(var_root, v, label, sid)
            if (o / "gt.json").exists():
                out["skipped"].append((sid, v))
                continue
            preset, sets = VDEF[v]
            t = time.time()
            os.environ.pop("LIDAR_V3_PRESET", None)
            if preset:
                os.environ["LIDAR_V3_PRESET"] = preset
            try:
                p0 = LidarV3Params.for_scan(np.random.default_rng([0, sidn, 3434]))
                if sets:
                    p0 = p0.with_overrides(_parse_sets(sets))
                o.parent.mkdir(parents=True, exist_ok=True)
                build(gen_root / "scans" / sid, gen_root / "raw" / sid, o, seed=seed, params=p0)
                out["made"].append((sid, v))
                log(sid, v, f"{time.time() - t:.0f}s")
            except Exception as e:      # noqa: BLE001
                out["failed"][f"{sid}:{v}"] = f"{type(e).__name__}: {e}"
                log(sid, v, "FAILED", out["failed"][f"{sid}:{v}"])
            finally:
                os.environ.pop("LIDAR_V3_PRESET", None)
    return out


def variant_status_c2(var_root, sids: list[str], variants=VARIANTS, labels=LABELS) -> dict:
    """Per (variant, label): the scenes with a complete variant scan (gt.json and the right number of frames); per variant, the scenes whose variants of ALL given labels carry identical `lidar_params`."""
    out: dict = {}
    for v in variants:
        for lab in labels:
            have = []
            for s in sids:
                d = cc.variant_dir(var_root, v, lab, s)
                if (d / "gt.json").exists() and len(list((d / "depth").glob("*.f32"))) == LABEL_FRAMES[lab]:
                    have.append(s)
            out[f"{v}/{lab}"] = have
        same, differ = [], []
        for s in sids:
            recs = [cc.variant_dir(var_root, v, lab, s) / "gt.json" for lab in labels]
            if all(f.exists() for f in recs):
                ref = cc.read_json(recs[0]).get("lidar_params")
                (same if all(cc._same(ref, cc.read_json(f).get("lidar_params")) for f in recs[1:]) else differ).append(s)
        out[f"{v}/lidar_params_equal"] = same
        out[f"{v}/lidar_params_differ"] = differ
    return out


# ------------------------------------------------------------------------------------------------------------------------ lists and the acceptance table
def generation_counts(manifest_rows: list[dict]) -> dict:
    """What the generation chain did with the planned scenes (manifest rows of the set): scenes started, accepted at the first attempt / after a retry, failed (rejected twice, generation failed twice), rows by status."""
    by: dict[str, list[dict]] = {}
    for r in manifest_rows:
        by.setdefault(r["scene"], []).append(r)
    acc_first = acc_retry = failed = open_ = 0
    for sid, rs in by.items():
        if any(r["status"] == "accepted" for r in rs):
            best = max((r for r in rs if r["status"] == "accepted"), key=lambda r: int(r.get("attempt", 0)))
            if int(best.get("attempt", 0)) == 0:
                acc_first += 1
            else:
                acc_retry += 1
        elif any(int(r.get("attempt", 0)) >= 1 and r["status"] in ("rejected", "gen_failed", "finalize_failed") for r in rs) or any(r["status"] in ("gen_failed", "finalize_failed") for r in rs):
            failed += 1
        else:
            open_ += 1
    return {"scenes_with_a_manifest_row": len(by), "accepted_first_attempt": acc_first, "accepted_after_retry": acc_retry, "failed": failed, "open": open_,
            "rows_by_status": dict(sorted(Counter(r["status"] for r in manifest_rows).items()))}


def family_table(acc_rows: list[dict], sids: set[str]) -> dict:
    fam: Counter = Counter()
    fresh: dict = {}
    for r in acc_rows:
        if r["scene"] not in sids:
            continue
        for it in r.get("items") or []:
            fam[it["family"]] += 1
            fresh[it["family"]] = bool(it.get("family_fresh"))
    tot = sum(fam.values())
    return {"n_items": tot, "n_families": len(fam), "n_fresh_families": sum(fresh.values()), "fresh_item_share": (sum(c for f, c in fam.items() if fresh[f]) / tot) if tot else None,
            "max_family_share": (max(fam.values()) / tot) if tot else None, "items_by_family": {f: {"items": c, "fresh": fresh[f]} for f, c in sorted(fam.items(), key=lambda x: (-x[1], x[0]))}}


def build_c2_lists(*args, **kw) -> tuple[dict, dict]:
    with patched():
        return _build_c2_lists(*args, **kw)


def _build_c2_lists(manifest_rows: list[dict], qa_dir, qa_rep_dir, out_root, var_root=None, queue=None, ng2_list=None, pool_index=None, families=None, identity_tol=None, n_primary: int = N_PRIMARY,
                    n_queue: int | None = None) -> tuple[dict, dict]:
    """The lists and the summary: a pure function of the manifest rows, the QA JSONs (capture 1 + stock under qa_dir, the repeats under qa_rep_dir/repK) and the dead markers; no clock, no randomness.  Every QA record must have been made
    with the identity tolerance the builder is asked for."""
    acc = cc.accepted_plate_confirm(manifest_rows)
    order = plan_order(queue)
    both, sm = cc.build_lists(manifest_rows, qa_dir, out_root, None, "T2", ng2_list, pool_index, families, identity_tol=identity_tol)
    bset = set(both)
    rep: dict = {}
    digest, rep_qas = [], []
    for k in REPS:
        arm = vr.rep_arm(k)
        d = {}
        for r in acc:
            sid = r["scene"]
            f = Path(qa_rep_dir) / arm / f"{sid}.json"
            dead = cc.dead_path(out_root, arm, sid).exists()
            q = None
            if f.exists():
                txt = f.read_text()
                q = json.loads(txt)
                cc.check_qa_tolerance(q, identity_tol)
                digest.append(cc.sha256_text(txt))
                rep_qas.append(q)
            d[sid] = {"class": rep_class(q, dead), "ok": bool(q and q.get("ok")), "reasons": (q or {}).get("reasons") or ([cc.dead_reason(out_root, arm, sid)] if dead else [])}
        rep[k] = d
    ok_rep = {k: sorted(s for s in rep[k] if rep[k][s]["ok"]) for k in REPS}
    all4 = sorted(s for s in bset if all(rep[k][s]["ok"] for k in REPS))
    all4_in_order = sorted(all4, key=lambda s: (order.get(s, 10 ** 9), s))
    primary = sorted(all4_in_order[:n_primary])
    t2_pending = set(sm["pending"])
    pending = sorted(r["scene"] for r in acc if r["scene"] in t2_pending or any(rep[k][r["scene"]]["class"] == "pending" for k in REPS))
    pending_set, all4_set, primary_set = set(pending), set(all4), set(primary)
    fails = []
    for r in acc:
        sid = r["scene"]
        if sid in sm["failures"]:
            fails.append({"scene": sid, "capture": "T2+stock", "class": sm["failure_detail"][sid]["class"], "reasons": sm["failures"][sid]})
        for k in REPS:
            if not rep[k][sid]["ok"] and rep[k][sid]["class"] != "pending":
                fails.append({"scene": sid, "capture": vr.rep_arm(k), "class": rep[k][sid]["class"], "reasons": rep[k][sid]["reasons"]})
    n_t2_pass = len(both)
    cond = {f"rep{k}_pass_given_stock_and_T2_pass": sum(rep[k][s]["ok"] for s in bset) for k in REPS}
    cond["both_repeats_pass_given_stock_and_T2_pass"] = sum(all(rep[k][s]["ok"] for k in REPS) for s in bset)
    gen = generation_counts(manifest_rows)
    scenes = {}
    for r in acc:
        sid = r["scene"]
        base = dict(sm["scenes"][sid])
        base.update({"plan_index": order.get(sid), "rep2_ok": rep[2][sid]["ok"], "rep3_ok": rep[3][sid]["ok"], "all4": sid in all4_set, "in_primary": sid in primary_set})
        scenes[sid] = base
    by_group = {}
    for name, fn in (("by_recipe", lambda r: r.get("recipe_requested") or r.get("recipe") or "v1"), ("by_layout", lambda r: r.get("layout")), ("by_stratum", lambda r: r.get("stratum")),
                     ("by_n_items", lambda r: r.get("n_items", len(r.get("items") or [])))):
        g: dict = {}
        for r in acc:
            if r["scene"] in pending_set:
                continue
            d = g.setdefault(str(fn(r)), {"n": 0, "all4": 0})
            d["n"] += 1
            d["all4"] += r["scene"] in all4_set
        by_group[name] = {k: {**v, "all4_rate": round(v["all4"] / v["n"], 4) if v["n"] else None} for k, v in sorted(g.items(), key=lambda x: (len(x[0]), x[0]))}
    summary = {
        "set": "CONFIRM-2", "definition": "scene = an accepted plate scene of the CONFIRM-2 generation manifest; capture 1 = the stock 24 frames + 8 low frames (arm T2 of docs/LOW_RING.md, as the first sealed set), captures 2 and 3 = the repeats of docs/VAL_REPEAT.md; "
                   "all4 = the stock capture, capture 1 and both repeats pass every gate", "identity_tolerance": identity_tol,
        "primary_rule": RULE_PRIMARY, "n_primary_target": n_primary, "n_queue_lines": n_queue if n_queue is not None else len(order),
        "generation": gen,
        "acceptance_table": {"generation_accepted_plate_scenes": len(acc), "stock_pass": sm["n_stock_pass"], "T2_pass": sm["n_t2_pass"], "stock_and_T2_pass": n_t2_pass,
                             "rep2_pass": len(ok_rep[2]), "rep3_pass": len(ok_rep[3]), **cond, "all4": len(all4), "primary": len(primary), "pending": len(pending),
                             "T2_failure_classes": (sm.get("failure_breakdown") or {}).get("classes"), "rep2_classes": dict(sorted(Counter(v["class"] for v in rep[2].values()).items())),
                             "rep3_classes": dict(sorted(Counter(v["class"] for v in rep[3].values()).items()))},
        "n_accepted_plate_confirm": len(acc), "n_stock_t2_both_pass": n_t2_pass, "n_rep2_ok": len(ok_rep[2]), "n_rep3_ok": len(ok_rep[3]), "n_all4": len(all4), "n_primary": len(primary), "n_pending": len(pending), "pending": pending,
        "target_met": len(all4) >= n_primary, "by_recipe_all4": dict(Counter(scenes[s]["recipe"] for s in all4)), "by_group": by_group, "failures": fails,
        "family_all4": family_table(acc, set(all4)), "family_primary": family_table(acc, set(primary)),
        "sensitivity_counts_all4": {"scenes_any_mass_suspect": sum(scenes[s]["any_mass_suspect"] for s in all4), "scenes_any_mesh_in_old_pool": sum(scenes[s]["any_mesh_in_old_pool"] for s in all4),
                                    "items": sum(scenes[s]["n_items"] for s in all4)},
        "capture_pair_stock_vs_T2": sm.get("capture_pair_stats"), "capture_pair_repeats_vs_T2": vr.capture_pair_summary(rep_qas), "join_check": sm.get("join_check"), "cross_check_ng2_list": sm.get("cross_check_ng2_list"),
        "identity": sm.get("identity"), "failure_breakdown_T2": sm.get("failure_breakdown"), "scenes": scenes,
        "inputs_digest": cc.sha256_text(sm["inputs_digest"] + "\n" + "\n".join(sorted(digest)))}
    if var_root is not None:
        want = {"stock": sorted(bset), "T2": sorted(bset), "rep2": all4, "rep3": all4}
        out = {}
        missing = {}
        for lab, ids in want.items():
            vs = variant_status_c2(var_root, ids, VARIANTS, (lab,))
            for v in VARIANTS:
                out[f"{v}/{lab}"] = len(vs[f"{v}/{lab}"])
                missing[f"{v}/{lab}"] = sorted(set(ids) - set(vs[f"{v}/{lab}"]))
        eq = variant_status_c2(var_root, all4, VARIANTS, LABELS)
        for v in VARIANTS:
            out[f"{v}/lidar_params_equal_all4_labels"] = len(eq[f"{v}/lidar_params_equal"])
        summary["sensor_variants"] = out
        summary["sensor_variants_missing"] = missing
        summary["sensor_variants_expected"] = {k: len(v) for k, v in want.items()}
    lists = {"confirm2_t2_both.txt": both, "confirm2_rep2_ok.txt": ok_rep[2], "confirm2_rep3_ok.txt": ok_rep[3], "confirm2_plates_all4.txt": all4, "confirm2_plates_primary.txt": primary}
    return lists, summary


def summary_markdown(sm: dict) -> str:
    a = sm["acceptance_table"]
    L = ["# CONFIRM-2 capture: acceptance table and lists (generated by `eval.seal2cap lists`)", "", sm["definition"], "",
         f"* plan: {sm['n_queue_lines']} queue lines; generation: {sm['generation']['accepted_first_attempt']} accepted at the first attempt, {sm['generation']['accepted_after_retry']} after a retry, {sm['generation']['failed']} failed, {sm['generation']['open']} open; rows by status {sm['generation']['rows_by_status']}",
         f"* accepted plate scenes {a['generation_accepted_plate_scenes']}; stock passes {a['stock_pass']}, capture 1 passes {a['T2_pass']}, stock and capture 1 {a['stock_and_T2_pass']}; repeat 2 passes {a['rep2_pass']}, repeat 3 passes {a['rep3_pass']}; "
         f"given stock and capture 1: rep2 {a['rep2_pass_given_stock_and_T2_pass']}, rep3 {a['rep3_pass_given_stock_and_T2_pass']}, both {a['both_repeats_pass_given_stock_and_T2_pass']}",
         f"* **all four captures pass: {a['all4']}**; primary list {a['primary']} (target {sm['n_primary_target']}: {'met' if sm['target_met'] else 'NOT MET'}); pending {a['pending']}",
         f"* capture 1 classes {a['T2_failure_classes']}; repeat 2 classes {a['rep2_classes']}; repeat 3 classes {a['rep3_classes']}", f"* all4 by recipe {sm['by_recipe_all4']}",
         f"* families in all4: {sm['family_all4']['n_families']} ({sm['family_all4']['n_fresh_families']} fresh), {sm['family_all4']['n_items']} items, fresh-family item share {sm['family_all4']['fresh_item_share']}, largest family share {sm['family_all4']['max_family_share']}",
         f"* primary rule: {sm['primary_rule']}"]
    if "sensor_variants" in sm:
        L.append("* sensor variants (present / expected): " + ", ".join(f"{k} {v}/{sm['sensor_variants_expected'][k.split('/')[1]]}" for k, v in sorted(sm["sensor_variants"].items()) if "/lidar" not in k) +
                 "; lidar_params equal across the four captures: " + ", ".join(f"{k} {v}" for k, v in sorted(sm["sensor_variants"].items()) if "/lidar" in k))
    jc = sm.get("join_check") or {}
    L.append(f"* metadata join check ({', '.join(jc.get('checked_against', [])) or 'none'}): {'ok' if jc.get('ok') else 'MISMATCHES'}, {jc.get('n_items')} items")
    for name in ("by_recipe", "by_layout", "by_stratum", "by_n_items"):
        L.append(f"* all4 {name.replace('_', ' ')}: " + "; ".join(f"{k}: {v['all4']} of {v['n']} ({100 * (v['all4_rate'] or 0):.1f} %)" for k, v in sm["by_group"][name].items()))
    L += ["* " + LOW_CAMERA_NOTE, "", "**" + PRIMARY_STATEMENT + "**"]
    if sm["failures"]:
        L += ["", "## Failures (scene, capture, class: reasons)", ""] + [f"* {f['scene']} {f['capture']}: {f['class']}: {'; '.join(f['reasons'])[:300]}" for f in sm["failures"]]
    if sm["pending"]:
        L += ["", f"## Pending: {len(sm['pending'])} scenes", "", ", ".join(sm["pending"][:60]) + (" ..." if len(sm["pending"]) > 60 else "")]
    return "\n".join(L) + "\n"


def failures_tsv(sm: dict) -> str:
    return "scene\tcapture\tclass\treason\n" + "".join(f"{f['scene']}\t{f['capture']}\t{f['class']}\t{'; '.join(f['reasons'])[:300]}\n" for f in sm["failures"])


def plan_order_tsv(rows: list[dict], sm: dict, order: dict) -> str:
    out = ["scene\tplan_index\trecipe\tlayout\tstratum\tall4\tin_primary\n"]
    for s in sorted(sm["scenes"], key=lambda s: (order.get(s, 10 ** 9), s)):
        v = sm["scenes"][s]
        out.append(f"{s}\t{v['plan_index']}\t{v['recipe']}\t{v['layout']}\t{v['stratum']}\t{int(v['all4'])}\t{int(v['in_primary'])}\n")
    return "".join(out)


def readiness_c2(rows: list[dict], out_root) -> dict:
    """Can the UNCHANGED frozen runner / scorer read the scans?  The checks of `eval.valdev_prep.check` applied to (stock capture, capture) of every scene and every capture that has a scan: layout and frame counts, per-frame GT masks and
    `instances.json`, `gt/points.npz`, and the scored ground-truth items identical to the stock capture's.  Existence, counts and small json comparisons only; nothing is run on the scans."""
    from eval import frozen_score as FS
    from eval import frozen_seal as FSEAL
    probs: dict = {}
    n = 0
    for r in rows:
        sid = r["sid"]
        st = Path(r["stock_root"]) / "scans" / sid
        for arm in ARMS:
            d = Path(out_root) / arm / "scans" / sid
            if not (d / "gt.json").exists():
                continue
            n += 1
            pr = [f"{arm}: {p}" for p in FSEAL.check_scan(d, cc.N_STOCK + cc.N_LOW)]
            nm = FSEAL.n_files(d / "gt" / "masks", ".png")
            if nm != cc.N_STOCK + cc.N_LOW:
                pr.append(f"gt/masks holds {nm} png files, expected {cc.N_STOCK + cc.N_LOW}")
            for f in ("gt/masks/instances.json", "gt/points.npz"):
                if not (d / f).is_file():
                    pr.append(f"{f} missing")
            if not pr:
                try:
                    FS.check_truth_equal(FS.load_gt(st), FS.load_gt(d), sid)
                except Exception as e:      # noqa: BLE001
                    pr.append("gt check: " + repr(e)[:200])
            if pr:
                probs[f"{arm}/{sid}"] = pr
    return {"n_scans_checked": n, "n_with_problems": len(probs), "ok": not probs, "problems": probs}


# ------------------------------------------------------------------------------------------------------------------------ CLI
def _itol(a):
    return cc.make_tol(a.identity_tol_rel, a.identity_tol_abs)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "batch":
        cut = argv.index("--") if "--" in argv else len(argv)
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd")
        ap.add_argument("--rep", type=int, required=True)
        a = ap.parse_args(argv[:cut])
        return batch_main(a.rep, argv[cut + 1:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    man = f"{OUT_DEFAULT}/manifest_c2.jsonl"

    def add(name, manifest=True, out=True):
        p = sp.add_parser(name)
        if manifest:
            p.add_argument("--manifest", default=man)
        if out:
            p.add_argument("--out", default=OUT_DEFAULT)
        return p

    p = sp.add_parser("snapshot"); p.add_argument("--src", default=f"{ND_DEFAULT}/manifest.jsonl"); p.add_argument("--dst", default=man)
    p = add("rows"); p.add_argument("--queue", default=None); p.add_argument("--out-file", default=None)
    p = add("claim"); p.add_argument("--arms", default=" ".join(ARMS)); p.add_argument("--job", default="manual"); p.add_argument("--queue", default=None)
    p = add("cmd", manifest=False); p.add_argument("--row", required=True); p.add_argument("--arm", required=True); p.add_argument("--code", required=True)
    p.add_argument("--blender", default=f"{cc.P}/blender/blender-4.2.1-linux-x64"); p.add_argument("--no-keep-raw", action="store_true"); p.add_argument("--settle-only", action="store_true")
    p = add("finish", manifest=False); p.add_argument("--sid", required=True); p.add_argument("--arm", required=True); p.add_argument("--rc", type=int, required=True); p.add_argument("--max-fails", type=int, default=cc.MAX_FAILS)
    p = add("retry-dead", manifest=False); p.add_argument("--arm", default=None)
    p = add("qa"); p.add_argument("--arms", default=" ".join(ARMS)); p.add_argument("--sid", action="append", default=[]); p.add_argument("--gate-dir", default=None)
    p.add_argument("--workers", type=int, default=1); p.add_argument("--no-gt-pose", action="store_true"); p.add_argument("--queue", default=None)
    p = add("variants", manifest=False); p.add_argument("--label", required=True, choices=LABELS); p.add_argument("--scenes", required=True); p.add_argument("--variants", default=",".join(VARIANTS))
    p.add_argument("--shard", default="0/1"); p.add_argument("--link-stock", action="store_true"); p.add_argument("--gen", default=None); p.add_argument("--nd", default=ND_DEFAULT)
    p = add("lists"); p.add_argument("--dest", required=True); p.add_argument("--var", default=None); p.add_argument("--queue", default=None); p.add_argument("--ng2-list", default=None)
    p.add_argument("--pool-index", default=None); p.add_argument("--families", default=None); p.add_argument("--n-primary", type=int, default=N_PRIMARY)
    p = add("e2only"); p.add_argument("--dest", required=True); p.add_argument("--gate-dir", default=None)
    p = add("readiness"); p.add_argument("--dest", required=True); p.add_argument("--queue", default=None); p.add_argument("--ids", default=None, help="restrict the check to the scenes of this list (the all-four list)")
    p = add("drycheck"); p.add_argument("--dry", required=True); p.add_argument("--dest", required=True); p.add_argument("--queue", default=None)
    for name in ("qa", "lists", "e2only"):
        sp.choices[name].add_argument("--identity-tol-rel", type=float, default=ID_TOL_REL)
        sp.choices[name].add_argument("--identity-tol-abs", type=float, default=ID_TOL_ABS)
    a = ap.parse_args(argv)

    if a.cmd == "snapshot":
        print(json.dumps(snapshot_manifest(a.src, a.dst)))
        return 0
    for k in ("out", "dest"):
        refuse_root(getattr(a, k, None), "--" + k)
    if a.cmd == "finish":
        print(finish_c2(a.out, a.arm, a.sid, a.rc, a.max_fails))
        return 0
    if a.cmd == "retry-dead":
        print(cc.retry_dead(a.out, a.arm), "dead markers cleared")
        return 0
    if a.cmd == "cmd":
        row = cc.parse_row(a.row)
        sys.stdout.write("\0".join(build_cmd(row, a.arm, a.out, a.code, a.blender, keep_raw=not a.no_keep_raw, settle_only=a.settle_only)) + "\0")
        return 0
    if a.cmd == "variants":
        ids = [s.strip() for s in open(a.scenes) if s.strip()]
        refuse_ids(ids)
        i, n = map(int, a.shard.split("/"))
        ids = [s for k, s in enumerate(ids) if k % n == i]
        var = a.out + "/var" if not a.out.endswith("/var") else a.out
        with patched(a.nd):
            if a.link_stock:
                r = cc.link_stock_variants(var, ids, tuple(a.variants.split(",")), f"{a.nd}/var/x")
                print({v: f"{len(r['linked'][v])} linked, {len(r['missing'][v])} missing" for v in r["linked"]})
                return 0
            if a.label == "stock":
                r = cc.make_variants(a.gen or f"{a.nd}/gen", "stock", ids, var, a.variants.split(","), log=lambda *x: print(*x, flush=True))
            elif a.label == "T2":
                r = cc.make_variants(a.gen or f"{a.out}/T2", "T2", ids, var, a.variants.split(","), log=lambda *x: print(*x, flush=True))
            else:
                r = make_variants_rep(a.gen or f"{a.out}/{a.label}", a.label, ids, var, a.variants.split(","), log=lambda *x: print(*x, flush=True))
        print(f"{a.label}: made {len(r['made'])}, skipped {len(r['skipped'])}, failed {len(r['failed'])}")
        return 0 if not r["failed"] else 2

    with patched():
        mrows_list = cc.read_jsonl(a.manifest)
        queue = getattr(a, "queue", None)
        rows = rows_c2(mrows_list, queue)
        refuse_ids([r["sid"] for r in rows])
        order = plan_order(queue)
        if a.cmd == "rows":
            txt = "".join(cc.format_row(r) + "\n" for r in rows)
            Path(a.out_file).write_text(txt) if a.out_file else sys.stdout.write(txt)
            return 0
        if a.cmd == "claim":
            arms = a.arms.split()
            got = claim_next_c2(rows, a.out, arms, a.job, order=order)
            if got is None:
                return 1
            print(cc.format_row(got[0]) + "\t" + got[1])
            return 0
        if a.cmd == "readiness":
            if a.ids:
                keep = {ln.split()[0] for ln in Path(a.ids).read_text().splitlines() if ln.strip()}
                rows = [r for r in rows if r["sid"] in keep]
            res = readiness_c2(rows, a.out)
            d = Path(a.dest)
            d.mkdir(parents=True, exist_ok=True)
            (d / "readiness.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
            print(f"{res['n_scans_checked']} scans checked against the frozen runner's layout and truth checks; with problems {res['n_with_problems']}")
            return 0 if res["ok"] else 1
        if a.cmd == "drycheck":
            res = vr.drycheck(rows, f"{a.dry}", reps=REPS, t2_root=f"{a.dry}/T2", row_check=False)
            d = Path(a.dest)
            d.mkdir(parents=True, exist_ok=True)
            (d / "drycheck.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
            print(f"{res['composed']} of {res['n']} repeats composed; camera gates ok {res['camera_ok']}; spec equal beyond the camera {res['spec_equal_beyond_camera']}; problems {len(res['problems'])}")
            return 0
        itol = _itol(a)
        mrows = {r["scene"]: r for r in cc.accepted_plate_confirm(mrows_list)}
        if a.cmd == "qa":
            arms = a.arms.split()
            res = run_qa(rows, mrows, a.out, arms, a.gate_dir, itol, sids=a.sid, gt_pose=not a.no_gt_pose, workers=a.workers)
            for arm, lst in res.items():
                for sid, ok, why in lst:
                    print(arm, sid, "PASS" if ok else "FAIL " + " | ".join(why))
                print(f"{arm}: {len(lst)} scenes checked, {sum(1 for _, ok, _ in lst if ok)} pass")
            return 0
        if a.cmd == "e2only":
            d = Path(a.dest)
            d.mkdir(parents=True, exist_ok=True)
            ids, sm = cc.e2only_scenes(list(mrows.values()), f"{a.out}/qa", a.out, "T2", a.gate_dir, identity_tol=itol)
            (d / "confirm2_e2only_T2.txt").write_text(cc.e2only_txt(sm))
            (d / "confirm2_e2only_T2.json").write_text(json.dumps(sm, indent=1, sort_keys=True) + "\n")
            print(f"T2: {len(ids)} scenes fail only {cc.E2_GATE} (stock passes)")
            for k in REPS:
                txt, smr = vr.e2only_rep(sorted(mrows), f"{a.out}/qa_rep", a.out, k)
                (d / f"confirm2_e2only_{vr.rep_arm(k)}.txt").write_text(txt)
                (d / f"confirm2_e2only_{vr.rep_arm(k)}.json").write_text(json.dumps(smr, indent=1, sort_keys=True, default=float) + "\n")
                print(f"{vr.rep_arm(k)}: {smr['n_scenes']} scenes fail only {cc.E2_GATE}")
            return 0
        if a.cmd == "lists":
            ng2 = [x.strip() for x in open(a.ng2_list) if x.strip()] if a.ng2_list and Path(a.ng2_list).exists() else None
            pidx = {r["id"]: r for r in cc.read_jsonl(a.pool_index)} if a.pool_index and Path(a.pool_index).exists() else None
            fam = cc.read_json(a.families) if a.families and Path(a.families).exists() else None
            lists, sm = build_c2_lists(mrows_list, f"{a.out}/qa", f"{a.out}/qa_rep", a.out, a.var, queue, ng2, pidx, fam, itol, a.n_primary)
            d = Path(a.dest)
            d.mkdir(parents=True, exist_ok=True)
            for name, v in lists.items():
                (d / name).write_text("".join(s + "\n" for s in v))
            (d / "confirm2_failures.tsv").write_text(failures_tsv(sm))
            (d / "confirm2_plan_order.tsv").write_text(plan_order_tsv(rows, sm, order))
            (d / "confirm2cap_summary.json").write_text(json.dumps(sm, indent=1, sort_keys=True, default=float) + "\n")
            (d / "confirm2cap_summary.md").write_text(summary_markdown(sm))
            t = sm["acceptance_table"]
            print(f"accepted {t['generation_accepted_plate_scenes']}; stock+T2 pass {t['stock_and_T2_pass']}; rep2 {t['rep2_pass']}, rep3 {t['rep3_pass']}; ALL FOUR {t['all4']}; primary {t['primary']}; pending {t['pending']}; failures {len(sm['failures'])}")
            return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
