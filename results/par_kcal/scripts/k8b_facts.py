"""PAR/kcal stage K8b: the numbers that the report of this stage quotes, read from the files of the new rehearsals (standard library only; run with
`run_py.sh scripti results/par_kcal/scripts/k8b_facts.py`).  Writes results/par_kcal/k8/facts_b.json and facts_b.txt: per scan and item of the primary stage order (masks first) the signed mass error in
percent of the weighed mass, true name, of the chain's own value, S, F1 and F2 on the arms gate, e1, e2, e3, e4 (rehearsal_v2) and e1s to e4s (rehearsal_a9_v2), the primary-cell M lines, the
number of tests and the counts of the independent checks.  Nothing here is computed except reading and rounding to one decimal."""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
K8 = ROOT / "results" / "par_kcal" / "k8"


def rd(p):
    lines = [ln for ln in Path(p).read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    return list(csv.DictReader(lines))


def r1(x):
    return None if x in ("", None) else round(float(x), 1)


def per_item(folder, arms):
    rows = [r for r in rd(K8 / folder / "arm_items.csv") if r["order"] == "masks-first" and r["name_kind"] == "true" and r["arm"] in arms]
    out = {}
    for r in rows:
        key = f"{r['mode']} scan {r['scan']} item {r['item']} ({r['name']}); chain's name {None}"
        out.setdefault(f"{r['mode']} | {r['scan']} | {r['item']} | {r['name']}", {"chain_name": r["chain_name"], "chain_own_err_pct": r1(r["err_mass_pct_chain"])})[r["arm"]] = {
            f: r1(r[f"err_mass_pct_{f}"]) for f in ("S", "F1", "F2") if f"err_mass_pct_{f}" in r} | {"F2_step": r.get("resolve_step_F2", ""), "F2_row": r.get("row_name_F2", "")}
    return out


def primary_cell(folder):
    out = {}
    for c in rd(K8 / folder / "cells.csv"):
        if c["readout"] == "M" and c["primary"] == "1" and c["name_kind"] in ("true", "chain"):
            out[f"{c['arm']} | {c['name_kind']} | {c['function']}"] = {"n_items": c["n_items"], "median_abs": r1(c["median_abs"]), "mean_signed": r1(c["mean_signed"])}
        if c["readout"] == "M" and c["primary"] == "1" and c["arm"] == "registered arm":
            out["chain's own"] = {"n_items": c["n_items"], "median_abs": r1(c["median_abs"]), "mean_signed": r1(c["mean_signed"])}
    return out


def last(path, key):
    for ln in reversed(Path(path).read_text().splitlines()):
        if key in ln:
            return ln.strip()
    return None


def indep_results(path):
    """{folder name: its RESULT line} of the combined output of k8_indep_b.py (one block per folder)."""
    out, cur = {}, None
    for ln in Path(path).read_text().splitlines():
        m = re.match(r"independent check B of (\S+):", ln)
        if m:
            cur = Path(m.group(1)).name
        elif ln.startswith("RESULT:") and cur:
            out[cur] = ln.strip()
    return out


def gate_pass(g):
    return json.loads((K8 / "gates_b.json").read_text())[g]["all_equal"]


def main():
    facts = {"rehearsal_v2_masks_first_true_name_signed_mass_error_pct": per_item("rehearsal_v2", {"gate", "e1", "e2", "e3", "e4"}),
             "rehearsal_a9_v2_masks_first_true_name_signed_mass_error_pct": per_item("rehearsal_a9_v2", {"gate", "e1", "e2", "e3", "e4", "e1s", "e2s", "e3s", "e4s"}),
             "rehearsal_v2_primary_cell_M": primary_cell("rehearsal_v2"), "rehearsal_a9_v2_primary_cell_M": primary_cell("rehearsal_a9_v2"),
             "pytest": last(K8 / "pytest_k8b.txt", " passed"),
             "independent_check_b": indep_results(K8 / "indep_check_b.txt"), "gates_b": {g: gate_pass(g) for g in ("G1", "G2", "G3", "G4")}}
    (K8 / "facts_b.json").write_text(json.dumps(facts, indent=1) + "\n")
    L = []
    for title, key, arms in (("rehearsal_v2 (registered rehearsal inputs, F2 = version 2)", "rehearsal_v2_masks_first_true_name_signed_mass_error_pct", ("gate", "e1", "e2", "e3", "e4")),
                             ("rehearsal_a9_v2 (A9 rehearsal files, arm file, F2 = version 2)", "rehearsal_a9_v2_masks_first_true_name_signed_mass_error_pct", ("gate", "e1", "e3", "e4", "e1s", "e2s", "e3s", "e4s"))):
        L += [f"## {title}: stage order masks-first, true name, signed mass error % (S / F1 / F2), the chain's own error first", ""]
        for k, v in facts[key].items():
            L.append(f"- {k}: chain's name {v['chain_name']!r}, chain's own {v['chain_own_err_pct']:+.1f}" if v["chain_own_err_pct"] is not None else f"- {k}: chain's name {v['chain_name']!r}")
            for a in arms:
                if a in v:
                    e = v[a]
                    L.append(f"    - {a}: " + " / ".join("n/a" if e.get(f) is None else f"{e[f]:+.1f}" for f in ("S", "F1", "F2")) + (f"   (F2 row {e['F2_row']!r}, step {e['F2_step']})" if e.get("F2_row") else "   (F2: shipped rule)"))
        L.append("")
    (K8 / "facts_b.txt").write_text("\n".join(L) + "\n")
    print("\n".join(L)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
