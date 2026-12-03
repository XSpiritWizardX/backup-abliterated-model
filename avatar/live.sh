#!/usr/bin/env bash
set -euo pipefail
repo_root="$(cd "$(dirname "$0")/.." && pwd)"
python="\${AVATAR_PYTHON:-$HOME/.local/share/standby-ai/avatar/env-cpu/bin/python}"
if [[ ! -x "$python" ]]; then
  python="$(command -v python3)"
fi
if ! "$python" -c 'import flask' >/dev/null 2>&1; then
  echo "Flask is missing from $python. Install it with: $python -m pip install flask" >&2
  exit 1
fi
echo "Kurisu Live: http://127.0.0.1:\${KURISU_PORT:-8772}"
echo "Requires llama-server on \${KURISU_LLM_URL:-http://127.0.0.1:8080/v1}"
echo "Requires local speech service on \${KURISU_SPEECH_URL:-http://127.0.0.1:8766/v1}"
exec "$python" "$repo_root/avatar/live.py"
