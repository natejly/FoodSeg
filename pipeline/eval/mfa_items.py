"""MF3D arms, the per-item table for PAR/kcal (track MAIN/mf3d-arms; DEVELOPMENT assets, NOT a test result): one row per scene x arm x item with what the frozen chain did, and NO truth mass and NO truth kcal.

    python -m eval.mfa_items build   --kcal D/kcal_inputs.csv --rows D --split results/voldial/easy_split_v2.tsv [--runs D/runs_json.tar.gz] --out D/dev_items_for_par.csv
    python -m eval.mfa_items check   --table D/dev_items_for_par.csv [--split results/voldial/easy_split_v2.tsv]
    python -m eval.mfa_items columns --out results/mf3d/arms/dev_items_for_par_columns.md
    python -m eval.mfa_items names   --rows D/rows_items.csv --out D/name_pairs.tsv          the unique (true name, chain name) pairs for `namer2_judge.py missing --names` (names only)

THE RULE (planner, 2026-12-05): `dev_items_for_par.csv` carries the TRUE NAME and the TRUE VOLUME and the chain's own outputs (the name it gave, the volume it reported and the volumes behind it, the gate path, the density and
mass rule, its mass and its kcal), and NOTHING derived from the sheet weight or the kcal truth: no truth mass, no truth kcal, no truth density, no mass or kcal error, no population flag that depends on them (kcal_ok, kcal_pop,
mass_suspect).  PAR blanks the sheet weights of the held-out objects before its freeze and joins the truth itself (results/mf3d/easy_objects.tsv, key `object`).  The builder reads `kcal_inputs.csv`, which DOES carry those truth
columns, through an ALLOW-LIST of columns, and `check_columns` fails the build when any column name of the output looks like a truth mass / kcal / weight / density, a mass or kcal error or a population flag; `check` re-runs
that test on a written file, and also requires: only DEV scenes of the split (no scene of a TEST category), unique keys, nothing but the allow-list.
Inputs after `bash scripts/bouchet/mfa_fetch.sh`: kcal_inputs.csv (collector, eval.valdev_kcal collect), rows_scenes.csv (the scorer: `carve_used`, `status`, `failure_reason`), runs_json.tar.gz (the run JSONs: `support.carve`
= the gate record of the shipped volume stage).
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import tarfile
from pathlib import Path

ARM_ORDER = ["BASE", "CAP", "SEG", "FROZEN1", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2"]
ROLE_ORDER = {"scored": 0, "fragment": 1, "extra": 2}
EASY_ID = re.compile(r"^s998\d{3}$")

# (column, source, meaning); source `kcal_inputs.csv` = the column of that name; the others are described in the text
COLUMNS: list[tuple[str, str, str]] = [
    ("scene", "kcal_inputs.csv", "scene id (s998xxx), one food alone on a plate"),
    ("category", "split file", "food category of the scene (results/voldial/easy_split_v2.tsv, DEV rows only)"),
    ("object", "split file", "the mesh / asset id of the scene's one object: the join key to results/mf3d/easy_objects.tsv (PAR joins the truth itself)"),
    ("arm", "kcal_inputs.csv", "BASE (T0, shipped) CAP (T2, shipped) SEG (T0, P8a + A1 + A5) FROZEN1 (T2, P8a + A1 + A5) NAM8 (T2, P8a + A1 with the 8B names) GTM_T0 / GTM_T2 (GT masks and names) ORN_T0 / ORN_T2 (oracle names)"),
    ("cap", "kcal_inputs.csv", "capture the arm reads: T0 (24 frames, stock orbit) or T2 (32 frames, 8 extra low frames)"),
    ("role", "kcal_inputs.csv", "scored = the chain's item matched to the scene's ground-truth item (or no item: found 0); fragment = a further chain item absorbed into it; extra = a chain item matched to nothing"),
    ("gid", "kcal_inputs.csv", "ground-truth item id (1); blank for an extra"),
    ("pred_item", "kcal_inputs.csv", "the chain's item id; blank when the ground-truth item was missed"),
    ("found", "kcal_inputs.csv", "1 when a chain item was matched to the ground-truth item (the scorer's matching: geometry, never the name)"),
    ("n_fragments", "kcal_inputs.csv", "number of further chain items absorbed into this row"),
    ("true_name", "kcal_inputs.csv", "the true name (gt.json item name = the food category); blank for a fragment / extra"),
    ("true_volume_ml", "kcal_inputs.csv", "TRUE VOLUME in mL (closed-mesh volume at serving scale 1.0); blank for a fragment / extra"),
    ("pred_name", "kcal_inputs.csv", "THE NAME THE CHAIN GAVE THE ITEM (final name: A1 assignment for the frozen-chain arms, the shipped 8B namer for BASE / CAP)"),
    ("pred_name_source", "kcal_inputs.csv", "where the final name came from (A1 / shipped / oracle ...)"),
    ("pred_name_shipped", "kcal_inputs.csv", "the name the shipped stage gave before A1 renamed the item (frozen-chain arms)"),
    ("a1_score", "kcal_inputs.csv", "A1's weight of the name it assigned to this item (frozen-chain arms)"),
    ("exact", "kcal_inputs.csv", "1 when the chain's name equals the true name after normalisation (names only)"),
    ("price", "kcal_inputs.csv", "1 when the names are equal, or match the same nutrition-table row, or kcal per g AND density of the two names agree within 15 % (a function of the two NAMES and the tables, not of any weight)"),
    ("pred_kind", "kcal_inputs.csv", "the mass rule's food kind of the chain's name (single, bulk, leaf, ...)"),
    ("kind_source", "kcal_inputs.csv", "how the kind was derived"),
    ("pred_volume_ml", "kcal_inputs.csv", "THE REPORTED (and scored) VOLUME in mL: `volume_pipeline_ml` = `volume_ml` of the run JSON item (carve path: the carved volume; plane-closing path: the underside-corrected envelope)"),
    ("volume_envelope_ml", "kcal_inputs.csv", "THE RAW ENVELOPE in mL: the plane-closing integral of the visible top surface (always present, both paths)"),
    ("mass_volume_ml", "kcal_inputs.csv", "THE VOLUME THE MASS RULE TOOK in mL: carve path = the carved volume (times 1.28 for kind single); plane-closing path = the RAW ENVELOPE, not the reported volume"),
    ("footprint_cm2", "kcal_inputs.csv", "plan-view footprint of the item in cm2 (mass rule input for thin layers)"),
    ("height_mm", "kcal_inputs.csv", "item height above the support in mm"),
    ("gate_used", "run JSON / rows_scenes.csv", "THE GATE PATH of the item: carve | plane_closing | plane_closing_item_not_carved (gate on, but no carved volume for this item) | unknown (no record)"),
    ("gate_carve_used", "run JSON support.carve.used (else rows_scenes.csv carve_used)", "the shipped volume stage's gate decision for the scene (True = carving, False = plane closing)"),
    ("gate_why", "run JSON support.carve.why", "the gate's reason (views, azimuth gap, noise estimate)"),
    ("gate_sigma_mm", "run JSON support.carve.sigma_mm", "the depth-noise estimate the gate used, in mm"),
    ("gate_margin_mm", "run JSON support.carve.margin_mm", "the carving margin the gate computed, in mm"),
    ("mass_vol_is_envelope", "derived", "1 when mass_volume_ml equals volume_envelope_ml (the mass rule read the raw envelope)"),
    ("mass_vol_over_reported", "derived", "mass_volume_ml / pred_volume_ml"),
    ("reported_over_envelope", "derived", "pred_volume_ml / volume_envelope_ml"),
    ("density_g_per_ml", "kcal_inputs.csv", "the density the mass rule used, g/mL (the chain's own value)"),
    ("density_kind", "kcal_inputs.csv", "bulk or material density; derived by re-running the shipped estimate_mass on the saved item (`derive_ok` 1 = it reproduced the saved mass)"),
    ("density_source", "kcal_inputs.csv", "the density table row / match level (first 60 characters)"),
    ("density_conf", "kcal_inputs.csv", "the density confidence class"),
    ("mass_rule", "kcal_inputs.csv", "the mass rule that applied (envelope / solid / thin layer ...)"),
    ("mass_confidence", "kcal_inputs.csv", "the pipeline's mass confidence"),
    ("derive_ok", "kcal_inputs.csv", "1 when the re-derived mass rule reproduces the saved mass and density exactly"),
    ("solid_ml_in_mass_rule", "derived", "pred_mass_g / density_g_per_ml: the volume the density was actually multiplied with (for kind single on the plane-closing path: the raw envelope divided by the envelope ratio 1.28)"),
    ("solid_over_reported", "derived", "solid_ml_in_mass_rule / pred_volume_ml"),
    ("pred_mass_g", "kcal_inputs.csv", "THE CHAIN'S MASS in g"),
    ("pred_kcal", "kcal_inputs.csv", "THE CHAIN'S KCAL"),
    ("kcal_per_g_used", "kcal_inputs.csv", "pred_kcal / pred_mass_g: the kcal per gram the chain priced the item with"),
    ("nutrition_provenance", "kcal_inputs.csv", "table / generic / llm_ingredients (the shipped LLM fallback)"),
    ("nutrition_source", "kcal_inputs.csv", "the nutrition table row or fallback that priced the item"),
    ("nutrition_table_row", "kcal_inputs.csv", "the table row the chain's name matched"),
    ("kcal_per_100g_table", "kcal_inputs.csv", "that row's kcal per 100 g"),
    ("vol_ape", "kcal_inputs.csv", "100 |pred_volume_ml / true_volume_ml - 1| (a missed item: 100)"),
    ("vol_signed", "kcal_inputs.csv", "100 (pred_volume_ml / true_volume_ml - 1)"),
    ("scene_status", "rows_scenes.csv", "status of the (arm, scene) cell: ok / infra_rerun_ok / pipeline_failure"),
    ("failure_reason", "rows_scenes.csv", "why the cell is a crash row, if it is"),
]
OUT_COLS = [c for c, _, _ in COLUMNS]
FROM_KCAL = [c for c, src, _ in COLUMNS if src == "kcal_inputs.csv"]

# the columns of kcal_inputs.csv / rows_*.csv that carry the sheet weight or the kcal truth (or something derived from it): NEVER copied
TRUTH_COLUMNS_IN_INPUTS = ["true_mass_g", "true_kcal", "true_density_g_ml", "true_kcal_per_g", "mass_ape", "mass_signed", "kcal_ape", "kcal_signed", "kcal_ok", "kcal_pop", "any_mass_suspect", "mass_suspect",
                           "k_ape", "tot_k_ape", "tot_k_sgn", "missed_true_kcal"]
_QUANTITY = {"mass", "kcal", "weight", "density"}
_TRUTHY = {"true", "truth", "sheet", "gt"}
_BANNED = ("mass_ape", "mass_signed", "mass_sgn", "kcal_ape", "kcal_signed", "kcal_sgn", "k_ape", "k_signed", "tot_k_", "kcal_ok", "kcal_pop", "mass_suspect", "missed_true", "_sheet", "sheet_")


def bad_column(name: str) -> str | None:
    """Why a column name may not appear in the table for PAR (truth mass / kcal / weight / density, a mass or kcal error, a population flag), else None.  True NAME and true VOLUME are allowed."""
    n = name.lower()
    toks = set(n.split("_"))
    if toks & _TRUTHY and toks & _QUANTITY:
        return "a truth mass / kcal / weight / density column"
    if name in TRUTH_COLUMNS_IN_INPUTS:
        return "a truth column of the chain's rows"
    for b in _BANNED:
        if b in n:
            return f"a mass / kcal error, a sheet value or a truth-dependent population flag ({b})"
    return None


def check_columns(header: list[str]) -> None:
    """Raises SystemExit when any column name is forbidden, or the header is not exactly the allow-list (so that no column slips in unnoticed)."""
    bad = {c: bad_column(c) for c in header if bad_column(c)}
    if bad:
        raise SystemExit(f"REFUSED: the table for PAR must carry no truth mass / kcal column, found {bad}")
    if list(header) != OUT_COLS:
        raise SystemExit(f"REFUSED: the header is not the allow-list: extra {sorted(set(header) - set(OUT_COLS))}, missing {sorted(set(OUT_COLS) - set(header))}")


def _f(x):
    return None if x in ("", None) else float(x)


def _fmt(x) -> str:
    return "" if x is None else (repr(round(x, 6)) if isinstance(x, float) else str(x))


def read_runs_carve(tar_path) -> dict[tuple[str, str], dict]:
    """{(arm, scene): support.carve dict} from runs_json.tar.gz (members runs/<arm>/<set>/<scene>.json); cells without a record are absent."""
    out = {}
    with tarfile.open(tar_path) as tf:
        for m in tf.getmembers():
            p = Path(m.name).parts
            if not (m.isfile() and len(p) == 4 and p[0] == "runs" and p[3].endswith(".json")) or p[3].endswith(".lift.json"):
                continue
            j = json.load(tf.extractfile(m))
            out[(p[1], p[3][:-5])] = ((j.get("support") or {}).get("carve")) or {}
    return out


def gate_path(carve_used: str | None, mass_vol_is_env: int | None) -> str:
    """carve | plane_closing | plane_closing_item_not_carved | unknown, from the scene's gate decision and whether the mass rule read the raw envelope (it does on the plane-closing path only)."""
    if carve_used is None or mass_vol_is_env is None:
        return "unknown"
    if carve_used:
        return "plane_closing_item_not_carved" if mass_vol_is_env else "carve"
    return "plane_closing"


