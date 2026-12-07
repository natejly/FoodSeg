#!/bin/bash
# `sbatch` shim of the CONFIRM-2 launcher: pins the GPU jobs of frz_all.sh to ONE partition (= one GPU type) without touching a sealed file.  frz_all.sh calls `sbatch` by name, so the launcher puts a directory with a
# symlink named `sbatch` to THIS file first in PATH while the chains are submitted.  Only a submission whose script is frz_gpu.sbatch is changed (a command-line --partition overrides the #SBATCH line of the script);
# every other call, and every call when no partition is set, goes to the real sbatch unchanged and unlogged.
#   env: C2_REAL_SBATCH (absolute path of the real sbatch; required)  C2_GPU_PART (partition; empty or none = pass through)  C2_SHIM_LOG (optional file: each pinned submission is appended)
set -u
REAL=${C2_REAL_SBATCH:?C2_REAL_SBATCH is not set}
PART=${C2_GPU_PART:-}
case "$PART" in ""|none) exec "$REAL" "$@";; esac
for a in "$@"; do
  case "$a" in
    */frz_gpu.sbatch)
      if [ -n "${C2_SHIM_LOG:-}" ]; then echo "$(date -Is) pinned to $PART: $*" >> "$C2_SHIM_LOG"; fi
      exec "$REAL" --partition="$PART" "$@";;
  esac
done
exec "$REAL" "$@"
