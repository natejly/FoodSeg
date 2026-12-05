"""Stage 2c: list the repository files of every module that the aggregation imports (par_posereal_agg, par_posereal_1b, posefix_consist and what they import), as repo-relative paths.
    PYTHONPATH=<worktree>:<worktree>/pipeline python -I list_agg_modules_2c.py <worktree>      (-I ignores PYTHONPATH: the path is set here instead)"""
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / "pipeline")]
import eval.par_posereal_agg  # noqa: E402,F401
import eval.par_posereal_1b  # noqa: E402,F401
import eval.posefix_consist  # noqa: E402,F401

out = set()
for m in list(sys.modules.values()):
    f = getattr(m, "__file__", None)
    if f and str(f).startswith(str(root)):
        out.add(str(Path(f).resolve().relative_to(root)))
print("\n".join(sorted(out)))
