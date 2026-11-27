"""Production training loop for the SAM 3 LoRA track (results/sam3_lora/TRAINING.md). Runs on Bouchet via scripts/bouchet/sam3_lora_train.sbatch.

    python -m eval.sam3_lora.train prep  --splits DIR --out DATA                  # all train scenes -> COCO (once, CPU)
    python -m eval.sam3_lora.train train --config train_config.yaml --run NAME [--resume] [overrides k=v ...]

Uses the community Sompote/sam3_lora parts that smoke.py validated (SAM3TrainerNative = model + LoRA surgery + official sam3 loss wrapper, build_dataset) with the
SDPA attention patch, and replaces its loop: bf16 autocast (optional), gradient accumulation, linear warmup + cosine LR, gradient clipping, validation on the val
fold with the PREREG Amendment 6 metric every `val_every` optimizer steps (adapter saved, loaded through segment.Sam3ImageBackend, dumped on a frame-subsampled val set,
eval.samprompt_score own/multi share), early stopping (3 evaluations without improvement), best-adapter selection, and resume (`resume.pt`, exact data position).
Selection uses val only; dev and v5 are never read here.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import sys
import time
from pathlib import Path

DEFAULTS = dict(
    rank=16, alpha=32, dropout=0.0, lr=2e-4, weight_decay=0.01, epochs=2, batch_size=2, accum=4, warmup_frac=0.05, min_lr_frac=0.05, clip=1.0,
    amp="bf16",                     # "bf16" or "none" (fp32); TRAINING.md records what each run used
    scenes=0, frame_stride=1,       # 0 = all train scenes; every k-th scene of train.txt / every k-th frame
    val_every=500, patience=3, val_stride=4, num_negatives=3, num_cross_negatives=2,
    vision=True, detr_encoder=True, detr_decoder=True, mask_head=True,
    seed=0, max_hours=0.0, max_steps=0, workers=4,
)
TARGETS = ["q_proj", "k_proj", "v_proj", "out_proj", "qkv", "proj", "fc1", "fc2", "linear1", "linear2"]
TOL = 0.005                         # PREREG Amendment 6(4): own-share ties within 0.5 points are broken by the lower multi share


def lr_at(step: int, total: int, warmup: int, base: float, min_frac: float) -> float:
    """Linear warmup to `base` over `warmup` steps, then cosine to base * min_frac at `total`."""
    if step < warmup:
        return base * (step + 1) / warmup
    p = min(1.0, (step - warmup) / max(1, total - warmup))
    return base * (min_frac + (1 - min_frac) * 0.5 * (1 + math.cos(math.pi * p)))


def improves(cur: dict | None, best: dict | None, tol: float = TOL) -> bool:
    """PREREG Amendment 6(4): higher own share by more than `tol`, or within `tol` with a strictly lower multi share."""
    if best is None:
        return True
    if cur["own"] > best["own"] + tol:
        return True
    return abs(cur["own"] - best["own"]) <= tol and cur["multi"] < best["multi"]


def pick_scenes(rows: list, n: int) -> list:
    """Every (len // n)-th row: a deterministic subset spread over both train tags (n=0: all)."""
    if not n or n >= len(rows):
        return rows
    k = len(rows) / n
    return [rows[int(i * k)] for i in range(n)]


def epoch_batches(n: int, bs: int, seed: int, epoch: int) -> list[list[int]]:
    """Fixed shuffled batch list of an epoch (drop_last), so a resume can continue at an exact micro-batch."""
    idx = list(range(n))
    random.Random(seed * 1000 + epoch).shuffle(idx)
    return [idx[i:i + bs] for i in range(0, n - bs + 1, bs)]


def read_list(p: Path) -> list[tuple[str, Path]]:
    return [(l.split("\t")[0], Path(l.split("\t")[1].strip())) for l in Path(p).read_text().splitlines() if l.strip()]


# ---------------------------------------------------------------------------------------------------------------- data

def cmd_prep(a):
    from eval.sam3_lora import convert
    rows = read_list(a.splits / "train.txt")
    names = [sd.name for _, sd in rows]
    assert len(set(names)) == len(names), "scene dir names collide across tags (convert.write_coco keys images by dir name)"
    recs, t0 = [], time.time()
    for i, (_, sd) in enumerate(rows):
        recs += convert.scene_to_records(sd, list(range(24)))
        if i % 50 == 0:
            print("converted", i, "scenes", f"{time.time() - t0:.0f}s", flush=True)
    n = convert.write_coco(recs, a.out, "train")
    kinds = {k: sum(r["kind"] == k for r in recs) for k in ("generic", "name", "container")}
    print(json.dumps({"scenes": len(rows), "records": len(recs), "kinds": kinds, **n}), flush=True)


def filter_coco(src: Path, dst: Path, keep) -> dict:
    """Subset of the prepared COCO dir `src/train` into `dst/train` (symlinks, filtered json). keep(scene_name, frame_idx) -> bool."""
    coco = json.loads((src / "train/_annotations.coco.json").read_text())
    ims = {im["id"]: im for im in coco["images"] if keep(*_scene_frame(im["file_name"]))}
    out = dst / "train"
    out.mkdir(parents=True, exist_ok=True)
    for im in ims.values():
        link = out / im["file_name"]
        if os.path.lexists(link):
            os.unlink(link)
        os.symlink(os.path.realpath(src / "train" / im["file_name"]), link)
    anns = [x for x in coco["annotations"] if x["image_id"] in ims]
    used = {x["category_id"] for x in anns}
    new = {"images": list(ims.values()), "annotations": anns, "categories": [c for c in coco["categories"] if c["id"] in used]}
    (out / "_annotations.coco.json").write_text(json.dumps(new))
    return {"images": len(ims), "annotations": len(anns), "categories": len(new["categories"])}


def _scene_frame(fn: str) -> tuple[str, int]:
    s, _, f = Path(fn).stem.rpartition("_")
    return s, int(f)


def make_val_shadow(val_txt: Path, out: Path, stride: int) -> Path:
    """Shadow scene dirs holding every `stride`-th frame (rgb + gt/masks + instances.json as symlinks), so dump + samprompt_score run unchanged. -> list file."""
    lines = []
    for tag, sd in read_list(val_txt):
        frames = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))[::stride]
        sh = out / tag / sd.name
        for sub in ("rgb", "gt/masks"):
            (sh / sub).mkdir(parents=True, exist_ok=True)
        for f in frames:
            for sub, name in (("rgb", f.name), ("gt/masks", f"{f.stem}.png")):
                link = sh / sub / name
                if not os.path.lexists(link):
                    os.symlink(sd / sub / name, link)
        link = sh / "gt/masks/instances.json"
        if not os.path.lexists(link):
            os.symlink(sd / "gt/masks/instances.json", link)
        lines.append(f"{tag}\t{sh}")
    lst = out / "val_shadow.txt"
    lst.write_text("\n".join(lines) + "\n")
    return lst


