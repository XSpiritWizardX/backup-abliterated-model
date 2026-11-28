"""Render one short clip and verify both moving frames and an audio stream."""
import io
import json
import re
import subprocess

from app import app, HOME, PORT

def main():
    root=HOME/"SadTalker"/"examples"
    sample=subprocess.check_output(["ffmpeg","-v","error","-i",str(root/"driven_audio/RD_Radio31_000.wav"),"-t","1.2","-f","wav","pipe:1"])
    app.config.update(DEVICE="cpu",TESTING=True)
    with app.test_client() as client:
        base=f"http://127.0.0.1:{PORT}"
        page=client.get("/",base_url=base)
        key=re.search(rb"'X-Avatar-Key':'([a-f0-9]+)'",page.data)[1].decode()
        with (root/"source_image/art_0.png").open("rb") as portrait:
            res=client.post("/render",base_url=base,headers={"X-Avatar-Key":key},
                            data={"portrait":(portrait,"portrait.png"),"audio":(io.BytesIO(sample),"voice.wav")})
            assert res.status_code==200,res.get_data(as_text=True) if res.status_code!=200 else ""
        name=res.headers["Content-Disposition"].split("filename=")[1].strip('"')
        path=HOME/"videos"/name
        streams=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(path)]))["streams"]
        assert {s["codec_type"] for s in streams}=={"audio","video"}
        checks=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-an","-f","framemd5","-"],text=True)
        frames=[line.rsplit(",",1)[1].strip() for line in checks.splitlines() if not line.startswith("#")]
        assert len(set(frames))>=5
        print(f"MP4 verified: {len(frames)} frames, {len(set(frames))} distinct; audio and video streams.",flush=True)
if __name__=="__main__":
    main()
