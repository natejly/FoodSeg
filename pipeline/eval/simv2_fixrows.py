"""Re-write manifest rows of v2 scenes that were finalized by a finisher link still running the pre-recipe code (no `recipe` key), docs/NIGHTGEN.md.

    python -m eval.simv2_fixrows --manifest M --sids s960000,s970000 --gen GEN --qa QA --var VAR --plan PLAN --state ST --scripts-dir DIR --variants tdm,tdclean,lidclean

Each listed scene's row is rebuilt with the current eval.nightgen_manifest (same inputs the finisher uses), keeping the old row's t_row / fin_secs, spliced in place
(atomic rename).  Prints the number of rows before / after so a concurrent append can be spotted.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile


def main() -> None:
    ap = argparse.ArgumentParser()
    for k in ("manifest", "sids", "gen", "qa", "var", "plan", "state", "scripts-dir", "variants"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--rejected-dir", default=None, help="REJ root ($S/nightgen/rejected): needed for rows with status rejected")
    a = ap.parse_args()
    sids = a.sids.split(",")            # "s960000" (the only row of the scene) or "s970001:0" (the row of that attempt)
    new = {}
    for key in sids:
        sid, _, att = key.partition(":")
        old = [r for r in (json.loads(l) for l in open(a.manifest) if f'"scene": "{sid}"' in l) if not att or r["attempt"] == int(att)]
        assert len(old) == 1 and old[0]["status"] in ("accepted", "rejected"), (sid, len(old))
        st = old[0]["status"]
        extra = ["--rejected", f"{a.rejected_dir}/{sid}.a{old[0]['attempt']}"] if st == "rejected" else []
        tmp = tempfile.mktemp(suffix=".jsonl")
        subprocess.run([sys.executable, "-m", "eval.nightgen_manifest", "row", "--sid", sid, "--attempt", str(old[0]["attempt"]), "--status", st, "--gen", a.gen, "--qa", a.qa,
                        "--var", a.var, "--plan", a.plan, "--state", a.state, "--out", tmp, "--variants", a.variants, "--scripts-dir", a.scripts_dir, "--fin-secs", str(old[0].get("fin_secs") or 0)] + extra, check=True)
        r = json.loads(open(tmp).read())
        os.remove(tmp)
        r["t_row"] = old[0]["t_row"]
        r["row_rewritten_by"] = "eval.simv2_fixrows (finalized by a finisher link without recipe support)"
        assert r.get("recipe") == "v2", r.get("recipe")
        if st == "rejected" and r["qa"]["status"] == "none":      # the finisher deletes qa/<sid>.json on rejection; the copy in rejected/<sid>.aK/qa.json and the old row keep the verdict
            r["qa"] = old[0]["qa"] if old[0]["qa"]["status"] != "none" else r["qa"]
            q = f"{a.rejected_dir}/{sid}.a{old[0]['attempt']}/qa.json"
            if r["qa"]["status"] == "none" and os.path.exists(q):
                qq = json.load(open(q))
                r["qa"] = {"status": qq.get("status"), "failed": qq.get("failed") or [], "warned": qq.get("warned") or []}
        new[key] = r
    lines = open(a.manifest).read().splitlines()
    out = []
    for l in lines:
        rr = json.loads(l)
        key = next((k for k in sids if rr["scene"] == k.partition(":")[0] and (not k.partition(":")[2] or rr["attempt"] == int(k.partition(":")[2]))), None)
        out.append(json.dumps(new[key]) if key else l)
    tmpm = a.manifest + ".fix"
    open(tmpm, "w").write("\n".join(out) + "\n")
    n_now = len(open(a.manifest).read().splitlines())
    print("rows before", len(lines), "now", n_now)
    if n_now != len(lines):
        print("manifest grew during the rewrite: NOT replaced; rerun")
        return
    os.replace(tmpm, a.manifest)
    print("rewrote", sids)


if __name__ == "__main__":
    main()
