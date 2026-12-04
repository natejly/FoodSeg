"""FROZEN-1 GPU stages: the shipped 8B namer, SAM 3 dumps (raw detections, replayable on CPU), and A5 (SigLIP 2 shortlist + MiniCPM-V 4.6 closed-list choice).

Every stage is resumable (an existing output is skipped, tmp + os.replace) and reads / writes under ROOT (docs/FROZEN_CONFIG.md "layout"):

    ROOT/lists/<cap>.txt                    lines  <set><TAB><scan dir>            (cap = capture tag: T0 stock, T2 low ring, R real)
    ROOT/prep/<cap>/<scene>/crops.npz       crops of the shipped namer (written by `frozen_run prep`, CPU)
    ROOT/names8b/<cap>/<scene>.json         names8b   {"names": [...], "items": [...]}
    ROOT/dump/<cap>/<scene>.npz             dump      SAM 3 raw detections of prompts "food" (= GENERIC_PHRASE), GENERIC_PHRASE, the 8B names, the oracle names (DIAGNOSTIC rows only), aux
    ROOT/bundle/<cap>/sam/<scene>/...       (written by `frozen_run bundle`, CPU)  views / crops / geometry of the pass-A instances
    ROOT/a5/<cap>/retrieval.json, names.json, lists.json    a5-embed / a5-vlm
    ROOT/dumpb/<cap>/<scene>.npz            dumpb     SAM 3 detections of the A5 names that the first dump does not hold

    python -m eval.frozen_gpu names8b --root ROOT --caps T0,T2          (needs OPENAI_BASE_URL = a vLLM Qwen3-VL-8B server, NAMING_MODEL)
    python -m eval.frozen_gpu dump    --root ROOT --caps T0,T2 [--no-oracle]
    python -m eval.frozen_gpu a5-embed --root ROOT --caps T0,T2 --siglip DIR --vocab vocab.json
    python -m eval.frozen_gpu a5-vlm   --root ROOT --caps T0,T2          (OPENAI_BASE_URL = a vLLM MiniCPM-V 4.6 server serving the name "mcpm")
    python -m eval.frozen_gpu dumpb   --root ROOT --caps T0,T2
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from pathlib import Path

import numpy as np

from eval import frozen_config as C

# ------------------------------------------------------------------------------------------------------------------------------ units


def read_units(root: Path, caps: list[str]) -> list[tuple[str, str, Path]]:
    """[(cap, set, scan dir)] in list order."""
    out = []
    for cap in caps:
        f = Path(root) / "lists" / f"{cap}.txt"
        for ln in f.read_text().splitlines():
            if ln.strip():
                sset, d = ln.split("\t")[:2]
                out.append((cap, sset, Path(d.strip())))
    return out


def _atomic_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, default=float))
    os.replace(tmp, path)


def oracle_names(sd: Path) -> list[tuple[str, int]]:
    """[(normalised name, count)] of the scene's scored GT items (gt/masks/instances.json): DIAGNOSTIC rows only (arms ORN_*), never an input of the automatic arms."""
    inst = json.loads((Path(sd) / "gt/masks/instances.json").read_text())
    cnt: dict[str, int] = {}
    for k, v in inst.items():
        if int(k) < 252:
            n = C.norm_name(v["name"])
            cnt[n] = cnt.get(n, 0) + 1
    return sorted(cnt.items())


