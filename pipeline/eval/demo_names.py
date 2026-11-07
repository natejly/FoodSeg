"""VLM item naming for demo.sbatch (needs vLLM on $OPENAI_BASE_URL): demo_names.py SCAN_DIR OUT_JSON"""
import json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan.loader import Scan
from foodscan.naming import name_scan, pick_views

t = time.time(); items = name_scan(pick_views(Scan(Path(sys.argv[1])), 3))
json.dump({"names": [i["name"] for i in items], "latency_s": round(time.time() - t, 1), "model": "Qwen/Qwen3-VL-8B-Instruct"}, open(sys.argv[2], "w"))
