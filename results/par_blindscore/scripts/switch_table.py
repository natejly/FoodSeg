"""Switch table of a row set: for every alternative reading of the ambiguity register that has a switch, score the same roots again
and list every number or label of the OFFICIAL summary that the alternative changes, next to the value of the committed default
(= the official value where the two agree), plus the changes in the blind quantities that the official main summary does not carry
(the S1 / S2 / S9 rows, which the published tables report, and the secondary rows).  One line per alternative says whether a
hypothesis label, a harm flag or the ship decision changes.
usage (from the work directory):
  python results/par_blindscore/scripts/switch_table.py <scratch dir> --rows <main rows> [--variant-rows <dir> ...] [--s9-rows <dir>] \
      --official <main summary.json> --mc <mc_spread.json> --set-name SEALED [--workers 6]
writes <scratch>/switch_table.md and <scratch>/switch_changes.csv (one row per changed leaf) and the scorer outputs <scratch>/NN/blind.json.
Register entries without a switch (A02, A07, A08, A12, A13 to A15, A17 to A20, A22, A24, A26, A27) and the seed (A18) are not run here;
A21 (masks-first rows) needs the family-M root.
"""
import argparse
import concurrent.futures as cf
import contextlib
import csv
import io
import json
import math
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "pipeline", "eval"))
import par_blindscore as pb  # noqa: E402
import par_blindscore_compare as pc  # noqa: E402

ALTS = [   # (register id, alternative reading, command line, Cfg keywords)
    ("A01", "missed share pooled over items (default: mean over scenes)", ["--missed-share-basis", "items"], dict(missed_share_basis="items")),
    ("A03", "90th percentile, lower", ["--pct-method", "lower"], dict(pct_method="lower")),
    ("A03", "90th percentile, higher", ["--pct-method", "higher"], dict(pct_method="higher")),
    ("A03", "90th percentile, nearest", ["--pct-method", "nearest"], dict(pct_method="nearest")),
    ("A03", "90th percentile, midpoint", ["--pct-method", "midpoint"], dict(pct_method="midpoint")),
    ("A04", "RNRI as the mean of per-scene shares (default: pooled over items)", ["--rnri-basis", "scenes"], dict(rnri_basis="scenes")),
    ("A05", "norm_name collapses blanks", ["--name-norm", "collapse"], dict(name_norm="collapse")),
    ("A05", "exact flag as published (default: recomputed)", ["--exact-source", "published"], dict(exact_source="published")),
    ("A06", "NOT SUPPORTED wins when U < 0 and L > -2.0 both hold", ["--label-precedence", "not_supported"], dict(label_precedence="not_supported")),
    ("A09", "clusters of found-only statistics: scenes holding a unit (default: all scenes)", ["--found-only-clusters", "nonempty"], dict(found_only_clusters="nonempty")),
    ("A10", "per-item kcal APE on the kcal population (default: all non-suspect items)", ["--item-kcal-scope", "kcal_pop"], dict(item_kcal_scope="kcal_pop")),
    ("A11", "any_mass_suspect = OR of the item flags (default: published column)", ["--mass-suspect-source", "items"], dict(mass_suspect_source="items")),
    ("A16", "ties within 1e-9 (default: strict comparisons)", ["--tie-tolerance", "1e-9"], dict(tie_tol=1e-9)),
    ("A23", "published ape, signed and k_ape columns (default: recomputed)", ["--item-values", "published"], dict(item_values="published")),
    ("A25", "clusters of an item subset: every scene (default: scenes with items)", ["--subset-clusters", "all_scenes"], dict(subset_clusters="all_scenes")),
    ("A28", "S4: a scene with unset mesh_in_old_pool is left out (default: it qualifies)", ["--s4-unknown", "exclude"], dict(s4_unknown="exclude")),
]
LABEL_ROWS = ("label", "flags", "criterion", "ships")      # compare rows that are hypothesis labels, harm flags or the ship decision


def run_job(job):
    k, base_args, extra_args, out, rows, cfg_kw = job
    d = f"{out}/{k:02d}"
    with contextlib.redirect_stdout(io.StringIO()):
        rc = pb.main(base_args + ["--out", d] + extra_args)
    c9 = pc.c9_records(rows, 0, 10000, cfg_kw)
    return k, rc, d, c9


