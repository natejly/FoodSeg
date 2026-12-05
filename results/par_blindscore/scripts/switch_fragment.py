"""Fills the tables of the sealed-rows fragment (par_section.md) from switch_changes.csv (written by switch_table.py).
usage (from the work directory): python results/par_blindscore/scripts/switch_fragment.py <template.md> <switch_changes.csv> <out.md>
Markers in the template: {{A03}} (one table, the four percentile definitions side by side), {{A04}}, {{A25}} (one row per changed leaf).
Every row listed has the sealed scorer's value equal to the official value (asserted); numbers are shown with 7 significant digits,
the CSV holds them with 10.
"""
import csv
import sys

tmpl, src, out = sys.argv[1:4]
rows = list(csv.DictReader(open(src)))
leaf_rows = [r for r in rows if r["kind"] == "official leaf"]
for r in leaf_rows:
    assert r["default_vs_official"] == "EXACT" and r["official"] == r["default"], r


def f7(s):
    try:
        v = float(s)
    except ValueError:
        return s
    return f"{v:.7g}"


def table_a03():
    methods = [("lower", "A03", "--pct-method lower"), ("higher", "A03", "--pct-method higher"),
               ("nearest", "A03", "--pct-method nearest"), ("midpoint", "A03", "--pct-method midpoint")]
    by = {}
    for name, reg, sw in methods:
        for r in leaf_rows:
            if r["register"] == reg and r["switch"] == sw:
                by.setdefault(r["quantity"], {})["official"] = r["official"]
                by.setdefault(r["quantity"], {})[name] = r["alternative"]
    L = ["| 90th percentile of the strict APE | sealed scorer = official (linear) | ALTERNATIVE lower | ALTERNATIVE higher | ALTERNATIVE nearest | ALTERNATIVE midpoint |",
         "|---|---|---|---|---|---|"]
    for q in sorted(by):
        d = by[q]
        L.append(f"| {q.replace('abs ', '').replace(' p90_ape', '')} | {f7(d['official'])} | {f7(d['lower'])} | {f7(d['higher'])} | {f7(d['nearest'])} | {f7(d['midpoint'])} |")
    return "\n".join(L)


def table_single(reg):
    L = ["| quantity | sealed scorer = official | ALTERNATIVE |", "|---|---|---|"]
    for r in leaf_rows:
        if r["register"] == reg:
            L.append(f"| {r['quantity']} | {f7(r['official'])} | {f7(r['alternative'])} |")
    return "\n".join(L), sum(1 for r in leaf_rows if r["register"] == reg)


text = open(tmpl).read()
a04, n04 = table_single("A04")
a25, n25 = table_single("A25")
text = text.replace("{{A03}}", table_a03()).replace("{{A04}}", a04).replace("{{A25}}", a25)
assert "{{" not in text
open(out, "w").write(text)
print(f"fragment written: {out}; A04 rows {n04}, A25 rows {n25}")
