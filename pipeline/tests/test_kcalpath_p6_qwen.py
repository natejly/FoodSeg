"""Offline tests of the Qwen driver: argument parsing, prompt building, twostep with a fake OpenAI-compatible server (no GPU, no network)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval import kcalpath_p6 as P  # noqa: E402
from tools import kcalpath_llm as L  # noqa: E402
from tools import kcalpath_p6_qwen as Q  # noqa: E402
import test_kcalpath_llm as T  # noqa: E402
from test_kcalpath_p6 import answer  # noqa: E402


class Resp:
    def __init__(s, b):
        s.b = b

    def read(s):
        return json.dumps(s.b).encode()

    def __enter__(s):
        return s

    def __exit__(s, *a):
        return False


def fake_server(calls):
    def opener(req, timeout=0):
        body = json.loads(req.data)
        calls.append(body)
        user = body["messages"][-1]["content"]
        if "Step 1 of 2" in user:
            txt = json.dumps(dict(strict_query="rice and apple", ingredients=[dict(name="rice", query="cooked white rice"), dict(name="apple", query="apple raw")]))
        else:
            txt = json.dumps(answer())
        return Resp({"model": "q", "choices": [{"finish_reason": "stop", "message": {"content": txt}}], "usage": {"prompt_tokens": 5, "completion_tokens": 5}})
    return opener


def test_parse_args():
    a = Q.parse_args(["--names", "n.txt", "--out-dir", "o", "--model", "Qwen/x"])
    assert a.mode == "auto" and a.max_turns == 12 and a.model == "Qwen/x"


def test_evidence_and_prompts(tmp_path):
    tb = L.ToolBox(T.toy(tmp_path / "data"), kcalml_csv=tmp_path / "none.csv")
    ev = Q.evidence_text(tb, "rice and apple", ["rice", "rice", "apple raw"])
    assert ev.count("## query:") == 3 and "11000001" in ev and "table not available" in ev
    assert "Food: x" in Q.FINAL_PROMPT.format(name="x", evidence="E") and "weight" not in Q.DECOMPOSE_PROMPT.lower()


def test_probe_and_twostep(tmp_path):
    calls = []
    be = L.OpenAICompatBackend("q", base_url="http://x/v1", opener=fake_server(calls))
    assert Q.probe_tools(be) is False                         # fake server never returns a tool call -> fallback
    cl = L.LLMClient(be, cache_dir=tmp_path / "cache", max_usd=float("inf"))
    tb = L.ToolBox(T.toy(tmp_path / "data"), kcalml_csv=tmp_path / "none.csv")
    s = Q.run_twostep([dict(name="rice and apple")], cl, tb, tmp_path / "o.jsonl")
    row = json.loads((tmp_path / "o.jsonl").read_text())
    assert s["valid"] == 1 and row["resolved"]["source"] == "table_composite" and row["retrieved_queries"][1] == "cooked white rice"
    final = calls[-1]
    assert final["messages"][0]["content"] == P.SYSTEM and final["response_format"]["json_schema"]["schema"] == P.ANSWER_SCHEMA and "tools" not in final
