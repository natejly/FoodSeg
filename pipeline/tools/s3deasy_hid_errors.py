"""s3deasy_hid_errors: the S_hid errors of the fit cells, as counts (docs/S3D_EASY.md 0.10.7: `hid_error` entries are caught per view; the gate `tools.s3deasy_fit_summary` counts them and wants 0).

    python -m tools.s3deasy_hid_errors --fits /home/nate/data/foodseg_main/s3deasy/fits --out results/s3deasy/checks/hid_errors.json

Per cell with at least one `hid_error`: scene, cell tag, the number of views, of views with an error, of views aligned (`arms.S_hid.n`), whether S_hid fell back and why; and the distinct error messages with their counts.  Counts and messages only: a cell that
has an error is reported here and stays in the analysis; nothing is dropped or re-run.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def summarize(fits_dir: Path) -> dict:
    cells, msgs, n_cells = [], Counter(), 0
    for f in sorted(Path(fits_dir).glob("*/*.json")):
        j = json.loads(f.read_text())
        n_cells += 1
        pv = j.get("per_view", {})
        errs = [v["hid_error"] for v in pv.values() if "hid_error" in v]
        if not errs:
            continue
        msgs.update(errs)
        h = j.get("arms", {}).get("S_hid", {}) or {}
        cells.append({"cell": f.parent.name, "scene": f.stem, "views": len(pv), "views_with_error": len(errs), "views_aligned": int(sum("hid" in v for v in pv.values())), "s_hid_n": h.get("n"),
                      "s_hid_fallback": bool(h.get("fallback")), "s_hid_why": h.get("why", ""), "s_hid_has_volume": h.get("volume_ml") is not None})
    scenes = sorted({c["scene"] for c in cells})
    return {"n_cells": n_cells, "cells_with_error": len(cells), "views_with_error": int(sum(c["views_with_error"] for c in cells)), "scenes": scenes, "messages": dict(msgs),
            "max_views_with_error_in_a_cell": max((c["views_with_error"] for c in cells), default=0), "min_views_aligned_in_an_affected_cell": min((c["views_aligned"] for c in cells), default=None),
            "cells_with_fallback": int(sum(c["s_hid_fallback"] for c in cells)), "cells_without_s_hid_volume": int(sum(not c["s_hid_has_volume"] for c in cells)), "cells": cells}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fits", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    s = summarize(a.fits)
    a.out.write_text(json.dumps(s, indent=1) + "\n")
    print({k: v for k, v in s.items() if k != "cells"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
