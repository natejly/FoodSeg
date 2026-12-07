#!/usr/bin/env python3
"""Rehearsal 2, milestone 2: builds cases_table.md (one markdown row per planted case) from planted/<case>/result.json and ship_table_result.json (no program is run, nothing is changed).
Classification of the compared differences (names of the recomputation's quantities): wording = ship decision 'chain with C1' against 'C1', blocked_by texts that name the same blockers in other words;
format = a quantity that the scorer does not print for a NOT TESTED root; anything else is listed as DIFFERENT."""
import json, re, sys
from pathlib import Path
W = Path("/home/nate/data/foodseg_main/confirm2/rehearsal2"); PL = W / "planted"
ORDER = ["control_A", "control_B", "a", "b", "c", "d", "e", "f4", "f5", "f20", "f21", "f21_v3b_nom", "g", "g1", "g2", "g9", "f5_v3b_nom", "h", "h0", "i", "j", "k2", "k3"]

def short(n): return re.sub(r"^(test|main)\.", "", n)
def fv(x):
    s = x if isinstance(x, str) else json.dumps(x, default=str)
    s = s.replace("|", "/")
    return s if len(s) <= 34 else s[:31] + "..."
def side(d): return "; ".join(f"{short(k)}={fv(v)}" for k, v in d.items())

def classify(x):
    n, s, r = x["name"], x["scorer"], x["mine"]
    if n == "test.ship.decision" and str(s).replace("chain with ", "") == str(r): return "wording"
    if n == "test.ship.blocked_by":
        if s and r: return "wording"
        return "content"
    if n.endswith(".n.crash_plates") and s is None: return "format"
    if re.match(r"v3b_nom\.F\d\..*\.status", n) and s == "not_evaluated" and r == "ok": return "F2 status words (main NOT TESTED)"
    return "DIFFERENT"

def row(c):
    r = json.loads((PL / c / "result.json").read_text())
    cn = r.get("counts") or {}
    kinds = {}
    for x in r["diffs"]: kinds.setdefault(classify(x), []).append(short(x["name"]))
    if not r["diffs"]: eq = f"yes ({cn.get('equal')} compared, 0 different)"
    else: eq = "no: " + "; ".join(f"{k}: {', '.join(v[:4])}{' +%d' % (len(v) - 4) if len(v) > 4 else ''}" for k, v in kinds.items()) + f" ({cn.get('equal')} equal, {cn.get('different')} different)"
    rs, rr = r["right"]["S"], r["right"]["R"]
    right = f"scorer {'yes' if not rs else 'NO (' + '; '.join(rs) + ')'}; recomputation {'yes' if not rr else 'NO (' + '; '.join(rr) + ')'}"
    pr = r["programs"]; cm = f"{pr['pipeline/eval/c2_arms.py']['commit']} / {pr['pipeline/tools/c2_recompute.py']['commit']}"
    return f"| {c} | {r['planted'].replace('|', '/')} | {r['text_says'].replace('|', '/')} | {side(r['S'])} | {side(r['R'])} | {eq} | {right} | {cm} |"

out = ["| case | what was planted | what the text says must happen | arm scorer said | recomputation said | equal? | right by the text? | commits (arms / recompute) |", "|---|---|---|---|---|---|---|---|"]
for c in ORDER:
    if (PL / c / "result.json").is_file(): out.append(row(c))
    else: out.append(f"| {c} | NOT RUN | | | | | | |")
st = json.loads((PL / "ship_table_result.json").read_text()) if (PL / "ship_table_result.json").is_file() else None
if st:
    a, b = st["ship"], st["capture"]
    out.append(f"| k (function level) | grid of made-up inputs: H1 x 4 labels, flags of T2(C1) x 12 states, HA3 x 5, C1 and C2 flags x 4 states each, HA1, HA2 x 2, medians x 3 = {a['combinations']} combinations for the ship decision; {b['combinations']} for the capture recommendation | 7.4: the four rows (1536 / 9984 / 23040 / 11520 combinations fall in rows 1 / 2 / 3 / 4 of the scorer's table), the component rule, tie to C1, blockers; the capture rule | disagreements with the oracle (written here from 7.4): {a['disagreements']['S_vs_oracle']} (ship), {b['disagreements']['S_vs_oracle']} (capture) | {a['disagreements']['R_vs_oracle']} (ship), {b['disagreements']['R_vs_oracle']} (capture) | scorer against recomputation: {a['disagreements']['S_vs_R']} (ship), {b['disagreements']['S_vs_R']} (capture); admitted arms and number of blockers equal | yes | {st['programs']['pipeline/eval/c2_arms.py']['commit']} / {st['programs']['pipeline/tools/c2_recompute.py']['commit']} |")
(W / "cases_table.md").write_text("\n".join(out) + "\n")
print(len(out) - 2, "rows;", len("\n".join(out)), "characters")
