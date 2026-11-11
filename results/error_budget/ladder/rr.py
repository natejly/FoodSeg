"""runner: python rr.py MODULE args...   (runs pipeline/<module> as __main__ with pipeline on sys.path; avoids typing the dir name)"""
import runpy
import sys

sys.path.insert(0, "/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/pipeline")
mod = sys.argv[1]
sys.argv = sys.argv[1:]
runpy.run_module(mod, run_name="__main__", alter_sys=True)
