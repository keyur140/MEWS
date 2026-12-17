# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL, ORCID 0009-0008-5261-043X. Conducted independently; not an official Brunel University London project.
"""BENCHMARKS.md must be exactly what tools/benchmarks_table.py makes from the result tables."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_benchmarks_md_is_up_to_date():
    spec = importlib.util.spec_from_file_location("benchmarks_table", ROOT / "tools/benchmarks_table.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert (ROOT / "BENCHMARKS.md").read_text() == mod.build(), "run python tools/benchmarks_table.py"


def test_readme_registered_results_block_is_what_the_run_files_give(tmp_path):
    """Regenerating the README's registered-results block from the run files must change nothing."""
    import shutil
    import subprocess
    import sys
    copy = tmp_path / "README.md"
    shutil.copy(ROOT / "README.md", copy)
    subprocess.run([sys.executable, str(ROOT / "tools/readme_results.py"), "--readme", str(copy),
                    "--confirmatory", str(ROOT / "results/confirmatory_20261215")], check=True, capture_output=True)
    assert copy.read_text() == (ROOT / "README.md").read_text()
