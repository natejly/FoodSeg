"""Runs the name3d arms (docs/NAME_3D.md) against an OpenAI-compatible vLLM server (cluster: scripts/bouchet/name3d_gpu.sbatch).

    python -m eval.name3d_run --b0 BUNDLE_B0 --n3d BUNDLE_N3D --out OUT --model TAG --split dev --srcs gt,sam
        [--viewsets c4,n1,n3,n5] [--texts T0,T1] [--retrieval retrieval_<emb>.json --c2 --q-set n5q0.5 --truth truth.json] [--scene-arms] [--latency N] [--extra-body JSON] [--limit N]

BUNDLE_B0  = the crop-naming bundle (crops/<src>/<scene>/<key>_<r>_dim.jpg of the 4 study views, meta.json, overview_*_marked.jpg, vocab.json, scenes_<split>.txt)
BUNDLE_N3D = eval.name3d_prep output (<src>/<scene>/<key>_<r>_dim.jpg of the 5 3D-chosen views in selection order, meta.json with geometry and view scores)
Writes OUT/<split>/{names.json, cands.json, usage.json, latency.json}; names.json = {src: {arm label: {scene: {key: name}}}}; resumable through OUT/<split>/calls.jsonl.
Arm labels and recipes: eval.name3d_arms.  Everything temperature 0.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import time
from pathlib import Path

from eval import cropname_arms as A
from eval import name3d_arms as N
from eval.cropname_run import Caller, get_name, snap


class Caller2(Caller):
    """cropname_run.Caller plus an optional extra_body (e.g. chat_template_kwargs to switch thinking off) that is part of the cache key."""

    def __init__(self, *a, extra_body: dict | None = None, **k):
        super().__init__(*a, **k)
        self.extra_body = extra_body

    def _key(self, images, text, schema) -> str:
        import hashlib
        h = hashlib.sha256(super()._key(images, text, schema).encode())
        h.update(json.dumps(self.extra_body or {}, sort_keys=True).encode())
        return h.hexdigest()[:24]

    def one(self, tag, images, text, schema):
        key = self._key(images, text, schema)
        if key in self.cache:
            return self.cache[key]
        content = [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(Path(p).read_bytes()).decode()}} for p in images]
        content.append({"type": "text", "text": text})
        kw = dict(model=self.model, messages=[{"role": "user", "content": content}], temperature=0.0, max_tokens=1500 if self.think else 400)
        if schema is not None and not self.think:
            kw["response_format"] = {"type": "json_schema", "json_schema": {"name": "ans", "schema": schema, "strict": True}}
        if self.extra_body:
            kw["extra_body"] = self.extra_body
        t = time.time()
        try:
            r = self.cl.chat.completions.create(**kw)
            out = {"key": key, "tag": tag, "text": r.choices[0].message.content or "", "pt": r.usage.prompt_tokens, "ct": r.usage.completion_tokens, "s": round(time.time() - t, 2)}
        except Exception as e:  # noqa: BLE001
            out = {"key": key, "tag": tag, "text": "", "error": repr(e)[:300], "pt": 0, "ct": 0, "s": round(time.time() - t, 2)}
        with self.lock:
            self.cache[key] = out
            with open(self.log, "a") as f:
                f.write(json.dumps(out) + "\n")
        return out


# ------------------------------------------------------------------ data
def load_instances(b0: Path, n3d: Path, src: str, scenes: list[str]) -> dict:
    """{(scene, key): {'c4': (imgs, weights) | None, 'n5': (imgs, weights) | None, 'geom': dict | None}} for the instances of the study's bundle."""
    out = {}
    for s in scenes:
        mb = b0 / "crops" / src / s / "meta.json"
        mn = n3d / src / s / "meta.json"
        if not mb.exists():
            continue
        metab = json.loads(mb.read_text())
        meta3 = json.loads(mn.read_text()) if mn.exists() else {"instances": {}}
        for key, rec in metab["instances"].items():
            if not rec["views"]:
                continue
            c4 = ([b0 / "crops" / src / s / f"{key}_{r}_dim.jpg" for r in range(len(rec["views"]))],
                  [v["area"] * (0.5 if v.get("border") else 1.0) for v in rec["views"]])
            r3 = meta3["instances"].get(key)
            n5 = None
            if r3 and r3["views"]:
                n5 = ([n3d / src / s / f"{key}_{r}_dim.jpg" for r in range(len(r3["views"]))], [v["score"] for v in r3["views"]])
            out[(s, key)] = {"c4": c4, "n5": n5, "geom": (r3 or {}).get("geom")}
    return out


