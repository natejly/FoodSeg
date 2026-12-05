"""MF3D arms: an OUTSIDE check of the per-item table for PAR against the truth columns (track MAIN/mf3d-arms).  CPU, local, after the build.

    python -m eval.mfa_leakcheck --par D/dev_items_for_par.csv --truth D/kcal_inputs.csv --out D/par_leak_check.json

The agreed rule: the table for PAR carries the true NAME and the true VOLUME and the chain's own outputs and NO truth mass, NO truth kcal, no sheet weight, no truth density, no mass or kcal error and no population flag that depends on them.
`eval.mfa_items build / check` enforce it with an allow-list and a forbidden-name check; this module is a second, independent look at the VALUES: every numeric column of the table is compared with every truth column of the run's own
calorie-input table (kcal_inputs.csv: true_mass_g, true_kcal, true_density_g_ml, true_kcal_per_g, mass_ape, mass_signed, kcal_ape, kcal_signed and the flags mass_suspect, kcal_ok, kcal_pop, any_mass_suspect), row by row, for
    equality, a constant ratio, a constant offset, and identical ranks (Spearman rho beyond 0.9999: a monotone function);
any such column is a leak.  The closest columns by rank correlation are listed for each truth column (a column that merely correlates, such as the predicted volume with the sheet weight, is not a leak).  The header is also
searched for the forbidden name patterns; only `vol_ape` and `vol_signed` (errors of the VOLUME) may match.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np

TRUTH_COLS = ["true_mass_g", "true_kcal", "true_density_g_ml", "true_kcal_per_g", "mass_ape", "mass_signed", "kcal_ape", "kcal_signed", "mass_suspect", "kcal_ok", "kcal_pop", "any_mass_suspect"]
KEY = ["arm", "scene", "role", "gid", "pred_item"]
FORBIDDEN = re.compile(r"true_(mass|kcal|dens)|sheet|ape|signed|kcal_ok|kcal_pop|suspect", re.I)
ALLOWED_MATCHES = {"vol_ape", "vol_signed"}


def _rank(a: np.ndarray) -> np.ndarray:
    order = a.argsort(kind="mergesort")
    r = np.empty(len(a))
    r[order] = np.arange(len(a))
    vals, inv, cnt = np.unique(a, return_inverse=True, return_counts=True)
    s = np.zeros(len(vals))
    np.add.at(s, inv, r)
    return (s / cnt)[inv]


def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")                                                        # a name or any other text is not a number


def _num(rows: list[dict], col: str) -> np.ndarray:
    return np.array([np.nan if r.get(col) in ("", None) else _f(r[col]) for r in rows])


def _read(p) -> list[dict]:
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def join(par: list[dict], truth: list[dict]) -> list[tuple[dict, dict]]:
    """Pair every row of the PAR table with its row of the truth table (arm, scene, role, gid, pred_item and the occurrence number); both must hold the same rows."""
    def keyed(rows):
        seen: dict = {}
        out = {}
        for r in rows:
            k = tuple(str(r[c]) for c in KEY)
            seen[k] = seen.get(k, 0) + 1
            out[(*k, seen[k])] = r
        return out
    a, b = keyed(par), keyed(truth)
    if set(a) != set(b):
        raise SystemExit(f"REFUSED: the two tables do not hold the same rows ({len(a)} against {len(b)}; {len(set(a) ^ set(b))} keys differ)")
    return [(a[k], b[k]) for k in a]


def leakcheck(par: list[dict], truth: list[dict], rho_cut: float = 0.9999) -> dict:
    pairs = join(par, truth)
    P = [p for p, _ in pairs]
    T = [t for _, t in pairs]
    hdr = list(par[0].keys())
    cand = [c for c in hdr if c not in KEY and np.isfinite(_num(P, c)).sum() >= 20]
    tcols = [c for c in TRUTH_COLS if c in truth[0]]
    flags, closest = [], {}
    for t in tcols:
        tv = _num(T, t)
        cl = []
        for c in cand:
            cv = _num(P, c)
            ok = np.isfinite(cv) & np.isfinite(tv)
            if ok.sum() < 20:
                continue
            a, b = cv[ok], tv[ok]
            if np.std(b) == 0 or np.std(a) == 0:
                continue
            if np.allclose(a, b, rtol=1e-9, atol=1e-12):
                flags.append({"column": c, "truth": t, "relation": "equal"})
            nz = b != 0
            if nz.sum() >= 20:
                r = a[nz] / b[nz]
                if np.isfinite(r).all() and np.std(r) / max(abs(np.mean(r)), 1e-300) < 1e-6:
                    flags.append({"column": c, "truth": t, "relation": f"constant ratio {np.mean(r):.6g}"})
            if np.std(a - b) < 1e-9:
                flags.append({"column": c, "truth": t, "relation": "constant offset"})
            ra, rb = _rank(a), _rank(b)
            rho = float(np.corrcoef(ra, rb)[0, 1])
            cl.append((abs(rho), c, rho))
            if abs(rho) > rho_cut:
                flags.append({"column": c, "truth": t, "relation": f"identical ranks (rho {rho:.6f})"})
        closest[t] = [{"column": c, "rho": round(r, 3)} for _, c, r in sorted(cl, reverse=True)[:3]]
    named = [c for c in hdr if FORBIDDEN.search(c)]
    truth_named = [c for c in hdr if c in TRUTH_COLS]
    ok = not flags and set(named) <= ALLOWED_MATCHES and not truth_named
    return {"rows": len(par), "columns": len(hdr), "numeric_columns_compared": len(cand), "truth_columns": tcols, "flags": flags, "header_matches_of_forbidden_patterns": named,
            "columns_named_like_a_truth_column": truth_named, "closest_by_rank_correlation": closest, "ok": ok}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--par", type=Path, required=True)
    ap.add_argument("--truth", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    res = leakcheck(_read(a.par), _read(a.truth))
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("rows", "columns", "numeric_columns_compared", "flags", "header_matches_of_forbidden_patterns", "ok")}))
    if not res["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
