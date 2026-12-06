#!/bin/bash
# compare_hashes.sh <rerun-dir> <git-commit> <path-in-commit> [<outfile>]
# sha256 of every file in the committed folder <path-in-commit> at <git-commit> (branch par-tracks, read through the object store of MAIN's worktree)
# against the same-named file in <rerun-dir>; run.json is listed but never compared (it holds the time and the commit).
M=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
RR="$1"; C="$2"; P="$3"; OUT="${4:-/dev/stdout}"
{
printf "%-22s %-64s %-64s %s\n" file sha256_PAR_committed sha256_MAIN_rerun result
n_ok=0; n_bad=0
for f in $(git -C "$M" ls-tree --name-only "$C" "$P/" | sed "s#^$P/##" | sort); do
  a=$(git -C "$M" show "$C:$P/$f" | sha256sum | cut -d' ' -f1)
  if [ -f "$RR/$f" ]; then b=$(sha256sum "$RR/$f" | cut -d' ' -f1); else b="(missing in rerun)"; fi
  if [ "$f" = "run.json" ]; then r="not compared (time, commit)"
  elif [ "$a" = "$b" ]; then r="IDENTICAL"; n_ok=$((n_ok+1))
  else r="DIFFERENT"; n_bad=$((n_bad+1)); fi
  printf "%-22s %-64s %-64s %s\n" "$f" "$a" "$b" "$r"
done
echo "identical: $n_ok   different: $n_bad   (run.json excluded)"
for f in $(ls "$RR" | sort); do git -C "$M" cat-file -e "$C:$P/$f" 2>/dev/null || echo "extra file in rerun, not committed by PAR: $f"; done
} > "$OUT"
