# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Load and validate configuration files."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"


def load_yaml(name: str) -> dict[str, Any]:
    with open(CONFIG_DIR / name, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_config() -> dict[str, Any]:
    cfg = load_yaml("config.yaml")
    cfg["hypotheses"] = load_yaml("hypotheses.yaml")
    cfg["policy_events"] = load_yaml("policy_events.yaml")["events"]
    cfg["policy_options"] = load_yaml("policy_options.yaml")["drivers"]
    cfg["prereg"] = load_yaml("prereg_lock.yaml") or {}
    _validate(cfg)
    return cfg


def _validate(cfg: dict[str, Any]) -> None:
    ev = cfg["evaluation"]
    if ev["primary_horizon"] not in ev["horizons"]:
        raise ValueError("primary_horizon must be one of evaluation.horizons")
    qs = ev["quantiles"]
    if sorted(qs) != qs or any(not 0 < q < 1 for q in qs) or 0.5 not in qs:
        raise ValueError("quantiles must be sorted, inside (0, 1) and include 0.5")
    for name, c in cfg["corridors"].items():
        if c["kind"] not in {"sea", "land"}:
            raise ValueError(f"corridor {name}: kind must be sea or land")
