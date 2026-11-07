"""Name the items of real scans with the VLM (naming.name_scan); needs a vLLM server on $OPENAI_BASE_URL.
    python -m eval.naming_scan SCAN_DIR [SCAN_DIR ...]"""
import sys
import time
from pathlib import Path

from foodscan.loader import Scan
from foodscan.naming import name_scan, pick_views

for d in sys.argv[1:]:
    t = time.time()
    items = name_scan(pick_views(Scan(Path(d)), 3))
    print(f"NAMES {Path(d).name}: {[i['name'] for i in items]} ({time.time() - t:.1f}s)\n  {items}", flush=True)
