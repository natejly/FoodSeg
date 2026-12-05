"""Robustness check after a generation defect (docs/REAP_CHECK.md): the primary contrast C1 = FROZEN1 - BASE of the first sealed set, recomputed from the PUBLISHED rows with scenes removed.

NOT a new result: no scan, no pipeline run, no re-scoring; the rows of `results/confirm/main` are filtered by scene id and the scorer's own statistic is applied (`eval.frozen_score.boot2`: median of the per-item
strict APE, difference FROZEN1 - BASE over the common (scene, gid) rows, scene-clustered percentile bootstrap, `np.random.default_rng(0)`, B = 10000), exactly as `contrast()` does for `median_ape`.

    python3 -B pipeline/tools/reapcheck_recompute.py --rows results/confirm/main --summary results/confirm/main/summary.json \
        --remove flagged=results/reapcheck/confirm1/flagged.txt --remove coded=results/reapcheck/confirm1/coded.txt --out results/reapcheck/confirm1_primary_recompute.json

With no --remove the published number must be reproduced exactly (the script says so and fails otherwise when --summary is given).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import frozen_score as fs  # noqa: E402


def read_ids(p) -> set[str]:
    return {ln.strip() for ln in Path(p).read_text().splitlines() if ln.strip()}


def c1(items: list[dict], scenes: list[dict], B: int, remove=()) -> dict:
    """The primary contrast on the rows of the scenes that are not in `remove`."""
    rm = set(remove)
    in_rows = {r["scene"] for r in items}
    it = [r for r in items if r["scene"] not in rm]
    sc = [r for r in scenes if r["scene"] not in rm]
    R = fs.Rows(it, sc)
    assert R.keys("FROZEN1") == R.keys("BASE"), "FROZEN1 and BASE do not hold the same (scene, gid) rows"
    x, lab = R.item_vec("FROZEN1", "ape")
    y, _ = R.item_vec("BASE", "ape")
    out = fs.boot2(x, y, lab, np.median, B)
    out.update(median_ape_frozen1=float(np.median(x)), median_ape_base=float(np.median(y)), removed_requested=len(rm), removed_present_in_rows=sorted(rm & in_rows))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rows", required=True, help="directory with rows_items.csv and rows_scenes.csv (results/confirm/main)")
    ap.add_argument("--summary", help="the published summary.json: the unremoved recomputation must equal its H1 / C1 numbers")
    ap.add_argument("--remove", action="append", default=[], metavar="NAME=FILE", help="a list of scene ids (one per line) to remove; may be repeated; each gives one extra row of the output")
    ap.add_argument("--B", type=int, default=fs.B_DEFAULT)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = Path(a.rows)
    items, scenes = fs.read_csv(rows / "rows_items.csv"), fs.read_csv(rows / "rows_scenes.csv")
    res = {"label": "robustness check after a generation defect, not a new result", "rows": str(rows), "B": a.B, "statistic": "median strict APE(FROZEN1) - median strict APE(BASE), scene-clustered percentile bootstrap, default_rng(0)"}
    res["published_rows_unchanged"] = c1(items, scenes, a.B)
    if a.summary:
        pub = json.loads(Path(a.summary).read_text())["contrasts"]["C1"]["median_ape"]
        got = res["published_rows_unchanged"]
        ok = all(abs(got[k] - pub[k]) < 1e-9 for k in ("point", "lo", "hi")) and got["n"] == pub["n"] and got["n_scenes"] == pub["n_scenes"]
        res["reproduces_published"] = bool(ok)
        res["published"] = {k: pub[k] for k in ("n", "n_scenes", "point", "lo", "hi")}
        if not ok:
            print("FAIL: the unremoved recomputation does not reproduce the published C1", got, pub, file=sys.stderr)
    res["removed"] = {}
    for spec in a.remove:
        name, _, path = spec.partition("=")
        ids = read_ids(path)
        res["removed"][name] = {"list": path, **c1(items, scenes, a.B, ids)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    for k, v in [("published rows", res["published_rows_unchanged"])] + list(res["removed"].items()):
        print(f"{k}: n_items {v['n']}, n_scenes {v['n_scenes']}, FROZEN1 - BASE {v['point']:+.2f} [{v['lo']:+.2f}, {v['hi']:+.2f}] points (medians {v['median_ape_frozen1']:.2f} vs {v['median_ape_base']:.2f}); removed scenes present in the rows: {v['removed_present_in_rows']}")
    return 0 if res.get("reproduces_published", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
