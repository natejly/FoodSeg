"""s3dfit_confirm: the confirmation of docs/S3D_FIT_METHODS.md section 8 (track MAIN/s3dfit, stage 1f).  Synthetic data only.

    PYTHONPATH=pipeline python3 -m tools.s3dfit_confirm [--out results/s3dfit/synth_cluster/confirm]

Section 3.6 item 6 asks for three things: the same statistics on B alone and on A and B together (the tables of `eval.s3dfit_synth_tables`, built beforehand into `results/s3dfit/synth_cluster/tables_*`), the do-no-harm
firing rates on B with the thresholds frozen from A, and, for every decision of sections 4 to 6, whether the same rule applied to B alone and to A and B together gives the same decision; section 3.8 item 5 adds the
recomputation from the cluster's parts alone.  This tool applies the rules of 3.7 items 1 to 6 (the code below is that text, nothing else) to the tables of five data sets and writes, into `--out`:

  confirm_table8.csv       one row per (decision, data set): the deciding quantities with their 95 % intervals (cells of the tables, copied, never recomputed), what the rule gives, and `same` as the freeze;
  confirm_dnh_frozen.csv   the frozen rule (3.0 mm, 0.15, S_sil 0.95) and its two-condition part applied to the rows of every data set: TPR and FPR over R1, R2, R3f, R2s (as 3.7 item 5), by half, and the firing
                           shares of R1 and R2 on the true shape by noise level and on the wrong shape;
  confirm_counts.csv       rows, scenes, lost scenes and failed fits of every data set (the integer claims of the document);
  confirm_fallback.csv     the table `dnh_fallback` of every data set in one file, with the data set named (the rows of the document's table);
  parts_provenance_cluster.tsv   the 140 parts of the cluster's two arrays (block, array job, bytes, lines, sha256).

The data sets: `freeze` = block A as frozen (60 scenes from the cluster, 10 from this machine; `results/s3dfit/synth/tables_A`), `B` = block B (70 scenes, all from the cluster), `AB` = A as frozen and B, `A_cl` = block A from the
cluster's parts alone, `AB_cl` = A and B from the cluster's parts alone.  A decision is `same` when the rule applied to that data set gives the same output as the rule applied to the freeze's tables; the freeze's
outputs are checked against the decisions of section 5.7 by the tests, and nothing is chosen again.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

SYN = Path("results/s3dfit/synth")
CL = Path("results/s3dfit/synth_cluster")
DATA = {
    "freeze": ("A as frozen", SYN / "tables_A", [SYN / "rows_A.csv.gz"], "A"),
    "B": ("B alone", CL / "tables_B", [CL / "rows_B.csv.gz"], "B"),
    "AB": ("A as frozen and B", CL / "tables_AB_frozenA", [SYN / "rows_A.csv.gz", CL / "rows_B.csv.gz"], "AB"),
    "A_cl": ("A, cluster parts only", CL / "tables_A_cluster", [CL / "rows_A.csv.gz"], "A"),
    "AB_cl": ("A and B, cluster parts only", CL / "tables_AB", [CL / "rows_A.csv.gz", CL / "rows_B.csv.gz"], "AB"),
}
FROZEN = {"max_res_mm": 3.0, "max_out": 0.15, "min_s_sil": 0.95}                    # section 5.4 and 5.5: the frozen thresholds
DNH_FITS = ["R1", "R2", "R3f", "R2s"]
GAIN_MIN = 0.05                                                                      # 3.7 item 5: S_sil enters iff the gain on the `test` half is at least this
GUARD_MAX = 1.0                                                                      # 3.7 item 4: the guard stays iff R3f - R1 at the start e0 is at most this (percentage points)
E0I_SHARE = 50.0                                                                     # 3.7 item 6: E0i is named iff it is better on at least this share (percent) of the flagged rows (and its median error is smaller)


def tables(folder: Path) -> dict[str, pd.DataFrame]:
    names = ("paired_pose_mesh", "paired_tilt_mesh", "paired_e0start_mesh", "dnh_rule_best", "dnh_rule_sil", "dnh_fallback")
    return {n: pd.read_csv(folder / f"{n}.csv", dtype={"pair": str, "start_kind": str, "rule": str, "fit": str}) for n in names}


def _row(t: pd.DataFrame, **keys) -> pd.Series:
    m = np.ones(len(t), dtype=bool)
    for k, v in keys.items():
        m &= np.isclose(t[k].astype(float).to_numpy(), float(v)) if isinstance(v, (int, float)) else (t[k] == v).to_numpy()
    r = t[m]
    if len(r) != 1:
        raise ValueError(f"{keys}: {len(r)} rows")
    return r.iloc[0]


def _q(r: pd.Series) -> tuple[float, float, float]:
    return (float(r["median_diff"]), float(r["lo"]), float(r["hi"]))


NONE = (float("nan"), float("nan"), float("nan"))


def decisions(t: dict[str, pd.DataFrame]) -> list[dict]:
    """The eight decisions of section 5.7, each by its rule (3.7 items 1 to 6): {id, quantities (value, lo, hi) x 2, what the rule gives}."""
    out = []
    pp = t["paired_pose_mesh"]
    # 1 and 2 (3.7 item 1): the term survives iff the median paired difference (with the term minus without) is at most 0 at 1 px AND at 3 px; a positive median at either level removes it, whatever its interval
    for i, (pair, fit, withterm) in enumerate((("R3f - R1", "R7 = R1", "R7 = R3f"), ("R2s - R2", "R8 = R2", "R8 = R2s")), start=1):
        a, b = _q(_row(pp, pair=pair, pose_px=1.0)), _q(_row(pp, pair=pair, pose_px=3.0))
        removed = a[0] > 0 or b[0] > 0
        out.append({"id": i, "q": [a, b], "gives": f"{fit} (term removed)" if removed else f"{withterm} (term kept)"})
    # 3 (3.7 item 2): both frozen, the choice between them is the DEV stage's; R2 against R1 at pose 0 is reported
    out.append({"id": 3, "q": [_q(_row(pp, pair="R2 - R1", pose_px=0.0)), NONE], "gives": "R7 and R8 both frozen"})
    # 4 (3.7 item 3): R3 leaves iff its median paired difference to R1 is positive at the start tilt t5 or at t15
    pt = t["paired_tilt_mesh"]
    a, b = _q(_row(pt, pair="R3 - R1", start_kind="t5")), _q(_row(pt, pair="R3 - R1", start_kind="t15"))
    out.append({"id": 4, "q": [a, b], "gives": "R3 leaves" if (a[0] > 0 or b[0] > 0) else "R3 stays"})
    # 5 (3.7 item 4): the guard stays iff R3f - R1 at the extent-step start e0 is at most 1 percentage point
    a = _q(_row(t["paired_e0start_mesh"], pair="R3f - R1", start_kind="e0"))
    out.append({"id": 5, "q": [a, NONE], "gives": "guard stays" if a[0] <= GUARD_MAX else "guard named for e0 starts"})
    # 6 (3.7 item 5): the pair of dnh_rule_best
    r = t["dnh_rule_best"].iloc[0]
    out.append({"id": 6, "q": [(float(r["max_res_mm"]), np.nan, np.nan), (float(r["max_out"]), np.nan, np.nan)], "gives": f"{float(r['max_res_mm']):.1f} mm and {float(r['max_out']):.2f}"})
    # 7 (3.7 item 5): S_sil enters iff the condition raises TPR - FPR on the `test` half by at least 0.05; T_S is the best of the declared grid on the `cal` half
    s = t["dnh_rule_sil"]
    p = s[s["rule"].str.startswith("plus")].iloc[0]
    enters = float(p["delta_youden_test"]) >= GAIN_MIN
    out.append({"id": 7, "q": [(float(p["delta_youden_test"]), np.nan, np.nan), (float(p["t_sil"]), np.nan, np.nan)], "gives": f"S_sil enters, T_S {float(p['t_sil']):.2f}" if enters else "S_sil does not enter"})
    # 8 (3.7 item 6): E0i is named iff, on the flagged `test` rows that E0i also has, its median absolute V_mesh error is smaller than the fit's and it is better on at least half of them
    f = t["dnh_fallback"].set_index("fit")
    named = [fit for fit in DNH_FITS if fit in f.index and f.loc[fit, "e0i_abs_mesh"] < f.loc[fit, "fit_abs_mesh"] and f.loc[fit, "e0i_better_mesh_pct"] >= E0I_SHARE]
    smaller = int(sum(f.loc[fit, "e0i_abs_mesh"] < f.loc[fit, "fit_abs_mesh"] for fit in f.index))
    out.append({"id": 8, "q": [(float(f["e0i_better_mesh_pct"].max()), np.nan, np.nan), (float(smaller), np.nan, np.nan)], "gives": ("fallback e0i for " + ", ".join(named)) if named else "fallback none"})
    return out


WHAT = {1: "R7: silhouette term (R3f - R1, V_mesh, 1 px and 3 px)", 2: "R8: silhouette term (R2s - R2, V_mesh, 1 px and 3 px)", 3: "both frozen (R2 - R1, V_mesh, pose 0)", 4: "R3 (R3 - R1, V_mesh, start t5 and t15)",
        5: "guard (R3f - R1, V_mesh, start e0)", 6: "DNH_MAX_RES_MM and DNH_MAX_OUT (pair of dnh_rule_best)", 7: "S_sil (gain of TPR - FPR on the test half, T_S)", 8: "fallback (largest share of flagged rows on which E0i is closer; fits for which its median error is smaller)"}


def table8(data=DATA) -> pd.DataFrame:
    res = {k: decisions(tables(v[1])) for k, v in data.items()}
    rows = []
    for i in range(8):
        ref = res["freeze"][i]["gives"]
        for k, v in data.items():
            d = res[k][i]
            same = "reference" if k == "freeze" else ("same" if d["gives"] == ref else "DIFFERENT")
            if d["id"] == 3 and k != "freeze":
                same = "same"                                                       # no rule on the data: both are frozen whatever the numbers (3.7 item 2)
            row = {"decision": d["id"], "what": WHAT[d["id"]], "data": k, "label": v[0]}
            for n, (x, lo, hi) in enumerate(d["q"], start=1):
                row.update({f"q{n}": x, f"q{n}_lo": lo, f"q{n}_hi": hi})
            row.update({"gives": d["gives"], "same": same})
            rows.append(row)
    return pd.DataFrame(rows)


def load_rows(paths, block: str) -> pd.DataFrame:
    from eval import s3dfit_synth_tables as TB
    d = pd.concat([pd.read_csv(p, dtype={"input": str, "start_kind": str, "fit": str, "family": str, "cam": str}) for p in paths], ignore_index=True)
    return TB.load(d, block)


def _rates(y: pd.DataFrame, fire2: np.ndarray, fire3: np.ndarray) -> dict:
    bad, good = y.bad.to_numpy(), y.good.to_numpy()
    r = {"n": int(len(y)), "n_bad": int(bad.sum()), "n_good": int(good.sum())}
    for tag, f in (("2", fire2), ("3", fire3)):
        r[f"tpr{tag}"] = float(f[bad].mean()) if bad.any() else np.nan
        r[f"fpr{tag}"] = float(f[good].mean()) if good.any() else np.nan
    r["fire2"], r["fire3"] = float(fire2.mean()) * 100.0 if len(y) else np.nan, float(fire3.mean()) * 100.0 if len(y) else np.nan
    return r


def dnh_frozen(d: pd.DataFrame) -> pd.DataFrame:
    """The frozen rule on the rows of one data set (3.6 item 6: the firing rates on B with the thresholds frozen from A): the pooled TPR and FPR of the two-condition part and of the three-condition rule over R1, R2, R3f,
    R2s (rows as in 3.7 item 5: no failed fit, pose error 0, finite residual and share outside; positives |V_mesh error| >= 10 %, negatives < 5 %), for all rows and by half; and the firing shares (percent of the fits)
    of R1 and R2 on the true shape by noise level and on the wrong shape."""
    x = d[d.ok & (d.pose_px == 0) & d.fit.isin(DNH_FITS) & np.isfinite(d.res_med_mm) & np.isfinite(d.frac_out_vol)].copy()
    x["bad"] = x.e_mesh.abs() >= 10.0
    x["good"] = x.e_mesh.abs() < 5.0
    two = ((x.res_med_mm > FROZEN["max_res_mm"]) | (x.frac_out_vol > FROZEN["max_out"])).to_numpy()
    three = two | (x.s_sil < FROZEN["min_s_sil"]).to_numpy()
    rows = []
    for scope, m in (("all rows", np.ones(len(x), dtype=bool)), ("cal half", (x.half == "cal").to_numpy()), ("test half", (x.half == "test").to_numpy())):
        rows.append({"scope": scope, "fit": "R1+R2+R3f+R2s", **_rates(x[m], two[m], three[m])})
    for fit in ("R1", "R2"):
        for scope, m in ((f"true shape, 1 mm", (x.input == "true") & (x.noise_mm == 1.0)), (f"true shape, 3 mm", (x.input == "true") & (x.noise_mm == 3.0)), ("wrong shape", x.input == "wrong")):
            m = ((x.fit == fit) & m).to_numpy()
            rows.append({"scope": scope, "fit": fit, **_rates(x[m], two[m], three[m])})
    return pd.DataFrame(rows)


def counts(d: pd.DataFrame) -> dict:
    per = d.groupby(["family", "seed"]).size()
    f = d.failed.fillna(0)
    e = d[d.fit == "E0i"]
    out = {"scenes": int(per.size), "rows": int(len(d)), "rows_per_scene_min": int(per.min()), "rows_per_scene_max": int(per.max()), "task_rows": int((d.fit == "task").sum()), "failed_total": int(f.sum()),
           "failed_E0i": int(e.failed.fillna(0).sum()), "failed_other": int(f.sum() - e.failed.fillna(0).sum())}
    for fam in ("sphere", "ellipsoid", "disc", "box", "banana", "torus", "dome"):
        out[f"failed_E0i_{fam}"] = int(e[e.family == fam].failed.fillna(0).sum())
    return out


def provenance(parts: Path, out: Path) -> pd.DataFrame:
    from eval import s3dfit_synth as SY
    jobs = {"A": 35966226, "B": 35966298}                                            # results/s3dfit/synth/cluster_jobs.tsv: the second submission of each array
    rows = []
    for p in sorted(parts.glob("*.csv")):
        fam, seed = p.stem.rsplit("_", 1)
        real = p.resolve()
        b = real.read_bytes()
        blk = SY.block_of(fam, int(seed))
        rows.append({"scene": p.stem, "block": blk, "cluster_job": jobs[blk], "bytes": len(b), "lines": b.count(b"\n"), "sha256": hashlib.sha256(b).hexdigest(), "file": str(real.relative_to(Path.cwd())) if real.is_relative_to(Path.cwd()) else str(real)})
    df = pd.DataFrame(rows)
    df.to_csv(out, sep="\t", index=False)
    return df


def fmt_q(x: float, lo: float, hi: float, nd: int, signed: bool = True) -> str:
    if not np.isfinite(x):
        return ""
    s = f"{x:+.{nd}f}" if signed else f"{x:.{nd}f}"
    return s if not np.isfinite(lo) else f"{s} [{lo:.{nd}f}, {hi:.{nd}f}]"


def render_table8(t8: pd.DataFrame) -> str:
    """The markdown rows of the document's decision table (generated, never typed): one row per (decision, data set)."""
    nd = {1: (3, True), 2: (3, True), 3: (3, True), 4: (3, True), 5: (3, True)}
    lines = ["| decision | data | q1 | q2 | the rule gives | same as the freeze |", "|---|---|---|---|---|---|"]
    for _, r in t8.iterrows():
        i = int(r["decision"])
        if i in nd:
            q1, q2 = fmt_q(r.q1, r.q1_lo, r.q1_hi, 3), fmt_q(r.q2, r.q2_lo, r.q2_hi, 3)
        elif i == 6:
            q1, q2 = f"{r.q1:.1f}", f"{r.q2:.2f}"
        elif i == 7:
            q1, q2 = f"{r.q1:+.4f}", f"{r.q2:.2f}"
        else:
            q1, q2 = f"{r.q1:.1f}", f"{int(r.q2)}"
        lines.append(f"| {i} | {r.label} | {q1} | {q2} | {r.gives} | {r.same} |")
    return "\n".join(lines)


