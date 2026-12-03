"""Per-view VLM evidence for arm G (docs/NAME_3D.md A4).  CPU, cluster (reads the cached calls of a DEV grid run; no VLM call is made).

    python -m eval.name3d_perview --b0 B0 --n3d N3D --run OUT/dev_grid/q8/dev --model q8 --out FILE.npz --srcs gt,sam [--viewset n5] [--text T0]

For every instance and every view of the viewset the OPEN single-view call (`eval.name3d_arms.open_task([crop], text)`, the same task `eval.name3d_run` issued) is looked up in
`calls.jsonl` by its cache key, giving the model's name for that view alone; the bge-large-en-v1.5 cosine between that name and every V1 label (the study's text route, CPU) is stored
as a (n_views, 2404) float16 matrix.  Output: FILE.npz with `<src>|<scene>|<key>|sim` arrays and FILE.json with {src: {scene: {key: [names per view]}}} and the label list.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import cropname_arms as A
from eval import name3d_arms as N
from eval.cropname_run import get_name
from eval.name3d_run import Caller2, load_instances, viewset


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--b0", type=Path, required=True)
    ap.add_argument("--n3d", type=Path, required=True)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--split", default="dev")
    ap.add_argument("--srcs", default="gt,sam")
    ap.add_argument("--viewset", default="n5")
    ap.add_argument("--text", default="T0", choices=["T0", "T1"])
    ap.add_argument("--extra-body", default=None)
    ap.add_argument("--device", default="cpu")
    a = ap.parse_args(argv)
    scenes = (a.b0 / f"scenes_{a.split}.txt").read_text().split()
    vocab = json.loads((a.b0 / "vocab.json").read_text())["table"]
    cache = {}
    for ln in (a.run / "calls.jsonl").read_text().splitlines():
        if ln.strip():
            r = json.loads(ln)
            cache[r["key"]] = r
    C = Caller2.__new__(Caller2)                       # key computation only: no client, no server
    C.model, C.think, C.extra_body = a.model, False, json.loads(a.extra_body) if a.extra_body else None
    emb = A.Embedder(device=a.device)
    vemb = emb.enc(vocab)
    names: dict = {}
    arrs: dict = {}
    miss = tot = 0
    for src in a.srcs.split(","):
        inst = load_instances(a.b0, a.n3d, src, scenes)
        for (s, k), rec in inst.items():
            v = viewset(rec, a.viewset)
            if v is None:
                continue
            text = N.size_text(rec["geom"]) if a.text == "T1" else ""
            per = []
            for im in v[0]:
                tot += 1
                r = cache.get(C._key(*N.open_task([im], text)))
                if r is None:
                    miss += 1
                    per.append(None)
                else:
                    per.append(get_name(r))
            names.setdefault(src, {}).setdefault(s, {})[k] = per
            uniq = [x for x in dict.fromkeys(p for p in per if p)]
            E = dict(zip(uniq, emb.enc(uniq) @ vemb.T)) if uniq else {}
            arrs[f"{src}|{s}|{k}|sim"] = np.stack([E[p] if p else np.zeros(len(vocab)) for p in per]).astype(np.float16)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(a.out, **arrs)
    a.out.with_suffix(".json").write_text(json.dumps({"names": names, "labels": vocab, "cache_miss": miss, "n_calls": tot}))
    print("per-view names", tot, "cache misses", miss, flush=True)


if __name__ == "__main__":
    main()