def build(kcal_csv, rows_dir, split_rows: list[dict], runs_tar=None) -> list[dict]:
    """The rows of the table for PAR.  Raises when an input scene is not a DEV scene of the split."""
    dev = {r["scene_id"]: r for r in split_rows if r["split"] == "DEV"}
    allscenes = {r["scene_id"] for r in split_rows}
    with open(kcal_csv, newline="") as f:
        kc = list(csv.DictReader(f))
    with open(Path(rows_dir) / "rows_scenes.csv", newline="") as f:
        sc = {(r["arm"], r["scene"]): r for r in csv.DictReader(f)}
    carve = read_runs_carve(runs_tar) if runs_tar else {}
    out = []
    for r in kc:
        s = r["scene"]
        if s not in dev:
            raise SystemExit(f"REFUSED: scene {s} is {'a scene of a TEST category' if s in allscenes else 'not in the split file'}: the table holds DEV scenes only")
        a = r["arm"]
        info = carve.get((a, s))
        cu = None
        if info is not None and info.get("used") is not None:
            cu = bool(info["used"])
        elif (a, s) in sc and sc[(a, s)].get("carve_used") not in ("", None):
            cu = sc[(a, s)]["carve_used"] == "True"
        row = {c: r.get(c, "") for c in FROM_KCAL}
        row.update(category=dev[s]["category"], object=dev[s]["object"])
        pv, ev, mv, mass, rho = _f(r.get("pred_volume_ml")), _f(r.get("volume_envelope_ml")), _f(r.get("mass_volume_ml")), _f(r.get("pred_mass_g")), _f(r.get("density_g_per_ml"))
        has_item = r.get("pred_item") not in ("", None)
        is_env = int(abs(mv - ev) <= 1e-6 * max(1.0, abs(ev))) if (has_item and mv is not None and ev is not None) else None
        row.update(gate_carve_used=("" if cu is None else str(cu)), gate_used=gate_path(cu, is_env) if has_item else "",
                   gate_why=(info or {}).get("why", ""), gate_sigma_mm=_fmt(_f((info or {}).get("sigma_mm")) if (info or {}).get("sigma_mm") is not None else None), gate_margin_mm=_fmt(_f((info or {}).get("margin_mm")) if (info or {}).get("margin_mm") is not None else None),
                   mass_vol_is_envelope=_fmt(is_env),
                   mass_vol_over_reported=_fmt(mv / pv if (has_item and mv is not None and pv) else None),
                   reported_over_envelope=_fmt(pv / ev if (has_item and pv is not None and ev) else None),
                   solid_ml_in_mass_rule=_fmt(mass / rho if (has_item and mass is not None and rho) else None),
                   solid_over_reported=_fmt((mass / rho) / pv if (has_item and mass is not None and rho and pv) else None),
                   scene_status=(sc.get((a, s)) or {}).get("status", ""), failure_reason=(sc.get((a, s)) or {}).get("failure_reason", ""))
        out.append(row)
    out.sort(key=lambda r: (r["scene"], ARM_ORDER.index(r["arm"]) if r["arm"] in ARM_ORDER else 99, ROLE_ORDER.get(r["role"], 9), int(r["gid"]) if r["gid"] not in ("", None) else 0, r["pred_item"] or ""))
    return out


