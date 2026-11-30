"""VLM arms V1-V5 for the food-matching study (results/food_matching/PREREG.md section 4).

    python -m eval.food_matching_vlm prep OUT_DIR                       # laptop: simulated users, truth-derived answers, key lists -> OUT_DIR/*.json
    python -m eval.food_matching_vlm run-mf3d CODEDIR_DATA OUT_DIR [--keys-file F]   # cluster, vLLM up (OPENAI_BASE_URL): crops + arms
    python -m eval.food_matching_vlm run-n5k  OUT_DIR                    # cluster, vLLM up: text-only composites
    python -m eval.food_matching_vlm score OUT_DIR                       # laptop: tables

LEAKAGE RULE: prompts hold only the crop (MF3D), the name under test, retrieved table rows and the simulated user's words. No category,
FNDDS code, weight, volume, kcal or density of the ground truth. Retrieval runs at level L1 (the TUNE-picked lookup). Every prompt below is frozen.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import math
import os
import random
import re
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan import density_table as dt        # noqa: E402
from foodscan import matching as M              # noqa: E402
from foodscan import nutrition as N             # noqa: E402

LEVEL = "L1"
SPREAD_Q, CONF_Q = 1.5, 0.6                     # V5 asks when top-3 kcal spread > 1.5 or the model's confidence < 0.6
MAX_Q = 2

P_V1 = ("The image(s) show one food item (crops from different viewpoints). It is called \"{name}\". Estimate (a) its bulk density as served, "
        "in g/mL (mass of the piece or pile divided by the volume it occupies, air gaps included) and (b) its energy density in kcal per gram of "
        "the food as eaten. Answer with JSON only: {{\"bulk_density_g_ml\": number, \"kcal_per_g\": number, \"reason\": \"one short line\"}}")
P_V2 = ("{img}The food item is called \"{name}\".{extra}\nCandidate FNDDS entries (kcal per 100 g):\n{fn}\nCandidate bulk-density rows (g/mL as served):\n{dn}\n"
        "Pick the FNDDS entry and the density row that best describe this item as it appears (cooking state, preparation, what it is). If none "
        "fits, pick the closest and give an adjusted value, with a one-line reason. Answer with JSON only: {{\"fndds_pick\": \"A\"..\"E\" or \"none\", "
        "\"kcal_per_g\": final number, \"density_pick\": \"1\"..\"5\" or \"none\", \"bulk_density_g_ml\": final number, \"confidence\": number 0-1, "
        "\"reason\": \"one short line\"}}")
P_CLS = ("{img}The food item is called \"{name}\".{extra} Is it one homogeneous food (a single ingredient or a uniform dish such as plain rice, an apple, "
         "a muffin) or a composite (visibly different components mixed or layered, such as a burrito, sandwich, salad, curry with rice)? If composite, "
         "list the components with their estimated share of the item's mass (fractions summing to 1). Answer with JSON only: "
         "{{\"composite\": true or false, \"components\": [{{\"name\": str, \"fraction\": number}}], \"reason\": \"one short line\"}}")
IMG = "The image(s) show the item (crops from different viewpoints). "
TXT = "A dish is described in words only (no image). "


def _b64(rgb) -> str:
    from PIL import Image
    im = Image.fromarray(rgb)
    im.thumbnail((768, 768))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode()


def chat(text: str, images=(), retries: int = 2) -> dict:
    from openai import OpenAI
    cl = OpenAI(base_url=os.environ.get("OPENAI_BASE_URL"), api_key=os.environ.get("OPENAI_API_KEY", "EMPTY"))
    content = [{"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{_b64(i)}"}} for i in images] + [{"type": "text", "text": text}]
    err = None
    for _ in range(retries + 1):
        try:
            r = cl.chat.completions.create(model=os.environ["NAMING_MODEL"], messages=[{"role": "user", "content": content}], temperature=0.0,
                                           response_format={"type": "json_object"}, max_tokens=500)
            return json.loads(r.choices[0].message.content)
        except Exception as e:     # noqa: BLE001
            err = str(e)[:200]
    return {"error": err}


# ---------------------------------------------------------------- retrieval (both laptop and cluster)
def cands(name: str) -> dict:
    """Top-5 FNDDS entries and top-5 density rows for a name, in a deterministic shuffled order (rank is not leaked)."""
    M.set_level(LEVEL)
    fn = [{"code": r["code"], "desc": r["desc"], "kcal100": r["nutr"]["kcal"]} for r in N.fndds_ranked(name, 5)]
    dn = [{"food": r.food, "bulk": r.bulk, "kind": r.kind} for r, _ in dt.default_table().rank(name, 5)]
    rng = random.Random(zlib.crc32(name.encode()))
    rank_fn = list(range(len(fn)))
    fn2 = [fn[i] | {"rank": i} for i in rank_fn]
    dn2 = [dn[i] | {"rank": i} for i in range(len(dn))]
    rng.shuffle(fn2); rng.shuffle(dn2)
    for i, c in enumerate(fn2):
        c["id"] = "ABCDE"[i]
    for i, c in enumerate(dn2):
        c["id"] = str(i + 1)
    return {"fn": fn2, "dn": dn2}


def _fmt(c: dict) -> tuple[str, str]:
    return ("\n".join(f"{x['id']}) {x['desc']}: {x['kcal100']:.0f} kcal/100 g" for x in c["fn"]) or "(none found)",
            "\n".join(f"{x['id']}) {x['food']} ({x['kind']}): {x['bulk']:.2f} g/mL" for x in c["dn"]) or "(none found)")


def _num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) and v > 0 else None
    except (TypeError, ValueError):
        return None


def v2(name: str, images=(), extra: str = "", intro: str | None = None) -> dict:
    """Retrieval-augmented pick for one name. Returns the model's answer resolved against the candidate list."""
    c = cands(name)
    fn, dn = _fmt(c)
    txt = P_V2.format(img=intro if intro is not None else (IMG if images else ""), name=name, extra=(" " + extra) if extra else "", fn=fn, dn=dn)
    a = chat(txt, images)
    f = next((x for x in c["fn"] if x["id"] == str(a.get("fndds_pick", "")).strip().upper()[:1]), None)
    d = next((x for x in c["dn"] if x["id"] == str(a.get("density_pick", "")).strip()[:1]), None)
    kv, dv = _num(a.get("kcal_per_g")), _num(a.get("bulk_density_g_ml"))
    return dict(name=name, cands=c, raw=a, pick=f["code"] if f else None, pick_kcal100=f["kcal100"] if f else None, kcal_g=kv,
                dens_pick=d["food"] if d else None, dens_pick_val=d["bulk"] if d else None, dens=dv, conf=_num(a.get("confidence")),
                reason=str(a.get("reason", ""))[:200])


