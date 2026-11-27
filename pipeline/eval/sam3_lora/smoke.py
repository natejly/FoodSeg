"""Tooling smoke test for the SAM 3 LoRA track (results/sam3_lora/SMOKE.md). Runs on Bouchet (scripts/bouchet/sam3_lora_smoke.sbatch).

    python -m eval.sam3_lora.smoke prep  --out DIR --splits results/sam3_lora/splits   # ~20 frames -> COCO (community layout)
    python -m eval.sam3_lora.smoke train --data DIR --community CLONE --out DIR --steps 50 # community trainer parts, own 50-step loop
    python -m eval.sam3_lora.smoke sdpacheck --data DIR --adapter FILE --community CLONE # SDPA patch vs original on real activations
    python -m eval.sam3_lora.smoke eval  --data DIR --adapter FILE --community CLONE      # adapter through segment.Sam3ImageBackend

`train` needs cwd with `sam3/assets` (relative BPE path of its trainer; a dir of symlinks, see the sbatch) and uses its SAM3TrainerNative (model + LoRA surgery + the
official sam3 loss wrapper) but its own loop, so the mask loss and the per-group gradients can be logged. `eval` runs with the sam3
WHEEL (what segment.py imports), never the clone's vendored sam3.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

SCENE_IDX = (0, 150, 300, 450)       # spread over the 589 train scenes (gtrain and v3train)
FRAMES = (0, 5, 10, 15, 20)          # 4 x 5 = 20 frames
SMOKE_CFG = dict(
    model={"name": "facebook/sam3", "cache_dir": None},
    lora=dict(rank=16, alpha=32, dropout=0.0, target_modules=["q_proj", "k_proj", "v_proj", "out_proj", "qkv", "proj", "fc1", "fc2", "linear1", "linear2"],
              apply_to_vision_encoder=True, apply_to_text_encoder=False, apply_to_geometry_encoder=False,
              apply_to_detr_encoder=True, apply_to_detr_decoder=True, apply_to_mask_decoder=True),
    training=dict(data_dir="", batch_size=2, num_workers=2, num_negatives=3, data_format="coco", prompt_source="category_name",
                  mix_class_prompt=False, num_cross_negatives=2, learning_rate=2e-4, weight_decay=0.01),
    output=dict(output_dir=""),
)


def cmd_prep(a):
    from eval.sam3_lora import convert
    rows = [l.split("\t") for l in (a.splits / "train.txt").read_text().splitlines() if l.strip()]
    recs = []
    for i in SCENE_IDX:
        recs += convert.scene_to_records(Path(rows[i][1].strip()), list(FRAMES))
    n = convert.write_coco(recs, a.out, "train")
    kinds = {k: sum(r["kind"] == k for r in recs) for k in ("generic", "name", "container")}
    print(json.dumps({"scenes": [rows[i][1] for i in SCENE_IDX], "frames": len(SCENE_IDX) * len(FRAMES), "records": len(recs), "kinds": kinds, **n}))


def patch_mha_sdpa(cls) -> None:
    """The community MultiheadAttentionLoRA builds the full (B, H, T, S) score matrix with matmul (28.8 GiB allocation at batch 2 x ~15
    prompts on the 5184-token DETR encoder: OOM even on a 140 GB H200). Same projections and masks, attention via SDPA instead."""
    import torch
    import torch.nn.functional as F
    orig = cls.forward

    def forward(self, query, key, value, key_padding_mask=None, need_weights=False, attn_mask=None, average_attn_weights=True, is_causal=False):
        if need_weights:
            return orig(self, query, key, value, key_padding_mask, need_weights, attn_mask, average_attn_weights, is_causal)
        if not self.batch_first:
            query, key, value = query.transpose(0, 1), key.transpose(0, 1), value.transpose(0, 1)
        b, t, _ = query.shape
        sl = key.shape[1]
        sp = lambda x, n: x.view(b, n, self.num_heads, self.head_dim).transpose(1, 2)    # noqa: E731
        q, k, v = sp(self.q_proj(query), t), sp(self.k_proj(key), sl), sp(self.v_proj(value), sl)
        keep = None                                           # bool, True = may attend (SDPA convention); orig: True = masked out
        add = None
        if attn_mask is not None:
            m = attn_mask
            if m.dim() == 2:
                m = m[None, None]
            elif m.dim() == 3:
                m = m.unsqueeze(1) if m.shape[0] == b else m.view(b, self.num_heads, t, sl)
            if m.dtype == torch.bool:
                keep = ~m
            else:
                add = m
        if key_padding_mask is not None:
            kp = ~key_padding_mask[:, None, None, :]
            keep = kp if keep is None else keep & kp
        if keep is not None and add is not None:
            add = add.masked_fill(~keep, float("-inf")); keep = None
        mask = add if add is not None else keep
        o = F.scaled_dot_product_attention(q, k, v, attn_mask=mask, dropout_p=self.dropout if self.training else 0.0)
        o = self.out_proj(o.transpose(1, 2).reshape(b, t, self.embed_dim))
        return (o if self.batch_first else o.transpose(0, 1)), None

    cls.forward = forward
    cls._orig_forward = orig


def selfcheck_sdpa(cls) -> float:
    """max |orig - sdpa| on random inputs with a bool attn_mask and a key padding mask (must be ~1e-6)."""
    import torch
    torch.manual_seed(0)
    m = cls(16, 4, batch_first=True).eval()
    for p in m.parameters():
        torch.nn.init.normal_(p, std=0.2)
    x, y = torch.randn(2, 5, 16), torch.randn(2, 7, 16)
    am = torch.rand(5, 7) > 0.7
    am[:, 0] = False
    kp = torch.zeros(2, 7, dtype=torch.bool); kp[1, 5:] = True
    with torch.no_grad():
        a = m._orig_forward(x, y, y, key_padding_mask=kp, attn_mask=am)[0]
        b = m(x, y, y, key_padding_mask=kp, attn_mask=am)[0]
        a2 = m._orig_forward(x, y, y)[0]; b2 = m(x, y, y)[0]
    return float(max((a - b).abs().max(), (a2 - b2).abs().max()))


def _adapter_state(model):
    from lora_layers import LoRALayer
    st = {}
    for name, m in model.named_modules():
        if isinstance(m, LoRALayer):
            st[f"{name}.lora_A"], st[f"{name}.lora_B"] = m.lora_A.detach().cpu(), m.lora_B.detach().cpu()
    return st


def cmd_train(a):
    import torch
    import yaml
    sys.path.append(str(a.community))           # after site-packages: the sam3 WHEEL, not the clone's vendored copy
    import train_sam3_lora_native as T
    import lora_layers
    patch_mha_sdpa(lora_layers.MultiheadAttentionLoRA)
    print("sdpa selfcheck max diff", selfcheck_sdpa(lora_layers.MultiheadAttentionLoRA), flush=True)
    from sam3.model.model_misc import SAM3Output
    from sam3.train.loss.loss_fns import CORE_LOSS_KEY
    from sam3.train.data.collator import collate_fn_api
    from torch.utils.data import DataLoader

    a.out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(json.dumps(SMOKE_CFG))
    cfg["training"]["data_dir"], cfg["output"]["output_dir"] = str(a.data), str(a.out)
    (a.out / "config.yaml").write_text(yaml.safe_dump(cfg))
    tr = T.SAM3TrainerNative(str(a.out / "config.yaml"))
    ds = T.build_dataset(tr.config, str(a.data), "train")
    dl = DataLoader(ds, batch_size=cfg["training"]["batch_size"], shuffle=True, num_workers=2,
                    collate_fn=lambda b: collate_fn_api(b, dict_key="input", with_seg_masks=True))
    params = {n: p for n, p in tr.model.named_parameters() if p.requires_grad}
    groups = lambda n: ("segmentation_head" if "segmentation_head" in n else "vision_backbone" if "vision_backbone" in n
                        else "detr_encoder" if "transformer.encoder" in n else "detr_decoder" if "transformer.decoder" in n else "other")  # noqa: E731
    print("trainable", sum(p.numel() for p in params.values()), "tensors", len(params), "groups",
          {g: sum(groups(n) == g for n in params) for g in {groups(n) for n in params}}, flush=True)
    dev = tr.device
    torch.cuda.reset_peak_memory_stats()
    log, step, it = [], 0, iter(dl)
    tr.model.train()
    while step < a.steps:
        try:
            batch = next(it)["input"]
        except StopIteration:
            it = iter(dl)
            batch = next(it)["input"]
        batch = _to(batch, dev)
        torch.cuda.synchronize(); t0 = time.time()
        out = tr.model(batch)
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
        total = ld[CORE_LOSS_KEY]
        mask_keys = [k for k in ld if ("mask" in k or "dice" in k) and torch.is_tensor(ld[k]) and ld[k].requires_grad]
        row = {"step": step, "total": float(total), **{k: float(ld[k]) for k in ld if torch.is_tensor(ld[k]) and ld[k].numel() == 1}}
        if step in (0, 3):   # mask-loss-only gradient per group (lora_A is zero-gradient at step 0 because lora_B starts at zero)
            ml = sum(ld[k] for k in mask_keys)
            g = torch.autograd.grad(ml, list(params.values()), retain_graph=True, allow_unused=True)
            row["mask_grad"] = {}
            for (n, _), gi in zip(params.items(), g):
                kind = "A" if n.endswith("lora_A") else "B"
                d = row["mask_grad"].setdefault(f"{groups(n)}/{kind}", {"n": 0, "nonzero": 0, "norm2": 0.0})
                d["n"] += 1
                if gi is not None and float(gi.abs().sum()) > 0:
                    d["nonzero"] += 1
                    d["norm2"] += float((gi.float() ** 2).sum())
            row["mask_keys"] = mask_keys
        tr.optimizer.zero_grad()
        total.backward()
        gn = torch.sqrt(sum((p.grad.float() ** 2).sum() for p in params.values() if p.grad is not None))
        row["grad_norm"] = float(gn)
        tr.optimizer.step()
        torch.cuda.synchronize()
        row["sec"] = time.time() - t0
        log.append(row)
        if step % 5 == 0 or step in (1, 3):
            print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items() if k != "mask_grad"}), flush=True)
        step += 1
    ckpt = {"alpha": cfg["lora"]["alpha"], "rank": cfg["lora"]["rank"], "state": _adapter_state(tr.model)}
    torch.save(ckpt, a.out / "adapter.pt")
    (a.out / "train_log.json").write_text(json.dumps(log))
    mk = [k for k in log[0] if ("mask" in k or "dice" in k) and isinstance(log[0][k], float)]
    msum = lambda r: sum(r[k] for k in mk)                       # noqa: E731
    print(json.dumps({"mask_loss_keys": mk, "first5_mean": float(np.mean([msum(r) for r in log[:5]])), "last5_mean": float(np.mean([msum(r) for r in log[-5:]])),
                      "total_first5": float(np.mean([r["total"] for r in log[:5]])), "total_last5": float(np.mean([r["total"] for r in log[-5:]])),
                      "peak_mem_gb": torch.cuda.max_memory_allocated() / 2**30, "median_step_s": float(np.median([r["sec"] for r in log[3:]])),
                      "gpu": torch.cuda.get_device_name(), "adapter": str(a.out / "adapter.pt")}), flush=True)


def _to(o, dev):
    import torch
    if isinstance(o, torch.Tensor):
        return o.to(dev)
    if isinstance(o, (list, tuple)):
        return type(o)(_to(x, dev) for x in o)
    if isinstance(o, dict):
        return {k: _to(v, dev) for k, v in o.items()}
    if hasattr(o, "__dataclass_fields__"):
        for f in o.__dataclass_fields__:
            setattr(o, f, _to(getattr(o, f), dev))
    return o


def _dets(backend, img, prompts):
    st = backend.set_image(img)
    return {p: backend.detect(st, p) for p in prompts}


def _frames_prompts(a):
    """4 fixed frames (first frame of each smoke scene) x 3 prompts: generic, one item name present in that frame, 'plate'."""
    coco = json.loads((a.data / "train/_annotations.coco.json").read_text())
    cat = {c["id"]: c["name"] for c in coco["categories"]}
    byimg = {}
    for an in coco["annotations"]:
        byimg.setdefault(an["image_id"], []).append(cat[an["category_id"]])
    ims = coco["images"][:: max(1, len(coco["images"]) // 4)][:4]
    out = []
    for im in ims:
        item = next(n for n in byimg[im["id"]] if n not in ("single food item", "plate", "bowl"))
        out.append((a.data / "train" / im["file_name"], ["single food item", item, "plate"]))
    return out


def _load(f):
    """RGB, long side resized to 1008 exactly as eval.samlift_dump / segment_scan."""
    from PIL import Image
    img = Image.open(f).convert("RGB")
    sc = 1008 / max(img.size)
    return img.resize((round(img.width * sc), round(img.height * sc)), Image.BILINEAR) if sc < 1 else img


def _tf32(on: bool):
    import torch
    torch.backends.cuda.matmul.allow_tf32 = on
    torch.backends.cudnn.allow_tf32 = on
    torch.set_float32_matmul_precision("high" if on else "highest")


def _run_model(model, fp, tf32):
    """fp32 processor outputs for every (frame, prompt): {(frame, prompt): (scores [N], masks [N,H,W] bool)}, score-sorted."""
    import torch
    from PIL import Image
    from sam3.model.sam3_image_processor import Sam3Processor
    _tf32(tf32)
    pr = Sam3Processor(model.to("cuda").eval(), device="cuda", confidence_threshold=0.05)
    res = {}
    with torch.no_grad():
        for f, prompts in fp:
            st = pr.set_image(_load(f))
            for p in prompts:
                o = pr.set_text_prompt(state=st, prompt=p)
                s = o["scores"].float().cpu()
                m = o["masks"].reshape(-1, *o["masks"].shape[-2:]).bool().cpu()
                i = torch.argsort(-s)
                res[(f.name, p)] = (s[i], m[i])
    return res


def match_dets(sa, ma, sb, mb, thr=0.3, min_iou=0.99):
    """Match detections of A to B by mask IoU (greedy, A in score order); NOT by index."""
    import torch
    if len(sa) == 0 or len(sb) == 0:
        return {"na": len(sa), "nb": len(sb), "ok": int((sa >= thr).sum()) == 0, "matched": 0, "max_score_diff": 0.0, "min_iou": 1.0, "inversions": 0}
    fa, fb = ma.flatten(1).float(), mb.flatten(1).float()
    inter = fa @ fb.T
    iou = inter / (fa.sum(1)[:, None] + fb.sum(1)[None] - inter).clamp(min=1)
    used, pairs = set(), []
    for i in range(len(sa)):
        j = int(torch.argmax(torch.where(torch.tensor([k in used for k in range(len(sb))]), torch.tensor(-1.0), iou[i])))
        if j not in used and iou[i, j] >= min_iou:
            used.add(j); pairs.append((i, j))
    got = {i for i, _ in pairs}
    ok = all(i in got for i in range(len(sa)) if sa[i] >= thr) and all(j in used for j in range(len(sb)) if sb[j] >= thr)
    js = [j for _, j in pairs]
    return {"na": len(sa), "nb": len(sb), "ok": bool(ok), "matched": len(pairs),
            "max_score_diff": max([float((sa[i] - sb[j]).abs()) for i, j in pairs] or [0.0]),
            "min_iou": min([float(iou[i, j]) for i, j in pairs] or [1.0]),
            "inversions": sum(js[k] > js[k + 1] for k in range(len(js) - 1))}


def _agg(A, B):
    rows = [match_dets(*A[k], *B[k]) for k in A]
    return {"cases": len(rows), "all_ok": all(r["ok"] for r in rows), "max_score_diff": max(r["max_score_diff"] for r in rows),
            "min_matched_iou": min(r["min_iou"] for r in rows), "order_inversions": sum(r["inversions"] for r in rows),
            "dets_a": sum(r["na"] for r in rows), "dets_b": sum(r["nb"] for r in rows), "matched": sum(r["matched"] for r in rows)}


def cmd_eval(a):
    import gc
    import torch
    from PIL import Image
    from foodscan import segment
    import sam3
    print("sam3 from", sam3.__file__, flush=True)
    fp = _frames_prompts(a)
    frames = [f for f, _ in fp]
    # 1. production path (fp16 backbone, Sam3ImageBackend): stock vs adapter differ
    res = {}
    for tag, ck in (("stock", None), ("lora", a.adapter)):
        b = segment.Sam3ImageBackend(min_thresh=0.05, cap=60, device="cuda", lora_ckpt=ck)
        res[tag] = {}
        for f, prompts in fp:
            res[tag][f.name] = _dets(b, _load(f), prompts)
        b.shutdown(); del b; gc.collect(); torch.cuda.empty_cache()
    rows = []
    for f, prompts in fp:
        for p in prompts:
            (ms, ss), (ml, sl) = res["stock"][f.name][p], res["lora"][f.name][p]
            r = match_dets(torch.tensor(ss), torch.tensor(ms), torch.tensor(sl), torch.tensor(ml), min_iou=0.9)
            rows.append({"frame": f.name, "prompt": p, "n_stock": int((ss >= 0.3).sum()), "n_lora": int((sl >= 0.3).sum()),
                         "top_stock": float(ss[0]) if len(ss) else None, "top_lora": float(sl[0]) if len(sl) else None, "matched_iou0.9": r["matched"],
                         "max_score_diff_matched": r["max_score_diff"]})
    differs = sum(r["n_stock"] != r["n_lora"] or abs((r["top_stock"] or 0) - (r["top_lora"] or 0)) > 1e-3 for r in rows)
    print(json.dumps({"differs_from_stock_cases": f"{differs}/{len(rows)}", "rows": rows}, indent=1), flush=True)
    prod_lora = {(f.name, p): (torch.tensor(res["lora"][f.name][p][1]), torch.tensor(res["lora"][f.name][p][0])) for f, ps in fp for p in ps}   # (scores, masks)
    del res
    # 2. merge equivalence, fp32: LoRA-surgery model (train-time form) vs load_adapter-merged model, all matched by mask IoU
    sys.path.append(str(a.community))                      # after site-packages: the wheel's sam3 stays first
    import yaml
    from lora_layers import LoRAConfig, apply_lora_to_model
    from sam3.model_builder import build_sam3_image_model
    obj = torch.load(a.adapter, map_location="cpu")
    cfg = yaml.safe_load((a.adapter.parent / "config.yaml").read_text())["lora"]
    m1 = apply_lora_to_model(build_sam3_image_model(device="cpu"), LoRAConfig(dropout=0.0, **{k: cfg[k] for k in cfg if k != "dropout"}))
    ld = m1.load_state_dict(obj["state"], strict=False)
    lora_missing = [k for k in ld.missing_keys if "lora_" in k]
    assert not lora_missing and not ld.unexpected_keys, (lora_missing[:5], ld.unexpected_keys[:5])   # every adapter tensor landed, none left over
    out = {"surgery_load": {"missing_lora_keys": len(lora_missing), "unexpected_keys": len(ld.unexpected_keys), "adapter_tensors": len(obj["state"])}}
    S = {t: _run_model(m1, fp, t) for t in (True, False)}
    Bz = {n: p.detach().clone() for n, p in m1.named_parameters() if n.endswith("lora_B")}
    with torch.no_grad():
        for n, p in m1.named_parameters():
            if n.endswith("lora_B"):
                p.zero_()
    Z = _run_model(m1, fp, False)                          # surgery with LoRA switched off
    del m1; gc.collect(); torch.cuda.empty_cache()
    m2 = build_sam3_image_model(device="cpu")
    out["modules_merged"] = segment.load_adapter(m2, a.adapter)
    M = {t: _run_model(m2, fp, t) for t in (True, False)}
    del m2; gc.collect(); torch.cuda.empty_cache()
    m3 = build_sam3_image_model(device="cpu")
    St = _run_model(m3, fp, False)
    del m3
    out["a_surgery_vs_merged_tf32_on"] = _agg(S[True], M[True])
    out["b_surgery_vs_merged_tf32_off"] = _agg(S[False], M[False])
    out["c_surgery_lora_off_vs_stock_tf32_off"] = _agg(Z, St)          # numerics of the MHA replacement alone, no fold involved
    out["d_merged_fp32_tf32_off_vs_production_fp16_backbone"] = _agg(M[False], {k: (v[0], v[1]) for k, v in prod_lora.items()})
    print(json.dumps({"merge_equiv": out}, indent=1), flush=True)
    assert out["b_surgery_vs_merged_tf32_off"]["all_ok"] and out["a_surgery_vs_merged_tf32_on"]["all_ok"]


def _real_mha_inputs(a):
    """Capture the real (args, kwargs) of every MultiheadAttentionLoRA call: processor path (3 frames x 2 prompts) and one training batch."""
    import torch
    from PIL import Image
    import yaml
    from lora_layers import LoRAConfig, apply_lora_to_model, MultiheadAttentionLoRA
    from sam3.model.sam3_image_processor import Sam3Processor
    from sam3.model_builder import build_sam3_image_model
    import train_sam3_lora_native as T
    from sam3.train.data.collator import collate_fn_api
    from torch.utils.data import DataLoader
    obj = torch.load(a.adapter, map_location="cpu")
    cfg = yaml.safe_load((a.adapter.parent / "config.yaml").read_text())
    m = apply_lora_to_model(build_sam3_image_model(device="cpu"), LoRAConfig(dropout=0.0, **{k: cfg["lora"][k] for k in cfg["lora"] if k != "dropout"}))
    m.load_state_dict(obj["state"], strict=False)
    m.to("cuda").eval()
    cap, tag = [], ["?"]
    types = lambda n: ("detr_decoder" if "transformer.decoder" in n else "detr_encoder" if "transformer.encoder" in n else   # noqa: E731
                       "vision_backbone" if "vision_backbone" in n else "other:" + n.split(".")[0])
    for n, mod in m.named_modules():
        if isinstance(mod, MultiheadAttentionLoRA):
            def hook(mod, args, kwargs, n=n):
                cap.append((tag[0], n, types(n), mod, [x.detach() if torch.is_tensor(x) else x for x in args],
                            {k: (v.detach() if torch.is_tensor(v) else v) for k, v in kwargs.items()}))
            mod.register_forward_pre_hook(hook, with_kwargs=True)
    _tf32(False)
    pr = Sam3Processor(m, device="cuda", confidence_threshold=0.05)
    frames = _frames_prompts(a)[:3]
    with torch.no_grad():
        for f, prompts in frames:
            st = pr.set_image(_load(f))
            for p in prompts[:2]:
                tag[0] = f"proc:{f.name}:{p}"
                pr.set_text_prompt(state=st, prompt=p)
        ds = T.build_dataset(dict(training=dict(data_dir=str(a.data), data_format="coco", num_negatives=3, num_cross_negatives=2,
                                                prompt_source="category_name", mix_class_prompt=False)), str(a.data), "train")
        dl = DataLoader(ds, batch_size=2, shuffle=False, collate_fn=lambda b: collate_fn_api(b, dict_key="input", with_seg_masks=True))
        batch = _to(next(iter(dl))["input"], "cuda")
        tag[0] = "train_batch2"
        m(batch)
    return cap, MultiheadAttentionLoRA


def cmd_sdpacheck(a):
    """Patched (SDPA) vs original MultiheadAttentionLoRA forward on REAL activations of the real model, fp32, TF32 off (and on)."""
    import torch
    sys.path.append(str(a.community))
    cap, cls = _real_mha_inputs(a)
    patch_mha_sdpa(cls)
    print("captured calls", len(cap), flush=True)
    rows = {}
    seen, keep = {}, []
    for c in cap:                       # <= 3 calls per (layer type, source kind, layer index mod depth): all layer types and shapes, bounded time
        key = (c[2], c[0].split(":")[0], c[1])
        if seen.get(key, 0) < 1 or (c[1].endswith(".0.self_attn") and seen.get(key, 0) < 3):
            seen[key] = seen.get(key, 0) + 1
            keep.append(c)
    print("replaying", len(keep), "of", len(cap), flush=True)
    for tf in (False, True):
        _tf32(tf)
        for tag, name, typ, mod, args, kw in keep:
            print(tf, tag, name, flush=True)
            with torch.no_grad():
                ref = cls._orig_forward(mod, *args, **kw)[0]
                new = mod(*args, **kw)[0]
            d = (ref - new).abs()
            g = lambda i, n: kw.get(n, args[i] if len(args) > i else None)       # noqa: E731
            am, kp, q_, k_ = g(5, "attn_mask"), g(3, "key_padding_mask"), g(0, "query"), g(1, "key")
            sig = f"{typ} q{tuple(q_.shape)} k{tuple(k_.shape)} attn_mask={'None' if am is None else str(tuple(am.shape)) + '/' + str(am.dtype).split('.')[-1]} kpm={'None' if kp is None else tuple(kp.shape)}"
            r = rows.setdefault((tf, typ), {"calls": 0, "max_abs": 0.0, "max_rel": 0.0, "max_ref": 0.0, "sigs": set()})
            r["calls"] += 1
            r["max_abs"] = max(r["max_abs"], float(d.max()))
            r["max_rel"] = max(r["max_rel"], float(d.max() / ref.abs().max().clamp(min=1e-12)))
            r["max_ref"] = max(r["max_ref"], float(ref.abs().max()))
            r["sigs"].add(sig)
    out = [{"tf32": tf, "type": typ, **{k: (sorted(v) if k == "sigs" else v) for k, v in r.items()}} for (tf, typ), r in sorted(rows.items())]
    print(json.dumps(out, indent=1), flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("prep"); p.add_argument("--out", type=Path, required=True); p.add_argument("--splits", type=Path, required=True); p.set_defaults(f=cmd_prep)
    p = sp.add_parser("train"); p.add_argument("--data", type=Path, required=True); p.add_argument("--community", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True); p.add_argument("--steps", type=int, default=50); p.set_defaults(f=cmd_train)
    p = sp.add_parser("eval"); p.add_argument("--data", type=Path, required=True); p.add_argument("--adapter", type=Path, required=True)
    p.add_argument("--community", type=Path, required=True); p.set_defaults(f=cmd_eval)
    p = sp.add_parser("sdpacheck"); p.add_argument("--data", type=Path, required=True); p.add_argument("--adapter", type=Path, required=True)
    p.add_argument("--community", type=Path, required=True); p.set_defaults(f=cmd_sdpacheck)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
