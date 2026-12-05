"""covgap_numcheck: check the sections of docs/COV_GAP.md written by the stage-2 worker (section 3 the declared reading of E-sim, 4 the E-sim result, 5 the A1 result, 6 what the track showed, and A1.w the worker's reading of A1)
against the committed files they name.  Model: tools.voldial_r2a_numcheck, whose `Checker` does the work for the prose and the tables:

    python -m tools.covgap_numcheck [--doc docs/COV_GAP.md] [--out results/covgap/numcheck_cov_gap.json]

1. Every decimal number of those sections must be a cell of a file NAMED in the same paragraph, list item or table caption (or on the section's `Sources:` line), within rounding (the document number equals the cell rounded to the same
   number of decimals; a signed number must have that sign); an interval "x [lo, hi]" must be the point estimate and the two interval columns of ONE row of a named csv (`score`, `score_lo`, `score_hi`; `change`, `change_lo`,
   `change_hi`; ...); every row of a markdown table must be ONE row of the single file its caption names (the tables are copied verbatim from the `sim_tables.md` / `support_shift.md` that the analysis wrote).
2. Numbers that are declared values and not results (the weights of the blends, the tolerances and bands of the rules) are on an explicit list (`DECLARED`) printed in the output, not hidden; numbers derived from committed cells by
   arithmetic the text states (differences, ratios, slabs) are recomputed here from the files (`derived()`) and compared with the text before they are allowed.
3. Integer claims (counts of cells, rows, runs, scenes) are recomputed from the files (`claims()`) and each must appear in the text with its stated value.

Exit status 1 when anything is not found; the full result is written with --out.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

import numpy as np

from tools import voldial_r2a_numcheck as R

ROOT = Path(__file__).resolve().parents[2]
DOC = Path("docs/COV_GAP.md")
SECTION_PATTERNS = (r"^## 3\. ", r"^## 4\. ", r"^## 5\. ", r"^## 6\. ", r"^### A1\.w ")

# Declared values: definitions of the rules and conventions, not results.  Each entry is (name, regex, reason); the decimals inside a match are blanked before the check, so only these exact phrases are exempt (a bare 0.75 or
# 0.3 elsewhere in the text is still checked) and the number of matches is printed.
DECLARED_CONTEXTS = [
    ("blend weight", r"\bBL(?:\s*\|\s*|\s+)w\s*=?\s*0\.(?:75|5)\b", "the arms BL w=0.75 / BL w=0.5 / BL|w0.75 (docs/COV_GAP.md 0.8.6)"),
    ("blend weight value", r"\bw\s*=\s*0\.(?:75|5)\b", "the weight w = 0.75 / 0.5"),
    ("percentile limits", r"2\.5 and 97\.5 percentiles", "limits of the 95 % interval (section 3.3)"),
    ("band of the rule", r"\b0\.3[- ]points?\b(?: band)?|\bS_carve \+ 0\.3\b|within 0\.3 points|(?:0\.3-point|0\.3 point)", "the 0.3-point band of docs/VOL_DIAL.md 0.7 (section 3.4)"),
    ("tie width", r"\bbelow 0\.05 points\b", "the tie width of section 3.4"),
    ("reference to a rule or section", r"(?:[Mm]y reading of 0\.5|as 0\.5 (?:says|declares)|of 0\.5, the|the check of 0\.6|rule of (?:docs/VOL_DIAL\.md )?0\.7|limits of 0\.7|see 4\.4|reading of 0\.5|0\.5 declares)", "references to docs/COV_GAP.md 0.5, 0.6 and docs/VOL_DIAL.md 0.7, section 4.4"),
    ("code literals", r"> 0\.001\b|iplane, 0\.001\)", "the literals of foodscan/run_meal.py quoted in A1.w1 (`dzs > 0.001`, `points_above_plane(ipts, iplane, 0.001)`)"),
    ("units and constants of A1", r"\b0\.001 (?:m|mm)\b|\b0\.005 mm\b|x 0\.1 mL|\b0\.1 mL per cm2|\bUNDERSIDE_K = 0\.20\b|\b0\.20\b", "units and constants of A1.w3, A1.w4 (1 cm2 x 1 mm = 0.1 mL; tolerances)"),
]
LABEL_RE = re.compile(r"^\*\*(?:\d+\.\d+|A1\.w\d) ", re.M)


def split_sections(text: str) -> tuple[str, list[str]]:
    """The text of the sections to check, joined, and their headings; a section runs to the next heading of the same or a higher level."""
    lines = text.splitlines()
    keep, heads = [], []
    i = 0
    while i < len(lines):
        ln = lines[i]
        hit = next((p for p in SECTION_PATTERNS if re.match(p, ln)), None)
        if hit is None:
            i += 1
            continue
        level = len(ln) - len(ln.lstrip("#"))
        j = i + 1
        while j < len(lines):
            m = re.match(r"^(#{1,6})\s", lines[j])
            if m and len(m.group(1)) <= level:
                break
            j += 1
        keep += lines[i:j] + [""]
        heads.append(ln[:90])
        i = j
    return "\n".join(keep), heads


def _csv(path: str):
    with open(ROOT / path, newline="") as f:
        return list(csv.DictReader(f))


def _json(path: str):
    return json.loads((ROOT / path).read_text())


def derived() -> dict[str, float]:
    """Numbers of A1.w that the text derives from committed cells by stated arithmetic: {text as written: recomputed value}."""
    cells = {(r["scan"], r["item"]): r for r in _csv("results/corrfit_real/real_cells.csv") if r["n"] == "all"}
    runs = {(r["scan"][:15], r["name"]): r for r in _csv("results/realcheck/tables_runs.csv") if r["tag"] == "base" and r["n"] == "all" and r["phase"] == "0"}
    A, B = "20261017_212836", "20261017_213105"
    out = {}
    for food, tag in (("kiwi", "k"), ("sweet potato", "s")):
        ea, eb = float(cells[(A, food)]["envelope_ml"]), float(cells[(B, food)]["envelope_ml"])
        fb = float(runs[(B, food)]["footprint_cm2"])
        za, zb = float(runs[(A, food)]["dish_dz_mm"]), float(runs[(B, food)]["dish_dz_mm"])
        slab = fb * 0.1
        out[f"gap_{tag}"] = ea - eb
        out[f"slab_{tag}"] = slab
        out[f"d1_{tag}"] = (ea - eb) / slab
        out[f"base_diff_{tag}"] = za - zb
        out[f"base_at_d1_{tag}"] = zb - (ea - eb) / slab
        out[f"slab_lo_{tag}"] = 1.0 * slab
        out[f"slab_hi_{tag}"] = 9.0 * slab
    out["d1_diff"] = abs(out["d1_k"] - out["d1_s"])
    return out


DERIVED_TEXT = {      # text as written in the doc -> key of derived()
    "18.82": "gap_k", "34.72": "gap_s", "3.28": "slab_k", "6.76": "slab_s", "5.74": "d1_k", "5.14": "d1_s", "0.60": "d1_diff", "1.27": "base_diff_k", "0.45": "base_diff_s",
    "-0.74": "base_at_d1_k", "-0.14": "base_at_d1_s", "3.3": "slab_lo_k", "29.5": "slab_hi_k", "6.8": "slab_lo_s", "60.8": "slab_hi_s",
}


def claims() -> list[dict]:
    """Integer claims recomputed from the files: {id, value, doc: text that must appear}."""
    out = []

    def add(id_, value, doc):
        out.append({"id": id_, "value": value, "doc": doc})

    rep = _json("results/covgap/sim/inputs/cvg_sim_report.json")
    add("error cells", rep["n_error_cells"], "14 error cells")
    add("item rows", rep["n_items"], "2378 item rows")
    add("cells", rep["n_items"] + rep["n_error_cells"], "2392 cells")
    add("missing cells", len(rep["missing_cells"]), "no missing cell")
    gate = _json("results/covgap/gates/identity_sim_full.json")
    for k in ("gap0_rows", "n_gap0_rows", "rows_gap0"):
        if k in gate:
            add("gap-0 identity rows", gate[k], "184 rows")
            break
    rt = _json("results/covgap/gates/run_tree_check_sim.json")
    add("run tree files", rt["n_py_files_after"], "942")
    sub = _csv("results/covgap/sim/inputs/subsets.tsv") if False else None
    import pandas as pd
    s = pd.read_csv(ROOT / "results/covgap/sim/inputs/subsets.tsv", sep="\t", usecols=["sensor", "scene", "gap_deg", "placement", "n_kept"])
    add("subsets above gap 0", int((s["gap_deg"] > 0).sum()), "1840 subsets")
    add("subsets with at most 3 frames", int(((s["gap_deg"] > 0) & (s["n_kept"] <= 3)).sum()), "12 of the 1840")
    it = pd.read_csv(ROOT / "results/covgap/sim/inputs/cvg_sim_items_slim.csv", usecols=["scene", "category", "rung", "sensor"])
    add("scenes", int(it["scene"].nunique()), "46 DEV scenes")
    add("categories", int(it["category"].nunique()), "21 categories")
    ig = _json("results/covgap/gates/identity_support.json")
    add("A1 gate numbers against real_cells.csv", ig["n_numbers"], f"reproduce the {ig['n_numbers']} numbers of gate (a)")
    add("A1 gate numbers against stage 1 files", ig["n_stage1_numbers"], f"({ig['n_stage1_numbers']} numbers: stock, carve, plane closing, envelope and footprint of the four cells)")
    nruns = len(list((ROOT / "results/covgap/support/runs").glob("*.json")))
    add("A1 runs", nruns, f"{nruns} runs were made on this machine")
    ns = _csv("results/covgap/sim/sim_not_scannable.csv")
    add("not scannable at rung B gap 180 per sensor", sum(1 for r in ns if r["rung"] == "B" and r["gap"] == "180" and r["sensor"] == "ip"), "five per sensor at gap 180")
    add("not scannable at rung B gap 150 per sensor", sum(1 for r in ns if r["rung"] == "B" and r["gap"] == "150" and r["sensor"] == "ip"), "one cell per sensor at gap 150")
    return out


def preprocess(text: str) -> tuple[str, dict]:
    """Blank what is a label and not a result: the numbers that head the bold paragraph labels (**3.2 ...), the declared contexts, and the A1.w2 table (checked separately: its rows mix three files)."""
    used = {}
    text = LABEL_RE.sub(lambda m: "**" + re.sub(r"\d", "#", m.group(0)[2:]), text)
    for name, rx, why in DECLARED_CONTEXTS:
        n = [0]

        def blank(m, n=n):
            n[0] += 1
            return re.sub(r"\d+\.\d+", lambda x: "#" * len(x.group(0)), m.group(0))
        text = re.sub(rx, blank, text)
        used[name] = {"matches": n[0], "reason": why}
    return text, used


A1_TABLE_ROW = re.compile(r"^\| (plate|paper towel) \((\d{8}_\d{6})\) \| (kiwi|sweet potato) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \|$", re.M)


def check_a1_table(text: str, root: Path = ROOT) -> tuple[str, dict]:
    """The four-row table of A1.w2 mixes three sources (base height and footprint of results/realcheck/tables_runs.csv, the ring numbers quoted from docs/REAL_CHECK.md, the envelope of results/corrfit_real/real_cells.csv): each
    cell is recomputed here and compared with the row, then the rows are removed from the text given to the model checker."""
    runs = {(r["scan"][:15], r["name"]): r for r in _csv("results/realcheck/tables_runs.csv") if r["tag"] == "base" and r["n"] == "all" and r["phase"] == "0"}
    cells = {(r["scan"], r["item"]): r for r in _csv("results/corrfit_real/real_cells.csv") if r["n"] == "all"}
    rc = (root / "docs/REAL_CHECK.md").read_text()
    ring = {}
    m = re.search(r"Ring support under the items: ([\d.]+) / ([\d.]+) mm \(plate scan, kiwi / sweet potato\) and ([\d.]+) / ([\d.]+) mm \(towel scan\)", rc)
    if m:
        ring = {("20261017_212836", "kiwi"): m.group(1), ("20261017_212836", "sweet potato"): m.group(2), ("20261017_213105", "kiwi"): m.group(3), ("20261017_213105", "sweet potato"): m.group(4)}
    res = {"rows": 0, "ok": 0, "bad": []}
    for m in A1_TABLE_ROW.finditer(text):
        res["rows"] += 1
        scan, food = m.group(2), m.group(3)
        want = [f"{float(runs[(scan, food)]['dish_dz_mm']):.2f}", ring.get((scan, food)), f"{float(runs[(scan, food)]['footprint_cm2']):.2f}", f"{float(cells[(scan, food)]['envelope_ml']):.2f}"]
        got = [m.group(4), m.group(5), m.group(6), m.group(7)]
        if got == want:
            res["ok"] += 1
        else:
            res["bad"].append({"row": m.group(0), "expected": want})
    return A1_TABLE_ROW.sub("", text), res


def check_text(text: str, root: Path = ROOT, extra_allow: dict | None = None, checker: "R.Checker | None" = None) -> dict:
    """Run the model checker over `text` (the joined sections): the declared contexts blanked, the A1.w2 table checked apart, the derived numbers of A1.w verified against the files before they are allowed."""
    text, a1 = check_a1_table(text, root)
    text, used = preprocess(text)
    checker = checker or R.Checker(root, root / "results/covgap")
    d = derived()
    allow, verified = {}, {}
    for t, k in DERIVED_TEXT.items():
        tok = R.parse_tok(t)
        if R.matches(tok, d[k]):
            verified[t] = d[k]
            allow[t] = f"derived: {k} = {d[k]:.6f}"
    allow.update(extra_allow or {})
    res = checker.check_doc(text, list(allow))
    res["declared_contexts"] = used
    res["derived_verified"] = verified
    res["derived_failed"] = {t: (k, d[k]) for t, k in DERIVED_TEXT.items() if t not in verified and (t in text)}
    res["a1_table"] = a1
    return res


def check_claims_on(text: str, root: Path = ROOT) -> dict:
    """Each claim: the value recomputed here from the files, and the text that must stand in the sections."""
    flat = re.sub(r"\s+", " ", R.strip_ticks(text))
    out = {"checked": 0, "verified": 0, "failed": []}
    for c in claims():
        out["checked"] += 1
        want = c["doc"] if isinstance(c["doc"], list) else [c["doc"]]
        present = all(re.sub(r"\s+", " ", R.strip_ticks(t)) in flat for t in want)
        if present:
            out["verified"] += 1
        else:
            out["failed"].append({"id": c["id"], "computed": c["value"], "text_expected": want, "text_present": False})
    return out


def check_renders(root: Path = ROOT) -> dict:
    """sim_tables.md and support_shift.md must be exactly the rendering of their csv / json files by the same code that wrote them (nothing typed in, nothing recomputed): the doc's verbatim tables are then rows of those files."""
    from eval import covgap_sim_stats as T
    out = root / "results/covgap/sim"
    res = {"sim_tables_md": T.to_markdown(T.load_results(out, out / "inputs/subsets.tsv")) == (out / "sim_tables.md").read_text()}
    csvp = root / "results/covgap/support/support_shift.csv"
    if csvp.exists():
        from eval import covgap_support as S
        gate = json.loads((root / "results/covgap/gates/identity_support.json").read_text())
        res["support_shift_md"] = S.to_markdown(S.load_rows_csv(csvp), gate) == (root / "results/covgap/support/support_shift.md").read_text()
    return res


