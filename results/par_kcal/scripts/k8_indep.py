"""PAR/kcal stage K8: independent check of the session read-out tool (standard library only; run with `run_py.sh scripti results/par_kcal/scripts/k8_indep.py [--dir DIR]`).

It does not import the tool or any module of the pipeline.  From arm_items.csv and the rows of the function table (results/par_kcal/frozen/table.json; --table2 for a second
version) it recomputes
  * every mass (a row-priced line = volume x d_shrunk of the row named by its category; an S line = the `shipped_mass_g` field), density, kcal (mass x the E0 kcal per 100 g),
    and every signed error against the weighed mass / weighed kcal (and the chain's own mass and kcal errors),
  * every cell of cells.csv (n items, n plates, median of |e_i|, mean of e_i; the item error e_i is the mean over the item's rows of the cell), every paired line of paired.csv
    (mean of |e_i(line)| - |e_i(reference)|), every row of item_errors.csv,
  * read-out D (density_items.csv) when it carries predictions; when it does not (a rehearsal) it checks that it carries none and that tables.md says "not a result: circular",
  * the 80 % ranges: the convolved half-width from the frozen volume errors and residuals (the ceil((N + 1) x 0.8)-th smallest of |l + r|), the range of every item, the shares,
  * the numbers printed in tables.md (n, plates, median, mean, paired points, with their intervals) against cells.csv and paired.csv.
The bootstrap interval ends are not recomputed (they need numpy's generator); their presence is checked (an interval exists exactly when there are two plates).
Prints the number of checks and of mismatches; exit status 0 only when there is no mismatch.
"""
import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOL = 1e-9
N_CHECKS = 0
BAD = []