def _cell(v, nd: int) -> str:
    return "" if (isinstance(v, (float, np.floating)) and not np.isfinite(v)) else (f"{v:.{nd}f}" if isinstance(v, (float, np.floating)) else str(v))


def md_rows(df: pd.DataFrame, cols: list[str], heads: list[str], nds: list[int]) -> str:
    """A markdown table of the given columns of a frame (floats with the given decimals, NaN empty): the rows of the document's tables are cut out of the tables' files by code, never typed."""
    lines = ["| " + " | ".join(heads) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(_cell(r[c], n) for c, n in zip(cols, nds)) + " |")
    return "\n".join(lines)


def render_dnh_frozen(fr: pd.DataFrame) -> tuple[str, str]:
    """Two tables of `confirm_dnh_frozen.csv`: the pooled rates of the five data sets (all rows, cal half, test half) and the firing shares of R1 and R2 of block B and of the freeze's A."""
    cols = ["data", "scope", "n_bad", "n_good", "tpr2", "fpr2", "tpr3", "fpr3"]
    heads = ["data", "scope", "bad fits", "good fits", "TPR, two conditions", "FPR, two conditions", "TPR, frozen rule", "FPR, frozen rule"]
    pooled = fr[fr.fit == "R1+R2+R3f+R2s"]
    t1 = md_rows(pooled, cols, heads, [0, 0, 0, 0, 4, 4, 4, 4])
    sub = fr[fr.fit.isin(["R1", "R2"]) & fr.data.isin(["freeze", "B"])]
    t2 = md_rows(sub, ["data", "fit", "scope", "n", "fire2", "fire3"], ["data", "fit", "scope", "fits", "fires, two conditions (%)", "fires, frozen rule (%)"], [0, 0, 0, 0, 1, 1])
    return t1, t2


