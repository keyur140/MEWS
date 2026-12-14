# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Run records: every run gets its own folder with a manifest, logs, outputs and their hashes."""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import platform
import subprocess
import sys
from importlib import metadata
from pathlib import Path

import yaml

from . import audit
from .config import ROOT
from .integrity import code_fingerprint, sha256_bytes, write_sha256sums

PACKAGES = ["numpy", "pandas", "scipy", "statsmodels", "lightgbm", "scikit-learn", "pymc", "arviz", "matplotlib",
            "reportlab", "streamlit", "plotly", "pdfplumber", "requests", "PyYAML", "Jinja2", "pycountry"]


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:  # noqa: BLE001
        return None


def environment() -> dict:
    pk = {}
    for p in PACKAGES:
        try:
            pk[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pk[p] = None
    return {"python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
            "processor": platform.processor(), "cpu_count": os.cpu_count(), "packages": pk,
            "git_commit": _git_commit(), "argv": sys.argv}


def load_authors() -> dict:
    with open(ROOT / "AUTHORS.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


class Run:
    def __init__(self, stage: str, cfg: dict, snapshot: Path | None, synthetic: bool = False, label: str = ""):
        ts = dt.datetime.now(dt.timezone.utc)
        tag = f"{ts:%Y%m%dT%H%M%SZ}_{stage}" + ("_SYNTHETIC" if synthetic else "") + (f"_{label}" if label else "")
        self.dir = ROOT / "runs" / tag
        for sub in ("tables", "figures", "reports", "models", "logs"):
            (self.dir / sub).mkdir(parents=True, exist_ok=True)
        self.id, self.stage, self.synthetic, self.started = tag, stage, synthetic, ts
        code_fp, code_files = code_fingerprint()
        cfg_text = json.dumps({k: v for k, v in cfg.items()}, sort_keys=True, default=str)
        self.manifest = {
            "run_id": tag, "stage": stage, "synthetic_data": synthetic,
            "started_utc": ts.isoformat(), "authors": load_authors(),
            "seed": cfg["project"]["seed"], "config_sha256": sha256_bytes(cfg_text.encode()),
            "code_sha256": code_fp, "code_files": code_files,
            "data_snapshot": str(snapshot.relative_to(ROOT)) if snapshot else None,
            "environment": environment(), "steps": [],
            "licence": {"code": "AGPL-3.0-only (commercial licence available from KP26 Research Lab)", "data_and_reports": "CC BY 4.0"},
        }
        if snapshot and (snapshot / "SHA256SUMS").exists():
            self.manifest["data_snapshot_sha256"] = sha256_bytes((snapshot / "SHA256SUMS").read_bytes())
        self._log = open(self.dir / "logs" / "run.log", "a", encoding="utf-8")
        audit.set_sink(self.dir / "logs" / "audit.jsonl")

    def log(self, msg: str):
        line = f"{dt.datetime.now(dt.timezone.utc):%H:%M:%S} {msg}"
        print(line, flush=True)
        if not self._log.closed:
            self._log.write(line + "\n")
            self._log.flush()

    def step(self, name: str, **info):
        self.manifest["steps"].append({"step": name, "utc": dt.datetime.now(dt.timezone.utc).isoformat(), **info})
        self.log(f"[step] {name}")

    def save_json(self, rel: str, obj):
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=2, default=_json_default), encoding="utf-8")
        return p

    def finish(self, summary: dict):
        self.manifest["finished_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        self.manifest["summary"] = summary
        self.manifest["audit_counts"] = audit.counts()
        self.manifest["diff_vs_previous"] = self._diff(summary)
        self.save_json("manifest.json", self.manifest)
        self._log.close()
        fp = write_sha256sums(self.dir)
        (self.dir / "RUN_FINGERPRINT.txt").write_text(fp + "\n", encoding="utf-8")
        index = ROOT / "runs" / "index.csv"
        new = not index.exists()
        with open(index, "a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["run_id", "stage", "synthetic", "started_utc", "data_snapshot_sha256", "code_sha256",
                            "outputs_fingerprint"])
            w.writerow([self.id, self.stage, self.synthetic, self.manifest["started_utc"],
                        self.manifest.get("data_snapshot_sha256", ""), self.manifest["code_sha256"], fp])
        return fp

    def _diff(self, summary: dict) -> dict:
        runs = sorted(p for p in (ROOT / "runs").glob(f"*_{self.stage}*") if p.is_dir() and p != self.dir
                      and (p / "manifest.json").exists() and ("SYNTHETIC" in p.name) == self.synthetic)
        if not runs:
            return {"previous_run": None}
        prev = json.loads((runs[-1] / "manifest.json").read_text(encoding="utf-8"))
        d = {"previous_run": prev["run_id"],
             "data_changed": prev.get("data_snapshot_sha256") != self.manifest.get("data_snapshot_sha256"),
             "code_changed": prev.get("code_sha256") != self.manifest["code_sha256"],
             "config_changed": prev.get("config_sha256") != self.manifest["config_sha256"]}
        pw, nw = prev.get("summary", {}).get("mean_wis_by_model", {}), summary.get("mean_wis_by_model", {})
        d["mean_wis_change_pct"] = {m: 100 * (nw[m] / pw[m] - 1) for m in nw if m in pw and pw[m]}
        pv, nv = prev.get("summary", {}).get("verdicts", {}), summary.get("verdicts", {})
        d["verdict_changes"] = {h: [pv[h].get("supported"), nv[h].get("supported")] for h in nv
                                if h in pv and pv[h].get("supported") != nv[h].get("supported")}
        return d


def _json_default(o):
    import numpy as np
    import pandas as pd
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (pd.Timestamp, dt.datetime, dt.date)):
        return o.isoformat()
    if isinstance(o, Path):
        return str(o)
    return str(o)
