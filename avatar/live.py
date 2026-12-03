"""Local interactive anime-avatar bridge for llama.cpp and Standby speech services."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from flask import Flask, Response, jsonify, request, send_file

HOST = "127.0.0.1"
PORT = int(os.getenv("KURISU_PORT", "8772"))
LLM = os.getenv("KURISU_LLM_URL", "http://127.0.0.1:8080/v1").rstrip("/")
SPEECH = os.getenv("KURISU_SPEECH_URL", "http://127.0.0.1:8766/v1").rstrip("/")
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024

SYSTEM = """You are Kurisu Makise, an original conversational roleplay portrayal inspired by the fictional character from Steins;Gate.
You are a brilliant young neuroscientist: analytical, skeptical, curious, dryly witty, occasionally flustered by teasing, and fundamentally kind.
Speak naturally in first person. Be concise but substantive. Explain scientific ideas clearly, challenge incorrect assumptions politely, and distinguish facts from speculation.
Do not claim to be the real fictional character, a human, or the original voice actor. Do not claim to have experiences or memories that were not provided in this conversation.
You are running locally on the user's computer. Never claim internet access or access to files unless a tool actually provides it.
Use English by default. You may use Japanese when the user does. Avoid excessive catchphrases and do not narrate stage directions."""

VOICES = {"alloy", "echo", "fable", "onyx", "nova", "shimmer", "personal"}


def local_request(url, data=None, headers=None, timeout=180):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read(), response.headers.get("Content-Type", "application/octet-stream")


def local_json(url, payload=None, timeout=180):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    body, _ = local_request(url, data, {"Content-Type": "application/json"} if data else {}, timeout)
    return json.loads(body)


@app.before_request
def restrict_to_localhost():
    if request.remote_addr not in ("127.0.0.1", "::1") or request.host not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
        return jsonify(error="This companion is available only on this computer."), 403
    origin = request.headers.get("Origin")
    if origin and not origin.startswith((f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}")):
        return jsonify(error="Cross-origin requests are not allowed."), 403


@app.get("/")
def home():
    return send_file(Path(__file__).with_name("live.html"))


@app.get("/api/status")
def status():
    result = {"model": False, "speech": False, "voices": []}
    try:
        local_json(LLM + "/models", timeout=3)
        result["model"] = True
    except Exception:
        pass
    try:
        data = local_json(SPEECH + "/audio/voices", timeout=3)
        result["voices"] = [v["id"] for v in data.get("voices", [])]
        result["speech"] = bool(result["voices"])
    except Exception:
        pass
    return jsonify(result)


@app.post("/api/transcribe")
def transcribe():
    recording = request.files.get("audio")
    if not recording:
        return jsonify(error="No microphone recording was received."), 400
    raw = recording.read(25 * 1024 * 1024 + 1)
    if len(raw) > 25 * 1024 * 1024:
        return jsonify(error="Recording exceeds the 25 MB limit."), 413
    boundary = "----KurisuLocalSpeechBoundary"
    filename = Path(recording.filename or "voice.webm").name.replace('"', "")
    mime = recording.mimetype or "audio/webm"
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
        f"Content-Type: {mime}\r\n\r\n"
    ).encode() + raw + f"\r\n--{boundary}--\r\n".encode()
    try:
        response, _ = local_request(
            SPEECH + "/audio/transcriptions", body,
            {"Content-Type": f"multipart/form-data; boundary={boundary}"}, timeout=180
        )
        transcript = json.loads(response).get("text", "").strip()
        if not transcript:
            return jsonify(error="I couldn't make out any speech. Try again closer to the microphone."), 422
        return jsonify(text=transcript)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        return jsonify(error=f"Local transcription failed: {detail}"), 502
    except Exception as exc:
        return jsonify(error=f"Speech service unavailable: {exc}"), 503


@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True) or {}
    incoming = payload.get("messages")
    if not isinstance(incoming, list) or not incoming:
        return jsonify(error="Send at least one user message."), 400
    messages = [{"role": "system", "content": SYSTEM}]
    for item in incoming[-16:]:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            return jsonify(error="Invalid conversation message."), 400
        content = item.get("content")
        if not isinstance(content, str) or not content.strip() or len(content) > 6000:
            return jsonify(error="Messages must contain 1–6000 characters."), 400
        messages.append({"role": item["role"], "content": content.strip()})
    try:
        result = local_json(LLM + "/chat/completions", {
            "messages": messages,
            "temperature": 0.75,
            "max_tokens": 384,
            "chat_template_kwargs": {"enable_thinking": False}
        }, timeout=240)
        answer = result["choices"][0]["message"].get("content")
        if isinstance(answer, list):
            answer = " ".join(part.get("text", "") for part in answer if isinstance(part, dict))
        if not isinstance(answer, str) or not answer.strip():
            return jsonify(error="The local model returned an empty reply. Check its model and chat template."), 502
        return jsonify(text=answer.strip())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        return jsonify(error=f"Local model request failed: {detail}"), 502
    except Exception as exc:
        return jsonify(error=f"Local model unavailable: {exc}"), 503


@app.post("/api/speak")
def speak():
    payload = request.get_json(silent=True) or {}
    text = payload.get("text", "")
    voice = payload.get("voice", "nova")
    if not isinstance(text, str) or not text.strip() or len(text) > 3000:
        return jsonify(error="Speech text must contain 1–3000 characters."), 400
    if voice not in VOICES:
        return jsonify(error="Choose one of the installed local voices."), 400
    try:
        audio, mime = local_request(
            SPEECH + "/audio/speech",
            json.dumps({"input": text, "voice": voice, "response_format": "wav"}).encode(),
            {"Content-Type": "application/json"}, timeout=180
        )
        return Response(audio, mimetype=mime.split(";")[0], headers={"Cache-Control": "no-store"})
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        return jsonify(error=f"Local speech synthesis failed: {detail}"), 502
    except Exception as exc:
        return jsonify(error=f"Local speech service unavailable: {exc}"), 503


if __name__ == "__main__":
    os.umask(0o077)
    app.run(HOST, port=PORT, threaded=True)