# ---------------------------------------------------------------------------------------------------------------- validation

def evaluate(adapter: Path | None, shadow_list: Path, tmp: Path) -> dict:
    """Own / multi / missed / iou share on the val shadow set, through the production path (Sam3ImageBackend + eval.sam3_lora.dump + samprompt_score)."""
    import torch
    from eval.sam3_lora.dump import GenericBackend
    from eval.samlift_dump import dump_scene
    from eval.samprompt_score import score_scene, summarize
    from foodscan import segment
    t0 = time.time()
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    inner = segment.Sam3ImageBackend(min_thresh=0.05, cap=60, lora_ckpt=adapter)
    backend, per = GenericBackend(inner), {}
    scenes = read_list(shadow_list)
    for tag, sd in scenes:
        f = tmp / f"{sd.name}.npz"
        dump_scene(sd, f, backend, 0.05, None)
    inner.shutdown()
    del backend, inner
    segment._free_gpu()
    torch.cuda.empty_cache()
    t1 = time.time()
    for tag, sd in scenes:
        per[sd.name] = score_scene(sd, tmp / f"{sd.name}.npz")
    s = summarize(per)
    s["sec_dump"], s["sec_score"] = t1 - t0, time.time() - t1
    shutil.rmtree(tmp, ignore_errors=True)
    return s


