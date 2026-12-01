"""GPT as the plated NAMING stage, zero-shot (results/gpt_naming/PREREG.md). Reuses the OpenAI runner of eval.agentic_food (batch, cache, cost).

    cd pipeline && .venv/bin/python -m eval.gpt_naming q0                      # Q0 = stored local-VLM names (signals h0) -> results/gpt_naming/{tune,test}/names/Q0
    python -m eval.gpt_naming est CROPS [--detail high]                         # 3 TUNE scenes x 2 models, synchronous: token / cost estimate (PAID, tiny)
    python -m eval.gpt_naming run CROPS SPLIT MODEL [--detail high]             # batch run of one split with one model (PAID)
    python -m eval.gpt_naming pairs SPLIT [MODELS]                              # (name, GT) pairs not yet judged -> pairs_<split>.json for the Bouchet judge
    python -m eval.gpt_naming score tune|test [PICK]                            # tables (CPU)
    python -m eval.gpt_naming replay SPLIT                                      # exact-match rate of names vs dev SAM prompts
Key: OPENAI_API_KEY from the repo .env, never printed. Only synthetic plated dev crops are sent; no GT label, scene id or dataset name is in any prompt.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import agentic_food as af                      # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
G = ROOT / "results" / "gpt_naming"
NI = ROOT / "results" / "user_hints" / "naming_improve"
SIG = ROOT / "results" / "user_hints" / "plated_naming" / "signals"
JUDGED_OLD = ROOT / "results" / "user_hints" / "plated_validate" / "judged.json"
SAMDUMP = ROOT / "results" / "seg_upgrade" / "cluster_pull_2026-11-29" / "dev06ff8224" / "runs" / "C1"
MODELS = {"G-sol": "gpt-6.2-sol", "G-terra": "gpt-6.1-terra"}
EFFORT = "medium"

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["items"], "properties": {"items": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["name", "count", "confidence"],
    "properties": {"name": {"type": "string"}, "count": {"type": "integer"}, "confidence": {"type": "number"}}}}}}
SYSTEM = (
    "You are labelling images of a meal for a nutrition study. The images are crops of the same food scene (a plate, bowl or table with food) taken from different viewpoints. "
    "List every distinct food item in the scene, most prominent first. Give each the most specific common name a diner or a menu would use "
    "('green curry', 'toast with strawberry jam', 'chicken wing', not 'curry', 'bread', 'meat'). "
    "A sauce, dressing, topping or garnish that is visibly separate from the food beneath it is its own item. "
    "Do not merge distinct foods and do not list the same food twice because it appears in several views. "
    "Do not list utensils, the table, the container itself, or drinks. "
    "For each item give count (the number of separate pieces or servings of it visible, 1 for a single mass) and confidence (0 to 1 that the name is right).")


def keys(half):
    return (NI / f"{half}_keys.txt").read_text().split()


def crops_of(cdir: Path, key: str):
    z = np.load(cdir / f"{key}.npz")
    return [z[f"c{i}"].tobytes() for i in range(3)], json.loads(str(z["meta"]))["oracle"]


def payload(model, jpgs, detail):
    c = [{"type": "input_image", "image_url": "data:image/jpeg;base64," + base64.b64encode(b).decode(), "detail": detail} for b in jpgs]
    c.append({"type": "input_text", "text": "List the food items in this scene."})
    return dict(model=model, instructions=SYSTEM, input=[{"role": "user", "content": c}], max_output_tokens=8000, reasoning={"effort": EFFORT},
                text={"format": {"type": "json_schema", "name": "foods", "strict": True, "schema": SCHEMA}})


def write(half, arm, key, gt, items, extra=None):
    d = G / half / "names" / arm
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{key}.json").write_text(json.dumps({"key": key, "gt": gt, "names": [i["name"] for i in items], "items": items, "alts": {}, **(extra or {})}))


def q0():
    for half in ("tune", "test"):
        for k in keys(half):
            d = json.loads((SIG / f"{k}.json").read_text())
            names = [i["name"] for i in d["h0"].get("items", [])] if "err" not in d.get("h0", {"err": 1}) else []
            write(half, "Q0", k, d["meta"]["oracle"], [{"name": n} for n in names])
    print("Q0 written")


def tag(arm, half, detail):
    return f"{arm}_{half}_{detail}"


def est(a):
    cl = af.client(); af.RUNS = G / "runs"
    ks = sorted(keys("tune"))[:3]
    tot = {}
    for arm, m in MODELS.items():
        reqs = {k: payload(m, crops_of(a.crops, k)[0], a.detail) for k in ks}
        res = af.run_requests(cl, reqs, tag(arm, "tune", a.detail), batch=False)       # sync; cached under the same tag so the full batch reuses these 3
        for k in ks:
            u = res[k]["usage"]; tot[arm] = tot.get(arm, 0) + af.cost(u)
            print(arm, k, u, json.loads(res[k]["text"])["items"] if res[k].get("text") else None)
    print("sync cost for 3 scenes (assumed prices):", {k: round(v, 4) for k, v in tot.items()}, "-> per scene batch:", {k: round(v / 6, 4) for k, v in tot.items()})


def run(a):
    cl = af.client(); af.RUNS = G / "runs"
    m = MODELS[a.arm]
    ks = keys(a.split)
    reqs = {k: payload(m, crops_of(a.crops, k)[0], a.detail) for k in ks}
    res = af.run_requests(cl, reqs, tag(a.arm, a.split, a.detail), batch=True)
    bad = 0
    for k in ks:
        gt = crops_of(a.crops, k)[1]
        try:
            items = json.loads(res[k]["text"])["items"]
        except Exception:                                     # noqa: BLE001
            items, bad = [], bad + 1                          # unparseable / refused: zero names, counted
        write(a.split, a.arm, k, gt, items)
    u = {"in": sum(res[k]["usage"]["in"] for k in ks if k in res), "out": sum(res[k]["usage"]["out"] for k in ks if k in res)}
    sc = {"batch": 0.5, "sync": 1.0}
    c = sum(af.cost(res[k]["usage"], sc[res[k]["mode"]]) for k in ks if k in res)
    print(a.arm, a.split, "unparseable", bad, "tokens", u, f"assumed cost ${c:.2f}")


def pairs(a):
    known = json.loads(JUDGED_OLD.read_text())
    for f in (G / "judged.json",):
        if f.exists():
            known |= json.loads(f.read_text())
    new = set()
    for arm in ["Q0"] + a.models.split(","):
        for k in keys(a.split):
            f = G / a.split / "names" / arm / f"{k}.json"
            if not f.exists():
                continue
            d = json.loads(f.read_text())
            new |= {(n, g) for n in d["names"] for g in d["gt"] if f"{n}\t{g}" not in known}
    (G / f"pairs_{a.split}.json").write_text(json.dumps({"unique": sorted(new)}))
    print(a.split, len(new), "new pairs to judge")


# ------------------------------------------------------------------ scoring: the NAMING_IMPROVE scorer, pointed at results/gpt_naming
def _nis():
    from eval.user_hints import naming_improve_score as nis
    nis.D = G
    return nis


def load_arm(half, arm):
    nis = _nis()
    J = json.loads(JUDGED_OLD.read_text()) | (json.loads((G / "judged.json").read_text()) if (G / "judged.json").exists() else {})
    # nis.load reads D/<half>/judged.json and D/<half>_keys.txt; give it the merged table
    (G / half).mkdir(exist_ok=True)
    (G / half / "judged.json").write_text(json.dumps(J))
    (G / f"{half}_keys.txt").write_text((NI / f"{half}_keys.txt").read_text())
    U = nis.load(half, arm)
    for u in U:
        d = json.loads((G / half / "names" / arm / f"{u['key']}.json").read_text())
        u["single"] = u["n_gt"] == 1
        u["top_lenient"] = float(bool(d["names"]) and any(J.get(f"{d['names'][0]}\t{g}", "no") in ("yes", "partial") for g in d["gt"]))
        u["sum_counts"] = sum(i.get("count", 1) for i in d.get("items", [])) if d.get("items") and "count" in d["items"][0] else None
    return U


def summ_ext(U):
    nis = _nis()
    s = nis.summ(U)
    s["recall_lenient_macro"] = float(np.mean([u["rec_lenient"] / u["n_gt"] for u in U]))
    s["top_lenient"] = float(np.mean([u["top_lenient"] for u in U]))
    S1 = [u for u in U if u["single"]]
    s["n_single"] = len(S1)
    s["single_top_yes"] = float(np.mean([u["top_yes"] for u in S1])) if S1 else None
    s["single_top_lenient"] = float(np.mean([u["top_lenient"] for u in S1])) if S1 else None
    s["mean_names"], s["mean_gt"] = float(np.mean([u["n_names"] for u in U])), float(np.mean([u["n_gt"] for u in U]))
    return s


def paired_mean(A, B, f, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    a, b = np.array([u[f] for u in A], float), np.array([u[f] for u in B], float)
    d = [(a[i] - b[i]).mean() for i in (rng.integers(0, len(a), len(a)) for _ in range(n))]
    return {"diff": float((a - b).mean()), "ci": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]}


def vs_q0(A, B):
    nis = _nis()
    d = nis.diffs(A, B)
    d["top_yes"] = paired_mean(A, B, "top_yes"); d["top_lenient"] = paired_mean(A, B, "top_lenient")
    d["abs_count_err"] = paired_mean([dict(u, ae=abs(u["cnt_err"])) for u in A], [dict(u, ae=abs(u["cnt_err"])) for u in B], "ae")
    return d


def score(a):
    half = a.half
    arms = ["Q0"] + ([a.pick] if half == "test" else list(MODELS))
    U = {m: load_arm(half, m) for m in arms}
    S = {m: summ_ext(U[m]) for m in arms}
    out = {"summaries": S, "paired_vs_Q0": {m: vs_q0(U[m], U["Q0"]) for m in arms if m != "Q0"}}
    b = S["Q0"]
    if half == "tune":
        ok = {m: S[m]["recall_yes"] for m in MODELS if S[m]["precision_yes"] >= b["precision_yes"] - 0.03}
        out["eligible"] = ok
        out["pick"] = max(ok, key=lambda m: (ok[m], m == "G-terra")) if ok and max(ok.values()) > b["recall_yes"] else None
    else:
        d = out["paired_vs_Q0"][a.pick]
        out["adopt_signal"] = bool(d["recall_yes"]["ci"][0] > 0 and d["precision_yes"]["diff"] >= -0.03)
    (G / f"{half}_scores.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def norm(s):
    return re.sub(r"\s+", " ", s.lower().strip())


def replay(a):
    vocab = set()
    per = {}
    for f in SAMDUMP.glob("*/*.json"):
        d = json.loads(f.read_text())
        per[d["scan"]] = {norm(n) for n in d["prompt_names"]}
        vocab |= per[d["scan"]]
    out = {"vocab_size": len(vocab)}
    for arm in ["Q0"] + a.models.split(","):
        n = hit_scene = hit_glob = full = ns = 0
        for k in keys(a.half):
            f = G / a.half / "names" / arm / f"{k}.json"
            if not f.exists():
                continue
            d = json.loads(f.read_text()); names = {norm(x) for x in d["names"]}
            n += len(d["names"]); ns += 1
            hit_scene += sum(norm(x) in per[k] for x in d["names"]); hit_glob += sum(norm(x) in vocab for x in d["names"])
            full += per[k] <= names
        out[arm] = {"scenes": ns, "names": n, "exact_in_scene_prompts": hit_scene / max(n, 1), "exact_in_any_dev_prompt": hit_glob / max(n, 1),
                    "scenes_with_all_scene_prompts_reproduced": full / max(ns, 1)}
    (G / f"replay_{a.half}.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("q0")
    e = sp.add_parser("est"); e.add_argument("crops", type=Path); e.add_argument("--detail", default="high")
    r = sp.add_parser("run"); r.add_argument("crops", type=Path); r.add_argument("split"); r.add_argument("arm", choices=list(MODELS)); r.add_argument("--detail", default="high")
    p = sp.add_parser("pairs"); p.add_argument("split"); p.add_argument("models", nargs="?", default="G-sol,G-terra")
    s = sp.add_parser("score"); s.add_argument("half", choices=["tune", "test"]); s.add_argument("pick", nargs="?")
    y = sp.add_parser("replay"); y.add_argument("half"); y.add_argument("models", nargs="?", default="G-sol,G-terra")
    a = ap.parse_args()
    {"q0": lambda: q0(), "est": lambda: est(a), "run": lambda: run(a), "pairs": lambda: pairs(a), "score": lambda: score(a), "replay": lambda: replay(a)}[a.cmd]()


if __name__ == "__main__":
    main()


def collect(tagfile: Path, batch_id: str):
    """Resume helper: fetch a finished batch (created earlier, polling failed) into the run_requests cache format. python -c 'from eval.gpt_naming import collect; ...'"""
    cl = af.client()
    bt = cl.batches.retrieve(batch_id)
    assert bt.status == "completed", bt.status
    res = json.loads(tagfile.read_text()) if tagfile.exists() else {}
    for fid in (bt.output_file_id, getattr(bt, "error_file_id", None)):
        for line in (cl.files.content(fid).text.splitlines() if fid else []):
            o = json.loads(line); body = (o.get("response") or {}).get("body") or {}
            if o.get("response", {}).get("status_code") == 200 and body.get("status") == "completed":
                txt = next((c["text"] for it in body["output"] if it["type"] == "message" for c in it["content"] if c["type"] == "output_text"), None)
                u = body["usage"]
                res[o["custom_id"]] = dict(text=txt, usage={"in": u["input_tokens"], "out": u["output_tokens"]}, status="completed", mode="batch")
    tagfile.write_text(json.dumps(res)); print(tagfile.name, len(res), bt.request_counts)
