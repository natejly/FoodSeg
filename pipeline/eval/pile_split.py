"""GPT zero-shot split of a touching group's measured volume among its items (results/pile_split/PREREG.md).

    python -m eval.pile_split prep   DATA OUT [--keys k1,k2]          # build jobs.json + overlay images for every GT group with >= 2 scored items
    python -m eval.pile_split ask    OUT --keys k1,k2 [--effort E]     # synchronous calls (pilot / cost check); appends to the spend log
    python -m eval.pile_split batch  OUT --split tune|test|all         # write batch jsonl, upload, create batch -> OUT/batch_<split>.json
    python -m eval.pile_split collect OUT BATCH_JSON                   # poll/download a batch, store answers, spend log
    python -m eval.pile_split score  DATA OUT SPLIT.json GT_INFO.json  # tables (see PREREG for what is selected where)

DATA = unpacked cluster pull: DATA/<set>/<scene>/{gt.json, sam.json, ov.json, rgb{0,8,16}.jpg, m{0,8,16}.png} (ladder rung B, GT arm and C1 SAM arm).
Only synthetic dev-scene RGB frames with the group's item masks overlaid (+ ids) leave the machine. The API key is read from the repo .env, never printed.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PRICE = {"in": 10.0, "out": 40.0}                       # $/MTok assumed (true gpt-6.2-sol price unknown; same conservative assumption as agentic_food); batch = half
MODEL = "gpt-6.2-sol"
VIEWS = (0, 8, 16)
W = 1024
COLORS = [(230, 25, 75), (60, 180, 75), (0, 130, 200), (255, 225, 25), (145, 30, 180), (245, 130, 48), (70, 240, 240), (240, 50, 230), (210, 245, 60), (250, 190, 212)]
SPEND = ROOT / "results" / "pile_split" / "spend_log.jsonl"

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["shares", "confidence", "relation", "question"], "properties": {
    "shares": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["id", "share"], "properties": {"id": {"type": "integer"}, "share": {"type": "number"}}}},
    "confidence": {"type": "number"},
    "relation": {"type": "string", "enum": ["on_top", "beside", "mixed"]},
    "question": {"type": "string"}}}

SYSTEM = (
    "You estimate how a pile of touching food items divides in 3D volume. You get photos of one serving from several viewpoints; the items of one touching group are "
    "highlighted in color and numbered. Give each numbered item's share of the group's TOTAL VOLUME (milliliters of food, not visible area): fractions that sum to 1. "
    "Think about thickness and hidden parts: an item partly under another, or heaped in the dish, has more volume than its visible area suggests; thin flat items have little. "
    "Use the item names given. confidence is 0 to 1 for your share estimate as a whole. relation: on_top = some items are stacked on others, beside = side by side on the dish, "
    "mixed = both. question: ONE short question you would ask the person eating this meal to improve the split, or an empty string if you need none.")


def key_env() -> None:
    """Load OPENAI_API_KEY from the repo .env into os.environ (never printed)."""
    for ln in (ROOT / ".env").read_text().splitlines():
        if ln.startswith("OPENAI_API_KEY="):
            os.environ["OPENAI_API_KEY"] = ln.split("=", 1)[1].strip().strip("\"'")


def client():
    from openai import OpenAI
    key_env()
    return OpenAI()


def cost(u: dict, batch: bool = False) -> float:
    return (0.5 if batch else 1.0) * (u["in"] * PRICE["in"] + u["out"] * PRICE["out"]) / 1e6


def log_spend(kind: str, key: str, u: dict, batch: bool) -> None:
    SPEND.parent.mkdir(parents=True, exist_ok=True)
    with SPEND.open("a") as f:
        f.write(json.dumps(dict(t=time.strftime("%F %T"), kind=kind, key=key, model=MODEL, usage=u, usd_assumed=round(cost(u, batch), 5), batch=batch, price_assumed=PRICE)) + "\n")


# ------------------------------------------------------------------ groups
def scene_dirs(data: Path) -> list[Path]:
    return sorted(p for s in data.iterdir() if s.is_dir() for p in s.iterdir() if p.is_dir())


def gt_groups(info_scene: dict, gtm: dict) -> dict[int, list[dict]]:
    """group id -> scored GT items (id, name, vol) of the ladder's GT group; only groups with >= 2 scored items."""
    by: dict = {}
    for g in gtm["gt_items"]:
        if g["scored"]:
            i = info_scene["items"].get(str(g["id"]))
            by.setdefault(i["group"] if i else g["id"], []).append(dict(id=int(g["id"]), name=g["name"], vol=float(g["volume_ml"])))
    return {k: v for k, v in by.items() if len(v) >= 2}