def check_point_estimates(root: Path = ROOT, tol: float = 1e-9) -> dict:
    """An independent recomputation of the point estimates of sim_gap_scores.csv and sim_gap_changes.csv from the slim items csv with plain pandas / numpy (no function of eval.covgap_sim_stats): the median APE and
    median signed error per (rung, gap, arm, sensor), the worse-sensor score, and the paired change against gap 0 (each gap-0 row of a (scene, sensor) repeated once per placement present at gap G)."""
    import pandas as pd
    d = pd.read_csv(root / "results/covgap/sim/inputs/cvg_sim_items_slim.csv")
    m = d["celltag"].str.extract(r"_(?P<rung>B|NP)_gt_stock_g(?P<gap>\d{3})_p(?P<p>\d)$")
    d["gap"], d["p"], d["rung"] = m["gap"].astype(int), m["p"].astype(int), m["rung"]
    t = d["true_vol_ml"].to_numpy(float)
    vp, vc = d["v_plane"].to_numpy(float), d["v_carve"].to_numpy(float)
    vol = {"gate": d["v_stock"].to_numpy(float), "carve": vc, "plane": vp,
           "bl075": np.exp(0.75 * np.log(np.maximum(vp, 1.0)) + 0.25 * np.log(np.maximum(vc, 1.0))), "bl05": np.exp(0.5 * np.log(np.maximum(vp, 1.0)) + 0.5 * np.log(np.maximum(vc, 1.0)))}
    for a, v in vol.items():
        d[f"ape_{a}"] = 100.0 * np.abs(v - t) / t
        d[f"sg_{a}"] = 100.0 * (v - t) / t
    npd = pd.read_csv(root / "results/covgap/sim/sim_np.csv")
    sc = pd.concat([pd.read_csv(root / "results/covgap/sim/sim_gap_scores.csv"), npd[npd["kind"] == "score"].drop(columns=["kind"])], ignore_index=True)
    ch = pd.concat([pd.read_csv(root / "results/covgap/sim/sim_gap_changes.csv"), npd[npd["kind"] == "change"].drop(columns=["kind"])], ignore_index=True)
    worst, n = 0.0, 0
    for r in sc.itertuples():
        D = d[(d["rung"] == r.rung) & (d["gap"] == r.gap)]
        if r.sensor == "worse":
            want = max(float(np.median(D[D["sensor"] == s][f"ape_{r.arm}"])) for s in ("ip", "v3b"))
            got, want_s = r.score, None
        else:
            x = D[D["sensor"] == r.sensor]
            want, want_s = float(np.median(x[f"ape_{r.arm}"])), float(np.median(x[f"sg_{r.arm}"]))
            got = r.score
            worst = max(worst, abs(r.signed - want_s))
        worst = max(worst, abs(got - want))
        n += 1
    nch = 0
    for r in ch.itertuples():
        Dg = d[(d["rung"] == r.rung) & (d["gap"] == r.gap)]
        D0 = d[(d["rung"] == r.rung) & (d["gap"] == 0)].set_index(["scene", "sensor"])
        sens = ("ip", "v3b") if r.sensor == "worse" else (r.sensor,)
        xs, ys = [], []
        for s in sens:
            x = Dg[Dg["sensor"] == s]
            y0 = D0.loc[list(zip(x["scene"], x["sensor"])), f"ape_{r.arm}"].to_numpy(float)
            xs.append(float(np.median(x[f"ape_{r.arm}"])))
            ys.append(float(np.median(y0)))
        want = max(xs) - max(ys)
        worst = max(worst, abs(r.change - want), abs(r.score_gap - max(xs)), abs(r.score_ref - max(ys)))
        nch += 1
    return {"score_rows": n, "change_rows": nch, "max_abs_diff": worst, "tolerance": tol, "ok": worst <= tol}


