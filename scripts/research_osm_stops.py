import json
import os
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

# Covers all recovered candidate geometries, including Caguán and Fortalecillas.
bbox = "2.84,-75.34,3.06,-75.17"
query = f"""[out:json][timeout:90];
(
  nwr["highway"="bus_stop"]({bbox});
  nwr["public_transport"="platform"]({bbox});
  nwr["public_transport"="stop_position"]({bbox});
  nwr["amenity"="bus_station"]({bbox});
  rel["public_transport"="stop_area"]({bbox});
  rel["type"="route"]["route"="bus"]({bbox});
);
out center;"""
url = os.environ.get("OVERPASS_URL", "").strip() or "https://overpass-api.de/api/interpreter"
if not url.rstrip("/").endswith("/interpreter"):
    url = url.rstrip("/") + ("/interpreter" if url.rstrip("/").endswith("/api") else "/api/interpreter")
out = Path("osm-stops")
out.mkdir(exist_ok=True)
(out / "query.overpass").write_text(query)
req = Request(url, data=urlencode({"data": query}).encode(), headers={"User-Agent": "ColombiaTransit-Neiva-Research/1.0"})
with urlopen(req, timeout=120) as response:
    data = json.load(response)
if not isinstance(data.get("elements"), list) or data.get("remark"):
    raise ValueError(f"Incomplete or invalid Overpass response: {data.get('remark')}")
(out / "overpass.json").write_text(json.dumps(data, ensure_ascii=False, indent=2))
elements = data["elements"]
counts = Counter()
features = []
for element in elements:
    tags = element.get("tags", {})
    for key in ("highway", "public_transport", "amenity", "route"):
        if key in tags:
            counts[f"{key}={tags[key]}"] += 1
    if tags.get("route") == "bus" or tags.get("public_transport") == "stop_area":
        continue
    loc = element if "lat" in element else element.get("center", {})
    if "lat" in loc and "lon" in loc:
        features.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [loc["lon"], loc["lat"]]}, "properties": {"osm_type": element["type"], "osm_id": element["id"], "center_approximation": element["type"] != "node", "tags": tags}})
(out / "stop_candidates.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False, indent=2))
summary = {"bbox": bbox, "elements": len(elements), "candidate_features": len(features), "tag_counts_nonexclusive": dict(counts), "named_candidates": sum(bool(f["properties"]["tags"].get("name")) for f in features), "source": "OpenStreetMap contributors, ODbL", "osm_timestamp": data.get("osm3s", {}).get("timestamp_osm_base"), "note": "Candidate objects only; not deduplicated or validated, not official stop counts."}
(out / "summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
