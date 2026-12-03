#!/usr/bin/env python3
"""Packets for a Claude-agent arm of P6 (coordinator runs it; this script only prepares and ingests). Same sandbox and layout as docs/DENSITY_AGENT.md.

    cd pipeline
    PYTHONPATH=. python tools/kcalpath_packets.py build --names /tmp/kcalpath/names/tune_all.txt [/tmp/kcalpath/names/test_all.txt ...] --arm P6_names
        -> /tmp/densagent_run/runs/P6_names/all/<opaque id>/task.md (one packet per unique food NAME; the id is sha256(salt + name)[:10], the id -> name map is in
           /tmp/densagent_private/kcalpath_p6_ids.json, outside the run tree), plus /tmp/densagent_run/data/kcal_per_ml.csv (the P2 table, sanitized: no dataset value)
    run one agent per packet:   scripts/densagent_sandbox.sh P6_names all <id> <agent command>     (answer.json is written into the packet dir)
    PYTHONPATH=. python tools/kcalpath_packets.py ingest --arm P6_names --out /tmp/kcalpath/p6/claude_agent.jsonl
        -> JSONL in the format of eval.kcalpath_p6 (valid, answer, resolved from table rows) so `kcalpath_run --p6 FILE` can score it

The packet holds only the food name and the instruction: no weight, kcal, category, volume or image of any evaluation item.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import secrets
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import kcalpath_p6 as P  # noqa: E402

RUN = Path("/tmp/densagent_run")
PRIV = Path("/tmp/densagent_private")
SALT = PRIV / "kcalpath_p6_salt"
IDS = PRIV / "kcalpath_p6_ids.json"
FR = "python3 /tmp/densagent_run/food_ref.py --data /tmp/densagent_run/data"

TOOLS = f"""## Tools (shell, read-only reference tables)
- `{FR} search-nutrition "<query>" [-k 15]`      (FNDDS kcal per 100 g with food codes)
- `{FR} nutrition <food_code>`
- `{FR} search-density "<query>" [-k 15]`        (bulk density rows from five sources, with provenance)
- `{FR} density-stats "<query>"`
- `{FR} kinds`
- kcal per mL table: `grep -i "<word>" /tmp/densagent_run/data/kcal_per_ml.csv` (columns food_code,description,kcal_per_100g,density_g_ml,kcal_per_ml,source,strict,basis)
Use these in place of the tool names mentioned in the instruction below (search_nutrition = search-nutrition, search_density = search-density, search_kcal_per_ml = grep on the csv)."""


def task_md(name: str) -> str:
    schema = json.dumps(P.ANSWER_SCHEMA, indent=1)
    return (f"# Task: build bulk density and energy density for one food from reference tables\n\n{TOOLS}\n\n## Instruction\n\n{P.SYSTEM}\n\n"
            f"## Food\n\nFood: {name}\n\n## Answer\n\nWrite ONLY one JSON object (no prose) to `answer.json` in the current directory, matching this JSON schema:\n```json\n{schema}\n```\n"
            "Only use the files in this packet and the reference tables. Do not read other files on this machine, do not look for any dataset or answer key.\n")


def ids_for(names):
    PRIV.mkdir(parents=True, exist_ok=True)
    if not SALT.exists():
        SALT.write_text(secrets.token_hex(16))
    salt = SALT.read_text().strip()
    return {n: "p6_" + hashlib.sha256((salt + n.lower()).encode()).hexdigest()[:10] for n in names}


def build(a):
    names = []
    seen = set()
    for f in a.names:
        for it in P.read_names(f):
            if P.norm_name(it["name"]) not in seen:
                seen.add(P.norm_name(it["name"]))
                names.append(it["name"])
    m = ids_for(names)
    root = RUN / "runs" / a.arm / "all"
    for n, i in m.items():
        d = root / i
        d.mkdir(parents=True, exist_ok=True)
        (d / "task.md").write_text(task_md(n))
    src = Path("/tmp/kcalpath/kcal_per_ml.csv")
    if src.exists():
        (RUN / "data").mkdir(parents=True, exist_ok=True)
        shutil.copy(src, RUN / "data" / "kcal_per_ml.csv")
    IDS.write_text(json.dumps({i: n for n, i in m.items()}, indent=1))
    print(f"{len(m)} packets under {root}; id map {IDS}; run: scripts/densagent_sandbox.sh {a.arm} all <id> <command>")


def ingest(a):
    from tools import kcalpath_llm as L
    tb = L.ToolBox("/tmp/densagent_run/data", "/tmp/kcalpath/kcal_per_ml.csv")
    m = json.loads(IDS.read_text())
    root = RUN / "runs" / a.arm / "all"
    n_ok = n_bad = n_miss = 0
    with open(a.out, "w") as fo:
        for i, name in m.items():
            f = root / i / "answer.json"
            if not f.exists():
                n_miss += 1
                continue
            p = P.parse_answer(f.read_text())
            resolved = P.resolve(p["answer"], tb) if p["valid"] else None
            n_ok += p["valid"]
            n_bad += not p["valid"]
            fo.write(json.dumps(dict(uid=P.norm_name(name), name=name, variant="claude_agent", model="claude-agent", status="ok", valid=p["valid"], parse_mode=p["mode"], errors=p["errors"],
                                     warnings=p["warnings"], answer=p["answer"], resolved=resolved, raw_text=None if p["valid"] else f.read_text()[:2000])) + "\n")
    print(f"ingested valid {n_ok}, invalid {n_bad}, no answer {n_miss}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--names", nargs="+", required=True)
    b.add_argument("--arm", default="P6_names")
    i = sub.add_parser("ingest")
    i.add_argument("--arm", default="P6_names")
    i.add_argument("--out", required=True)
    a = ap.parse_args()
    {"build": build, "ingest": ingest}[a.cmd](a)


if __name__ == "__main__":
    main()
