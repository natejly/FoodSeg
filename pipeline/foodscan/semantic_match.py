"""Semantic FNDDS retrieval arms S-b / S-c / S-d (results/food_matching/SEMANTIC_PREREG.md).

The FNDDS description embeddings are a precomputed file (data/fndds/fndds_minilm_l6_v2.npz, built by `python -m foodscan.semantic_match build`);
the query model (sentence-transformers all-MiniLM-L6-v2) is OPTIONAL: when the package, the model or the index is missing, `ranked` returns None and the
caller uses the lexical matcher. Arms: "b" pure embedding, "c" L1 exact/alias hits first, "d" = c + fixed rule rerank.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[2] / "data" / "fndds"
INDEX = DATA / "fndds_minilm_l6_v2.npz"
MODEL = "sentence-transformers/all-MiniLM-L6-v2"
COOKED = {"cooked", "boiled", "baked", "roasted", "steamed", "fried", "grilled", "toasted", "sauteed", "scrambled", "poached", "broiled", "braised", "prepared"}
NFS = {"nfs", "ns", "baby", "infant", "toddler", "formula"}
W_HEAD, W_STATE, W_NFS, TOPN = 0.10, 0.05, 0.10, 10      # fixed in SEMANTIC_PREREG.md, not fitted
_warned = [False]


def _warn(msg: str) -> None:
    if not _warned[0]:
        _warned[0] = True
        print(f"semantic_match: {msg}; falling back to the lexical matcher", file=sys.stderr)


@lru_cache(maxsize=1)
def _model():
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(MODEL, device="cpu")
    except Exception as e:                                  # package / weights absent
        _warn(f"embedding model unavailable ({type(e).__name__})")
        return None


@lru_cache(maxsize=1)
def _index():
    if not INDEX.exists():
        _warn("no precomputed index")
        return None
    z = np.load(INDEX, allow_pickle=False)
    return z["codes"], z["emb"].astype(np.float32)


@lru_cache(maxsize=4096)
def embed(text: str):
    m = _model()
    return None if m is None else m.encode([text], normalize_embeddings=True, show_progress_bar=False)[0].astype(np.float32)


def build(csv_path: Path | None = None) -> None:
    """Precompute the description embeddings (needs sentence-transformers). Row order = the FNDDS csv = nutrition._fndds_index."""
    import csv
    p = csv_path or DATA / "fndds_2019_2020_per100g.csv"
    rows = list(csv.DictReader(open(p, newline="")))
    from sentence_transformers import SentenceTransformer
    e = SentenceTransformer(MODEL, device="cpu").encode([r["description"] for r in rows], normalize_embeddings=True, batch_size=64, show_progress_bar=False)
    np.savez_compressed(INDEX, codes=np.array([r["food_code"] for r in rows]), emb=e.astype(np.float16))
    print("wrote", INDEX, e.shape)


def _qtoks(name: str):
    from . import matching as M
    from . import nutrition as N
    q = N._toks(M.strip_parts(name), alias=True)
    return [w for w in q if w not in N._SHAPE_WORDS] or q


def _bonus(q: list[str], r: dict) -> float:
    qs, ds = set(q), set(r["head"]) | r["rest"]
    h = 1.0 if r["head"] and q and r["head"][-1] == q[-1] else 0.0
    pref = {"raw"} if qs & {"raw", "fresh"} else COOKED
    s = 1.0 if ds & pref else (-1.0 if ds & ({"raw"} | COOKED) else 0.0)
    n = 1.0 if (ds & NFS) - qs else 0.0
    return W_HEAD * h + W_STATE * s - W_NFS * n


def ranked(name: str, k: int, arm: str, lexical, data_dir=None) -> list[dict] | None:
    """Top-k FNDDS index rows for arm b / c / d; `lexical(name, k)` is the L1 matcher. None when the embedding path is unavailable (caller falls back)."""
    from . import nutrition as N
    ix, v = _index() or (None, None)
    e = embed(name) if ix is not None else None
    if e is None:
        return None
    path = N.DEFAULT_DATA_DIR / "fndds" / "fndds_2019_2020_per100g.csv"
    idx = N._fndds_index(str(path))
    q = _qtoks(name)
    if arm in ("c", "d"):
        lex = lexical(name, k)
        if lex and set(lex[0]["head"]) == set(q):
            return lex
    cos = v @ e
    if arm == "d":
        top = np.argsort(-cos, kind="stable")[:TOPN]
        top = sorted(top, key=lambda i: -(cos[i] + _bonus(q, idx[i])))
    else:
        top = np.argsort(-cos, kind="stable")
    return [idx[i] for i in top[:k]]


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
