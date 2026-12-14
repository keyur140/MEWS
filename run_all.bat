@echo off
REM MEWS one-command run (Windows). Author: KEYUR SHAILESHKUMAR PATEL (ORCID https://orcid.org/0009-0008-5261-043X). SPDX-License-Identifier: AGPL-3.0-only
cd /d %~dp0
set PYTHONHASHSEED=0
set PYTHONPATH=%CD%\src
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt
python -m pytest -q tests
python -m mews fetch
python -m mews llm-check || echo Local AI not found: the run continues without it (H5 not testable). See README, Quick start.
python -m mews run --stage exploratory %*
python -m mews verify-run
python -m mews hash-code
echo Done. Open the dashboard with: .venv\Scripts\activate.bat ^&^& set PYTHONPATH=src ^&^& python -m mews app
