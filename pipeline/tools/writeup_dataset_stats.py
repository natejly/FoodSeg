"""writeup_dataset_stats: the dataset statistics of docs/writeup/DATASET.md (section 10), written from committed files only.

    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_dataset_stats.py --write     # CSV + TeX + the marked blocks of the document
    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_dataset_stats.py --check     # exit 1 when a file or a block differs from what the sources render

Outputs: docs/writeup/tables/dataset_<name>.csv and .tex (booktabs), and the markdown tables pasted between the marker lines
`<!-- block: dstats_<name> -->` and `<!-- end: dstats_<name> -->` of docs/writeup/DATASET.md (the convention of this repository: a marked block that a
tool rewrites and a test compares: pipeline/tests/test_writeup_dataset.py; the marker form is the one that tools/writeup_numcheck.py skips).

Sources (every one a committed file; the last commit of each is printed under its table):
  rows of sets D, C, B, A (scored items with their true volume, family, category) ....... results/fullplates/stage3/rows_slim3.csv.gz
  first sealed set, per item (convexity, old-pool mesh, mass flag, fresh family) ....... results/confirm/main/rows_items.csv
  validation plates, per item (same columns) ........................................ results/frozen/val/rows_items.csv
  train development plates, per item (old-pool mesh, mass flag, fresh family) ........ results/traindev/capture/item_table.tsv
  second sealed set: ids and counts of the list files, and the counts of section 4.1 of docs/CONFIRM2_CAPTURE.md
      (results/confirm2cap/lists/*.txt, docs/CONFIRM2_CAPTURE.md): NO per-scene content is read, no item volume, no scan.
  single-food sets (scene id, split, category, volume, source) ..................... results/voldial/easy_split_v2.tsv, results/mf3d/easy_objects.tsv
  mesh pool v2 and its split .......................................................... results/poolwide/v2/SPLIT_v2.json
  scene-style parameters of the 21 older development plates (written once by writeup_dataset_scenestyle.py from the local
      scene specifications; those of the other sets are not in the repository) .......... results/dataset_scenestyle/D_plates.csv
For the 11 held-out families of the first sealed set (HOLD) only counts and true-volume bands are produced (the true volume is ground truth, not a result).
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
DOC = REPO / "docs" / "writeup" / "DATASET.md"
OUT = REPO / "docs" / "writeup" / "tables"
SCRIPT = "pipeline/tools/writeup_dataset_stats.py"

SRC = {
    "rows": "results/fullplates/stage3/rows_slim3.csv.gz",
    "confirm": "results/confirm/main/rows_items.csv",
    "val": "results/frozen/val/rows_items.csv",
    "train": "results/traindev/capture/item_table.tsv",
    "easy_split": "results/voldial/easy_split_v2.tsv",
    "easy_obj": "results/mf3d/easy_objects.tsv",
    "pool": "results/poolwide/v2/SPLIT_v2.json",
    "hold": "results/frozen2/hold_families.txt",
    "style": "results/dataset_scenestyle/D_plates.csv",
    "c2doc": "docs/CONFIRM2_CAPTURE.md",
    "c2_all4": "results/confirm2cap/lists/confirm2_plates_all4.txt",
    "c2_primary": "results/confirm2cap/lists/confirm2_plates_primary.txt",
    "c2_t2": "results/confirm2cap/lists/confirm2_t2_both.txt",
    "c2_rep2": "results/confirm2cap/lists/confirm2_rep2_ok.txt",
    "c2_rep3": "results/confirm2cap/lists/confirm2_rep3_ok.txt",
}
HOLD_NOTE = "the 11 families of results/frozen2/hold_families.txt (docs/SIZE_POLICY.md 0.4); the rows' own `hold` column is checked against the file"
BANDS = [("below 10", 0.0, 10.0), ("10 to 20", 10.0, 20.0), ("20 to 40", 20.0, 40.0), ("40 to 80", 40.0, 80.0), ("80 and above", 80.0, np.inf)]
NR = "n/r"          # not recorded in a committed file


def commit_of(rel: str) -> str:
    """Last commit that touched the file; 'uncommitted' when the working copy differs or the file is untracked."""
    st = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=REPO, capture_output=True, text=True).stdout.strip()
    if st:
        return "uncommitted"
    return subprocess.run(["git", "log", "-1", "--format=%h", "--", rel], cwd=REPO, capture_output=True, text=True).stdout.strip() or "untracked"


# ------------------------------------------------------------------------------------------------ loading
def load_rows() -> pd.DataFrame:
    return pd.read_csv(REPO / SRC["rows"])


def items_of_set(rows: pd.DataFrame, s: str) -> pd.DataFrame:
    """The scored items of a set: the union over the cells of the set (a cell with a missed item has one row less)."""
    return rows[rows["set"] == s].drop_duplicates(["scene", "item_id"]).reset_index(drop=True)


def md_tables(text: str) -> list[tuple[list[str], list[list[str]]]]:
    out, cur = [], []
    for line in text.splitlines() + [""]:
        if line.lstrip().startswith("|"):
            cur.append([c.strip() for c in line.strip().strip("|").split("|")])
        elif cur:
            if len(cur) >= 2:
                out.append((cur[0], cur[2:]))
            cur = []
    return out


def first_int(cell: str) -> int:
    return int(re.search(r"\d+", cell.replace(",", "").replace("*", "")).group())


def confirm2_section() -> str:
    t = (REPO / SRC["c2doc"]).read_text()
    a = t.index("### 4.1 Results of the run")
    return t[a:t.index("\n## 5.", a)]


def count_ids(rel: str) -> int:
    return len([ln for ln in (REPO / rel).read_text().splitlines() if ln.strip()])


def confirm2() -> dict:
    """Counts of the second sealed set: the list files (ids counted, never read for content) and the tables of section 4.1 of the document."""
    sec = confirm2_section()
    tabs = md_tables(sec)
    acc = next(r for h, r in tabs if h[0] == "stage")
    grp = next(r for h, r in tabs if h[0] == "group")
    fam = next(r for h, r in tabs if h[0] == "family")
    stage = {re.sub(r"[*`]", "", r[0]).strip(): first_int(r[1]) for r in acc}
    groups = {r[0]: [first_int(c) for c in r[1:5]] for r in grp}
    families = [(r[0], r[1] == "yes", first_int(r[2]), first_int(r[3])) for r in fam]
    ids = {k: count_ids(SRC[k]) for k in ("c2_all4", "c2_primary", "c2_t2", "c2_rep2", "c2_rep3")}
    return {"stage": stage, "groups": groups, "families": families, "ids": ids}


# ------------------------------------------------------------------------------------------------ tables
class Table:
    def __init__(self, name: str, title: str, cols: list[tuple[str, str]], rows: list[list], notes: list[str], sources: list[str]):
        self.name, self.title, self.cols, self.rows, self.notes, self.sources = name, title, cols, rows, notes, sources    # cols: (header, fmt)

    def cell(self, v, fmt: str) -> str:
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return NR
        if isinstance(v, str):
            return v
        if fmt == "int":
            return f"{int(v):d}"
        if fmt == "f1":
            return f"{float(v):.1f}"
        if fmt == "f2":
            return f"{float(v):.2f}"
        if fmt == "pct1":
            return f"{float(v):.1f} %"
        return str(v)

    def formatted(self) -> list[list[str]]:
        return [[self.cell(v, c[1]) for v, c in zip(r, self.cols)] for r in self.rows]

    def csv(self) -> str:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow([c[0] for c in self.cols])
        for r in self.rows:
            w.writerow([("" if (v is None or (isinstance(v, float) and np.isnan(v))) else (round(float(v), 6) if isinstance(v, (float, np.floating)) else v)) for v in r])
        return buf.getvalue()

    def tex(self) -> str:
        esc = lambda s: s.replace("\\", "\\textbackslash{}").replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#")
        spec = "".join("l" if c[1] == "str" else "r" for c in self.cols)
        L = ["% written by " + SCRIPT + " from " + ", ".join(self.sources) + "; do not edit by hand", "\\begin{tabular}{" + spec + "}", "\\toprule",
             " & ".join(esc(c[0]) for c in self.cols) + " \\\\", "\\midrule"]
        L += [" & ".join(esc(x) for x in r) + " \\\\" for r in self.formatted()]
        L += ["\\bottomrule", "\\end{tabular}", ""]
        return "\n".join(L)

    def md(self, number: str) -> str:
        head = "| " + " | ".join(c[0] for c in self.cols) + " |"
        sep = "|" + "|".join("---" if c[1] == "str" else "---:" for c in self.cols) + "|"
        body = ["| " + " | ".join(r) + " |" for r in self.formatted()]
        src = "; ".join(f"`{s}` (`{commit_of(s)}`)" for s in self.sources)
        L = [f"<!-- block: dstats_{self.name} -->", f"<!-- written by {SCRIPT} from the files named below; do not edit by hand -->", "",
             f"**Table {number}. {self.title}**", "", head, sep] + body + [""]
        L += [f"{n}" for n in self.notes] + ["", f"Sources (path and last commit of each file): {src}. `{NR}` = not recorded in a committed file.", "",
                                          f"<!-- end: dstats_{self.name} -->"]
        return "\n".join(L)


def band_counts(vol: pd.Series) -> list[int]:
    v = vol.to_numpy(float)
    return [int(((v >= lo) & (v < hi)).sum()) for _, lo, hi in BANDS]


def per_plate(df: pd.DataFrame) -> tuple[float, int, int]:
    n = df.groupby("scene").size()
    return float(n.median()), int(n.min()), int(n.max())


def recipe_scenes(df: pd.DataFrame) -> tuple[int, int]:
    r = df.drop_duplicates("scene").set_index("scene")["recipe"]
    return int((r == "v1").sum()), int((r == "v2").sum())


def tables() -> list[Table]:
    rows = load_rows()
    sets = {s: items_of_set(rows, s) for s in "DCBA"}
    A = sets["A"]
    hold_names = set(A[A["hold"] == 1]["family"])
    hold_file = {ln.strip() for ln in (REPO / SRC["hold"]).read_text().splitlines() if ln.strip()}
    assert hold_names == hold_file, sorted(hold_names ^ hold_file)          # the rows' hold flag is the 11 families of results/frozen2/hold_families.txt
    c2 = confirm2()
    kx = pd.read_csv(REPO / SRC["easy_split"], sep="\t")
    ko = pd.read_csv(REPO / SRC["easy_obj"], sep="\t")
    so = kx.merge(ko[["sid", "raw_category", "source", "volume_ml", "mass_suspect", "in_dev21", "in_val95", "in_train150_plan", "in_sealed285"]],
                  left_on="scene_id", right_on="sid", how="left")

    # ---- Table 1: the sets
    def row_set(label, role, df, fam=True):
        med, lo, hi = per_plate(df)
        v1, v2 = recipe_scenes(df)
        return [label, role, df["scene"].nunique(), len(df), med, lo, hi, v1, v2, df["family"].nunique(), df["category"].nunique()]
    hold = A[A["hold"] == 1]
    r1 = [row_set("Older development plates [D]", "development", sets["D"]),
          row_set("Validation plates [C]", "development", sets["C"]),
          row_set("Train development plates [B]", "development", sets["B"]),
          row_set("First sealed set [A, CONFIRM-1]", "sealed test, scored once; development since", A)]
    med, lo, hi = per_plate(hold)
    r1.append(["  of which the 11 held-out families [HOLD] (scenes with at least one such item; counts only)", "excluded from the fit and the selection of the next configuration (exceptions: section 9.4)", hold["scene"].nunique(),
               len(hold), NR, NR, NR, NR, NR, hold["family"].nunique(), hold["category"].nunique()])
    # second sealed set: counts of section 4.1 only
    g = c2["groups"]
    ips = {int(k.split()[-1]): v for k, v in g.items() if k.startswith("items per scene")}
    prim = np.repeat(sorted(ips), [ips[k][2] for k in sorted(ips)])           # the primary list: items per plate, from the counts of the document
    c2_items = int(sum(k * ips[k][2] for k in ips))
    fam_primary = [f for f in c2["families"] if f[3] > 0]
    r1.append(["Second sealed set [CONFIRM-2], primary list", "sealed, not scored", c2["ids"]["c2_primary"], c2_items, float(np.median(prim)), int(min(ips)), int(max(ips)),
               g["recipe v1"][2], g["recipe v2"][2], len(fam_primary), NR])
    dev = so[so["split"] == "DEV"]
    tst = so[so["split"] == "TEST"]
    r1.append(["Single-food set, development objects [EASY-single DEV]", "development", len(dev), len(dev), 1.0, 1, 1, NR, NR, NR, dev["category"].nunique()])
    r1.append(["Single-food set, held-out objects [EASY-single TEST]", "held out", len(tst), len(tst), 1.0, 1, 1, NR, NR, NR, tst["category"].nunique()])
    t1 = Table("sets", "The sets: scenes, scored items, items per plate, recipe, families, categories",
               [("set", "str"), ("role", "str"), ("scenes", "int"), ("scored items", "int"), ("items per plate, median", "f1"), ("min", "int"), ("max", "int"),
                ("scenes recipe v1", "int"), ("scenes recipe v2", "int"), ("families", "int"), ("categories", "int")], r1,
               ["Scored items = ground-truth items with volume above 1 mL that stayed on the plate (`docs/CONFIRM_PREREG.md` M0), counted over the cells of the set (a cell in which the "
                "pipeline found no row for an item has one row fewer; the union is the published count: 1209 items for the first sealed set). Rows D, C, B, A and the HOLD row come from "
                f"`{SRC['rows']}`. The second sealed set row is the primary list of 200 plates: scenes counted from the list file, items per plate computed from the counts "
                "of items per scene in section 4.1 of `docs/CONFIRM2_CAPTURE.md` (the items equal the 829 stated there); its categories are not recorded in the counts. The recipe columns are "
                "the recipe of the scene (v1 or v2, section 3 of this document); the single-food scenes use the pose-drift flags of recipe v2 only (`docs/MF3D_SINGLE.md` 0.7). "
                "Single-food rows: the category-level split `results/voldial/easy_split_v2.tsv` after the re-draw of 2026-12-05 (the earlier object-level split of `docs/MF3D_SINGLE.md` 0.6 is "
                "in section 9 of this document)."],
               [SRC["rows"], SRC["hold"], SRC["c2_primary"], SRC["c2doc"], SRC["easy_split"]])

    # ---- Table 2: true-volume bands
    def band_row(label, vols):
        c = band_counts(vols)
        n = sum(c)
        return [label, n] + [100.0 * x / n for x in c] + c
    r2 = [band_row("Older development plates [D]", sets["D"]["true_vol_ml"]), band_row("Validation plates [C]", sets["C"]["true_vol_ml"]),
          band_row("Train development plates [B]", sets["B"]["true_vol_ml"]), band_row("First sealed set [A], all items", A["true_vol_ml"]),
          band_row("  outside the 11 held-out families", A[A["hold"] == 0]["true_vol_ml"]), band_row("  inside the 11 held-out families [HOLD] (bands only)", hold["true_vol_ml"]),
          ["Second sealed set [CONFIRM-2]", NR] + [NR] * 10,
          band_row("Single-food set, development objects", dev["volume_ml"]), band_row("Single-food set, held-out objects (bands only)", tst["volume_ml"])]
    t2 = Table("bands", "Share of scored items per true-volume band (mL), by set",
               [("set", "str"), ("items", "int")] + [(f"{b[0]}", "pct1") for b in BANDS] + [(f"n {b[0]}", "int") for b in BANDS], r2,
               ["True volume = the volume of the item's mesh at its serving scale (`volume_ml` of the scan's ground truth, section 7 of this document). Bands are half-open: a volume of exactly 10 mL "
                "is in `10 to 20`. The second sealed set is not tabulated: its per-item volumes are per-scene content of a sealed set and are not read for this kit. The held-out families "
                "of the first sealed set and the held-out single-food objects are shown as counts and bands only; no estimate or error is computed on them."],
               [SRC["rows"], SRC["easy_split"], SRC["easy_obj"]])

    # ---- Table 3: convexity (where recorded)
    ci = pd.read_csv(REPO / SRC["confirm"]).drop_duplicates(["scene", "gid"])
    vi = pd.read_csv(REPO / SRC["val"]).drop_duplicates(["scene", "gid"])
    cut = float(ci[ci["convex"]]["convexity"].min())
    def cvx(lab, d):
        k = int(d["convex"].sum())
        return [lab, len(d), k, len(d) - k, 100.0 * k / len(d), float(d["convexity"].median())]
    r3 = [["Older development plates [D]", len(sets["D"]), NR, NR, NR, NR], cvx("Validation plates [C]", vi), ["Train development plates [B]", len(sets["B"]), NR, NR, NR, NR],
          cvx("First sealed set [A]", ci), ["Second sealed set [CONFIRM-2]", NR, NR, NR, NR, NR], ["Single-food sets", NR, NR, NR, NR, NR]]
    t3 = Table("convexity", "Convex and concave items, where recorded",
               [("set", "str"), ("items", "int"), ("convex", "int"), ("concave", "int"), ("convex share", "pct1"), ("median convexity", "f2")], r3,
               [f"Convexity = true volume divided by the volume of the convex hull of the item's ground-truth surface samples; an item is convex when the ratio is at least 0.8411, "
                "the median of the 66 older development plate items (`docs/CONFIRM_PREREG.md` M8, which also states that this cut is the median of those 66 items, so the older development plates are "
                "half convex by construction and no share is listed for them). The smallest convexity among the convex items of the first sealed set is "
                f"{cut:.4f}. Convexity is stored in the per-item rows of the first sealed set and of the validation plates only."],
               [SRC["confirm"], SRC["val"]])

    # ---- Table 4: families, fresh families, old-pool meshes, mass flags
    tr = pd.read_csv(REPO / SRC["train"], sep="\t")
    tr = tr[tr["scene"].isin(set(sets["B"]["scene"]))]
    assert len(tr) == len(sets["B"]), (len(tr), len(sets["B"]))
    c2fresh = sum(f[3] for f in c2["families"] if f[1])

    def fam_row(label, fam_n, cat_n, fresh_n, fresh_items, n_items, old, mass):
        return [label, fam_n, cat_n, fresh_n, fresh_items, 100.0 * fresh_items / n_items if isinstance(fresh_items, (int, np.integer)) and n_items else NR, old, mass]
    r4 = [["Older development plates [D]", sets["D"]["family"].nunique(), sets["D"]["category"].nunique(), NR, NR, NR, NR, NR],
          fam_row("Validation plates [C]", vi["family"].nunique(), sets["C"]["category"].nunique(), int(vi[vi["family_fresh"]]["family"].nunique()), int(vi["family_fresh"].sum()), len(vi),
                  int(vi["mesh_in_old_pool"].sum()), int(vi["mass_suspect"].sum())),
          fam_row("Train development plates [B]", tr["family"].nunique(), tr["category"].nunique(), int(tr[tr["family_fresh"] == 1]["family"].nunique()), int((tr["family_fresh"] == 1).sum()),
                  len(tr), int(tr["mesh_in_old_pool"].sum()), int(tr["mass_suspect"].sum())),
          fam_row("First sealed set [A]", ci["family"].nunique(), sets["A"]["category"].nunique(), int(ci[ci["family_fresh"]]["family"].nunique()), int(ci["family_fresh"].sum()), len(ci),
                  int(ci["mesh_in_old_pool"].sum()), int(ci["mass_suspect"].sum())),
          fam_row("Second sealed set [CONFIRM-2], primary list", len(fam_primary), NR, sum(1 for f in fam_primary if f[1]), c2fresh, c2_items, NR, NR)]
    t4 = Table("families", "Families, fresh families, meshes of the older pool, mass flags",
               [("set", "str"), ("families", "int"), ("categories", "int"), ("fresh families", "int"), ("items in fresh families", "int"), ("share", "pct1"),
                ("items with a mesh of the old 51-mesh pool", "int"), ("items with a suspect mass", "int")], r4,
               ["A family is a food category with near-identical categories merged (for example `Green_Bean+Green_beans`); it is the unit of the mesh split. A family is fresh when no mesh of it "
                "was in the old 51-mesh pool (`docs/POOL_WIDENING.md` section 9). A suspect mass is a sheet weight that is out of line with its category or with the sheet's own energy values "
                "(`mass_suspect`; fine for volume, not for calorie truth, `docs/POOL_WIDENING.md` section 5). For the second sealed set the fresh families and their item counts are read from the family "
                "table of section 4.1 of `docs/CONFIRM2_CAPTURE.md`. Sets C, A and B: per-item files named below; set D has no such columns in a committed file."],
               [SRC["confirm"], SRC["val"], SRC["train"], SRC["rows"], SRC["c2doc"]])

    # ---- Table 5: overlap of families between sets
    names = {"D": set(sets["D"]["family"]), "C": set(sets["C"]["family"]), "B": set(sets["B"]["family"]), "A": set(A["family"]), "CONFIRM-2": {f[0] for f in fam_primary}}
    order = ["D", "C", "B", "A", "CONFIRM-2"]
    label = {"D": "Older development [D]", "C": "Validation [C]", "B": "Train development [B]", "A": "First sealed [A]", "CONFIRM-2": "Second sealed [CONFIRM-2]"}
    r5 = [[label[a]] + [len(names[a] & names[b]) for b in order] for a in order]
    t5 = Table("overlap", "Families in common between the plate sets (the diagonal is the number of families of the set)",
               [("set", "str")] + [(label[b], "int") for b in order], r5,
               ["Read from the family names of the rows (sets D, C, B, A) and from the family table of section 4.1 of `docs/CONFIRM2_CAPTURE.md` (second sealed set, primary list). "
                "The second sealed set draws from the same held-out meshes and families as the first (`docs/CONFIRM2_CAPTURE.md` section 1.1: the asset file is a byte copy). "
                "The older development plates predate the split and mix meshes of all three groups."],
               [SRC["rows"], SRC["c2doc"]])

    # ---- Table 6: mesh pool v2 and its split
    sp = json.loads((REPO / SRC["pool"]).read_text())
    m = pd.DataFrame(sp["meshes"])
    r6 = []
    for key, lab in (("train", "train"), ("val", "validation"), ("test", "held-out (first and second sealed set)")):
        sub = m[m["split"] == key]
        cnt = sp["counts"][key]
        r6.append([lab, cnt["meshes"], int((sub["status"] == "usable").sum()), int((sub["status"] == "usable_downranked").sum()), cnt["categories"], cnt["units"],
                   int((sub["origin"] == "v1").sum()), int((sub["origin"] == "v2_extra33").sum()), int((sub["origin"] == "v2_repaired").sum())])
    r6.append(["all", len(m), int((m["status"] == "usable").sum()), int((m["status"] == "usable_downranked").sum()), int(m["category"].nunique()),
               sum(sp["counts"][k]["units"] for k in sp["counts"]), int((m["origin"] == "v1").sum()), int((m["origin"] == "v2_extra33").sum()), int((m["origin"] == "v2_repaired").sum())])
    t6 = Table("pools", "The widened mesh pool (pool v2) and its split by family",
               [("split", "str"), ("meshes", "int"), ("usable", "int"), ("usable, down-ranked", "int"), ("categories", "int"), ("families", "int"), ("origin: old pool", "int"),
                ("origin: extra closed meshes", "int"), ("origin: repaired open meshes", "int")], r6,
               ["Revised split (`revision` field of the file: 14 fresh families moved to held-out before any scene was generated, 2026-12-03). `usable, down-ranked` meshes are served by the generator "
                "but flagged (dull, dark, oversized, tiny or large); `origin`: `v1` = a mesh of the old 51-mesh pool, `v2_extra33` = extra closed meshes (the 33 + 114 of `docs/POOL_WIDENING.md` "
                "section 2, as accepted), `v2_repaired` = open meshes closed by repair (`docs/POOL_WIDENING.md` section 3). The category count of the row `all` counts distinct names and the family "
                "count is the sum of the three splits."],
               [SRC["pool"]])

    # ---- Table 7: single-food set
    def srow(lab, d):
        mf = d[d["source"] == "metafood3d"]
        used = ((mf[["in_dev21", "in_val95", "in_train150_plan", "in_sealed285"]].sum(axis=1)) > 0).sum()
        return [lab, len(d), d["category"].nunique(), len(mf), int((d["source"] == "polyhaven").sum()), int(used), int((mf["mass_suspect"] == 1).sum()), float(d["volume_ml"].median())]
    t7 = Table("single", "The single-food set: objects (one scene each) by split",
               [("split", "str"), ("scenes", "int"), ("categories", "int"), ("MetaFood3D objects", "int"), ("open-licence objects", "int"),
                ("MetaFood3D objects used as an item in an earlier plate set", "int"), ("with a suspect mass", "int"), ("median volume (mL)", "f1")],
               [srow("development", dev), srow("held-out", tst), srow("all", so)],
               ["One object alone on a plate per scene, serving scale 1.0 (`docs/MF3D_SINGLE.md` 0.4). The split is by category (`results/voldial/easy_split_v2.tsv`). An earlier plate set here "
                "means the older development plates, the validation plates, the train development plan or the first sealed set (`in_dev21`, `in_val95`, `in_train150_plan`, `in_sealed285`). Open-licence "
                "objects carry a volume truth only (mass from a default density, no energy value): they are excluded from mass and calorie numbers (`docs/MF3D_SINGLE.md` 0.4)."],
               [SRC["easy_split"], SRC["easy_obj"]])

    # ---- Table 8: second sealed set
    st = c2["stage"]
    ids = c2["ids"]

    def stage(prefix: str) -> int:
        hit = [v for k, v in st.items() if k.startswith(prefix)]
        assert len(hit) == 1, (prefix, hit)
        return hit[0]
    r8 = [["accepted plate scenes (the stock capture passes)", stage("accepted plate scenes"), NR],
          ["stock capture and capture 1 pass", stage("capture 1 passes"), ids["c2_t2"]],
          ["repeat 2 passes", stage("repeat 2 passes"), ids["c2_rep2"]],
          ["repeat 3 passes", stage("repeat 3 passes"), ids["c2_rep3"]],
          ["all four captures pass", stage("all four captures pass"), ids["c2_all4"]],
          ["primary list (the first 200 in queue order)", stage("primary list"), ids["c2_primary"]],
          ["spare (all four pass, after the first 200)", stage("spare"), ids["c2_all4"] - ids["c2_primary"]]]
    t8 = Table("confirm2", "Second sealed set: capture acceptance (counts only)",
               [("stage", "str"), ("scenes (document)", "int"), ("scenes (ids in the list file)", "int")], r8,
               ["Document column: the acceptance table of section 4.1 of `docs/CONFIRM2_CAPTURE.md`. List column: ids counted in the committed list files; the two agree where both exist. "
                "The set has not been scored; no per-scene content, scan or estimate was read for this table."],
               [SRC["c2doc"], SRC["c2_all4"], SRC["c2_primary"], SRC["c2_t2"], SRC["c2_rep2"], SRC["c2_rep3"]])

    gr = [[k, v[0], v[1], 100.0 * v[1] / v[0], v[2], v[3]] for k, v in g.items()]
    t9 = Table("confirm2groups", "Second sealed set: scenes by recipe, layout, stratum and items per plate (counts only)",
               [("group", "str"), ("accepted", "int"), ("all four captures pass", "int"), ("pass rate", "pct1"), ("primary list", "int"), ("spare", "int")], gr,
               ["From the table of section 4.1 of `docs/CONFIRM2_CAPTURE.md` (the percentages are computed from its counts). Recipe, layout and stratum are explained in section 3 of this document."],
               [SRC["c2doc"]])
    # ---- Table 10: realised scene-style parameters of the older development plates
    sty = pd.read_csv(REPO / SRC["style"], dtype=str)
    assert len(sty) == len(sets["D"]["scene"].unique()) and set(sty["scene"]) == set(sets["D"]["scene"]), "the style file must hold exactly the plates of set D"
    n_sty = len(sty)
    r10 = []
    for feat, col, levels in [("scene style", "style", ["home", "cafeteria"]), ("plate outline", "plate_outline", ["round", "rounded square"]),
                              ("hard key light", "hard_key", ["yes", "no"]), ("window-frame pattern on the key light", "key_window_pattern", ["yes", "no"]),
                              ("hand shadow", "hand_shadow", ["yes", "no"]), ("glass-pane rig", "glass_pane_rig", ["yes", "no"]),
                              ("table surface", "table_surface", ["photographed texture", "plain colour"]),
                              ("board, tray or placemat under the plate", "mat_under_plate", ["none", "board", "placemat", "slate"]),
                              ("table objects", "table_objects", ["0", "1", "2", "3"]), ("second dish on the table", "second_dish", ["yes", "no"])]:
        for lv in levels:
            k = int((sty[col] == lv).sum())
            r10.append([feat, lv, k, 100.0 * k / n_sty])
        assert sum(r[2] for r in r10 if r[0] == feat) == n_sty, feat                     # the levels listed are all the levels present
    t10 = Table("scenestyle", "Realised scene-style parameters of the 21 older development plates [D]",
                [("parameter", "str"), ("level", "str"), ("plates", "int"), ("share of the plates", "pct1")], r10,
                ["One row per level; the plates are the 21 plate scenes of set D (`pipeline/tools/writeup_dataset_scenestyle.py` read their scene specifications once; the specifications of the other sets "
                 "are not in the repository, so no other set has realised shares). 21 plates are one small sample of the generator's random draws: compare them with the generator's probabilities of section 2.3, "
                 "which are the expectation, not with a fitted rate."],
                [SRC["style"]])
    return [t1, t2, t3, t4, t5, t6, t7, t8, t9, t10]


def number(i: int) -> str:
    return f"10.{i + 1}"


def blocks() -> dict:
    return {t.name: t.md(number(i)) for i, t in enumerate(tables())}


def replace_blocks(doc: str, bl: dict) -> str:
    for name, text in bl.items():
        b, e = f"<!-- block: dstats_{name} -->", f"<!-- end: dstats_{name} -->"
        if doc.count(b) != 1 or doc.count(e) != 1:
            raise SystemExit(f"{DOC}: marker pair dstats_{name} must occur exactly once")
        i = doc.index(b)
        j = doc.index(e) + len(e)
        doc = doc[:i] + text + doc[j:]
    return doc


def files() -> dict:
    out = {}
    for t in tables():
        out[f"dataset_{t.name}.csv"] = t.csv()
        out[f"dataset_{t.name}.tex"] = t.tex()
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    fl, bl = files(), blocks()
    new_doc = replace_blocks(DOC.read_text(), bl)
    if a.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for k, v in fl.items():
            (OUT / k).write_text(v)
        DOC.write_text(new_doc)
        print(f"wrote {len(fl)} table files and {len(bl)} blocks")
        return 0
    bad = [k for k, v in fl.items() if not (OUT / k).exists() or (OUT / k).read_text() != v]
    if DOC.read_text() != new_doc:
        bad.append(str(DOC))
    if a.check:
        print("OK" if not bad else "DIFFERS: " + ", ".join(bad))
        return 1 if bad else 0
    print("\n\n".join(bl.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
