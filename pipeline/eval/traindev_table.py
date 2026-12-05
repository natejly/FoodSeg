"""Tables of the TRAIN DEV run (track MAIN/traindev; docs/TRAIN_DEV_TABLE.md): the frozen scorer's own numbers (summary.json, imported statistics only) next to the numbers the scorer does not produce (per-item MASS error
from the per-item calorie inputs, splits by recipe / stratum / layout / mesh origin / family, automatic versus family M per arm, the other development sets beside this one).  CPU, local, no GT.  A thin layer over
`eval.valdev_table` (imported unchanged: the statistics, the splits, the renderers); only the labels, the item-level mesh-origin join and the comparison sets differ.

    python -m eval.traindev_table tables --rows DIR --kcal kcal_inputs.csv --out OUT [--famm famm_dev.json] [--scene-table scene_table.tsv] [--item-table item_table.tsv]
                                          [--compare "VAL (95)=results/frozen/val" --compare "DEV (21)=results/frozen/dev"] [--label TRAIN] [--boot 10000]

Statistics are the frozen scorer's, IMPORTED (eval.frozen_score.boot1 / boot2): scene-clustered percentile bootstrap, B = 10 000, np.random.default_rng(0) afresh per statistic; differences are arm of the claim
minus comparator; negative APE = better; paired by (scene, item).  Nothing is adjusted and nothing is labelled: this is a DEVELOPMENT set.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from eval import frozen_score as FS
from eval import valdev_table as VT


def join_item_fields(items: list[dict], table: Path, fields: tuple[str, ...] = ("mesh_origin",)) -> None:
    """Add item-level fields of `item_table.tsv` (columns scene, item, mesh_origin, ...) to the item rows IN PLACE, keyed by (scene, item id); a row without an entry is an error."""
    tab = {(r["scene"], int(r["item"])): r for r in csv.DictReader(open(table), delimiter="\t")}
    for r in items:
        k = (r["scene"], int(float(r["gid"])))
        if k not in tab:
            raise SystemExit(f"FATAL: item {k[0]}:{k[1]} is not in the item table {table}")
        for f in fields:
            r[f] = tab[k][f]


def cmp_md(sets: list[tuple[str, dict]], arms: tuple[str, ...]) -> str:
    """Arms and paired differences against BASE of several development sets side by side (the summaries of the frozen scorer)."""
    L = ["| arm | set | scenes | items | median APE % | median signed % | RNRI exact % | RNRI price % | per-plate kcal APE % | per-plate kcal signed % |", "|---|---|---|---|---|---|---|---|---|---|"]
    for a in arms:
        for tag, S in sets:
            x = S["absolute"].get(a)
            if x:
                L.append(f"| {a} | {tag} | {x['n_scenes']} | {x['n_items']} | {VT._f(x['median_ape'])} | {VT._f(x['median_signed_found'])} | {VT._f(x['rnri_exact'], 1, True)} | {VT._f(x['rnri_price'], 1, True)} | "
                         f"{VT._f(x['per_plate_kcal_ape'])} | {VT._f(x['per_plate_kcal_signed'])} |")
    L += ["", "Paired differences against BASE (arm minus BASE; negative APE = better; RNRI in percentage points):", "",
          "| contrast | set | median APE (points) | median signed (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |", "|---|---|---|---|---|---|---|"]
    for cid, name in (("C2", "CAP - BASE"), ("C3", "SEG - BASE"), ("C1", "FROZEN1 - BASE"), ("C9", "NAM8 - BASE"), ("C5", "FROZEN1 - SEG"), ("C4", "FROZEN1 - CAP"), ("C7", "FROZEN1 - NAM8")):
        for tag, S in sets:
            c = S["contrasts"].get(cid)
            if c:
                L.append(f"| {name} | {tag} | {VT._d(c['median_ape'])} | {VT._d(c['median_signed_all'])} | {VT._d(c['rnri_exact'], 1, True)} | {VT._d(c['rnri_price'], 1, True)} | {VT._d(c['per_plate_kcal_ape'])} |")
    return "\n".join(L) + "\n"


def build(rows_dir: Path, kcal_csv: Path | None, famm_json: Path | None, B: int, scene_table: Path | None = None, item_table: Path | None = None,
          compare: list[tuple[str, Path]] | None = None, label: str = "TRAIN") -> tuple[dict, str]:
    items, scenes = FS.read_csv(rows_dir / "rows_items.csv"), FS.read_csv(rows_dir / "rows_scenes.csv")
    split_fields = ["recipe", "mesh_in_old_pool", "family_fresh", "family"]
    if scene_table is not None:
        VT.join_scene_fields(items, scenes, scene_table)
        split_fields = ["recipe", "stratum", "layout", "mesh_in_old_pool", "family_fresh", "family"]
    if item_table is not None:
        join_item_fields(items, item_table)
        split_fields.insert(split_fields.index("mesh_in_old_pool") + 1, "mesh_origin")
    S = json.loads((rows_dir / "summary.json").read_text())
    ib = VT.by_arm(items)
    sb = {a: sorted([r for r in scenes if r["arm"] == a], key=lambda r: r["scene"]) for a in ib}
    n_sc, n_it = S["absolute"]["BASE"]["n_scenes"], S["absolute"]["BASE"]["n_items"]
    res: dict = {"B": B, "label": label, "n_scenes": n_sc, "n_items": n_it}
    mass = mass_all = plate = None
    set_tag = f"{label} ({n_sc} scenes)"
    if kcal_csv is not None and Path(kcal_csv).exists():
        kc = FS.read_csv(kcal_csv)
        mb = VT.mass_rows(kc)
        res["kcal_inputs_vs_scorer_rows"] = VT.cross_check_kcal(kc, items)
        res["shortlist_recall"] = {set_tag: VT.shortlist_recall(kc, B)}
        for tag, d in (compare or []):
            f = Path(d) / "kcal_inputs.csv"
            if f.exists():
                res["shortlist_recall"][tag] = VT.shortlist_recall(FS.read_csv(f), B)
        mass, mass_all = VT.mass_stats(mb, B, True), VT.mass_stats(mb, B, False)
        res["mass"], res["mass_incl_suspect"] = mass, mass_all
        sf = Path(kcal_csv).with_name("kcal_scenes.csv")
        if sf.exists():
            plate = VT.plate_mass_stats(FS.read_csv(sf), B)
            res["plate_mass"] = plate
    main_arms = tuple(a for a in VT.MAIN_ARMS if a in ib)
    arms_present = tuple(a for a in (*VT.MAIN_ARMS, *VT.DIAG_ARMS) if a in ib)
    res["splits"] = VT.splits(ib, sb, tuple(split_fields), main_arms, B)
    md = [VT.arms_md(S, mass, main_arms, plate=plate, title=f"Arms: the five automatic arms (generator sensor iphone_v2; {n_sc} scenes, {n_it} items)"),
          VT.arms_md(S, mass, tuple(a for a in VT.DIAG_ARMS if a in ib), "Diagnostic rows (GT masks, oracle names): not automatic arms", plate),
          VT.paired_md(S, mass, "Paired differences against BASE (scene-clustered 95 % CI)", plate)]
    if mass:
        md.append(f"Mass error population: {mass['population']}; {mass['n_items']} items (the same items for every arm; a missed item counts APE 100).  With the mass-suspect items included: " +
                  "; ".join(f"{a} {VT._f(v['median_mass_ape'])}" for a, v in mass_all["arms"].items() if a in VT.MAIN_ARMS) + f" ({mass_all['n_items']} items).\n")
    if "kcal_inputs_vs_scorer_rows" in res:
        c = res["kcal_inputs_vs_scorer_rows"]
        md.append(f"Consistency check: the {c['rows_checked']} scored rows of kcal_inputs.csv agree with the scorer's rows_items.csv in every compared column (volume APE and signed error, kcal APE, name levels, found flag, names, "
                  f"true and predicted kcal, true volume): {'OK' if c['ok'] else 'MISMATCH ' + str(c['mismatches'])}.\n")
    if res.get("shortlist_recall"):
        md.append("### The SigLIP 2 shortlist of A5 (top 10 of the 2404-name vocabulary) against the truth\n\n" + VT.shortlist_md(res["shortlist_recall"]))
    md.append(VT.splits_md(res["splits"], main_arms))
    others = []
    for tag, d in (compare or []):
        f = Path(d) / "summary.json"
        if f.exists():
            others.append((tag, json.loads(f.read_text())))
    if others:
        res["compare"] = [t for t, _ in others]
        md.append(f"### The other development tables next to the {label} table (same arms, same scorer)\n\n" + cmp_md([(set_tag, S)] + others, arms_present))
    if famm_json is not None and Path(famm_json).exists():
        F = json.loads(Path(famm_json).read_text())
        res["famm"] = {"n_scenes": F.get("n_scenes"), "n_items": F.get("n_items")}
        md.append(f"### Automatic order against family M (masks first), same {n_sc} scenes\n\n" + VT.famm_md(F))
    return res, "\n".join(md)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["tables"])
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--kcal", type=Path, default=None)
    ap.add_argument("--famm", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=FS.B_DEFAULT)
    ap.add_argument("--label", default="TRAIN")
    ap.add_argument("--scene-table", type=Path, default=None, help="results/traindev/capture/scene_table.tsv: adds the splits by layout and stratum")
    ap.add_argument("--item-table", type=Path, default=None, help="results/traindev/capture/item_table.tsv: adds the split by mesh origin")
    ap.add_argument("--compare", action="append", default=[], metavar="LABEL=DIR", help="another development set (its summary.json and kcal_inputs.csv) shown next to this one; repeatable")
    a = ap.parse_args(argv)
    cmp_sets = []
    for c in a.compare:
        tag, _, d = c.partition("=")
        if not d:
            raise SystemExit(f"--compare expects LABEL=DIR, got {c!r}")
        cmp_sets.append((tag, Path(d)))
    res, md = build(a.rows, a.kcal, a.famm, a.boot, a.scene_table, a.item_table, cmp_sets, a.label)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "tables.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "tables.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
