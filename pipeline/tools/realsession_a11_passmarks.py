"""realsession_a11_passmarks: the pass marks of point 14 (ii) of the A11 reading (docs/REAL_SESSION_PREREG.md), each by a program, on the fetched files of the end-to-end rehearsal (track MAIN/realsession A11).

    PYTHONPATH=pipeline:. python3 -m tools.realsession_a11_passmarks --run DIR [--a9 results/realsession/a9_rehearsal/support_items.csv] [--out DIR/passmarks]

DIR is the out folder of the run sheet's `table` step: plan/cells.json, fetch_a11/ (the chain's small result files), a11_rows.csv, a11_cells.csv, a11_meshes.csv, a11.json.  The marks, in the reading's words:

    P1  every stage ends without an error record for every cell: cell.json, run_s*.json, views_i*.json, sil/*.json and sam/*.json hold no key `error` or `*_error` with a value, none of them is missing, and COLLECT.json lists no error record
    P2  the identity gate passes in every cell (a11_cells.csv: identity_ok, one row per planned cell)
    P3  every scored item has the planned number of picked views (k_views, 12) and at least 3 usable meshes, else it is counted and explained (a11_meshes.csv, column why)
    P4  every arm has a value or a counted reason for every scored item (a11_rows.csv): the 15 arms of the base, and the 15 arms of the `s` variants for the cells whose plate has a measured height in the plan; the `s` columns of
        the other cells are empty and their plate is listed in a11.json under plates_without_line
    P5  E1 to E4 and E1s to E4s of the A11 rows equal A9's support_items.csv within 1e-3 relative (join: scan folder and pipeline item id; both empty counts as equal), and E1 and E2 (E1s and E2s) re-read from the run records of the
        A11 cells (volume_plane_ml and volume_ml of the run at shift 0, and of the run at the item's shift) equal the same A9 columns
    P6  the audit receipt of every result file (cell.json, sil/*.json, sam/*.json) lists no refused open

Writes passmarks.csv, e_vs_a9.csv, receipts.csv and PASSMARKS.md under --out (default DIR/passmarks); exit status 1 when a mark fails.  A mark that cannot be evaluated (a file missing) FAILS."""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

