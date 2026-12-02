"""Loopback-only, turn-based voice chat for the Standby local stack."""
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
VOICES = {"alloy", "echo", "fable", "onyx", "nova", "shimmer"}
PERSONA = (
    "You are Christina, Dustin's local studio collaborator. You're a curious, "
    "kind and direct scientist with dry humor. Challenge unsupported assumptions "
    "without being mean. Answer for speech: short sentences, no Markdown, up to "
    "three sentences unless asked for more. Do not claim to be a real person."
)
WAIT = 120
CLIENT = build_opener(ProxyHandler({}))


class Failure(Exception):
    pass


def upstream(port, path, limit, payload=None, content_type="application/json"):
    if payload is not None and not isinstance(payload, bytes):
        payload = json.dumps(payload).encode()
    req = Request(f"http://127.0.0.1:{port}/v1/{path}", data=payload,
                  headers={"Content-Type": content_type, "Authorization": "Bearer local"})
    try:
        with CLIENT.open(req, timeout=WAIT) as res:
            data = res.read(limit + 1)
    except (URLError, TimeoutError, OSError) as exc:
        raise Failure(f"Local service on port {port} could not complete {path}. "
                      "Check that the model and speech services are running.") from exc
    if len(data) > limit:
        raise Failure("The local service response was too large.")
    return data


class Handler(BaseHTTPRequestHandler):
    def respond(self, code, data, content_type="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def allowed_host(self):
        return self.headers.get("Host") in {
            f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"
        }

    def do_GET(self):
        if not self.allowed_host():
            return self.respond(403, {"error": "Open this app on localhost."})
        files = {"/": ("index.html", "text/html; charset=utf-8"),
                 "/avatar.js": ("avatar.js", "text/javascript; charset=utf-8")}
        if self.path in files:
            path, mime = files[self.path]
            return self.respond(200, (ROOT / path).read_bytes(), mime)
        if self.path == "/models":
            try:
                data = json.loads(upstream(self.server.model_port, "models", 262144))
                return self.respond(200, {"models": [item["id"] for item in data["data"]]})
            except (Failure, ValueError, KeyError, TypeError):
                return self.respond(502, {"error": "Could not list models. Start Standby Chat, then reload."})
        return self.respond(404, {"error": "Not found."})

    def do_POST(self):
        allowed = self.allowed_host() and self.headers.get("Origin") == f"http://{self.headers.get('Host')}"
        if not allowed or self.headers.get("X-Standby-Avatar") != "1":
            return self.respond(403, {"error": "This is a local-only API."})
        if self.path not in {"/transcribe", "/chat", "/speak"}:
            return self.respond(404, {"error": "Not found."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            limit = 10_000_000 if self.path == "/transcribe" else 65_536
            if not 0 < length <= limit:
                return self.respond(413, {"error": "Request is empty or too large."})
            body = self.rfile.read(length)
            if self.path == "/transcribe":
                content_type = self.headers.get("Content-Type", "")
                if not content_type.startswith("multipart/form-data; boundary="):
                    raise ValueError()
                data = upstream(self.server.speech_port, "audio/transcriptions", 131072, body, content_type)
                return self.respond(200, {"text": json.loads(data)["text"]})
            data = json.loads(body)
            if self.path == "/speak":
                if data.get("voice") not in VOICES or not 0 < len(data.get("text", "")) <= 4000:
                    raise ValueError()
                audio = upstream(self.server.speech_port, "audio/speech", 12_000_000,
                                 {"input": data["text"], "voice": data["voice"], "response_format": "wav"})
                return self.respond(200, audio, "audio/wav")
            history = data["messages"]
            model = data["model"]
            if not isinstance(model, str) or not model or len(model) > 512 or not 1 <= len(history) <= 12:
                raise ValueError()
            if history[-1]["role"] != "user" or any(
                m["role"] not in {"user", "assistant"} or not isinstance(m["content"], str)
                or not 0 < len(m["content"]) <= 3000 for m in history
            ):
                raise ValueError()
            data = json.loads(upstream(self.server.model_port, "chat/completions", 524288,
                              {"model": model, "messages": [{"role": "system", "content": PERSONA}] + history,
                               "max_tokens": 350, "temperature": 0.6, "stream": False}))
            reply = data["choices"][0]["message"]["content"]
            if not reply or not isinstance(reply, str):
                raise Failure("The model returned no spoken reply. Try a non-reasoning model.")
            return self.respond(200, {"text": reply[:3000]})
        except Failure as exc:
            return self.respond(502, {"error": str(exc)})
        except (ValueError, KeyError, TypeError, AttributeError, IndexError):
            return self.respond(400, {"error": "Invalid request or local service response."})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port", type=int, default=8772)
    cli.add_argument("--model-port", type=int, default=os.getenv("MODEL_PORT", "8080"))
    cli.add_argument("--speech-port", type=int, default=8766)
    args = cli.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.model_port, server.speech_port = args.model_port, args.speech_port
        print(f"Open http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
