#!/bin/bash
# Fetch the collected rows, the manifest and the record tv.sha256 of one root of the CONFIRM-2 three-volume replay (eval.c2_threevol collect) from <TV_BASE>/<ROOT_NAME>/ to the local output folder
# (tv_rows_<name>.csv, manifest_<name>.json, tv_<name>.sha256) and a tarball of the cell files (outside git), each through ONE `ssh ... cat` of the allowed form (no scp), with the sha256 of the remote file compared
# with the local copy; then the fetched files are checked against the RECORD the collector wrote on the cluster (rows, manifest, every cell file of the tarball, CODE_COMMIT: names and sha256) and the script ends non-zero
# when anything differs.  The rows carry no truth and are not joined to anything.  Run from the repo root on this machine, after the arm scorer's wait ended; the caller checks the socket (`ls ~/.ssh/cm | wc -l`) first.
#   bash scripts/bouchet/frz_c2_tv_fetch.sh ROOT_NAME      (main | rep2 | rep3 | v3b_nom | v3b_high)
#   env: C2TV_BASE (the remote output base, the folder that holds <ROOT_NAME>: no default: it is the `tv` folder beside the sealed output base on the cluster)  C2TV_OUT (default results/confirm2/tv)
#        C2TV_CELLS_DIR (default /home/nate/data/foodseg_main/confirm2/tv_cells)
set -euo pipefail
NAME=${1:?ROOT_NAME}
case "$NAME" in main|rep2|rep3|v3b_nom|v3b_high) ;; *) echo "ROOT_NAME must be main, rep2, rep3, v3b_nom or v3b_high" >&2; exit 2 ;; esac
TVB=${C2TV_BASE:?env C2TV_BASE: the remote folder that holds <ROOT_NAME> (the tv folder beside the sealed output base)}
TV=$TVB/$NAME
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
OUT=${C2TV_OUT:-results/confirm2/tv}; CELLS=${C2TV_CELLS_DIR:-/home/nate/data/foodseg_main/confirm2/tv_cells}
mkdir -p "$OUT" "$CELLS"
fetch() {   # remote file -> local file, sha256 compared
  local rf=$1 lf=$2 want got
  $SSH bouchet "cat $rf" > "$lf.tmp"
  want=$($SSH bouchet "sha256sum $rf" | cut -d' ' -f1); got=$(sha256sum "$lf.tmp" | cut -d' ' -f1)
  if [ "$want" != "$got" ]; then echo "SHA256 MISMATCH $rf: remote $want local $got" >&2; rm -f "$lf.tmp"; exit 1; fi
  mv "$lf.tmp" "$lf"; echo "fetched $(wc -c < "$lf") bytes, sha256 $got: $lf"
}
fetch "$TV/tv.sha256" "$OUT/tv_$NAME.sha256"
fetch "$TV/rows.csv" "$OUT/tv_rows_$NAME.csv"
fetch "$TV/manifest.json" "$OUT/manifest_$NAME.json"
$SSH bouchet "tar -czf - -C $TV automatic CODE_COMMIT" > "$CELLS/tv_cells_$NAME.tar.gz.tmp" && mv "$CELLS/tv_cells_$NAME.tar.gz.tmp" "$CELLS/tv_cells_$NAME.tar.gz"
python3 - "$OUT" "$CELLS" "$NAME" <<'PY'
import hashlib, re, sys, tarfile
from pathlib import Path
out, cells, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
rec = {}
for ln in (out / f"tv_{name}.sha256").read_text().splitlines():
    m = re.fullmatch(r"([0-9a-f]{64})  (\S+)", ln)
    if not m or m.group(2) in rec or m.group(2).startswith(("/", "./")) or ".." in Path(m.group(2)).parts:
        sys.exit(f"RECORD MALFORMED: {ln!r}")
    rec[m.group(2)] = m.group(1)
got = {"rows.csv": hashlib.sha256((out / f"tv_rows_{name}.csv").read_bytes()).hexdigest(), "manifest.json": hashlib.sha256((out / f"manifest_{name}.json").read_bytes()).hexdigest()}
with tarfile.open(cells / f"tv_cells_{name}.tar.gz") as tf:
    for mem in tf.getmembers():
        if mem.isfile() and (mem.name.endswith(".json") and mem.name.startswith("automatic/") or mem.name == "CODE_COMMIT"):
            got[mem.name] = hashlib.sha256(tf.extractfile(mem).read()).hexdigest()
bad = [f"{n}: " + ("not fetched" if n not in got else "does not hash to the record") for n in rec if got.get(n) != rec[n]] + [f"{n}: fetched but not in the record" for n in got if n not in rec]
for b in bad:
    print("RECORD MISMATCH:", b)
if bad or "rows.csv" not in rec or "manifest.json" not in rec:
    sys.exit(f"the fetched files do not match tv.sha256 ({len(bad)} problem(s))")
print(f"fetched files verified against tv.sha256: {len(rec)} files (rows.csv, manifest.json, {len(rec) - 3} cell files, CODE_COMMIT)")
PY