def write_table(path, rows: list[dict]) -> None:
    check_columns(OUT_COLS)
    for r in rows:
        if set(r) != set(OUT_COLS):
            raise SystemExit(f"REFUSED: a row has columns {sorted(set(r) ^ set(OUT_COLS))} off the allow-list")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=OUT_COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r[k] is None else r[k]) for k in OUT_COLS})


def check_table(path, split_rows: list[dict] | None = None) -> dict:
    """Re-check a written table: the header (no truth column, exactly the allow-list), DEV scenes only, unique (scene, arm, role, gid, pred_item) keys.  -> counts."""
    with open(path, newline="") as f:
        rd = csv.DictReader(f)
        header = rd.fieldnames or []
        rows = list(rd)
    check_columns(header)
    keys = [(r["scene"], r["arm"], r["role"], r["gid"], r["pred_item"]) for r in rows]
    if len(keys) != len(set(keys)):
        raise SystemExit("REFUSED: duplicate (scene, arm, role, gid, pred_item) keys")
    if split_rows is not None:
        dev = {r["scene_id"] for r in split_rows if r["split"] == "DEV"}
        stray = sorted({r["scene"] for r in rows} - dev)
        if stray:
            raise SystemExit(f"REFUSED: scenes outside the DEV set in the table: {len(stray)}")
    return {"rows": len(rows), "scenes": len({r["scene"] for r in rows}), "arms": sorted({r["arm"] for r in rows}), "roles": {k: sum(1 for r in rows if r["role"] == k) for k in ROLE_ORDER},
            "gate_used": {k: sum(1 for r in rows if r["gate_used"] == k) for k in sorted({r["gate_used"] for r in rows})}}


