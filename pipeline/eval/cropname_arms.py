"""Prompts, schemas, voting and candidate retrieval of the crop-naming arms (docs/CROP_NAMING.md).  No foodscan import: runs on the cluster in the vLLM env.

An ARM is named <stage>-<variant>-<kind>:
    O-<v>-j    open vocabulary, one call per instance with all its views (joint)
    O-<v>-sc   open vocabulary, self-consistency: one call per single view + the joint call, majority over the names (joint answer wins ties)
    C-<v>-a10 / a30   closed list = table labels shortlisted by retrieval from the instance's open names (k = 10 / 30)
    C-<v>-b    closed list = the scene list from a whole-plate pass ("list every food")
    C-<v>-c    closed list = a30 shortlist + scene list
    P-<base>   plate-level pass (N4): one call per scene with the marked overview and the per-instance proposals of arm <base>
    V = plain | dim | mark (crop rendering, cropname_crops)
"""
from __future__ import annotations

import json
import re
from collections import Counter

VARIANTS = ("plain", "dim", "mark")

HOW = {
    "plain": "The images are close-up crops centred on one food item.",
    "dim": "The food item of interest is the sharp, bright one in the centre of each image; its surroundings are blurred and darkened.",
    "mark": "The food item of interest is outlined in magenta; everything else in the image is only context.",
}

OPEN_PROMPT = (
    "These {n} image(s) show the SAME single food item on a plate or in a bowl, from different viewpoints. {how} "
    "Name that one food item with the MOST SPECIFIC common English name a diner would use ('kiwi', 'sweet potato', 'grilled chicken breast', 'chicken nugget'), "
    "never a category word such as 'fruit', 'vegetable', 'meat', 'food' or 'snack'. Name the item itself, not the plate and not neighbouring foods. "
    "The lighting and colours of the photos may be unusual. Do not explain. Answer with JSON only: {{\"name\": str}}")

CLOSED_PROMPT = (
    "These {n} image(s) show the SAME single food item on a plate or in a bowl, from different viewpoints. {how} "
    "Which of the following food names is the best name for that one item? Candidates: {cands}. "
    "Choose exactly one candidate, copied exactly. The lighting and colours of the photos may be unusual. Do not explain. Answer with JSON only: {{\"name\": str}}")

SCENE_PROMPT = (
    "You are labelling a photo of food for a nutrition study. List every distinct food item visible in the image. Give each the MOST SPECIFIC common "
    "English name a diner would use ('kiwi', 'sweet potato', 'grilled chicken breast', 'white rice'), never a category word such as 'fruit', 'vegetable', "
    "'meat', 'food', 'side', 'snack' or 'produce'. Name whole items as they are (a whole kiwi is 'kiwi', not 'kiwi slices'). Also give main ingredients and the "
    "container ('plate', 'bowl', 'cup', 'other'). Do not list utensils, the table or any surface, drinks, or the container itself. Do not merge distinct items. "
    "Do not explain. Answer with JSON only: {\"items\": [{\"name\": str, \"ingredients\": [str], \"container\": str}]}")
SCENE_NOTE = "The {n} images are different views of the same plate: combine them into ONE answer and list each food once.\n\n"

PLATE_PROMPT = (
    "The {n} image(s) show the same plate from different viewpoints. Each food item is outlined in a colour and carries a number. "
    "A first pass proposed these names, one per numbered item: {props}. Review ALL items jointly. Pieces of the same food must get the same name; "
    "visibly different foods must get different names; fix names that look like a confusion between look-alike foods. Keep a proposed name when it is right. "
    "Give each item the most specific common English name a diner would use. The lighting and colours of the photos may be unusual. Do not explain. "
    "Answer with JSON only: {{\"items\": [{{\"id\": int, \"name\": str}}]}}")


