#!/usr/bin/env python3
"""Rehearsal 2: prints the counts and EVERY difference of a `compare` report.  usage: diffs.py TAG cmp.json"""
import json, sys
r = json.load(open(sys.argv[2]))
print(f"== {sys.argv[1]}: counts {r['counts']} ; mapping names without quantity {len(r.get('mapping_names_without_quantity', []))}")
for row in r["rows"]:
    if row["status"] in ("different", "missing_in_scorer"):
        print(f"  {row['status'].upper()} {row['name']} | mine {json.dumps(row.get('mine'))[:110]} | scorer {json.dumps(row.get('scorer'))[:110]} | {row.get('kind')} | {row.get('class')} | mirrors {row.get('mirrors')}")
