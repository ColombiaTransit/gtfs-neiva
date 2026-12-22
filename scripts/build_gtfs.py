"""Build the GTFS feed for Neiva from the archived routes and stops in data/source.

Stops, stop order, headways and run times are estimates; see README.md.
"""
import argparse
import calendar
import csv
import io
import json
import math
import zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import holidays

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/source"
ROUTE_NOTE = "Frecuencias, tiempos de recorrido y paraderos estimados, sin confirmar por el operador."
STOP_NOTE = "Paradero tomado de MoviNeiva; nombre según el cruce más cercano en OpenStreetMap."
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
EQUATOR, E2 = 6378137.0, 0.00669437999014  # WGS84
UTM_SCALE = 0.9996  # Neiva lies next to the central meridian of UTM zone 18N


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def clock(seconds):
    s = int(seconds)
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}"


def seconds(text):
    h, m = map(int, text.split(":"))
    return h * 3600 + m * 60


def end_date(start, months):
    year, month = divmod(start.year * 12 + start.month - 1 + months, 12)
    return date(year, month + 1, min(start.day, calendar.monthrange(year, month + 1)[1])) - timedelta(days=1)


def dist(a, b):
    """Metres between two (lon, lat) points."""
    lat = math.radians((a[1] + b[1]) / 2)
    w = 1 - E2 * math.sin(lat) ** 2
    east = EQUATOR / math.sqrt(w) * math.cos(lat)
    north = EQUATOR * (1 - E2) / w ** 1.5
    return math.hypot(math.radians(a[0] - b[0]) * east, math.radians(a[1] - b[1]) * north)


def valid(p):
    return (isinstance(p, (list, tuple)) and len(p) >= 2
            and all(isinstance(v, (int, float)) and math.isfinite(v) for v in p[:2])
            and -75.8 <= p[0] <= -74.8 and 2.5 <= p[1] <= 3.5)


def load_shape(route, direction, orientation, corrected):
    """Archived line in the direction of travel."""
    if route == "112":
        points = corrected[direction]
    else:
        features = json.loads((SOURCE / f"movineiva/ruta{route}{direction}.geojson").read_text())["features"]
        if len(features) != 1:
            raise ValueError(f"Unexpected geometry: {route} {direction}")
        points = features[0]["geometry"]["coordinates"]
    if not all(map(valid, points)):
        raise ValueError(f"Invalid coordinates: {route} {direction}")
    points = [tuple(p[:2]) for p in points]
    if orientation == "reverse":
        points.reverse()
    elif orientation not in ("forward", "accepted_composite"):
        raise ValueError(f"Unresolved direction: {route} {direction}")
    out = points[:1]
    for p in points[1:]:
        if dist(out[-1], p) >= 0.05:
            out.append(p)
    return out


def trip_offsets(along, speed):
    out = [0]
    for s in along[1:]:
        out.append(max(round((s - along[0]) / speed), out[-1] + 1))
    return out