def read_csv(path):
    lines = [ln for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    return list(csv.DictReader(lines))


def fl(x):
    if x is None or str(x).strip() == "":
        return None
    return float(x)


def check(label, got, want):
    """Records one check; numbers agree to 1e-9 (relative to max(1, |value|)), everything else must be equal."""
    global N_CHECKS
    N_CHECKS += 1
    if isinstance(got, (int, float)) and isinstance(want, (int, float)) and not isinstance(got, bool):
        ok = abs(got - want) <= TOL * max(1.0, abs(got), abs(want))
    else:
        ok = got == want
    if not ok:
        BAD.append(f"{label}: got {got!r}, want {want!r}")


def med(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def mean(v):
    return sum(v) / len(v)


def pct(v, ref):
    return None if (v is None or ref is None or ref <= 0) else 100.0 * (v - ref) / ref


def fm(x, d=1, sign=False):
    if x is None:
        return ""
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    return s.lstrip("+-") if float(s) == 0.0 else s


def fci(lo, hi, d=1, sign=False):
    return "" if lo is None or hi is None else f"[{fm(lo, d, sign)}, {fm(hi, d, sign)}]"


def by_item_mean(rows, field):
    acc = defaultdict(list)
    for r in rows:
        if r[field] is not None:
            acc[r["item"]].append(r[field])
    return {k: mean(v) for k, v in acc.items()}


def conv_halfwidth(L, R, level="0.8"):
    """The ceil((N + 1) x level)-th smallest of |l + r| over all N = len(L) x len(R) pairs (exact rational arithmetic for k)."""
    vals = sorted(abs(l + r) for l in L for r in R)
    k = math.ceil((len(vals) + 1) * Fraction(level))
    return math.inf if k > len(vals) else vals[k - 1]


def load_table(path):
    t = json.loads(Path(path).read_text())
    by_cat = {}
    for key, row in t["rows"].items():
        if row["category"] in by_cat:
            raise SystemExit(f"two rows with the category {row['category']!r} in {path}")
        by_cat[row["category"]] = row
    return by_cat


def recompute_rows(rows, labels, tables):
    """Fill every derived field of every arm_items row independently; compare with the file."""
    out = []
    for k, r in enumerate(rows):
        v, mt, vm = fl(r["volume_ml"]), fl(r["mass_true_g"]), r["valid_mass"] == "1"
        k100, k100t = fl(r["kcal100_e0"]), fl(r["kcal100_true"])
        kt = mt * k100t / 100.0 if (vm and mt is not None and k100t is not None) else None
        check(f"row {k} kcal_true", fl(r["kcal_true"]), kt)
        row = {"item": r["item"], "plate": r["plate"], "order": r["order"], "mode": r["mode"], "scan": r["scan"], "arm": r["arm"], "name_kind": r["name_kind"]}
        for f in labels:
            src = r[f"source_{f}"]
            if f == "S" or src != "row":
                mass = fl(r["shipped_mass_g"])
                check(f"row {k} {f} source", src, "shipped rule")
            else:
                cat = r[f"row_category_{f}"]
                trow = tables[f].get(cat)
                check(f"row {k} {f} row exists", trow is not None, True)
                mass = v * trow["d_shrunk"]
                check(f"row {k} {f} row_n", fl(r[f"row_n_{f}"]), float(trow["n"]))
            check(f"row {k} mass_g_{f}", fl(r[f"mass_g_{f}"]), mass)
            check(f"row {k} density_{f}", fl(r[f"density_g_ml_{f}"]), mass / v)
            kc = None if k100 is None else mass * k100 / 100.0
            check(f"row {k} kcal_{f}", fl(r[f"kcal_e0_{f}"]), kc)
            em = pct(mass, mt if vm else None)
            ek = pct(kc, kt)
            check(f"row {k} err_mass_{f}", fl(r[f"err_mass_pct_{f}"]), em)
            check(f"row {k} err_kcal_{f}", fl(r[f"err_kcal_pct_{f}"]), ek)
            row[f"err_mass_pct_{f}"], row[f"err_kcal_pct_{f}"] = em, ek
        cm, ck = fl(r["chain_mass_g"]), fl(r["chain_kcal"])
        row["err_mass_pct_chain"], row["err_kcal_pct_chain"] = pct(cm, mt if vm else None), pct(ck, kt)
        check(f"row {k} err_mass_chain", fl(r["err_mass_pct_chain"]), row["err_mass_pct_chain"])
        check(f"row {k} err_kcal_chain", fl(r["err_kcal_pct_chain"]), row["err_kcal_pct_chain"])
        out.append(row)
    return out


def cell_prefix(order, mode):
    return f"{mode} scans, stage order {order} ["


def recompute_cells(rows, labels, cells, paired, item_errs, primary_cell):
    """Cells, paired lines and item errors of M and K, recomputed from the rows."""
    cidx = {(c["readout"], c["cell"], c["quantity"], c["arm"], c["name_kind"], c["function"]): c for c in cells}
    pidx = {(p["readout"], p["cell"], p["quantity"], p["arm"], p["name_kind"], p["function"], p["reference"]): p for p in paired}
    eidx = {(e["readout"], e["cell"], e["quantity"], e["arm"], e["name_kind"], e["function"], e["item"]): e for e in item_errs}
    plate_of = {r["item"]: r["plate"] for r in rows}
    seen_c, seen_p, seen_e = set(), set(), set()

    def find(idx, readout, order, mode, rest):
        hits = [k for k in idx if k[0] == readout and k[1].startswith(cell_prefix(order, mode)) and k[2:2 + len(rest)] == rest]
        return hits

    def stat(vals):
        items = sorted(vals)
        if not items:
            return 0, 0, None, None
        return len(items), len({plate_of[i] for i in items}), med([abs(vals[i]) for i in items]), mean([vals[i] for i in items])

    for (order, mode) in sorted({(r["order"], r["mode"]) for r in rows}):
        crow = [r for r in rows if r["order"] == order and r["mode"] == mode]
        for ro, q in (("M", "mass"), ("K", "kcal")):
            fld = lambda f: f"err_{q}_pct_{f}"                                                                   # noqa: E731
            dd = {}
            for r in crow:
                dd.setdefault((r["scan"], r["item"]), r)
            lines = [("registered arm", "chain", "chain", by_item_mean(list(dd.values()), fld("chain")), None)]
            for arm in sorted({r["arm"] for r in crow}):
                for nk in ("true", "chain"):
                    lrows = [r for r in crow if r["arm"] == arm and r["name_kind"] == nk]
                    if not lrows:
                        continue
                    for f in labels:
                        lines.append((arm, nk, f, by_item_mean(lrows, fld(f)), lrows))
            for arm, nk, f, vals, lrows in lines:
                hits = find(cidx, ro, order, mode, (q, arm, nk, f))
                check(f"cell {ro} {order}/{mode} {arm}/{nk}/{f} present once", len(hits), 1)
                if len(hits) == 1:
                    c = cidx[hits[0]]
                    seen_c.add(hits[0])
                    n, g, md, mn = stat(vals)
                    check(f"cell {hits[0]} n_items", int(c["n_items"]), n)
                    check(f"cell {hits[0]} n_plates", int(c["n_plates"]), g)
                    check(f"cell {hits[0]} median_abs", fl(c["median_abs"]), md)
                    check(f"cell {hits[0]} mean_signed", fl(c["mean_signed"]), mn)
                    check(f"cell {hits[0]} primary", c["primary"], "1" if (order, mode) == primary_cell else "0")
                    has_ci = c["mean_signed_lo"] != "" and c["median_abs_lo"] != ""
                    check(f"cell {hits[0]} interval exists iff two plates", has_ci, g >= 2 and n > 0)
                for i, e in vals.items():
                    ek = (ro, hits[0][1] if hits else "", q, arm, nk, f, i)
                    check(f"item error {ek} present", ek in eidx, True)
                    if ek in eidx:
                        seen_e.add(ek)
                        check(f"item error {ek} value", fl(eidx[ek]["err_pct"]), e)
                if lrows is None:
                    continue
                refs = [("chain", fld("chain"))] + [(g_, fld(g_)) for (f_, g_) in (("F1", "S"), ("F2", "S"), ("F2", "F1")) if f_ == f and g_ in labels]
                for rname, rfld in refs:
                    both = [r for r in lrows if r[fld(f)] is not None and r[rfld] is not None]
                    a, b = by_item_mean(both, fld(f)), by_item_mean(both, rfld)
                    common = sorted(set(a) & set(b))
                    d = [abs(a[i]) - abs(b[i]) for i in common]
                    hits = find(pidx, ro, order, mode, (q, arm, nk, f, rname))
                    check(f"paired {ro} {order}/{mode} {arm}/{nk}/{f}/{rname} present once", len(hits), 1)
                    if len(hits) == 1:
                        p = pidx[hits[0]]
                        seen_p.add(hits[0])
                        check(f"paired {hits[0]} n_items", int(p["n_items"]), len(common))
                        check(f"paired {hits[0]} mean_diff", fl(p["mean_diff"]), mean(d) if d else None)
                        check(f"paired {hits[0]} plates", int(p["n_plates"]), len({plate_of[i] for i in common}))
    mk = [k for k in cidx if k[0] in ("M", "K")]
    check("no extra M/K cell lines", len(mk), len([k for k in seen_c if k[0] in ("M", "K")]))
    check("no extra M/K paired lines", len([k for k in pidx if k[0] in ("M", "K")]), len([k for k in seen_p if k[0] in ("M", "K")]))
    check("no extra M/K item errors", len([k for k in eidx if k[0] in ("M", "K")]), len([k for k in seen_e if k[0] in ("M", "K")]))
    return cidx, pidx


def check_D(path, labels, tables, cidx, pidx, item_errs, circular):
    drows = read_csv(path)
    head = list(drows[0].keys()) if drows else []
    if circular:
        check("density_items.csv has no prediction column when circular", [c for c in head if c.startswith("mass_g_")], [])
        check("density_items.csv status says not a result: circular", all(r["status"] == "not a result: circular" for r in drows), True)
        check("no D cell line when circular", len([k for k in cidx if k[0] == "D"]), 0)
        return
    plate_of = {r["item"]: r["plate"] for r in drows}
    use = []
    for r in drows:
        if r["status"] in ("ok", "pile: listed, not in the summary"):
            v, mt = fl(r["volume_ml"]), fl(r["mass_true_g"])
            check(f"D {r['item']} measured density", fl(r["density_measured_g_ml"]), mt / v)
            errs = {}
            for f in labels:
                src = r[f"source_{f}"]
                mass = fl(r["mass_g_S"]) if (f == "S" or src != "row") else v * tables[f][r[f"row_category_{f}"]]["d_shrunk"] if f"row_category_{f}" in r else None
                check(f"D {r['item']} {f} mass", fl(r[f"mass_g_{f}"]), mass)
                check(f"D {r['item']} {f} density", fl(r[f"density_g_ml_{f}"]), fl(r[f"mass_g_{f}"]) / v)
                errs[f] = pct(fl(r[f"mass_g_{f}"]), mt)
                check(f"D {r['item']} {f} error", fl(r[f"err_mass_pct_{f}"]), errs[f])
            check(f"D {r['item']} in_summary", r["in_summary"], "0" if r["shape_class"] == "pile" else "1")
            if r["in_summary"] == "1":
                use.append((r, errs))
    for f in labels:
        vals = {r["item"]: e[f] for r, e in use}
        hits = [k for k in cidx if k[0] == "D" and k[5] == f]
        check(f"D cell {f} present once", len(hits), 1)
        if len(hits) == 1:
            c = cidx[hits[0]]
            check(f"D cell {f} n", int(c["n_items"]), len(vals))
            check(f"D cell {f} plates", int(c["n_plates"]), len({plate_of[i] for i in vals}))
            check(f"D cell {f} median", fl(c["median_abs"]), med([abs(x) for x in vals.values()]) if vals else None)
            check(f"D cell {f} mean", fl(c["mean_signed"]), mean(list(vals.values())) if vals else None)
    for f, g in (("F1", "S"), ("F2", "S"), ("F2", "F1")):
        if f in labels and g in labels:
            a = {r["item"]: e[f] for r, e in use}
            b = {r["item"]: e[g] for r, e in use}
            d = [abs(a[i]) - abs(b[i]) for i in sorted(a)]
            hits = [k for k in pidx if k[0] == "D" and k[5] == f and k[6] == g]
            check(f"D paired {f} vs {g} present once", len(hits), 1)
            if len(hits) == 1:
                check(f"D paired {f} vs {g} mean_diff", fl(pidx[hits[0]]["mean_diff"]), mean(d) if d else None)


def check_ranges(d, labels, run, hw_paths, resid_path, volerr_path, circular):
    rows, summ = read_csv(d / "range_items.csv"), read_csv(d / "ranges.csv")
    conv = run["range_convolution"]
    volerr = [fl(r["ln_ratio"]) for r in read_csv(volerr_path) if r["arm"] == "C1" and r["sensor"] == conv["sensor"] and r["masks"] == conv["masks"]]
    resid_rows = read_csv(resid_path)
    for f in labels:
        if f == "S" or f not in hw_paths:
            continue
        hw = json.loads(Path(hw_paths[f]).read_text())["half_widths"]
        for source in ("row", "shipped rule"):
            col = hw[f"mass|{source}"]["residual_column"]
            if f != "F1":
                continue                                                                                   # residuals of another version are not in the frozen file
            R = [fl(r[col]) for r in resid_rows if r.get(col) not in ("", None)]
            check(f"convolved half-width {f}|{source}", conv["half_widths"].get(f"{f}|{source}"), conv_halfwidth(volerr, R))
    plate_of = {}
    for r in rows:
        plate_of[r["item"]] = r["plate"]
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        lo, hi = fl(r["mass_pred_g"]) * math.exp(-fl(r["h"])), fl(r["mass_pred_g"]) * math.exp(fl(r["h"]))
        check(f"range item {r['range']} {r['item']} lo", fl(r["lo"]), lo)
        check(f"range item {r['range']} {r['item']} hi", fl(r["hi"]), hi)
        ins = 1.0 if lo <= fl(r["mass_true_g"]) <= hi else 0.0
        check(f"range item {r['range']} {r['item']} inside", fl(r["inside_share"]), ins)
        groups[(r["range"], r["cell"], r["function"])][r["item"]].append(ins)
    for s in summ:
        key = (s["range"], s["cell"] if s["range"] == "E3" else "D", s["function"])
        if s["share"] == "":
            continue
        g = groups.get(key, {})
        vals = {i: mean(v) for i, v in g.items()}
        check(f"range share {key} n", int(s["n_items"]), len(vals))
        check(f"range share {key} plates", int(s["n_plates"]), len({plate_of[i] for i in vals}))
        check(f"range share {key} value", fl(s["share"]), mean(list(vals.values())) if vals else None)
        check(f"range share {key} interval iff two plates", s["share_lo"] != "", len({plate_of[i] for i in vals}) >= 2)


def check_md(d, cells, paired, labels, primary_cell, rows):
    """The numbers printed in the M and K tables of tables.md against cells.csv and paired.csv (n, plates, median, mean, paired points, intervals), and the per-scan, per-item table
    (when present) against the recomputed errors."""
    md = (d / "tables.md").read_text().splitlines()
    cidx = {(c["readout"], c["cell"], c["quantity"], c["arm"], c["name_kind"], c["function"]): c for c in cells}
    pidx = {(p["readout"], p["cell"], p["quantity"], p["arm"], p["name_kind"], p["function"], p["reference"]): p for p in paired}
    ro = q = cell = None
    n_rows = 0
    item_sec, head_cols, n_item_rows = False, None, 0
    for ln in md:
        if ln.startswith("## M, ") or ln.startswith("## K, "):
            ro = ln[3]
            rest = ln[6:]
            q = "mass" if ro == "M" else "kcal"
            q_name, _, tail = rest.partition(": ")
            cell = tail[: tail.rindex(" (")]
            item_sec = False
            continue
        if ln.startswith("## Per scan and item"):
            item_sec, ro = True, None
            continue
        if ln.startswith("## "):
            item_sec, ro = False, None
            continue
        if item_sec and ln.startswith("| ") and not ln.startswith("|---"):
            cols = [c.strip() for c in ln.strip().strip("|").split(" | ")]
            if cols[0] == "stage order":
                head_cols = cols
                continue
            cols += [""] * (len(head_cols) - len(cols))
            order, mode, scan, item = cols[:4]
            grp = [r for r in rows if (r["order"], r["mode"], r["scan"], r["item"]) == (order, mode, scan, item)]
            check(f"md item row {order}/{scan}/{item} has rows", len(grp) > 0, True)
            if grp:
                check(f"md item row {order}/{scan}/{item} chain's own", cols[6], fm(grp[0]["err_mass_pct_chain"], 1, True))
                for j, hname in enumerate(head_cols[7:]):
                    arm, f = hname.rsplit(" ", 1)
                    tr = [r for r in grp if r["arm"] == arm and r["name_kind"] == "true"]
                    check(f"md item row {order}/{scan}/{item} {hname}", cols[7 + j], fm(tr[0][f"err_mass_pct_{f}"], 1, True) if tr else "")
            n_item_rows += 1
            continue
        if ro is None or not ln.startswith("| ") or ln.startswith("| arm ") or ln.startswith("|---"):
            continue
        cols = [c.strip() for c in ln.strip().strip("|").split(" | ")]
        if len(cols) != 9:
            continue
        arm, nk, f = cols[0], cols[1].split(" ")[0], cols[2].split(" ")[0]                                    # "true (check)" -> true, "F2 (exploratory)" -> F2
        if arm.startswith("registered arm"):
            arm, nk, f = "registered arm", "chain", "chain"
        c = cidx.get((ro, cell, q, arm, nk, f))
        check(f"md row {ro} {cell} {arm}/{nk}/{f} has a cell line", c is not None, True)
        if c is None:
            continue
        n_rows += 1
        if int(c["n_items"]) == 0:
            if arm == "registered arm":
                check(f"md {ro} {cell} {arm}/{nk}/{f} says not available", "not available" in cols[5], True)
            else:
                check(f"md {ro} {cell} {arm}/{nk}/{f} prints no number", (cols[3], cols[5], cols[6]), ("0", "", ""))
            continue
        check(f"md {ro} {cell} {arm}/{nk}/{f} n", cols[3], str(int(c["n_items"])))
        check(f"md {ro} {cell} {arm}/{nk}/{f} plates", cols[4], str(int(c["n_plates"])))
        check(f"md {ro} {cell} {arm}/{nk}/{f} median", cols[5], f"{fm(fl(c['median_abs']))} {fci(fl(c['median_abs_lo']), fl(c['median_abs_hi']))}".strip())
        check(f"md {ro} {cell} {arm}/{nk}/{f} mean", cols[6], f"{fm(fl(c['mean_signed']), 1, True)} {fci(fl(c['mean_signed_lo']), fl(c['mean_signed_hi']), 1, True)}".strip())
        for col, rname in ((cols[7], "chain"), (cols[8], "S")):
            p = pidx.get((ro, cell, q, arm, nk, f, rname))
            want = "" if p is None or fl(p["mean_diff"]) is None else f"{fm(fl(p['mean_diff']), 1, True)} {fci(fl(p['mean_diff_lo']), fl(p['mean_diff_hi']), 1, True)}".strip()
            if arm == "registered arm" or (rname == "S" and f == "S") or (rname == "S" and f not in ("F1", "F2")):
                want = ""
            check(f"md {ro} {cell} {arm}/{nk}/{f} vs {rname}", col, want)
    check("md has M and K rows", n_rows > 0, True)
    return n_rows, n_item_rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", default=str(ROOT / "results" / "par_kcal" / "k8" / "rehearsal"))
    ap.add_argument("--table", default=str(ROOT / "results" / "par_kcal" / "frozen" / "table.json"))
    ap.add_argument("--table2")
    ap.add_argument("--halfwidths", default=str(ROOT / "results" / "par_kcal" / "frozen" / "halfwidths.json"))
    ap.add_argument("--halfwidths2")
    ap.add_argument("--resid", default=str(ROOT / "results" / "par_kcal" / "frozen" / "resid_true_volume.csv"))
    ap.add_argument("--volerr", default=str(ROOT / "results" / "par_kcal" / "frozen" / "vol_logerr_dev.csv"))
    a = ap.parse_args()
    d = Path(a.dir)
    run = json.loads((d / "run.json").read_text())
    rows_raw = read_csv(d / "arm_items.csv")
    labels = [c[len("mass_g_"):] for c in rows_raw[0].keys() if c.startswith("mass_g_")] if rows_raw else ["S", "F1"]
    tables = {"F1": load_table(a.table)}
    hw_paths = {"F1": a.halfwidths}
    if "F2" in labels:
        if not a.table2:
            raise SystemExit("the run has F2: give --table2 (and --halfwidths2)")
        tables["F2"], hw_paths["F2"] = load_table(a.table2), a.halfwidths2 or a.halfwidths
    circular = bool(run.get("rehearsal"))
    po = run["primary_cell"].split("stage order ")[-1]
    primary_cell = (po, "guided")
    print(f"independent check of {d}: {len(rows_raw)} arm rows, functions {labels}, table sha256 recorded {[f['table_sha256'][:12] for f in run['functions']]}")
    rows = recompute_rows(rows_raw, labels, tables)
    cells, paired, item_errs = read_csv(d / "cells.csv"), read_csv(d / "paired.csv"), read_csv(d / "item_errors.csv")
    cidx, pidx = recompute_cells(rows, labels, cells, paired, item_errs, primary_cell)
    check_D(d / "density_items.csv", labels, tables, cidx, pidx, item_errs, circular)
    check_ranges(d, labels, run, hw_paths, a.resid, a.volerr, circular)
    n_md, n_item = check_md(d, cells, paired, labels, primary_cell, rows)
    md = (d / "tables.md").read_text()
    if circular:
        check("tables.md carries the line 'not a result: circular'", "not a result: circular" in md, True)
        check("tables.md carries the rehearsal title", "rehearsal, development data, two scans of one meal" in md, True)
        check("tables.md has the per-scan, per-item table", n_item > 0, True)
    print(f"md table rows compared: {n_md} (M and K), {n_item} (per scan and item)")
    for b in BAD[:40]:
        print("MISMATCH", b)
    print(f"RESULT: {N_CHECKS} checks, {len(BAD)} mismatches")
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