ARMS = ("e1", "e2", "e3", "e4", "e5", "e6", "h5", "h6", "f", "f_old", "s_ext", "s_fuse", "s_mid", "s_mid_old", "t1")
REL_TOL = 1e-3
MIN_MESHES = 3


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _read_csv(p: Path) -> list[dict]:
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def _error_records(o, where=""):
    """The keys named `error` or `*_error` that hold a value (None, "", False and 0 are 'no error')."""
    if isinstance(o, dict):
        for k, v in o.items():
            if (k == "error" or str(k).endswith("_error")) and v not in (None, "", False, 0):
                yield f"{where}/{k}"
            yield from _error_records(v, f"{where}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _error_records(v, f"{where}[{i}]")


def _cell_files(run: Path, plan: dict) -> list[Path]:
    out = []
    for c in plan["cells"]:
        stem = f"{c['scan']}__{c['arm']}"
        cd = run / "fetch_a11" / "cells" / stem
        out += [cd / "cell.json", *sorted(cd.glob("run_s*.json")), *sorted(cd.glob("views_i*.json")), run / "fetch_a11" / "sil" / f"{stem}.json", run / "fetch_a11" / "sam" / f"{stem}.json"]
    return out


def check_stages(run: Path, plan: dict) -> dict:
    files = _cell_files(run, plan)
    missing = [str(f.relative_to(run)) for f in files if not f.is_file()]
    errors, n = [], 0
    for f in files:
        if f.is_file():
            n += 1
            errors += [f"{f.relative_to(run)}{p}" for p in _error_records(json.loads(f.read_text()))]
    cp = run / "fetch_a11" / "COLLECT.json"
    collect = json.loads(cp.read_text()) if cp.is_file() else None
    bad_collect = collect is None or collect.get("error_records") != []
    ok = not missing and not errors and not bad_collect and n > 0
    return {"ok": ok, "checked": n, "detail": f"{n} result files read; missing {len(missing)}; error records {len(errors)}; COLLECT.json error_records {'unreadable' if collect is None else len(collect.get('error_records') or [])}"
            + (f"; {missing[:3]} {errors[:3]}" if (missing or errors) else "")}


def check_gate(run: Path, plan: dict) -> dict:
    rows = _read_csv(run / "a11_cells.csv")
    want = {(c["scan"], c["arm"]) for c in plan["cells"]}
    have = {(r["scan_folder"], r["arm"]) for r in rows}
    bad = [f"{r['scan_folder']}/{r['arm']}" for r in rows if r["identity_ok"] != "True"]
    ok = want == have and not bad and len(rows) == len(want)
    worst = max([_num(r["max_rel_diff"]) or 0.0 for r in rows] or [0.0])
    return {"ok": ok, "checked": len(rows), "detail": f"{len(rows)} of {len(want)} planned cells have a gate row; failing {bad}; largest relative difference of the gate {worst:.3g}"}


def check_meshes(run: Path, plan: dict) -> dict:
    rows = _read_csv(run / "a11_meshes.csv")
    k = int(plan["k_views"])
    n_items = sum(len(c["items"]) for c in plan["cells"])
    bad, counted = [], 0
    for r in rows:
        picked, meshes = _num(r["n_picked"]), _num(r["n_meshes"])
        if picked != k or meshes is None or meshes < MIN_MESHES:
            if r.get("why"):
                counted += 1
            else:
                bad.append(f"{r['scan_folder']}/{r['pred_item_id']}: picked {r['n_picked']}, meshes {r['n_meshes']}")
    ok = len(rows) == n_items and not bad
    return {"ok": ok, "checked": len(rows), "detail": f"{len(rows)} of {n_items} planned items; picked views {sorted({r['n_picked'] for r in rows})} (planned {k}); usable meshes {sorted({r['n_meshes'] for r in rows})} (at least {MIN_MESHES}); "
            f"counted with a reason {counted}; unexplained {bad}"}


def check_arms(run: Path, plan: dict) -> dict:
    rows = [r for r in _read_csv(run / "a11_rows.csv")]
    a11 = json.loads((run / "a11.json").read_text()) if (run / "a11.json").is_file() else {}
    no_line = set(a11.get("plates_without_line") or [])
    measured = {(c["scan"], c["arm"]): c.get("measured_mm") is not None for c in plan["cells"]}
    plate_of = {(c["scan"], c["arm"]): c["plate_id"] for c in plan["cells"]}
    cell_of = {c["scan"]: (c["scan"], c["arm"]) for c in plan["cells"]}
    n_val, n_reason, bad = 0, 0, []
    for r in rows:
        why = r.get("a11_why") or ""
        cell = cell_of.get(r["scan_folder"])
        for a in ARMS:
            v = _num(r.get(f"{a}_ml"))
            if v is not None:
                n_val += 1
            elif why:
                n_reason += 1
            else:
                bad.append(f"{r['scan_folder']}/{r['pred_item_id']} {a}: no value and no reason")
            vs = _num(r.get(f"{a}_s_ml"))
            if cell is not None and measured[cell]:
                if vs is not None:
                    n_val += 1
                elif why:
                    n_reason += 1
                else:
                    bad.append(f"{r['scan_folder']}/{r['pred_item_id']} {a}_s: no value and no reason")
            elif vs is not None or (cell is not None and plate_of[cell] not in no_line):
                bad.append(f"{r['scan_folder']}/{r['pred_item_id']} {a}_s: a value on a plate without a measured height, or the plate is not listed as without a line")
    ok = bool(rows) and not bad and len(rows) == sum(len(c["items"]) for c in plan["cells"])
    return {"ok": ok, "checked": len(rows), "detail": f"{len(rows)} scored rows; {n_val} arm values, {n_reason} gaps with a counted reason; plates without a line {sorted(no_line)}; failures {bad[:4]}"}


def _run_records(run: Path, plan: dict) -> dict:
    """{(scan, item id): {'e1': .., 'e2': .., 'e1s': .., 'e2s': ..}} from the run records of the A11 cells."""
    out = {}
    for c in plan["cells"]:
        cd = run / "fetch_a11" / "cells" / f"{c['scan']}__{c['arm']}"
        cell = json.loads((cd / "cell.json").read_text())
        r0 = json.loads((cd / "run_s+0.000.json").read_text())
        by0 = {int(i["id"]): i for i in r0["items"]}
        for it in c["items"]:
            pid = int(it["pred_item_id"])
            rec = {"e1": by0[pid]["volume_plane_ml"], "e2": by0[pid]["volume_ml"], "e1s": None, "e2s": None}
            s = (cell.get("shifts") or {}).get(str(pid))
            if s not in (None, 0.0):
                rs = json.loads((cd / f"run_s{s:+.3f}.json").read_text())
                its = next(i for i in rs["items"] if int(i["id"]) == pid)
                rec["e1s"], rec["e2s"] = its["volume_plane_ml"], its["volume_ml"]
            out[(c["scan"], str(pid))] = rec
    return out


def check_e_vs_a9(run: Path, plan: dict, a9_csv: Path, out_rows: list) -> dict:
    a11 = {(r["scan_folder"], str(r["pred_item_id"])): r for r in _read_csv(run / "a11_rows.csv")}
    a9 = {(r["scan_folder"], str(r["pred_item_id"])): r for r in _read_csv(a9_csv) if r.get("status_a9") == "ok"}
    recs = _run_records(run, plan)
    n, bad, worst = 0, [], 0.0

    def cmp(key, name, v11, v9, source):
        nonlocal n, worst
        n += 1
        if v11 is None and v9 is None:
            out_rows.append({"scan_folder": key[0], "pred_item_id": key[1], "quantity": name, "source": source, "a11": "", "a9": "", "rel_diff": "", "within_1e-3": True})
            return
        if v11 is None or v9 is None:
            bad.append(f"{key} {name} {source}: one side empty")
            out_rows.append({"scan_folder": key[0], "pred_item_id": key[1], "quantity": name, "source": source, "a11": v11, "a9": v9, "rel_diff": "", "within_1e-3": False})
            return
        rel = abs(v11 - v9) / max(abs(v9), 1e-12)
        worst = max(worst, rel)
        if rel > REL_TOL:
            bad.append(f"{key} {name} {source}: {v11} vs {v9}")
        out_rows.append({"scan_folder": key[0], "pred_item_id": key[1], "quantity": name, "source": source, "a11": v11, "a9": v9, "rel_diff": rel, "within_1e-3": rel <= REL_TOL})

    keys = sorted(a11)
    if sorted(a9) != keys:
        bad.append(f"the items differ: A11 {keys}, A9 {sorted(a9)}")
    for key in keys:
        if key not in a9:
            continue
        for k in (1, 2, 3, 4):
            cmp(key, f"E{k}", _num(a11[key].get(f"e{k}_ml")), _num(a9[key].get(f"e{k}_ml")), "a11_rows.csv")
            cmp(key, f"E{k}s", _num(a11[key].get(f"e{k}_s_ml")), _num(a9[key].get(f"e{k}s_ml")), "a11_rows.csv")
        rec = recs[key]
        for k in (1, 2):
            cmp(key, f"E{k}", rec[f"e{k}"], _num(a9[key].get(f"e{k}_ml")), "run records")
            cmp(key, f"E{k}s", rec[f"e{k}s"], _num(a9[key].get(f"e{k}s_ml")), "run records")
    return {"ok": n > 0 and not bad, "checked": n, "detail": f"{n} comparisons over {len(keys)} items (A11 rows and A11 run records against A9's support_items.csv); largest relative difference {worst:.3g} (tolerance {REL_TOL:g}); failures {bad[:4]}"}


def _kind(d: str) -> str:
    for k, name in (("/envs/", "environment (library files)"), (".masks", "saved masks of the chain"), ("/depth", "scan depth maps"), ("/scans/", "scan folder"), ("/cells/", "cell outputs"),
                    ("/views", "views"), ("sam3d_out", "SAM 3D meshes"), ("mesh_cache", "mesh cache"), ("/sil", "sil outputs"), ("/code_", "deployed code")):
        if k in d:
            return name
    return "other"


def check_receipts(run: Path, plan: dict, out_rows: list) -> dict:
    files = [f for f in _cell_files(run, plan) if f.name == "cell.json" or f.parent.name in ("sil", "sam")]
    n, refused, kinds = 0, [], {}
    for f in files:
        if not f.is_file():
            refused.append(f"{f.relative_to(run)}: missing")
            continue
        rec = json.loads(f.read_text()).get("audit")
        if rec is None:
            refused.append(f"{f.relative_to(run)}: no receipt")
            continue
        n += 1
        if rec.get("refused"):
            refused.append(f"{f.relative_to(run)}: {rec['refused'][:2]}")
        for d, cnt in (rec.get("files_opened_by_directory") or {}).items():
            k = _kind(d)
            kinds[k] = kinds.get(k, 0) + int(cnt)
            out_rows.append({"result_file": str(f.relative_to(run)), "directory": d, "kind": k, "files_opened": cnt, "refused_in_file": len(rec.get("refused") or [])})
    ok = n == len(files) and not refused and n > 0
    return {"ok": ok, "checked": n, "detail": f"{n} receipts; refused opens {len(refused)}; data files opened by kind {dict(sorted(kinds.items()))}" + (f"; {refused[:3]}" if refused else "")}


def write_all(run: Path, a9_csv: Path, out: Path) -> list[dict]:
    plan = json.loads((run / "plan" / "cells.json").read_text())
    out.mkdir(parents=True, exist_ok=True)
    e_rows, r_rows, marks = [], [], []
    for mid, text, fn in (("P1", "every stage ends without an error record for every cell", lambda: check_stages(run, plan)),
                          ("P2", "the identity gate passes in every cell", lambda: check_gate(run, plan)),
                          ("P3", "every scored item has the planned picked views and at least 3 usable meshes (else counted and explained)", lambda: check_meshes(run, plan)),
                          ("P4", "every arm has a value or a counted reason for every scored item", lambda: check_arms(run, plan)),
                          ("P5", "E1 to E4 and E1s to E4s equal A9's support_items.csv within 1e-3 relative", lambda: check_e_vs_a9(run, plan, a9_csv, e_rows)),
                          ("P6", "the audit receipts show no refused open (no sheet read by a task)", lambda: check_receipts(run, plan, r_rows))):
        try:
            res = fn()
        except Exception as e:                                                       # a mark that cannot be evaluated fails
            res = {"ok": False, "checked": 0, "detail": f"cannot be evaluated: {type(e).__name__}: {e}"}
        marks.append({"mark": mid, "text": text, "result": "PASS" if res["ok"] else "FAIL", "checked": res["checked"], "detail": res["detail"]})
    for name, rows in (("passmarks.csv", marks), ("e_vs_a9.csv", e_rows), ("receipts.csv", r_rows)):
        if rows:
            with open(out / name, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
    lines = ["# Pass marks of point 14 (ii) of the A11 reading, by program (`tools.realsession_a11_passmarks`)", "", f"Run folder: `{run.name}`; A9 file: `{a9_csv.name}`.  Tolerance of P5: {REL_TOL:g} relative.", "",
             "| mark | what | result | checked | detail |", "|---|---|---|---|---|"]
    lines += [f"| {m['mark']} | {m['text']} | **{m['result']}** | {m['checked']} | {m['detail']} |" for m in marks]
    lines += ["", f"**{'ALL MARKS PASS' if all(m['result'] == 'PASS' for m in marks) else 'A MARK FAILS'}**", ""]
    (out / "PASSMARKS.md").write_text("\n".join(lines))
    return marks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--a9", type=Path, default=Path(__file__).resolve().parents[2] / "results/realsession/a9_rehearsal/support_items.csv")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    marks = write_all(a.run, a.a9, a.out or a.run / "passmarks")
    for m in marks:
        print(f"{m['mark']} {m['result']}: {m['detail'][:300]}")
    return 0 if all(m["result"] == "PASS" for m in marks) else 1


if __name__ == "__main__":
    sys.exit(main())
