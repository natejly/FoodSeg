#!/usr/bin/env python3
"""kcalpath_llm: backend-agnostic LLM client with a disk cache, a cost ledger and a local tool executor (P6 composite construction).

Nothing here is run by the tests against a real API: the Anthropic backend is MOCK-TESTED ONLY (a fake SDK client); no request has been sent.

Pieces
  load_key()            ANTHROPIC_API_KEY / CLAUDE_KEY from env, then parsed (never sourced) /home/nate/Thesis/.env, /home/nate/boathouse/.env.
                        The key lives in process memory only; it is never printed, logged, cached or put in a saved request.
  LLMClient             chat(system, tools, messages, schema, ...) -> normalised response; every request/response is cached on disk
                        (key = sha256 of canonical JSON of backend, model, effort, system, tools, messages incl. tool results, schema, max_tokens),
                        costs go to <cache>/ledger.jsonl, --max-usd hard cap raises BEFORE a call, offline=True turns a cache miss into an error.
  AnthropicBackend      official `anthropic` SDK (lazy import). Facts followed (claude-api skill): opus-5-5 default, thinking omitted (cannot be disabled),
                        effort via output_config (default medium), NO temperature/top_p/top_k (400), tool_choice auto only, no prefill, cache_control
                        ephemeral on the last system block, streaming + get_final_message(), refusal / max_tokens / pause_turn handled, typed errors.
  OpenAICompatBackend   urllib to OPENAI_BASE_URL/chat/completions (OPENAI_API_KEY from env), same interface, unused option.
  run_agent             manual agentic loop with a max-turns cap; the harness executes tool calls locally (model has no shell / filesystem).
  ToolBox               local tools over the SANITISED tables only (food_ref.py functions, imported, never shelled out).
  CLI                   check-key | spend

Normalised message format = Anthropic content blocks (dicts): text, image, tool_use, tool_result, thinking. The OpenAI backend converts to/from it.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_CACHE = Path("/tmp/kcalpath/llm_cache")
DEFAULT_MODEL = "claude-opus-5-5"
DEFAULT_EFFORT = "medium"
DEFAULT_MAX_USD = 75.0
ENV_FILES = ("/home/nate/Thesis/.env", "/home/nate/boathouse/.env")
KEY_NAMES = ("ANTHROPIC_API_KEY", "CLAUDE_KEY")
SAMPLING_NOTE = "temperature: not supported, default sampling"

# USD per 1M tokens: in, out, cache_read, cache_write (= 1.25 x input, 5-minute ephemeral cache). Haiku prices are for prompts up to 100K tokens.
PRICES = {
    "claude-opus-5-5": dict(inp=4.00, out=20.00, cache_read=0.20, cache_write=5.00),
    "claude-haiku-5-5": dict(inp=0.10, out=0.50, cache_read=0.01, cache_write=0.125),
    "claude-sonnet-5-5": dict(inp=2.00, out=10.00, cache_read=0.20, cache_write=2.50),
    # OpenAI standard tier, short context, from https://developers.openai.com/api/docs/pricing (fetched 2026-12-02); reasoning tokens bill as output; no cache-write fee
    "gpt-6.1-terra": dict(inp=1.00, out=5.00, cache_read=0.05, cache_write=1.00),
    "gpt-6.2-sol": dict(inp=2.00, out=10.00, cache_read=0.10, cache_write=2.00),
    "gpt-6-luna": dict(inp=0.10, out=0.50, cache_read=0.01, cache_write=0.10),
    "gpt-5.4-mini": dict(inp=0.75, out=4.50, cache_read=0.075, cache_write=0.75),
    "gpt-5.4-nano": dict(inp=0.20, out=1.25, cache_read=0.02, cache_write=0.20),
}
OPENAI_ENV_FILES = ("/home/nate/Desktop/openai.env",)
OPENAI_BASE = "https://api.openai.com/v1"
SPEND_JSON = Path("/tmp/kcalpath/spend.json")


def find_openai_key(env: dict | None = None, env_files: tuple = OPENAI_ENV_FILES) -> str | None:
    env = os.environ if env is None else env
    if (env.get("OPENAI_API_KEY") or "").strip():
        return env["OPENAI_API_KEY"].strip()
    for f in env_files:
        v = (_parse_env_file(f).get("OPENAI_API_KEY") or "").strip()
        if v:
            return v
    return None


def check_openai_model(model: str) -> None:
    """same restriction as foodscan.gpt_assist: no astra, no -healthcare models."""
    if "astra" in model.lower() or "-healthcare" in model.lower():
        raise SystemExit(f"model {model!r} is not allowed in this study (astra / healthcare models are excluded)")


# ------------------------------------------------------------------------------------------------------------------ key handling


def _parse_env_file(path: str) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        text = Path(path).read_text()
    except OSError:
        return out
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        k, v = line.split("=", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]
        else:
            v = v.split(" #")[0].strip()
        out[k.strip()] = v.strip()
    return out


def find_key(env: dict | None = None, env_files: tuple = ENV_FILES) -> str | None:
    """first non-empty key: env ANTHROPIC_API_KEY, env CLAUDE_KEY, then each env file (both names). None when nothing non-empty."""
    env = os.environ if env is None else env
    for n in KEY_NAMES:
        if (env.get(n) or "").strip():
            return env[n].strip()
    for f in env_files:
        d = _parse_env_file(f)
        for n in KEY_NAMES:
            if (d.get(n) or "").strip():
                return d[n].strip()
    return None


def load_key(env: dict | None = None, env_files: tuple = ENV_FILES) -> str:
    k = find_key(env, env_files)
    if not k:
        raise SystemExit("no Anthropic API key: ANTHROPIC_API_KEY / CLAUDE_KEY is empty or unset in the environment and in "
                         + ", ".join(env_files) + ". Set one (the value is never printed), or use --offline to replay the cache.")
    return k


# ------------------------------------------------------------------------------------------------------------------ helpers


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha(s: str | bytes) -> str:
    return hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


_SECRET_KEYS = {"api_key", "x-api-key", "authorization", "anthropic_api_key", "openai_api_key", "claude_key"}


def redact(obj):
    """drop anything that looks like credentials from a structure destined for disk."""
    if isinstance(obj, dict):
        return {k: ("[REDACTED]" if str(k).lower() in _SECRET_KEYS else (v if k == "encrypted_content" else redact(v))) for k, v in obj.items()}   # opaque reasoning blobs must round-trip byte-exact
    if isinstance(obj, list):
        return [redact(v) for v in obj]
    if isinstance(obj, str):
        return re.sub(r"sk-[A-Za-z0-9_\-]{16,}", "[REDACTED]", obj)
    return obj


def image_block(path: str | Path, media_type: str = "image/jpeg") -> dict:
    """Anthropic image block with base64 data; 'path' is remembered (private key '_path', stripped before sending)."""
    p = Path(path)
    return {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": base64.b64encode(p.read_bytes()).decode()}, "_path": str(p)}


def _strip_private(obj):
    if isinstance(obj, dict):
        return {k: _strip_private(v) for k, v in obj.items() if not k.startswith("_")}
    if isinstance(obj, list):
        return [_strip_private(v) for v in obj]
    return obj


def _hash_images(obj):
    """replace image bytes by their sha256 (+ path) for the cache key and for the saved request."""
    if isinstance(obj, dict):
        if obj.get("type") == "image" and isinstance(obj.get("source"), dict) and "data" in obj["source"]:
            s = dict(obj["source"])
            h = sha(s.pop("data"))
            return {"type": "image", "source": dict(s, data_sha256=h), **({"_path": obj["_path"]} if "_path" in obj else {})}
        return {k: _hash_images(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_hash_images(v) for v in obj]
    return obj


def _blockify(content) -> list[dict]:
    """SDK content blocks (pydantic objects or dicts) -> plain JSON dicts."""
    out = []
    for b in content or []:
        if isinstance(b, dict):
            out.append({k: v for k, v in b.items() if v is not None})
        elif hasattr(b, "model_dump"):
            out.append(b.model_dump(exclude_none=True))
        else:
            out.append({k: v for k, v in vars(b).items() if v is not None})
    return out


def _usage_dict(u) -> dict:
    g = (lambda k: (u.get(k) if isinstance(u, dict) else getattr(u, k, 0)) or 0) if u is not None else (lambda k: 0)
    return dict(input_tokens=int(g("input_tokens")), output_tokens=int(g("output_tokens")),
                cache_read_input_tokens=int(g("cache_read_input_tokens")), cache_creation_input_tokens=int(g("cache_creation_input_tokens")))


def cost_usd(model: str, usage: dict, prices: dict | None = None) -> float:
    """USD of one call. input_tokens excludes cache reads / writes (Anthropic usage semantics). Unknown model -> 0 (e.g. local vLLM)."""
    prices = PRICES if prices is None else prices
    p = next((v for k, v in prices.items() if model == k or model.startswith(k)), None)
    if p is None:
        return 0.0
    return (usage["input_tokens"] * p["inp"] + usage["output_tokens"] * p["out"] + usage["cache_read_input_tokens"] * p["cache_read"]
            + usage["cache_creation_input_tokens"] * p["cache_write"]) / 1e6


def _exc_names(e: BaseException) -> set[str]:
    return {c.__name__ for c in type(e).__mro__}


class CacheMiss(RuntimeError):
    pass


class BudgetExceeded(RuntimeError):
    pass


# ------------------------------------------------------------------------------------------------------------------ backends


class AnthropicBackend:
    name = "anthropic"

    def __init__(self, model: str = DEFAULT_MODEL, effort: str = DEFAULT_EFFORT, client=None, key: str | None = None, max_retries: int = 6,
                 sleep=time.sleep, structured: bool = True):
        self.model, self.effort, self._client, self._key = model, effort, client, key
        self.max_retries, self.sleep, self.structured = max_retries, sleep, structured

    @property
    def client(self):
        if self._client is None:
            import anthropic                                        # lazy: offline replay and tests run without the SDK
            self._client = anthropic.Anthropic(api_key=self._key or load_key(), max_retries=0)   # our own retry loop owns the backoff
        return self._client

    def metadata(self) -> dict:
        return dict(backend=self.name, model=self.model, effort=self.effort, sampling=SAMPLING_NOTE, thinking="omitted (cannot be disabled; effort controls it)",
                    tool_choice="auto")

    def build_request(self, system: str, tools: list[dict], messages: list[dict], schema: dict | None, max_tokens: int) -> dict:
        req = dict(model=self.model, max_tokens=max_tokens,
                   # stable system text first, cache breakpoint on the LAST system block; volatile item content lives only in messages
                   system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                   messages=_strip_private(messages), output_config={"effort": self.effort})
        if tools:
            req["tools"] = tools
        if schema is not None and self.structured:
            req["output_config"]["format"] = {"type": "json_schema", "schema": schema}
        return req

    def complete(self, req: dict) -> dict:
        last = None
        for attempt in range(self.max_retries + 1):
            try:
                with self.client.messages.stream(**req) as stream:
                    msg = stream.get_final_message()
                return dict(content=_blockify(msg.content), stop_reason=msg.stop_reason, usage=_usage_dict(msg.usage), model=getattr(msg, "model", self.model))
            except Exception as e:                                  # noqa: BLE001
                names = _exc_names(e)
                last = e
                if "RateLimitError" in names or "APIConnectionError" in names or "APITimeoutError" in names \
                        or ("APIStatusError" in names and getattr(e, "status_code", 0) >= 500) or "OverloadedError" in names:
                    self.sleep(min(60.0, 2.0 ** attempt))
                    continue
                if "BadRequestError" in names and "format" in req.get("output_config", {}) and re.search(r"output_config|format|schema", str(e), re.I):
                    # the API refused structured output next to tools: drop it once and keep going with text-JSON parsing
                    req = dict(req, output_config={k: v for k, v in req["output_config"].items() if k != "format"})
                    self.structured = False
                    continue
                raise
        raise RuntimeError(f"anthropic call failed after {self.max_retries + 1} attempts: {type(last).__name__}")


class OpenAICompatBackend:
    """chat/completions with the tools format over plain urllib; credentials from OPENAI_BASE_URL / OPENAI_API_KEY (env only)."""
    name = "openai"

    def __init__(self, model: str, base_url: str | None = None, api_key: str | None = None, timeout: float = 600.0, opener=None, structured: bool = True,
                 extra_body: dict | None = None, effort: str = "n/a", openai: bool = False):
        self.model = model
        self.effort = effort
        self.openai = openai                       # api.openai.com: key from env / openai.env, max_completion_tokens, reasoning_effort, cached-token usage
        if openai:
            check_openai_model(model)
        self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL") or (OPENAI_BASE if openai else "")).rstrip("/")
        self.api_key = api_key or (find_openai_key() if openai else None) or os.environ.get("OPENAI_API_KEY", "EMPTY")
        if openai and self.api_key == "EMPTY":
            raise SystemExit("no OpenAI key: OPENAI_API_KEY is unset in the environment and in " + ", ".join(OPENAI_ENV_FILES) + " (the value is never printed)")
        self.timeout, self.opener, self.structured, self.extra_body = timeout, opener, structured, extra_body or {}

    def metadata(self) -> dict:
        return dict(backend=self.name, model=self.model, effort=self.effort, sampling="server default", base_url_set=bool(self.base_url))

    def build_request(self, system, tools, messages, schema, max_tokens) -> dict:
        req = dict(model=self.model, messages=self._to_openai(system, _strip_private(messages)))
        req["max_completion_tokens" if self.openai else "max_tokens"] = max_tokens
        if self.openai and self.effort not in ("n/a", "", None):
            req["reasoning_effort"] = self.effort
        if tools:
            req["tools"] = [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""), "parameters": t["input_schema"]}} for t in tools]
        if schema is not None and self.structured:
            req["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}}
        req.update(self.extra_body)
        return req

    @staticmethod
    def _to_openai(system: str, messages: list[dict]) -> list[dict]:
        out = [{"role": "system", "content": system}]
        for m in messages:
            c = m["content"]
            if isinstance(c, str):
                out.append({"role": m["role"], "content": c})
                continue
            if m["role"] == "assistant":
                text = "".join(b.get("text", "") for b in c if b["type"] == "text")
                calls = [{"id": b["id"], "type": "function", "function": {"name": b["name"], "arguments": json.dumps(b["input"])}} for b in c if b["type"] == "tool_use"]
                msg = {"role": "assistant", "content": text or None}
                if calls:
                    msg["tool_calls"] = calls
                out.append(msg)
            else:
                parts = []
                for b in c:
                    if b["type"] == "tool_result":
                        cont = b["content"] if isinstance(b["content"], str) else "".join(x.get("text", "") for x in b["content"])
                        out.append({"role": "tool", "tool_call_id": b["tool_use_id"], "content": cont})
                    elif b["type"] == "text":
                        parts.append({"type": "text", "text": b["text"]})
                    elif b["type"] == "image":
                        s = b["source"]
                        parts.append({"type": "image_url", "image_url": {"url": f"data:{s['media_type']};base64,{s['data']}"}})
                if parts:
                    out.append({"role": "user", "content": parts})
        return out

    def complete(self, req: dict) -> dict:
        import urllib.request
        if not self.base_url:
            raise SystemExit("OPENAI_BASE_URL is not set")
        r = urllib.request.Request(self.base_url + "/chat/completions", data=json.dumps(req).encode(), method="POST",
                                   headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"})
        import urllib.error
        for attempt in range(6):
            try:
                with (self.opener or urllib.request.urlopen)(r, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode())
                break
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")[:600]
                if e.code in (429, 500, 502, 503, 504) and attempt < 5:
                    time.sleep(2 ** attempt * 2)
                    continue
                raise RuntimeError(f"HTTP {e.code} from the API: {detail}") from None
        ch = body["choices"][0]
        m = ch["message"]
        blocks = []
        if m.get("content"):
            blocks.append({"type": "text", "text": m["content"]})
        for i, tc in enumerate(m.get("tool_calls") or []):
            try:
                inp = json.loads(tc["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                inp = {"_unparsed": tc["function"]["arguments"]}
            blocks.append({"type": "tool_use", "id": tc.get("id") or f"call_{i}", "name": tc["function"]["name"], "input": inp})
        fr = ch.get("finish_reason")
        stop = "tool_use" if blocks and any(b["type"] == "tool_use" for b in blocks) else {"length": "max_tokens"}.get(fr, "end_turn")
        u = body.get("usage") or {}
        cached = int(((u.get("prompt_tokens_details") or {}).get("cached_tokens")) or 0)
        return dict(content=blocks, stop_reason=stop, model=body.get("model", self.model),
                    usage=dict(input_tokens=max(int(u.get("prompt_tokens", 0)) - cached, 0), output_tokens=u.get("completion_tokens", 0),
                               cache_read_input_tokens=cached, cache_creation_input_tokens=0,
                               reasoning_tokens=int(((u.get("completion_tokens_details") or {}).get("reasoning_tokens")) or 0)))


class OpenAIResponsesBackend:
    """OpenAI /v1/responses (needed for reasoning_effort together with function tools on gpt-6.x). Stateless: the model's raw output items (reasoning with
    encrypted_content, function_call, message) are kept in an `openai_output` block and replayed verbatim as input on the next turn. Key from env /
    /home/nate/Desktop/openai.env, in memory only. No temperature is sent (reasoning models fix it); effort is the variance control and is recorded."""
    name = "openai-responses"

    def __init__(self, model: str, effort: str = "medium", api_key: str | None = None, base_url: str | None = None, timeout: float = 900.0, opener=None,
                 structured: bool = True):
        check_openai_model(model)
        self.model, self.effort, self.timeout, self.opener, self.structured = model, effort, timeout, opener, structured
        self.base_url = (base_url or OPENAI_BASE).rstrip("/")
        self.api_key = api_key or find_openai_key()
        if not self.api_key:
            raise SystemExit("no OpenAI key: OPENAI_API_KEY is unset in the environment and in " + ", ".join(OPENAI_ENV_FILES) + " (the value is never printed)")

    def metadata(self) -> dict:
        return dict(backend=self.name, model=self.model, effort=self.effort, sampling="temperature not sent (reasoning model default)", store=False)

    def build_request(self, system, tools, messages, schema, max_tokens) -> dict:
        items: list[dict] = []
        for m in _strip_private(messages):
            c = m["content"]
            if isinstance(c, str):
                c = [{"type": "text", "text": c}]
            if m["role"] == "assistant":
                raw = [b for b in c if b["type"] == "openai_output"]
                if raw:
                    for b in raw:
                        items.extend(b["items"])
                    continue
                text = "".join(b.get("text", "") for b in c if b["type"] == "text")
                if text:
                    items.append({"role": "assistant", "content": [{"type": "output_text", "text": text}]})
                for b in c:
                    if b["type"] == "tool_use":
                        items.append({"type": "function_call", "call_id": b["id"], "name": b["name"], "arguments": json.dumps(b["input"])})
            else:
                parts = []
                for b in c:
                    if b["type"] == "tool_result":
                        cont = b["content"] if isinstance(b["content"], str) else "".join(x.get("text", "") for x in b["content"])
                        items.append({"type": "function_call_output", "call_id": b["tool_use_id"], "output": cont})
                    elif b["type"] == "text":
                        parts.append({"type": "input_text", "text": b["text"]})
                    elif b["type"] == "image":
                        src = b["source"]
                        parts.append({"type": "input_image", "image_url": f"data:{src['media_type']};base64,{src['data']}"})
                if parts:
                    items.append({"role": "user", "content": parts})
        req = dict(model=self.model, instructions=system, input=items, max_output_tokens=max_tokens, store=False, include=["reasoning.encrypted_content"])
        if self.effort not in ("n/a", "", None):
            req["reasoning"] = {"effort": self.effort}
        if tools:
            req["tools"] = [{"type": "function", "name": t["name"], "description": t.get("description", ""), "parameters": t["input_schema"]} for t in tools]
        if schema is not None and self.structured:
            req["text"] = {"format": {"type": "json_schema", "name": "answer", "schema": schema, "strict": False}}
        return req

    def complete(self, req: dict) -> dict:
        import urllib.error
        import urllib.request
        r = urllib.request.Request(self.base_url + "/responses", data=json.dumps(req).encode(), method="POST",
                                   headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"})
        for attempt in range(6):
            try:
                with (self.opener or urllib.request.urlopen)(r, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode())
                break
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")[:800]
                if e.code in (429, 500, 502, 503, 504) and attempt < 5:
                    time.sleep(2 ** attempt * 2)
                    continue
                raise RuntimeError(f"HTTP {e.code} from the API: {detail}") from None
        out_items = body.get("output") or []
        blocks: list[dict] = [{"type": "openai_output", "items": out_items}]
        n_calls = 0
        for it in out_items:
            if it.get("type") == "message":
                txt = "".join(p.get("text", "") for p in it.get("content", []) if p.get("type") == "output_text")
                if txt:
                    blocks.append({"type": "text", "text": txt})
            elif it.get("type") == "function_call":
                n_calls += 1
                try:
                    inp = json.loads(it.get("arguments") or "{}")
                except json.JSONDecodeError:
                    inp = {"_unparsed": it.get("arguments")}
                blocks.append({"type": "tool_use", "id": it["call_id"], "name": it["name"], "input": inp})
        inc = (body.get("incomplete_details") or {}).get("reason")
        stop = "tool_use" if n_calls else ("max_tokens" if body.get("status") == "incomplete" and inc == "max_output_tokens" else "end_turn")
        u = body.get("usage") or {}
        cached = int(((u.get("input_tokens_details") or {}).get("cached_tokens")) or 0)
        return dict(content=blocks, stop_reason=stop, model=body.get("model", self.model),
                    usage=dict(input_tokens=max(int(u.get("input_tokens", 0)) - cached, 0), output_tokens=int(u.get("output_tokens", 0)),
                               cache_read_input_tokens=cached, cache_creation_input_tokens=0,
                               reasoning_tokens=int(((u.get("output_tokens_details") or {}).get("reasoning_tokens")) or 0)))


# ------------------------------------------------------------------------------------------------------------------ client


class LLMClient:
    def __init__(self, backend, cache_dir: str | Path = DEFAULT_CACHE, offline: bool = False, max_usd: float = DEFAULT_MAX_USD, prices: dict | None = None):
        self.backend, self.cache_dir, self.offline, self.max_usd = backend, Path(cache_dir), offline, max_usd
        self.prices = PRICES if prices is None else prices
        self.n_calls = 0          # real backend calls made by this client
        self.n_hits = 0

    @property
    def ledger_path(self) -> Path:
        return self.cache_dir / "ledger.jsonl"

    def spend(self) -> float:
        return ledger_total(self.ledger_path)

    def key_for(self, system, tools, messages, schema, max_tokens) -> str:
        b = self.backend
        return sha(canon([b.name, b.model, b.effort, system, tools, _strip_private(_hash_images(messages)), schema, max_tokens]))

    def chat(self, system: str, tools: list[dict], messages: list[dict], schema: dict | None = None, max_tokens: int = 16000, tag: str = "") -> dict:
        key = self.key_for(system, tools, messages, schema, max_tokens)
        f = self.cache_dir / key[:2] / f"{key}.json"
        if f.exists():
            self.n_hits += 1
            rec = json.loads(f.read_text())
            return dict(rec["response"], cached=True, cache_key=key)
        if self.offline:
            raise CacheMiss(f"offline replay: no cached response for request {key[:12]} ({tag})")
        req = self.backend.build_request(system, tools, messages, schema, max_tokens)
        total = self.spend()
        est_in = len(canon([system, tools, _hash_images(messages)])) / 3.5            # crude upper-ish estimate of input tokens
        est_cost = cost_usd(self.backend.model, dict(input_tokens=est_in, output_tokens=0, cache_read_input_tokens=0, cache_creation_input_tokens=0), self.prices)
        if total >= self.max_usd or total + est_cost >= self.max_usd:
            raise BudgetExceeded(f"hard cap: ledger total ${total:.4f} + estimated input ${est_cost:.4f} would reach --max-usd {self.max_usd}")
        resp = self.backend.complete(req)
        self.n_calls += 1
        usd = cost_usd(resp.get("model") or self.backend.model, resp["usage"], self.prices)
        resp = dict(resp, cost_usd=usd)
        saved_req = redact(dict(_hash_images(req), messages=_hash_images(messages)))      # image bytes -> sha256 + path
        rec = dict(key=key, timestamp=now_iso(), meta=self.backend.metadata(), request=saved_req, response=resp, tag=tag)
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(redact(rec), indent=1, ensure_ascii=False))
        tmp.replace(f)
        with open(self.ledger_path, "a") as lf:
            lf.write(json.dumps(dict(ts=rec["timestamp"], key=key[:16], model=resp.get("model"), tag=tag, usd=usd, **resp["usage"])) + "\n")
        try:
            if self.cache_dir != DEFAULT_CACHE:
                raise OSError("spend.json is only kept for the default cache")
            SPEND_JSON.parent.mkdir(parents=True, exist_ok=True)
            SPEND_JSON.write_text(json.dumps(dict(total_usd=round(self.spend(), 6), cap_usd=self.max_usd, updated=now_iso(), by_model=ledger_summary(self.ledger_path)["by_model"]), indent=1))
        except OSError:
            pass
        return dict(resp, cached=False, cache_key=key)


def ledger_total(path: Path) -> float:
    if not Path(path).exists():
        return 0.0
    t = 0.0
    for line in Path(path).read_text().splitlines():
        if line.strip():
            try:
                t += float(json.loads(line).get("usd", 0.0))
            except (json.JSONDecodeError, ValueError):
                pass
    return t


def ledger_summary(path: Path) -> dict:
    rows = []
    if Path(path).exists():
        rows = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    by: dict[str, dict] = {}
    for r in rows:
        d = by.setdefault(r.get("model") or "?", dict(calls=0, input=0, output=0, cache_read=0, cache_write=0, usd=0.0))
        d["calls"] += 1
        d["input"] += r.get("input_tokens", 0)
        d["output"] += r.get("output_tokens", 0)
        d["cache_read"] += r.get("cache_read_input_tokens", 0)
        d["cache_write"] += r.get("cache_creation_input_tokens", 0)
        d["usd"] += r.get("usd", 0.0)
    return dict(calls=len(rows), usd=sum(d["usd"] for d in by.values()), by_model=by)


# ------------------------------------------------------------------------------------------------------------------ agent loop


def _text_of(blocks) -> str:
    return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")


def run_agent(client: LLMClient, system: str, tools: list[dict], toolbox, user_content, schema: dict | None = None, max_turns: int = 12,
              max_tokens: int = 16000, tag: str = "") -> dict:
    """manual tool loop. status: ok | refusal | max_tokens | max_turns | error. Tool calls are executed by `toolbox.execute(name, input) -> str` (local only)."""
    messages: list[dict] = [{"role": "user", "content": user_content}]
    calls, usage_tot, cost, turns, cached_turns = [], dict(input_tokens=0, output_tokens=0, cache_read_input_tokens=0, cache_creation_input_tokens=0), 0.0, 0, 0
    status, final_text = "max_turns", ""
    while turns < max_turns:
        turns += 1
        r = client.chat(system, tools, messages, schema, max_tokens, tag=f"{tag}#t{turns}")
        cached_turns += bool(r.get("cached"))
        for k in usage_tot:
            usage_tot[k] += r["usage"].get(k, 0)
        cost += r.get("cost_usd", 0.0)
        blocks = r["content"]
        messages.append({"role": "assistant", "content": blocks})
        sr = r["stop_reason"]
        if sr == "pause_turn":
            continue                                          # server-side pause: send the assistant turn back unchanged
        if sr == "refusal":
            status, final_text = "refusal", _text_of(blocks)
            break
        if sr == "max_tokens":
            status, final_text = "max_tokens", _text_of(blocks)
            break
        uses = [b for b in blocks if b.get("type") == "tool_use"]
        if sr != "tool_use" or not uses:
            status, final_text = "ok", _text_of(blocks)
            break
        results = []
        for b in uses:
            out = toolbox.execute(b["name"], b.get("input") or {})
            calls.append(dict(name=b["name"], input=b.get("input"), output_chars=len(out)))
            results.append({"type": "tool_result", "tool_use_id": b["id"], "content": out})
        if turns == max_turns - 1:
            results.append({"type": "text", "text": "Tool budget exhausted: reply now with the final JSON answer only; do not call more tools."})
        messages.append({"role": "user", "content": results})
    return dict(status=status, text=final_text, tool_calls=calls, n_turns=turns, cached_turns=cached_turns, usage=usage_tot, cost_usd=cost, messages=messages)


# ------------------------------------------------------------------------------------------------------------------ local tools


def _load_food_ref():
    p = Path(__file__).resolve().parent / "food_ref.py"
    spec = importlib.util.spec_from_file_location("kcalpath_food_ref", p)
    m = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("kcalpath_food_ref", m)
    spec.loader.exec_module(m)
    return m


TOOL_CAP = 2500
KCAL_ML_PATH = Path("/tmp/kcalpath/kcal_per_ml.csv")


class ToolBox:
    """The only things the model can do. Reads exclusively under data_dir (+ the optional kcal_per_ml csv); tool arguments are queries / codes, never paths."""

    NAMES = ("search_nutrition", "nutrition", "search_density", "density_stats", "kinds", "search_kcal_per_ml")

    def __init__(self, data_dir: str | Path = "/tmp/densagent_run/data", kcalml_csv: str | Path | None = None):
        self.fr = _load_food_ref()
        self.data_dir = Path(data_dir)
        self.tables = self.fr.Tables(self.data_dir)
        self.kcalml_csv = Path(kcalml_csv) if kcalml_csv else KCAL_ML_PATH
        self._kml = None
        self._kml_mtime = None

    @staticmethod
    def tool_defs() -> list[dict]:
        q = {"type": "string", "description": "food name or words to search"}
        k = {"type": "integer", "description": "number of hits (default 8, max 15)"}
        return [
            {"name": "search_nutrition", "description": "Search the USDA FNDDS 2019-2020 table (kcal, protein, carb, fat per 100 g) by food words; returns FNDDS codes.",
             "input_schema": {"type": "object", "properties": {"query": q, "k": k}, "required": ["query"]}},
            {"name": "nutrition", "description": "Look up one FNDDS food code: kcal/macros per 100 g and its household-measure (cup) density if known.",
             "input_schema": {"type": "object", "properties": {"code": {"type": "string", "description": "FNDDS food code, digits"}}, "required": ["code"]}},
            {"name": "search_density", "description": "Search bulk-density rows (g/mL) pooled over 5 sources (hand table, FAO15, FNDDS cup, AUSNUT, FAO/INFOODS) with kind and provenance.",
             "input_schema": {"type": "object", "properties": {"query": q, "k": k}, "required": ["query"]}},
            {"name": "density_stats", "description": "Per-source min / median / max density (g/mL) for the best matches of a query.",
             "input_schema": {"type": "object", "properties": {"query": q}, "required": ["query"]}},
            {"name": "kinds", "description": "Explain the density 'kinds' (pile, pieces, puree, liquid, solid, leaf, single, topping) and packing cautions.",
             "input_schema": {"type": "object", "properties": {}}},
            {"name": "search_kcal_per_ml", "description": "Search a table of foods with kcal per 100 g, bulk density and kcal per mL (volume-based energy density).",
             "input_schema": {"type": "object", "properties": {"query": q, "k": k}, "required": ["query"]}},
        ]

    @staticmethod
    def _cap(s: str, n: int = TOOL_CAP) -> str:
        return s if len(s) <= n else s[: n - 40].rstrip() + f"\n...[truncated, {len(s) - n + 40} chars]"

    @staticmethod
    def _k(x, default=8) -> int:
        try:
            return max(1, min(15, int(x)))
        except (TypeError, ValueError):
            return default

    def kcalml_rows(self) -> list[dict] | None:
        p = self.kcalml_csv
        if not p.exists():
            return None
        mt = p.stat().st_mtime
        if self._kml is None or mt != self._kml_mtime:
            rows = []
            for r in self.fr._csv(p):
                rows.append(dict(text=r["description"], code=r.get("food_code", ""), description=r["description"], kcal100=self.fr._f(r.get("kcal_per_100g")),
                                 dens=self.fr._f(r.get("density_g_ml")), kcal_ml=self.fr._f(r.get("kcal_per_ml")), source=r.get("source", ""), basis=r.get("basis", "")))
            self._kml, self._kml_mtime = rows, mt
            self._kml_idx = self.fr.Index(rows) if rows else None
        return self._kml

    def execute(self, name: str, args: dict) -> str:
        args = args if isinstance(args, dict) else {}
        try:
            if name == "search_nutrition":
                return self._cap(self.fr.fmt_nutrition(self.fr.search_nutrition(self.tables, str(args.get("query", "")), self._k(args.get("k")))))
            if name == "nutrition":
                return self._cap(self.fr.fmt_code(self.fr.nutrition_by_code(self.tables, str(args.get("code", "")))))
            if name == "search_density":
                return self._cap(self.fr.fmt_density(self.fr.search_density(self.tables, str(args.get("query", "")), self._k(args.get("k")))))
            if name == "density_stats":
                return self._cap(self.fr.fmt_stats(self.fr.density_stats(self.tables, str(args.get("query", "")))))
            if name == "kinds":
                return self._cap(self.fr.KINDS_TEXT, 6000)
            if name == "search_kcal_per_ml":
                return self._search_kcal_ml(str(args.get("query", "")), self._k(args.get("k")))
        except Exception as e:                               # noqa: BLE001  (a tool error is a result the model can read, not a crash)
            return f"tool error ({name}): {type(e).__name__}: {e}"[:300]
        return f"unknown tool {name!r}; available: {', '.join(self.NAMES)}"

    def _search_kcal_ml(self, query: str, k: int) -> str:
        rows = self.kcalml_rows()
        if rows is None:
            return "table not available: the kcal-per-mL table has not been built; use search_nutrition + search_density instead."
        hits = self._kml_idx.search(query, k) if self._kml_idx else []
        L = [f"kcal/mL table, query {query!r}", "code      kcal/100g  g/mL   kcal/mL  basis | description"]
        for s, d in hits:
            f = lambda x, n: "n/a" if x is None else f"{x:.{n}f}"          # noqa: E731
            L.append(f"{d['code']:<9} {f(d['kcal100'], 0):>9} {f(d['dens'], 3):>6} {f(d['kcal_ml'], 2):>8}  {d['basis'][:40]} | {d['description'][:80]} [{d['source'][:30]}]")
        if not hits:
            L.append("(no row shares a query word)")
        return self._cap("\n".join(L))

    # ---- programmatic lookups used by resolve() (not exposed to the model)
    def lookup_code(self, code) -> dict | None:
        if code in (None, ""):
            return None
        r = self.fr.nutrition_by_code(self.tables, str(code))
        return r if r.get("found") else None

    def lookup_density(self, source: str | None, name: str | None) -> dict | None:
        if not name:
            return None
        nm = name.strip().lower()
        rows = self.tables.density_rows()
        for src in ([source] if source in rows else list(rows)):
            for d in rows[src]:
                if d["name"].strip().lower() == nm and d["g_ml"] is not None:
                    return dict(source=src, name=d["name"], g_ml=d["g_ml"], is_estimate=d.get("is_estimate", False))
        return None

    def lookup_kcal_ml(self, row: str | None) -> dict | None:
        rows = self.kcalml_rows()
        if not rows or not row:
            return None
        r = row.strip().lower()
        for d in rows:
            if d["code"] == row.strip() or d["description"].strip().lower() == r:
                return d
        return None


# ------------------------------------------------------------------------------------------------------------------ CLI


def cmd_check_key(a) -> int:
    key = find_key()
    if not key:
        print("no key")
        return 2
    try:
        import anthropic
        c = anthropic.Anthropic(api_key=key, max_retries=1)
        ids = [m.id for m in c.models.list()]
    except Exception as e:                                   # noqa: BLE001
        names = _exc_names(e)
        if "AuthenticationError" in names or "PermissionDeniedError" in names:
            print("invalid")
            return 1
        print(f"error: {type(e).__name__}")                  # never str(e): could echo request details
        return 3
    print("valid")
    print("models: " + ", ".join(ids))
    return 0


def cmd_spend(a) -> int:
    s = ledger_summary(Path(a.cache) / "ledger.jsonl")
    print(f"calls {s['calls']}  total ${s['usd']:.4f}  (cap default ${DEFAULT_MAX_USD:.0f})")
    for m, d in s["by_model"].items():
        print(f"  {m}: {d['calls']} calls, in {d['input']} out {d['output']} cache_read {d['cache_read']} cache_write {d['cache_write']}  ${d['usd']:.4f}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check-key", help="GET /v1/models (free); prints valid/invalid + model ids only")
    p = sub.add_parser("spend", help="summarise the cost ledger")
    p.add_argument("--cache", default=str(DEFAULT_CACHE))
    a = ap.parse_args(argv)
    return {"check-key": cmd_check_key, "spend": cmd_spend}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
