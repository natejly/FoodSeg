"""2D check of foodscan.mask_split against ground-truth instance masks (synthetic scenes; development only).

    python -m eval.samlift_splitcheck run --dump ROOT_DUMP --out DIR --list dev.txt [--seed N] [--limit N]    # per scene -> DIR/<set>/<scene>.json
    python -m eval.samlift_splitcheck table --out DIR

Replays the cached SAM 3 detections up to the pre-lift hook, then for every raw food mask of every frame: GT composition (pixel share per GT item < 252 under the mask), and for each
SplitOpts config the number of parts and their GT purity.  Mask classes: single (one GT item >= 85 % of its labelled pixels), multi (>= 2 GT items each >= 15 %).
Reported per config: multi masks split / separated into distinct GT items / mean purity; single masks split (false splits); parts per split.
"""
from __future__ import annotations

import argparse
import itertools
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

GRID = {f"depth_dz{dz:g}_a{an:g}_f{fr:g}_e{er}": dict(seeds="depth", dz_cut=dz, ang_cut=an, seed_frac=fr, erode=er, lab_min=10)
        for dz, an, fr, er in itertools.product((0.003, 0.006), (20, 35), (0.03, 0.08), (0, 1))}
GRID.update({f"colour_l{lm:g}_F{fi:g}_s{so:g}": dict(seeds="colour", lab_min=lm, fisher_min=fi, solidity=so, seed_frac=0.15)
             for lm, fi, so in itertools.product((15, 25), (0, 2, 3, 4), (0, 0.85))})


class Done(Exception):
    pass


def composition(m_: np.ndarray, gt: np.ndarray) -> dict:
    out = {}
    for g in np.unique(m_[m_ >= 1000]):
        sel = m_ == g
        ids, cnt = np.unique(gt[sel], return_counts=True)
        lab = {int(i): int(c) for i, c in zip(ids, cnt) if 0 < i < 252}
        out[int(g)] = {"area": int(sel.sum()), "gt": lab}
    return out


def classify(c: dict):
    tot = sum(c["gt"].values())
    if tot < 0.5 * c["area"] or tot < 200:
        return None
    sh = sorted((v / tot for v in c["gt"].values()), reverse=True)
    if sh[0] >= 0.85:
        return "single"
    if len(sh) >= 2 and sh[1] >= 0.15:
        return "multi"
    return None


def run_scene(sd: Path, dump: Path, root: Path) -> dict:
    from eval.errbudget_synth_runmeal import setup
    from foodscan.mask_split import SplitOpts, split_raw
    from foodscan.sam_replay import ReplayBackend
    from foodscan.segment import _lowres_frames, segment_scan
    cl = root / "work" / sd.name
    shutil.rmtree(cl, ignore_errors=True)
    setup(sd, cl)
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
    res: dict = {}

    def probe(scan_dir, maps, name_px, fs):
        lr = _lowres_frames(scan_dir, (256, 192))
        comp, cls = {}, {}
        for fi, m_ in maps.items():
            gt = np.array(Image.open(cl / "masks" / f"{fi:06d}.png"))
            if gt.shape != m_.shape:
                gt = np.array(Image.fromarray(gt).resize(m_.shape[::-1], Image.NEAREST))
            comp[fi] = composition(m_, gt)
            cls[fi] = {g: classify(c) for g, c in comp[fi].items()}
        for name, kw in GRID.items():
            o = SplitOpts(**kw)
            raw2, _, _ = split_raw(scan_dir, maps, name_px, fs, o, lr=lr)
            r = {"single": 0, "single_split": 0, "multi": 0, "multi_split": 0, "multi_sep": 0, "purity_sum": 0.0, "parts_multi": 0, "parts_single": 0}
            for fi, m_ in maps.items():
                for g, k in cls[fi].items():
                    if k is None:
                        continue
                    sel = m_ == g
                    pid, cnt = np.unique(raw2[fi][sel], return_counts=True)
                    np_ = len(pid)
                    r[k] += 1
                    if k == "single":
                        r["single_split"] += np_ > 1
                        r["parts_single"] += np_ - 1
                        continue
                    r["multi_split"] += np_ > 1
                    r["parts_multi"] += np_ - 1
                    if np_ > 1:
                        dom, pur = set(), 0
                        for p in pid:
                            ps = sel & (raw2[fi] == p)
                            ids, c2 = np.unique(gt[ps], return_counts=True)
                            lab = {int(i): int(c) for i, c in zip(ids, c2) if 0 < i < 252}
                            if lab:
                                dom.add(max(lab, key=lab.get))
                                pur += max(lab.values())
                        r["multi_sep"] += len(dom) > 1
                        r["purity_sum"] += pur / max(sum(comp[fi][g]["gt"].values()), 1)
            res[name] = r
        raise Done

    try:
        segment_scan(cl, names, mode="image", out_dir=cl / "masks_sam", predictor=ReplayBackend(dump), linker=lambda *a, **k: None, pre_split=probe)
    except Done:
        pass
    shutil.rmtree(cl, ignore_errors=True)
    return res


def table(out: Path) -> str:
    tot: dict = {}
    n = 0
    for f in sorted(out.glob("*/*.json")):
        j = json.loads(f.read_text())
        n += 1
        for k, r in j.items():
            t = tot.setdefault(k, {})
            for a, b in r.items():
                t[a] = t.get(a, 0) + b
    rows = [f"2D split check, {n} scenes\n", "| config | multi masks | split % | separated % of multi | purity of split multi | single masks | false split % | extra parts per single |", "|---|---|---|---|---|---|---|---|"]
    for k, t in tot.items():
        ms, ss = max(t["multi"], 1), max(t["single"], 1)
        rows.append(f"| {k} | {t['multi']} | {100 * t['multi_split'] / ms:.0f} | {100 * t['multi_sep'] / ms:.0f} | {t['purity_sum'] / max(t['multi_split'], 1):.2f} | {t['single']} | {100 * t['single_split'] / ss:.1f} | {t['parts_single'] / ss:.2f} |")
    return "\n".join(rows) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "table"])
    ap.add_argument("--dump", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--list", type=Path)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "table":
        print(table(a.out))
        return
    import random
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    random.Random(a.seed).shuffle(lines)
    n = 0
    for sset, d in lines:
        sd = Path(d)
        f = a.out / sset / f"{sd.name}.json"
        if f.exists() or (a.limit is not None and n >= a.limit):
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        lock = f.with_suffix(".lock")
        try:
            lock.touch(exist_ok=False)
        except FileExistsError:
            continue
        f.write_text(json.dumps(run_scene(sd, a.dump / sset / f"{sd.name}.npz", a.out)))
        n += 1


if __name__ == "__main__":
    main()
