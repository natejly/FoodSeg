"""Opt-in raw wrong-name signals for the VLM naming step (results/user_hints/NAMING_PREREG.md). Not used by the main path.

    python -m eval.mf3d_naming_exp signals SCANS RES --keys ...        # needs $OPENAI_BASE_URL (vLLM) and the stored boxes

`collect(crops)` returns one JSON-able dict with the raw material (per-view answers, token logprobs, forced-candidate logprobs, N samples,
verifier P(yes)); features are derived later on CPU (`eval/user_hints/naming_features.py`). Each section is independent so a failed one can be redone.
"""
from __future__ import annotations

import json
import math
import os
import re

from foodscan import naming
from foodscan.naming import PROMPT_SPECIFIC, _norm, _parse, _schema, vote_items

MODEL = lambda: os.environ.get("NAMING_MODEL", "Qwen/Qwen3-VL-8B-Instruct")  # noqa: E731
NOTE = ("The {n} images are different views of the same plate: the first is taken from directly overhead, the others from the side. "
        "Combine them into ONE answer and list each food once.\n\n")
VERIFY = "Is the food in this image {name}? Answer with only Yes or No."
N_SAMPLES, TEMP, TOPK = 8, 0.7, 20


def _client():
    from openai import OpenAI
    return OpenAI(base_url=os.environ.get("OPENAI_BASE_URL"), api_key=os.environ.get("OPENAI_API_KEY", "EMPTY"))


def _user(frames, text):
    c = [{"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{naming._jpeg_b64(f)}"}} for f in frames]
    return {"role": "user", "content": c + [{"type": "text", "text": text}]}


def _prompt(frames):
    return (NOTE.format(n=len(frames)) if len(frames) > 1 else "") + PROMPT_SPECIFIC


def _fmt(p):
    return {"type": "json_schema", "json_schema": {"name": "foods", "schema": _schema(PROMPT_SPECIFIC), "strict": True}}


def _names(text):
    try:
        return [i["name"] for i in _parse(text)]
    except ValueError:
        return []


# ---- sections -------------------------------------------------------------------------------------------------------------------------
def h0(crops):
    """The unchanged crop_vote path (joint + one per view, retries included), keeping every per-view answer."""
    ans = [naming.name_scan(crops)] + [naming.name_scan([c]) for c in crops]
    return {"views": [[i["name"] for i in a] for a in ans], "answers": ans, "items": vote_items(ans)}


def logprobs(crops):
    """Greedy joint answer, schema-constrained exactly like h0's first call, with token logprobs (vLLM returns raw or processed per --logprobs-mode)."""
    r = _client().chat.completions.create(model=MODEL(), messages=[_user(crops, _prompt(crops))], temperature=0, response_format=_fmt(0),
                                          logprobs=True, top_logprobs=TOPK)
    text, toks = r.choices[0].message.content, r.choices[0].logprobs.content
    raw = [(bytes(t.bytes) if t.bytes else t.token.encode(), t) for t in toks]
    full = b"".join(b for b, _ in raw).decode("utf8", "replace")
    m = re.search(r'"name"\s*:\s*"', text)
    span = []
    if m:
        a = len(text[:m.end()].encode()); e = text.find('"', m.end()); b = len(text[:e + 1].encode()) if e >= 0 else len(text.encode())
        pos = 0
        for bs, t in raw:
            if pos + len(bs) > a and pos < b:
                span.append({"tok": t.token, "lp": t.logprob, "top": [[x.token, x.logprob] for x in t.top_logprobs]})
            pos += len(bs)
    return {"text": text, "ok_text": full == text, "n_tok": len(toks), "name_span": span,
            "head": [{"tok": t.token, "lp": t.logprob, "top": [[x.token, x.logprob] for x in t.top_logprobs]} for t in toks[:6]]}


def samples(crops):
    out = {}
    for k, fr in {"joint": crops, **{f"v{i}": [c] for i, c in enumerate(crops)}}.items():
        r = _client().chat.completions.create(model=MODEL(), messages=[_user(fr, _prompt(fr))], temperature=TEMP, top_p=1.0, n=N_SAMPLES, response_format=_fmt(0))
        out[k] = [{"text": c.message.content, "names": _names(c.message.content)} for c in r.choices]
    return out


