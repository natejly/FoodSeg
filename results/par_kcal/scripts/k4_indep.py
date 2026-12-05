#!/usr/bin/env python3
"""Stage K4: independent check of the scorer's outputs.  Standard library only; no import of any module of the pipeline.

Recomputes, from the OUTPUT ITEM FILES alone (h1_objects.csv, h3_items.csv, h2_objects.csv), every n, number of families, median, mean, 90th percentile and signed median of the
cells of h1_cells.csv and h3_cells.csv, the paired points of h3_paired.csv, the n_covered and share of h4_coverage.csv (the pipeline-volume half-widths are recomputed here
from the frozen volume log-errors and the frozen residuals), the H2 rows and counts, and the endpoints.  Tolerance 1e-9 (scaled by max(1, |value|)); the bootstrap intervals
are not recomputed (they need numpy's generator); n is compared exactly.  Usable on the dry-run outputs and on the real outputs.

Run:  run_py.sh scripti results/par_kcal/scripts/k4_indep.py [--out DIR]      (default: results/par_kcal/heldout)
Exit status 0 when there are no mismatches.
"""
import argparse
import csv
import json
import math
import statistics
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOL = 1e-9
MIN_FAM = 5
H1_MEASURES = {"mass": ("mass_fn", "mass_g"), "kcal100_e0": ("kcal100_e0", "kcal100_own"), "kcal100_e1": ("kcal100_e1", "kcal100_own"),
               "kcal_e0": ("kcal_e0", "kcal"), "kcal_e1": ("kcal_e1", "kcal")}
H1_APE = {"mass": ("mass_fn", "mass_g", "mass"), "k100e0": ("kcal100_e0", "kcal100_own", "k100e0"), "k100e1": ("kcal100_e1", "kcal100_own", "k100e1"),
          "kcale0": ("kcal_e0", "kcal", "kcale0"), "kcale1": ("kcal_e1", "kcal", "kcale1")}
H3_Q = {"volume": ("vol_ml", "true_vol_ml"), "mass": ("mass_g", "mass_true"), "kcal_e0": ("kcal_e0", "kcal_true"), "kcal_e1": ("kcal_e1", "kcal_true")}
H4_Q = {"mass": ("mass_fn", "mass_g", "mass_g", "mass_true"), "kcal_e0": ("kcal_e0", "kcal", "kcal_e0", "kcal_true"), "kcal_e1": ("kcal_e1", "kcal", "kcal_e1", "kcal_true")}
STATS = ("median_ape", "mean_ape", "p90_ape", "median_signed")
EDGE = [0]                                   # coverage items on the range boundary (see main)


class Counter:
    def __init__(self):
        self.checks, self.bad = 0, []

    def eq(self, what, a, b, tol=TOL):
        self.checks += 1
        if a is None or b is None:
            ok = a is None and b is None
        elif isinstance(a, str) or isinstance(b, str):
            ok = str(a) == str(b)
        else:
            ok = abs(a - b) <= tol * max(1.0, abs(b))
        if not ok:
            self.bad.append(f"{what}: output {a!r} against recomputed {b!r}")


def read_csv(path):
    with open(path, newline="") as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    return list(csv.DictReader(lines))


def num(s):
    s = (s or "").strip()
    return float(s) if s != "" else None