def overlay(d: Path, ids: list[dict], k: int):
    from PIL import Image, ImageDraw, ImageFont
    from scipy.ndimage import binary_erosion
    im = Image.open(d / f"rgb{k}.jpg").convert("RGB")
    m = np.array(Image.open(d / f"m{k}.png"))
    a = np.array(im).astype(float)
    ring = np.zeros(m.shape, bool)
    labs = []
    for n, it in enumerate(ids):
        mk = m == it["id"]
        if mk.sum() < 50:
            continue
        c = np.array(COLORS[n % len(COLORS)], float)
        a[mk] = 0.65 * a[mk] + 0.35 * c
        ring |= mk & ~binary_erosion(mk, iterations=3)
        ys, xs = np.nonzero(mk)
        labs.append((it["id"], n, xs.mean(), ys.mean()))
    out = Image.fromarray(a.astype(np.uint8))
    arr = np.array(out)
    for n, it in enumerate(ids):
        mk = (m == it["id"]) & ring
        arr[mk] = COLORS[n % len(COLORS)]
    out = Image.fromarray(arr)
    dr = ImageDraw.Draw(out)
    try:
        ft = ImageFont.load_default(size=44)
    except TypeError:
        ft = ImageFont.load_default()
    for gid, n, x, y in labs:
        dr.text((x, y), str(gid), fill=(255, 255, 255), font=ft, stroke_width=4, stroke_fill=(0, 0, 0), anchor="mm")
    out = out.resize((W, int(W * im.size[1] / im.size[0])), Image.LANCZOS)
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=88)
    return buf.getvalue(), len(labs)


def user_text(ids: list[dict]) -> str:
    lines = "\n".join(f"- id {it['id']} ({COLORS_NAME[n % len(COLORS_NAME)]} highlight): {it['name']}" for n, it in enumerate(ids))
    return (f"Views 1-3 show the same serving. This touching group has {len(ids)} items:\n{lines}\n"
            "Give each id's share of the group's total volume (fractions summing to 1), your confidence, the stacking relation and at most one question.")


COLORS_NAME = ["red", "green", "blue", "yellow", "purple", "orange", "cyan", "magenta", "lime", "pink"]


def payload(model: str, imgs: list[bytes], text: str, effort: str) -> dict:
    content = [{"type": "input_image", "image_url": "data:image/jpeg;base64," + base64.b64encode(b).decode(), "detail": "high"} for b in imgs]
    content.append({"type": "input_text", "text": text})
    return dict(model=model, instructions=SYSTEM, input=[{"role": "user", "content": content}], max_output_tokens=8000, reasoning={"effort": effort},
                text={"format": {"type": "json_schema", "name": "pile_split", "strict": True, "schema": SCHEMA}})


# ------------------------------------------------------------------ prep / ask / batch / collect
def prep(a) -> None:
    info = json.loads(Path(a.info).read_text())
    keep = set(a.keys.split(",")) if a.keys else None
    jobs = {}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "img").mkdir(exist_ok=True)
    for d in scene_dirs(a.data):
        sk = f"{d.parent.name}:{d.name}"
        if keep and sk not in keep:
            continue
        j = json.loads((d / "gt.json").read_text())
        for g, mem in gt_groups(info[sk], j["gt_match"]).items():
            imgs = []
            for k in VIEWS:
                b, n = overlay(d, mem, k)
                if n:
                    imgs.append((k, b))
            if not imgs:
                continue
            paths = []
            for k, b in imgs:
                p = a.out / "img" / f"{d.parent.name}_{d.name}_g{g}_v{k}.jpg"
                p.write_bytes(b)
                paths.append(str(p.relative_to(a.out)))
            jobs[f"{sk}|g{g}"] = dict(items=mem, images=paths, text=user_text(mem))
    (a.out / "jobs.json").write_text(json.dumps(jobs, indent=1))
    print(len(jobs), "groups,", sum(len(v["images"]) for v in jobs.values()), "images")


def one(cl, key: str, job: dict, out: Path, effort: str) -> dict:
    imgs = [(out / p).read_bytes() for p in job["images"]]
    r = cl.responses.create(**payload(MODEL, imgs, job["text"], effort))
    u = dict(**{"in": r.usage.input_tokens, "out": r.usage.output_tokens})
    log_spend("sync", key, u, False)
    try:
        ans = json.loads(r.output_text)
    except Exception:                                       # noqa: BLE001
        ans = None
    return dict(key=key, status=r.status, usage=u, usd_assumed=cost(u), answer=ans, effort=effort)


