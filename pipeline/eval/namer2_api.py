#!/usr/bin/env python3
"""namer2_api: the three paid naming arms of track MAIN/namer2 (docs/NAMER2.md 0.4 and 0.9), gpt-6.1-terra through the project's Responses-API plumbing.

    N2  chooser over the pooled top-10 (list10) + 'none of these'
    N3  free naming, three names (the first is the item's name, the others only feed N4)
    N4  chooser over the union list: list10, then N3's names of the same instance, then 'none of these'

    python3 -I pipeline/eval/namer2_api.py pilot [--probe-high]
    python3 -I pipeline/eval/namer2_api.py run --arm N2|N3|N4 [--sets val dev sealed] [--max-usd X] [--max-plates N] [--retry-errors]
    python3 -I pipeline/eval/namer2_api.py estimate --arm N2|N3|N4 [--sets ...]
    python3 -I pipeline/eval/namer2_api.py spend
    python3 -I pipeline/eval/namer2_api.py status [--sets ...]

`estimate`, `spend` and `status` never read the key.  `pilot` and `run` read it at run time (see Secrets).
Exit codes of `run`: 0 finished or stopped before the cap (the reason is printed), 3 another run of the arm holds the lock, 4 a whole batch failed at the API (stopped, nothing recorded for it).

LAYOUT (NM2 = /home/nate/data/foodseg_main/namer2, outside git)
    data/<set>/instances.jsonl, data/<set>/crops/      the instance tables and the crops (namer2_core.py); data/plan_api.jsonl = coverage order (namer2_data.py plan)
    out/<arm>/<set>.jsonl     one namer2_core.out_record per instance, appended as each answer arrives.  Readers take the LAST record per (set, scene, inst): a retried
                              error (--retry-errors) is followed by its new record.  status: ok | none | bad | error.  `choice` = the chosen candidate (chooser arms; null
                              for none / bad / error and for the free arm), `names` = the cleaned names in answer order (free arm; null on chooser arms), `list` = the candidates
                              shown WITHOUT the final constant 'none of these', `pt` / `ct` = prompt / completion tokens (reasoning tokens are in ct), `usd` = the cost of the call
                              that produced the answer (for an answer served from the request cache: the original call's cost; the ledger is the authority on spend).
    pilot/                    pilot answers per arm, the --probe-high answers (a separate file, never used), pilot_report.json.  The pilot does NOT write out/: its answers stay
                              in the request cache and the full run re-asks the identical request (cache hit, no cost).
    llm_cache/                request cache + ledger.jsonl of kcalpath_llm.LLMClient;  spend.json next to it (`spend`, and at the end of every pilot / run).

IMAGES  each crop is prepared as 512 px on the longer side (PIL, Lanczos), JPEG quality 90, no metadata, sent as an input_image with detail 'low'.  The user message holds the
        crops (in file order) and then the prompt text of namer2_core.instance_task, nothing else (no instructions, no scene id, no path, no file name, no truth).  The built request
        keeps the crops as {"type": "image", "source": {"type": "base64", "detail": "low", ...}} blocks, which kcalpath_llm hashes for the cache key AND for the saved request (the stock
        OpenAIResponsesBackend would save the data URLs, i.e. the image bytes); the data URL is made only in `complete`, on the way out.  The cache key therefore hashes the PREPARED
        bytes, and a saved request records `detail` next to each image hash.  Detail 'high' (the probe) is a different backend name, hence its own cache entries.

BUDGET (docs/NAMER2.md 0.9)  track cap CAP_USD = 15.0 (LLMClient's hard cap), of which RESERVE_USD = 2.0 are kept for stage 2: the run cap is 13.0 on the LEDGER total.  Calls go in
        batches of at most 40 calls made of WHOLE plates (consecutive plan rows of one plate); before every batch the cost is estimated (mean tokens per real call of this arm in the
        ledger, 1500 in / 200 out before any measurement, times 1.5) and a batch that would take the ledger past the cap is trimmed plate by plate; when not even the first plate fits
        the run stops (exit code 0, reason printed).  `--max-usd X` (at most 15.0) replaces the 13.0 as the ledger ceiling of this run; `--max-plates N` stops after the first N plates of
        the filtered plan (all arms can be advanced to the same plate: equal coverage).
RESUME  `run` skips every instance that already has a record in out/<arm>/<set>.jsonl (`--retry-errors`: except those whose latest record is an error), appends each answer as it
        arrives, drops a torn last line, and holds a lock per arm (a second run of the same arm refuses).  A rerun after losing out/ costs nothing: the requests are identical and cached.
        An API failure after the backend's retries is an 'error' record for that instance, never a crash.  If EVERY call of a batch (five or more) fails, the run stops without
        recording that batch (a bad key or a dead connection must not fill out/ with errors); exit code 4.
N4      reads out/N3/<set>.jsonl: an instance without an N3 record of status ok (with names) is skipped and counted.  When the union adds nothing to list10 the request is identical to N2's
        and is served from the cache.

SECRETS  the key is read at run time from the key file only (name_judge.load_key: the environment is ignored on purpose) into process memory; never printed, written, cached or put on a
        command line; exception text goes through name_judge.scrub; the saved requests hold image hashes, no bytes and no key.  The tests use a fake key and a fake HTTP opener.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import fcntl
import http.client
import io
import json
import os
import random
import re
import sys
import threading
import time
import traceback
import urllib.error
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import PIL  # noqa: E402
from PIL import Image  # noqa: E402

from eval import name_judge as NJ  # noqa: E402  (load_key, scrub: the project's key policy, one copy)
from eval import namer2_core as K  # noqa: E402
from eval import namer2_data as D  # noqa: E402
from tools import kcalpath_llm as L  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
NM2 = K.NM2
PROJECT_SPEND = REPO / "results" / "namejudge" / "spend.json"     # project_total_usd before this track (read only)

MODEL = "gpt-6.1-terra"
EFFORT = "low"
DETAIL = "low"
MAX_OUTPUT_TOKENS = 2000
CROP_PX = 512
JPEG_QUALITY = 90
WORKERS = 8
BATCH = 40
CAP_USD = 15.0                          # the track's cap = LLMClient's hard cap
RESERVE_USD = 2.0                       # kept for the judge calls of stage 2
SAFETY = 1.5
DEFAULT_TOKENS = {"input": 1500, "output": 200}      # per call, before any measurement of an arm
PROJECT_CAP_USD = 75.0
PILOT_N = 40
PROBE_N = 3
BREAKER_MIN = 5                         # a batch of at least this many calls that ALL fail stops the run
ARMS = ("N2", "N3", "N4")
TRACK = "MAIN/namer2"

_KEY_SEEN: list = [None]                # the key in use, only for scrubbing the text of an unexpected top-level error


# ------------------------------------------------------------------------------------------------------------------ paths (NM2 is read at call time: tests move it)
def p_out(arm: str, sname: str) -> Path:
    return Path(NM2) / "out" / arm / f"{sname}.jsonl"


def p_instances(sname: str) -> Path:
    return Path(NM2) / "data" / sname / "instances.jsonl"


def p_crops(sname: str) -> Path:
    return Path(NM2) / "data" / sname / "crops"


def p_plan() -> Path:
    return Path(NM2) / "data" / "plan_api.jsonl"


def p_cache() -> Path:
    return Path(NM2) / "llm_cache"


def p_pilot() -> Path:
    return Path(NM2) / "pilot"


# ------------------------------------------------------------------------------------------------------------------ images
LANCZOS = getattr(Image, "Resampling", Image).LANCZOS        # `python3 -I` sees the system Pillow (9.0.1, no Image.Resampling), pytest the user-site one (12.x)


def prepare_crop(path) -> bytes:
    """One crop as sent: 512 px on the longer side (Lanczos), JPEG quality 90, 4:2:0, no metadata (EXIF, comments and the file name are not carried over)."""
    with Image.open(path) as im:
        im = im.convert("RGB")
    w, h = im.size
    s = CROP_PX / max(w, h)
    im = im.resize((max(1, round(w * s)), max(1, round(h * s))), LANCZOS)
    im.info = {}                                                     # Pillow would write the source's JPEG comment (it travels in `info` through convert and resize)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=JPEG_QUALITY, subsampling="4:2:0")
    return buf.getvalue()


def image_block(jpeg: bytes) -> dict:
    """The block form kcalpath_llm hashes ({"type": "image", "source": {"type": "base64", ...}}); no `_path`: nothing but the bytes."""
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(jpeg).decode()}}


# ------------------------------------------------------------------------------------------------------------------ backend and client
class ApiError(RuntimeError):
    """An API failure after the backend's retries; the text is already scrubbed of the key."""


