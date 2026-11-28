"""End-to-end check against a running control center and local model."""
import base64
import io
import json
import os
import re
import time
import urllib.request
import zipfile
from xml.etree.ElementTree import fromstring
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas

base="http://127.0.0.1:"+os.getenv("CONTROL_PORT","8770")
def get(path):
    return urllib.request.urlopen(base+path).read()
token=re.search(rb"'X-Control-Key':'([a-f0-9]+)'",get("/"))[1].decode()
model=json.loads(get("/models"))[0]
def fixture(name,total,scan):
    stream=io.BytesIO()
    caption=f"Grand Total: USD {total}"
    if scan:
        im=Image.new("RGB",(1000,500),"white")
        draw=ImageDraw.Draw(im)
        font=ImageFont.truetype("DejaVuSans.ttf",38)
        draw.text((40,50),name,fill="black",font=font)
        draw.text((40,150),caption,fill="black",font=font)
        im.save(stream,"PDF",resolution=120)
    else:
        doc=canvas.Canvas(stream)
        doc.drawString(60,740,name)
        doc.drawString(60,700,caption)
        doc.save()
    return {"name":name+".pdf","data":base64.b64encode(stream.getvalue()).decode()}
def submit(mode,files):
    request=urllib.request.Request(base+"/runs",json.dumps(dict(mode=mode,files=files,model=model,budget="500",question="What is the total?")).encode(),{"Content-Type":"application/json","X-Control-Key":token})
    job=json.load(urllib.request.urlopen(request))["id"]
    for _ in range(300):
        s=json.loads(get("/runs/"+job+"/status.json"))
        if s["status"]=="failed": raise RuntimeError(s)
        if s["status"]=="complete": return s,get("/runs/"+job+"/"+s["file"])
        time.sleep(2)
    raise TimeoutError(job)
a=fixture("North Supply","450.00",False)
b=fixture("South Supply","520.00",True)
s,out=submit("quotes",[a,b])
print(s,flush=True)
table=fromstring(zipfile.ZipFile(io.BytesIO(out)).read("content.xml"))
assert "North Supply.pdf at $450.00" in s["result"] and "Review unresolved" not in s["result"]
assert "Over budget" in list(table.itertext())
s,out=submit("brief",[a])
assert b"450" in out and b"North Supply.pdf, page 1" in out
print(out.decode(),flush=True)
