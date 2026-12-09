"""Recover selected SETP MIGO captures from the preserved CDX index."""
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "archive"
OUT.mkdir(exist_ok=True)
rows = json.loads((ROOT / "research/setpmigo/cdx.json").read_text(encoding="utf-8"))
manifest = []
for key, timestamp, original, mime, status, digest, length in rows[1:]:
    path = urlsplit(original).path
    selected = (
        re.fullmatch(r"/ruta-\d+-ant-ruta-\d+(?:-\d+)?/", path)
        or path in ("/", "/paraderos/", "/operadores/", "/feed/", "/wp-json/", "/wp-json/wp/v2/pages/286")
        or (mime.startswith("image/") and path.startswith("/wp-content/uploads/2024/07/"))
    )
    if not selected or not timestamp.startswith("2024") or status != "200":
        continue
    name = path.strip("/").replace("/", "__") or "homepage"
    if mime == "text/html":
        name += ".html"
    elif mime == "application/json":
        name += ".json"
    elif mime == "application/rss+xml":
        name += ".xml"
    name = timestamp + "_" + name
    archive_url = f"https://web.archive.org/web/{timestamp}id_/{original}"
    record = {"original": original, "archive_url": archive_url, "expected_mime": mime}
    for attempt in range(2):
        try:
            request = Request(archive_url, headers={"User-Agent": "ColombiaTransit-Neiva-Research/1.0"})
            with urlopen(request, timeout=30) as response:
                actual = response.headers.get_content_type()
                if urlsplit(response.geturl()).hostname != "web.archive.org":
                    raise ValueError("Unexpected redirect outside the archive")
                if not (actual == mime or mime == "application/rss+xml" and actual in ("application/xml", "text/xml")):
                    raise ValueError(f"Unexpected content type: {actual}")
                data = response.read(25 * 1024 * 1024 + 1)
                if not data or len(data) > 25 * 1024 * 1024:
                    raise ValueError("Empty or oversized response")
                if mime == "application/json":
                    json.loads(data)
                (OUT / name).write_bytes(data)
                record.update(file=name, sha256=hashlib.sha256(data).hexdigest(),
                              bytes=len(data), resolved_url=response.geturl(), status="downloaded")
            break
        except Exception as exc:
            record.update(status="failed", error=str(exc))
            if attempt == 0:
                time.sleep(5)
    if record["status"] == "downloaded":
        record.pop("error", None)
    manifest.append(record)
    print(record["status"], original, flush=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    time.sleep(1)
print(f"Downloaded {sum(x['status'] == 'downloaded' for x in manifest)} of {len(manifest)} captures")
