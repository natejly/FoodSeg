"""density_next: DEVELOPMENT study, a further read of the validation rows after S18 (docs/DENSITY_NEXT.md).

    python -m tools.density_next [--check] [--root REPO]      (run from `pipeline/`)

Reads ONLY the validation files
  results/s18/dev_fit/val/items.csv, plates.csv
  results/s18/fit/val/priced_loo_R0.csv, priced_v2_R0.csv, readout_plates.csv, gates.json
and writes results/density_next/summary.json and summary.md.  `--check` rebuilds the identity median (the chain's own median per-plate calorie
error on the kept plates) and exits 1 if it differs from 26.2865367619 by more than 1e-6 absolute (the value is also read from readout_plates.csv,
row v2,R0,all,plate_kcal,own, and the three must agree); nothing is written in that mode.

Arms (descriptive, no fitted parameter; the declaration is fixed in docs/DENSITY_NEXT.md before the numbers):
  CHAIN   the chain's own kcal.
  D-plane items whose loo rule on R0 is the shipped rule AND whose gate_path is plane: kcal * mass_volume_ml / vol_R0.  Everything else: chain kcal.
  D-row   items the loo line priced with a table row (rule starts with "row:"): the loo line's kcal at R0's volume.  Everything else: chain kcal.
  D-dens  found items with true_mass_g > 0 and chain mass_g > 0 (and a chain kcal): chain kcal * true_mass_g / mass_g.  Everything else: chain kcal.
Plate total = sum over ALL kept items of the arm's kcal, an absent value counting 0 (the chain's own plate total, c2_s18 open choices 2, 14, 15);
metric = median over plates of 100 |P / T - 1|, T = the plate's true calories over all scored items (plates.csv), plates = kcal_pop == 1 and T > 0.
Bootstrap: scene-clustered percentile, B = 10 000, numpy.random.default_rng(0) afresh for each statistic, 2.5 and 97.5 percentiles; the paired
difference is median(arm) - median(CHAIN) on the same plates, resampled jointly.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
ITEMS = "results/s18/dev_fit/val/items.csv"
PLATES = "results/s18/dev_fit/val/plates.csv"
PRICED_LOO = "results/s18/fit/val/priced_loo_R0.csv"
PRICED_V2 = "results/s18/fit/val/priced_v2_R0.csv"
READOUT = "results/s18/fit/val/readout_plates.csv"
GATES = "results/s18/fit/val/gates.json"
OUT = "results/density_next"
IDENTITY = 26.2865367619
IDENTITY_TOL = 1e-6
B = 10000
ARMS = ["CHAIN", "D-plane", "D-row", "D-dens"]


class IdentityError(RuntimeError):
    pass


def nz(x) -> np.ndarray:
    a = np.asarray(x, float)
    return np.where(np.isfinite(a), a, 0.0)


# ---------------------------------------------------------------- loading
def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(root: Path) -> dict:
    items = pd.read_csv(root / ITEMS)
    plates = pd.read_csv(root / PLATES)
    loo = pd.read_csv(root / PRICED_LOO, dtype={"row_id": str, "rule": str})
    v2 = pd.read_csv(root / PRICED_V2, dtype={"row_id": str, "rule": str})
    return {"items": items, "plates": plates, "loo": loo, "v2": v2}


def verify_files(root: Path) -> dict:
    """The priced files and the items file are the ones the S18 gates passed on (gates.json): sha256 of each."""
    g = json.loads((root / GATES).read_text())
    out = {"priced_loo_R0.csv": sha256(root / PRICED_LOO) == g["files"]["priced_loo_R0.csv"],
           "priced_v2_R0.csv": sha256(root / PRICED_V2) == g["files"]["priced_v2_R0.csv"],
           "items.csv": sha256(root / ITEMS) == g["items_sha256"]}
    return out


# ---------------------------------------------------------------- the arms
def arm_kcal(items: pd.DataFrame, loo: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Per kept item, the calories of each arm (array aligned with `items`), and a diagnostic frame with one row per item.

    A found item (is_row == 1) is joined to its loo row by row_id = root|scene|item.  A found item with no loo row is an error."""
    n = len(items)
    chain = nz(items["kcal"])
    found = items["is_row"].to_numpy(float) == 1
    rid = np.array([f"{r}|{s}|{int(i)}" for r, s, i in zip(items["root"], items["scene"], items["item"])], object)
    lidx = {r: k for k, r in enumerate(loo["row_id"].astype(str))}
    if len(lidx) != len(loo):
        raise ValueError("loo row_id is not unique")
    missing = [r for r, f in zip(rid, found) if f and r not in lidx]
    if missing:
        raise ValueError(f"found items without a loo row: {missing[:5]}")
    pos = np.array([lidx.get(r, -1) for r in rid], int)
    rule = np.array(["" if p < 0 else str(loo["rule"].iloc[p]) for p in pos], object)
    lkcal = np.array([np.nan if p < 0 else float(loo["kcal"].iloc[p]) for p in pos], float)
    shipped = np.array([r.startswith("shipped rule") for r in rule]) & found
    row = np.array([r.startswith("row:") for r in rule]) & found
    plane = (items["gate_path"].astype(str).to_numpy() == "plane") & found

    vol = items["vol_R0"].to_numpy(float)
    mvol = items["mass_volume_ml"].to_numpy(float)
    ratio = np.full(n, np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = mvol / vol
    ok_ratio = np.isfinite(ratio) & (vol > 0) & (mvol > 0)
    d_plane_mask = shipped & plane & ok_ratio
    d_plane = chain.copy()
    d_plane[d_plane_mask] = chain[d_plane_mask] * ratio[d_plane_mask]

    d_row_mask = row & np.isfinite(lkcal)
    d_row = chain.copy()
    d_row[d_row_mask] = lkcal[d_row_mask]

    tm = items["true_mass_g"].to_numpy(float)
    m = items["mass_g"].to_numpy(float)
    kc = items["kcal"].to_numpy(float)
    d_dens_mask = found & np.isfinite(tm) & (tm > 0) & np.isfinite(m) & (m > 0) & np.isfinite(kc)
    d_dens = chain.copy()
    with np.errstate(divide="ignore", invalid="ignore"):
        d_dens[d_dens_mask] = kc[d_dens_mask] * tm[d_dens_mask] / m[d_dens_mask]

    diag = pd.DataFrame({"scene": items["scene"].astype(str).to_numpy(), "found": found, "shipped": shipped, "row": row, "plane": plane,
                         "plane_shipped": shipped & plane, "plane_shipped_rescaled": d_plane_mask,
                         "d_row_changed": d_row_mask, "d_dens_changed": d_dens_mask})
    return {"CHAIN": chain, "D-plane": d_plane, "D-row": d_row, "D-dens": d_dens}, diag


def plate_errors(items: pd.DataFrame, plates: pd.DataFrame, kcal: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(scenes kept, per-plate 100 |P/T - 1|) on the plates with kcal_pop == 1 and T > 0, P = sum of `kcal` over all kept items of the plate."""
    scenes = plates["scene"].astype(str).to_numpy()
    idx = {s: i for i, s in enumerate(scenes)}
    kidx = np.array([idx[s] for s in items["scene"].astype(str)], int)
    T = plates["T"].to_numpy(float)
    pop = (plates["kcal_pop"].to_numpy(float) == 1) & np.isfinite(T) & (T > 0)
    P = np.bincount(kidx, weights=nz(kcal), minlength=len(scenes))
    with np.errstate(divide="ignore", invalid="ignore"):
        err = 100.0 * np.abs(P / T - 1.0)
    return scenes[pop], err[pop]


def identity_check(items: pd.DataFrame, plates: pd.DataFrame, expected: float = IDENTITY, tol: float = IDENTITY_TOL) -> dict:
    """The chain's own median per-plate error on the kept plates against `expected`."""
    _, err = plate_errors(items, plates, nz(items["kcal"]))
    med = float(np.median(err)) if len(err) else float("nan")
    return {"median": med, "expected": float(expected), "abs_diff": abs(med - expected) if np.isfinite(med) else float("inf"),
            "n_plates": int(len(err)), "ok": bool(np.isfinite(med) and abs(med - expected) <= tol)}


# ---------------------------------------------------------------- bootstrap (as frozen_score.boot1 / boot2, scenes as clusters)
def _groups(labels) -> list:
    lab = np.asarray(labels).astype(str)
    return [np.flatnonzero(lab == u) for u in dict.fromkeys(lab.tolist())]


def boot1(vals, labels, b: int = B) -> tuple[float, float, float]:
    vals = np.asarray(vals, float)
    g = _groups(labels)
    rng = np.random.default_rng(0)
    d = np.array([np.median(np.concatenate([vals[g[i]] for i in rng.integers(0, len(g), len(g))])) for _ in range(b)])
    return float(np.median(vals)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def boot2(a, base, labels, b: int = B) -> tuple[float, float, float]:
    a, base = np.asarray(a, float), np.asarray(base, float)
    g = _groups(labels)
    rng = np.random.default_rng(0)
    d = np.empty(b)
    for k in range(b):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        d[k] = np.median(a[idx]) - np.median(base[idx])
    return float(np.median(a) - np.median(base)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


# ---------------------------------------------------------------- the study
def study(data: dict, b: int = B) -> dict:
    items, plates, loo = data["items"], data["plates"], data["loo"]
    kc, diag = arm_kcal(items, loo)
    errs, scenes = {}, None
    for a in ARMS:
        scenes, errs[a] = plate_errors(items, plates, kc[a])
    res = {"n_plates": int(len(scenes)), "arms": {}}
    for a in ARMS:
        p, lo, hi = boot1(errs[a], scenes, b)
        r = {"point": p, "lo": lo, "hi": hi, "mean": float(np.mean(errs[a]))}
        if a != "CHAIN":
            dp, dlo, dhi = boot2(errs[a], errs["CHAIN"], scenes, b)
            r.update({"diff_point": dp, "diff_lo": dlo, "diff_hi": dhi, "diff_excludes_0": bool(dlo > 0 or dhi < 0)})
        res["arms"][a] = r
    # shares on the found items of the kept plates
    keep = set(scenes.tolist())
    on = diag["scene"].isin(keep).to_numpy() & diag["found"].to_numpy()
    nf = int(on.sum())
    res["found_items"] = {
        "n": nf, "n_shipped_rule": int((diag["shipped"] & on).sum()), "n_row": int((diag["row"] & on).sum()),
        "n_other_rule": int(nf - (diag["shipped"] & on).sum() - (diag["row"] & on).sum()),
        "share_shipped_rule": float((diag["shipped"] & on).sum() / nf) if nf else float("nan"),
        "share_row": float((diag["row"] & on).sum() / nf) if nf else float("nan"),
        "true_category_row_visible": False,
        "n_plane_and_shipped": int((diag["plane_shipped"] & on).sum()),
        "n_plane": int((diag["plane"] & on).sum()),
        "n_plane_shipped_rescaled": int((diag["plane_shipped_rescaled"] & on).sum()),
        "n_d_row_changed": int((diag["d_row_changed"] & on).sum()),
        "n_d_dens_changed": int((diag["d_dens_changed"] & on).sum()),
    }
    # D-plane: share of kept-plate calories moved, for the reader
    return res


def render_md(res: dict, ident: dict, files_ok: dict) -> str:
    L = ["# density_next summary (DEVELOPMENT: a further read of the validation rows after S18)", "",
         f"Identity gate: chain's own median per-plate error {ident['median']:.10f} vs {ident['expected']:.10f}, |diff| = {ident['abs_diff']:.3e} "
         f"(tolerance {IDENTITY_TOL:g}): {'PASS' if ident['ok'] else 'FAIL'}; {ident['n_plates']} plates.",
         f"Files equal to the gates' sha256: {files_ok}", "",
         f"Median per-plate calorie error, % [95 % scene-bootstrap interval], B = {B}, {res['n_plates']} plates; difference = median(arm) - median(CHAIN), paired.", "",
         "| arm | median % [95 % CI] | mean % | difference to CHAIN, points [95 % CI] |", "|---|---|---|---|"]
    for a in ARMS:
        r = res["arms"][a]
        d = "-" if a == "CHAIN" else f"{r['diff_point']:+.2f} [{r['diff_lo']:+.2f}, {r['diff_hi']:+.2f}]" + ("" if r["diff_excludes_0"] else " (includes 0)")
        L.append(f"| {a} | {r['point']:.2f} [{r['lo']:.2f}, {r['hi']:.2f}] | {r['mean']:.2f} | {d} |")
    f = res["found_items"]
    L += ["", f"Found items on these plates: {f['n']}; shipped rule {f['n_shipped_rule']} ({100 * f['share_shipped_rule']:.1f} %); table row {f['n_row']} "
          f"({100 * f['share_row']:.1f} %); other rule {f['n_other_rule']}.",
          "True category vs other row: not visible in the item/priced files (the rule names the row used, the true category is in the id table, not read here); "
          "share row vs shipped rule only.",
          f"Plane and shipped rule: {f['n_plane_and_shipped']} items (plane items: {f['n_plane']}); rescaled by D-plane: {f['n_plane_shipped_rescaled']}.",
          f"D-row changed {f['n_d_row_changed']} items; D-dens changed {f['n_d_dens_changed']} items.", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="rebuild the identity median only; exit 1 if it disagrees")
    ap.add_argument("--root", default=str(REPO))
    ap.add_argument("--expect", type=float, default=IDENTITY, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    root = Path(a.root)
    data = load(root)
    ident = identity_check(data["items"], data["plates"], a.expect)
    ro = pd.read_csv(root / READOUT)
    sel = ro[(ro.line == "v2") & (ro.volume == "R0") & (ro.subset == "all") & (ro.quantity == "plate_kcal") & (ro["what"] == "own")]
    ident["readout_value"] = float(sel["point"].iloc[0]) if len(sel) == 1 else float("nan")
    ident["readout_agrees"] = bool(len(sel) == 1 and abs(ident["readout_value"] - ident["median"]) <= IDENTITY_TOL)
    ident["ok"] = bool(ident["ok"] and ident["readout_agrees"])
    print(f"identity: median {ident['median']:.10f}, expected {ident['expected']:.10f}, readout {ident['readout_value']:.10f}, "
          f"plates {ident['n_plates']}, {'PASS' if ident['ok'] else 'FAIL'}")
    if not ident["ok"]:
        print("identity gate FAILED: the population is not recovered; stopping (no population is substituted)", file=sys.stderr)
        return 1
    if a.check:
        return 0
    files_ok = verify_files(root)
    if not all(files_ok.values()):
        print(f"file sha256 differ from gates.json: {files_ok}", file=sys.stderr)
        return 1
    res = study(data)
    res["identity"] = ident
    res["files_equal_gates_sha256"] = files_ok
    out = root / OUT
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=2, sort_keys=True) + "\n")
    md = render_md(res, ident, files_ok)
    (out / "summary.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
