"""Offline inspection of public InfoBusetas route JSON and a static GTFS release.

Outputs route-level aggregates only; no source coordinates/text or user data.
Does not interpret route geometry as vehicle locations or enable network calls.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import re
from pathlib import Path
import zipfile

DIRECTIONS = ("salida", "llegada")
FREQ = ("frecuenciaLunVie", "frecuenciaSab", "frecuenciaDomFest")
HOURS = ("horarioLunVie", "horarioSab", "horarioDomFest")


def route_number(row):
    m = re.fullmatch(r"Ruta ([0-9]+)", str(row.get("nameRoute")), re.I)
    return m.group(1) if m else None


def point_count(points):
    def valid(p):
        return (isinstance(p, list) and len(p) in (2, 3) and
                all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in p[:2])
                and -180 <= p[0] <= 180 and -90 <= p[1] <= 90)
    return sum(valid(p) for p in points)


def audit(catalog, routes, trips, stops, frequencies, info, shapes):
    rows = [r for r in catalog if isinstance(r, dict)]
    ids = {r["route_id"] for r in routes}
    numbers = Counter(route_number(r) for r in rows)
    shape_ids = defaultdict(set)
    for t in trips:
        shape_ids[t["route_id"]].add(t["shape_id"])
    totals = Counter()
    unmatched = []
    matches = []
    for r in rows:
        number = route_number(r)
        if number not in ids or numbers[number] != 1:
            unmatched.append(number)
            continue
        result = {"catalog_index": r.get("numRuta"), "gtfs_route_id": number,
                  "candidate_shape_ids": sorted(shape_ids[number])}
        for d in DIRECTIONS:
            points = r.get(d) or []
            valid = point_count(points)
            result[d + "_points"] = valid
            result[d + "_invalid_or_null"] = len(points) - valid
            totals[d + "_points"] += valid
            result[d + "_three_element_arrays"] = sum(isinstance(p, list) and len(p) == 3 for p in points)
            totals[d + "_three_element_arrays"] += result[d + "_three_element_arrays"]
            totals[d + "_invalid_or_null"] += len(points) - valid
        matches.append(result)
    return {
        "catalog_rows": len(rows),
        "enabled_rows": sum(r.get("enabled") is True for r in rows),
        "catalog_fields": sorted(set().union(*(set(r) for r in rows))),
        "frequency_values": {key: dict(Counter(str(r.get(key)) for r in rows)) for key in FREQ},
        "hour_values": {key: dict(Counter(json.dumps(r.get(key)) for r in rows)) for key in HOURS},
        "crosswalk": sorted(matches, key=lambda x: x["gtfs_route_id"]),
        "unmatched_or_duplicate_labels": unmatched,
        "static_routes_unmatched": sorted(ids - {r["gtfs_route_id"] for r in matches}),
        "geometry_totals_matched_routes": dict(totals),
        "static": {"routes": len(routes), "trips": len(trips), "stops": len(stops),
                   "shapes": len({r["shape_id"] for r in shapes}),
                   "shape_points": len(shapes),
                   "frequency_exact_times": dict(Counter(r["exact_times"] for r in frequencies)),
                   "feed_info": info},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    raw = args.catalog.read_bytes()
    with zipfile.ZipFile(args.release) as z:
        def table(n):
            return list(csv.DictReader(io.TextIOWrapper(z.open(n), encoding="utf-8-sig")))
        result = audit(json.loads(raw), table("routes.txt"), table("trips.txt"),
                       table("stops.txt"), table("frequencies.txt"), table("feed_info.txt"),
                       table("shapes.txt"))
    result["catalog_sha256"] = hashlib.sha256(raw).hexdigest()
    result["release_sha256"] = hashlib.sha256(args.release.read_bytes()).hexdigest()
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
