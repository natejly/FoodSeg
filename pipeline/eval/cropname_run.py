"""Runs the crop-naming arms against an OpenAI-compatible vLLM server (cluster, scripts/bouchet/cropname_gpu.sbatch).  Batches every prompt of every arm of a split.

    python -m eval.cropname_run --bundle B --out O --model NAME --split dev --mask-srcs sam,gt [--variants plain,dim,mark] [--think] [--arms-only O,C,P]

B = bundle dir: crops/{sam,gt}/<scene>/{<key>_<view>_<variant>.jpg, overview_*.jpg, meta.json}, vocab.json, scenes_<split>.txt  (cropname_crops, cropname_vocab).
Writes O/<split>/{names.json, cands.json, usage.json} and the resumable call log O/<split>/calls.jsonl.
names.json = {<mask_src>: {<arm>: {<scene>: {<key>: name}}}}; cands.json = {<mask_src>: {<arm>: {<scene>: {<key>: [candidates]}}}}.
Arm definitions: cropname_arms.  Everything is temperature 0.  --think: no JSON-schema constraint (the model may reason first; the last JSON object of the reply is parsed;
closed-list answers are snapped to the candidate list afterwards).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from eval import cropname_arms as A


class Caller:
    def __init__(self, model: str, think: bool, log: Path, workers: int = 48):
        from openai import OpenAI
        self.cl = OpenAI(base_url=os.environ["OPENAI_BASE_URL"], api_key=os.environ.get("OPENAI_API_KEY", "EMPTY"), timeout=600, max_retries=2)
        self.model, self.think, self.log, self.workers = model, think, log, workers
        self.lock = threading.Lock()
        self.cache: dict[str, dict] = {}
        if log.exists():
            for ln in log.read_text().splitlines():
                if ln.strip():
                    r = json.loads(ln)
                    self.cache[r["key"]] = r
        self.usage: dict[str, dict] = {}

    def _key(self, images, text, schema) -> str:
        h = hashlib.sha256()
        for p in images:
            h.update(Path(p).read_bytes())
        h.update(text.encode())
        h.update(json.dumps(schema, sort_keys=True).encode())
        h.update(f"{self.model}|{self.think}".encode())
        return h.hexdigest()[:24]

    def one(self, tag: str, images: list[Path], text: str, schema: dict | None) -> dict:
        key = self._key(images, text, schema)
        if key in self.cache:
            return self.cache[key]
        content = [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(Path(p).read_bytes()).decode()}} for p in images]
        content.append({"type": "text", "text": text})
        kw = dict(model=self.model, messages=[{"role": "user", "content": content}], temperature=0.0, max_tokens=1500 if self.think else 400)
        if schema is not None and not self.think:
            kw["response_format"] = {"type": "json_schema", "json_schema": {"name": "ans", "schema": schema, "strict": True}}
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

    def batch(self, tag: str, tasks: list[tuple]) -> list[dict]:
        """tasks: (images, text, schema); returns the call records in order; logs stage wall time and tokens."""
        t = time.time()
        with ThreadPoolExecutor(self.workers) as ex:
            res = list(ex.map(lambda a: self.one(tag, *a), tasks))
        u = self.usage.setdefault(tag, {"calls": 0, "pt": 0, "ct": 0, "wall_s": 0.0, "errors": 0})
        u["calls"] += len(res)
        u["pt"] += sum(r["pt"] for r in res)
        u["ct"] += sum(r["ct"] for r in res)
        u["wall_s"] += round(time.time() - t, 1)
        u["errors"] += sum(1 for r in res if r.get("error"))
        print(f"[{tag}] {len(res)} calls {time.time() - t:.0f}s errors={sum(1 for r in res if r.get('error'))}", flush=True)
        return res


def snap(name: str | None, cands: list[str]) -> str | None:
    """Closed-list answer -> candidate (exact, else normalised match, else None)."""
    if not name:
        return None
    n = A.clean_name(name)
    if n in cands:
        return n
    m = {A._n(c): c for c in cands}
    return m.get(A._n(n))


def get_name(rec: dict) -> str | None:
    j = A.parse_json(rec["text"])
    return A.clean_name(j.get("name")) if isinstance(j, dict) and j.get("name") else None


def run_source(C: Caller, B: Path, split: str, src: str, scenes: list[str], variants, vocab: dict, emb, vemb, kinds: set[str]):
    metas = {s: json.loads((B / "crops" / src / s / "meta.json").read_text()) for s in scenes}
    cdir = lambda s: B / "crops" / src / s
    inst = [(s, k, m) for s in scenes for k, m in metas[s]["instances"].items() if m["views"]]
    names: dict[str, dict] = {}
    cands: dict[str, dict] = {}

    def put(arm, s, k, v, store=names):
        store.setdefault(arm, {}).setdefault(s, {})[k] = v

    def imgs(s, k, v, view=None):
        n = len(metas[s]["instances"][k]["views"])
        return [cdir(s) / f"{k}_{r}_{v}.jpg" for r in (range(n) if view is None else [view])]

    def op(s, k, v, view=None):
        ims = imgs(s, k, v, view)
        return (ims, A.OPEN_PROMPT.format(n=len(ims), how=A.HOW[v]), A.open_schema())

    # ---- scene list (whole-plate pass), once per source
    scene_tasks = []
    for s in scenes:
        ims = [cdir(s) / f"overview_{r}.jpg" for r in range(len(metas[s]["overview_frames"]))]
        scene_tasks.append((ims, A.SCENE_NOTE.format(n=len(ims)) + A.SCENE_PROMPT if len(ims) > 1 else A.SCENE_PROMPT, A.scene_schema()))
    S: dict[str, list[str]] = {}
    for s, rec in zip(scenes, C.batch(f"{src}/scene_list", scene_tasks)):
        j = A.parse_json(rec["text"])
        S[s] = A.dedupe([i.get("name", "") for i in (j or {}).get("items", []) if isinstance(i, dict)]) if isinstance(j, dict) else []
    names["S"] = {s: {"list": v} for s, v in S.items()}

    for v in variants:
        sc_ans: dict[tuple, list] = {}
        if "O" in kinds or "C" in kinds or "P" in kinds:
            joint = C.batch(f"{src}/O-{v}-j", [op(s, k, v) for s, k, m in inst])
            singles = C.batch(f"{src}/O-{v}-views", [op(s, k, v, r) for s, k, m in inst for r in range(len(m["views"]))])
            it = iter(singles)
            for (s, k, m), jr in zip(inst, joint):
                jn = get_name(jr)
                sn = [get_name(next(it)) for _ in m["views"]]
                put(f"O-{v}-j", s, k, jn)
                put(f"O-{v}-sc", s, k, A.vote(jn, sn))
                sc_ans[(s, k)] = [x for x in [jn] + sn if x]
        if "C" in kinds:
            pairs = []
            for (s, k, m) in inst:
                ans = sc_ans.get((s, k), [])
                qs = [(q, c / max(len(ans), 1)) for q, c in __import__("collections").Counter(A.clean_name(a) for a in ans).items()]
                c30 = A.shortlist(qs, vocab["table"], 30, emb, vemb) if qs else []
                c10 = c30[:10] if emb is None else A.shortlist(qs, vocab["table"], 10, emb, vemb)
                lists = {"a10": c10, "a30": c30, "b": S[s], "c": A.dedupe(c30 + S[s]), "o": vocab["oracle"]}
                for kind, cl in lists.items():
                    put(f"C-{v}-{kind}", s, k, cl, cands)
                    pairs.append((s, k, kind, cl))
            tasks, idx = [], []
            for s, k, kind, cl in pairs:
                if not cl:
                    continue                      # no candidates (empty scene list): the arm has no answer for this instance
                ims = imgs(s, k, v)
                tasks.append((ims, A.CLOSED_PROMPT.format(n=len(ims), how=A.HOW[v], cands="; ".join(cl)), A.closed_schema(cl)))
                idx.append((s, k, kind, cl))
            for (s, k, kind, cl), rec in zip(idx, C.batch(f"{src}/C-{v}", tasks)):
                put(f"C-{v}-{kind}", s, k, snap(get_name(rec), cl))
        if "P" in kinds:
            for base in (f"O-{v}-sc", f"C-{v}-c"):
                if base not in names:
                    continue
                ptasks, pidx = [], []
                for s in scenes:
                    props = names[base].get(s, {})
                    keys = [k for k in metas[s]["instances"] if metas[s]["instances"][k]["views"]]
                    if not keys:
                        continue
                    ims = [cdir(s) / f"overview_{r}_marked.jpg" for r in range(len(metas[s]["overview_frames"]))]
                    ptxt = A.PLATE_PROMPT.format(n=len(ims), props=", ".join(f"{k}: {props.get(k) or 'unknown'}" for k in keys))
                    cl = None
                    if base.startswith("C-"):
                        cl = A.dedupe(sum((cands[base][s].get(k, []) for k in keys), []))
                    ptasks.append((ims, ptxt, A.plate_schema([int(k) for k in keys], cl)))
                    pidx.append((s, keys, cl))
                for (s, keys, cl), rec in zip(pidx, C.batch(f"{src}/P-{base}", ptasks)):
                    j = A.parse_json(rec["text"])
                    got = {str(i.get("id")): A.clean_name(i.get("name")) for i in (j or {}).get("items", []) if isinstance(i, dict)} if isinstance(j, dict) else {}
                    for k in keys:
                        nm = got.get(k)
                        nm = snap(nm, cl) if cl and nm else nm
                        put(f"P-{base}", s, k, nm or names[base].get(s, {}).get(k))
    return names, cands


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--mask-srcs", default="sam,gt")
    ap.add_argument("--variants", default=",".join(A.VARIANTS))
    ap.add_argument("--kinds", default="O,C,P")
    ap.add_argument("--think", action="store_true")
    ap.add_argument("--no-embed", action="store_true", help="lexical shortlist instead of bge-large")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    od = a.out / a.split
    od.mkdir(parents=True, exist_ok=True)
    scenes = (a.bundle / f"scenes_{a.split}.txt").read_text().split()[: a.limit]
    vocab = json.loads((a.bundle / "vocab.json").read_text())
    emb = vemb = None
    if not a.no_embed and "C" in a.kinds:
        emb = A.Embedder()
        vemb = emb.enc(vocab["table"])
    C = Caller(a.model, a.think, od / "calls.jsonl")
    allnames, allc = {}, {}
    t0 = time.time()
    for src in a.mask_srcs.split(","):
        sc = [s for s in scenes if (a.bundle / "crops" / src / s / "meta.json").exists()]
        allnames[src], allc[src] = run_source(C, a.bundle, a.split, src, sc, a.variants.split(","), vocab, emb, vemb, set(a.kinds.split(",")))
    (od / "names.json").write_text(json.dumps(allnames))
    (od / "cands.json").write_text(json.dumps(allc))
    (od / "usage.json").write_text(json.dumps({"model": a.model, "think": a.think, "n_scenes": len(scenes), "wall_s": round(time.time() - t0, 1), "stages": C.usage}, indent=1))
    print("CROPNAME_RUN_DONE", od, flush=True)


if __name__ == "__main__":
    main()
