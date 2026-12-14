# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""SHA-256 freeze and verification must catch any change, addition or deletion."""
from mews.integrity import verify_sha256sums, write_sha256sums


def test_freeze_and_tamper(tmp_path):
    (tmp_path / "a.csv").write_text("x,y\n1,2\n")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.json").write_text("{}")
    fp = write_sha256sums(tmp_path)
    assert len(fp) == 64
    assert verify_sha256sums(tmp_path)[0]
    (tmp_path / "a.csv").write_text("x,y\n1,3\n")
    ok, problems = verify_sha256sums(tmp_path)
    assert not ok and any("changed" in p for p in problems)
    (tmp_path / "new.txt").write_text("extra")
    assert any("not listed" in p for p in verify_sha256sums(tmp_path)[1])


def test_confirmatory_is_blocked_without_preregistration(tmp_path):
    import pytest

    from mews.config import load_config
    from mews.pipeline import StageError, check_stage
    cfg = load_config()
    cfg["prereg"] = {"osf_url": ""}
    with pytest.raises(StageError):
        check_stage("confirmatory", cfg, tmp_path, synthetic=False)
    (tmp_path / "a.csv").write_text("1")
    write_sha256sums(tmp_path)
    cfg["prereg"] = {"osf_url": "https://osf.io/x", "data_snapshot_sha256": "0" * 64}
    with pytest.raises(StageError):
        check_stage("confirmatory", cfg, tmp_path, synthetic=False)
