"""Loopback OpenAPI bridge to a dedicated LibreOffice document folder."""
import hmac
import json
import os
import re
import sys
import tempfile
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(os.environ["OFFICE_FOLDER"]).resolve()
ROOT.mkdir(parents=True, exist_ok=True)
KEY = os.environ["OFFICE_KEY"]
if len(KEY) < 24:
    raise ValueError("Use a random OFFICE_KEY of at least 24 characters")
ns = {k: "urn:oasis:names:tc:opendocument:xmlns:" + k + ":1.0" for k in ("office", "text", "table", "manifest")}
for prefix, uri in ns.items():
    ET.register_namespace(prefix, uri)
def tag(name):
    prefix, local = name.split(":")
    return "{%s}%s" % (ns[prefix], local)

def document(name):
    if not isinstance(name, str) or not re.fullmatch(r'[\w -][\w .-]{0,100}\.(odt|ods)', name):
        raise ValueError("Use a plain .odt or .ods filename")
    path = ROOT / name
    if path.is_symlink():
        raise ValueError("Symbolic links are unsupported")
    return path

def write_file(name, lines=None, rows=None):
    dest = document(name)
    writer = dest.suffix == ".odt"
    if writer:
        if not isinstance(lines, str) or rows is not None:
            raise ValueError("Supply text for Writer")
    elif lines is not None or not isinstance(rows, list) or not rows or any(not isinstance(row, list) or not all(isinstance(v, (str, int, float)) and not isinstance(v,bool) for v in row) for row in rows):
        raise ValueError("Supply rows of text or numbers for Calc")
    mime = "application/vnd.oasis.opendocument." + ("text" if writer else "spreadsheet")
    root = ET.Element(tag("office:document-content"), {tag("office:version"): "1.2"})
    body = ET.SubElement(root, tag("office:body"))
    part = ET.SubElement(body, tag("office:text" if writer else "office:spreadsheet"))
    if writer:
        for line in lines.split("\n"):
            ET.SubElement(part, tag("text:p")).text = line
    else:
        table = ET.SubElement(part, tag("table:table"), {tag("table:name"): "Sheet1"})
        for row in rows:
            tr = ET.SubElement(table, tag("table:table-row"))
            for value in row:
                attrs = {tag("office:value-type"): "string"} if isinstance(value, str) else {tag("office:value-type"): "float", tag("office:value"): str(value)}
                cell = ET.SubElement(tr, tag("table:table-cell"), attrs)
                ET.SubElement(cell, tag("text:p")).text = str(value)
    manifest = ET.Element(tag("manifest:manifest"), {tag("manifest:version"): "1.2"})
    for path, kind in [("/", mime), ("content.xml", "text/xml")]:
        ET.SubElement(manifest, tag("manifest:file-entry"), {tag("manifest:full-path"): path, tag("manifest:media-type"): kind})
    with tempfile.NamedTemporaryFile(dir=ROOT) as tmp:
        with zipfile.ZipFile(tmp, "w") as archive:
            archive.writestr("mimetype", mime)
            archive.writestr("content.xml", ET.tostring(root, encoding="utf-8"))
            archive.writestr("META-INF/manifest.xml", ET.tostring(manifest, encoding="utf-8"))
        tmp.flush()
        os.link(tmp.name, dest)
    return {"created": name}

def preview(name):
    from defusedxml.ElementTree import fromstring
    with zipfile.ZipFile(document(name)) as z:
        if z.getinfo("content.xml").file_size > 4_000_000:
            raise ValueError("Document exceeds preview limit")
        root = fromstring(z.read("content.xml"))
    lines = ["".join(p.itertext()) for p in root.iter() if p.tag in (tag("text:p"), tag("text:h"))]
    return {"text_preview": "\n".join(lines)[:16000]}

string = {"type": "string"}
ops = {
    "list_documents": ("List Writer and Calc documents in the shared folder", {}),
    "preview_document": ("Read a plain text preview of an ODT or ODS", {"name": string}),
    "create_writer": ("Create a new LibreOffice Writer .odt file", {"name": string, "text": string}),
    "create_calc": ("Create a new LibreOffice Calc .ods file", {"name": string, "rows": {"type":"array","items":{"type":"array","items":{"oneOf":[string,{"type":"number"}]}}}}),
}
spec = {"openapi":"3.1.0","info":{"title":"LibreOffice","version":"1"},"paths":{}}
for op, (description, fields) in ops.items():
    spec["paths"]["/"+op] = {"post":{"operationId":op,"summary":description,"requestBody":{"content":{"application/json":{"schema":{"type":"object","properties":fields,"required":list(fields)}}}},"responses":{"200":{"description":"Result"}}}}

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, value):
        data = json.dumps(value).encode()
        self.send_response(code)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        self.reply(200, spec) if self.path == "/openapi.json" else self.reply(404, {})
    def do_POST(self):
        if not hmac.compare_digest(self.headers.get("Authorization",""), "Bearer "+KEY):
            return self.reply(401, {})
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0 <= size <= 128000:
                return self.reply(413, {})
            data = json.loads(self.rfile.read(size) or b"{}")
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object")
            op = self.path.lstrip("/")
            if op == "list_documents":
                result = {"files": sorted(p.name for p in ROOT.iterdir() if p.is_file() and not p.is_symlink() and p.suffix in (".odt",".ods"))}
            elif op == "preview_document":
                result = preview(data["name"])
            elif op in ("create_writer","create_calc"):
                name = data["name"]
                if document(name).suffix != (".odt" if op=="create_writer" else ".ods"):
                    raise ValueError("Incorrect extension")
                result = write_file(name, lines=data["text"]) if op=="create_writer" else write_file(name, rows=data["rows"])
            else:
                return self.reply(404,{})
            self.reply(200,result)
        except (ValueError, TypeError, OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as exc:
            self.reply(400,{"error": str(exc)})
if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(os.getenv("OFFICE_PORT", "8765"))), Handler).serve_forever()
