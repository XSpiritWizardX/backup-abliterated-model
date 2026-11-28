"""English speech services for the localhost Standby Chat installation."""
import io
import os
from functools import lru_cache
from pathlib import Path
import subprocess
from threading import Lock

import numpy as np
import sherpa_onnx as so
import soundfile as sf
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response
from faster_whisper import WhisperModel
from pydantic import BaseModel, Field

root = Path(__file__).resolve().parent
voices = {"alloy": 0, "echo": 1, "fable": 3, "onyx": 6, "nova": 7, "shimmer": 10}
private = Path(os.environ.get("XDG_DATA_HOME", Path.home()/".local/share"))/"standby-ai"/"voice"
app = FastAPI()
lock = Lock()

@lru_cache(maxsize=1)
def recognizer():
    return WhisperModel(str(root/"whisper"), device="cpu", compute_type="int8", cpu_threads=4)

@lru_cache(maxsize=2)
def synthesizer(clone):
    lexicon = str(root/"lexicon-en-us.txt")
    if clone:
        d = root/"sherpa-onnx-zipvoice-distill-int8-zh-en-emilia"
        model = so.OfflineTtsZipvoiceModelConfig(tokens=str(d/"tokens.txt"), encoder=str(d/"encoder.int8.onnx"), decoder=str(d/"decoder.int8.onnx"), vocoder=str(root/"vocos_24khz.onnx"), lexicon=str(d/"lexicon.txt")+","+lexicon)
        kwargs = {"zipvoice": model}
    else:
        d = root/"kokoro-en-v0_19"
        kwargs = {"kokoro": so.OfflineTtsKokoroModelConfig(model=str(d/"model.onnx"), voices=str(d/"voices.bin"), tokens=str(d/"tokens.txt"), lexicon=lexicon)}
    config = so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(**kwargs, provider="cpu", num_threads=4))
    if not config.validate():
        raise RuntimeError("Missing or invalid local speech model files")
    return so.OfflineTts(config)

class Speech(BaseModel):
    input: str = Field(min_length=1, max_length=12000)
    voice: str = "alloy"
    response_format: str = "mp3"

@app.get("/v1/audio/voices")
def voice_list():
    names = list(voices)
    if (private/"reference.wav").is_file() and (private/"transcript.txt").is_file():
        names.append("personal")
    return {"voices":[{"id": n, "name": n} for n in names]}

@app.post("/v1/audio/transcriptions")
def transcribe(file: UploadFile = File(...)):
    with lock:
        data = file.file.read(25_000_001)
        if len(data)>25_000_000:
            raise HTTPException(413,"Maximum recording size is 25 MB")
        try:
            parts, _ = recognizer().transcribe(io.BytesIO(data), language="en", vad_filter=False)
            return {"text":" ".join(s.text.strip() for s in parts).strip()}
        except (ValueError, EOFError) as exc:
            raise HTTPException(400,"Unreadable audio") from exc

@app.post("/v1/audio/speech")
def speech(req: Speech):
    clone = req.voice == "personal"
    if req.voice not in voices and not clone:
        raise HTTPException(400,"Unknown voice")
    if req.response_format not in ("mp3","wav"):
        raise HTTPException(400,"Choose mp3 or wav")
    with lock:
        cfg = so.GenerationConfig()
        if clone:
            try:
                ref, rate = sf.read(private/"reference.wav", dtype="float32", always_2d=True)
                transcript = (private/"transcript.txt").read_text().strip()
            except (OSError, RuntimeError) as exc:
                raise HTTPException(400,"Set up a personal voice first") from exc
            if not 3 <= len(ref)/rate <= 30 or not transcript:
                raise HTTPException(400,"Use a 3–30 second clip and matching transcript")
            cfg.reference_audio = np.ascontiguousarray(ref.mean(axis=1))
            cfg.reference_sample_rate = rate
            cfg.reference_text = transcript
            cfg.num_steps = 4
        else:
            cfg.sid = voices[req.voice]
        audio = synthesizer(clone).generate(req.input, cfg)
        if not len(audio.samples):
            raise HTTPException(422,"No speech was generated")
        buf = io.BytesIO()
        sf.write(buf, audio.samples, audio.sample_rate, format="WAV", subtype="PCM_16")
    data = buf.getvalue()
    if req.response_format == "wav":
        return Response(data,media_type="audio/wav")
    mp3 = subprocess.run(["ffmpeg","-v","error","-i","pipe:0","-f","mp3","pipe:1"],input=data,capture_output=True,check=True)
    return Response(mp3.stdout,media_type="audio/mpeg")
