#!/usr/bin/env python3
"""Rehearsal 2: summary of the full-size comparison (counts, differences, rows, times, memory).  Reads cmp_<L>.json, cmprows_<L>_<root>.json and the /usr/bin/time files; writes finish_summary.txt and .json."""
import json, collections, pathlib
W = pathlib.Path("/home/nate/data/foodseg_main/confirm2/rehearsal2"); ROOTS = {"A": ("main", "v3b_nom"), "B": ("main", "rep2", "rep3")}
def tim(p):
    d = {}
    try:
        for ln in open(p):
            if "Elapsed" in ln: d["wall"] = ln.rsplit("): ", 1)[1].strip()
            elif "Maximum resident" in ln: d["peak_rss_mb"] = round(int(ln.split(":")[1]) / 1024)
            elif "User time" in ln: d["user_s"] = float(ln.split(":")[1])
            elif "Exit status" in ln: d["exit"] = int(ln.split(":")[1])
    except FileNotFoundError: d["missing"] = True
    return d
out, L_ = {"timings": {}, "layouts": {}}, []
for L in "AB":
    for k in ("identity", "score"): out["timings"][f"arms_{k}_{L}"] = tim(W / f"time_{k}_{L}.txt")
    out["timings"][f"recompute_{L}"] = tim(W / f"time_rec_{L}.txt")
L_.append("TIMINGS (/usr/bin/time -v inside the flock): " + json.dumps(out["timings"]))
for L in "AB":
    p = W / f"cmp_{L}.json"
    if not p.exists(): L_.append(f"layout {L}: no comparison file"); continue
    r = json.load(open(p)); c = r["counts"]; rows = r["rows"]; bad = [x for x in rows if x["status"] != "equal" and x["status"] != "unmapped"]
    L_.append(f"== LAYOUT {L}: compare counts {c}; compared {c['equal'] + c['different']}; mapping names without quantity {len(r['mapping_names_without_quantity'])}")
    byk = collections.Counter((x["kind"], x["status"]) for x in bad); L_.append("  differing by kind: " + json.dumps({f"{k}/{s}": n for (k, s), n in byk.items()}))
    grp = collections.defaultdict(list)
    for x in bad: grp[".".join(x["name"].split(".")[:2]) if x["name"].startswith("test.") else ".".join(x["name"].split(".")[:3])].append(x)
    for g, xs in sorted(grp.items()):
        L_.append(f"  [{g}] {len(xs)} differing; first: " + "; ".join(f"{x['name']} mine={str(x['mine'])[:30]} scorer={str(x.get('scorer', 'MISSING'))[:30]} ({x['kind']}, {x.get('class', '')})" for x in xs[:2]))
    out["layouts"][L] = {"counts": c, "differing": [{k: x.get(k) for k in ("name", "kind", "mine", "scorer", "path", "class", "mirrors")} for x in bad]}
    for root in ROOTS[L]:
        q = W / f"cmprows_{L}_{root}.json"
        if q.exists():
            d = json.load(open(q)); cols = {cn: v["n_different"] for cn, v in d["columns"].items() if v["n_different"]}
            L_.append(f"  ROWS {L}/{root}: mine {d['n_mine']} theirs {d['n_theirs']} joined {d['n_joined']} only_mine {d['n_only_mine']} only_theirs {d['n_only_theirs']} different cells {d['n_different_cells']} columns {cols} unmapped columns {len(d['unmapped_columns'])}")
            out["layouts"][L][f"rows_{root}"] = {k: d[k] for k in ("n_mine", "n_theirs", "n_joined", "n_only_mine", "n_only_theirs", "n_different_cells")} | {"columns_different": cols}
        else: L_.append(f"  ROWS {L}/{root}: no report")
(W / "finish_summary.txt").write_text("\n".join(L_) + "\n"); (W / "finish_summary.json").write_text(json.dumps(out, indent=1, default=str)); print("\n".join(L_)[:3000])