def render_fallback(fb: pd.DataFrame) -> str:
    return md_rows(fb, ["data", "fit", "n_flagged_with_e0i", "fit_abs_mesh", "e0i_abs_mesh", "e0i_better_mesh_pct"], ["data", "fit", "flagged rows with E0i", "fit", "E0i", "E0i better (%)"], [0, 0, 0, 2, 2, 1])


def render_quotes(tdir: Path) -> str:
    """The rows of the tables of one data set that the document quotes for the answers (b) and (c): `b_abs_mesh` in the six cells of gap 80 and `c_abs_mesh` by input."""
    b = pd.read_csv(tdir / "b_abs_mesh.csv")
    b = b[b["cell"].str.startswith("A80/")]
    c = pd.read_csv(tdir / "c_abs_mesh.csv")
    return (md_rows(b, ["cell", "orc", "E0i", "R1", "R2", "R3", "R3f"], ["cell", "orc", "E0i", "R1", "R2", "R3", "R3f"], [0, 2, 2, 2, 2, 2, 2]) + "\n\n"
            + md_rows(c, ["input", "orc", "R1", "R2", "R3f"], ["input", "orc", "R1", "R2", "R3f"], [0, 2, 2, 2, 2]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=CL / "confirm")
    ap.add_argument("--parts", type=Path, default=CL / "parts")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    t8 = table8()
    t8.to_csv(a.out / "confirm_table8.csv", index=False)
    (a.out / "confirm_table8.md").write_text(render_table8(t8) + "\n")
    (a.out / "confirm_quotes_B.md").write_text(render_quotes(DATA["B"][1]) + "\n")
    fr, cn, fb = [], [], []
    for k, (label, tdir, rows, block) in DATA.items():
        d = load_rows(rows, block)
        r = dnh_frozen(d)
        r.insert(0, "data", k)
        fr.append(r)
        cn.append({"data": k, "label": label, **counts(d)})
        f = pd.read_csv(tdir / "dnh_fallback.csv")
        f.insert(0, "data", k)
        fb.append(f)
    fr, fb = pd.concat(fr, ignore_index=True), pd.concat(fb, ignore_index=True)
    fr.to_csv(a.out / "confirm_dnh_frozen.csv", index=False)
    pd.DataFrame(cn).to_csv(a.out / "confirm_counts.csv", index=False)
    fb.to_csv(a.out / "confirm_fallback.csv", index=False)
    t1, t2 = render_dnh_frozen(fr)
    (a.out / "confirm_dnh_frozen_pooled.md").write_text(t1 + "\n")
    (a.out / "confirm_dnh_frozen_r1r2.md").write_text(t2 + "\n")
    (a.out / "confirm_fallback.md").write_text(render_fallback(fb) + "\n")
    if a.parts.exists():
        pv = provenance(a.parts, a.out.parent / "parts_provenance_cluster.tsv")
        pv.groupby("block").agg(parts=("scene", "count"), cluster_job=("cluster_job", "first"), bytes=("bytes", "sum")).reset_index().to_csv(a.out / "confirm_parts_counts.csv", index=False)
    print(t8[["decision", "data", "gives", "same"]].to_string(index=False))
    print("different:", int((t8.same == "DIFFERENT").sum()), "of", int((t8.same != "reference").sum()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
