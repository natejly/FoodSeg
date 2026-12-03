#!/usr/bin/env python3
"""kcalpath P6, free arm: the same SYSTEM prompt and ANSWER_SCHEMA as the Claude arm, served by a local vLLM (Qwen3-VL) through the OpenAI-compatible backend.

Run INSIDE a GPU job after `vllm serve` is up (scripts/bouchet/kcalpath_p6_qwen.sbatch does this). Needs OPENAI_BASE_URL (and OPENAI_API_KEY=EMPTY) in the env.

Modes
  tools     the model calls the six local tools itself (chat/completions `tools`). Requires vLLM started with --enable-auto-tool-choice and a tool-call parser
            (hermes for Qwen3-VL-Instruct; NOT verified on this cluster). The final answer is parsed from text (no response_format during the loop: guided
            decoding would forbid tool calls).
  twostep   fallback when tool calling is not available. (1) the model, with no tools, decomposes the food into <= 6 reference ingredients and writes a short
            search query for each (schema-constrained JSON); (2) the HARNESS retrieves the top-10 FNDDS rows, top-10 density rows and top-10 kcal/mL rows for the
            food itself and for every ingredient query (same ToolBox functions, same sanitised tables); (3) the model gets those candidate lists in its user message
            and returns the final ANSWER_SCHEMA JSON (schema-constrained). Only table rows the harness retrieved are visible, which is weaker than free search.
  auto      probe one tiny tool request; use `tools` if the server returned a tool call, else `twostep`. The chosen mode is written to <out>/mode.txt.
Outputs: <out>/p6_qwen.jsonl (same record fields as eval.kcalpath_p6.run_items) and <out>/cache/ (the request/response disk cache, replayable offline).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import kcalpath_p6 as P  # noqa: E402
from tools import kcalpath_llm as L  # noqa: E402

DECOMPOSE_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["strict_query", "ingredients"],
    "properties": {"strict_query": {"type": "string"},
                   "ingredients": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["name", "query"],
                                                              "properties": {"name": {"type": "string"}, "query": {"type": "string"}}}}},
}

DECOMPOSE_PROMPT = ("Food: {name}\nStep 1 of 2. Do not answer yet. Give strict_query (words to find this food itself in a food-composition table) and the "
                    "ingredients (at most 6, each with a short table search query) you would need to build it as a mixture. Return JSON only.")

FINAL_PROMPT = ("Food: {name}\nStep 2 of 2. The tables were searched for you; the retrieved rows are below. Use only FNDDS codes and density / kcal-per-mL row names that "
                "appear below, copied exactly. Return the final JSON answer.\n\n{evidence}")


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="kcalpath P6 Qwen arm (vLLM, OpenAI-compatible)")
    ap.add_argument("--names", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--model", required=True, help="model name as served by vllm")
    ap.add_argument("--data", default="/tmp/densagent_run/data")
    ap.add_argument("--kcalml", default=None)
    ap.add_argument("--mode", choices=["auto", "tools", "twostep"], default="auto")
    ap.add_argument("--max-turns", type=int, default=12)
    ap.add_argument("--max-tokens", type=int, default=3000)
    ap.add_argument("--limit", type=int)
    return ap.parse_args(argv)


def evidence_text(toolbox, name: str, queries: list[str], k: int = 10) -> str:
    """what the harness retrieves in twostep mode: top-k nutrition, density and kcal/mL rows for the food name and each ingredient query (deduplicated)."""
    seen, parts = set(), []
    for q in [name] + queries:
        q = (q or "").strip()
        if not q or q.lower() in seen:
            continue
        seen.add(q.lower())
        parts.append(f"## query: {q}\n{toolbox.execute('search_nutrition', dict(query=q, k=k))}\n{toolbox.execute('search_density', dict(query=q, k=k))}\n"
                     f"{toolbox.execute('search_kcal_per_ml', dict(query=q, k=k))}")
    return "\n\n".join(parts)


def probe_tools(backend) -> bool:
    """one tiny uncached request: does the server return a tool call?"""
    tb = L.ToolBox.tool_defs()
    req = backend.build_request("You must call the tool `kinds` now.", [t for t in tb if t["name"] == "kinds"], [{"role": "user", "content": "Call kinds."}], None, 200)
    try:
        r = backend.complete(req)
    except Exception:                                            # noqa: BLE001
        return False
    return r["stop_reason"] == "tool_use"


def run_twostep(items, client, toolbox, out_jsonl, limit=None, max_tokens=3000) -> dict:
    out_jsonl = Path(out_jsonl)
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(x)["uid"] for x in out_jsonl.read_text().splitlines() if x.strip()} if out_jsonl.exists() else set()
    todo = [(P.norm_name(i["name"]), i) for i in items if P.norm_name(i["name"]) not in done][:limit]
    summ = dict(n=0, valid=0, invalid=0, tolerant=0, cost_usd=0.0, tool_calls=0)
    with open(out_jsonl, "a") as fo:
        for uid, it in todo:
            r1 = client.chat(P.SYSTEM, [], [{"role": "user", "content": DECOMPOSE_PROMPT.format(name=it["name"])}], DECOMPOSE_SCHEMA, max_tokens, tag=f"p6q:dec:{uid}")
            try:
                dec = json.loads(L._text_of(r1["content"]))
                qs = [dec.get("strict_query", "")] + [x.get("query", "") for x in dec.get("ingredients", [])[:P.MAX_COMPONENTS] if isinstance(x, dict)]
            except (json.JSONDecodeError, AttributeError, TypeError):
                qs = []
            ev = evidence_text(toolbox, it["name"], qs)
            r2 = client.chat(P.SYSTEM, [], [{"role": "user", "content": FINAL_PROMPT.format(name=it["name"], evidence=ev)}], P.ANSWER_SCHEMA, max_tokens, tag=f"p6q:fin:{uid}")
            text = L._text_of(r2["content"])
            p = P.parse_answer(text) if r2["stop_reason"] != "max_tokens" else dict(valid=False, mode="invalid", answer=None, errors=["max_tokens"], warnings=[])
            rec = dict(uid=uid, name=it["name"], variant="name_only_twostep", model=client.backend.model, status="ok" if r2["stop_reason"] == "end_turn" else r2["stop_reason"],
                       valid=p["valid"], parse_mode=p["mode"], errors=p["errors"], warnings=p["warnings"], answer=p["answer"],
                       resolved=P.resolve(p["answer"], toolbox) if p["valid"] else None, raw_text=None if p["valid"] else text, n_tool_calls=0,
                       retrieved_queries=qs, n_turns=2, usage=r2["usage"], cost_usd=0.0)
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fo.flush()
            summ["n"] += 1
            summ["valid"] += p["valid"]
            summ["invalid"] += not p["valid"]
            summ["tolerant"] += p["mode"] == "tolerant"
    return summ


def main(argv=None) -> int:
    a = parse_args(argv)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    backend = L.OpenAICompatBackend(a.model, structured=True)
    client = L.LLMClient(backend, cache_dir=out / "cache", max_usd=float("inf"))
    tb = L.ToolBox(a.data, a.kcalml)
    items = P.read_names(a.names)
    mode = a.mode
    if mode == "auto":
        mode = "tools" if probe_tools(backend) else "twostep"
    (out / "mode.txt").write_text(mode + "\n")
    print(f"mode={mode} n_names={len(items)}", flush=True)
    if mode == "tools":
        backend.structured = False                              # guided decoding would forbid tool calls; parse the final text instead
        s = P.run_items(items, client, tb, out / "p6_qwen.jsonl", limit=a.limit, max_turns=a.max_turns, max_tokens=a.max_tokens, structured=False)
    else:
        s = run_twostep(items, client, tb, out / "p6_qwen.jsonl", limit=a.limit, max_tokens=a.max_tokens)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