# ------------------------------------------------------------------------------------------------------------------------------ names8b
def stage_names8b(root: Path, caps: list[str]) -> None:
    """The shipped namer on the crops captured by `frozen_run prep`: foodscan.naming.name_scan(crops, vote=True) exactly as run_meal calls it (backend openai, $NAMING_MODEL)."""
    from foodscan import naming
    for cap, _, sd in read_units(root, caps):
        f = root / "names8b" / cap / f"{sd.name}.json"
        z = root / "prep" / cap / sd.name / "crops.npz"
        if f.exists() or not z.exists():
            continue
        zz = np.load(z)
        frames = [zz[k] for k in sorted(zz.files, key=lambda s: int(s[1:]))]
        t = time.time()
        try:
            with C.scene_limit(C.SCENE_LIMIT_S["gpu"]):
                items = naming.name_scan(frames, vote=True)
            rec = {"names": [i["name"] for i in items], "items": items, "seconds": round(time.time() - t, 1), "model": os.environ.get("NAMING_MODEL")}
        except Exception as e:                                                                  # noqa: BLE001
            # a failed call (server down, time-out) is NOT written as a result: an empty names file would be taken for done by a re-run (the empty-file failure class of docs/FROZEN_CONFIG.md 8.5);
            # the cell then has no names file, so BASE / CAP of this scan become crash rows exactly as before, and a resumed stage retries it
            _atomic_json(root / "names8b_failed" / cap / f"{sd.name}.json", {"error": repr(e)[:300], "scene": sd.name})
            print("FAIL names8b", cap, sd.name, repr(e)[:200], flush=True)
            continue
        _atomic_json(f, rec)
        print("names8b", cap, sd.name, len(rec["names"]), "names", flush=True)


# ------------------------------------------------------------------------------------------------------------------------------ SAM 3 dumps
def frame_files(sd: Path) -> list[Path]:
    return sorted((Path(sd) / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))


def dump_prompts(sd: Path, prompts: list[str], out: Path, backend, meta: dict | None = None) -> float:
    """SAM 3 on every rgb frame of `sd` (sorted, resized exactly as segment_scan: long side 1008, bilinear) for every prompt; the keys "food" and GENERIC_PHRASE share ONE detection call
    (generic phrase); every other key is its own phrase.  Writes the npz of foodscan.sam_replay."""
    from foodscan.sam_replay import frame_entry
    t = time.time()
    phrase = {p: (C.GENERIC_PHRASE if p == "food" else p) for p in prompts}
    arrs: dict = {}
    idx = {"prompts": list(prompts), "min_thresh": C.SAM_MIN_THRESH, "image_side": C.SAM_IMAGE_SIDE, "frames": {}, "mask_source": "sam3", **(meta or {})}
    from PIL import Image
    for fi, fp in enumerate(frame_files(sd)):
        img = Image.open(fp).convert("RGB")
        sc = C.SAM_IMAGE_SIDE / max(img.size)
        if sc < 1:
            img = img.resize((round(img.width * sc), round(img.height * sc)), Image.BILINEAR)
        st = backend.set_image(img)
        cache: dict = {}
        dets = {}
        for p in prompts:
            ph = phrase[p]
            if ph not in cache:
                ms, ss = backend.detect(st, ph)
                cache[ph] = (np.asarray(ms).astype(bool), np.asarray(ss, np.float32))
            dets[p] = cache[ph]
        idx["frames"][str(fi)] = frame_entry(prompts, dets, fi, arrs, [img.height, img.width])
        del st
        if fi % 6 == 5:
            from foodscan import segment
            segment._free_gpu()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp.npz")
    np.savez_compressed(tmp, index=np.array(json.dumps(idx)), **arrs)
    os.replace(tmp, out)
    return time.time() - t


def _backend():
    from foodscan import segment
    return segment.Sam3ImageBackend(min_thresh=C.SAM_MIN_THRESH, cap=C.SAM_CAP)


def stage_dump(root: Path, caps: list[str], oracle: bool = True) -> None:
    backend = None
    for cap, _, sd in read_units(root, caps):
        out = root / "dump" / cap / f"{sd.name}.npz"
        nf = root / "names8b" / cap / f"{sd.name}.json"
        if out.exists() or not nf.exists():
            continue
        names8b = json.loads(nf.read_text()).get("names", [])
        orc: list = []
        if oracle and (sd / "gt/masks/instances.json").exists():
            orc = [n for n, _ in oracle_names(sd)]
        from foodscan.segment import prompt_names
        prompts = C.sam_prompts(prompt_names(names8b, 12, False) + orc)
        try:
            if backend is None:
                backend = _backend()
            with C.scene_limit(C.SCENE_LIMIT_S["gpu"]):
                s = dump_prompts(sd, prompts, out, backend, {"names8b": names8b, "oracle_names_in_dump": orc, "cap": cap, "scene": sd.name})
            print("dump", cap, sd.name, f"{s:.0f}s", len(prompts), "prompts", flush=True)
        except Exception:                                                                       # noqa: BLE001
            print("FAIL dump", cap, sd.name, flush=True)
            traceback.print_exc()


