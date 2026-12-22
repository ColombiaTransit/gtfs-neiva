"""Check the built feed and print the release notes in Markdown."""
import csv
import io
import json
import sys
import zipfile
from pathlib import Path


def main(directory):
    notices = json.loads((directory / "validation/report.json").read_text())["notices"]
    count = lambda level: sum(n.get("totalNotices", 0) for n in notices if n.get("severity") == level)
    if count("ERROR"):
        raise SystemExit("Validator errors; refusing release")
    with zipfile.ZipFile(directory / "gtfs-neiva.zip") as z:
        rows = lambda name: list(csv.DictReader(io.StringIO(z.read(name + ".txt").decode())))
        routes, stops, info = rows("routes"), rows("stops"), rows("feed_info")[0]
    day = lambda d: f"{d[:4]}-{d[4:6]}-{d[6:]}"
    print("""GTFS feed for the MIGO city buses in Neiva, Huila. Unofficial: made by ColombiaTransit, not by MIGO or SETP Neiva.

**Download:** https://github.com/ColombiaTransit/gtfs-neiva/releases/latest/download/gtfs-neiva.zip

| Route | Course |
|---|---|""")
    for r in routes:
        print(f"| {r['route_short_name']} | {r['route_long_name']} |")
    print(f"""
| Day | Hours | Headway (estimated) |
|---|---|---|
| Monday to Friday | 05:00–22:00 | 8 min from 06:00 to 09:00 and 16:00 to 19:00, otherwise 10 min |
| Saturday | 05:00–22:00 | 10 min |
| Sunday and public holidays | 05:00–20:00 | 15 min |

Valid from {day(info['feed_start_date'])} to {day(info['feed_end_date'])}. {len(stops)} stops. MobilityData validator: errors 0, warnings {count('WARNING')}.

## From published sources

- **Routes:** the {len(routes)} routes and their names come from the municipal announcement of 2023. The lines and stop positions come from MoviNeiva, a 2025 thesis project by Walter Alejandro González Silva (UNAD).
- **Service hours:** from the same announcement, except the start time on Sundays.

## Assumptions

- **Headways:** 8 and 10 minutes are the maximum intervals in the 2024 network design. The peak hours, the 15 minutes on Sundays and the use of the same headway on every route are assumptions. The weekday peak needs about 232 buses with a 10-minute layover; an audit counted 233 buses per day on average in April 2026. Waits on a single route can still be longer.
- **Run times:** not measured. All trips use 18 km/h, including stops.
- **Stops per route:** MoviNeiva lists stops, but not which route uses them. They were matched to the nearest route line, so a bus may skip some of these stops or use others.
- **Stop names:** not official. They follow the nearest street crossing in OpenStreetMap, or the neighbourhood when no crossing is close.
- **Route 112:** the line was repaired by hand, and some stops are more than 1 km apart.
- **Route 949:** the 2023 announcement calls this route 948. The operator's own site and two travel apps use 949, so the feed does too.
- **Sunday start:** 05:00 is assumed.

**Not included:** fares. They differ by area and vehicle type, and the published tariff ends on 31 December 2026.

Corrections are welcome as an [issue](https://github.com/ColombiaTransit/gtfs-neiva/issues), in Spanish or English. The sources are documented in [research](https://github.com/ColombiaTransit/gtfs-neiva/tree/main/research).

Lines and stops: [MoviNeiva](https://repository.unad.edu.co/handle/10596/72684), Walter Alejandro González Silva, UNAD. Stop names contain data © OpenStreetMap contributors, available under the [ODbL](https://www.openstreetmap.org/copyright).

> **En español:** feed no oficial. Los recorridos y paraderos provienen de MoviNeiva (UNAD). Las frecuencias, los tiempos de recorrido, los nombres de los paraderos y la asignación de paraderos a cada ruta son estimados y no están confirmados por MIGO ni por el SETP.""")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
