# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Command line: python -m mews <command>

  fetch       download all open data into a new dated snapshot and freeze it with SHA-256
  verify      check a snapshot (default: latest) against its SHA256SUMS
  hash-code   print the SHA-256 fingerprint of all code and config (for the preregistration)
  llm-check   check the local AI models (Ollama) and print their file digests (for the preregistration)
  run         run the full analysis (default stage: exploratory)
  all         fetch, then run the exploratory stage
  verify-run  re-verify a finished run (three verification layers plus a SHA-256 check of every file)
  app         open the dashboard
"""
from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path

from .config import ROOT, load_config


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mews", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--only", nargs="*", help="only these sources")
    f.add_argument("--into", type=Path, help="add the --only sources to this existing snapshot (it is re-fingerprinted)")
    v = sub.add_parser("verify")
    v.add_argument("--snapshot", type=Path)
    sub.add_parser("hash-code")
    sub.add_parser("llm-check")
    vr = sub.add_parser("verify-run")
    vr.add_argument("run_dir", type=Path, nargs="?", help="run folder (default: the newest run)")
    for name in ("run", "all"):
        r = sub.add_parser(name)
        r.add_argument("--stage", choices=["exploratory", "confirmatory"], default=None)
        r.add_argument("--snapshot", type=Path)
        r.add_argument("--synthetic", action="store_true", help="pipeline test on SYNTHETIC data (not results)")
        r.add_argument("--fast", action="store_true", help="fewer refits/resamples for a quick check")
        r.add_argument("--no-bayes", action="store_true", help="skip the PyMC model")
        r.add_argument("--no-llm", action="store_true", help="run without the local AI (H5 is then not testable)")
        r.add_argument("--no-cap", action="store_true", help="robustness check: run without the 3x safety cap")
        r.add_argument("--cap-multiple", type=float, default=None, help="sensitivity check: use this cap level instead of 3")
    sub.add_parser("app")
    a = ap.parse_args(argv)
    cfg = load_config()

    if a.cmd in ("fetch", "all") and not getattr(a, "synthetic", False):
        from .data.sources import fetch_all
        from .integrity import write_sha256sums
        into = getattr(a, "into", None)
        if into is not None:
            if not getattr(a, "only", None):
                print("--into needs --only <sources>")
                return 1
            snap = into if into.is_absolute() else ROOT / into
            import json as _json
            old = _json.loads((snap / "fetch_log.json").read_text())
            log = fetch_all(cfg, snap, a.only, log_name="fetch_log_update.json")
            old["sources"].update(log["sources"])
            old.setdefault("updates", []).append({"utc": log["finished_utc"], "sources": a.only})
            (snap / "fetch_log.json").write_text(_json.dumps(old, indent=2))
            log = old
        else:
            snap = ROOT / "data" / "raw" / f"{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%M%SZ}"
            snap.mkdir(parents=True)
            log = fetch_all(cfg, snap, getattr(a, "only", None))
        fp = write_sha256sums(snap)
        failed = [k for k, e in log["sources"].items() if e["status"] != "ok"]
        print(f"\nSnapshot: {snap.relative_to(ROOT)}\nSnapshot fingerprint (SHA-256): {fp}")
        if failed:
            print(f"Sources that failed (see fetch_log.json, or drop files in data/manual/<source>/): {failed}")
        if a.cmd == "fetch":
            return 0
    if a.cmd == "verify":
        from .integrity import snapshot_fingerprint, verify_sha256sums
        from .pipeline import latest_snapshot
        snap = a.snapshot or latest_snapshot()
        if snap is None:
            print("no snapshot found")
            return 1
        ok, problems = verify_sha256sums(snap)
        print(f"{snap}: {'OK' if ok else 'FAILED'}  fingerprint {snapshot_fingerprint(snap) if ok else ''}")
        for p in problems:
            print("  ", p)
        return 0 if ok else 1
    if a.cmd == "hash-code":
        from .integrity import code_fingerprint
        fp, files = code_fingerprint()
        print(f"Code fingerprint (SHA-256): {fp}  ({len(files)} files)")
        return 0
    if a.cmd == "llm-check":
        from .llm import make_clients
        _, status = make_clients(cfg, None)
        pinned = cfg["prereg"].get("llm_model_digests") or {}
        for k, v in status.items():
            line = f"{k:6s} {v['model']:14s} " + (v["digest"] if v.get("available") else f"NOT AVAILABLE: {v.get('reason')}")
            if v.get("available") and pinned:
                line += "  (matches pinned)" if pinned.get(k) == v["digest"] else "  (DIFFERS from pinned)"
            print(line)
        if all(v.get("available") for v in status.values()):
            print("\nFor config/prereg_lock.yaml:\nllm_model_digests: {"
                  + ", ".join(f'{k}: "{v["digest"]}"' for k, v in status.items()) + "}")
            return 0
        return 1
    if a.cmd == "verify-run":
        from .verify import verify_finished_run
        rd = a.run_dir
        if rd is None:
            runs = sorted(p for p in (ROOT / "runs").glob("*") if (p / "manifest.json").exists())
            if not runs:
                print("no finished run found")
                return 1
            rd = runs[-1]
        res = verify_finished_run(rd.resolve(), cfg)
        for c in res["checks"]:
            mark = "skip" if c["passed"] is None else "pass" if c["passed"] else "FAIL"
            print(f"{c['id']:5s} {mark:4s}  {c['what']}\n             {c['detail']}")
        print(f"\n{'PASSED' if res['passed'] else 'FAILED'}: {res['n_run']} checks run, {res['n_failed']} failed, "
              f"{res['n_skipped']} skipped. Code same as when the run was made: {res['code_same_as_run']}."
              f"\nSaved: {res['written_to']}")
        return 0 if res["passed"] else 1
    if a.cmd in ("run", "all"):
        from .pipeline import run
        stage = a.stage or cfg["stage"]["default"]
        run(stage, a.snapshot, a.synthetic, a.fast, with_bayes=not a.no_bayes, use_llm=False if a.no_llm else None,
            no_cap=a.no_cap, cap_multiple=a.cap_multiple)
        return 0
    if a.cmd == "app":
        return subprocess.call([sys.executable, "-m", "streamlit", "run", str(ROOT / "app" / "streamlit_app.py")])
    return 1


if __name__ == "__main__":
    sys.exit(main())