def open_schema() -> dict:
    return {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"], "additionalProperties": False}


def closed_schema(cands: list[str]) -> dict:
    return {"type": "object", "properties": {"name": {"type": "string", "enum": list(cands)}}, "required": ["name"], "additionalProperties": False}


def scene_schema() -> dict:
    s = {"type": "string"}
    item = {"type": "object", "properties": {"name": s, "ingredients": {"type": "array", "items": s}, "container": s},
            "required": ["name", "ingredients", "container"], "additionalProperties": False}
    return {"type": "object", "properties": {"items": {"type": "array", "items": item}}, "required": ["items"], "additionalProperties": False}


def plate_schema(ids: list[int], cands: list[str] | None) -> dict:
    nm = {"type": "string", "enum": list(cands)} if cands else {"type": "string"}
    item = {"type": "object", "properties": {"id": {"type": "integer", "enum": list(ids)}, "name": nm}, "required": ["id", "name"], "additionalProperties": False}
    return {"type": "object", "properties": {"items": {"type": "array", "items": item}}, "required": ["items"], "additionalProperties": False}


# ---------------------------------------------------------------- parsing / voting
def parse_json(text: str):
    """Last JSON object in a reply (a thinking model may emit text before it); None if none parses."""
    text = re.sub(r"<think>.*?</think>", " ", text or "", flags=re.S)
    dec, i, last = json.JSONDecoder(), 0, None
    while True:
        i = text.find("{", i)
        if i < 0:
            return last
        try:
            last, j = dec.raw_decode(text, i)
            i = j
        except ValueError:
            i += 1


def clean_name(s) -> str:
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def _n(name: str) -> str:
    s = re.sub(r"[^a-z0-9 ]+", " ", name.lower().replace("_", " ").replace("-", " "))
    return " ".join(w[:-1] if w.endswith("s") and not w.endswith("ss") else w for w in s.split())


def vote(joint: str | None, singles: list[str | None]) -> str | None:
    """Majority over the normalised names of the joint answer and the single-view answers; ties go to the joint answer, then to the first most common."""
    ans = [a for a in [joint] + list(singles) if a]
    if not ans:
        return None
    cnt = Counter(_n(a) for a in ans)
    best = max(cnt.values())
    top = [k for k, c in cnt.items() if c == best]
    if joint and _n(joint) in top:
        return joint
    return next(a for a in ans if _n(a) in top)


GENERIC = {"fruit", "fruits", "vegetable", "vegetables", "meat", "food", "foods", "produce", "snack", "side", "side dish", "dish", "meal", "item", "starch", "protein", "grain", "dessert"}


# ---------------------------------------------------------------- candidate retrieval
def _toks(s: str) -> set[str]:
    return set(_n(s).split())


def lexical_scores(queries: list[tuple[str, float]], vocab: list[str]) -> list[float]:
    """Token-overlap (Jaccard + containment) score of each vocab label against the weighted queries; the max over queries.  CPU fallback and test oracle."""
    vt = [_toks(v) for v in vocab]
    out = [0.0] * len(vocab)
    for q, w in queries:
        qt = _toks(q)
        if not qt:
            continue
        for i, t in enumerate(vt):
            if not t:
                continue
            inter = len(qt & t)
            if inter:
                sc = w * (0.5 * inter / len(qt | t) + 0.5 * inter / len(qt) * (1.0 if qt <= t or t <= qt else 0.7))
                out[i] = max(out[i], sc)
    return out


class Embedder:
    """BAAI/bge-large-en-v1.5 text embeddings (sentence-transformers; cosine).  Built lazily so tests and the lexical path need no torch."""

    def __init__(self, model: str = "BAAI/bge-large-en-v1.5", device: str = "cuda"):
        from sentence_transformers import SentenceTransformer
        self.m = SentenceTransformer(model, device=device)
        self.cache: dict[str, object] = {}

    def enc(self, texts: list[str]):
        import numpy as np
        need = [t for t in dict.fromkeys(texts) if t not in self.cache]
        if need:
            for t, v in zip(need, self.m.encode(need, normalize_embeddings=True, batch_size=128, show_progress_bar=False)):
                self.cache[t] = v
        return np.stack([self.cache[t] for t in texts])


def shortlist(queries: list[tuple[str, float]], vocab: list[str], k: int, emb: Embedder | None = None, vemb=None) -> list[str]:
    """Top-k vocab labels for the weighted open names of one instance (score = max over queries of w x cosine; lexical score when no embedder)."""
    if not queries:
        return []
    if emb is None:
        sc = lexical_scores(queries, vocab)
    else:
        import numpy as np
        vemb = vemb if vemb is not None else emb.enc(vocab)
        qe = emb.enc([q for q, _ in queries])
        w = np.array([w for _, w in queries])[:, None]
        sc = (w * (qe @ vemb.T)).max(0)
    idx = sorted(range(len(vocab)), key=lambda i: -sc[i])[:k]
    return [vocab[i] for i in idx]


def dedupe(names: list[str]) -> list[str]:
    seen, out = set(), []
    for n in names:
        c = clean_name(n)
        if c and _n(c) not in seen and c not in GENERIC:
            seen.add(_n(c))
            out.append(c)
    return out
