"""docs/REAP_CHECK.md: every number of the document, read from the files that scripts/bouchet/reapcheck.sh wrote (results/reapcheck/<set>/) and from the committed lists / seal of the sets.

    python3 -B pipeline/tools/reapcheck_report.py            writes results/reapcheck/summary.json and prints it

Metadata only: scene ids, counts, modification times (epoch seconds) and the yes / no / NA of the item-list comparison; no scan, no pipeline output.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
R = REPO / "results" / "reapcheck"


def rd_tsv(p: Path, header=True):
    with open(p) as f:
        if header:
            return list(csv.DictReader(f, delimiter="\t"))
        return [ln.rstrip("\n").split("\t") for ln in f if ln.strip()]


def ids(p: Path) -> list[str]:
    return [ln.strip() for ln in p.read_text().splitlines() if ln.strip()]


def per_set(label: str) -> dict:
    d = R / label
    rows = rd_tsv(d / "rows.tsv", header=False)                      # sid set status attempt t_row t_start t_end job dish
    scenes = rd_tsv(d / "scenes.tsv")
    flags = {r[0]: (r[1], int(r[2])) for r in rd_tsv(d / "flags.tsv", header=False)}
    content = rd_tsv(d / "content.tsv") if (d / "content.tsv").exists() else []
    caps = sorted({c[:-3] for c in scenes[0] if c.endswith("_gt") and c != "stock_gt"})
    out = {
        "manifest_rows": len(rows), "accepted_rows": sum(1 for r in rows if r[2] == "accepted"), "scenes_with_accepted_row": len(scenes),
        "scenes_with_two_accepted_rows": sum(1 for r in scenes if int(r["n_acc"]) > 1), "by_dish": dict(Counter(r["dish"] for r in scenes)),
        "stock_gt_present": sum(1 for r in scenes if r["stock_gt"] != "NA"), "stock_spec_present": sum(1 for r in scenes if r["stock_spec"] != "NA"), "stock_raw_present": sum(1 for r in scenes if r["raw_new"] != "NA"),
        "captures": {c: {"gt_present": sum(1 for r in scenes if r[c + "_gt"] != "NA"), "qa_present": sum(1 for r in scenes if r[c + "_qa"] != "NA")} for c in caps},
        "codes": dict(sorted(Counter(k.split(":")[0] + (":*:" + k.split(":")[2] if k.startswith("C:") else "") for v, _ in flags.values() if v != "-" for k in v.split(",")).items())),
        "flagged_exclude": {s: v for s, (v, e) in sorted(flags.items()) if e == 1},
        "coded_only_b": sorted(s for s, (v, e) in flags.items() if v != "-" and e == 0),
        "scenes_accepted_via_retry": sum(1 for r in scenes if "1" in r["acc_attempts"].split(",")),
        "scenes_accepted_via_retry_and_reaped": sum(1 for r in scenes if "1" in r["acc_attempts"].split(",") and int(r["n_reap"]) > 0),
        "scenes_reaped": sum(1 for r in scenes if int(r["n_reap"]) > 0),
    }
    if content:
        out["content"] = {c: dict(Counter(r["same_instance"] for r in content if r["capture"] == c)) for c in caps}
        out["content_not_same"] = [f"{r['sid']}:{r['capture']}" for r in content if r["same_instance"] == "no"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(R / "summary.json"))
    a = ap.parse_args(argv)
    S: dict = {"sets": {k: per_set(k) for k in ("train", "confirm1", "val")}}
    ev = rd_tsv(R / "events_nightgen2.tsv", header=False)            # epoch type sid attempt tag extra
    reaps = [e for e in ev if e[1] == "REAP"]
    rowset: dict[str, list] = defaultdict(list)
    for k in ("train", "confirm1", "val"):
        for r in rd_tsv(R / k / "rows.tsv", header=False):
            rowset[r[0]].append((k, r[2]))
    byset: dict[str, dict] = defaultdict(lambda: {"reap_lines": 0, "claims": set(), "scenes_with_accepted_row": set()})
    for e in reaps:
        k = rowset[e[2]][0][0] if e[2] in rowset else "no manifest row (" + {"990": "confirm", "991": "confirm", "992": "val", "993": "val", "994": "train", "995": "train"}[e[2][1:4]] + " id range)"
        b = byset[k]
        b["reap_lines"] += 1
        b["claims"].add(f"{e[2]}.a{e[3]}")
        if any(st == "accepted" for _, st in rowset.get(e[2], [])):
            b["scenes_with_accepted_row"].add(e[2])
    S["reaper"] = {"log_events": len(ev), "events_by_type": dict(Counter(e[1] for e in ev)), "reap_lines": len(reaps), "distinct_claims": len({(e[2], e[3]) for e in reaps}),
                   "first_reap_epoch": min(int(float(e[0])) for e in reaps), "last_reap_epoch": max(int(float(e[0])) for e in reaps),
                   "by_set": {k: {"reap_lines": v["reap_lines"], "distinct_claims": len(v["claims"]), "scenes_with_accepted_row": sorted(v["scenes_with_accepted_row"])} for k, v in sorted(byset.items())}}
    # was the generation of the reaped claim still running when the reaper released it? (its worker's end line comes after the reap line)
    cls = Counter()
    running = []
    for e in reaps:
        t, sid, att = float(e[0]), e[2], e[3]
        gens = [g for g in ev if g[1] == "GEN" and g[2] == sid and g[3] == att and float(g[0]) <= t]
        if not gens:
            cls["no generation line before the reap"] += 1
            continue
        g = gens[-1]
        ends = [x for x in ev if x[1] in ("GENOK", "GENFAIL") and x[2] == sid and x[3] == att and x[4] == g[4] and float(x[0]) >= float(g[0])]
        if ends and float(ends[0][0]) <= t:
            cls["generation had ended before the reap (stale claim: the designed case)"] += 1
        elif ends:
            cls["worker logged the end of its generation AFTER the reap (it was alive when its claim was released)"] += 1
            running.append({"claim": f"{sid}.a{att}", "reap_epoch": int(t), "gen_start_epoch": int(float(g[0])), "gen_end_epoch": int(float(ends[0][0])), "end_event": ends[0][1], "end_extra": ends[0][5]})
        else:
            cls["no end line of that generation in the log (worker killed or line lost)"] += 1
    S["reaper"]["reap_lines_by_state_of_the_generation"] = dict(cls)
    S["reaper"]["reaps_of_running_generations"] = running
    acc_rows = Counter((r[0], r[3]) for k in ("train", "confirm1", "val") for r in rd_tsv(R / k / "rows.tsv", header=False) if r[2] == "accepted")
    acc_ev = Counter((e[2], e[3]) for e in ev if e[1] == "ACC")
    S["reaper"]["accepted_rows_without_log_line"] = sorted(f"{s}.a{a_}" for (s, a_) in acc_rows if (s, a_) not in acc_ev)
    # the first sealed set
    seal = json.loads((REPO / "results/confirm/sealed/SEAL.json").read_text())
    sealed, s9, e2 = set(seal["scene_ids"]), set(seal["s9"]["scenes"]), set(seal["e2only_ids"])
    c1 = S["sets"]["confirm1"]
    flagged, coded = set(c1["flagged_exclude"]), set(c1["flagged_exclude"]) | set(c1["coded_only_b"])
    scenes = {r["sid"]: r for r in rd_tsv(R / "confirm1" / "scenes.tsv")}
    content = {r["sid"]: r for r in rd_tsv(R / "confirm1" / "content.tsv")}
    seal_epoch = None
    import datetime
    seal_epoch = int(datetime.datetime.strptime(seal["sealed_at"].split(" ")[0], "%Y-%m-%dT%H:%M:%S%z").timestamp())
    stock_new = {s: max(int(scenes[s][k]) for k in ("stock_gt", "stock_spec", "raw_new", "scan_new", "spec_new") if scenes[s][k] != "NA") for s in sealed}
    S["sealed"] = {"n_scenes": len(sealed), "n_s9": len(s9), "n_e2only": len(e2), "flagged_in_sealed": sorted(flagged & sealed), "coded_in_sealed": sorted(coded & sealed),
                   "flagged_in_s9_or_e2only": sorted(flagged & (s9 | e2)), "coded_in_s9_or_e2only": sorted(coded & (s9 | e2)),
                   "flagged_ids": sorted(flagged), "flagged_dish": {s: scenes[s]["dish"] for s in sorted(flagged)},
                   "content_same_instance": dict(Counter(content[s]["same_instance"] for s in sealed)),
                   "with_T2_gt": sum(1 for s in sealed if scenes[s]["T2_gt"] != "NA"), "with_T2_qa": sum(1 for s in sealed if scenes[s]["T2_qa"] != "NA"), "with_stock_raw": sum(1 for s in sealed if scenes[s]["raw_new"] != "NA"),
                   "min_margin_T2_gt_minus_newest_stock_file_s": min(int(scenes[s]["T2_gt"]) - max(int(scenes[s][k]) for k in ("stock_gt", "stock_spec", "raw_new") if scenes[s][k] != "NA") for s in sealed),
                   "seal_epoch": seal_epoch, "latest_stock_file_epoch": max(stock_new.values()), "latest_T2_gt_epoch": max(int(scenes[s]["T2_gt"]) for s in sealed),
                   "sealed_scenes_with_file_newer_than_seal": sorted(s for s in sealed if max(stock_new[s], int(scenes[s]["T2_gt"])) > seal_epoch)}
    # the validation set
    val = S["sets"]["val"]
    vf = list(val["flagged_exclude"])
    lists = {"val_plates_both": REPO / "results/valcap/val_plates_both.txt", "val_plates_strict": REPO / "results/valcap/val_plates_strict.txt",
             "val_plates_rep2_ok": REPO / "results/valrep/val_plates_rep2_ok.txt", "val_plates_rep3_ok": REPO / "results/valrep/val_plates_rep3_ok.txt", "val_plates_3valid": REPO / "results/valrep/val_plates_3valid.txt"}
    st = {r["scene"]: r for r in rd_tsv(REPO / "results/valcap/scene_table.tsv")}
    S["validation_flagged"] = {s: {"codes": val["flagged_exclude"][s], "n_items": int(st[s]["n_items"]), "recipe": st[s]["recipe"], "in_list": {k: (s in set(ids(p))) for k, p in lists.items()},
                                   "list_sizes": {k: len(ids(p)) for k, p in lists.items()}} for s in vf}
    Path(a.out).write_text(json.dumps(S, indent=1, sort_keys=True) + "\n")
    print(json.dumps(S, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