def viewset(rec: dict, vs: str):
    if vs == "c4":
        return rec["c4"]
    if rec["n5"] is None:
        return None
    k = int(vs[1:])
    return (rec["n5"][0][:k], rec["n5"][1][:k])


# ------------------------------------------------------------------ recipes
def run_recipes(C: Caller2, inst: dict, vocab: dict, emb, vemb, viewsets: list[str], texts: list[str], src: str):
    names: dict[str, dict] = {}
    cands: dict[str, dict] = {}
    L30: dict[tuple, list] = {}

    def put(arm, sk, v, store=names):
        store.setdefault(arm, {}).setdefault(sk[0], {})[sk[1]] = v

    plan = []                                        # (T, vs, sk, imgs, weights, text)
    for T in texts:
        for vs in viewsets:
            for sk, rec in inst.items():
                v = viewset(rec, vs)
                if v is None:
                    continue
                text = N.size_text(rec["geom"]) if T == "T1" else ""
                plan.append((T, vs, sk, v[0], v[1], text))
    # ---- stage 1: open joint + open single-view
    t1, idx1 = [], []
    for T, vs, sk, imgs, w, text in plan:
        t1.append(N.open_task(imgs, text))
        idx1.append((T, vs, sk, "j", None))
        for r, im in enumerate(imgs):
            t1.append(N.open_task([im], text))
            idx1.append((T, vs, sk, "s", r))
    res1 = C.batch(f"{src}/open", t1)
    O: dict[tuple, dict] = {}
    for (T, vs, sk, kind, r), rec in zip(idx1, res1):
        d = O.setdefault((T, vs, sk), {"j": None, "s": {}})
        nm = get_name(rec)
        if kind == "j":
            d["j"] = nm
        else:
            d["s"][r] = nm
    # ---- shortlists (the crop-naming recipe) and stage 2: closed joint + closed single-view
    t2, idx2 = [], []
    for T, vs, sk, imgs, w, text in plan:
        d = O[(T, vs, sk)]
        sn = [d["s"].get(r) for r in range(len(imgs))]
        qs = N.shortlist_queries(d["j"], sn)
        c30 = A.shortlist(qs, vocab["table"], 30, emb, vemb) if qs else []
        L30[(T, vs, sk)] = c30
        put(N.arm_label(vs, T, "Oj"), sk, d["j"])
        put(N.arm_label(vs, T, "Osc"), sk, A.vote(d["j"], sn))
        put(N.arm_label(vs, T, "Omaj"), sk, N.wvote([A.clean_name(x) if x else None for x in sn], [1.0] * len(sn)))
        put(N.arm_label(vs, T, "Oarea"), sk, N.wvote([A.clean_name(x) if x else None for x in sn], w))
        put(N.arm_label(vs, T, "L30"), sk, c30, cands)
        if not c30:
            continue
        t2.append(N.closed_task(imgs, c30, text))
        idx2.append((T, vs, sk, "j", None, c30))
        for r, im in enumerate(imgs):
            t2.append(N.closed_task([im], c30, text))
            idx2.append((T, vs, sk, "s", r, c30))
    res2 = C.batch(f"{src}/closed", t2)
    Cs: dict[tuple, dict] = {}
    for (T, vs, sk, kind, r, c30), rec in zip(idx2, res2):
        d = Cs.setdefault((T, vs, sk), {"j": None, "s": {}})
        nm = snap(get_name(rec), c30)
        if kind == "j":
            d["j"] = nm
        else:
            d["s"][r] = nm
    for T, vs, sk, imgs, w, text in plan:
        d = Cs.get((T, vs, sk))
        if d is None:
            continue
        sn = [d["s"].get(r) for r in range(len(imgs))]
        put(N.arm_label(vs, T, "Cj"), sk, d["j"])
        put(N.arm_label(vs, T, "Cmaj"), sk, N.wvote(sn, [1.0] * len(sn)))
        put(N.arm_label(vs, T, "Carea"), sk, N.wvote(sn, w))
    return names, cands, L30


