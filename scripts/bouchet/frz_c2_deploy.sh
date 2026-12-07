#!/bin/bash
# CONFIRM-2: deploy a NAMED COMMIT of this repo to $S/frozen2/code_<sha8> (a fresh directory on scratch) and verify it.  Run from the repo root of the worktree (this machine; it calls the cluster through the owner's shared socket).
#   bash scripts/bouchet/frz_c2_deploy.sh COMMIT_SHA              deploy + verify (the CONFIRM-1 seal's 810 files)
#   VERIFY_SEAL2=1 bash scripts/bouchet/frz_c2_deploy.sh COMMIT_SHA SEALDIR    no deploy: verify SEAL2 on the existing deployment (frozen_seal.verify, eval.c2_seal verify, the 810 files again)
# COMMIT_SHA must be a hexadecimal sha (8 to 40 digits): never HEAD or a branch name (other workers commit in this worktree; `git archive` of a sha cannot take an uncommitted edit).
# Deployed: `git archive` of the paths below (pipeline/, scripts/, the frozen A1 config, the model hash file, the CONFIRM-1 seal, the CONFIRM-2 lists and pre-registration, DEPLOY_PATHS to change the list), the two documents the CONFIRM-1
# seal hashes taken from commit c07844f3 (as ptv_deploy.sh does), the gitignored data tree copied from the volseg deploy.  The code dir avoids the substrings frozen/confirm, confirmcap, seal2, confirm2 that the guards test.
# Verifications: (1) on the login node, no python: `sha256sum -c` of the 810 files of results/confirm/sealed/SEAL.json (SEAL1_HASHES.txt, SEAL1_ABSENT.txt are written into the code dir; the launcher re-checks them);
# (2) a Slurm job runs the real `python -m eval.frozen_config verify` (it must print "seal verified (810 files)"; output $CODE/DEPLOY_VERIFY.txt) and, with VERIFY_SEAL2=1, the verifiers of SEAL2 ($CODE/SEAL2_VERIFY.txt).
# SEALED FILES THAT DIFFER AT THE COMMIT: the CONFIRM-1 seal hashes 810 files and the deployment must hold every one byte-identical.  If a sealed file differs at COMMIT_SHA the script REFUSES and lists it, except that
# with OVERLAY_SEALED_TESTS=1 the differing files under pipeline/**/tests/ (and only those) are taken from commit c07844f3 instead (as the two documents are); a differing non-test file is always a refusal.  (Found on 2026-12-07:
# commit 4edb36ba changed 29 sealed test files, "test hygiene"; the deployment then cannot say "seal verified (810 files)" without this overlay or a revert in the repository.)
# Cluster rule: the socket is checked first (`ls ~/.ssh/cm | wc -l`, 0 = no call at all), the only ssh form is used, five calls at most, no loop.   env: S P DEPLOY_ROOT DEPLOY_PATHS C2_SSH (test hook: a command that replaces the ssh form)
set -euo pipefail
ARG=${1:?COMMIT_SHA (hexadecimal, 8-40 digits; never HEAD)}
[[ $ARG =~ ^[0-9a-f]{8,40}$ ]] || { echo "REFUSED: the commit must be a hexadecimal sha of 8 to 40 digits, not '$ARG'"; exit 2; }
FULL=$(git rev-parse --verify "$ARG^{commit}"); C=${FULL:0:8}
S=${S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}; P=${P:-/nfs/roberts/project/cpsc4900/cpsc4900_njl36}
OUTROOT=${DEPLOY_ROOT:-$S/frozen2}; CODE=$OUTROOT/code_$C
case "$CODE" in *frozen/confirm*|*confirmcap*|*seal2*|*confirm2*) echo "REFUSED: $CODE contains a substring the guards of the sealed trees refuse"; exit 2;; esac
DEPLOY_PATHS=${DEPLOY_PATHS:-"pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/confirm/sealed/SEAL.json results/confirm2cap/lists results/frozen2/hold_families.txt docs/CONFIRM2_PREREG.md docs/VAL_REPEAT.md docs/FULL_PLATES_CHAIN.md docs/FULL_PLATES_THIN.md docs/FULL_PLATES_KCAL.md docs/CONFIRM_ANATOMY.md docs/CONFIRM_RESULTS.md results/confirm/main/summary.json"}
if [ -n "${C2_SSH:-}" ]; then SSH=$C2_SSH
else
  [ "$(ls ~/.ssh/cm 2>/dev/null | wc -l)" -gt 0 ] || { echo "no ssh socket (ls ~/.ssh/cm | wc -l is 0): no cluster call is made"; exit 3; }
  SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"
fi
VENV="module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline"
if [ "${VERIFY_SEAL2:-0}" = 1 ]; then
  SEALDIR=${2:?SEALDIR (the directory with SEAL2.json)}
  V="$VENV; { python -m eval.frozen_config verify $CODE/results/confirm/sealed/SEAL.json; python -m eval.frozen_seal verify $SEALDIR/SEAL2.json --code $CODE --lists-dir $SEALDIR/lists --meta $SEALDIR/META.json; python -m eval.c2_seal verify $SEALDIR/SEAL2.json --code $CODE --require-roots main; } > $CODE/SEAL2_VERIFY.txt 2>&1"
  J=$($SSH "mkdir -p $OUTROOT/logs && sbatch --parsable --job-name=fz2_verify2 --account=cpsc4900 --partition=day --time=00:30:00 --cpus-per-task=2 --mem=8G --output=$OUTROOT/logs/%x-%j.out --wrap '$V'")
  echo "SEAL2 verification job $J (output $CODE/SEAL2_VERIFY.txt must say 'seal2 verified'); wait: bash scripts/tools/cluster_wait.sh --jobs $J"
  exit 0
