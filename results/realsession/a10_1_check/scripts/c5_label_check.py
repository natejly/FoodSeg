"""c5_label_check.py COMMITTED_TABLES_MD REGISTERED_TABLES_MD OUTFILE : the committed rehearsal_v2/tables.md (F2 labelled exploratory) against the tables.md of the run with --f2-status registered.
Tests: (1) both files have the same number of lines; (2) the lines that differ are exactly the lines that contain the text 'F2 (exploratory)' in the committed file; (3) in each of them the registered line is the committed line with
every 'F2 (exploratory)' replaced by 'F2'; (4) the committed file with that replacement applied equals the registered file byte for byte."""
import sys

a, b, out = sys.argv[1:4]
A, B = open(a).read(), open(b).read()
la, lb = A.split("\n"), B.split("\n")
L = []
ok1 = len(la) == len(lb)
diff = [i for i in range(min(len(la), len(lb))) if la[i] != lb[i]]
withlabel = [i for i, x in enumerate(la) if "F2 (exploratory)" in x]
ok2 = diff == withlabel
ok3 = all(lb[i] == la[i].replace("F2 (exploratory)", "F2") for i in diff)
ok4 = A.replace("F2 (exploratory)", "F2") == B
L.append(f"lines: committed {len(la)}, registered run {len(lb)}: equal count {ok1}")
L.append(f"lines that differ: {len(diff)}; lines of the committed file that contain 'F2 (exploratory)': {len(withlabel)}; the same lines: {ok2}")
L.append(f"each differing line = the committed line with 'F2 (exploratory)' replaced by 'F2': {ok3}")
L.append(f"committed file with the replacement applied == registered file, byte for byte: {ok4}")
L.append(f"occurrences of 'exploratory' left in the registered file: {B.count('exploratory')} (in the committed file: {A.count('exploratory')})")
L.append("RESULT " + ("PASS" if ok1 and ok2 and ok3 and ok4 else "FAIL"))
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
sys.exit(0 if (ok1 and ok2 and ok3 and ok4) else 1)