def run_c2(C: Caller2, inst: dict, retr: dict, src: str, L30: dict, q_set: str | None, truth: dict | None, seed: int = 0):
    """Re-rank arms: one closed joint call over a shortlist, k = 5 views of the 3D selection.
    C2.R = top-K of the pooled image-text retrieval (n5, V1); C2.Q = the same with the size phrase on the query side (set q_set); C2.U = the frozen shortlist (c4.T0 L30 of
    this model) interleaved with R (eval.name3d_arms.interleave), K = 10 / 30; T0 / T1 = without / with the size text.
    F3 (diagnostic, not deployable): the true name inserted at a seeded random position of R's top-29 (views c4 or n5, T0 / T1)."""
    import random
    names: dict[str, dict] = {}
    cands: dict[str, dict] = {}
    tasks, idx = [], []
    for sk, rec in inst.items():
        r = retr.get(src, {}).get(sk[0], {}).get(sk[1])
        v = viewset(rec, "n5")
        if not r or v is None:
            continue
        R = (r.get("n5") or {}).get("V1") or []
        Qs = (r.get(q_set) or {}).get("V1") or [] if q_set else []
        frozen = L30.get(("T0", "c4", sk)) or []
        for K in (10, 30):
            lists = {"R": R[:K], "Q": Qs[:K], "U": N.interleave(frozen, R, K)}
            for srcname, cl in lists.items():
                if not cl:
                    continue
                for T in ("T0", "T1"):
                    text = N.size_text(rec["geom"]) if T == "T1" else ""
                    tasks.append(N.closed_task(v[0], cl, text))
                    idx.append((sk, f"C2.{srcname}.k5.K{K}.{T}", cl))
        if truth and R:
            tn = truth.get(src, {}).get(sk[0], {}).get(sk[1])
            if tn:
                rest = [x for x in R if A._n(x) != A._n(tn)][:29]
                pos = random.Random(f"{seed}|{sk[0]}|{sk[1]}").randint(0, len(rest))
                cl = rest[:pos] + [A.clean_name(tn)] + rest[pos:]
                for vs in ("c4", "n5"):
                    vv = viewset(rec, vs)
                    if vv is None:
                        continue
                    for T in ("T0", "T1"):
                        text = N.size_text(rec["geom"]) if T == "T1" else ""
                        tasks.append(N.closed_task(vv[0], cl, text))
                        idx.append((sk, f"F3.{vs}.{T}", cl))
    for (sk, arm, cl), rec in zip(idx, C.batch(f"{src}/c2", tasks)):
        names.setdefault(arm, {}).setdefault(sk[0], {})[sk[1]] = snap(get_name(rec), cl)
        if arm.endswith(".T0"):
            cands.setdefault(arm + ".list", {}).setdefault(sk[0], {})[sk[1]] = cl
    return names, cands


def run_scene_arms(C: Caller2, b0: Path, inst: dict, L30: dict, src: str, scenes: list[str]):
    """D2: marked overview (+ sizes) -> names of all numbered instances in one call per scene; open or constrained to the union of the B0 shortlists."""
    names: dict[str, dict] = {}
    tasks, idx = [], []
    for s in scenes:
        keys = sorted((k for (ss, k) in inst if ss == s), key=lambda x: int(x))
        if not keys:
            continue
        meta = json.loads((b0 / "crops" / src / s / "meta.json").read_text())
        imgs = [b0 / "crops" / src / s / f"overview_{r}_marked.jpg" for r in range(len(meta["overview_frames"]))]
        if not imgs:
            continue
        lines = [N.size_line(k, inst[(s, k)]["geom"]) for k in keys]
        union = A.dedupe(sum((L30.get(("T0", "c4", (s, k)), []) for k in keys), []))
        for sz in ("S0", "S1"):
            prompt = N.scene_size_prompt(len(imgs), lines if sz == "S1" else None)
            for mode in ("open", "closed"):
                if mode == "closed" and not union:
                    continue
                tasks.append((imgs, prompt, A.plate_schema([int(k) for k in keys], union if mode == "closed" else None)))
                idx.append((s, keys, f"{sz}.{mode}", union if mode == "closed" else None))
    for (s, keys, arm, cl), rec in zip(idx, C.batch(f"{src}/scene", tasks)):
        j = A.parse_json(rec["text"])
        got = {str(i.get("id")): A.clean_name(i.get("name")) for i in (j or {}).get("items", []) if isinstance(i, dict)} if isinstance(j, dict) else {}
        for k in keys:
            nm = got.get(k)
            names.setdefault(arm, {}).setdefault(s, {})[k] = snap(nm, cl) if (cl and nm) else nm
    return names