def spread(c: dict) -> float:
    k = sorted((x["kcal100"] for x in c["fn"] if x["rank"] < 3 and x["kcal100"] > 0), reverse=True)
    return k[0] / k[-1] if len(k) >= 2 else 1.0


def combine(comps: list[dict]) -> dict:
    """fraction-weighted kcal/g; density = mass-weighted harmonic mean (volumes add)."""
    s = sum(c["fraction"] for c in comps) or 1.0
    ks = [(c["fraction"] / s, c["kcal_g"]) for c in comps if c.get("kcal_g")]
    ds = [(c["fraction"] / s, c["dens"]) for c in comps if c.get("dens")]
    ws = sum(w for w, _ in ks); wd = sum(w for w, _ in ds)
    return dict(kcal_g=sum(w * k for w, k in ks) / ws if ws else None, dens=wd / sum(w / d for w, d in ds) if wd else None)


def composite(name: str, images, text_head: str, extra: str = "") -> dict:
    cl = chat(P_CLS.format(img=text_head, name=name, extra=(" " + extra) if extra else ""), images)
    comps = [c for c in (cl.get("components") or []) if isinstance(c, dict) and c.get("name") and _num(c.get("fraction"))]
    out = dict(classify=cl, composite=bool(cl.get("composite")) and len(comps) >= 2, components=[])
    if out["composite"]:
        for c in comps:
            r = v2(str(c["name"]), (), intro=f"This is one component of \"{name}\". ")
            out["components"].append(dict(r, fraction=float(c["fraction"])))
        out["final"] = combine(out["components"])
    return out


