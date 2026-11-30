"""Plated naming improvement (results/user_hints/NAMING_IMPROVE_PREREG.md).

    python -m eval.user_hints.naming_improve split          # writes TUNE/TEST key files (CPU, deterministic)
    python -m eval.user_hints.naming_improve run CROPS OUT KEYS VARIANTS      # cluster, $OPENAI_BASE_URL set: plated crops -> OUT/names/<variant>/<key>.json
    python -m eval.user_hints.naming_improve mf3d SCANS BOXES OUT KEYS VARIANTS  # cluster: MF3D orbit crops (stored boxes) -> OUT/mf3d/<variant>/<key>.json
    python -m eval.user_hints.naming_improve judge OUT                        # cluster: existing judge (plated_validate.PROMPT, unchanged) on every (name, GT) pair -> OUT/judged.json
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[3] / "results"
OUT = R / "user_hints" / "naming_improve"


def split():
    inv = json.loads((R / "synth_v5/inventory_existing.json").read_text())
    ty = {}
    for sset, rows in inv.items():
        for r in rows:
            ty[f"{sset}_{r['scene']}"] = "nv3d" if any(i["source"] == "nv3d" for i in r["items"]) else "procedural"
    keys = []
    for ln in (R / "sam3_lora/splits/dev.txt").read_text().splitlines():
        if ln.strip():
            s, p = ln.split("\t"); keys.append(f"{s}_{Path(p).name}")
    h = lambda k: hashlib.sha256(k.encode()).hexdigest()   # noqa: E731
    tune, test, cnt = [], [], {}
    for t in ("procedural", "nv3d"):    # within each stratum sort by hash and alternate: TUNE gets ranks 0,2,4.. TEST 1,3,5..
        for i, k in enumerate(sorted((k for k in keys if ty[k] == t), key=h)):
            (tune if i % 2 == 0 else test).append(k)
        cnt[t] = sum(ty[k] == t for k in keys)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tune_keys.txt").write_text("\n".join(sorted(tune)) + "\n")
    (OUT / "test_keys.txt").write_text("\n".join(sorted(test)) + "\n")
    print(len(keys), "scenes; strata", cnt, "TUNE", len(tune), "TEST", len(test),
          "nv3d in TUNE/TEST", sum(ty[k] == "nv3d" for k in tune), sum(ty[k] == "nv3d" for k in test))


def _write(dst: Path, obj):
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(obj))


def _naming(crops, variants, base_ans=None):
    from foodscan.naming_variants import name_variant
    res = {}
    for v in variants:
        r = name_variant(crops, v, base_ans)
        ans = r.pop("answers", None)
        if v == "base":
            base_ans = ans
        res[v] = r
    return res


def _pool(fn, todo, workers=32):
    import traceback
    from concurrent.futures import ThreadPoolExecutor

    def w(t):
        try:
            fn(*t)
        except Exception:      # noqa: BLE001
            print("ERR", t[0], traceback.format_exc()[-500:], file=sys.stderr, flush=True)
    with ThreadPoolExecutor(workers) as ex:
        for i, _ in enumerate(ex.map(w, todo)):
            if i % 25 == 0:
                print("done", i, len(todo), flush=True)


def run(crops_dir, out, keys, variants):
    import io

    import numpy as np
    from PIL import Image
    vs = variants.split(",")
    vs = sorted(vs, key=lambda v: v != "base")      # base first so sv reuses its answers

    def one(k):
        todo = [v for v in vs if not (out / "names" / v / f"{k}.json").exists()]
        if not todo:
            return
        z = np.load(crops_dir / "crops" / f"{k}.npz")
        crops = [np.asarray(Image.open(io.BytesIO(z[f"c{i}"].tobytes())).convert("RGB")) for i in range(3)]
        gt = json.loads(str(z["meta"]))["oracle"]
        for v, r in _naming(crops, todo).items():
            _write(out / "names" / v / f"{k}.json", {"key": k, "gt": gt, "names": [i["name"] for i in r["items"]], **r})
    _pool(one, [(k,) for k in keys])


def mf3d(scans, boxes, out, keys, variants):
    from foodscan.loader import Scan
    from foodscan.naming import crop_view, pick_frames
    vs = sorted(variants.split(","), key=lambda v: v != "base")

    def one(k):
        todo = [v for v in vs if not (out / "mf3d" / v / f"{k}.json").exists()]
        if not todo:
            return
        fr = pick_frames(Scan(scans / "orbit" / k, poses="arkit"), 3)
        bj = json.loads((boxes / "orbit" / f"{k}.json").read_text())["boxes"]
        crops = [crop_view(f.rgb(), b) for f, b in zip(fr, bj)]
        for v, r in _naming(crops, todo).items():
            _write(out / "mf3d" / v / f"{k}.json", {"key": k, "names": [i["name"] for i in r["items"]], **r})
    _pool(one, [(k,) for k in keys])


def judge(out):
    """Every (name or alternative, GT name) pair of the plated outputs, judged once by the unchanged existing judge."""
    from eval.user_hints import plated_validate as pv
    pairs = set()
    for f in (out / "names").glob("*/*.json"):
        d = json.loads(f.read_text())
        for n in d["names"] + [a for al in d.get("alts", {}).values() for a in al]:
            for g in d["gt"]:
                pairs.add((n, g))
    pj = out / "pairs.json"
    pj.write_text(json.dumps({"unique": sorted(pairs)}))
    pv.judge(str(pj), str(out / "judged.json"))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "split":
        split()
    elif c == "run":
        run(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]).read_text().split(), sys.argv[5])
    elif c == "mf3d":
        mf3d(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5]).read_text().splitlines(), sys.argv[6])
    elif c == "judge":
        judge(Path(sys.argv[2]))
