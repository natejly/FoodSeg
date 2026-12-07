#!/bin/bash
# MAIN/namer2: the four pieces of evidence of amendment A4 (docs/NAMER2.md), written under results/namer2/identity/ by committed tools; no number is typed by hand.
#   bash scripts/nm2_a4_evidence.sh            (about two minutes; local, CPU, no network, no key)
#   (i)   a4_i_shim_vs_builtin.{json,md}            the 3.12 float sum shim against the builtin sum() of a real CPython 3.12: 100 000 random float lists and every list the pricing of the merged cache passes to sum
#   (ii)  a4_ii_new_names.{json,md}                 the 32 names of the cluster fallback job priced locally: same round, same kind, price per 100 g bit for bit against the job's report
#   (iii) a4_iii_with_shim/identity_<set>.{json,md} and a4_iii_before_after.{json,md}: the identity checks of docs/NAMER2.md 0.7 re-run with the shim, against the committed reports of A1
#   (iv)  a4_iv_tests.txt                           the track's tests (tests/test_namer2_*.py and tests/test_name_judge.py)
# Needs: the merged fallback cache and the job's report under $NM2/caches (hand-off step 3 of the namer2 status file), the local CPython 3.12 of uv (standard library only is used there).
# The exit code is 1 when a condition of A4 fails: then the shim must not be used (docs/NAMER2.md A4).
set -uo pipefail
cd "$(dirname "$0")/.."
NM2=${NM2:-/home/nate/data/foodseg_main/namer2}
PY312=${PY312:-/home/nate/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu/bin/python3.12}
OUT=${OUT:-results/namer2/identity}
CACHE=$NM2/caches/kcal_cache_all.json
mkdir -p "$OUT"
rc=0
python3 -I pipeline/eval/namer2_a4_evidence.py shim --py312 "$PY312" --cache "$CACHE" --out "$OUT" || rc=1
python3 -I pipeline/eval/namer2_a4_evidence.py names32 --cache "$CACHE" --report "$NM2/caches/kcal_cache_new.report.json" --cache-new "$NM2/caches/kcal_cache_new.json" \
    --cache-pre "$NM2/caches/kcal_cache_all.pre_kfb.json" --out "$OUT" || rc=1
python3 -I pipeline/eval/namer2_a4_evidence.py identity --sets val dev sealed --cache "$CACHE" --out "$OUT" || rc=1
tests_log=$(mktemp)
(cd pipeline && python3 -m pytest -q tests/test_namer2_core.py tests/test_namer2_open.py tests/test_namer2_api.py tests/test_namer2_price.py tests/test_namer2_a4_evidence.py tests/test_namer2_judge.py \
    tests/test_namer2_score.py tests/test_name_judge.py -p no:cacheprovider -rs > "$tests_log" 2>&1)
trc=$?
{
  echo "Amendment A4 (iv): the track's tests.  Written by scripts/nm2_a4_evidence.sh on $(date '+%Y-%m-%d %H:%M %Z'); CPython $(python3 -c 'import sys; print(sys.version.split()[0])')."
  echo "command: cd pipeline && python3 -m pytest -q tests/test_namer2_core.py tests/test_namer2_open.py tests/test_namer2_api.py tests/test_namer2_price.py tests/test_namer2_a4_evidence.py tests/test_namer2_judge.py tests/test_namer2_score.py tests/test_name_judge.py -p no:cacheprovider -rs"
  echo
  tail -12 "$tests_log"
  echo
  echo "pytest exit code: $trc"
} > "$OUT/a4_iv_tests.txt"
rm -f "$tests_log"
[ "$trc" -eq 0 ] || rc=1
echo "(iv) pytest exit code $trc: $(grep -E 'passed|failed' "$OUT/a4_iv_tests.txt" | tail -1)"
exit $rc
