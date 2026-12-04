"""VAL capture (docs/VAL_CAPTURE.md): the low-ring second capture (arm T2 of docs/LOW_RING.md) of every accepted PLATE scene of the NON-sealed nightgen2 VALIDATION set (manifest `set == "val"`).

A THIN WRAPPER over `eval.confirmcap` (which is part of the sealed CONFIRM kit and is not edited): every function of that module is reused unchanged; this file only
  * selects the scenes of the validation set (`accepted_plate_val`: `status == accepted`, `set == val`, `container.kind == plate`, id in the validation range, never a CONFIRM id) and installs that selection into
    `eval.confirmcap` for the duration of a command (`patched()`, restored afterwards: importing this module changes nothing),
  * validates a claimed row against the stock `gt.json` including the plate check (confirmcap only runs it for `set == confirm`),
  * writes the lists / summary / E2-only list under validation names (`val_plates_both.txt`, `valcap_summary.{json,md}`, `val_plates_e2only.{txt,json}`) and adds the strict (bit-identical) list as a by-product,
  * adds `e2cause` (tools.valcap_e2cause): WHAT the low camera came close to, from the scene's own geometry (possible here because the validation set is not sealed).
The identity tolerance of the sealed list (amendment B19 of docs/CONFIRM_PREREG.md: relative 1e-12, absolute 1e-12) is the default here; `--identity-tol-rel / --identity-tol-abs` still override it.  Every gate is the fixed gate of
eval.confirmcap (nothing is re-tuned).  Output root: $S/valcap (never $S/confirmcap).

  rows | claim | cmd | finish | qa | variants | retry-dead     as in eval.confirmcap (selection patched; `--manifest` should be the val-only snapshot $S/valcap/manifest_val.jsonl)
  lists     --manifest M --out OUT --qa-dir D --dest DIR [--var V] [--e2cause J]    val_plates_both.txt, val_plates_strict.txt (bit-identical subset), valcap_summary.{json,md}
  e2only    --manifest M --out OUT --qa-dir D [--gate-dir G] --dest DIR            val_plates_e2only.{txt,json} (`scene<TAB>frame,frame`, offending low frames 24-31)
  e2cause   --manifest M --out OUT --qa-dir D --dest DIR [--gate-dir G] [--overlays DIR]   e2_causes.json / .md: per scene whose T2 fails E2_near_plane, what the camera came close to (+ one overlay picture each)
"""
from __future__ import annotations

import argparse
import contextlib
import json
import sys
from pathlib import Path

from eval import confirmcap as cc

VAL_SET = "val"
VAL_SID_RANGE = (992000, 994000)          # s992200-s992257 (v1), s993200-s993257 (v2); the unused plan ids s9920xx / s9930xx stay inside the range, CONFIRM (s990000-s991999) and train (s994000+) outside
OUT_DEFAULT = f"{cc.S}/valcap"
ID_TOL_REL, ID_TOL_ABS = cc.IDENTITY_TOL_REL, cc.IDENTITY_TOL_ABS      # 1e-12 / 1e-12, the tolerance of the sealed list (B19)

VAL_LOW_CAMERA_NOTE = ("The QA output (synth.qa_gate E2: depth_clean_min_m, depth_noisy_min_m, cam_to_gt_min_m) does not say WHICH object the low camera came close to; for the validation set (not sealed) that is "
                       "derived separately from the scene spec, the labelled GT points and the camera path (`valcap e2cause`, e2_causes.json / docs/VAL_CAPTURE.md).")
VAL_PRIMARY_STATEMENT = ("The list val_plates_both.txt is CONDITIONAL ON A CLEAR LOW-RING PATH: a scene is in it only when its T2 capture passes every synth.qa_gate check, including E2_near_plane (no frame whose "
                         "nearest visible geometry is closer than 0.06 m to the camera), and its stock capture passes too.  Scenes with something close to the low camera path are under-represented in it.  The rule "
                         "concerns camera geometry only (the same fixed gate as the sealed CONFIRM list) and uses no outcome.")


def is_val_sid(sid: str) -> bool:
    return VAL_SID_RANGE[0] <= cc.sid_num(sid) < VAL_SID_RANGE[1]