def stage_dumpb(root: Path, caps: list[str]) -> None:
    """Pass B: SAM 3 detections of the A5 names that the first dump does not hold (merged with the first dump by frozen_run when the replay dump is built)."""
    backend = None
    for cap, _, sd in read_units(root, caps):
        nf = root / "a5" / cap / "names.json"
        da = root / "dump" / cap / f"{sd.name}.npz"
        out = root / "dumpb" / cap / f"{sd.name}.npz"
        if out.exists() or not nf.exists() or not da.exists():
            continue
        names = json.loads(nf.read_text()).get(sd.name, {})
        want = sorted({C.norm_name(n) for n in names.values() if n})
        have = set(json.loads(str(np.load(da, allow_pickle=False)["index"]))["prompts"])
        new = [n for n in want if n not in have]
        if not new:
            continue
        try:
            if backend is None:
                backend = _backend()
            with C.scene_limit(C.SCENE_LIMIT_S["gpu"]):
                s = dump_prompts(sd, new, out, backend, {"cap": cap, "scene": sd.name, "pass": "B"})
            print("dumpb", cap, sd.name, new, f"{s:.0f}s", flush=True)
        except Exception:                                                                       # noqa: BLE001
            print("FAIL dumpb", cap, sd.name, flush=True)
            traceback.print_exc()


# ------------------------------------------------------------------------------------------------------------------------------ A5
def instances_of(root: Path, cap: str, scene: str) -> dict:
    """{instance key: {"views": [crop paths in selection order], "geom": dict | None}} of one bundle (eval.name3d_prep.build_scene3d output)."""
    bd = root / "bundle" / cap / "sam" / scene
    mp = bd / "meta.json"
    if not mp.exists():
        return {}
    meta = json.loads(mp.read_text())
    out = {}
    for key, rec in meta["instances"].items():
        if rec["views"]:
            out[key] = {"views": [bd / f"{key}_{r}_dim.jpg" for r in range(len(rec["views"]))][:C.A5["views"]], "geom": rec.get("geom")}
    return out


def stage_a5_embed(root: Path, caps: list[str], siglip_dir: str, vocab_path: str, device: str = "cuda") -> None:
    """SigLIP 2 So400m: the L2-normalised image embeddings of the (<= 5) crops are mean-pooled and re-normalised (eval.name3d_embed.retrieve, viewset n5) and matched by cosine to the
    text embeddings of V1 with the study's template; the top-30 of V1 are stored (A5 uses the first 10)."""
    from eval import name3d_embed as E
    v1 = json.loads(Path(vocab_path).read_text())["table"]
    model = None
    for cap in caps:
        f = root / "a5" / cap / "retrieval.json"
        if f.exists():
            continue
        if model is None:
            model = E.Siglip2(siglip_dir, device)
            t1 = model.texts([C.A5["template"].format(x) for x in v1])
            assert C.A5["template"] == E.TEMPLATE
        res: dict = {}
        scenes = sorted({sd.name for c, _, sd in read_units(root, [cap])})
        for sc in scenes:
            inst = instances_of(root, cap, sc)
            if not inst:
                continue
            paths = sorted({p for r in inst.values() for p in r["views"]}, key=str)
            Em = dict(zip(paths, model.images(paths)))
            for key, r in inst.items():
                e = np.mean([Em[p] for p in r["views"]], 0)
                e /= np.linalg.norm(e) + 1e-12
                s1 = t1 @ e
                top = np.argsort(-s1)[:30]
                res.setdefault(sc, {})[key] = {"V1": [v1[i] for i in top], "V1_scores": [float(s1[i]) for i in top[:10]]}
        if not res:                                                                             # never write an empty result: a rerun would take it for done
            print("a5-embed", cap, "no bundle instances found: nothing written", flush=True)
            continue
        _atomic_json(f, {"_meta": {"embedder": C.A5["embedder"], "path": siglip_dir, "vocab": str(vocab_path), "n_vocab": len(v1), "template": C.A5["template"]}, "res": res})
        print("a5-embed", cap, sum(len(v) for v in res.values()), "instances", flush=True)


