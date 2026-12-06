import importlib
import json
import platform
import sys

out = {"python": sys.version.split()[0], "executable": sys.executable, "platform": platform.platform()}
for m in ("numpy", "scipy", "trimesh", "open3d", "PIL", "pandas"):
    try:
        mod = importlib.import_module(m)
        out[m] = {"version": getattr(mod, "__version__", None), "file": getattr(mod, "__file__", None)}
    except Exception as e:  # a library that is not there is recorded, not hidden
        out[m] = {"error": f"{type(e).__name__}: {e}"}
print(json.dumps(out))