def columns_markdown() -> str:
    L = ["# `dev_items_for_par.csv`: column map (generated by `python -m eval.mfa_items columns`)", "",
         "One row per scene x arm x item of the frozen end-to-end chain on the 51 DEV scenes of the EASY single-food set (development assets, not a test result).", "",
         "**RULE (planner, 2026-12-05): this table carries the TRUE NAME and the TRUE VOLUME and the chain's own outputs, and NO truth mass and NO truth kcal: no sheet weight, no kcal truth, no truth density, no mass or kcal error column,",
         "no population flag that depends on them (`kcal_ok`, `kcal_pop`, `mass_suspect`). PAR joins the truth itself from `results/mf3d/easy_objects.tsv` through the column `object` (after blanking the weights of its held-out objects).",
         "The builder reads `kcal_inputs.csv` through an allow-list and fails when a forbidden column name appears; `python -m eval.mfa_items check` repeats the test on the written file.**", "",
         "| column | source | meaning |", "|---|---|---|"]
    L += [f"| `{c}` | {src} | {desc} |" for c, src, desc in COLUMNS]
    L += ["", "**Not in the chain's rows:** the carved volume on the plane-closing path (the gate did not carve; the chain never computes it then): the forced carve of the harness is in `results/voldial/round1/r1_items.csv` (`v_carve`), not in this chain.",
          "On the carve path the reported volume IS the carved volume (`volume_carved_ml` = `pred_volume_ml`). `mass_volume_ml` is the only column that shows which volume the mass rule read; `solid_ml_in_mass_rule` is the volume the density was multiplied with.", "",
          "**Other files of the run that carry truth mass or kcal (PAR stays out of them):** `kcal_inputs.csv`, `kcal_scenes.csv`, `rows_items.csv`, `rows_scenes.csv`, `summary.json`, `summary.md`, `tables.json`, `tables.md` and the per-category tables made from them; see STATUS_arms.md."]
    return "\n".join(L) + "\n"