def ask(a) -> None:
    jobs = json.loads((a.out / "jobs.json").read_text())
    ks = [k for k in jobs if k.split("|")[0] in set(a.keys.split(","))]
    cl = client()
    res = []
    for k in ks:
        r = one(cl, k, jobs[k], a.out, a.effort)
        print(k, r["status"], r["usage"], f"${r['usd_assumed']:.3f}", flush=True)
        res.append(r)
    (a.out / a.name).write_text(json.dumps(res, indent=1))
    print("total assumed sync $%.3f over %d groups" % (sum(r["usd_assumed"] for r in res), len(res)))


def batch(a) -> None:
    jobs = json.loads((a.out / "jobs.json").read_text())
    split = json.loads(Path(a.split_json).read_text())
    keep = {"tune": set(split["tune"]), "test": set(split["test"]), "all": set(split["tune"]) | set(split["test"])}[a.split]
    done = set()
    for f in a.out.glob("answers_*.json"):
        done |= {r["key"] for r in json.loads(f.read_text()) if r.get("answer")}
    ks = [k for k in jobs if k.split("|")[0] in keep and k not in done]
    lines = []
    for k in ks:
        imgs = [(a.out / p).read_bytes() for p in jobs[k]["images"]]
        lines.append(json.dumps(dict(custom_id=k, method="POST", url="/v1/responses", body=payload(MODEL, imgs, jobs[k]["text"], a.effort))))
    p = a.out / f"batch_{a.split}.jsonl"
    p.write_text("\n".join(lines) + "\n")
    print(len(ks), "requests,", p.stat().st_size // 1024, "KB")
    cl = client()
    f = cl.files.create(file=p.open("rb"), purpose="batch")
    b = cl.batches.create(input_file_id=f.id, endpoint="/v1/responses", completion_window="24h")
    (a.out / f"batch_{a.split}.json").write_text(json.dumps(dict(id=b.id, file=f.id, n=len(ks), status=b.status)))
    print("batch", b.id, b.status)


def collect(a) -> None:
    cl = client()
    bj = json.loads(Path(a.batch_json).read_text())
    b = cl.batches.retrieve(bj["id"])
    print(b.status, b.request_counts)
    if b.status != "completed":
        return
    res = []
    for ln in cl.files.content(b.output_file_id).text.splitlines():
        r = json.loads(ln)
        body = (r.get("response") or {}).get("body") or {}
        u = body.get("usage") or {}
        uu = {"in": u.get("input_tokens", 0), "out": u.get("output_tokens", 0)}
        txt = ""
        for o in body.get("output", []):
            for c in o.get("content", []) or []:
                if c.get("type") == "output_text":
                    txt += c["text"]
        try:
            ans = json.loads(txt)
        except Exception:                                   # noqa: BLE001
            ans = None
        log_spend("batch", r["custom_id"], uu, True)
        res.append(dict(key=r["custom_id"], status=body.get("status"), usage=uu, usd_assumed=cost(uu, True), answer=ans, effort="batch"))
    Path(a.out / f"answers_{Path(a.batch_json).stem}.json").write_text(json.dumps(res, indent=1))
    print(len(res), "answers, assumed $%.3f" % sum(r["usd_assumed"] for r in res))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("prep"); p.add_argument("data", type=Path); p.add_argument("out", type=Path); p.add_argument("--keys"); p.add_argument("--info", default=str(ROOT / "results/plated_volume/tables/gt_info.json"))  # noqa: E702
    p = sp.add_parser("ask"); p.add_argument("out", type=Path); p.add_argument("--keys", required=True); p.add_argument("--effort", default="medium"); p.add_argument("--name", default="answers_pilot.json")  # noqa: E702
    p = sp.add_parser("batch"); p.add_argument("out", type=Path); p.add_argument("--split", required=True); p.add_argument("--effort", default="medium"); p.add_argument("--split-json", default=str(ROOT / "results/plated_volume/stack/split.json"))  # noqa: E702
    p = sp.add_parser("collect"); p.add_argument("out", type=Path); p.add_argument("batch_json", type=Path)  # noqa: E702
    a = ap.parse_args(argv)
    {"prep": prep, "ask": ask, "batch": batch, "collect": collect}[a.cmd](a)


if __name__ == "__main__":
    main()
