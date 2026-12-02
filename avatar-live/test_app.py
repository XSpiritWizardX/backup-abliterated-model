"""HTTP smoke tests with stubbed model and audio services."""
import io
import json
import threading
import unittest
import wave
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app import Handler, PERSONA


def sample():
    stream = io.BytesIO()
    with wave.open(stream, "wb") as out:
        out.setparams((1, 2, 8000, 0, "NONE", ""))
        out.writeframes(b"\x00\x00" * 800)
    return stream.getvalue()


class Stub(BaseHTTPRequestHandler):
    def do_GET(self):
        assert self.path == "/v1/models", self.path
        self.reply({"data": [{"id": "test-model"}]})

    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path.endswith("/transcriptions"):
            assert b'name="file"' in raw
            return self.reply({"text": "Test message"})
        data = json.loads(raw)
        if self.path.endswith("/completions"):
            assert data["messages"][0] == {"role": "system", "content": PERSONA}
            assert data["messages"][-1]["content"] == "Test message"
            return self.reply({"choices": [{"message": {"content": "An excellent hypothesis."}}]})
        if self.path.endswith("/speech"):
            assert data["response_format"] == "wav"
            return self.reply(sample())
        raise AssertionError(self.path)

    def reply(self, body):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())


class LocalAvatarTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stub = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        cls.web = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.web.model_port = cls.web.speech_port = cls.stub.server_port
        for server in (cls.stub, cls.web):
            threading.Thread(target=server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        for server in (cls.web, cls.stub):
            server.shutdown()
            server.server_close()

    def send(self, method, path, payload=None, headers=None):
        conn = HTTPConnection("127.0.0.1", self.web.server_port, timeout=5)
        request_headers = {"Origin": f"http://127.0.0.1:{self.web.server_port}",
                           "X-Standby-Avatar": "1", "Content-Type": "application/json"}
        request_headers.update(headers or {})
        if isinstance(payload, dict):
            payload = json.dumps(payload)
        try:
            conn.request(method, path, payload, request_headers)
            res = conn.getresponse()
            return res.status, res.read()
        finally:
            conn.close()

    def test_voice_turn(self):
        code, html = self.send("GET", "/")
        self.assertEqual(code, 200)
        self.assertIn(b'id="mouth"', html)
        self.assertEqual(self.send("GET", "/avatar.js")[0], 200)
        code, models = self.send("GET", "/models")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(models), {"models": ["test-model"]})
        body = b'--b\r\nContent-Disposition: form-data; name="file"; filename="test.wav"\r\n\r\ncontent\r\n--b--\r\n'
        code, words = self.send("POST", "/transcribe", body,
                                {"Content-Type": "multipart/form-data; boundary=b"})
        self.assertEqual(code, 200)
        code, reply = self.send("POST", "/chat", {
            "model": "test-model", "messages": [{"role": "user", "content": json.loads(words)["text"]}]
        })
        self.assertEqual(code, 200)
        code, wav = self.send("POST", "/speak", {"voice": "shimmer", "text": json.loads(reply)["text"]})
        self.assertEqual(code, 200)
        self.assertTrue(wav.startswith(b"RIFF"))

    def test_request_boundaries(self):
        self.assertEqual(self.send("POST", "/chat", {}, {"Origin": "http://other.invalid"})[0], 403)
        self.assertEqual(self.send("GET", "/", headers={"Host": "not-local.invalid"})[0], 403)
        self.assertEqual(self.send("POST", "/speak", {"voice": "personal", "text": "Hi"})[0], 400)
        self.assertEqual(self.send("POST", "/chat", {"model": "m", "messages": [{"role": "system", "content": "x"}]})[0], 400)


if __name__ == "__main__":
    unittest.main()