def build(start):
    profile = json.loads((ROOT / "data/service-profile.json").read_text())
    end = end_date(start, profile["calendar_months"])
    speed = profile["commercial_speed_kmh"] / 3.6
    code = lambda d: d.strftime("%Y%m%d")
    routes = {r["route_id"]: r for r in read(ROOT / "data/routes.csv")}
    names = {r["stop_id"]: r["stop_name"] for r in read(ROOT / "data/stop_names.csv")}
    inventory = {r["candidate_stop_id"]: r for r in read(SOURCE / "stop-review/stop_inventory_review.csv")}
    patterns = defaultdict(list)
    for r in read(SOURCE / "patterns-review/provisional_stop_patterns.csv"):
        patterns[r["route_id"], r["direction_label"]].append(r)
    if {k[0] for k in patterns} != set(routes) or len(patterns) != 2 * len(routes):
        raise ValueError("Routes and stop patterns do not match")
    review = json.loads((SOURCE / "local112-final-review/review.geojson").read_text())["features"]
    corrected = {f["properties"]["direction"]: f["geometry"]["coordinates"] for f in review
                 if f["properties"].get("kind") == "composite_research_only"}

    t = defaultdict(list)
    t["agency"].append(dict(agency_id="MIGO", agency_name="MIGO - SETP Neiva", agency_url="https://www.setpneiva.gov.co/",
                            agency_timezone=profile["timezone"], agency_lang="es"))
    for rid, r in sorted(routes.items()):
        t["routes"].append(dict(route_id=rid, agency_id="MIGO", route_short_name=rid, route_long_name=r["name"],
                                route_desc=f"Antigua ruta {r['former_route']}. {ROUTE_NOTE}", route_type=3))
    for service, p in profile["service_profiles"].items():
        t["calendar"].append(dict(service_id=service, **dict(zip(DAYS, p["days"])), start_date=code(start), end_date=code(end)))
    for day in sorted(holidays.country_holidays(profile["calendar_holidays"], years=range(start.year, end.year + 1))):
        if start <= day <= end and day.weekday() != 6:
            t["calendar_dates"].append(dict(service_id="saturday" if day.weekday() == 5 else "weekday", date=code(day), exception_type=2))
            t["calendar_dates"].append(dict(service_id="sunday_holiday", date=code(day), exception_type=1))

    used, report = set(), []
    for (rid, label), stops in sorted(patterns.items()):
        stops.sort(key=lambda r: int(r["provisional_sequence"]))
        orientation, = {r["orientation_hint"] for r in stops}
        points = load_shape(rid, label, orientation, corrected)
        direction = 0 if label == "Ida" else 1
        shape_id, along_shape = f"{rid}-{direction}", [0.0]
        for a, b in zip(points, points[1:]):
            along_shape.append(along_shape[-1] + dist(a, b))
        for i, (p, s) in enumerate(zip(points, along_shape), 1):
            t["shapes"].append(dict(shape_id=shape_id, shape_pt_lat=f"{p[1]:.6f}", shape_pt_lon=f"{p[0]:.6f}",
                                    shape_pt_sequence=i, shape_dist_traveled=f"{s:.1f}"))
        along = [float(r["travel_along_m"]) for r in stops]
        along = [min(s / UTM_SCALE, along_shape[-1]) for s in along]  # archived chainage is in UTM metres
        if any(a >= b for a, b in zip(along, along[1:])):
            raise ValueError(f"Stops out of order: {shape_id}")
        offsets = trip_offsets(along, speed)
        report.append(dict(route=rid, direction=direction, stops=len(stops), km=round(along_shape[-1] / 1000, 2), minutes=round(offsets[-1] / 60)))
        for service, p in profile["service_profiles"].items():
            trip = f"{shape_id}-{service}"
            t["trips"].append(dict(route_id=rid, service_id=service, trip_id=trip, direction_id=direction, shape_id=shape_id,
                                   trip_headsign=routes[rid]["headsign_ida" if direction == 0 else "headsign_regreso"]))
            for i, (r, s, o) in enumerate(zip(stops, along, offsets), 1):
                used.add(r["candidate_stop_id"])
                t["stop_times"].append(dict(trip_id=trip, arrival_time=clock(o), departure_time=clock(o), stop_id=r["candidate_stop_id"],
                                            stop_sequence=i, shape_dist_traveled=f"{s:.1f}", timepoint=0))
            for a, b, headway in p["bands"]:
                t["frequencies"].append(dict(trip_id=trip, start_time=clock(seconds(a)), end_time=clock(seconds(b)),
                                             headway_secs=headway * 60, exact_times=0))
    for sid in sorted(used):
        t["stops"].append(dict(stop_id=sid, stop_name=names[sid], stop_desc=STOP_NOTE, stop_lat=inventory[sid]["lat"], stop_lon=inventory[sid]["lon"]))
    t["feed_info"].append(dict(feed_publisher_name="ColombiaTransit", feed_publisher_url="https://colombiatransit.co", feed_lang="es",
                               feed_start_date=code(start), feed_end_date=code(end), feed_version=code(start),
                               feed_contact_url="https://github.com/ColombiaTransit/gtfs-neiva/issues"))
    t["attributions"] += [
        dict(attribution_id="movineiva", organization_name="MoviNeiva, Walter Alejandro González Silva (UNAD)", is_producer=1,
             attribution_url="https://repository.unad.edu.co/handle/10596/72684"),
        dict(attribution_id="osm", organization_name="OpenStreetMap contributors (ODbL)", is_producer=1,
             attribution_url="https://www.openstreetmap.org/copyright")]
    return t, report


def write(tables, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, rows in sorted(tables.items()):
            lines = [list(rows[0])] + [list(r.values()) for r in rows]
            f = io.StringIO(newline="")
            csv.writer(f, lineterminator="\n").writerows(lines)
            z.writestr(f"{name}.txt", f.getvalue())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=date.fromisoformat, default=datetime.now(ZoneInfo("America/Bogota")).date())
    parser.add_argument("--output", type=Path, default=ROOT / "build/gtfs-neiva.zip")
    args = parser.parse_args()
    tables, report = build(args.start)
    write(tables, args.output)
    for r in report:
        print(r)
    print({k: len(v) for k, v in tables.items()})


if __name__ == "__main__":
    main()
