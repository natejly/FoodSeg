#!/usr/bin/env python3
"""Rehearsal 2: the arm scorer's summary_arms.json plus a `_view` block with values that the scorer prints in another form.  The translations are done HERE (not in either program):
  _view.flags.<arm>.<n>      'not_evaluated' if the scorer's flag record says evaluated = false, else 'raised' if n is in the scorer's `flagged` list of that arm, else 'ok'  (the recomputation's three status words);
  _view.flag5_raised.<arm>   True if flag 5 is in that list;
  _view.changed_ids          the changed found items of D4 as 'scene/gN' (from flags.T2_C1.5.items), sorted;
  _view.roots.<root>.crashed_plates   the number of crashed plates (the scorer's facts hold the list).
  _view.flag_checks          the cases where the scorer's own `holds` disagrees with `flagged` (should be empty).
usage: scorer_view.py IN OUT"""
import json, sys
sc = json.load(open(sys.argv[1]))
v = {"flags": {}, "flag5_raised": {}, "roots": {}, "changed_ids": None, "flag_checks": []}
for arm, d in sc.get("flags", {}).items():
    fl = {int(x) for x in d.get("flagged", [])}
    v["flags"][arm] = {str(n): ("not_evaluated" if d.get(str(n), {}).get("evaluated") is False else ("raised" if n in fl else "ok")) for n in range(1, 6)}
    v["flag5_raised"][arm] = 5 in fl
    for n in range(1, 6):
        e = d.get(str(n), {})
        if (e.get("holds") is True) != (n in fl) or e.get("evaluated") is False:
            v["flag_checks"].append(f"{arm} flag {n}: holds={e.get('holds')} evaluated={e.get('evaluated')} in flagged={n in fl}")
it = sc.get("flags", {}).get("T2_C1", {}).get("5", {}).get("items")
if isinstance(it, list):
    v["changed_ids"] = sorted(f"{x['scene']}/g{x['gid']}" for x in it)
for R, d in sc.get("roots", {}).items():
    f = d.get("facts", {})
    cp = f.get("crashed_plates")
    v["roots"][R] = {"crashed_plates": len(cp) if isinstance(cp, (list, dict)) else cp, "facts_keys": sorted(f)}
sc["_view"] = v
json.dump(sc, open(sys.argv[2], "w"))
print("flags", {a: v["flags"][a] for a in v["flags"]}, "| changed_ids", None if v["changed_ids"] is None else len(v["changed_ids"]), "| flag_checks", v["flag_checks"])
for R, d in v["roots"].items(): print("root", R, "crashed_plates", d["crashed_plates"], "facts keys", d["facts_keys"])
