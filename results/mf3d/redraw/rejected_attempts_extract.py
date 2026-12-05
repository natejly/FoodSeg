"""One row per rejected attempt of the EASY-single set, from the chain's lists/summary.json.

Usage (stdlib only):
    python3 -I rejected_attempts_extract.py ../capture/summary_final.json > rejected_attempts_final.tsv

Columns: sid, attempt, seed, phase (first_pass = attempts 0 and 1, redraw = attempts 2 and later),
failed_T2 / failed_T6 / failed_stock (the capture QA gates that failed, '-' = none),
scene_status (the scene's status in that summary), attempt_used (the accepted attempt, '-' if none).
No volume estimate is read: the summary holds capture QA outcomes only.
"""
import json
import sys


def main(path):
    summary = json.load(open(path))
    print("\t".join(["sid", "attempt", "seed", "phase", "failed_T2", "failed_T6", "failed_stock",
                     "scene_status", "attempt_used"]))
    for sid in sorted(summary["scenes"]):
        scene = summary["scenes"][sid]
        for an in sorted(scene.get("attempts") or {}, key=int):
            att = scene["attempts"][an]
            if att.get("status") != "failed":
                continue
            fg = att.get("failed_gates") or {}

            def gates(cap):
                return ",".join(g.replace("gate:", "") for g in fg.get(cap, [])) or "-"

            used = scene.get("attempt_used")
            print("\t".join([sid, str(an), str(att["seed"]), "first_pass" if int(an) < 2 else "redraw",
                             gates("T2"), gates("T6"), gates("stock"), str(scene.get("status")),
                             "-" if used is None else str(used)]))


if __name__ == "__main__":
    main(sys.argv[1])