def name_pairs(rows_items_csv) -> list[tuple[str, str]]:
    """The unique ordered (true name, predicted name) pairs of the scorer's item rows with a predicted name (a missed item has none), in first-seen order: the input of `namer2_judge.py missing --names` (TSV true<TAB>pred).
    Names only: no weight, no kcal."""
    seen: dict[tuple[str, str], None] = {}
    with open(rows_items_csv, newline="") as f:
        for r in csv.DictReader(f):
            if r.get("pred_name") and r.get("true_name"):
                seen.setdefault((r["true_name"], r["pred_name"]), None)
    return list(seen)


def _read_split(path) -> list[dict]:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for r in rows:
        if not EASY_ID.match(r["scene_id"]) or r["split"] not in ("DEV", "TEST"):
            raise SystemExit(f"REFUSED: bad row in the split file: {r}")
    return rows


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "check", "columns", "names"])
    ap.add_argument("--kcal", type=Path)
    ap.add_argument("--rows", type=Path, help="build: the directory with rows_scenes.csv; names: the file rows_items.csv")
    ap.add_argument("--runs", type=Path, default=None)
    ap.add_argument("--split", type=Path, default=None)
    ap.add_argument("--table", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "columns":
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(columns_markdown())
        print(f"column map -> {a.out}")
        return
    if a.cmd == "names":
        pairs = name_pairs(a.rows)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text("".join(f"{t}\t{p}\n" for t, p in pairs))
        print(f"{len(pairs)} unique (true name, chain name) pairs -> {a.out}")
        return
    split = _read_split(a.split) if a.split else None
    if a.cmd == "check":
        print(json.dumps(check_table(a.table, split)))
        return
    rows = build(a.kcal, a.rows, split, a.runs)
    write_table(a.out, rows)
    print(json.dumps(check_table(a.out, split)))


if __name__ == "__main__":
    main()