fi
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
git show "$FULL:results/confirm/sealed/SEAL.json" | python3 -c '
import json, sys
f = json.load(sys.stdin)["files"]
open(sys.argv[1], "w").write("".join(f"{v}  {k}\n" for k, v in sorted(f.items()) if v))
open(sys.argv[2], "w").write("".join(f"{k}\n" for k, v in sorted(f.items()) if not v))
' "$T/SEAL1_HASHES.txt" "$T/SEAL1_ABSENT.txt"
N1=$(( $(wc -l < "$T/SEAL1_HASHES.txt") + $(wc -l < "$T/SEAL1_ABSENT.txt") ))
[ "$N1" = 810 ] || { echo "REFUSED: the CONFIRM-1 seal of commit $C holds $N1 files, not 810"; exit 2; }
git show "$FULL:results/confirm/sealed/SEAL.json" | PYTHONPATH="$(git rev-parse --show-toplevel)/pipeline" python3 -c '
import json, subprocess, sys
from eval.c2_seal import git_blobs
import hashlib
f = {k: v for k, v in json.load(sys.stdin)["files"].items() if v and not k.startswith("data/") and k not in ("docs/CONFIRM_PREREG.md", "docs/FROZEN_CONFIG.md")}
blobs = git_blobs(".", sys.argv[1], sorted(f))
bad = [k for k, b in blobs.items() if b is None or hashlib.sha256(b).hexdigest() != f[k]]
open(sys.argv[2], "w").write("".join(k + "\n" for k in bad if "/tests/" in k and k.startswith("pipeline/")))
open(sys.argv[3], "w").write("".join(k + "\n" for k in bad if not ("/tests/" in k and k.startswith("pipeline/"))))
' "$FULL" "$T/DIFF_TESTS.txt" "$T/DIFF_OTHER.txt"
if [ -s "$T/DIFF_OTHER.txt" ]; then echo "REFUSED: sealed files of the CONFIRM-1 seal that are not tests differ at commit $C (the deployment could not verify 810 files):"; head -5 "$T/DIFF_OTHER.txt"; exit 2; fi
if [ -s "$T/DIFF_TESTS.txt" ]; then
  if [ "${OVERLAY_SEALED_TESTS:-0}" != 1 ]; then echo "REFUSED: $(wc -l < "$T/DIFF_TESTS.txt") sealed TEST files of the CONFIRM-1 seal differ at commit $C (first: $(head -1 "$T/DIFF_TESTS.txt")); revert them in the repository or deploy with OVERLAY_SEALED_TESTS=1 (they are then taken from c07844f3)"; exit 2; fi
  echo "OVERLAY: $(wc -l < "$T/DIFF_TESTS.txt") sealed test files are taken from c07844f3"
fi
# shellcheck disable=SC2086
git archive "$FULL" $DEPLOY_PATHS | $SSH "mkdir -p $OUTROOT/logs && test ! -e $CODE && mkdir -p $CODE && tar -x -C $CODE && echo $C > $CODE/COMMIT && echo $FULL > $CODE/COMMIT_FULL && mkdir -p $CODE/data && cp -r $P/volseg/code_9e778e70/data/. $CODE/data/"
# the two documents the CONFIRM-1 seal hashes, as of commit c07844f3 (and, with OVERLAY_SEALED_TESTS=1, the sealed test files that differ at COMMIT_SHA).  They are NOT in DEPLOY_PATHS on purpose: the second seal hashes docs/CONFIRM_PREREG.md too (8.3)
# and eval.c2_seal refuses any version of it but the first seal's, which is the one taken from c07844f3 here (the two rules of 8.3 cannot both hold for a document that changed since the first seal; the first seal's version is the one the 810 files check)
# shellcheck disable=SC2046
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md $(cat "$T/DIFF_TESTS.txt") | $SSH "tar -x -C $CODE"
tar -c -C "$T" SEAL1_HASHES.txt SEAL1_ABSENT.txt | $SSH "tar -x -C $CODE"
$SSH "cd $CODE && sha256sum -c --quiet SEAL1_HASHES.txt > SEAL1_SHA256SUM.txt 2>&1 && n=0 && while read -r p; do [ -z \"\$p\" ] || [ ! -e \"\$p\" ] || { echo \"present but sealed as absent: \$p\"; exit 1; }; done < SEAL1_ABSENT.txt && echo 'SEAL1 VERIFIED (sha256sum on the login node): $N1 files of the CONFIRM-1 seal are byte-identical (the absent ones are absent)'" \
  || { echo "SEAL1 MISMATCH on the login node: see $CODE/SEAL1_SHA256SUM.txt"; $SSH "head -5 $CODE/SEAL1_SHA256SUM.txt"; exit 1; }
V="$VENV; python -m eval.frozen_config verify $CODE/results/confirm/sealed/SEAL.json > $CODE/DEPLOY_VERIFY.txt 2>&1"
J=$($SSH "sbatch --parsable --job-name=fz2_verify --account=cpsc4900 --partition=day --time=00:30:00 --cpus-per-task=2 --mem=8G --output=$OUTROOT/logs/%x-%j.out --wrap '$V'")
echo "deployed $CODE (commit $FULL); verification job $J writes $CODE/DEPLOY_VERIFY.txt (must say 'seal verified (810 files)'); wait: bash scripts/tools/cluster_wait.sh --jobs $J"
echo "$CODE"
