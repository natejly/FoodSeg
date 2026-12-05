"""namer2_fallback: price the names the nutrition table cannot price with the pipeline's OWN kcal fallback (foodscan.kcal_fallback: the shipped LLM ingredient breakdown, vLLM Qwen3-VL-8B,
cached by name), adding the answers to a cache file (docs/NAMER2.md 0.5: a name without a table row is priced by the fallback, the same for every arm).

    python -m eval.namer2_fallback --names FILE --cache-in FILE --cache-out FILE [--report FILE]

Cluster job (it needs OPENAI_BASE_URL of a vLLM server of Qwen/Qwen3-VL-8B-Instruct: scripts/bouchet/nm2_kfb.sbatch).  FILE = one name per line.  --cache-out starts as a copy of --cache-in and receives the new
answers through kcal_fallback.cache_put.  Same guard as eval.frozen_run.stage_price: the 'endpoint down' flag is cleared before every name; a name whose answer failed because of the SERVER (call failed,
unreachable, empty answer, no endpoint) is listed and makes the exit code 3 (the cache is written; a re-run asks exactly those names).  Exit 0: every name has an answer or a table row.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

SERVER_FAILURE = ("LLM call failed", "empty LLM answer", "LLM endpoint unreachable", "no LLM endpoint configured")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", type=Path, required=True)
    ap.add_argument("--cache-in", type=Path, required=True)
    ap.add_argument("--cache-out", type=Path, required=True)
    ap.add_argument("--report", type=Path, default=None)
    a = ap.parse_args(argv)
    a.cache_out.parent.mkdir(parents=True, exist_ok=True)
    if a.cache_in.exists() and a.cache_in.resolve() != a.cache_out.resolve():
        shutil.copyfile(a.cache_in, a.cache_out)
    os.environ["KCAL_FALLBACK_CACHE"] = str(a.cache_out)                    # before foodscan.kcal_fallback reads it
    os.environ.setdefault("NAMING_MODEL", "Qwen/Qwen3-VL-8B-Instruct")      # the cache key's model: the fallback LLM of the adopted pipeline
    from foodscan import kcal_fallback, main as M, matching
    matching.set_level(M.SETTINGS["matching"])
    names = sorted({ln.strip() for ln in a.names.read_text().splitlines() if ln.strip()})
    rep, failed = [], []
    for nm in names:
        kcal_fallback._DOWN[0] = False
        per100, prov, warn = kcal_fallback.price_per100(nm)
        kind = prov.get("kind")
        reason = str(prov.get("fallback_reason") or "")
        rep.append({"name": nm, "kind": kind, "reason": reason or None, "kcal_per_100g": (per100 or {}).get("kcal")})
        if kind not in ("table", "llm_ingredients") and reason.startswith(SERVER_FAILURE):
            failed.append(nm)
    out = {"names": len(names), "by_kind": {k: sum(1 for r in rep if r["kind"] == k) for k in sorted({r["kind"] for r in rep})}, "server_failures": failed, "rows": rep}
    if a.report:
        a.report.parent.mkdir(parents=True, exist_ok=True)
        a.report.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("names", "by_kind", "server_failures")}))
    return 3 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