TRANSIENT = (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, ValueError)


class NamerBackend(L.OpenAIResponsesBackend):
    """kcalpath_llm's Responses-API backend with a strict JSON schema, no reasoning blobs, no temperature (the models reject it), no instructions (the prompt is in the user message),
    images as input_image parts with `detail`, and exception text scrubbed of the key.  A distinct `name` keeps its requests apart in the request cache (and a different detail
    is a different name: the cache key does not see it otherwise)."""
    NAME = "openai-responses-namer2-v1"

    def __init__(self, model: str, effort: str = EFFORT, api_key: str | None = None, opener=None, timeout: float = 300.0, detail: str = DETAIL):
        if not api_key:                                   # the base class would fall back to the environment: never
            raise SystemExit("namer2_api: no key given (the environment is ignored on purpose)")
        super().__init__(model, effort=effort, api_key=api_key, timeout=timeout, opener=opener, structured=True)
        self.detail = detail
        self.name = self.NAME if detail == DETAIL else f"{self.NAME}-detail-{detail}"

    def metadata(self) -> dict:
        return dict(backend=self.name, model=self.model, effort=self.effort, temperature="not sent (not accepted by the model)", store=False, strict_schema=True, detail=self.detail,
                    image_prep=f"longer side {CROP_PX} px, Lanczos, JPEG quality {JPEG_QUALITY}, no metadata", pillow=PIL.__version__)

    def build_request(self, system, tools, messages, schema, max_tokens) -> dict:
        """The saved request: the crops stay image BLOCKS here (LLMClient hashes them for the saved copy); `complete` turns them into input_image data URLs."""
        req = super().build_request(system, tools, [], schema, max_tokens)          # model, max_output_tokens, store, reasoning (+ tools); the input is built below
        req.pop("include", None)
        if not system:
            req.pop("instructions", None)
        items = []
        for m in L._strip_private(messages):
            if m["role"] != "user":
                raise ValueError("NamerBackend sends one user message of images and text only")
            c = [{"type": "text", "text": m["content"]}] if isinstance(m["content"], str) else m["content"]
            parts = []
            for b in c:
                if b["type"] == "image":
                    parts.append(dict(b, source=dict(b["source"], detail=self.detail)))        # `detail` rides in the block's source: LLMClient keeps it in the saved (hashed) request
                elif b["type"] == "text":
                    parts.append({"type": "input_text", "text": b["text"]})
                else:
                    raise ValueError(f"unsupported block type {b['type']!r}")
            items.append({"role": "user", "content": parts})
        req["input"] = items
        if schema is not None:
            req["text"] = {"format": {"type": "json_schema", "name": "answer", "schema": schema, "strict": True}}
        return req

    def wire(self, req: dict) -> dict:
        """The request as it goes out: image blocks -> input_image parts (data URL, detail)."""
        items = []
        for it in req["input"]:
            c = it.get("content")
            if isinstance(c, list):
                c = [{"type": "input_image", "image_url": f"data:{p['source']['media_type']};base64,{p['source']['data']}", "detail": p["source"].get("detail", self.detail)}
                     if p.get("type") == "image" else p for p in c]
                it = dict(it, content=c)
            items.append(it)
        return dict(req, input=items)

    def complete(self, req: dict) -> dict:
        wire = self.wire(req)
        err = None
        for attempt in range(4):
            try:
                return super().complete(wire)
            except TRANSIENT as e:                                   # transient network trouble (HTTP statuses are handled, with backoff, by the base class)
                err = e
                if attempt < 3:
                    time.sleep(2 ** attempt * 2)
            except Exception as e:                                   # noqa: BLE001
                raise ApiError(NJ.scrub(f"{type(e).__name__}: {e}", self.api_key)) from None
        raise ApiError(NJ.scrub(f"{type(err).__name__}: {err}", self.api_key)) from None