# ---------------------------------------------------------------------------------------------------------------- training

def _float(o):
    """In place: floating tensors inside dicts / lists -> fp32 (loss and matcher run outside autocast)."""
    import torch
    if isinstance(o, torch.Tensor):
        return o.float() if o.is_floating_point() else o
    if isinstance(o, dict):
        for k in o:
            o[k] = _float(o[k])
    elif isinstance(o, list):
        for i in range(len(o)):
            o[i] = _float(o[i])
    return o


def save_adapter(model, path: Path, cfg: dict) -> None:
    import torch
    from eval.sam3_lora.smoke import _adapter_state
    tmp = path.with_name(path.name + ".tmp")
    torch.save({"alpha": cfg["alpha"], "rank": cfg["rank"], "state": _adapter_state(model)}, tmp)
    os.replace(tmp, path)


def cmd_train(a):
    import torch
    import yaml
    from eval.sam3_lora import smoke
    cfg = {**DEFAULTS, **(yaml.safe_load(a.config.read_text()) if a.config else {})}
    for kv in a.overrides:
        k, v = kv.split("=", 1)
        cfg[k] = type(DEFAULTS[k])(yaml.safe_load(v)) if k in DEFAULTS else yaml.safe_load(v)
    run = Path(a.root) / "runs" / a.run
    run.mkdir(parents=True, exist_ok=True)
    log = (run / "log.jsonl").open("a")

    def say(**kw):
        print(json.dumps(kw), flush=True)
        log.write(json.dumps(kw) + "\n"); log.flush()

    # data: filtered COCO of the prepared full train set
    drows = pick_scenes(read_list(Path(a.root) / "splits/train.txt"), cfg["scenes"])
    keep_scenes = {sd.name for _, sd in drows}
    data = run / "data"
    if not (data / "train/_annotations.coco.json").exists():
        info = filter_coco(Path(a.root) / "data/train_all", data, lambda s, f: s in keep_scenes and f % cfg["frame_stride"] == 0)
        say(event="data", scenes=len(keep_scenes), **info)
    shadow = make_val_shadow(Path(a.root) / "splits/val.txt", Path(a.root) / "data/val_shadow", cfg["val_stride"])

    sys.path.append(str(a.community))                     # after site-packages: the sam3 WHEEL, not the clone's copy
    import train_sam3_lora_native as T
    import lora_layers
    from sam3.model.model_misc import SAM3Output
    from sam3.train.data.collator import collate_fn_api
    from sam3.train.loss.loss_fns import CORE_LOSS_KEY
    from torch.utils.data import DataLoader
    smoke.patch_mha_sdpa(lora_layers.MultiheadAttentionLoRA)
    say(event="sdpa_selfcheck", max_diff=smoke.selfcheck_sdpa(lora_layers.MultiheadAttentionLoRA))
    torch.manual_seed(cfg["seed"])

    ycfg = dict(model={"name": "facebook/sam3", "cache_dir": None},
                lora=dict(rank=cfg["rank"], alpha=cfg["alpha"], dropout=cfg["dropout"], target_modules=TARGETS, apply_to_vision_encoder=cfg["vision"],
                          apply_to_text_encoder=False, apply_to_geometry_encoder=False, apply_to_detr_encoder=cfg["detr_encoder"],
                          apply_to_detr_decoder=cfg["detr_decoder"], apply_to_mask_decoder=cfg["mask_head"]),
                training=dict(data_dir=str(data), batch_size=cfg["batch_size"], num_workers=cfg["workers"], num_negatives=cfg["num_negatives"], data_format="coco",
                              prompt_source="category_name", mix_class_prompt=False, num_cross_negatives=cfg["num_cross_negatives"], learning_rate=cfg["lr"],
                              weight_decay=cfg["weight_decay"]), output=dict(output_dir=str(run)), run=cfg)
    (run / "config.yaml").write_text(yaml.safe_dump(ycfg))
    tr = T.SAM3TrainerNative(str(run / "config.yaml"))
    ds = T.build_dataset(tr.config, str(data), "train")
    params = [p for p in tr.model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=cfg["lr"], weight_decay=cfg["weight_decay"])
    nb = len(ds) // cfg["batch_size"]
    opt_per_epoch = nb // cfg["accum"]
    total = opt_per_epoch * cfg["epochs"]
    if cfg["max_steps"]:
        total = min(total, cfg["max_steps"])
    warm = max(1, int(cfg["warmup_frac"] * total))
    say(event="plan", images=len(ds), micro_batches_per_epoch=nb, opt_steps_per_epoch=opt_per_epoch, total_opt_steps=total, warmup=warm,
        trainable=sum(p.numel() for p in params), gpu=torch.cuda.get_device_name(), cfg=cfg)

    st = dict(step=0, epoch=0, pos=0, best=None, best_step=None, bad=0, hist=[], gpu_sec=0.0)
    if a.resume and (run / "resume.pt").exists():
        ck = torch.load(run / "resume.pt", map_location="cpu", weights_only=False)
        sd_ = ck["state"]
        named = {n: p for n, p in tr.model.named_parameters() if n.endswith(("lora_A", "lora_B"))}
        from eval.sam3_lora.smoke import _adapter_state
        assert set(sd_) == set(_adapter_state(tr.model)), "resume adapter keys differ from the model"
        with torch.no_grad():
            for k, v in sd_.items():
                named[k].copy_(v)
        opt.load_state_dict(ck["opt"])
        st = ck["st"]
        say(event="resumed", step=st["step"], epoch=st["epoch"], pos=st["pos"])
    elif cfg["val_every"] and not (run / "val_stock.json").exists():
        stock = evaluate(None, shadow, run / "valtmp")
        (run / "val_stock.json").write_text(json.dumps(stock))
        say(event="val_stock", **stock)

    def collate(b):
        return collate_fn_api(b, dict_key="input", with_seg_masks=True)

    dev = tr.device
    amp = cfg["amp"] == "bf16"
    tr.model.train()
    t_start, torch_gpu0 = time.time(), st["gpu_sec"]
    stop = False
    while st["step"] < total and not stop:
        batches = epoch_batches(len(ds), cfg["batch_size"], cfg["seed"], st["epoch"])
        dl = DataLoader(ds, batch_sampler=batches[st["pos"]:], num_workers=cfg["workers"], collate_fn=collate, persistent_workers=False)
        micro, acc_loss, acc_n, t0 = 0, 0.0, 0, time.time()
        opt.zero_grad(set_to_none=True)        # an epoch's leftover micro-batches (n_batches % accum) are dropped
        for item in dl:
            batch = smoke._to(item["input"], dev)
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=amp):
                out = tr.model(batch)
            with torch.autocast("cuda", enabled=False):
                for stage in out.output:
                    for d in stage:
                        _float(d)
                tg = [tr._unwrapped_model.back_convert(t) for t in batch.find_targets]
                for t in tg:
                    for k, v in t.items():
                        if isinstance(v, torch.Tensor):
                            t[k] = v.to(dev)
                with SAM3Output.iteration_mode(out, iter_mode=SAM3Output.IterMode.ALL_STEPS_PER_STAGE) as it_:
                    for so, st_ in zip(it_, tg):
                        for o in so:
                            o["indices"] = tr.matcher(o, st_)
                            for aux in o.get("aux_outputs", []):
                                aux["indices"] = tr.matcher(aux, st_)
                ld = tr.loss_wrapper(out, tg)
                loss = ld[CORE_LOSS_KEY]
            if not torch.isfinite(loss):
                say(event="nonfinite_loss", step=st["step"], micro=micro)
                raise SystemExit(5)
            (loss / cfg["accum"]).backward()
            acc_loss += float(loss); acc_n += 1; micro += 1
            st["pos"] += 1
            if micro % cfg["accum"]:
                continue
            lr = lr_at(st["step"], total, warm, cfg["lr"], cfg["min_lr_frac"])
            for g in opt.param_groups:
                g["lr"] = lr
            gn = float(torch.nn.utils.clip_grad_norm_(params, cfg["clip"]))
            opt.step(); opt.zero_grad(set_to_none=True)
            st["step"] += 1
            mk = {k: float(v) for k, v in ld.items() if torch.is_tensor(v) and v.numel() == 1 and ("mask" in k or "dice" in k)}
            say(event="step", step=st["step"], epoch=st["epoch"], lr=lr, loss=acc_loss / acc_n, grad_norm=gn, mask_terms=sum(mk.values()),
                sec=(time.time() - t0), peak_gb=torch.cuda.max_memory_allocated() / 2**30)
            acc_loss, acc_n, t0 = 0.0, 0, time.time()
            last = st["step"] >= total
            timeup = cfg["max_hours"] and (time.time() - t_start) / 3600 > cfg["max_hours"]
            if (cfg["val_every"] and st["step"] % cfg["val_every"] == 0) or last or timeup:
                cand = run / f"adapter_step{st['step']}.pt"
                save_adapter(tr.model, cand, cfg)
                v = evaluate(cand, shadow, run / "valtmp") if cfg["val_every"] else None
                if v is not None:
                    imp = improves(v, st["best"])
                    st["hist"].append({"step": st["step"], **{k: v[k] for k in ("own", "multi", "missed", "iou", "split")}, "improved": imp})
                    say(event="val", step=st["step"], improved=imp, **v)
                    if imp:
                        if st["best_step"]:
                            (run / f"adapter_step{st['best_step']}.pt").unlink(missing_ok=True)
                        st["best"], st["best_step"], st["bad"] = v, st["step"], 0
                        shutil.copy(cand, run / "adapter_best.pt")
                    else:
                        st["bad"] += 1
                        cand.unlink(missing_ok=True)
                else:
                    shutil.copy(cand, run / "adapter_best.pt"); st["best_step"] = st["step"]
                from eval.sam3_lora.smoke import _adapter_state
                st["gpu_sec"] = torch_gpu0 + time.time() - t_start
                torch.save({"state": _adapter_state(tr.model), "opt": opt.state_dict(), "st": st}, run / "resume.pt.tmp")
                os.replace(run / "resume.pt.tmp", run / "resume.pt")
                tr.model.train()
                if st["bad"] >= cfg["patience"]:
                    say(event="early_stop", step=st["step"], best_step=st["best_step"]); stop = True
                if timeup and not last:
                    say(event="time_limit", step=st["step"]); stop = True
                    raise SystemExit(0)
            if st["step"] >= total or stop:
                break
        else:
            st["epoch"] += 1
            st["pos"] = 0
    st["gpu_sec"] = torch_gpu0 + time.time() - t_start
    done = dict(event="done", step=st["step"], best_step=st["best_step"], best=st["best"], hours=st["gpu_sec"] / 3600, hist=st["hist"])
    (run / "result.json").write_text(json.dumps(done))
    say(**done)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("prep"); p.add_argument("--splits", type=Path, required=True); p.add_argument("--out", type=Path, required=True); p.set_defaults(f=cmd_prep)
    p = sp.add_parser("train"); p.add_argument("--run", required=True); p.add_argument("--config", type=Path, default=None)
    p.add_argument("--root", default="/nfs/roberts/project/cpsc4900/cpsc4900_njl36/sam3_lora"); p.add_argument("--community", type=Path, default=None)
    p.add_argument("--resume", action="store_true"); p.add_argument("overrides", nargs="*"); p.set_defaults(f=cmd_train)
    a = ap.parse_args(argv)
    if a.cmd == "train" and a.community is None:
        a.community = Path(a.root) / "tools/community"
    a.f(a)


if __name__ == "__main__":
    main()
