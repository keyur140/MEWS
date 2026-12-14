#!/usr/bin/env bash
# MEWS one-command run (macOS / Linux). Author: KEYUR SHAILESHKUMAR PATEL (ORCID https://orcid.org/0009-0008-5261-043X). SPDX-License-Identifier: AGPL-3.0-only
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONHASHSEED=0 PYTHONPATH="$PWD/src"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
pip install -q -r requirements.txt
python -m pytest -q tests
python -m mews fetch
python -m mews llm-check || echo "Local AI not found: the run continues without it (H5 not testable). See README, Quick start."
python -m mews run --stage exploratory "$@"
python -m mews verify-run
python -m mews hash-code
echo "Done. Open the dashboard with:  source .venv/bin/activate && PYTHONPATH=src python -m mews app"