def make_client(detail: str = DETAIL, *, opener=None, key: str | None = None, cache_dir=None, max_usd: float | None = None):
    L.check_openai_model(MODEL)
    if key is None:
        key = NJ.load_key()
    _KEY_SEEN[0] = key
    be = NamerBackend(MODEL, EFFORT, api_key=key, opener=opener, detail=detail)
    return L.LLMClient(be, cache_dir=cache_dir or p_cache(), max_usd=CAP_USD if max_usd is None else max_usd), be


# ------------------------------------------------------------------------------------------------------------------ ledger, estimates, spend
def spend_now(cache_dir=None) -> float:
    return L.ledger_total(Path(cache_dir or p_cache()) / "ledger.jsonl")


def ledger_rows(cache_dir=None) -> list[dict]:
    p = Path(cache_dir or p_cache()) / "ledger.jsonl"
    rows = []
    for ln in (p.read_text().splitlines() if p.exists() else []):
        if ln.strip():
            try:
                rows.append(json.loads(ln))
            except ValueError:
                pass
    return rows


def run_cap() -> float:
    return CAP_USD - RESERVE_USD


def cost_model(arm: str, cache_dir=None) -> dict:
    """Mean tokens per REAL call of an arm in the ledger (tag nm2:<arm>:...) and its cost; the stated default (1500 in, 200 out) before any measurement."""
    rows = [r for r in ledger_rows(cache_dir) if (r.get("tag") or "").startswith(f"nm2:{arm}:")]
    n = len(rows)
    if n:
        m = dict(measured=True, n=n, input=sum(r.get("input_tokens", 0) for r in rows) / n, cache_read=sum(r.get("cache_read_input_tokens", 0) for r in rows) / n,
                 output=sum(r.get("output_tokens", 0) for r in rows) / n)
    else:
        m = dict(measured=False, n=0, input=float(DEFAULT_TOKENS["input"]), cache_read=0.0, output=float(DEFAULT_TOKENS["output"]))
    m["usd_call"] = L.cost_usd(MODEL, dict(input_tokens=m["input"], output_tokens=m["output"], cache_read_input_tokens=m["cache_read"], cache_creation_input_tokens=0))
    return m


def batch_estimate(arm: str, n_calls: int, cache_dir=None) -> float:
    """USD estimate of a batch of n_calls real calls of `arm`: tokens per call measured so far, times the safety factor."""
    return n_calls * cost_model(arm, cache_dir)["usd_call"] * SAFETY


def project_before() -> float | None:
    try:
        return float(json.loads(Path(PROJECT_SPEND).read_text())["project_total_usd"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def write_spend(cache_dir=None, spend_path=None) -> dict:
    """spend.json next to the cache (the fields of name_judge.write_spend): this track's ledger, by run = arm tag (N2, N3, N4, probe), and the project total = the record before this track + this track."""
    cache_dir = Path(cache_dir or p_cache())
    summ = L.ledger_summary(cache_dir / "ledger.jsonl")
    before = project_before()
    by_run: dict[str, dict] = {}
    for r in ledger_rows(cache_dir):
        m = re.match(r"nm2:([^:]+):", r.get("tag") or "")
        d = by_run.setdefault(m.group(1) if m else ((r.get("tag") or "?").split(":")[0]), dict(calls=0, input_tokens=0, output_tokens=0, usd=0.0))
        d["calls"] += 1
        d["input_tokens"] += r.get("input_tokens", 0) + r.get("cache_read_input_tokens", 0)
        d["output_tokens"] += r.get("output_tokens", 0)
        d["usd"] = round(d["usd"] + r.get("usd", 0.0), 6)
    rec = dict(track=TRACK, total_usd=round(summ["usd"], 6), cap_usd=CAP_USD, reserve_usd=RESERVE_USD, calls=summ["calls"], updated=L.now_iso(), by_model=summ["by_model"], by_run=by_run,
               project_before_usd=before, project_total_usd=(None if before is None else round(before + summ["usd"], 6)), project_cap_usd=PROJECT_CAP_USD)
    p = Path(spend_path or (cache_dir.parent / "spend.json"))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, indent=1))
    return rec


# ------------------------------------------------------------------------------------------------------------------ instances, plan, outputs
def load_instances(sname: str) -> dict[tuple[str, str], dict]:
    """{(scene, inst): row} of data/<set>/instances.jsonl ({} when the table is not there)."""
    p = p_instances(sname)
    rows = K.read_jsonl(p) if p.exists() else []
    return {(r["scene"], str(r["inst"])): r for r in rows}


def load_plan(sets) -> list[dict]:
    p = p_plan()
    if not p.exists():
        raise SystemExit(f"{p} not found: write it first with python3 -I pipeline/eval/namer2_data.py plan")
    return [r for r in K.read_jsonl(p) if r["set"] in sets]


