"""Read the public InfoBusetas Neiva route endpoint; inventory, do not publish GTFS."""
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "infobusetas-research"
URL = "https://rutas-busetas-yopal-default-rtdb.firebaseio.com/features/neiva/rutas.json"
SERVICE = ["horarioLunVie", "horarioSab", "horarioDomFest", "frecuenciaLunVie", "frecuenciaSab", "frecuenciaDomFest"]
GEOMETRY = ["salida", "llegada"]
MAX_BYTES = 50 * 1024 * 1024

def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def route_records(data):
    # Firebase may return a sparse list or an object keyed by route record ID.
    if isinstance(data, dict) and "numRuta" in data:
        yield "root", data
    elif isinstance(data, (dict, list)):
        entries = data.items() if isinstance(data, dict) else enumerate(data)
        for key, value in entries:
            if isinstance(value, dict):
                yield str(key), value

def present(value):
    return value is not None and value != "" and value != [] and value != {}

def normalize(value):
    if isinstance(value, (str, int)) and not isinstance(value, bool):
        return re.sub(r"\s+", "", str(value)).upper()
    return ""

def geometry_stats(value):
    # Only inventory numeric lon/lat pairs; do not infer direction or flatten segments.
    pairs = []
    def walk(v):
        if isinstance(v, list):
            if len(v) in (2, 3) and all(isinstance(n, (int, float)) and not isinstance(n, bool) for n in v[:2]):
                if -180 <= v[0] <= 180 and -90 <= v[1] <= 90:
                    pairs.append(v[:2])
            else:
                for item in v:
                    walk(item)
        elif isinstance(v, dict):
            for item in v.values():
                walk(item)
    walk(value)
    return {
        "type": type(value).__name__, "present": present(value),
        "numeric_lonlat_pairs": len(pairs),
        "pairs_near_neiva": sum(-75.8 <= lon <= -74.8 and 2.5 <= lat <= 3.5 for lon, lat in pairs),
        "bbox": [min(p[0] for p in pairs), min(p[1] for p in pairs), max(p[0] for p in pairs), max(p[1] for p in pairs)] if pairs else None,
    }

def main():
    OUT.mkdir(exist_ok=True)
    metadata = {"source_url": URL, "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "source_type": "third-party app; official status and reuse rights not verified"}
    try:
        req = Request(URL, headers={"Accept": "application/json", "User-Agent": "ColombiaTransit-Neiva-Research/1.0"})
        with urlopen(req, timeout=60) as response:
            metadata["http_status"] = response.status
            raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Response exceeds size limit")
        data = json.loads(raw)
        if data is None or not isinstance(data, (list, dict)) or (isinstance(data, dict) and "error" in data):
            raise ValueError("No accessible route collection")
        records = list(route_records(data))
        if not records or not any("numRuta" in r for _, r in records):
            raise ValueError("Unexpected route collection schema")
        (OUT / "routes.raw.json").write_bytes(raw)
        metadata["sha256"] = hashlib.sha256(raw).hexdigest()
    except Exception as exc:
        metadata.update(status="failed", error=str(exc))
        write("source.json", metadata)
        raise
    metadata["status"] = "received"
    write("source.json", metadata)

    with (ROOT / "research/setpmigo/maps.csv").open(encoding="utf-8") as f:
        official = [r for r in csv.DictReader(f) if r["route_id"] != "stops"]
    current = {r["route_id"]: r["route_id"] for r in official}
    former = {}
    for r in official:
        for old in r["former_route_id"].split("/"):
            former.setdefault(old, []).append(r["route_id"])
    results = []
    for key, route in records:
        number = normalize(route.get("numRuta"))
        if number in current:
            match, candidates = "current_number", [current[number]]
        elif number == "948":
            match, candidates = "unresolved_948_949", ["949"]
        elif number in former:
            match, candidates = "former_number_candidate", former[number]
        else:
            match, candidates = "unmatched", []
        results.append({
            "source_key": key, "numRuta": route.get("numRuta"), "enabled": route.get("enabled"),
            "match": match, "migo_candidates": candidates,
            "service": {field: route.get(field) for field in SERVICE},
            "geometry": {field: geometry_stats(route.get(field)) for field in GEOMETRY},
            "velocity": route.get("velocity"),
            "reference_fields_present": {field: present(route.get(field)) for field in ("sitios", "sitiosExtend")},
            "field_names": sorted(route),
        })
    write("route_inventory.json", results)
    with (OUT / "service_comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_key", "numRuta", "enabled", "match", "migo_candidates", *SERVICE, "salida_numeric_pairs", "llegada_numeric_pairs", "velocity"])
        for r in results:
            def cell(v):
                return json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list, bool)) else v
            w.writerow([r["source_key"], cell(r["numRuta"]), cell(r["enabled"]), r["match"], "|".join(r["migo_candidates"]),
                        *[cell(r["service"][k]) for k in SERVICE],
                        *[r["geometry"][k]["numeric_lonlat_pairs"] for k in GEOMETRY], cell(r["velocity"])])
    direct = {n for r in results if r["match"] == "current_number" and r["enabled"] is not False for n in r["migo_candidates"]}
    candidate = {n for r in results if r["enabled"] is not False for n in r["migo_candidates"]}
    summary = {
        "records": len(results), "match_counts": dict(Counter(r["match"] for r in results)),
        "enabled_explicit_true": sum(r["enabled"] is True for r in results),
        "enabled_explicit_false": sum(r["enabled"] is False for r in results),
        "enabled_other_or_missing": sum(not isinstance(r["enabled"], bool) for r in results),
        "direct_number_matches_not_explicitly_disabled": sorted(direct),
        "missing_direct_number_matches": sorted(set(current) - direct),
        "missing_even_candidate_matches": sorted(set(current) - candidate),
        "service_field_coverage": {k: sum(present(r["service"][k]) for r in results) for k in SERVICE},
        "geometry_field_coverage": {k: sum(r["geometry"][k]["present"] for r in results) for k in GEOMETRY},
        "geometry_numeric_pairs_near_neiva": {k: sum(r["geometry"][k]["pairs_near_neiva"] for r in results) for k in GEOMETRY},
        "notes": "Number matches are not verified route equivalence; service values and direction labels are retained as supplied. No license, service dates, frequencies or stops inferred."
    }
    write("summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    for r in results:
        print(json.dumps({k: r[k] for k in ("numRuta", "enabled", "match", "migo_candidates", "service", "geometry")}, ensure_ascii=False))

if __name__ == "__main__":
    main()
