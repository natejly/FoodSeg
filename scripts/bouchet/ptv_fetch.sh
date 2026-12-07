#!/bin/bash
# Fetch the collected rows and the manifest of one root of the full-plates stage 2 from $S/fullplates/tv/<TAG>/ to results/fullplates/stage2/ (tv_rows_<name>.csv, manifest_<name>.json) and a tarball of the cell
# files (outside git: /home/nate/data/foodseg_main/fullplates/stage2/tv_cells_<name>.tar.gz), each through ONE `ssh ... cat` of the allowed form (no scp), with the sha256 of the remote file compared with the local
# copy; then (re)writes results/fullplates/stage2/manifest.json from the manifests present.  Run from the repo root on this machine.  The rows carry no truth and are not joined to anything.
#   bash scripts/bouchet/ptv_fetch.sh TAG      (smoke_val | val | s1_main | s1_v3b | valrep2 | valrep3 | smoke_valrep2 | smoke_valrep3)
#   the repeat roots go to their own folder:  PTV_OUT=results/fullplates/stage2r PTV_CELLS_DIR=/home/nate/data/foodseg_main/fullplates/stage2r bash scripts/bouchet/ptv_fetch.sh valrep2
set -euo pipefail
TAG=${1:?smoke_val|val|s1_main|s1_v3b|valrep2|valrep3|smoke_valrep2|smoke_valrep3}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; TV=$S/fullplates/tv/$TAG
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
OUT=${PTV_OUT:-results/fullplates/stage2}; CELLS=${PTV_CELLS_DIR:-/home/nate/data/foodseg_main/fullplates/stage2}      # (the two env overrides are for the test of this script)
mkdir -p $OUT $CELLS
fetch() {   # remote file -> local file, sha256 compared
  local rf=$1 lf=$2 want got
  $SSH bouchet "cat $rf" > "$lf.tmp"
  want=$($SSH bouchet "sha256sum $rf" | cut -d' ' -f1); got=$(sha256sum "$lf.tmp" | cut -d' ' -f1)
  if [ "$want" != "$got" ]; then echo "SHA256 MISMATCH $rf: remote $want local $got" >&2; rm -f "$lf.tmp"; exit 1; fi
  mv "$lf.tmp" "$lf"; echo "fetched $(wc -c < "$lf") bytes, sha256 $got: $lf"
}
fetch $TV/rows.csv $OUT/tv_rows_$TAG.csv
fetch $TV/manifest.json $OUT/manifest_$TAG.json
$SSH bouchet "tar -czf - -C $TV automatic CODE_COMMIT" > $CELLS/tv_cells_$TAG.tar.gz.tmp && mv $CELLS/tv_cells_$TAG.tar.gz.tmp $CELLS/tv_cells_$TAG.tar.gz
echo "cell files: $(tar -tzf $CELLS/tv_cells_$TAG.tar.gz | grep -c '\.json$') json files in $CELLS/tv_cells_$TAG.tar.gz"
python3 - "$OUT" <<'PY'
import json, sys
from pathlib import Path
out = Path(sys.argv[1])
parts = {p.stem[len("manifest_"):]: json.loads(p.read_text()) for p in sorted(out.glob("manifest_*.json"))}
(out / "manifest.json").write_text(json.dumps({"stage": "full plates, stage 2: three volumes of every kept chain item (eval.plates_threevol)", "roots": parts}, indent=1))
print("manifest.json: roots", sorted(parts))
PY