def load_out(arm: str, sname: str) -> dict[tuple[str, str], dict]:
    """{(scene, inst): LAST record} of out/<arm>/<set>.jsonl; a torn line is ignored."""
    p = p_out(arm, sname)
    out: dict = {}
    for ln in (p.read_text(encoding="utf-8").splitlines() if p.exists() else []):
        try:
            r = json.loads(ln)
            out[(r["scene"], str(r["inst"]))] = r
        except (ValueError, KeyError, TypeError):
            continue
    return out


def append_jsonl(p: Path, rec: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
        f.flush()


def repair_tail(p: Path) -> bool:
    """Drop a torn last line (a run killed in the middle of a write); True if something was cut."""
    if not p.exists():
        return False
    b = p.read_bytes()
    if not b or b.endswith(b"\n"):
        return False
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_bytes(b[:b.rfind(b"\n") + 1])
    tmp.replace(p)
    return True


class RunLocked(RuntimeError):
    pass


@contextlib.contextmanager
def run_lock(arm: str):
    """One runner per arm: a second `run` of the same arm refuses (it would send duplicate calls and interleave appends).  Released by the OS if the process dies."""
    p = Path(NM2) / "out" / arm / ".run.lock"
    p.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(p, os.O_CREAT | os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        raise RunLocked(f"another run of arm {arm} holds {p}") from None
    try:
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


# ------------------------------------------------------------------------------------------------------------------ one call
def clean_cands(cands) -> list[str]:
    """The candidates as shown: exact duplicates and a literal none entry removed (a strict-schema enum must hold unique values; namer2_core appends the none entry itself)."""
    out, seen = [], set()
    for c in cands or []:
        if c and c != K.NONE and c not in seen:
            out.append(c)
            seen.add(c)
    return out


def safe_enum(schema: dict) -> dict:
    """The API's strict-schema validator rejects a double quote inside an enum string (HTTP 400, found on 5 sealed calls: candidates such as `chicken "wings"`, docs/NAMER2.md amendment A2): the
    enum sent has the quote replaced by an apostrophe; the answer is mapped back to the original candidate by namer2_core.parse_choice (cropname_arms._n drops punctuation).  Any other schema is returned as is."""
    try:
        enum = schema["properties"]["name"]["enum"]
    except (KeyError, TypeError):
        return schema
    if not any('"' in x for x in enum):
        return schema
    out = json.loads(json.dumps(schema))
    out["properties"]["name"]["enum"] = [x.replace('"', "'") for x in enum]
    return out


def arm_task(arm: str, row: dict, free_names: list[str] | None = None) -> tuple[str, list[str] | None]:
    """(kind, candidates) of an arm on an instance: N2 chooser over list10, N3 free, N4 chooser over the union list of list10 and N3's names."""
    if arm not in ARMS:
        raise ValueError(f"not a paid arm: {arm!r}")
    kind, src, _ = K.ARMS[arm]
    if kind == "free":
        return "free", None
    return "choose", clean_cands(row["list10"] if src == "list10" else K.union_list(row["list10"], free_names))


def build_call(row: dict, arm: str, free_names: list[str] | None = None, crops_root=None) -> dict:
    """Everything one request is made of: the user message (the crops first, then the prompt text of namer2_core.instance_task, nothing else), the schema, the candidates.
    Only `crops`, `list10` and the free names of the row are read; no other field of the instance row (scene, set, a5_name, ...) can reach the request."""
    kind, cands = arm_task(arm, row, free_names)
    root = Path(crops_root) if crops_root else p_crops(row["set"])
    files = [root / c for c in row["crops"][:K.MAX_CROPS]]
    if not files:
        raise ValueError("instance without crops")
    text, schema = K.instance_task(row, kind, cands)
    schema = safe_enum(schema)
    messages = [{"role": "user", "content": [image_block(prepare_crop(f)) for f in files] + [{"type": "text", "text": text}]}]
    return dict(kind=kind, cands=cands, messages=messages, schema=schema)


def make_record(row: dict, arm: str, kind: str, cands, resp: dict) -> dict:
    text = L._text_of(resp["content"])
    u = resp["usage"]
    pt, ct, usd = u["input_tokens"] + u.get("cache_read_input_tokens", 0), u["output_tokens"], resp.get("cost_usd", 0.0)
    if kind == "choose":
        status, choice = K.parse_choice(text, cands)
        return K.out_record(row, arm, status, choice=choice, lst=cands, pt=pt, ct=ct, usd=usd)
    names = K.parse_free(text)
    return K.out_record(row, arm, "ok" if names else "bad", names=names, pt=pt, ct=ct, usd=usd)


def process_item(client, arm: str, it: dict, tag_label: str | None = None, rec_arm: str | None = None) -> dict:
    """One instance, one call: {"rec": out_record, "cached": bool, "err": scrubbed text or None}.  An API or data failure is an 'error' record, never an exception; only the
    client's hard cap (BudgetExceeded) propagates (the run stops, nothing is recorded for the instance)."""
    row = it["row"]
    rec_arm = rec_arm or arm
    cands = None
    try:
        call = build_call(row, arm, it.get("free_names"))
        cands = call["cands"]
        tag = f"nm2:{tag_label or arm}:{row['set']}:{row['scene']}:{row['inst']}"
        resp = client.chat("", [], call["messages"], call["schema"], MAX_OUTPUT_TOKENS, tag=tag)
        return {"rec": make_record(row, rec_arm, call["kind"], cands, resp), "cached": bool(resp.get("cached")), "err": None}
    except L.BudgetExceeded:
        raise
    except Exception as e:                                           # noqa: BLE001
        msg = NJ.scrub(str(e) if isinstance(e, ApiError) else f"{type(e).__name__}: {e}", client.backend.api_key)[:300]
        return {"rec": K.out_record(row, rec_arm, "error", lst=cands), "cached": False, "err": msg}


# ------------------------------------------------------------------------------------------------------------------ batches
def group_plates(items: list[dict]) -> list[list[dict]]:
    """Consecutive items of one plate (set, scene) together, in order."""
    plates, last = [], None
    for it in items:
        k = (it["row"]["set"], it["row"]["scene"])
        if k != last:
            plates.append([])
            last = k
        plates[-1].append(it)
    return plates


def run_batch(arm: str, items: list[dict], client, sink, *, tag_label=None, rec_arm=None) -> dict:
    """Send one batch over WORKERS threads; an answer goes to `sink` as it arrives, error records are held until the batch is complete (if EVERY call of a batch of BREAKER_MIN or more
    failed, nothing of it is recorded and the run stops: a bad key or a dead connection must not fill the output with errors).
    Returns dict(outs = the process_item results that were recorded, errs = Counter of scrubbed error texts, stopped = reason or None, api_failure = bool)."""
    stop = threading.Event()
    key = client.backend.api_key

    def work(it):
        if stop.is_set():
            return None
        try:
            return process_item(client, arm, it, tag_label, rec_arm)
        except L.BudgetExceeded as e:
            stop.set()
            return {"budget": NJ.scrub(str(e), key)}

    outs, held, stopped = [], [], None
    ex = ThreadPoolExecutor(max_workers=max(1, WORKERS))
    try:
        for fu in as_completed([ex.submit(work, it) for it in items]):
            out = fu.result()
            if out is None:
                continue
            if "budget" in out:
                stopped = f"hard cap of the client: {out['budget']}"
            elif out["rec"]["status"] == "error":
                held.append(out)
            else:
                outs.append(out)
                sink(out["rec"])
    except BaseException:
        stop.set()
        ex.shutdown(wait=True, cancel_futures=True)
        raise
    ex.shutdown(wait=True)
    errs = Counter(o["err"][:160] for o in held)
    ran = len(outs) + len(held)
    if ran >= BREAKER_MIN and not outs:
        return dict(outs=[], errs=errs, api_failure=True, stopped=f"api failure: all {ran} calls of a batch failed (nothing recorded for them); first error: {next(iter(errs))}")
    for o in held:
        sink(o["rec"])
    return dict(outs=outs + held, errs=errs, api_failure=False, stopped=stopped)


def execute(arm: str, items: list[dict], client, sink, *, cap_usd: float, cache_dir=None, log=print, tag_label=None, rec_arm=None) -> dict:
    """Send `items` (plan order) in batches of whole plates, at most BATCH calls each (a plate larger than that is one batch), with the budget check before every batch: the estimate of the
    batch (tokens per call measured so far in this arm, times SAFETY) must keep the ledger total at or below `cap_usd`, else whole plates are dropped from the end of the batch, and when
    not even the first plate fits the run stops.  Returns the stats of the run."""
    stats = dict(arm=arm, planned=len(items), n=0, sent=0, cached=0, batches=0, status=Counter(), errors=Counter(), stopped=None, api_failure=False, usd=0.0)
    start = spend_now(cache_dir)
    plates = group_plates(items)
    i = 0
    while i < len(plates) and not stats["stopped"]:
        j, n = i, 0
        while j < len(plates) and (j == i or n + len(plates[j]) <= BATCH):
            n += len(plates[j])
            j += 1
        while j > i:                                                 # trim whole plates from the end until the batch fits under the cap
            n = sum(len(p) for p in plates[i:j])
            if spend_now(cache_dir) + batch_estimate(arm, n, cache_dir) <= cap_usd:
                break
            j -= 1
        if j == i:
            first, n1 = plates[i][0]["row"], len(plates[i])
            stats["stopped"] = (f"budget: ledger {spend_now(cache_dir):.4f} + estimated {batch_estimate(arm, n1, cache_dir):.4f} USD for the next plate "
                                f"({first['set']}/{first['scene']}, {n1} calls) would pass the cap of {cap_usd:.2f} USD; nothing more sent")
            break
        batch_items = [it for p in plates[i:j] for it in p]
        res = run_batch(arm, batch_items, client, sink, tag_label=tag_label, rec_arm=rec_arm)
        st = Counter(o["rec"]["status"] for o in res["outs"])
        stats["batches"] += 1
        stats["n"] += len(res["outs"])
        stats["cached"] += sum(1 for o in res["outs"] if o["cached"])
        stats["sent"] += sum(1 for o in res["outs"] if not o["cached"] and o["rec"]["status"] != "error")
        stats["status"].update(st)
        stats["errors"].update(res["errs"])
        stats["api_failure"] = stats["api_failure"] or res["api_failure"]
        stats["stopped"] = res["stopped"] or stats["stopped"]
        log(f"[{arm}] batch {stats['batches']}: {j - i} plate(s), {len(batch_items)} calls; ok {st['ok']} none {st['none']} bad {st['bad']} error {st['error']}; "
            f"ledger {spend_now(cache_dir):.4f} of cap {cap_usd:.2f} USD")
        if res["errs"]:
            log("    errors: " + "; ".join(f"{c}x {m[:160]}" for m, c in res["errs"].most_common(3)))
        i = j
    stats["usd"] = spend_now(cache_dir) - start
    return stats


# ------------------------------------------------------------------------------------------------------------------ the plan -> items
def build_items(arm: str, plan: list[dict], *, retry_errors: bool = False, max_plates: int | None = None) -> tuple[list[dict], Counter]:
    """The instances still to do, in plan order.  counts: done (has a record), no_instance (not in the instance table), no_n3 (N4 only: no N3 names yet; split in n3_missing / n3_<status>),
    no_candidates, beyond (after --max-plates)."""
    sets = sorted({r["set"] for r in plan})
    tables = {s: load_instances(s) for s in sets}
    done = {s: load_out(arm, s) for s in sets}
    n3 = {s: load_out("N3", s) for s in sets} if arm == "N4" else {}
    items, counts, seen, rank = [], Counter(), set(), {}
    for pr in plan:
        s, sc, inst = pr["set"], pr["scene"], str(pr["inst"])
        if (s, sc, inst) in seen:
            continue
        seen.add((s, sc, inst))
        rank.setdefault((s, sc), len(rank))
        if max_plates is not None and rank[(s, sc)] >= max_plates:
            counts["beyond"] += 1
            continue
        row = tables[s].get((sc, inst))
        if row is None:
            counts["no_instance"] += 1
            continue
        d = done[s].get((sc, inst))
        if d and not (retry_errors and d["status"] == "error"):
            counts["done"] += 1
            continue
        free = None
        if arm == "N4":
            r3 = n3[s].get((sc, inst))
            if not r3 or r3["status"] != "ok" or not r3.get("names"):
                counts["no_n3"] += 1
                counts["n3_missing" if not r3 else f"n3_{r3['status']}"] += 1
                continue
            free = r3["names"]
        kind, cands = arm_task(arm, row, free)
        if kind == "choose" and not cands:
            counts["no_candidates"] += 1
            continue
        items.append(dict(row=row, free_names=free))
    return items, counts


# ------------------------------------------------------------------------------------------------------------------ commands
def fmt_counts(c: Counter) -> str:
    return ", ".join(f"{k} {v}" for k, v in sorted(c.items())) or "-"


def cmd_run(a, opener=None, key=None, log=print) -> int:
    cap = run_cap() if a.max_usd is None else a.max_usd
    if not 0 < cap <= CAP_USD:
        raise SystemExit(f"--max-usd must be in (0, {CAP_USD}]: the track cap is {CAP_USD} USD (default ceiling {run_cap()}, the rest is the reserve of stage 2)")
    plan = load_plan(a.sets)
    with run_lock(a.arm):
        for s in a.sets:
            if repair_tail(p_out(a.arm, s)):
                log(f"[{a.arm}] {s}: dropped a torn last line of {p_out(a.arm, s).name}")
        items, counts = build_items(a.arm, plan, retry_errors=a.retry_errors, max_plates=a.max_plates)
        n3 = f"; skipped without N3 names {counts['no_n3']} ({fmt_counts(Counter({k: v for k, v in counts.items() if k.startswith('n3_')}))})" if a.arm == "N4" else ""
        log(f"[{a.arm}] plan {len(plan)} rows in {a.sets}: to do {len(items)}; already {counts['done']}, no instance row {counts['no_instance']}, no candidates {counts['no_candidates']}, "
            f"beyond --max-plates {counts['beyond']}{n3}")
        if not items:
            write_spend()
            return 0
        client, _ = make_client(opener=opener, key=key)
        cm = cost_model(a.arm)
        log(f"[{a.arm}] ledger {spend_now():.4f} USD, ceiling {cap:.2f} (track cap {CAP_USD:.2f}); per call {cm['usd_call']:.5f} USD "
            f"({'measured over %d calls' % cm['n'] if cm['measured'] else 'default tokens'}), safety x{SAFETY}; projected for the {len(items)} to do: {len(items) * cm['usd_call']:.4f} USD")
        try:
            stats = execute(a.arm, items, client, lambda rec: append_jsonl(p_out(a.arm, rec["set"]), rec), cap_usd=cap, log=log)
        finally:
            spend = write_spend()                                    # also after an interrupt: the ledger is the authority, spend.json follows it
    st = stats["status"]
    log(f"[{a.arm}] done: {stats['n']} answers ({stats['sent']} sent, {stats['cached']} from the cache; ok {st['ok']}, none {st['none']}, bad {st['bad']}, error {st['error']}); "
        f"{stats['usd']:.4f} USD this run; ledger {spend['total_usd']:.4f} of {CAP_USD:.2f}; project {spend['project_total_usd']} of {PROJECT_CAP_USD:.0f}")
    if stats["stopped"]:
        log(f"[{a.arm}] STOPPED: {stats['stopped']}")
    return 4 if stats["api_failure"] else 0


def cmd_estimate(a, log=print) -> int:
    plan = load_plan(a.sets)
    items, counts = build_items(a.arm, plan)
    cm = cost_model(a.arm)
    remaining = len(items) + counts["no_n3"]
    tok = f"mean {cm['input'] + cm['cache_read']:.0f} in / {cm['output']:.0f} out tokens per call, measured over {cm['n']} real calls in the ledger" if cm["measured"] \
        else f"no measurement of {a.arm} in the ledger: stated default {DEFAULT_TOKENS['input']} in / {DEFAULT_TOKENS['output']} out tokens per call"
    log(f"estimate {a.arm} ({MODEL}, sets {a.sets}): {tok}; {cm['usd_call']:.5f} USD per call")
    log(f"  remaining plan instances {remaining} (runnable now {len(items)}: {fmt_counts(Counter(it['row']['set'] for it in items))}; done {counts['done']}, no instance row "
        f"{counts['no_instance']}" + (f", waiting for N3 names {counts['no_n3']}" if a.arm == "N4" else "") + ")")
    proj = remaining * cm["usd_call"]
    log(f"  projected {proj:.4f} USD ({proj * SAFETY:.4f} with the safety factor {SAFETY}); runnable now {len(items) * cm['usd_call']:.4f} USD")
    c2 = cost_model("N2")
    if not cm["measured"] and a.arm != "N2" and c2["measured"]:
        log(f"  (N2's measured tokens, mean {c2['input'] + c2['cache_read']:.0f} in / {c2['output']:.0f} out, would give {remaining * c2['usd_call']:.4f} USD)")
    spent = spend_now()
    head = run_cap() - spent
    log(f"  ledger {spent:.4f} USD of the run cap {run_cap():.2f} (track cap {CAP_USD:.2f}, reserve {RESERVE_USD:.2f}): headroom {head:.4f} USD = about "
        f"{max(0, int(head / (cm['usd_call'] * SAFETY)))} calls of this arm at the safety-factor estimate")
    return 0


def cmd_spend(a, log=print) -> int:
    rec = write_spend()
    log(f"{TRACK}: ledger {rec['total_usd']:.4f} USD of the track cap {rec['cap_usd']:.2f} (run cap {run_cap():.2f}), {rec['calls']} real calls; "
        f"project {rec['project_total_usd']} of {rec['project_cap_usd']:.0f} (before this track {rec['project_before_usd']})")
    for name, d in sorted(rec["by_run"].items()):
        log(f"  {name:8s} {d['calls']:5d} calls  {d['input_tokens']:9d} in  {d['output_tokens']:8d} out  {d['usd']:.4f} USD")
    log(f"written {Path(p_cache()).parent / 'spend.json'}")
    return 0


def cmd_status(a, log=print) -> int:
    rows = K.read_jsonl(p_plan()) if p_plan().exists() else []
    log(f"plan file: {'present' if rows else 'MISSING or empty (python3 -I pipeline/eval/namer2_data.py plan)'}; ledger {spend_now():.4f} USD of run cap {run_cap():.2f}")
    log(f"{'arm':4s} {'set':7s} {'plan':>5s} {'records':>7s} {'ok':>5s} {'none':>5s} {'bad':>5s} {'error':>5s} {'todo':>5s}")
    for arm in ARMS:
        for s in a.sets:
            out = load_out(arm, s)
            c = Counter(r["status"] for r in out.values())
            keys = {(r["scene"], str(r["inst"])) for r in rows if r["set"] == s}
            todo = keys - set(out)
            extra = ""
            if arm == "N4":
                n3 = load_out("N3", s)
                extra = f"  ({sum(1 for k in todo if not (n3.get(k) and n3[k]['status'] == 'ok' and n3[k].get('names')))} of the todo without N3 names)"
            log(f"{arm:4s} {s:7s} {len(keys):5d} {len(out):7d} {c['ok']:5d} {c['none']:5d} {c['bad']:5d} {c['error']:5d} {len(todo):5d}{extra}")
    return 0


# ------------------------------------------------------------------------------------------------------------------ pilot
def pilot_instances(tables: dict | None = None) -> tuple[int, list[tuple[str, str]]]:
    """The pilot draw (docs/NAMER2.md 0.9): PILOT_N scored rows of val drawn with random.Random(SEED_PILOT).sample from the rows sorted by (scene, gid) -> their distinct instances
    (scene, a5_inst) in draw order.  Returns (rows drawn, instance keys).  Only the instance keys leave this function (no true name, no family)."""
    rows = sorted(D.fit_rows(tables)["val"], key=lambda r: (r["scene"], r["gid"]))
    pick = random.Random(K.SEED_PILOT).sample(rows, min(PILOT_N, len(rows)))
    return len(pick), list(dict.fromkeys((r["scene"], str(r["a5_inst"])) for r in pick))


def summarize(recs: list[dict]) -> dict:
    n = len(recs)
    ans = [r for r in recs if r["status"] != "error"]
    usd = sum(r["usd"] or 0.0 for r in ans)
    return dict(n=n, status=dict(Counter(r["status"] for r in recs)), parse_rate=(len(ans) - sum(r["status"] == "bad" for r in ans)) / n if n else None,
                mean_pt=sum(r["pt"] for r in ans) / len(ans) if ans else None, mean_ct=sum(r["ct"] for r in ans) / len(ans) if ans else None, usd=usd, usd_per_item=usd / n if n else None)


def cmd_pilot(a, opener=None, key=None, log=print, tables: dict | None = None) -> int:
    n_rows, keys = pilot_instances(tables)
    table = load_instances("val")
    items = [dict(row=table[k], free_names=None) for k in keys if k in table]
    log(f"pilot: {n_rows} scored val rows drawn (seed {K.SEED_PILOT}) -> {len(keys)} distinct instances, {len(items)} in the instance table")
    if not items:
        log("pilot: nothing to send (instance table of val missing or empty)")
        return 2
    client, _ = make_client(opener=opener, key=key)
    try:
        return pilot_body(a, client, items, n_rows, keys, opener=opener, key=key, log=log)
    finally:
        write_spend()


def pilot_body(a, client, items, n_rows, keys, *, opener, key, log) -> int:
    out_dir = p_pilot()
    recs: dict[str, list[dict]] = {}
    stops, failed = [], False
    for arm, what in (("N2", "chooser over list10 + none"), ("N3", "free naming, three names")):
        got: list[dict] = []
        st = execute(arm, items, client, got.append, cap_usd=run_cap(), log=log)
        recs[arm] = got
        failed = failed or st["api_failure"]
        if st["stopped"]:
            stops.append(f"{arm}: {st['stopped']}")
            log(f"[{arm}] STOPPED: {st['stopped']}")
        K.write_jsonl(out_dir / f"{arm}.jsonl", sorted(got, key=lambda r: (r["scene"], r["inst"])))
        s = summarize(got)
        log(f"{arm} ({what}): {s['n']} answers ({st['sent']} sent, {st['cached']} from the cache); status {s['status']}; parse rate {s['parse_rate'] or 0:.3f}; "
            f"mean tokens {s['mean_pt'] or 0:.0f} in / {s['mean_ct'] or 0:.0f} out per call; {s['usd']:.4f} USD ({s['usd_per_item'] or 0:.5f} per item)")
    log(f"per instance, N2 + N3 together: {sum(summarize(recs[x])['usd_per_item'] or 0.0 for x in recs):.5f} USD (N4 costs about what N2 costs)")
    for arm in recs:
        for r in recs[arm][:4]:
            log(f"  sample {arm} {r['scene']}/{r['inst']}: status {r['status']} -> {r['choice'] if arm == 'N2' else r['names']}")
    report = dict(rows_drawn=n_rows, instances=[list(k) for k in keys], in_table=len(items), summary={x: summarize(recs[x]) for x in recs}, stopped=stops, probe=None)
    if a.probe_high:
        report["probe"] = probe_high(items[:PROBE_N], recs, opener=opener, key=client.backend.api_key, log=log)       # the key is read once per process
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "pilot_report.json").write_text(json.dumps(report, indent=1))
    log_projection(log)
    log(f"pilot done: ledger {write_spend()['total_usd']:.4f} USD of {CAP_USD:.2f}; report {out_dir / 'pilot_report.json'}")
    return 4 if failed else 0


def probe_high(items: list[dict], low: dict[str, list[dict]], *, opener=None, key=None, log=print) -> dict:
    """Re-send `items` at detail 'high' for token counts only (own backend name, so own cache entries; ledger tag 'probe'); the answers go to pilot/probe_high.jsonl and are never used."""
    client, _ = make_client("high", opener=opener, key=key)
    res, allrecs = {}, []
    for arm in ("N2", "N3"):
        got: list[dict] = []
        execute(arm, items, client, got.append, cap_usd=run_cap(), log=log, tag_label="probe", rec_arm=f"{arm}-high")
        allrecs += got
        lo = {(r["scene"], r["inst"]): r for r in low[arm] if r["status"] != "error"}
        pairs = [(lo[(r["scene"], r["inst"])]["pt"], r["pt"]) for r in got if r["status"] != "error" and (r["scene"], r["inst"]) in lo]
        tl, th = sum(p for p, _ in pairs), sum(q for _, q in pairs)
        res[arm] = dict(n=len(pairs), pt_low=tl, pt_high=th, ratio=th / tl if tl else None)
        log(f"probe {arm}: {len(pairs)} instances, prompt tokens low {tl} high {th}, ratio {res[arm]['ratio']}")
    K.write_jsonl(p_pilot() / "probe_high.jsonl", sorted(allrecs, key=lambda r: (r["arm"], r["scene"], r["inst"])))
    tl, th = sum(v["pt_low"] for v in res.values()), sum(v["pt_high"] for v in res.values())
    res["ratio_all"] = th / tl if tl else None
    log(f"probe detail high / low over {sum(v['n'] for k, v in res.items() if k != 'ratio_all')} paired calls (prompt tokens): ratio {res['ratio_all']}")
    return res


def log_projection(log) -> None:
    """Sizing line for the planner: the remaining plan (all sets) for N2 + N3 + N4 at the measured tokens per call, N4 at N2's when it has no measurement of its own."""
    if not p_plan().exists():
        log("projection: no plan_api.jsonl yet (python3 -I pipeline/eval/namer2_data.py plan), nothing projected")
        return
    plan = load_plan(list(K.SETS))
    tot, parts = 0.0, []
    for arm in ARMS:
        items, counts = build_items(arm, plan)
        n = len(items) + counts["no_n3"]
        cm = cost_model("N2" if arm == "N4" and not cost_model("N4")["measured"] else arm)
        parts.append(f"{arm} {n} x {cm['usd_call']:.5f} = {n * cm['usd_call']:.3f}")
        tot += n * cm["usd_call"]
    log(f"projection, remaining plan instances at measured tokens per call (N4 at N2's until it has its own): {'; '.join(parts)}; total {tot:.3f} USD "
        f"({tot * SAFETY:.3f} with x{SAFETY}); headroom to the run cap {run_cap() - spend_now():.3f} USD")


# ------------------------------------------------------------------------------------------------------------------ CLI
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="namer2_api.py", description="Paid arms N2, N3, N4 of track MAIN/namer2 (docs/NAMER2.md 0.4, 0.9)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pilot", help="N2 and N3 on 40 drawn val rows' instances: tokens, USD, parse rate")
    p.add_argument("--probe-high", action="store_true", help="re-send three pilot instances at detail high for token counts only")
    p = sub.add_parser("run", help="one arm over the plan in order, whole plates, resumable, stops before the cap")
    p.add_argument("--arm", choices=ARMS, required=True)
    p.add_argument("--sets", nargs="+", choices=K.SETS, default=list(K.SETS))
    p.add_argument("--max-usd", type=float, default=None, help=f"ledger ceiling of this run (default {CAP_USD - RESERVE_USD}, at most {CAP_USD})")
    p.add_argument("--max-plates", type=int, default=None, help="only the first N plates of the plan (advance all arms to the same plate)")
    p.add_argument("--retry-errors", action="store_true", help="re-send the instances whose latest record is an error")
    p = sub.add_parser("estimate", help="projected USD of the remaining plan instances of an arm")
    p.add_argument("--arm", choices=ARMS, required=True)
    p.add_argument("--sets", nargs="+", choices=K.SETS, default=list(K.SETS))
    sub.add_parser("spend", help="write spend.json and print the ledger summary")
    p = sub.add_parser("status", help="records per arm and set")
    p.add_argument("--sets", nargs="+", choices=K.SETS, default=list(K.SETS))
    return ap


def main(argv=None, *, opener=None, key=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        if a.cmd == "pilot":
            return cmd_pilot(a, opener=opener, key=key)
        if a.cmd == "run":
            return cmd_run(a, opener=opener, key=key)
        return {"estimate": cmd_estimate, "spend": cmd_spend, "status": cmd_status}[a.cmd](a)
    except RunLocked as e:
        print(f"refused: {e}")
        return 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:                                           # noqa: BLE001  (an unexpected error prints scrubbed text and its location, never a traceback with values)
        fr = traceback.extract_tb(e.__traceback__)[-1]
        print(NJ.scrub(f"{type(e).__name__}: {e}", _KEY_SEEN[0]) + f"  [at {Path(fr.filename).name}:{fr.lineno} in {fr.name}]", file=sys.stderr)
        sys.exit(1)
