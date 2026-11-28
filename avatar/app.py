"""Local webcam or portrait and recorded speech to a SadTalker MP4."""
import io
import os
import secrets
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_file
from PIL import Image, ImageOps

HOME = Path(os.getenv("STANDBY_AVATAR_HOME", Path(os.getenv("XDG_DATA_HOME",Path.home()/".local/share"))/"standby-ai/avatar")).resolve()
PORT = int(os.getenv("AVATAR_PORT","8771"))
TOKEN = secrets.token_hex(32)
LOCK = threading.Lock()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32*1024*1024

@app.before_request
def local():
    if request.host not in (f"localhost:{PORT}", f"127.0.0.1:{PORT}"):
        abort(403)

@app.get("/")
def page():
    return Path(__file__).with_name("index.html").read_text().replace("__TOKEN__",TOKEN)

def render(image, audio, dest, device):
    with tempfile.TemporaryDirectory(dir=dest.parent) as work:
        work = Path(work)
        with Image.open(image) as im:
            if im.format not in ("PNG","JPEG","WEBP") or im.width*im.height>20000000:
                raise ValueError("Use a JPG, PNG or WebP portrait under 20 megapixels.")
            portrait = ImageOps.exif_transpose(im).convert("RGB")
            portrait.thumbnail((1600,1600))
            portrait.save(work/"face.png")
        raw = work/"recording"
        raw.write_bytes(audio.read())
        subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe","-i",str(raw),
                        "-t","30","-vn","-ar","16000","-ac","1",str(work/"audio.wav")],check=True,timeout=60)
        root=HOME/"SadTalker"
        args=[sys.executable,str(root/"inference.py"),"--source_image",str(work/"face.png"),
              "--driven_audio",str(work/"audio.wav"),"--result_dir",str(work/"out"),"--size","256",
              "--batch_size","1","--preprocess","crop"]
        if device=="cpu":
            args.append("--cpu")
        else:
            import torch
            if not torch.cuda.is_available():
                raise ValueError("CUDA is unavailable. Launch the CPU environment or check your GPU installation.")
        subprocess.run(args,cwd=root,check=True,timeout=3600)
        outputs=list((work/"out").glob("*.mp4"))
        if len(outputs)!=1:
            raise ValueError("No animated face was produced. Try a front-facing, well-lit portrait.")
        os.replace(outputs[0],dest)

@app.post("/render")
def generate():
    if request.headers.get("X-Avatar-Key")!=TOKEN:
        abort(403)
    if not LOCK.acquire(False):
        return jsonify(error="An avatar is already rendering."),409
    try:
        output=HOME/"videos"
        output.mkdir(parents=True,exist_ok=True,mode=0o700)
        path=output/("avatar-"+secrets.token_hex(6)+".mp4")
        render(request.files["portrait"].stream,request.files["audio"].stream,path,app.config["DEVICE"])
        return send_file(path,as_attachment=True,download_name=path.name,mimetype="video/mp4")
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        app.logger.exception("Avatar generation failed")
        return jsonify(error=str(exc)),400
    finally:
        LOCK.release()

if __name__=="__main__":
    os.umask(0o077)
    device=sys.argv[1] if len(sys.argv)>1 else "cpu"
    if device not in ("cpu","cuda"): raise SystemExit("Choose cpu or cuda")
    app.config["DEVICE"]=device
    app.run("127.0.0.1",port=PORT,threaded=True)
