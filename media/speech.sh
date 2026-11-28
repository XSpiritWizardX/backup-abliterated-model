#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for archive in *.tar.bz2; do
  [[ -d "${archive%.tar.bz2}" ]] || tar -xjf "$archive"
done
if [[ ! -x .venv/bin/python ]]; then python3.12 -m venv .venv; fi
.venv/bin/python -m pip install --disable-pip-version-check --no-index --find-links=wheels -r requirements.txt
export HF_HUB_OFFLINE=1
exec .venv/bin/python -m uvicorn audio_server:app --host 127.0.0.1 --port 8766