def _fndds_heads(name, k=5):
    from eval.user_hints import e1b
    return [f["desc"].split(",")[0].strip().lower() for _, f in e1b.ranked(name, k)] if e1b.eff(name) != "food" else []


def candidates(h0_name, samp, cap=10, n_samp=4):
    """H0 name, up to 4 most frequent other sample first-item names, FNDDS top-5 heads for the H0 name; deduped by _norm."""
    cnt, first = {}, {}
    for v in samp.values():
        for s in v:
            if s["names"]:
                k = _norm(s["names"][0]); cnt[k] = cnt.get(k, 0) + 1; first.setdefault(k, s["names"][0])
    out, seen = [h0_name], {_norm(h0_name)}
    for k in sorted(cnt, key=lambda k: -cnt[k]):
        if k not in seen and len(out) < 1 + n_samp:
            out.append(first[k]); seen.add(k)
    n_sample_part = len(out)
    for h in _fndds_heads(h0_name):
        if _norm(h) not in seen:
            out.append(h); seen.add(_norm(h))
    return out[:cap], n_sample_part


def forced(crops, cands):
    """Logprob of each candidate as the first item's name (prefix `{"items": [{"name": "<cand>"`), summed over the name span incl. the closing quote."""
    out = {}
    for c in cands:
        pre = '{"items": [{"name": "'
        txt = pre + c + '"'
        r = _client().chat.completions.create(model=MODEL(), messages=[_user(crops, _prompt(crops)), {"role": "assistant", "content": txt}], max_tokens=1, temperature=0,
                                              extra_body={"prompt_logprobs": 0, "continue_final_message": True, "add_generation_prompt": False})
        pl = r.model_dump().get("prompt_logprobs")
        toks = []
        for d in pl:
            if d:
                assert len(d) == 1, "prompt_logprobs=0 should return only the prompt token"
                v = next(iter(d.values()))
                toks.append((v["decoded_token"], v["logprob"]))
        # tail tokens covering `txt`; keep those that start at/after the prefix
        tail, n = [], 0
        for t, lp in reversed(toks):
            tail.append((t, lp)); n += len(t)
            if n >= len(txt):
                break
        tail.reverse()
        off = n - len(txt); pos = -off; sel = []
        for t, lp in tail:
            if pos + len(t) > len(pre):
                sel.append((t, lp))
            pos += len(t)
        out[c] = {"lp": sum(lp for _, lp in sel), "toks": sel, "ok": "".join(t for t, _ in tail)[off:] == txt}
    return out


def verify(crops, names):
    out = {}
    for nm in names:
        pv = []
        for c in crops:
            r = _client().chat.completions.create(model=MODEL(), messages=[_user([c], VERIFY.format(name=nm))], max_tokens=1, temperature=0, logprobs=True, top_logprobs=TOPK)
            top = r.choices[0].logprobs.content[0].top_logprobs
            y = sum(math.exp(t.logprob) for t in top if t.token.strip().lower() == "yes")
            n = sum(math.exp(t.logprob) for t in top if t.token.strip().lower() == "no")
            pv.append({"yes": y, "no": n, "p_yes": y / (y + n) if y + n > 0 else None, "first": r.choices[0].message.content})
        out[nm] = pv
    return out


def collect(crops, prev=None):
    """All sections for one scan; sections already present in `prev` without an 'err' key are kept (resume / redo)."""
    out = dict(prev or {})

    def sec(name, fn):
        if name not in out or "err" in out[name]:
            try:
                out[name] = fn()
            except Exception as e:      # noqa: BLE001
                out[name] = {"err": f"{type(e).__name__}: {str(e)[:300]}"}
        return out[name]
    H = sec("h0", lambda: h0(crops))
    sec("logprobs", lambda: logprobs(crops))
    S = sec("samples", lambda: samples(crops))
    name0 = H["items"][0]["name"] if "err" not in H and H["items"] else "food"
    if "err" not in S:
        out["cands"], n_s = candidates(name0, S)
        out["n_samp_cands"] = n_s
        sec("forced", lambda: forced(crops, out["cands"]))
        sec("verify", lambda: verify(crops, out["cands"][:5]))
    return out
