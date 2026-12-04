"""MAIN/realmask: factor table from the cell files written by eval.rmask_run (numpy / json only, runs anywhere).

    python -m eval.rmask_table --cells DIR_WITH_cells --out results/realmask [--only A,B,...]

Reads  DIR/<cell>__<scan>.json ; writes OUT/factor_table.md, OUT/factor_table.csv, OUT/cells_summary.json.
Item matching: a live item is matched to the stored item (kiwi / sweet potato) with the larger mean per-frame IoU of its masks (rmask_run.match_items);
if several live items match one stored item the largest is "the item" and the rest are counted as fragments / extras.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

SCANS = ("20261017_212836_scan", "20261017_213105_scan")
SHORT = {"20261017_212836_scan": "plate", "20261017_213105_scan": "towel"}
TRUTH = {"kiwi": 90.5, "sweet potato": 252.0}
ITEMS = ("kiwi", "sweet potato")


def load(d: Path) -> dict:
    out: dict = {}
    for f in sorted(d.glob("*__*.json")):
        name, scan = f.stem.split("__")
        out[(name, scan)] = json.loads(f.read_text())
    return out


def item_table(rec: dict, vp: str) -> dict:
    """{stored name: {"vol", "n_frag", "extra_ml", "id"}} for one volume path of one cell record."""
    v = rec.get(f"vp_{vp}")
    if not v or "items" not in v:
        return {}
    match = {int(k): s for k, s in (rec.get("item_match") or {}).items()}
    out: dict = {}
    extra_ml, n_extra = 0.0, 0
    for it in v["items"]:
        vol = it.get("volume_ml")
        sn = match.get(int(it["id"])) if it.get("id") is not None else None
        if sn is None or vol is None:
            n_extra += 1
            extra_ml += vol or 0.0
            continue
        cur = out.get(sn)
        if cur is None or vol > cur["vol"]:
            if cur is not None:
                cur["extra"] = cur.get("extra", 0.0) + 0.0
            out[sn] = {"vol": vol, "id": it["id"], "n_frag": (cur["n_frag"] + 1) if cur else 1, "frag_ml": (cur["frag_ml"] + cur["vol"]) if cur else 0.0}
        else:
            cur["n_frag"] += 1
            cur["frag_ml"] += vol
    out["_extras"] = {"n": n_extra, "ml": extra_ml}
    return out


def gate(rec: dict, vp: str) -> str:
    v = rec.get(f"vp_{vp}") or {}
    c = v.get("carve") or {}
    r = v.get("refine") or {}
    est = "carve" if c.get("used") else ("plane" if c.get("used") is False else "?")
    sg = c.get("sigma_mm")
    return f"{est} {sg:.1f}mm" if sg is not None else est


def metrics(rec: dict, sn: str) -> dict | None:
    mm = rec.get("mask_metrics") or {}
    match = {int(k): s for k, s in (rec.get("item_match") or {}).items()}
    best = None
    for k, v in mm.items():
        if v["stored_item"] == sn and match.get(v["live_item"]) == sn:
            if best is None or v["mean_iou"] > best["mean_iou"]:
                best = v
    return best


def build(cells: dict, only: list[str] | None = None) -> tuple[list[dict], list[str]]:
    names = sorted({n for n, _ in cells}, key=lambda n: (0 if n == "STORED" else 1 if n.startswith("O_live") else 2 if n.startswith("N_") else 3, n))
    if only:
        names = [n for n in names if n in only]
    rows = []
    for n in names:
        for vp in ("live", "stored", "sl_off", "rf_off", "norefine"):
            if not any(f"vp_{vp}" in (cells.get((n, sc)) or {}) for sc in SCANS):
                continue
            row = {"cell": n, "vp": vp}
            vols: dict = {}
            for sc in SCANS:
                rec = cells.get((n, sc))
                s = SHORT[sc]
                if rec is None or not rec.get("ok"):
                    row[f"{s}_err"] = (rec or {}).get("error", "missing")[:60]
                    continue
                t = item_table(rec, vp)
                for it in ITEMS:
                    x = t.get(it)
                    row[f"{s}_{it}_ml"] = x["vol"] if x else None
                    row[f"{s}_{it}_err"] = (100 * (x["vol"] / TRUTH[it] - 1)) if x else None
                    row[f"{s}_{it}_frag"] = (x["n_frag"] - 1) if x else None
                    vols[(s, it)] = x["vol"] if x else None
                    m = metrics(rec, it)
                    row[f"{s}_{it}_area"] = m["mean_area_ratio"] if m else None
                    row[f"{s}_{it}_iou"] = m["mean_iou"] if m else None
                    row[f"{s}_{it}_frames"] = m["frames_live"] if m else None
                row[f"{s}_extras"] = (t.get("_extras") or {}).get("n")
                row[f"{s}_gate"] = gate(rec, vp)
                row[f"{s}_refine"] = ((rec.get(f"vp_{vp}") or {}).get("refine") or {}).get("mode")
            for it in ITEMS:
                a, b = vols.get(("plate", it)), vols.get(("towel", it))
                row[f"ratio_{it}"] = (a / b) if a and b else None
            rows.append(row)
    return rows, names


def f1(x, nd=1):
    return "-" if x is None else f"{x:.{nd}f}"


def md(rows: list[dict]) -> str:
    """Two tables: V (volumes, errors, between-scan ratios, estimator gate, refinement decision per volume path) and M (mask metrics of the cell's masks against the stored masks)."""
    h = ("| cell | volume path | plate kiwi mL (err %) | plate SP mL (err %) | towel kiwi mL (err %) | towel SP mL (err %) | ratio plate/towel: kiwi | ratio: SP | "
         "gate plate | gate towel | pose refinement plate / towel |")
    lines = ["### V. Volumes (mL, error vs handbook-density truth 90.5 / 252 mL), between-scan ratios, estimator gate, pose-refinement decision", "", h, "|" + "---|" * (h.count("|") - 1)]
    for r in rows:
        def cell(s, it):
            return f"{f1(r.get(f'{s}_{it}_ml'))} ({f1(r.get(f'{s}_{it}_err'), 1)}{'; +%d frag' % r[f'{s}_{it}_frag'] if r.get(f'{s}_{it}_frag') else ''})"
        lines.append("| " + " | ".join([
            r["cell"], r["vp"], cell("plate", "kiwi"), cell("plate", "sweet potato"), cell("towel", "kiwi"), cell("towel", "sweet potato"),
            f1(r.get("ratio_kiwi"), 3), f1(r.get("ratio_sweet potato"), 3), str(r.get("plate_gate", "-")), str(r.get("towel_gate", "-")),
            f"{r.get('plate_refine', '-')} / {r.get('towel_refine', '-')}"]) + " |")
    h2 = "| cell | area x stored (mean per frame), kiwi / SP, plate | same, towel | IoU kiwi / SP plate | IoU kiwi / SP towel | frames with a mask kiwi / SP plate | same, towel | extra items plate / towel |"
    lines += ["", "### M. Masks of each cell against the stored masks (per-frame, all used frames)", "", h2, "|" + "---|" * (h2.count("|") - 1)]
    seen = set()
    for r in rows:
        if r["cell"] in seen:
            continue
        seen.add(r["cell"])
        lines.append("| " + " | ".join([
            r["cell"], f"{f1(r.get('plate_kiwi_area'), 3)} / {f1(r.get('plate_sweet potato_area'), 3)}", f"{f1(r.get('towel_kiwi_area'), 3)} / {f1(r.get('towel_sweet potato_area'), 3)}",
            f"{f1(r.get('plate_kiwi_iou'), 3)} / {f1(r.get('plate_sweet potato_iou'), 3)}", f"{f1(r.get('towel_kiwi_iou'), 3)} / {f1(r.get('towel_sweet potato_iou'), 3)}",
            f"{r.get('plate_kiwi_frames', '-')} / {r.get('plate_sweet potato_frames', '-')}", f"{r.get('towel_kiwi_frames', '-')} / {r.get('towel_sweet potato_frames', '-')}",
            f"{r.get('plate_extras', '-')} / {r.get('towel_extras', '-')}"]) + " |")
    return "\n".join(lines) + "\n"


COMPACT = [   # (block, label, cell)
    ("2 x 2", "stored masks (REAL_CHECK, g1)", "STORED"),
    ("2 x 2", "live masks of the frozen run (BASE)", "O_live"),
    ("from the stored configuration, one factor at a time", "stored configuration re-run on today's SAM 3 (generic food, fruit + sweet potato, merge name)", "N_Ff_name"),
    ("from the stored configuration, one factor at a time", "generic phrase food -> single food item", "N_Sf_name"),
    ("from the stored configuration, one factor at a time", "name prompts fruit -> kiwi", "N_Fk_name"),
    ("from the stored configuration, one factor at a time", "name prompts -> none (generic only)", "N_F0_name"),
    ("from the stored configuration, one factor at a time", "merge name -> none", "N_Ff_none"),
    ("from the live configuration, one factor at a time", "live configuration (single food item, 8B names kiwi + sweet potato, merge none)", "O_live"),
    ("from the live configuration, one factor at a time", "merge none -> name", "O_live_mname"),
    ("from the live configuration, one factor at a time", "generic phrase single food item -> food", "N_Fk_none"),
    ("from the live configuration, one factor at a time", "name prompts kiwi -> fruit", "N_Sf_none"),
    ("from the live configuration, one factor at a time", "name prompts -> none", "O_gen_only"),
    ("from the live configuration, one factor at a time", "P8a top-1 filter on the name detections", "O_p8"),
    ("from the live configuration, one factor at a time", "A5 names (mango + sweet potato) with P8a = FROZEN-1", "O_a5"),
    ("from the live configuration, one factor at a time", "generic / name floor 0.2 / 0.2", "O_food02"),
    ("from the live configuration, one factor at a time", "generic floor 0.4", "O_food04"),
    ("from the live configuration, one factor at a time", "generic / name floor 0.5 / 0.5", "O_food05"),
    ("from the live configuration, one factor at a time", "every 2nd frame given to SAM 3 and the pipeline (146 / 104 frames)", "O_stride2"),
    ("from the live configuration, one factor at a time", "every 4th frame (73 / 52 frames)", "O_stride4"),
    ("sensitivity (not a difference between the two configurations)", "generic masks eroded 1 px (1008 grid)", "O_erode1"),
    ("sensitivity (not a difference between the two configurations)", "generic masks dilated 1 px (1008 grid)", "O_dilate1"),
]


def compact(cells: dict) -> str:
    rows, _ = build(cells)
    by = {(r["cell"], r["vp"]): r for r in rows}

    def cellv(r, s):
        return f"{f1(r.get(f'{s}_kiwi_ml'))} / {f1(r.get(f'{s}_sweet potato_ml'))} ({f1(r.get(f'{s}_kiwi_err'), 1)} / {f1(r.get(f'{s}_sweet potato_err'), 1)} %)"
    h = ("| change | cell | STORED PATH plate: kiwi / SP mL (err) | towel | ratio plate/towel kiwi, SP | LIVE PATH plate | towel | ratio | masks vs stored: area x, kiwi / SP (plate; towel) | IoU kiwi / SP (plate; towel) | gate plate; towel (live path) |")
    out = [h, "|" + "---|" * (h.count("|") - 1)]
    block = None
    for b, label, c in COMPACT:
        st, lv = by.get((c, "stored")), by.get((c, "live"))
        if st is None or lv is None:
            continue
        if b != block:
            out.append(f"| **{b}** |" + " |" * (h.count("|") - 2))
            block = b
        out.append("| " + " | ".join([
            label, c, cellv(st, "plate"), cellv(st, "towel"), f"{f1(st.get('ratio_kiwi'), 3)}, {f1(st.get('ratio_sweet potato'), 3)}",
            cellv(lv, "plate"), cellv(lv, "towel"), f"{f1(lv.get('ratio_kiwi'), 3)}, {f1(lv.get('ratio_sweet potato'), 3)}",
            f"{f1(st.get('plate_kiwi_area'), 3)} / {f1(st.get('plate_sweet potato_area'), 3)}; {f1(st.get('towel_kiwi_area'), 3)} / {f1(st.get('towel_sweet potato_area'), 3)}",
            f"{f1(st.get('plate_kiwi_iou'), 3)} / {f1(st.get('plate_sweet potato_iou'), 3)}; {f1(st.get('towel_kiwi_iou'), 3)} / {f1(st.get('towel_sweet potato_iou'), 3)}",
            f"{lv.get('plate_gate')}; {lv.get('towel_gate')}"]) + " |")
    return "\n".join(out) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--only", default=None)
    ap.add_argument("--exclude", default="", help="cells left out of the tables")
    a = ap.parse_args(argv)
    cells = {k: v for k, v in load(a.cells).items() if k[0] not in set(a.exclude.split(","))}
    rows, names = build(cells, a.only.split(",") if a.only else None)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "factor_table.md").write_text(md(rows))
    (a.out / "factor_table_compact.md").write_text(compact(cells))
    keys = sorted({k for r in rows for k in r})
    with open(a.out / "factor_table.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["cell", "vp"] + [k for k in keys if k not in ("cell", "vp")])
        w.writeheader()
        w.writerows(rows)
    (a.out / "cells_summary.json").write_text(json.dumps(rows, indent=1))
    print(md(rows))


if __name__ == "__main__":
    main()
