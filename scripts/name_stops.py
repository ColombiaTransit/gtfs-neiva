"""Name stops after the nearest crossing in OpenStreetMap; writes data/stop_names.csv.

Input: named streets as [id, name, highway, [[lat, lon], ...]] and places as
[osm_type, id, lat, lon, tags], in one JSON file [streets, places].
Usage: python scripts/name_stops.py osm.json stop_inventory_review.csv
"""
import csv
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

STREET_LIMIT, CROSSING_LIMIT, PLACE_LIMIT, SECTOR_LIMIT, VILLAGE_LIMIT = 45, 220, 700, 4000, 1200
SCALE = math.cos(math.radians(2.94))


def dist(a, b):
    return math.hypot((a[0] - b[0]) * 111195, (a[1] - b[1]) * 111195 * SCALE)


def segment_distance(p, a, b):
    ax, ay = (a[1] - p[1]) * SCALE, a[0] - p[0]
    dx, dy = (b[1] - a[1]) * SCALE, b[0] - a[0]
    l = dx * dx + dy * dy
    t = max(0, min(1, -(ax * dx + ay * dy) / l)) if l else 0
    return math.hypot(ax + t * dx, ay + t * dy) * 111195


def tidy(name):
    """Correct spelling variants found in OSM and drop bracketed remarks."""
    name = re.sub(r"\s*\(.*?\)", "", " ".join(name.split()))
    name = re.sub(r"^(cale|calle)\b", "Calle", name, flags=re.I)
    name = re.sub(r"^Trasversal\b", "Transversal", name)
    return re.sub(r"\b(\d+)\s?([a-z])\b", lambda m: m[1] + m[2].upper(), name)


def main():
    streets, places = json.loads(Path(sys.argv[1]).read_text())
    streets = [(i, tidy(n), h, g) for i, n, h, g in streets
               if re.match(r"(calle|carrera|avenida|diagonal|transversal|trasversal|troncal|vía|neiva|cale|camellón|glorieta)\b", n, re.I)
               and h not in ("footway", "path", "steps", "cycleway")]
    at = defaultdict(set)
    for _, name, _, geometry in streets:
        for p in geometry:
            at[tuple(p)].add(name)
    crossings = [(p, names) for p, names in at.items() if len(names) > 1]
    areas = [(t["name"], (lat, lon)) for _, _, lat, lon, t in places
             if t.get("place") in ("neighbourhood", "suburb", "village", "hamlet", "locality") and t.get("name")]
    villages = [(t["name"], (lat, lon)) for _, _, lat, lon, t in places if t.get("place") == "village"]
    rows = []
    for r in csv.DictReader(open(sys.argv[2], encoding="utf-8")):
        p = (float(r["lat"]), float(r["lon"]))
        near = sorted((min(segment_distance(p, a, b) for a, b in zip(g, g[1:])), n) for _, n, _, g in streets
                      if len(g) > 1 and min(dist(p, q) for q in g) < 1500)
        street = near[0][1] if near and near[0][0] <= STREET_LIMIT else None
        name, basis = None, None
        if street:
            cross = sorted((dist(p, q), sorted(n for n in names if n != street)[0]) for q, names in crossings
                           if street in names and dist(p, q) <= CROSSING_LIMIT)
            if cross:
                name, basis = f"{street} con {cross[0][1]}", "crossing"
        area = min(((dist(p, q), n) for n, q in areas), default=(1e9, ""))
        if not name:
            place = f"Barrio {area[1]}" if area[0] <= PLACE_LIMIT else f"Sector {area[1]}" if area[0] <= SECTOR_LIMIT else None
            name = " - ".join(x for x in (street, place) if x) or None
            basis = "street and neighbourhood" if street and place else "street" if street else "neighbourhood" if place else "none"
        village = next((n for n, q in villages if dist(p, q) <= VILLAGE_LIMIT), None)
        if village and village not in (name or ""):
            name = f"{name}, {village}" if name else f"Sector {village}"
        rows.append(dict(stop_id=r["candidate_stop_id"], stop_name=name or "Paradero sin nombre", basis=basis))
    with open("data/stop_names.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
