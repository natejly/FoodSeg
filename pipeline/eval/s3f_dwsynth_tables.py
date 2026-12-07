"""s3f_dwsynth_tables: the rows and the tables of step B of stage 2c (eval.s3f_dwsynth): how a double wall moves the fits R1 / R2, on the synthetic bench (truth = the analytic volume).

`main(args)` assembles `<work>/parts/*.csv` into the rows file and writes the markdown tables.  Outcome of a fit = the volume of the true solid at the fitted placement against the analytic volume, in per cent
(`outcome_pct`); a paired difference is the outcome of an arm minus that of another arm (mostly S, the single-wall reference) on the same scene, cell and fit, in percentage points.  Intervals: percentile
bootstrap of the median over scenes (B = 10 000, seed 20261206).  Size classes by the scene's volume: small < 40 mL, medium 40 to 120 mL, large >= 120 mL; bins of gap / library pitch by `GAP_BINS`.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

KEYS = ["family", "seed", "cam", "gap", "noise_mm", "band_px"]
COMPARISONS = [("A", "S"), ("B", "S"), ("CA", "S"), ("CB", "S"), ("CA", "A"), ("CB", "B"), ("A@S", "S"), ("B@S", "S")]
ARM_ORDER = ("S", "A", "B", "CA", "CB", "A@S", "B@S")
SIZES = ("all", "small", "medium", "large")
GAP_BINS = (0.6, 1.0)           # bins of gap / library pitch of the shape (the real DEV meshes: dw_meshes.csv)
SEED_BOOT = 20261206


def size_class(v: float) -> str:
    return "small" if v < 40.0 else ("medium" if v < 120.0 else "large")


def gap_class(g: float) -> str:
    return f"gap/p < {GAP_BINS[0]:g}" if g < GAP_BINS[0] else (f"gap/p {GAP_BINS[0]:g} to {GAP_BINS[1]:g}" if g < GAP_BINS[1] else f"gap/p >= {GAP_BINS[1]:g}")


def gap_classes() -> list[str]:
    return [gap_class(0.0), gap_class(GAP_BINS[0]), gap_class(GAP_BINS[1])]


def boot_median(x, B: int = 10000, seed: int = SEED_BOOT) -> tuple[float, float, float]:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    m = np.median(x[rng.integers(0, len(x), (B, len(x)))], axis=1)
    return float(np.median(x)), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def fmt(med, lo, hi, d: int = 2) -> str:
    return "n/a" if not np.isfinite(med) else f"{med:+.{d}f} [{lo:+.{d}f}, {hi:+.{d}f}]"


def present(d: pd.DataFrame, arms=ARM_ORDER) -> list[str]:
    have = set(d["arm"])
    return [a for a in arms if a in have]


def fits_only(df: pd.DataFrame) -> pd.DataFrame:
    """The rows of the fits R1 / R2 with the size class, the bin of gap / library pitch of the scene's shape, and whether variant (b)'s fill-based solid is sealed (fill-based solid / true volume >= 0.9)."""
    d = df[df["fit"].isin(["R1", "R2"])].copy()
    d["size"] = d["volume_ml"].map(size_class)
    d["abs_pct"] = d["outcome_pct"].abs()
    sh = df[df["fit"] == "shape"]
    if "gap_over_plib" in sh and sh["gap_over_plib"].notna().any():
        gs = sh[sh["arm"] == "S"][["family", "seed", "gap_over_plib"]]
        d = d.drop(columns=["gap_over_plib"], errors="ignore").merge(gs, on=["family", "seed"], how="left")
        d["gapclass"] = d["gap_over_plib"].map(lambda g: gap_class(g) if np.isfinite(g) else "n/a")
    if "solid_over_true" in sh and sh["solid_over_true"].notna().any():
        sealed = sh[sh["arm"] == "B"].set_index(["family", "seed"])["solid_over_true"]
        d["b_sealed"] = [bool(sealed.get((f, s_), np.nan) >= 0.9) for f, s_ in zip(d["family"], d["seed"])]
    return d


def paired(d: pd.DataFrame, a: str, b: str, fit: str, value: str = "outcome_pct") -> pd.DataFrame:
    extra = [c for c in ("gapclass", "b_sealed") if c in d]
    x = d[(d["arm"] == a) & (d["fit"] == fit)][KEYS + ["volume_ml", "size", value] + extra]
    y = d[(d["arm"] == b) & (d["fit"] == fit)][KEYS + [value]]
    m = x.merge(y, on=KEYS, suffixes=("_a", "_b"))
    m["diff"] = m[value + "_a"] - m[value + "_b"]
    return m


def sel(m: pd.DataFrame, size: str, noise: float | None) -> pd.DataFrame:
    if size != "all":
        m = m[m["size"] == size]
    if noise is not None:
        m = m[m["noise_mm"] == noise]
    return m


def table_shapes(df: pd.DataFrame) -> list[str]:
    s = df[df["fit"] == "shape"].copy()
    s["size"] = s["volume_ml"].map(size_class)
    out = ["## B0. What the library makes of the synthetic shapes (volume of the library's `Shape` over the analytic volume, once per scene)", "",
           "| arm | scenes | ratio median [p5, p95] | small | medium | large | share < 0.5 | signed-tetrahedra volume / true | fill-based solid / true | share of fills < 0.9 |", "|---|---|---|---|---|---|---|---|---|---|"]
    names = {"S": "S single wall", "A": "A closed double wall", "B": "B open cavity (6 mm channel)", "CA": "CA candidate from A's solid", "CB": "CB candidate from B's solid"}
    for arm in ("S", "A", "B", "CA", "CB"):
        g = s[s["arm"] == arm]
        if not len(g):
            continue
        r = g["ratio_lib"]
        cls = [f"{g[g['size'] == c]['ratio_lib'].median():.3f}" if (g["size"] == c).any() else "n/a" for c in SIZES[1:]]
        has = lambda c: c in g and g[c].notna().any()                                                # noqa: E731
        sv = f"{g['signed_over_true'].median():.3f}" if has("signed_over_true") else "n/a"
        so = f"{g['solid_over_true'].median():.3f}" if has("solid_over_true") else "n/a"
        lk = f"{(g['solid_over_true'] < 0.9).mean():.2f}" if has("solid_over_true") else "n/a"
        out.append(f"| {names[arm]} | {len(g)} | {r.median():.3f} [{np.percentile(r, 5):.3f}, {np.percentile(r, 95):.3f}] | " + " | ".join(cls) + f" | {(r < 0.5).mean():.2f} | {sv} | {so} | {lk} |")
    if "gap_over_plib" in s and s["gap_over_plib"].notna().any():
        g = s[s["arm"] == "S"]["gap_over_plib"]
        gm = s[s["arm"] == "S"]["gap_m"] * 1e3 if "gap_m" in s else None
        gtxt = "" if gm is None or gm.isna().all() else f"The wall gap of these scenes: median {gm.median():.2f} mm [{gm.min():.2f}, {gm.max():.2f}], {100 * s[s['arm'] == 'S']['gap_rel_ext'].median():.2f} % of the longest extent (the real DEV meshes: median 0.82 %, p10 0.52 %, p90 1.56 %).  "
        out += ["", gtxt + f"Wall gap over the library's grid pitch of the synthetic shapes: median {g.median():.2f}, p10 {np.percentile(g, 10):.2f}, p90 {np.percentile(g, 90):.2f} (the real DEV meshes: median 0.66, p10 0.42, p90 1.42); "
                f"scenes per bin: " + ", ".join(f"{gap_class(x)}: {int(((g >= lo) & (g < hi)).sum())}" for x, lo, hi in zip((0.0, GAP_BINS[0], GAP_BINS[1]), (-1, GAP_BINS[0], GAP_BINS[1]), (GAP_BINS[0], GAP_BINS[1], 1e9)))]
    return out + [""]


def table_outcomes(d: pd.DataFrame) -> list[str]:
    arms = present(d)
    out = ["## B1. The outcome of the fits: volume of the true solid at the fitted placement against the analytic volume (per cent), median [95 % interval of the median] over scenes", "",
           "| fit | noise mm | " + " | ".join(arms) + " |", "|---|---|" + "---|" * len(arms)]
    for fit in ("R1", "R2"):
        for noise in (1.0, 3.0):
            cells = []
            for arm in arms:
                g = d[(d["arm"] == arm) & (d["fit"] == fit) & (d["noise_mm"] == noise)]["outcome_pct"]
                cells.append(fmt(*boot_median(g.values, B=2000), d=1) if len(g) else "n/a")
            out.append(f"| {fit} | {noise:g} | " + " | ".join(cells) + " |")
    out += ["", "Median absolute outcome (per cent), arm / fit / noise: " + "; ".join(f"{a}/{fit}/{noise:g}: {d[(d['arm'] == a) & (d['fit'] == fit) & (d['noise_mm'] == noise)]['abs_pct'].median():.1f}"
                                                                                  for a in arms for fit in ("R1", "R2") for noise in (1.0, 3.0)), ""]
    return out


def paired_rows(d: pd.DataFrame, a: str, b: str, fit: str, label: str, groups) -> list[str]:
    m, ma = paired(d, a, b, fit), paired(d, a, b, fit, "abs_pct")
    out = []
    for noise in (1.0, 3.0):
        for name, flt in groups:
            g, ga = flt(m[m["noise_mm"] == noise]), flt(ma[ma["noise_mm"] == noise])
            if not len(g):
                continue
            out.append(f"| {a} - {b} | {fit} | {noise:g} | {name} | {len(g)} | {fmt(*boot_median(g['diff'].values))} | {(g['diff'] > 1).mean():.2f} | {(g['diff'] < -1).mean():.2f} | {fmt(*boot_median(ga['diff'].values))} |")
    return out


def table_paired(d: pd.DataFrame) -> list[str]:
    out = ["## B2. Paired differences: outcome of the arm minus outcome of the other arm (percentage points of the analytic volume), median [95 % interval] over scenes", "",
           "A positive value: the arm's fitted solid is larger than the other's.  The last column is the same paired difference of the ABSOLUTE outcome (positive = the arm is worse).", "",
           "| arm minus | fit | noise mm | group | scenes | median difference [interval] | share > +1 | share < -1 | median |err| difference [interval] |", "|---|---|---|---|---|---|---|---|---|"]
    by_size = [(sz, (lambda m, sz=sz: m if sz == "all" else m[m["size"] == sz])) for sz in SIZES]
    for a, b in COMPARISONS:
        if a not in set(d["arm"]) or b not in set(d["arm"]):
            continue
        for fit in ("R1", "R2"):
            out += paired_rows(d, a, b, fit, "", by_size)
    out += [""]
    if "gapclass" in d:
        out += ["## B2b. The same by the bin of gap / library pitch of the shape (the walls closer than a grid cell against well resolved)", "",
                "| arm minus | fit | noise mm | group | scenes | median difference [interval] | share > +1 | share < -1 | median |err| difference [interval] |", "|---|---|---|---|---|---|---|---|---|"]
        by_gap = [(gc, (lambda m, gc=gc: m[m["gapclass"] == gc])) for gc in gap_classes()]
        for a, b in COMPARISONS[:6]:
            if a not in set(d["arm"]) or b not in set(d["arm"]):
                continue
            for fit in ("R1", "R2"):
                out += paired_rows(d, a, b, fit, "", by_gap)
        out += [""]
    if "b_sealed" in d and "CB" in set(d["arm"]):
        out += ["## B2c. CB (the candidate built from the open cavity's own fill-based solid) split by whether the fill sealed the 6 mm channel (fill-based solid / true volume >= 0.9: sealed; below: the fill leaked, the solid is the shell and so is the candidate)", "",
                "| arm minus | fit | noise mm | group | scenes | median difference [interval] | share > +1 | share < -1 | median |err| difference [interval] |", "|---|---|---|---|---|---|---|---|---|"]
        groups = [("fill sealed", lambda m: m[m["b_sealed"]]), ("fill leaked", lambda m: m[~m["b_sealed"]])]
        for a, b in (("CB", "S"), ("B", "S")):
            for fit in ("R1", "R2"):
                out += paired_rows(d, a, b, fit, "", groups)
        out += [""]
    return out


def table_scale(d: pd.DataFrame, df: pd.DataFrame) -> list[str]:
    arms = present(d)
    out = ["## B3. The fitted scale: (|det A_fit| / |det A_true|)^(1/3) (1 = the true size), median over scenes; and the start (E0's placement of the arm's own raw mesh)", "",
           "| fit | noise mm | " + " | ".join(arms) + " |", "|---|---|" + "---|" * len(arms)]
    for fit in ("R1", "R2"):
        for noise in (1.0, 3.0):
            row = []
            for arm in arms:
                g = d[(d["arm"] == arm) & (d["fit"] == fit) & (d["noise_mm"] == noise)]["scale_ratio"]
                row.append(f"{g.median():.4f}" if len(g) else "n/a")
            out.append(f"| {fit} | {noise:g} | " + " | ".join(row) + " |")
    e0 = df[df["fit"] == "E0"]
    if len(e0):
        out += ["", "E0's scale ratio (the start of R1 / R2 of the arm), arm / noise: " + "; ".join(f"{a}/{noise:g}: {e0[(e0['arm'] == a) & (e0['noise_mm'] == noise)]['scale_ratio'].median():.4f}" for a in ("S", "A", "B") for noise in (1.0, 3.0))]
    out += ["", "R2's vertical stretch kappa (median over scenes), arm / noise: " + "; ".join(f"{a}/{noise:g}: {d[(d['arm'] == a) & (d['fit'] == 'R2') & (d['noise_mm'] == noise)]['kappa'].median():.3f}" for a in arms for noise in (1.0, 3.0)), ""]
    return out


def table_family(d: pd.DataFrame) -> list[str]:
    arms = [a for a in ("A", "B", "CA", "CB") if a in set(d["arm"])]
    out = ["## B4. Paired difference to S by shape family (R1 and R2 and both noise cells pooled), median over the scene x cell x fit units, percentage points", "",
           "| family | " + " | ".join(f"{a} - S" for a in arms) + " |", "|---|" + "---|" * len(arms)]
    ms = {a: pd.concat([paired(d, a, "S", f) for f in ("R1", "R2")]) for a in arms}
    for fam in sorted(d["family"].unique()):
        out.append(f"| {fam} | " + " | ".join(f"{ms[a][ms[a]['family'] == fam]['diff'].median():+.2f}" for a in arms) + " |")
    return out + [""]


def table_dnh(d: pd.DataFrame) -> list[str]:
    """The share of fits that the frozen do-no-harm rule (`eval.s3dfit_fit.do_no_harm` with its own thresholds) flags, by arm: the double wall changes the library's own diagnostics (the lattice of the shell, S_sil of the
    shape's field).  The bench's scans have exact poses (the real ones are 2 to 4 px off), so the rates are not those of the DEV fits."""
    from eval import s3dfit_fit as FIT
    arms = present(d)
    flag = [bool(FIT.do_no_harm(float(r), float(f), s_sil=float(s_))) if np.isfinite(r) and np.isfinite(f) else True for r, f, s_ in zip(d["res_med_mm"], d["frac_out"], d["s_sil"])]
    dd = d.assign(flag=flag)
    out = ["## B6. The share of fits flagged by the frozen do-no-harm rule (res_med_mm > 3 mm, frac_out > 0.15, S_sil < 0.95), by arm", "",
           "| fit | noise mm | " + " | ".join(arms) + " |", "|---|---|" + "---|" * len(arms)]
    for fit in ("R1", "R2"):
        for noise in (1.0, 3.0):
            out.append(f"| {fit} | {noise:g} | " + " | ".join(f"{dd[(dd['arm'] == a) & (dd['fit'] == fit) & (dd['noise_mm'] == noise)]['flag'].mean():.2f}" for a in arms) + " |")
    out += ["", "Median of the library's frac_out (share of the shape's lattice in voxels seen empty) and of S_sil, arm / fit: " + "; ".join(f"{a}/{fit}: {dd[(dd['arm'] == a) & (dd['fit'] == fit)]['frac_out'].median():.3f} / {dd[(dd['arm'] == a) & (dd['fit'] == fit)]['s_sil'].median():.3f}" for a in arms for fit in ("R1", "R2")), ""]
    return out


def table_reproduce(df: pd.DataFrame, sweep: Path | None) -> list[str]:
    out = ["## B5. Does arm S reproduce the sweep's rows of the same scenes (start kind e0, input true; docs/S3D_FIT_METHODS.md section 3)?", ""]
    if sweep is None or not Path(sweep).exists():
        return out + [f"The sweep file {sweep} is not present: not checked.", ""]
    sw = pd.read_csv(sweep, low_memory=False)
    res = []
    for fit in ("R1", "R2"):
        ref = sw[(sw["start_kind"] == "e0") & (sw["input"] == "true") & (sw["fit"] == fit)].rename(columns={"v_shape_ml": "v_ref", "res_med_mm": "res_ref", "objective": "obj_ref"})
        mine = df[(df["arm"] == "S") & (df["fit"] == fit)]
        m = mine.merge(ref[KEYS + ["v_ref", "res_ref", "obj_ref"]], on=KEYS)
        if not len(m):
            continue
        rv = (m["v_shape_ml"] / m["v_ref"] - 1).abs()
        res.append((fit, len(m), float(rv.max()), float(rv.median()), float((rv < 1e-6).mean()), float((m["res_med_mm"] - m["res_ref"]).abs().max()), float(((m["objective"] / m["obj_ref"]) - 1).abs().max()), float((rv < 1e-3).mean())))
    e0 = sw[(sw["start_kind"] == "t5") & (sw["input"] == "true") & (sw["fit"] == "E0")][KEYS + ["s_ext"]].rename(columns={"s_ext": "s_ref"})
    me = df[(df["arm"] == "S") & (df["fit"] == "E0")].merge(e0, on=KEYS)
    out += ["| quantity | rows compared | max relative difference | median relative difference | share within 1e-6 | share within 1e-3 | max abs difference of res_med_mm (mm) | max relative difference of the objective |", "|---|---|---|---|---|---|---|---|"]
    for fit, n, mx, md, sh, dr, do, s3 in res:
        out.append(f"| {fit} library volume of the fitted placement | {n} | {mx:.2e} | {md:.2e} | {sh:.2f} | {s3:.3f} | {dr:.2e} | {do:.2e} |")
    if len(me):
        rs = (me["s_ext"] / me["s_ref"] - 1).abs()
        out.append(f"| E0 extent scale s_ext | {len(me)} | {rs.max():.2e} | {rs.median():.2e} | {(rs < 1e-6).mean():.2f} | {(rs < 1e-3).mean():.3f} | | |")
    out += ["", "The sweep's rows were computed on the cluster (python 3.12, scipy 1.18); these on this machine (python 3.10, scipy 1.15): the multi-start least squares can take another path in a few fits, the extent step (no optimiser) is identical to 1e-15.  The paired differences of this file compare arms computed here, never an arm here with a sweep row."]
    return out + [""]


def build(df: pd.DataFrame, sweep: Path | None = None, title: str = "") -> str:
    d = fits_only(df)
    bad = int(((df["fit"].isin(["R1", "R2"])) & ((df.get("failed", 0) == 1) | df["outcome_pct"].isna())).sum())
    head = [f"# Step B of stage 2c: how a double wall moves the fits R1 / R2 (synthetic bench, truth = the analytic volume){title}", "",
            f"Rows: `results/s3dfit/stage2/dw_synth_rows.csv` ({len(df)} rows; {df[['family', 'seed']].drop_duplicates().shape[0]} scenes of the bench, {len(d)} fits; fits failed or without outcome: {bad}).  "
            "Constructor and runner: `pipeline/eval/s3f_dwsynth.py`; tables: `pipeline/eval/s3f_dwsynth_tables.py`.  Arms: S single wall (the sweep's shape input), A closed double wall (gap 1.4 mm), B open cavity "
            "(a 6 mm channel through both walls), CA / CB the candidate input built from the double wall's own fill-based solid (`eval.s3f_shapein`), A@S / B@S (when present) the double walls started from S's E0 "
            "placement.  Start of every fit: E0's placement of the arm's own raw mesh (the start kind `e0` of the DEV run).  Cells: the sweep's main cell (camera A, gap 80, noise 1 mm, band 2 px) and its noisier cell "
            "(noise 3 mm, band 4 px).", ""]
    return "\n".join(head + table_shapes(df) + table_outcomes(d) + table_paired(d) + table_scale(d, df) + table_family(d) + table_dnh(d) + table_reproduce(df, sweep)) + "\n"


def main(a) -> int:
    from eval import s3f_dwsynth as W
    parts = [W.assemble(Path(w), Path(str(a.rows) + f".{i}.tmp")) for i, w in enumerate(str(a.work).split(","))]
    for i in range(len(parts)):
        Path(str(a.rows) + f".{i}.tmp").unlink()
    df = pd.concat(parts, ignore_index=True)
    Path(a.rows).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.rows, index=False, float_format="%.8g")
    sweep = Path(a.sweep) if getattr(a, "sweep", None) else None
    texts = []
    for mode, label in (("matched", " [wall gap matched to the real meshes: a decile of the real gap / extent per scene]"), ("literal", " [stress case: wall gap 1.4 mm for every shape, the balanced subset of scenes]")):
        sub = df[(df["gap_mode"] == mode) | (df["gap_mode"].isna() & (mode == "matched"))]
        if len(sub):
            texts.append(build(sub, sweep if mode == "matched" else None, label))
    Path(a.md).write_text("\n\n".join(texts))
    print(f"wrote {a.rows} ({len(df)} rows) and {a.md}")
    return 0