INCOMPLETE: list = []                                                                           # (cap, server errors, unanswered instances) of the A5 stage: the process exits 3 when non-empty


def stage_a5_vlm(root: Path, caps: list[str], workers: int = 16) -> None:
    """MiniCPM-V 4.6 closed-list choice over the 5 crops and the top-10 retrieved names (eval.name3d_arms.closed_task, snap) exactly as eval.name3d_run.run_c2 builds C2.R.k5.K10.T0."""
    from eval import cropname_run as CR
    from eval import name3d_arms as N
    from eval import name3d_run as NR
    for cap in caps:
        nf, lf = root / "a5" / cap / "names.json", root / "a5" / cap / "lists.json"
        rf = root / "a5" / cap / "retrieval.json"
        if nf.exists() or not rf.exists():
            continue
        retr = json.loads(rf.read_text())["res"]
        Cl = NR.Caller2(C.A5["vlm_served_name"], False, root / "a5" / cap / "calls.jsonl", workers=workers, extra_body=C.A5["extra_body"])
        tasks, idx = [], []
        for sc in sorted(retr):
            inst = instances_of(root, cap, sc)
            for key, r in retr[sc].items():
                cl = r["V1"][:C.A5["shortlist_k"]]
                if key in inst and cl:
                    tasks.append(N.closed_task([str(p) for p in inst[key]["views"]], cl, ""))
                    idx.append((sc, key, cl))
        if not tasks:
            print("a5-vlm", cap, "no instances: nothing written", flush=True)
            continue
        names: dict = {}
        lists: dict = {}
        for (sc, key, cl), rec in zip(idx, Cl.batch(f"{cap}/c2", tasks)):
            names.setdefault(sc, {})[key] = CR.snap(CR.get_name(rec), cl)
            lists.setdefault(sc, {})[key] = cl
            if rec.get("error"):
                names[sc].setdefault("_errors", []).append(rec["error"])
        _atomic_json(lf, lists)
        _atomic_json(nf, names)
        n_err = sum(len(v.get("_errors", [])) for v in names.values())
        n_none = sum(1 for v in names.values() for k, x in v.items() if not k.startswith("_") and not x)
        print("a5-vlm", cap, len(tasks), "instances", n_err, "server errors", n_none, "instances without a name from the list", flush=True)
        if n_err or n_none:
            INCOMPLETE.append((cap, n_err, n_none))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["names8b", "dump", "dumpb", "a5-embed", "a5-vlm"])
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--caps", default="T0,T2")
    ap.add_argument("--no-oracle", action="store_true", help="dump: do not add the oracle-name prompts of the diagnostic arms")
    ap.add_argument("--siglip", default=None)
    ap.add_argument("--vocab", default=None)
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args(argv)
    caps = a.caps.split(",")
    if a.stage == "names8b":
        stage_names8b(a.root, caps)
    elif a.stage == "dump":
        stage_dump(a.root, caps, not a.no_oracle)
    elif a.stage == "dumpb":
        stage_dumpb(a.root, caps)
    elif a.stage == "a5-embed":
        stage_a5_embed(a.root, caps, a.siglip, a.vocab)
    else:
        stage_a5_vlm(a.root, caps, a.workers)
        if INCOMPLETE:
            raise SystemExit(3)                                                                 # the files are written (the cells become crash rows or run with fewer names); the job's exit status says so


if __name__ == "__main__":
    main()