def accepted_plate_val(rows: list[dict]) -> list[dict]:
    """Manifest rows of the accepted PLATE scenes of the validation set, one per scene (the accepted attempt: the highest attempt among the accepted rows), sorted by scene id.  A bowl never qualifies (plates only);
    a row of another set is ignored; a val row outside the validation id range, or any selected CONFIRM id, is a data error."""
    best: dict[str, dict] = {}
    for r in rows:
        if r.get("status") != "accepted" or r.get("set") != VAL_SET:
            continue
        if (r.get("container") or {}).get("kind") != "plate":
            continue
        sid = r["scene"]
        if r.get("dish") not in (None, "plate"):
            raise ValueError(f"manifest row of {sid}: dish {r.get('dish')!r} but container kind plate")
        if cc.is_confirm_sid(sid):
            raise ValueError(f"REFUSED: manifest row of {sid} is a CONFIRM scene id; the validation path never touches the sealed set")
        if not is_val_sid(sid):
            raise ValueError(f"manifest row of {sid} says set val but the id is outside the validation range {VAL_SID_RANGE}")
        if sid not in best or int(r.get("attempt", 0)) > int(best[sid].get("attempt", 0)):
            best[sid] = r
    return [best[s] for s in sorted(best)]


def check_row_vs_stock_val(row: dict) -> str | None:
    """confirmcap's pre-render check of a row against the stock scan's gt.json, plus the plate check for every set (confirmcap runs it only for set == confirm) and the refusal of CONFIRM ids."""
    if cc.is_confirm_sid(row["sid"]):
        return "REFUSED: a CONFIRM scene id"
    why = cc.check_row_vs_stock(row)
    if why:
        return why
    gt = cc.read_json(Path(row["stock_root"]) / "scans" / row["sid"] / "gt.json")
    if (gt.get("container") or {}).get("kind") != "plate":
        return f"not a plate scene ({(gt.get('container') or {}).get('kind')}): plates only"
    return None


@contextlib.contextmanager
def patched():
    """Install the validation selection into eval.confirmcap (every internal caller looks the function up in the module namespace) and the val notes; restore everything on exit."""
    saved = {k: getattr(cc, k) for k in ("accepted_plate_confirm", "LOW_CAMERA_NOTE", "PRIMARY_STATEMENT")}
    cc.accepted_plate_confirm = accepted_plate_val
    cc.LOW_CAMERA_NOTE, cc.PRIMARY_STATEMENT = VAL_LOW_CAMERA_NOTE, VAL_PRIMARY_STATEMENT
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(cc, k, v)


def val_summary_markdown(sm: dict) -> str:
    """confirmcap's markdown with the CONFIRM wording replaced."""
    t = cc.summary_markdown(sm)
    t = t.replace("# CONFIRM capture, arm", "# VAL capture (validation plate scenes, not sealed), arm").replace("eval.confirmcap lists", "eval.valcap lists")
    t = t.replace("accepted plate CONFIRM scenes in the manifest", "accepted plate val scenes in the manifest").replace("cross-check with the chain's accepted-plate list", "cross-check with the chain's val accepted-plate list")
    return t


def e2_gate_failed(q: dict) -> bool:
    """The T2 capture of this QA record fails synth.qa_gate E2_near_plane (alone or with other reasons)."""
    return cc.E2_GATE in cc.failed_gates(q)


def strict_list(summary: dict) -> list[str]:
    """Scenes of the (tolerant) list whose identity checks are also bit-for-bit identical (the sensitivity row S11 of the sealed set): `identity_exact is True`."""
    return sorted(s for s, v in summary["scenes"].items() if v.get("in_both_list") and v.get("identity_exact") is True)


