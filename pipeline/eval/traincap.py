"""TRAIN capture (docs/TRAIN_DEV.md section 3): the low-ring second capture (arm T2 of docs/LOW_RING.md) of every accepted PLATE scene of the NON-sealed nightgen2 TRAIN set (manifest `set == "train"`).

A THIN WRAPPER over `eval.confirmcap` (part of the sealed CONFIRM kit, not edited), built like `eval.valcap`: every function of that module is reused unchanged; this file only
  * selects the scenes of the train set (`accepted_plate_train`: `status == accepted`, `set == train`, `container.kind == plate`, id in the train range, never a CONFIRM or validation id) and installs that selection
    into `eval.confirmcap` for the duration of a command (`patched()`, restored afterwards: importing this module changes nothing); the per-item metadata of the summary also carries the mesh origin
    (`pool_origin`) and the item truth numbers (`volume_ml`, `mass_g`, `kcal`),
  * validates a claimed row against the stock `gt.json` including the plate check,
  * differs from valcap in three ways because the generation chain is STILL RUNNING while this one follows it:
      - `snapshot` makes the train-only copy of the live nightgen2 manifest ATOMICALLY (only complete lines that contain the train marker are parsed: no CONFIRM / val row is ever loaded), the workers refresh it before every claim;
      - the generation chain makes the nominal `lidar_v3b` variant only for train scenes (`HIGH_SETS` does not contain train): `variants --label stock` links what the chain made and BUILDS the rest (v3b_high, and v3b_nom when the
        storage guard skipped it) from the kept stock raw frames into the capture's own tree; `--delete-raw` is refused for the stock label and for anything under the nightgen2 root;
      - lists under train names (`train_plates_both.txt`, `train_plates_strict.txt`, `traincap_summary.{json,md}`, `train_plates_e2only.{txt,json}`);
  * adds `e2cause` / `e2report` (tools.valcap_e2cause / tools.valcap_e2report, generic): WHAT the low camera came close to, from the scene's own geometry (possible because the train set is not sealed).
The identity tolerance of the sealed list (amendment B19 of docs/CONFIRM_PREREG.md: relative 1e-12, absolute 1e-12) is the default; every gate is the fixed gate of eval.confirmcap (nothing is re-tuned).  Output root $S/traincap.

  rows | claim | cmd | finish | qa | variants | retry-dead     as in eval.confirmcap (selection patched; `--manifest` should be the train-only snapshot $S/traincap/manifest_train.jsonl)
  snapshot  --src LIVE_MANIFEST --dst SNAPSHOT                                         train-only manifest snapshot (atomic); prints the counts
  lists     --manifest M --out OUT --qa-dir D --dest DIR [--var V] [--e2cause J]       train_plates_both.txt, train_plates_strict.txt (bit-identical subset), traincap_summary.{json,md}
  e2only    --manifest M --out OUT --qa-dir D [--gate-dir G] --dest DIR                train_plates_e2only.{txt,json} (`scene<TAB>frame,frame`, offending low frames 24-31, the sealed run's format)
  e2cause   --manifest M --out OUT --qa-dir D [--gate-dir G] --dest DIR [--overlays DIR]    e2_causes.json / .md
  e2report  --manifest M --out OUT --e2cause J --dest DIR                               e2_report.json / .md (the table objects the low camera came close to)
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

from eval import confirmcap as cc

TRAIN_SET = "train"
TRAIN_SID_RANGE = (994000, 996000)          # s994200-s994369 (v1), s995200-s995369 (v2) and the unused old-plan ids s9940xx-s9951xx; CONFIRM (s990000-s991999) and val (s992000-s993999) are outside
OUT_DEFAULT = f"{cc.S}/traincap"
ID_TOL_REL, ID_TOL_ABS = cc.IDENTITY_TOL_REL, cc.IDENTITY_TOL_ABS      # 1e-12 / 1e-12, the tolerance of the sealed list (B19)
EXTRA_ITEM_KEYS = ("pool_origin", "volume_ml", "mass_g", "kcal")        # on top of confirmcap.META_ITEM_KEYS: the mesh origin and the truth numbers of the item

TRAIN_LOW_CAMERA_NOTE = ("The QA output (synth.qa_gate E2: depth_clean_min_m, depth_noisy_min_m, cam_to_gt_min_m) does not say WHICH object the low camera came close to; for the train set (not sealed) that is "
                         "derived separately from the scene spec, the labelled GT points and the camera path (`traincap e2cause`, e2_causes.json / docs/TRAIN_DEV.md).")
TRAIN_PRIMARY_STATEMENT = ("The list train_plates_both.txt is CONDITIONAL ON A CLEAR LOW-RING PATH: a scene is in it only when its T2 capture passes every synth.qa_gate check, including E2_near_plane (no frame whose "
                           "nearest visible geometry is closer than 0.06 m to the camera), and its stock capture passes too.  Scenes with something close to the low camera path are under-represented in it.  The rule "
                           "concerns camera geometry only (the same fixed gate as the sealed CONFIRM list) and uses no outcome.")


def is_train_sid(sid: str) -> bool:
    return TRAIN_SID_RANGE[0] <= cc.sid_num(sid) < TRAIN_SID_RANGE[1]


def accepted_plate_train(rows: list[dict]) -> list[dict]:
    """Manifest rows of the accepted PLATE scenes of the train set, one per scene (the accepted attempt: the highest attempt among the accepted rows), sorted by scene id.  A bowl never qualifies (plates only);
    a row of another set is ignored; a train row outside the train id range, or any selected CONFIRM / val id, is a data error."""
    best: dict[str, dict] = {}
    for r in rows:
        if r.get("status") != "accepted" or r.get("set") != TRAIN_SET:
            continue
        if (r.get("container") or {}).get("kind") != "plate":
            continue
        sid = r["scene"]
        if r.get("dish") not in (None, "plate"):
            raise ValueError(f"manifest row of {sid}: dish {r.get('dish')!r} but container kind plate")
        if cc.is_confirm_sid(sid):
            raise ValueError(f"REFUSED: manifest row of {sid} is a CONFIRM scene id; the train path never touches the sealed set")
        if not is_train_sid(sid):
            raise ValueError(f"manifest row of {sid} says set train but the id is outside the train range {TRAIN_SID_RANGE}")
        if sid not in best or int(r.get("attempt", 0)) > int(best[sid].get("attempt", 0)):
            best[sid] = r
    return [best[s] for s in sorted(best)]


def check_row_vs_stock_train(row: dict) -> str | None:
    """confirmcap's pre-render check of a row against the stock scan's gt.json, plus the plate check for every set and the refusal of CONFIRM / val ids."""
    if cc.is_confirm_sid(row["sid"]) or not is_train_sid(row["sid"]):
        return "REFUSED: not a train scene id"
    why = cc.check_row_vs_stock(row)
    if why:
        return why
    gt = cc.read_json(Path(row["stock_root"]) / "scans" / row["sid"] / "gt.json")
    if (gt.get("container") or {}).get("kind") != "plate":
        return f"not a plate scene ({(gt.get('container') or {}).get('kind')}): plates only"
    return None


def snapshot_manifest(src, dst) -> dict:
    """The train-only snapshot of the LIVE nightgen2 manifest, written atomically.  The source is read as bytes and only the COMPLETE lines (ending in a newline) that contain the train marker are parsed: no CONFIRM or
    validation row is decoded.  A parsed line that is not a train row, or whose scene id is a CONFIRM / val id, aborts (a data error); an unparsable line (a write in progress) is skipped and counted."""
    src, dst = Path(src), Path(dst)
    raw = src.read_bytes()
    keep, skipped, total = [], 0, 0
    marker = b'"set": "train"'
    for ln in raw.split(b"\n")[:-1]:                    # [:-1]: the text after the last newline is either empty or a line still being written
        total += 1
        if marker not in ln:
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            skipped += 1
            continue
        if r.get("set") != TRAIN_SET or cc.is_confirm_sid(r["scene"]) or not is_train_sid(r["scene"]):
            raise ValueError(f"snapshot refuses a row: set {r.get('set')!r} scene {r.get('scene')!r}")
        keep.append(ln.decode())
    acc = accepted_plate_train([json.loads(x) for x in keep])
    out = {"lines_in_source": total, "train_rows": len(keep), "skipped_partial": skipped, "accepted_plate": len(acc), "kept_old": False}
    if dst.exists():                                    # accepted rows never disappear: fewer of them means the source was read while it was being rewritten, so keep the old snapshot
        old = accepted_plate_train([json.loads(x) for x in dst.read_text().splitlines() if x.strip()])
        if len(acc) < len(old):
            out.update(kept_old=True, accepted_plate=len(old))
            return out
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + f".tmp{os.getpid()}")
    tmp.write_text("".join(x + "\n" for x in keep))
    os.replace(tmp, dst)
    return out


@contextlib.contextmanager
def patched():
    """Install the train selection into eval.confirmcap (every internal caller looks the function up in the module namespace), the train notes and the extended item keys; restore everything on exit."""
    names = ("accepted_plate_confirm", "LOW_CAMERA_NOTE", "PRIMARY_STATEMENT", "META_ITEM_KEYS")
    saved = {k: getattr(cc, k) for k in names}
    cc.accepted_plate_confirm = accepted_plate_train
    cc.LOW_CAMERA_NOTE, cc.PRIMARY_STATEMENT = TRAIN_LOW_CAMERA_NOTE, TRAIN_PRIMARY_STATEMENT
    cc.META_ITEM_KEYS = tuple(saved["META_ITEM_KEYS"]) + EXTRA_ITEM_KEYS
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(cc, k, v)


def train_summary_markdown(sm: dict) -> str:
    """confirmcap's markdown with the CONFIRM wording replaced."""
    t = cc.summary_markdown(sm)
    t = t.replace("# CONFIRM capture, arm", "# TRAIN capture (train plate scenes, not sealed), arm").replace("eval.confirmcap lists", "eval.traincap lists")
    t = t.replace("accepted plate CONFIRM scenes in the manifest", "accepted plate train scenes in the manifest").replace("cross-check with the chain's accepted-plate list", "cross-check with the chain's train accepted-plate list")
    return t


