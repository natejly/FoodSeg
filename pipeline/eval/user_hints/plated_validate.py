"""Validation of the plated naming result (results/user_hints/PLATED_NAMING_VALIDATE_PREREG.md). CPU laptop; `judge` runs on the cluster against vLLM (stdlib only).

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.user_hints.plated_validate pairs     # -> plated_validate/pairs.json, calib_sample.json (no judge output exists yet)
    python plated_validate.py judge PAIRS OUT                                            # cluster, $OPENAI_BASE_URL set; writes OUT json {"a\\tb": "yes|no|partial"}
"""
from __future__ import annotations

import json
import random
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

V = Path(__file__).resolve().parents[3] / "results" / "user_hints" / "plated_validate"
PN = Path(__file__).resolve().parents[3] / "results" / "user_hints" / "plated_naming" / "signals"
MN = Path(__file__).resolve().parents[3] / "results" / "user_hints" / "naming"
MODEL = "Qwen/Qwen3-VL-8B-Instruct"

PROMPT = """You are matching food names for a nutrition-estimation system.
Name A was predicted by a vision model. Name B is the reference label; it may be a dataset label with hyphens, counts or weights (for example "grilled-chicken-breast-120g").
Decide whether A and B refer to the same food for the purpose of looking up calories and density, so that a nutritionist would use the same food entry.
Answer "yes" if they are the same food (synonyms, singular or plural, a minor wording or preparation difference that does not change the food entry).
Answer "partial" if they are related but would use a different food entry (the same broad family, or one is only an ingredient, component or coarser category of the other).
Answer "no" if they are different foods.
Examples: A="beef steak" B="steak" -> yes. A="rice" B="fried rice" -> partial. A="apple" B="apple pie" -> partial. A="pizza" B="cucumber" -> no.
Reply with exactly one word: yes, partial or no.

A: {a}
B: {b}"""


def prefix_match(a: str, b: str) -> bool:
    """Post-hoc lenient scorer of PLATED_NAMING_RESULTS: a shared 4-letter word prefix."""
    w = lambda s: {x[:4] for x in re.findall(r"[a-z]+", s.lower()) if len(x) >= 4}   # noqa: E731
    return bool(w(a) & w(b))


def plated_pairs():
    P = []
    for f in sorted(PN.glob("*.json")):
        d = json.loads(f.read_text())
        names = [i["name"] for i in d["h0"].get("items", [])] if "err" not in d.get("h0", {"err": 1}) else []
        for n in names:
            for g in d["meta"]["oracle"]:
                P.append({"scene": f.stem, "vlm": n, "gt": g})
    return P


def mf3d_pairs():
    P = []
    for sub in ("signals_dev", "signals_heldout"):
        for f in sorted((MN / sub).glob("*.json")):
            d = json.loads(f.read_text()); key = f.stem
            gt = re.sub(r"\(bowl\)", "", key.split("__")[0]).strip().lower()
            names = [i["name"] for i in d["h0"].get("items", [])] if "err" not in d.get("h0", {"err": 1}) else []
            for j, n in enumerate(names):
                P.append({"key": key, "split": sub, "rank": j, "vlm": n, "gt": gt})
    return P


def pool_pairs():
    """(name_p, category) of the non-bowl MF3D pool used by results/robustness/compose.py, judged so the pool can be split into right-name and wrong-name rows."""
    import csv
    R = Path(__file__).resolve().parents[3] / "results" / "error_budget" / "mass" / "rows_after.csv"
    return [{"key": r["key"], "vlm": r["name_p"], "gt": re.sub(r"\(bowl\)", "", r["cat"]).strip().lower()} for r in csv.DictReader(open(R)) if r["bowl"] == "0" and r["name_p"]]


def pairs():
    from eval.mf3d_e2e_report import toks
    pl, mf, pp = plated_pairs(), mf3d_pairs(), pool_pairs()
    uniq = sorted({(p["vlm"], p["gt"]) for p in pl + mf + pp})
    V.mkdir(parents=True, exist_ok=True)
    (V / "pairs.json").write_text(json.dumps({"plated": pl, "mf3d": mf, "pool": pp, "unique": uniq}))
    # calibration sample: unique plated string pairs, 20 token-match + 4 prefix-only (all that exist) + 36 no-match, seed 0, order shuffled
    up = sorted({(p["vlm"], p["gt"]) for p in pl})
    strata = {"token": [], "prefix_only": [], "none": []}
    for a, b in up:
        strata["token" if toks(a) & toks(b) else "prefix_only" if prefix_match(a, b) else "none"].append((a, b))
    rng = random.Random(0)
    smp = []
    for s, L in strata.items():
        for a, b in rng.sample(L, {"token": 20, "prefix_only": 4, "none": 36}[s]):
            smp.append({"stratum": s, "a": a, "b": b})
    rng.shuffle(smp)
    for i, x in enumerate(smp):
        x["id"] = i
    (V / "calib_sample.json").write_text(json.dumps(smp, indent=1))
    print({k: len(v) for k, v in strata.items()}, "unique pairs", len(uniq), "plated pair rows", len(pl), "mf3d rows", len(mf))


def audit():
    """Recognizability audit sample: 30 token-scorer-missed and 15 token-scorer-recalled GT items (unique name per scene), uniform over items, random.Random(1)."""
    from eval.mf3d_e2e_report import toks
    miss, hit = [], []
    for f in sorted(PN.glob("*.json")):
        d = json.loads(f.read_text())
        names = [i["name"] for i in d["h0"].get("items", [])] if "err" not in d.get("h0", {"err": 1}) else []
        for g in d["meta"]["oracle"]:
            (hit if any(toks(n) & toks(g) for n in names) else miss).append({"scene": f.stem, "gt": g})
    rng = random.Random(1)
    smp = [dict(x, status="missed") for x in rng.sample(miss, 30)] + [dict(x, status="hit") for x in rng.sample(hit, 15)]
    rng.shuffle(smp)
    for i, x in enumerate(smp):
        x["id"] = f"a{i:02d}"
    (V / "audit_key.json").write_text(json.dumps(smp, indent=1))
    print(len(miss), "missed items,", len(hit), "hit items; scenes to fetch:", len({x["scene"] for x in smp}))


def judge(pairs_path, out_path):
    import os
    base = os.environ["OPENAI_BASE_URL"].rstrip("/")
    U = json.loads(Path(pairs_path).read_text())["unique"]

    def one(ab):
        body = json.dumps({"model": MODEL, "temperature": 0, "max_tokens": 4, "messages": [{"role": "user", "content": PROMPT.format(a=ab[0], b=ab[1])}]}).encode()
        for _ in range(3):
            try:
                r = json.load(urllib.request.urlopen(urllib.request.Request(base + "/chat/completions", body, {"Content-Type": "application/json", "Authorization": "Bearer EMPTY"}), timeout=120))
                t = r["choices"][0]["message"]["content"].strip().lower()
                w = re.findall(r"yes|no|partial", t)
                return w[0] if w else "unparsed:" + t
            except Exception as e:      # noqa: BLE001
                err = repr(e)
        return "error:" + err
    with ThreadPoolExecutor(32) as ex:
        res = list(ex.map(one, U))
    out = {f"{a}\t{b}": r for (a, b), r in zip(U, res)}
    Path(out_path).write_text(json.dumps(out, indent=0))
    from collections import Counter
    print("judged", len(out), Counter(out.values()))


if __name__ == "__main__":
    {"pairs": lambda: pairs(), "audit": lambda: audit(), "judge": lambda: judge(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