def pct(xs, q):
    xs = sorted(xs)
    pos = q * (len(xs) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def valid(p, t):
    return p is not None and t is not None and math.isfinite(p) and math.isfinite(t) and t > 0


def ape(p, t):
    return 100.0 * abs(p / t - 1.0)


def sgn(p, t):
    return 100.0 * (p / t - 1.0)


def stat_block(pairs):
    """pairs: [(pred, truth, family)] of the valid items -> n, n_fam and the four statistics."""
    a = [ape(p, t) for p, t, _ in pairs]
    s = [sgn(p, t) for p, t, _ in pairs]
    return {"n": len(pairs), "n_fam": len({f for _, _, f in pairs}), "median_ape": statistics.median(a), "mean_ape": math.fsum(a) / len(a), "p90_ape": pct(a, 0.9),
            "median_signed": statistics.median(s)}


def line_ok(row, line):
    return line == "with_suspect" or str(row["mass_suspect"]) in ("0", "")


def check_cells(C, name, cells, items, groupcol, keyf, quantities, extra_filter):
    """cells: rows of a cell file; items: rows of the item file; keyf(cell) -> filter dict on item columns; quantities: cell quantity or measure -> (pred col, truth col)."""
    for c in cells:
        members = set(c["group"].split("+"))
        pc, tc = quantities[c["quantity"] if "quantity" in c else c["measure"]]
        pairs = []
        for r in items:
            if r[groupcol] not in members or not line_ok(r, c["line"]) or not extra_filter(c, r):
                continue
            p, t = num(r[pc]), num(r[tc])
            if valid(p, t):
                pairs.append((p, t, r["family"]))
        tag = f"{name} {c['group']}|{c['line']}|{c.get('kind', '')}|{c.get('masks', '')}|{c.get('sensor', '')}|{c.get('arm', '')}|{c.get('quantity', c.get('measure'))}"
        if not pairs:
            C.checks += 1
            C.bad.append(f"{tag}: the output has a cell but no valid item remains")
            continue
        mine = stat_block(pairs)
        C.eq(tag + " n", int(float(c["n"])), mine["n"], 0)
        C.eq(tag + " n_fam", int(float(c["n_fam"])), mine["n_fam"], 0)
        C.eq(tag + " assessed", c["assessed"].startswith("yes"), mine["n_fam"] >= MIN_FAM)
        for s in STATS:
            C.eq(f"{tag} {s}", num(c[s]), mine[s])


def conv_halfwidth(L, R, level="0.8"):
    """The ceil((N + 1) x level)-th smallest of |l + r| over all N = len(L) x len(R) pairs (exact rational arithmetic for the index)."""
    vals = sorted(abs(l + r) for l in L for r in R)
    n = len(vals)
    k = math.ceil((n + 1) * Fraction(level))
    return math.inf if k > n else vals[k - 1]


def load_frozen(root):
    fr = root / "results" / "par_kcal" / "frozen"
    hw = json.loads((fr / "halfwidths.json").read_text())
    table = json.loads((fr / "table.json").read_text())
    cols, text = {}, set()
    for r in read_csv(fr / "resid_true_volume.csv"):
        for c, v in r.items():
            if v in ("", None) or c in text:
                continue
            try:
                cols.setdefault(c, []).append(float(v))
            except ValueError:
                text.add(c)
    resid = {c: v for c, v in cols.items() if c not in text}
    L = {}
    for r in read_csv(fr / "vol_logerr_dev.csv"):
        L.setdefault((r["arm"], r["sensor"], r["masks"]), []).append(float(r["ln_ratio"]))
    return hw, table, resid, L


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "results" / "par_kcal" / "heldout"))
    ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args()
    out, root = Path(a.out), Path(a.root)
    C = Counter()
    hw, table, resid, Lmap = load_frozen(root)
    h1o, h1c = read_csv(out / "h1_objects.csv"), read_csv(out / "h1_cells.csv")
    h3i, h3c, h3p = read_csv(out / "h3_items.csv"), read_csv(out / "h3_cells.csv"), read_csv(out / "h3_paired.csv")
    h4, h2o = read_csv(out / "h4_coverage.csv"), read_csv(out / "h2_objects.csv")
    h2s, ep = json.loads((out / "h2_summary.json").read_text()), json.loads((out / "endpoints.json").read_text())
    # ---- H1 objects: the APE columns from the prediction and truth columns
    for r in h1o:
        for tag, (pc, tc, _) in H1_APE.items():
            p, t = num(r[pc]), num(r[tc])
            ea, es = num(r[f"{tag}_ape"]), num(r[f"{tag}_signed"])
            if valid(p, t):
                C.eq(f"h1 object {r['id']} {tag}_ape", ea, ape(p, t))
                C.eq(f"h1 object {r['id']} {tag}_signed", es, sgn(p, t))
            else:
                C.eq(f"h1 object {r['id']} {tag}_ape empty", ea, None)
    # ---- H1 cells
    check_cells(C, "h1", h1c, h1o, "group", None, H1_MEASURES, lambda c, r: c["kind"] == "all" or r["kind"] == c["kind"])
    # ---- H3 cells
    check_cells(C, "h3", h3c, h3i, "group", None, H3_Q, lambda c, r: r["masks"] == c["masks"] and r["sensor"] == c["sensor"] and r["arm"] == c["arm"])
    # ---- H3 paired points
    by = {}
    for r in h3i:
        by[(r["group"], r["scene"], r["object"], r["item_id"], r["masks"], r["sensor"], r["arm"])] = r
    for c in h3p:
        members = set(c["group"].split("+"))
        pc, tc = {"mass": ("mass_g", "mass_true"), "kcal_e0": ("kcal_e0", "kcal_true")}[c["quantity"]]
        da, db, fam = [], [], set()
        for (g, sc, ob, it, ma, se, arm), r in sorted(by.items()):
            if arm != "C1" or g not in members or ma != c["masks"] or se != c["sensor"] or not line_ok(r, c["line"]):
                continue
            q = by.get((g, sc, ob, it, ma, se, "R0"))
            if q is None:
                continue
            pa, ta, pb, tb = num(r[pc]), num(r[tc]), num(q[pc]), num(q[tc])
            if valid(pa, ta) and valid(pb, tb):
                da.append(ape(pa, ta))
                db.append(ape(pb, tb))
                fam.add(r["family"])
        tag = f"h3 paired {c['group']}|{c['line']}|{c['masks']}|{c['sensor']}|{c['quantity']}"
        C.eq(tag + " n", int(float(c["n"])), len(da), 0)
        C.eq(tag + " n_fam", int(float(c["n_fam"])), len(fam), 0)
        if da:
            C.eq(tag + " median_ape_A", num(c["median_ape_A"]), statistics.median(da))
            C.eq(tag + " median_ape_B", num(c["median_ape_B"]), statistics.median(db))
            C.eq(tag + " diff_of_medians", num(c["diff_of_medians"]), statistics.median(da) - statistics.median(db))
            C.eq(tag + " median_of_diffs", num(c["median_of_diffs"]), statistics.median([x - y for x, y in zip(da, db)]))
        want = "not assessed" if len(fam) < MIN_FAM else c["rule_word"]
        C.eq(tag + " word", c["word"].split(" (")[0], want)
    # ---- H4 coverage
    conv_cache = {}
    for c in h4:
        members = set(c["group"].split("+"))
        pairs = []
        tag = f"h4 {c['group']}|{c['line']}|{c['basis']}|{c['quantity']}"
        if c["basis"] == "true volume":
            pc, tc, _, _ = H4_Q[c["quantity"]]
            src = h1o
            h_row = num(c["h"])
            if h_row is None:
                C.checks += 1
                C.bad.append(f"{tag}: mixed density sources in one cell, the half-width cannot be recomputed here")
                continue
            C.eq(tag + " h against halfwidths.json", h_row, hw["half_widths"][f"{c['quantity']}|{c['source']}"]["h"])
            for r in src:
                if r["group"] in members and line_ok(r, c["line"]):
                    p, t = num(r[pc]), num(r[tc])
                    if valid(p, t):
                        pairs.append((p, t, r["family"], h_row))
        else:
            sensor = c["basis"].split()[-1]
            _, _, pc, tc = H4_Q[c["quantity"]]
            key = (sensor, c["quantity"], c["source"])
            if key not in conv_cache:
                col = hw["half_widths"][f"{c['quantity']}|{c['source']}"]["residual_column"]
                conv_cache[key] = conv_halfwidth(Lmap[("C1", sensor, "gt")], resid[col])
            h_row = num(c["h"])
            C.eq(tag + " convolved half-width", h_row, conv_cache[key])
            for r in h3i:
                if r["group"] in members and r["arm"] == "C1" and r["masks"] == "gt" and r["sensor"] == sensor and line_ok(r, c["line"]):
                    p, t = num(r[pc]), num(r[tc])
                    if valid(p, t):
                        pairs.append((p, t, r["family"], conv_cache[key]))
        # an item whose |ln(pred / true)| equals the half-width to 1e-9 sits ON the boundary (in a dry run the half-width is one of these very objects' residuals): the
        # printed 12 digits cannot decide it, so either outcome is accepted and the number of such items is reported
        dist = [abs(math.log(p / t)) - h for p, t, _, h in pairs]
        sure = sum(1 for d in dist if d < -1e-9)
        edge = sum(1 for d in dist if abs(d) <= 1e-9)
        EDGE[0] += edge
        C.eq(tag + " n", int(float(c["n"])), len(pairs), 0)
        n_cov = int(float(c["n_covered"]))
        C.checks += 1
        if not sure <= n_cov <= sure + edge:
            C.bad.append(f"{tag} n_covered: output {n_cov} outside the recomputed range [{sure}, {sure + edge}]")
        if pairs:
            C.checks += 1
            if abs(num(c["share"]) - n_cov / len(pairs)) > TOL:
                C.bad.append(f"{tag} share: output {c['share']} against n_covered / n = {n_cov / len(pairs)}")
            C.eq(tag + " n_fam", int(float(c["n_fam"])), len({f for _, _, f, _ in pairs}), 0)
    # ---- H2: rows and objects
    t2, s2 = h2s["frozen_t2"], h2s["frozen_s2"]
    C.eq("h2 frozen t2 equals table.json", t2, table["t2"])
    C.eq("h2 frozen s2 equals table.json", s2, table["s2"])
    for r in h2o:
        n = num(r["n_rows"])
        tag = f"h2 {r['id']}"
        C.eq(tag + " w", num(r["w"]), n * t2 / (n * t2 + s2))
        C.eq(tag + " d_shrunk", num(r["d_shrunk"]), num(r["d_s_row"]) * math.exp(num(r["w"]) * num(r["m"])))
        C.eq(tag + " mass_dsh", num(r["mass_dsh"]), num(r["volume_ml"]) * num(r["d_shrunk"]))
        C.eq(tag + " mass_d", num(r["mass_d"]), num(r["volume_ml"]) * num(r["d_row"]))
        for m in ("dsh", "d", "s"):
            C.eq(tag + f" ape_{m}", num(r[f"ape_{m}"]), ape(num(r[f"mass_{m}"]), num(r["mass_g"])))
        C.eq(tag + " diff_dsh_minus_s", num(r["diff_dsh_minus_s"]), num(r["ape_dsh"]) - num(r["ape_s"]))
        C.eq(tag + " diff_d_minus_s", num(r["diff_d_minus_s"]), num(r["ape_d"]) - num(r["ape_s"]))
        C.eq(tag + " improves_dsh", int(float(r["improves_dsh"])), int(num(r["diff_dsh_minus_s"]) < 0), 0)
        C.eq(tag + " improves_d", int(float(r["improves_d"])), int(num(r["diff_d_minus_s"]) < 0), 0)
    for line, v in h2s.get("lines", {}).items():
        sel = [r for r in h2o if line == "with_suspect" or str(r["mass_suspect"]) in ("0", "")]
        C.eq(f"h2 {line} n_objects", v["n_objects"], len(sel), 0)
        C.eq(f"h2 {line} n_improve_dsh", v["n_improve_dsh"], sum(num(r["diff_dsh_minus_s"]) < 0 for r in sel), 0)
        C.eq(f"h2 {line} n_improve_d", v["n_improve_d"], sum(num(r["diff_d_minus_s"]) < 0 for r in sel), 0)
        for m in ("dsh", "d", "s"):
            C.eq(f"h2 {line} median_ape {m}", v["median_ape"][m], statistics.median([num(r[f"ape_{m}"]) for r in sel]))
    # ---- endpoints against the cell files
    p1 = ep["P1"]["cell"]
    if p1:
        row = [c for c in h1c if c["line"] == "primary" and c["kind"] == "all" and c["measure"] == "mass" and c["group"] == ep["P1"]["what"].split(", ")[1]]
        C.eq("endpoint P1 median_ape against h1_cells.csv", p1["median_ape"], num(row[0]["median_ape"]) if row else None)
    for s, cell in ep["P2"]["cells"].items():
        row = [c for c in h3c if c["line"] == "primary" and c["masks"] == "gt" and c["sensor"] == s and c["arm"] == "C1" and c["quantity"] == "kcal_e0"
               and c["group"] == ep["P2"]["what"].split(", ")[2]]
        if cell:
            C.eq(f"endpoint P2 {s} median_ape against h3_cells.csv", cell["median_ape"], num(row[0]["median_ape"]) if row else None)
    p3 = ep["P3"]["cell"]
    if p3:
        row = [c for c in h4 if c["line"] == "primary" and c["basis"] == "true volume" and c["quantity"] == "mass" and c["group"] == ep["P3"]["what"].split(", ")[1]]
        C.eq("endpoint P3 share against h4_coverage.csv", p3["share"], num(row[0]["share"]) if row else None)
    print(f"independent check of {out}: {C.checks} checks, {len(C.bad)} mismatches ({EDGE[0]} coverage item(s) on the range boundary to 1e-9, either outcome accepted)")
    for b in C.bad[:40]:
        print("MISMATCH", b)
    return 0 if not C.bad else 1


if __name__ == "__main__":
    sys.exit(main())