def _tol(a):
    return cc.make_tol(a.identity_tol_rel, a.identity_tol_abs)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("rows", "claim", "cmd", "finish", "qa", "variants", "retry-dead"):
        sp.add_parser(name, add_help=False)
    for name in ("lists", "e2only", "e2cause"):
        p = sp.add_parser(name)
        p.add_argument("--manifest", required=True, help="the val-only snapshot $S/valcap/manifest_val.jsonl")
        p.add_argument("--out", default=OUT_DEFAULT)
        p.add_argument("--qa-dir", default=None)
        p.add_argument("--dest", required=True)
        p.add_argument("--arm", default=cc.ARM)
        p.add_argument("--gate-dir", default=None)
        p.add_argument("--identity-tol-rel", type=float, default=ID_TOL_REL)
        p.add_argument("--identity-tol-abs", type=float, default=ID_TOL_ABS)
        if name == "e2cause":
            p.add_argument("--overlays", default=None, help="directory for one RGB overlay (ring at the closest pixel) per E2-failing scene's deciding frame; validation scenes only")
        if name == "lists":
            p.add_argument("--var", default=None)
            p.add_argument("--ng2-list", default=None)
            p.add_argument("--pool-index", default=None)
            p.add_argument("--families", default=None)
            p.add_argument("--e2cause", default=None, help="e2_causes.json of `e2cause`: its counts are copied into the summary")
    a, rest = ap.parse_known_args(argv)

    if a.cmd in ("rows", "claim", "cmd", "finish", "qa", "variants", "retry-dead"):
        # defaults of the identity tolerance (B19) for qa: a caller that gives neither flag gets the sealed list's round-off tolerance, not bit for bit
        args = list(argv if argv is not None else sys.argv[1:])
        if a.cmd == "qa" and "--identity-tol-rel" not in args and "--identity-tol-abs" not in args:
            args += ["--identity-tol-rel", str(ID_TOL_REL), "--identity-tol-abs", str(ID_TOL_ABS)]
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
                got = cc.claim_next(rows, c.out, c.arms.split(), c.job, validate=check_row_vs_stock_val)
                if got is None:
                    return 1
                print(cc.format_row(got[0]) + "\t" + got[1])
                return 0
            return cc.main(args)

    itol = _tol(a)
    qa_dir = a.qa_dir or f"{a.out}/qa"
    with patched():
        mrows = cc.read_jsonl(a.manifest)
        acc = accepted_plate_val(mrows)
        d = Path(a.dest)
        d.mkdir(parents=True, exist_ok=True)
        if a.cmd == "lists":
            ng2 = [x.strip() for x in open(a.ng2_list) if x.strip()] if a.ng2_list and Path(a.ng2_list).exists() else None
            pidx = {r["id"]: r for r in cc.read_jsonl(a.pool_index)} if a.pool_index and Path(a.pool_index).exists() else None
            fam = cc.read_json(a.families) if a.families and Path(a.families).exists() else None
            both, summary = cc.build_lists(mrows, qa_dir, a.out, a.var, a.arm, ng2, pidx, fam, identity_tol=itol)
            summary["set"] = VAL_SET
            summary["strict_list_note"] = "val_plates_strict.txt = the scenes of val_plates_both.txt whose identity checks also pass bit for bit (identity_exact true); the rest differ at float64 round-off only (relative <= 1e-12)"
            if a.e2cause and Path(a.e2cause).exists():
                ec = cc.read_json(a.e2cause)
                summary["e2_causes"] = {k: ec.get(k) for k in ("n_scenes", "threshold_m", "scene_cause_counts", "frame_cause_counts", "primary_cause_by_scene")}
                summary["failure_breakdown"]["low_camera_object_identity_recorded"] = True
            (d / "val_plates_both.txt").write_text("".join(s + "\n" for s in both))
            (d / "val_plates_strict.txt").write_text("".join(s + "\n" for s in strict_list(summary)))
            (d / "valcap_summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
            (d / "valcap_summary.md").write_text(val_summary_markdown(summary))
            print(f"{len(both)} scenes with both captures passing (strict {len(strict_list(summary))}); failures {summary['n_failed']}, pending {summary['n_pending']}")
            return 0
        if a.cmd == "e2only":
            ids, sm = cc.e2only_scenes(acc, qa_dir, a.out, a.arm, a.gate_dir, identity_tol=itol)
            (d / "val_plates_e2only.txt").write_text(cc.e2only_txt(sm))
            (d / "val_plates_e2only.json").write_text(json.dumps(sm, indent=1, sort_keys=True) + "\n")
            print(f"{len(ids)} scenes fail only {cc.E2_GATE} (stock passes); without an offending frame: {len(sm['scenes_without_offending_frame'])} (low frame: {len(sm['scenes_without_offending_low_frame'])}), "
                  f"with an offending shared frame: {len(sm['scenes_with_offending_shared_frame'])}, gate minimum differs from the frame minima: {len(sm['gate_min_mismatch'])}")
            return 0
        if a.cmd == "e2cause":
            from tools import valcap_e2cause as E
            res = E.run(acc, qa_dir, a.out, a.arm, identity_tol=itol)
            (d / "e2_causes.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
            (d / "e2_causes.md").write_text(E.markdown(res))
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
