# MEWS global extension (not part of the preregistered 6-route study)
# Author: KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Global EXPLORATORY run: the 6 preregistered routes plus the new routes that have official monthly
data in 2014-2018. Targets from 2019-01 onward stay hidden exactly as in the preregistered study.

It reuses the unchanged MEWS pipeline (src/mews) and only (1) adds routes to the configuration in
memory, (2) adds Mexico's monthly series to the target table, (3) labels the run 'global'.
The preregistered code and its fingerprint are not touched. Results are exploratory only.

  python global/run_global_exploratory.py build-snapshot BASE_SNAPSHOT MEXICO_FILES_DIR NEW_SNAPSHOT
  python global/run_global_exploratory.py run NEW_SNAPSHOT [--cap-multiple N] [--no-cap]
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import sys
from pathlib import Path

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from mews import config as mconfig  # noqa: E402
from mews import pipeline  # noqa: E402
from mews.data import harmonise as mh  # noqa: E402
from mews.data import sources as msrc  # noqa: E402
from mews.integrity import write_sha256sums  # noqa: E402
from mews_global.parsers import parse_mexico_upm  # noqa: E402

EXTRA = yaml.safe_load((HERE / "config" / "exploratory_routes.yaml").read_text(encoding="utf-8"))["corridors"]
_load = mconfig.load_config


def load_config_global() -> dict:
    cfg = _load()
    cfg["corridors"].update(EXTRA)
    for c in EXTRA:  # exploratory H1-style comparison for the added routes (not preregistered tests)
        cfg["hypotheses"]["H1"]["tests"].append({"id": f"H1_{c}", "corridor": c, "model": "ensemble",
                                                 "benchmark": "seasonal_naive", "test": "dm_hln", "side": "less"})
    cfg["global_exploratory"] = {"added_routes": sorted(EXTRA), "note": "exploratory only; not the preregistered study"}
    return cfg


def harmonise_global(snapshot: Path, cfg, out_dir: Path) -> dict:
    rep = mh.harmonise(snapshot, cfg, out_dir)
    lock_year = int(str(cfg["holdout"]["start"])[:4])
    mx, problems = parse_mexico_upm(snapshot / "mexico_upm", last_year=lock_year - 1)
    for p in problems:
        rep.setdefault("issues", []).append({"source": "mexico_upm", "severity": "warning", "message": p})
    if not mx.empty:
        mx.insert(0, "corridor", "MEXICO_SOUTHERN")
        t = pd.concat([pd.read_csv(out_dir / "targets.csv", parse_dates=["month"]), mx], ignore_index=True)
        t.to_csv(out_dir / "targets.csv", index=False)
    return rep


def build_snapshot(base: Path, mexico: Path, new: Path) -> None:
    shutil.copytree(base, new)
    (new / "SHA256SUMS").unlink()
    cfg = load_config_global()
    lock_year = int(str(cfg["holdout"]["start"])[:4])
    (new / "mexico_upm").mkdir()
    for p in sorted(mexico.glob("upm_*")):
        if int(p.name.split("_")[1]) < lock_year:  # locked years are not even copied
            shutil.copy(p, new / "mexico_upm" / p.name)
    # weather for the added routes from the same source as the base snapshot (NASA POWER)
    src = json.loads((new / "weather" / "weather_source.json").read_text())
    assert src["source"] == ["NASA POWER (MERRA-2 reanalysis)"], "base snapshot weather is not NASA POWER"
    last = pd.Timestamp(json.loads((new / "weather" / "CENTRAL_MED_0.json").read_text())["daily"]["time"][-1]).date()
    n = 0
    for c, v in EXTRA.items():
        for i, (lat, lon) in enumerate(v["weather_points"]):
            js = msrc._nasa_power_point(cfg, lat, lon, int(cfg.get("weather", {}).get("first_year", 2009)), last)
            (new / "weather" / f"{c}_{i}.json").write_text(json.dumps(js), encoding="utf-8")
            n += 1
    src["points"] += n
    (new / "weather" / "weather_source.json").write_text(json.dumps(src, indent=1), encoding="utf-8")
    (new / "global_snapshot_note.json").write_text(json.dumps({
        "made_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "base_snapshot": base.name,
        "added": ["mexico_upm (table 3.1.1, years before %d only)" % lock_year, f"{n} NASA POWER weather points"]}, indent=1))
    print("snapshot fingerprint (SHA-256):", write_sha256sums(new))


def main(argv: list[str]) -> int:
    if argv and argv[0] == "build-snapshot":
        build_snapshot(Path(argv[1]).resolve(), Path(argv[2]).resolve(), Path(argv[3]).resolve())
        return 0
    if argv and argv[0] == "run":
        pipeline.load_config = load_config_global
        pipeline.harmonise = harmonise_global
        _Run = pipeline.Run
        pipeline.Run = lambda stage, cfg, snap, synthetic, label="": _Run(stage, cfg, snap, synthetic, "_".join(x for x in ("global", label) if x))
        cap = float(argv[argv.index("--cap-multiple") + 1]) if "--cap-multiple" in argv else None
        out = pipeline.run(stage="exploratory", snapshot=Path(argv[1]).resolve(), use_llm=False,
                           no_cap="--no-cap" in argv, cap_multiple=cap)
        print("run folder:", out)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
