"""CONFIRM-2: the generation chain scripts are exact clones (path / prefix substitutions only) of the chain that generated the first sealed set."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from tools import seal2_clones as C

REPO = Path(__file__).resolve().parents[2]
BOUCHET = REPO / "scripts" / "bouchet"


def test_clones_are_original_plus_rules():
    assert C.main(["check", "--repo", str(REPO)]) == 0


def test_every_rule_matches_exactly_once_in_the_original():
    for orig, (_, rules) in C.RULES.items():
        text = (BOUCHET / orig).read_text()
        for old, _new, n in rules:
            assert text.count(old) == n, (orig, old)


def test_derive_refuses_a_changed_original():
    text = (BOUCHET / "ng2_lib.sh").read_text().replace("PLAN=$S/nightgen2/plan", "PLAN=$S/elsewhere/plan")
    with pytest.raises(ValueError):
        C.derive(text, "ng2_lib.sh")


@pytest.mark.parametrize("name", [c for c, _ in C.RULES.values()])
def test_clone_has_no_path_into_the_first_sets_tree_and_parses(name):
    text = (BOUCHET / name).read_text()
    for ln in text.splitlines():
        if ln.lstrip().startswith("#") and not ln.startswith("#SBATCH"):
            continue
        assert "nightgen2" not in ln, (name, ln[:160])        # the first sealed set's tree $S/nightgen2 is never named by executable text
        assert "poolwide/STATUS.md" not in ln
    assert subprocess.run(["bash", "-n", str(BOUCHET / name)], capture_output=True).returncode == 0


def test_job_names_and_scripts_use_the_c2_prefix():
    gen, fin = (BOUCHET / "c2_gen.sbatch").read_text(), (BOUCHET / "c2_fin.sbatch").read_text()
    assert "--job-name=c2_gen" in gen and "--job-name=c2_fin" in fin
    assert re.search(r"c2_fin\.sbatch", fin) and re.search(r"c2_gen\.sbatch", fin) and "ng2_" not in re.sub(r"#.*", "", fin).replace("poolwide_ng2_manifest", "").replace("ng2_lib", "")
    lib = (BOUCHET / "c2_lib.sh").read_text()
    assert "PFX=c2" in lib and "$S/seal2/plan" in lib and "$S/seal2/ng" in lib