def strict_list(summary: dict) -> list[str]:
    """Scenes of the (tolerant) list whose identity checks are also bit-for-bit identical: `identity_exact is True`."""
    return sorted(s for s, v in summary["scenes"].items() if v.get("in_both_list") and v.get("identity_exact") is True)


def _tol(a):
    return cc.make_tol(a.identity_tol_rel, a.identity_tol_abs)


def _arg(args: list[str], name: str):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None


def check_variants_args(args: list[str]) -> None:
    """The stock raw frames live in the generation chain's tree and are shared: never delete them from here."""
    if "--delete-raw" in args and (_arg(args, "--label") == "stock" or str(_arg(args, "--gen") or "").startswith(cc.NG2)):
        raise SystemExit(f"REFUSED: --delete-raw on the stock label / under {cc.NG2} (the generation chain's raw frames are shared)")
    if _arg(args, "--label") == "T2" and str(_arg(args, "--gen") or "").startswith(cc.NG2):
        raise SystemExit("REFUSED: label T2 with the nightgen2 root")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("rows", "claim", "cmd", "finish", "qa", "variants", "retry-dead"):
        sp.add_parser(name, add_help=False)
    p = sp.add_parser("snapshot")
    p.add_argument("--src", default=f"{cc.NG2}/manifest.jsonl")
    p.add_argument("--dst", default=f"{OUT_DEFAULT}/manifest_train.jsonl")
    for name in ("lists", "e2only", "e2cause", "e2report"):
        p = sp.add_parser(name)
        p.add_argument("--manifest", required=True, help="the train-only snapshot $S/traincap/manifest_train.jsonl")
        p.add_argument("--out", default=OUT_DEFAULT)
        p.add_argument("--dest", required=True)
        p.add_argument("--arm", default=cc.ARM)
        if name == "e2report":
            p.add_argument("--e2cause", required=True)
            continue
        p.add_argument("--qa-dir", default=None)
        p.add_argument("--gate-dir", default=None)
        p.add_argument("--identity-tol-rel", type=float, default=ID_TOL_REL)
        p.add_argument("--identity-tol-abs", type=float, default=ID_TOL_ABS)
        if name == "e2cause":
            p.add_argument("--overlays", default=None, help="directory for one RGB overlay (ring at the closest pixel) per E2-failing scene's deciding frame")
        if name == "lists":
            p.add_argument("--var", default=None)
            p.add_argument("--ng2-list", default=None)
            p.add_argument("--pool-index", default=None)
            p.add_argument("--families", default=None)
            p.add_argument("--e2cause", default=None, help="e2_causes.json of `e2cause`: its counts are copied into the summary")
    a, rest = ap.parse_known_args(argv)

    if a.cmd == "snapshot":
        r = snapshot_manifest(a.src, a.dst)
        print(json.dumps(r))
        return 0
    if a.cmd in ("rows", "claim", "cmd", "finish", "qa", "variants", "retry-dead"):
        args = list(argv if argv is not None else sys.argv[1:])
        if a.cmd == "qa" and "--identity-tol-rel" not in args and "--identity-tol-abs" not in args:
            args += ["--identity-tol-rel", str(ID_TOL_REL), "--identity-tol-abs", str(ID_TOL_ABS)]       # the sealed list's round-off tolerance, not bit for bit
        if a.cmd == "variants":
            check_variants_args(args)
        with patched():
            if a.cmd == "claim":
                cp = argparse.ArgumentParser()
                cp.add_argument("cmd")
                cp.add_argument("--manifest", default=None)
                cp.add_argument("--rows", default=None)
                cp.add_argument("--out", required=True)
                cp.add_argument("--arms", default=cc.ARM)
                cp.add_argument("--job", default="manual")
                c = cp.parse_args(args)
                rows = cc._load_rows(argparse.Namespace(rows=c.rows, manifest=c.manifest))
                got = cc.claim_next(rows, c.out, c.arms.split(), c.job, validate=check_row_vs_stock_train)
                if got is None:
                    return 1
                print(cc.format_row(got[0]) + "\t" + got[1])
                return 0
            return cc.main(args)

    if a.cmd == "e2report":
        from tools import valcap_e2report as R
        with patched():
            acc = accepted_plate_train(cc.read_jsonl(a.manifest))
        res = R.run(acc, a.out, json.loads(Path(a.e2cause).read_text()), a.arm)
        d = Path(a.dest)
        d.mkdir(parents=True, exist_ok=True)
        (d / "e2_report.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
        (d / "e2_report.md").write_text(R.markdown(res).replace("(validation set, T2 captures)", "(train set, T2 captures)"))
        print(f"{res['n_scenes']} scenes, {res['n_distractors']} distractors ({res['n_tall']} tall); by_kind {({k: v['decided_e2_failure'] for k, v in res['by_kind'].items()})}")
        return 0

    itol = _tol(a)
    qa_dir = a.qa_dir or f"{a.out}/qa"
    with patched():
        mrows = cc.read_jsonl(a.manifest)
        acc = accepted_plate_train(mrows)
        d = Path(a.dest)
        d.mkdir(parents=True, exist_ok=True)
        if a.cmd == "lists":
            ng2 = [x.strip() for x in open(a.ng2_list) if x.strip()] if a.ng2_list and Path(a.ng2_list).exists() else None
            pidx = {r["id"]: r for r in cc.read_jsonl(a.pool_index)} if a.pool_index and Path(a.pool_index).exists() else None
            fam = cc.read_json(a.families) if a.families and Path(a.families).exists() else None
            both, summary = cc.build_lists(mrows, qa_dir, a.out, a.var, a.arm, ng2, pidx, fam, identity_tol=itol)
            summary["set"] = TRAIN_SET
            summary["strict_list_note"] = "train_plates_strict.txt = the scenes of train_plates_both.txt whose identity checks also pass bit for bit (identity_exact true); the rest differ at float64 round-off only (relative <= 1e-12)"
            if a.e2cause and Path(a.e2cause).exists():
                ec = cc.read_json(a.e2cause)
                summary["e2_causes"] = {k: ec.get(k) for k in ("n_scenes", "threshold_m", "scene_cause_counts", "frame_cause_counts", "primary_cause_by_scene")}
                summary["failure_breakdown"]["low_camera_object_identity_recorded"] = True
            (d / "train_plates_both.txt").write_text("".join(s + "\n" for s in both))
            (d / "train_plates_strict.txt").write_text("".join(s + "\n" for s in strict_list(summary)))
            (d / "traincap_summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
            (d / "traincap_summary.md").write_text(train_summary_markdown(summary))
            print(f"{len(both)} scenes with both captures passing (strict {len(strict_list(summary))}); failures {summary['n_failed']}, pending {summary['n_pending']}")
            return 0
        if a.cmd == "e2only":
            ids, sm = cc.e2only_scenes(acc, qa_dir, a.out, a.arm, a.gate_dir, identity_tol=itol)
            (d / "train_plates_e2only.txt").write_text(cc.e2only_txt(sm))
            (d / "train_plates_e2only.json").write_text(json.dumps(sm, indent=1, sort_keys=True) + "\n")
            print(f"{len(ids)} scenes fail only {cc.E2_GATE} (stock passes); without an offending frame: {len(sm['scenes_without_offending_frame'])} (low frame: {len(sm['scenes_without_offending_low_frame'])}), "
                  f"with an offending shared frame: {len(sm['scenes_with_offending_shared_frame'])}, gate minimum differs from the frame minima: {len(sm['gate_min_mismatch'])}")
            return 0
        if a.cmd == "e2cause":
            from tools import valcap_e2cause as E
            res = E.run(acc, qa_dir, a.out, a.arm, identity_tol=itol)
            (d / "e2_causes.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
            (d / "e2_causes.md").write_text(E.markdown(res).replace("(validation set, T2 captures)", "(train set, T2 captures)"))
            if a.overlays:
                od = Path(a.overlays)
                od.mkdir(parents=True, exist_ok=True)
                for sid, v in res["scenes"].items():
                    pf = E.primary(v) if v["e2_failed"] else None
                    if pf:
                        E.overlay(Path(a.out) / a.arm / "scans" / sid, pf["frame"], pf["px_uv_depth_grid"], od / f"{sid}_f{pf['frame']:02d}.jpg")
            print(f"{res['n_scenes']} scenes fail {cc.E2_GATE}; scene causes {res['scene_cause_counts']}; frame causes {res['frame_cause_counts']}")
            return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
