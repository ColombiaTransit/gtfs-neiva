"""Extract factual route sequences and verify public My Maps exports."""
import csv
import gzip
import json
import re
import time
import zipfile
import io
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit, parse_qs
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "processed"
OUT.mkdir(exist_ok=True)
(OUT / "kml").mkdir(exist_ok=True)
rows = list(csv.DictReader((ROOT / "research/setpmigo/maps.csv").open(encoding="utf-8")))
archive = ROOT / "archive"
manifest = json.loads((archive / "manifest.json").read_text(encoding="utf-8"))
by_original = {x["original"]: x for x in manifest if x["status"] == "downloaded"}
route_data = []
results = []
for row in rows:
    record = dict(row)
    page = archive / (row["capture"] + "_" + row["source_slug"] + ".html")
    raw = page.read_bytes()
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    soup = BeautifulSoup(raw, "html.parser")
    mids = {mid for frame in soup.find_all("iframe") for mid in parse_qs(urlsplit(frame.get("src", "")).query).get("mid", [])}
    if row["map_id"] not in mids:
        raise ValueError(f"Map ID mismatch for {row['route_id']}")
    if row["route_id"] != "stops":
        directions = {}
        for h in soup.find_all("h2"):
            label = h.get_text(strip=True).lower()
            if label not in ("ida", "vuelta"):
                continue
            widget = h.find_parent(attrs={"data-widget_type": "heading.default"})
            editor = widget.find_next_sibling(attrs={"data-widget_type": "text-editor.default"}) if widget else None
            if editor:
                directions[label] = " ".join(editor.get_text(" ", strip=True).split())
        if set(directions) != {"ida", "vuelta"} or not all(directions.values()):
            raise ValueError(f"Missing directions for {row['route_id']}")
        images = []
        main = soup.select_one("main, .entry-content, article")
        for img in (main or soup).find_all("img"):
            url = img.get("src", "")
            if "/wp-content/uploads/" in url:
                images.append({"url": url, "archived_file": by_original.get(url, {}).get("file")})
        route_data.append({**row, "title": soup.title.get_text(strip=True), "directions": directions, "images": images})
    try:
        req = Request(row["kml_url"], headers={"User-Agent": "ColombiaTransit-Neiva-Research/1.0"})
        with urlopen(req, timeout=40) as response:
            data = response.read(25 * 1024 * 1024 + 1)
            if len(data) > 25 * 1024 * 1024:
                raise ValueError("Oversized response")
            record["resolved_host"] = urlsplit(response.geturl()).hostname
        if data.startswith(b"PK"):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = [x for x in z.namelist() if x.lower().endswith(".kml")]
                name = "doc.kml" if "doc.kml" in names else names[0]
                if z.getinfo(name).file_size > 50 * 1024 * 1024:
                    raise ValueError("Oversized KML")
                data = z.read(name)
        root = ET.fromstring(data)
        if root.tag.split("}")[-1] != "kml":
            raise ValueError("Not a KML document")
        tags = [x.tag.split("}")[-1] for x in root.iter()]
        placemarks = []
        for p in root.iter():
            if p.tag.split("}")[-1] != "Placemark":
                continue
            name = next((x.text for x in p if x.tag.split("}")[-1] == "name"), None)
            geometry = []
            for g in p.iter():
                kind = g.tag.split("}")[-1]
                if kind not in ("Point", "LineString"):
                    continue
                coords = next((x.text for x in g.iter() if x.tag.split("}")[-1] == "coordinates"), None)
                if coords:
                    geometry.append({"type": kind, "coordinate_count": len(coords.split())})
            placemarks.append({"name": name, "geometry": geometry})
        (OUT / "kml" / (row["route_id"] + ".kml")).write_bytes(data)
        record.update(status="kml_received", placemarks=len(placemarks),
                      points=tags.count("Point"), lines=tags.count("LineString"),
                      network_links=tags.count("NetworkLink"), features=placemarks)
    except Exception as exc:
        record.update(status="failed", error=str(exc))
    results.append(record)
    print(row["route_id"], record["status"], "points", record.get("points", 0), "lines", record.get("lines", 0), record.get("error", ""), flush=True)
    time.sleep(1)
(OUT / "route_descriptions.json").write_text(json.dumps(route_data, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "map_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("Route descriptions:", len(route_data), "KML received:", sum(x["status"] == "kml_received" for x in results))
