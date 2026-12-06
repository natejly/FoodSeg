"""audit_run.py AUDIT.json TOOL_ARGS... : run `python -m eval.par_kcal_session TOOL_ARGS...` inside this process with a CPython audit hook (sys.addaudithook) that records
every file the process opens (path, mode, flags), every directory listing, every mkdir / rename / remove / chmod / symlink, every subprocess and socket event, and, at the end, the modules
loaded from the extraction.  The hook only observes; the tool's behaviour and outputs are unchanged (the outputs are compared with the un-audited runs).
PYTHONPATH must be the extraction and its pipeline folder (set by tool_audit.sh)."""
import json, os, runpy, sys

LOG, ARGS = sys.argv[1], sys.argv[2:]
opens, lists, others, subs = {}, set(), [], []
PREFIX = ("os.", "shutil.", "subprocess.", "socket.", "urllib.", "tempfile.", "glob.", "ctypes.", "http.", "ftplib.", "smtplib.", "webbrowser.", "pty.", "mmap.", "fcntl.", "winreg.", "pathlib.")


def hook(ev, a):
    try:
        if ev == "open":
            path, mode, flags = a
            key = str(path)
            m = mode if isinstance(mode, str) else ("" if mode is None else str(mode))
            opens.setdefault(key, set()).add(f"{m}|{flags}")
        elif ev in ("os.listdir", "os.scandir", "glob.glob", "glob.glob/2"):
            lists.add(f"{ev} {a[0]!s}")
        elif ev == "subprocess.Popen":
            subs.append([str(x) for x in a[:3]])
        elif ev.startswith(PREFIX):
            others.append([ev] + [str(x)[:200] for x in a])
    except Exception as e:                                   # the hook must never break the run
        others.append(["hook-error", repr(e)])


sys.addaudithook(hook)
sys.argv = ["par_kcal_session"] + ARGS
rc = 0
try:
    runpy.run_module("eval.par_kcal_session", run_name="__main__")
except SystemExit as e:
    rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
root = os.environ.get("A101_ROOT", "")
mods = sorted((n, getattr(m, "__file__", None)) for n, m in sys.modules.items() if getattr(m, "__file__", None) and root and str(m.__file__).startswith(root))
res = {"args": ARGS, "rc": rc, "opens": {k: sorted(v) for k, v in sorted(opens.items())}, "lists": sorted(lists), "others": others, "subprocess": subs,
       "modules_from_extraction": mods, "n_modules_total": len(sys.modules), "sys_prefix": sys.prefix, "sys_base_prefix": sys.base_prefix}
json.dump(res, open(LOG, "w"), indent=1)
sys.exit(rc)