# ---------------------------------------------------------------- MF3D
def run_mf3d(a):
    req = json.loads((a.out / "mf3d_requests.json").read_text())
    scans = Path(os.environ.get("SCANS", "")) if os.environ.get("SCANS") else None
    boxes = Path(os.environ["BOXES"])
    from foodscan.loader import Scan
    from foodscan.naming import crop_view, pick_frames
    keys = sorted(req)
    if a.keys_file:
        want = set(Path(a.keys_file).read_text().splitlines()); keys = [k for k in keys if k in want]

    def work(k):
        dst = a.out / "mf3d" / f"{k}.json"
        if dst.exists():
            return
        try:
            r = req[k]
            fr = pick_frames(Scan(scans / "orbit" / k, poses="arkit"), 3)
            bj = json.loads((boxes / "orbit" / f"{k}.json").read_text())["boxes"]
            crops = [crop_view(f.rgb(), b) for f, b in zip(fr, bj)]
            out = {"key": k}
            for cond in ("vlm", "oracle"):
                nm = r["names"][cond]
                if nm == "food":
                    continue
                out[f"V1_{cond}"] = chat(P_V1.format(name=nm), crops)
                out[f"V2_{cond}"] = v2(nm, crops)
            nm = r["names"]["vlm"]
            if nm != "food":
                # V3: simulated typed name (E1 MED) fused with F1
                nf = r["fused"]
                extra = f"The user says it is \"{r['typed']}\"." if r["typed"] else ""
                out["V3"] = v2(nf, crops, extra=extra)
                # V4 / V5 on the VLM name
                c4 = composite(nm, crops, IMG)
                base = out["V2_vlm"]
                c4["V4_single"] = base
                out["V4"] = c4
                steps = []
                cur = base if not c4["composite"] else None
                if cur is not None:                       # V5 only on the homogeneous branch (documented)
                    asked = []
                    while len(asked) < MAX_Q and ((cur["conf"] or 0) < CONF_Q or spread(cur["cands"]) > SPREAD_Q):
                        q = next((t for t in ("pick", "name", "prep") if t not in asked and r["answers"].get(t) is not None), None)
                        if q is None:
                            break
                        asked.append(q)
                        ans = r["answers"][q]
                        if q == "pick":
                            top3 = sorted([x for x in cur["cands"]["fn"] if x["rank"] < 3], key=lambda x: x["rank"])
                            lab = "ABC"
                            opts = "; ".join(f"{lab[i]}) {x['desc']}" for i, x in enumerate(top3))
                            ans_txt = "none of these" if ans == "none" else next((f"it is: {x['desc']}" for i, x in enumerate(top3) if x["code"] == ans), "none of these")
                            ex = f"Asked the user which of these it is ({opts}); the user answered: {ans_txt}."
                            nname = cur["name"]
                        elif q == "name":
                            ex = f"Asked the user what it is; the user answered: \"{ans}\"."
                            nname = r["fused"] if r["fused"] != cur["name"] else cur["name"]
                        else:
                            ex = f"Asked the user how it was prepared (fried, baked, raw, ...); the user answered: \"{ans}\"."
                            nname = cur["name"]
                        cur = v2(nname, crops, extra=ex)
                        steps.append(dict(q=q, ans=ans, res=cur))
                out["V5"] = dict(steps=steps, asked=[s["q"] for s in steps])
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps(out))
        except Exception as e:      # noqa: BLE001
            import traceback
            print("ERR", k, traceback.format_exc()[-500:], file=sys.stderr, flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        for i, _ in enumerate(ex.map(work, keys)):
            if i % 20 == 0:
                print("mf3d", i, len(keys), flush=True)


# ---------------------------------------------------------------- Nutrition5k text-only
NOISE_SIGMA = 0.34


def n5k_desc(d: dict, cond: str, rng: random.Random) -> str:
    names = [i["name"] for i in d["ing"]]
    if cond == "names":
        return "Ingredients: " + ", ".join(names) + "."
    if cond == "noisy":
        return "Ingredients with approximate amounts: " + ", ".join(f"{i['name']} ~{max(1, round(i['g'] * math.exp(rng.gauss(0, NOISE_SIGMA))))} g" for i in d["ing"]) + "."
    return "Full description, ingredients with amounts: " + ", ".join(f"{i['name']} {i['g']:.0f} g" for i in d["ing"]) + "."


def run_n5k(a):
    D = {d["id"]: d for d in json.loads((a.out / "n5k_sample.json").read_text())}
    ans = json.loads((a.out / "n5k_answers.json").read_text())

    def work(did):
        dst = a.out / "n5k" / f"{did}.json"
        if dst.exists():
            return
        try:
            d = D[did]; out = {"id": did}
            for cond in ("names", "noisy", "full"):
                desc = n5k_desc(d, cond, random.Random(zlib.crc32((did + cond).encode())))
                c = composite("this dish", (), TXT, extra=desc)
                out[cond] = {"desc": desc, "V4": c}
                # V5: pick-of-3 questions on the component with the largest kcal share x spread (answers precomputed from N5k truth)
                if c["composite"]:
                    steps, comps = [], c["components"]
                    asked = 0
                    order = sorted(range(len(comps)), key=lambda i: -(comps[i]["fraction"] * (comps[i]["kcal_g"] or 0.0) * (spread(comps[i]["cands"]) - 1)))
                    cur = [dict(x) for x in comps]
                    for i in order:
                        if asked >= MAX_Q or not ((cur[i]["conf"] or 0) < CONF_Q or spread(cur[i]["cands"]) > SPREAD_Q):
                            continue
                        key = cur[i]["name"].lower().strip()
                        top3 = sorted([x for x in cur[i]["cands"]["fn"] if x["rank"] < 3], key=lambda x: x["rank"])
                        if key not in ans.get(did, {}) or not top3:
                            continue
                        asked += 1
                        k_true = ans[did][key]                 # N5k kcal per 100 g of this ingredient in this dish
                        dk = zlib.crc32((did + key).encode()) % 10 == 0
                        choice = None if dk else min(top3, key=lambda x: abs(x["kcal100"] - k_true))
                        opts = "; ".join(f"{'ABC'[j]}) {x['desc']}" for j, x in enumerate(top3))
                        say = "the user did not know" if choice is None else f"the user answered: it is {choice['desc']}"
                        r = v2(cur[i]["name"], (), extra=f"Asked the user which of these it is ({opts}); {say}.", intro=f"This is one component of a dish. ")
                        cur[i] = dict(r, fraction=cur[i]["fraction"])
                        steps.append(dict(comp=key, res=r, final=combine(cur)))
                    out[cond]["V5"] = dict(steps=steps, asked=asked)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps(out))
        except Exception:      # noqa: BLE001
            import traceback
            print("ERR", did, traceback.format_exc()[-500:], file=sys.stderr, flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        for i, _ in enumerate(ex.map(work, sorted(D))):
            if i % 20 == 0:
                print("n5k", i, len(D), flush=True)


# ---------------------------------------------------------------- prep (laptop)
def prep(a):
    from eval import food_matching as fm
    from eval.user_hints import e1
    from foodscan.name_fusion import lookup_name
    M.set_level(LEVEL)
    out, recs = {}, e1.load()
    for r in recs:
        tr = N.fndds_by_code(r["fndds"])
        if tr is None:
            continue
        kind, typed = e1.draw_name(r, 0, 1.0)
        vn = e1.eff(r["name_v"])
        fused = lookup_name(r["name_v"], typed)[0] if typed else r["name_v"]
        desc = tr["matched"].lower()
        st = [w for w in ("raw", "fried", "baked", "boiled", "cooked", "roasted", "grilled", "steamed", "canned", "frozen", "dried") if w in desc]
        dk = lambda ch: e1.rng_for(r["key"], ch, 0).random() < e1.CONFIRM_DK    # noqa: E731
        c = cands(vn) if vn != "food" else {"fn": []}
        top3 = sorted([x for x in c["fn"] if x["rank"] < 3], key=lambda x: x["rank"])
        pick = None if dk(4) else (str(r["fndds"]) if any(str(x["code"]) == str(int(r["fndds"])) for x in top3) else "none")
        pick = str(int(r["fndds"])) if pick == str(r["fndds"]) else pick
        out[r["key"]] = dict(names={"oracle": e1.eff(r["name_o"]), "vlm": vn}, typed=typed, typed_kind=kind, fused=e1.eff(fused),
                             answers=dict(name=typed, prep=None if dk(3) else (", ".join(st) or "not specified"), pick=pick),
                             split="test" if r["key"] in set((fm.OUT / "test_keys.txt").read_text().splitlines()) else "tune")
    (a.out / "mf3d_requests.json").write_text(json.dumps(out))
    # N5k: 150 TUNE + 400 TEST dishes with >= 2 ingredients (parity of crc32(id), sorted ids, fixed in PREREG)
    D = [d for d in json.loads((fm.OUT / "n5k_dishes.json").read_text()) if len(d["ing"]) >= 2 and d["mass"] > 0]
    sel = {"tune": [], "test": []}
    for d in sorted(D, key=lambda x: x["id"]):
        s = "test" if zlib.crc32(d["id"].encode()) % 2 else "tune"
        if len(sel[s]) < (400 if s == "test" else 150):
            sel[s].append(dict(d, split=s))
    allD = sel["tune"] + sel["test"]
    (a.out / "n5k_sample.json").write_text(json.dumps(allD))
    (a.out / "n5k_answers.json").write_text(json.dumps({d["id"]: {i["name"].lower().strip(): i["kcal"] / i["g"] * 100 for i in d["ing"] if i["g"] > 0} for d in allD}))
    print(len(out), "mf3d requests;", len(sel["tune"]), len(sel["test"]), "n5k dishes")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prep", "run-mf3d", "run-n5k", "score"])
    ap.add_argument("out", type=Path)
    ap.add_argument("--keys-file"); ap.add_argument("--workers", type=int, default=48)
    a = ap.parse_args()
    {"prep": prep, "run-mf3d": run_mf3d, "run-n5k": run_n5k}[a.cmd](a) if a.cmd != "score" else __import__("eval.food_matching_score", fromlist=["x"]).main(a.out)


if __name__ == "__main__":
    main()
