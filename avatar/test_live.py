"""Unit tests for the local Kurisu companion API."""
import json
import unittest
from unittest.mock import patch

import live


class KurisuLiveTests(unittest.TestCase):
    def setUp(self):
        self.client = live.app.test_client()

    def test_page_is_served(self):
        response = self.client.get("/", base_url=f"http://127.0.0.1:{live.PORT}")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Kurisu Live", response.data)

    def test_avatar_page_exposes_calibrated_animation_controls(self):
        response = self.client.get("/", base_url=f"http://127.0.0.1:{live.PORT}")
        page = response.get_data(as_text=True)
        for feature in ("leftEye", "rightEye", "resetRig", "curious", "skeptical", "nextBlink"):
            self.assertIn(feature, page)

    @patch("live.local_json")
    def test_status_reports_local_services(self, local_json):
        local_json.side_effect = [
            {"data": [{"id": "qwen"}]},
            {"voices": [{"id": "nova"}, {"id": "fable"}]},
        ]
        response = self.client.get("/api/status", base_url=f"http://127.0.0.1:{live.PORT}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {
            "model": True, "speech": True, "voices": ["nova", "fable"]
        })

    @patch("live.local_json")
    def test_chat_uses_kurisu_system_prompt_and_returns_reply(self, local_json):
        local_json.return_value = {
            "choices": [{"message": {"content": "That is an interesting hypothesis."}}]
        }
        response = self.client.post("/api/chat", base_url=f"http://127.0.0.1:{live.PORT}", json={
            "messages": [{"role": "user", "content": "Explain time dilation."}]
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["text"], "That is an interesting hypothesis.")
        sent = local_json.call_args.args[1]["messages"]
        self.assertEqual(sent[0]["role"], "system")
        self.assertIn("Kurisu Makise", sent[0]["content"])

    @patch("live.local_request")
    def test_transcription_proxies_audio_to_local_whisper(self, local_request):
        local_request.return_value = (json.dumps({"text": "Hello Kurisu"}).encode(), "application/json")
        response = self.client.post(
            "/api/transcribe",
            base_url=f"http://127.0.0.1:{live.PORT}",
            data={"audio": ( __import__("io").BytesIO(b"fake-audio"), "voice.webm", "audio/webm")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["text"], "Hello Kurisu")
        self.assertIn("/audio/transcriptions", local_request.call_args.args[0])

    @patch("live.local_request")
    def test_speech_returns_local_wav(self, local_request):
        local_request.return_value = (b"RIFF-test-wav", "audio/wav")
        response = self.client.post("/api/speak", base_url=f"http://127.0.0.1:{live.PORT}", json={"text": "Hello.", "voice": "nova"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, b"RIFF-test-wav")
        self.assertEqual(response.mimetype, "audio/wav")

    def test_invalid_voice_is_rejected(self):
        response = self.client.post("/api/speak", base_url=f"http://127.0.0.1:{live.PORT}", json={"text": "Hello.", "voice": "unknown"})
        self.assertEqual(response.status_code, 400)

    def test_nonlocal_host_is_rejected(self):
        response = self.client.get("/", base_url=f"http://127.0.0.1:{live.PORT}", headers={"Host": "example.com"})
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
