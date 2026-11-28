#!/usr/bin/env bash
# Usage: bash start.sh /path/to/models /path/to/llama-server
set -euo pipefail
cd "$(dirname "$0")"
models=$(realpath "${1:?Supply the absolute model directory}")
server=$(realpath "${2:?Supply the absolute llama-server executable}")
state=${XDG_DATA_HOME:-$HOME/.local/share}/standby-ai
umask 077
mkdir -p "$state"/{documents,webui}
python3 -c 'import defusedxml'
engine=${ENGINE:-podman}
image=localhost/standby-openwebui:v0.13.5
"$engine" image exists "$image" 2>/dev/null || "$engine" image inspect "$image" >/dev/null 2>&1 || "$engine" load -i openwebui-linux-amd64.tar.gz
chat_port=${CHAT_PORT:-3000}
model_port=${MODEL_PORT:-8080}
export OFFICE_PORT=${OFFICE_PORT:-8765}
for port in "$chat_port" "$model_port" "$OFFICE_PORT"; do
  python3 -c 'import socket,sys; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(("127.0.0.1",int(sys.argv[1])))' "$port"
done
export OFFICE_FOLDER="$state/documents"
if [[ ! -s "$state/office.key" ]]; then python3 -c 'import secrets; print(secrets.token_hex(32))' > "$state/office.key"; fi
export OFFICE_KEY="$(cat "$state/office.key")"
export TOOL_SERVER_CONNECTIONS="$(python3 -c 'import json, os; print(json.dumps([{"type":"openapi","url":"http://127.0.0.1:"+os.environ["OFFICE_PORT"],"key":os.environ["OFFICE_KEY"],"auth_type":"bearer","config":{"enable":True},"info":{"id":"libreoffice","name":"LibreOffice"}}]))')"
if [[ -z ${LLAMA_ARG_MODELS_PRESET+x} && -s "$state/cpu-profile/profile.ini" ]]; then
  export LLAMA_ARG_MODELS_PRESET="$state/cpu-profile/profile.ini"
fi
python3 office.py &
office_pid=$!
"$server" --models-dir "$models" --models-max 1 --jinja --ctx-size 4096 --host 127.0.0.1 --port "$model_port" &
model_pid=$!
cleanup() {
  "$engine" stop --time 3 standby-chat >/dev/null 2>&1 || true
  kill "$office_pid" "$model_pid" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM
echo "Chat: http://127.0.0.1:$chat_port   Office files: $OFFICE_FOLDER"
"$engine" run --rm --pull=never --name standby-chat --network host \
  -e HOST=127.0.0.1 -e PORT="$chat_port" -e OFFLINE_MODE=true -e ENABLE_OLLAMA_API=false \
  -e OPENAI_API_BASE_URL=http://127.0.0.1:"$model_port"/v1 -e OPENAI_API_KEY=local \
  -e ENABLE_VERSION_UPDATE_CHECK=false -e TOOL_SERVER_CONNECTIONS \
  -v "$state/webui:/app/backend/data" "$image"