def check_support_independent(root: Path = ROOT, tol: float = 1e-9) -> dict:
    """An independent recomputation of support_shift.csv and verdict.json from the 56 run files with plain numpy (no function of eval.covgap_support): every csv row against its run files (envelope, plane closing, forced carve, shipped gate,
    footprint, lift, base height, signed errors), the shift d of each food by np.interp on the towel envelope curve, and the least-squares slopes over the planner's 11 shifts by np.polyfit."""
    rows = _csv("results/covgap/support/support_shift.csv")
    cells = {(r["scan"], r["item"]): r for r in _csv("results/corrfit_real/real_cells.csv") if r["n"] == "all"}
    worst, n = 0.0, 0
    for r in rows:
        scan = {"plate": "20261017_212836_scan", "towel": "20261017_213105_scan"}[r["kind"]]
        sh = float(r["shift_mm"])
        ra = _json(f"results/covgap/support/runs/{scan}__s{round(sh, 3) + 0.0:+.3f}_auto.json")
        rc = _json(f"results/covgap/support/runs/{scan}__s{round(sh, 3) + 0.0:+.3f}_carve.json")
        ia = next(i for i in ra["items"] if i["name"] == r["food"])
        ic = next(i for i in rc["items"] if i["name"] == r["food"])
        truth = float(cells[(scan[:15], r["food"])]["truth_ml"])
        want = {"envelope_ml": ia["volume_envelope_ml"], "plane_ml": ia["volume_plane_ml"], "carve_ml": ic["volume_ml"], "stock_ml": ia["volume_ml"], "footprint_cm2": ia["footprint_cm2"], "lift_mm": ia["dish_dz_mm"],
                "base_mm": ia["dish_dz_mm"] + sh, "underside_ml": ia["volume_envelope_ml"] - ia["volume_plane_ml"], "truth_ml": truth,
                "err_plane_pct": 100 * (ia["volume_plane_ml"] / truth - 1), "err_carve_pct": 100 * (ic["volume_ml"] / truth - 1), "err_stock_pct": 100 * (ia["volume_ml"] / truth - 1), "err_envelope_pct": 100 * (ia["volume_envelope_ml"] / truth - 1)}
        for k, v in want.items():
            worst = max(worst, abs(float(r[k]) - v))
        n += 1
    vj = _json("results/covgap/support/verdict.json")
    towel = {"kiwi": [], "sweet potato": []}
    plate0 = {}
    for r in rows:
        if r["kind"] == "towel" and r["row_kind"] in ("grid", "extension"):
            towel[r["food"]].append((float(r["shift_mm"]), float(r["envelope_ml"])))
        if r["kind"] == "plate" and float(r["shift_mm"]) == 0.0:
            plate0[r["food"]] = float(r["envelope_ml"])
    dd = {}
    for food, pts in towel.items():
        pts.sort()
        sh, ev = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
        x = float(np.interp(plate0[food], ev[::-1], sh[::-1]))               # the envelope falls with the shift: reverse both to make it increasing
        dd[food] = -x
        worst = max(worst, abs(vj["equalising"][food]["d_mm"] - (-x)))
    slopes = 0
    for sres in vj["sensitivity"]:
        g = sorted(((float(r["shift_mm"]), float(r[{"envelope": "envelope_ml", "underside": "underside_ml", "plane": "plane_ml", "carve": "carve_ml", "stock": "stock_ml", "bl075": "bl075_ml"}[sres["estimator"]]])) for r in rows
                    if r["kind"] == sres["kind"] and r["food"] == sres["food"] and r["row_kind"] == "grid"))
        sl = -np.polyfit([a for a, _ in g], [b for _, b in g], 1)[0]
        worst = max(worst, abs(sl - sres["slope_ml_per_mm"]))
        slopes += 1
    return {"csv_rows": n, "d_mm": dd, "slopes": slopes, "max_abs_diff": worst, "tolerance": tol, "ok": worst <= tol and n == 56 and slopes == 24}


