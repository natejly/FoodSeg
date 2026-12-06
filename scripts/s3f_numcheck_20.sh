#!/bin/bash
# The number check of docs/S3D_FIT.md section 2.0 (stage 2a2 of track MAIN/s3dfit): every decimal number of the section must be a cell of a committed file NAMED in its paragraph, caption or `Sources:` line (under results/s3dfit), equal to the
# cell rounded to the decimals written; every interval `x [lo, hi]` must be the point and the two ends of ONE row; every table row must be ONE row of a named file; every integer claim of results/s3dfit/stage2/numcheck_claims.json is
# computed from its file and must be stated in the section.  Exit 0 iff nothing is missing.  The tables of the section are made by scripts/s3f_doc20_tables.py.
#   bash scripts/s3f_numcheck_20.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHONPATH=pipeline:. python3 -m tools.s3deasy_numcheck --doc docs/S3D_FIT.md --from '^## 2\.0' --to '^## ' --base results/s3dfit --claims results/s3dfit/stage2/numcheck_claims.json --out results/s3dfit/stage2/numcheck_20.json