def run_latency(C_args: dict, inst: dict, vocab, n_inst: int, out: Path, b0_only: bool = False):
    """Sequential (one worker, no cache) latency of the B0 recipe calls and of the 3-view + size-text calls on the first n_inst instances."""
    log = out / "latency_calls.jsonl"
    if log.exists():
        log.unlink()
    C = Caller2(workers=1, log=log, **C_args)
    rows = []
    for sk in list(inst)[:n_inst]:
        rec = inst[sk]
        for vs, T in (("c4", "T0"), ("n3", "T1")):
            v = viewset(rec, vs)
            if v is None:
                continue
            text = N.size_text(rec["geom"]) if T == "T1" else ""
            cl = ["apple", "banana", "gyoza", "falafel", "meatball", "tomato", "cherry tomato", "chicken nugget", "pancake", "waffle"] * 3
            t0 = time.time()
            calls = [N.open_task(v[0], text)] + [N.open_task([im], text) for im in v[0]] + [N.closed_task(v[0], cl, text)] + [N.closed_task([im], cl, text) for im in v[0]]
            res = [C.one("latency", *c) for c in calls]
            rows.append({"inst": f"{sk[0]}/{sk[1]}", "recipe": f"{vs}.{T}", "n_calls": len(calls), "wall_s": round(time.time() - t0, 3), "pt": sum(r["pt"] for r in res), "ct": sum(r["ct"] for r in res)})
    (out / "latency.json").write_text(json.dumps(rows, indent=1))
    return rows


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--b0", type=Path, required=True)
    ap.add_argument("--n3d", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--srcs", default="gt,sam")
    ap.add_argument("--viewsets", default="c4,n1,n3,n5")
    ap.add_argument("--texts", default="T0,T1")
    ap.add_argument("--retrieval", type=Path, default=None)
    ap.add_argument("--c2", action="store_true")
    ap.add_argument("--q-set", default=None, help="retrieval set name of the size-text query variant (e.g. n5q0.5), chosen on DEV before this run")
    ap.add_argument("--truth", type=Path, default=None, help="truth.json {src: {scene: {key: true name}}} for the F3 diagnostic arms")
    ap.add_argument("--scene-arms", action="store_true")
    ap.add_argument("--no-recipes", action="store_true")
    ap.add_argument("--latency", type=int, default=0)
    ap.add_argument("--extra-body", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--workers", type=int, default=48)
    a = ap.parse_args(argv)
    od = a.out / a.split
    od.mkdir(parents=True, exist_ok=True)
    scenes = (a.b0 / f"scenes_{a.split}.txt").read_text().split()[: a.limit]
    vocab = json.loads((a.b0 / "vocab.json").read_text())
    extra = json.loads(a.extra_body) if a.extra_body else None
    emb = vemb = None
    if not a.no_recipes or a.scene_arms:
        emb = A.Embedder()
        vemb = emb.enc(vocab["table"])
    C = Caller2(a.model, False, od / "calls.jsonl", workers=a.workers, extra_body=extra)
    retr = json.loads(a.retrieval.read_text()) if a.retrieval else {}
    truth = json.loads(a.truth.read_text()) if a.truth else None
    allnames, allc = {}, {}
    t0 = time.time()
    for src in a.srcs.split(","):
        inst = load_instances(a.b0, a.n3d, src, scenes)
        print(src, "instances", len(inst), flush=True)
        names, cands, L30 = {}, {}, {}
        if not a.no_recipes:
            names, cands, L30 = run_recipes(C, inst, vocab, emb, vemb, a.viewsets.split(","), a.texts.split(","), src)
        if a.c2 and retr:
            if not L30:
                _, _, L30 = run_recipes(C, inst, vocab, emb, vemb, ["c4"], ["T0"], src)
            n2, c2 = run_c2(C, inst, retr, src, L30, a.q_set, truth)
            names.update(n2)
            cands.update(c2)
        if a.scene_arms:
            if not L30:
                _, _, L30 = run_recipes(C, inst, vocab, emb, vemb, ["c4"], ["T0"], src)
            names.update(run_scene_arms(C, a.b0, inst, L30, src, scenes))
        allnames[src], allc[src] = names, cands
        (od / "names.json").write_text(json.dumps(allnames))
        (od / "cands.json").write_text(json.dumps(allc))
    if a.latency:
        inst = load_instances(a.b0, a.n3d, a.srcs.split(",")[0], scenes)
        run_latency({"model": a.model, "think": False, "extra_body": extra}, inst, vocab, a.latency, od)
    (od / "usage.json").write_text(json.dumps({"model": a.model, "n_scenes": len(scenes), "wall_s": round(time.time() - t0, 1), "stages": C.usage, "extra_body": extra}, indent=1))
    print("NAME3D_RUN_DONE", od, flush=True)


if __name__ == "__main__":
    main()