def run(doc: Path = DOC, root: Path = ROOT) -> dict:
    full = (root / doc).read_text()
    sec, heads = split_sections(full)
    res = check_text(sec, root)
    res["sections"] = heads
    res["section_chars"] = len(sec)
    cl = check_claims_on(sec, root)
    res["integer_claims"] = cl
    res["renders"] = check_renders(root)
    res["point_estimates"] = check_point_estimates(root)
    res["support_independent"] = check_support_independent(root)
    res["commit"] = subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%H", "--", str(doc)], capture_output=True, text=True).stdout.strip()
    res["ok"] = (res["not_found_count"] == 0 and not res["units_without_source"] and not res["unresolved_files"] and not cl["failed"] and not res["derived_failed"] and not res["a1_table"]["bad"] and res["a1_table"]["rows"] in (0, 4)
                 and all(res["renders"].values()) and res["point_estimates"]["ok"] and res["support_independent"]["ok"])
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--doc", type=Path, default=DOC)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    res = run(a.doc)
    if a.out:
        (ROOT / a.out).write_text(json.dumps(res, indent=1, default=str))
    show = {k: (v if not isinstance(v, (list, dict)) else len(v)) for k, v in res.items() if k not in ("not_found", "units_without_source", "context_warnings", "wording_warnings", "allowed")}
    print(json.dumps(show, indent=1, default=str))
    for key in ("not_found", "units_without_source", "unresolved_files"):
        for x in res.get(key, []):
            print(f"{key}: {x}")
    for key in ("triples", "pairs", "table_rows"):
        for x in res[key]["not_found"]:
            print(f"{key} not found: {x}")
    for x in res["integer_claims"]["failed"]:
        print(f"integer claim failed: {x}")
    for x, v in res["derived_failed"].items():
        print(f"derived number not reproduced: {x} {v}")
    for x in res["wording_warnings"]:
        print(f"wording warning: {x}")
    raise SystemExit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