def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str) or a is None or b is None:
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if math.isnan(a) and math.isnan(b):
            return True
        return abs(a - b) <= 1e-12 * max(1.0, abs(a))
    return a == b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--rows", required=True)
    ap.add_argument("--variant-rows", action="append", default=[])
    ap.add_argument("--s9-rows", default=None)
    ap.add_argument("--official", required=True)
    ap.add_argument("--mc", required=True)
    ap.add_argument("--set-name", default="SEALED")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with open(a.official) as fh:
        off = json.load(fh)
    with open(a.mc) as fh:
        spread = json.load(fh)["spread"]
    base_args = ["--rows", a.rows]
    for v in a.variant_rows:
        base_args += ["--variant-rows", v]
    if a.s9_rows:
        base_args += ["--s9-rows", a.s9_rows]
    jobs = [(0, base_args, [], a.out, a.rows, {})] + [(k + 1, base_args, cli, a.out, a.rows, kw) for k, (_, _, cli, kw) in enumerate(ALTS)]
    res = {}
    with cf.ProcessPoolExecutor(max_workers=a.workers) as ex:
        for k, rc, d, c9 in ex.map(run_job, jobs):
            assert rc == 0, (k, rc)
            with open(d + "/blind.json") as fh:
                res[k] = (json.load(fh), c9)
    cmp0 = pc.run_compare(off, res[0][0], spread, res[0][1])
    base_rows = {r[0]: r for r in cmp0.rows}
    assert len(base_rows) == len(cmp0.rows), "compare labels are not unique"
    recs0 = {r["quantity_id"]: r for r in res[0][0]["records"]}
    FIELDS = ("value", "ci_low", "ci_high", "p_boot")
    md, csv_rows, summary = [], [], []
    for k, (rid, reading, cli, _) in enumerate(ALTS, start=1):
        blind_k, c9_k = res[k]
        cmpk = pc.run_compare(off, blind_k, spread, c9_k)
        rows_k = {r[0]: r for r in cmpk.rows}
        assert set(rows_k) == set(base_rows)
        changed = [(lab, base_rows[lab][1], base_rows[lab][2], rows_k[lab][2], base_rows[lab][4], rows_k[lab][4])
                   for lab in base_rows if not same(base_rows[lab][2], rows_k[lab][2])]
        verdict_changes = [c for c in changed if c[0].rsplit(" ", 1)[-1] in LABEL_ROWS or "criterion" in c[0] or c[0] == "ships"]
        # blind quantities outside the official main summary
        recs_k = {r["quantity_id"]: r for r in blind_k["records"]}
        other = []
        for q, r in recs_k.items():
            r0 = recs0.get(q)
            for f in FIELDS:
                if r.get(f) is None and (r0 is None or r0.get(f) is None):
                    continue
                if r0 is None or not same(r0.get(f), r.get(f)):
                    if (q, f) not in cmpk.used:
                        other.append((q, f, None if r0 is None else r0.get(f), r.get(f), r["section"]))
        s129 = [o for o in other if o[4].startswith(("5 S1", "5 S2", "5 S9"))]
        summary.append((rid, reading, cli, len(changed), verdict_changes, len(other), s129))
        for lab, offv, dv, av, v0, vk in changed:
            csv_rows.append([rid, " ".join(cli), "official leaf", lab, pc.fmt(offv), pc.fmt(dv), pc.fmt(av), v0, vk])
        for q, f, dv, av, sec in other:
            csv_rows.append([rid, " ".join(cli), "blind quantity (not an official main-summary leaf)", f"{q} [{f}]", "", pc.fmt(dv), pc.fmt(av), "", ""])
        md.append((rid, reading, cli, changed, verdict_changes, other, s129))
    n_leaves = len(base_rows)
    L = [f"# Switch table, {a.set_name} rows", "",
         f"Scorer sha256 `{res[0][0]['meta']['script_sha256'][:16]}`; default run: {len(res[0][0]['records'])} records; "
         f"official leaves compared per run: {n_leaves} (the main summary, `{os.path.basename(a.official)}`). "
         f"Each alternative below is one run with the named switch and every other switch at its default.", "",
         "| register | alternative reading | official leaves changed | hypothesis label / harm flag / ship decision | other blind quantities changed |",
         "|---|---|---|---|---|"]
    for rid, reading, cli, nch, vch, nother, s129 in summary:
        v = "none changes" if not vch else "CHANGES: " + "; ".join(f"{c[0]}: {pc.fmt(c[2])} -> {pc.fmt(c[3])}" for c in vch)
        L.append(f"| {rid} | {reading} (`{' '.join(cli)}`) | {nch} | {v} | {nother} |")
    L += ["", "## Every official leaf that an alternative reading changes", ""]
    for rid, reading, cli, changed, vch, other, s129 in md:
        if not changed:
            continue
        L += [f"### {rid}: {reading}", "", "| quantity | official | default (committed scorer) | alternative | default vs official | alternative vs official |", "|---|---|---|---|---|---|"]
        for lab, offv, dv, av, v0, vk in changed:
            L.append(f"| {lab} | {pc.fmt(offv)} | {pc.fmt(dv)} | {pc.fmt(av)} | {v0} | {vk} |")
        L.append("")
    L += ["## Blind quantities outside the official main summary that an alternative reading changes (S1 / S2 / S9 rows listed, others counted)", ""]
    for rid, reading, cli, changed, vch, other, s129 in md:
        if not other:
            continue
        L += [f"### {rid}: {reading}: {len(other)} changed", ""]
        if s129:
            L += ["| quantity | field | default | alternative |", "|---|---|---|---|"] + [f"| {q} | {f} | {pc.fmt(dv)} | {pc.fmt(av)} |" for q, f, dv, av, sec in s129] + [""]
        by = {}
        for q, f, dv, av, sec in other:
            if (q, f, dv, av, sec) not in s129:
                by[sec] = by.get(sec, 0) + 1
        if by:
            L += ["other sections (number of changed fields): " + ", ".join(f"{s}: {n}" for s, n in sorted(by.items())), ""]
    with open(os.path.join(a.out, "switch_table.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    with open(os.path.join(a.out, "switch_changes.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["register", "switch", "kind", "quantity", "official", "default", "alternative", "default_vs_official", "alternative_vs_official"])
        w.writerows(csv_rows)
    for rid, reading, cli, nch, vch, nother, s129 in summary:
        print(f"{rid} {' '.join(cli):38s} leaves changed {nch:4d} verdict changes {len(vch)} other quantities changed {nother}", flush=True)


if __name__ == "__main__":
    main()
