# GTFS Neiva

GTFS feed for MIGO, the city bus system (SETP) of Neiva, Huila, Colombia.

**Download:** https://github.com/ColombiaTransit/gtfs-neiva/releases/latest/download/gtfs-neiva.zip

This feed is unofficial. It has 17 routes in both directions and 492 stops. **Headways, run times, stop names and the stops served by each route are estimates.** The [release notes](https://github.com/ColombiaTransit/gtfs-neiva/releases/latest) list all assumptions.

## Data

| File | Contents |
|---|---|
| `data/routes.csv` | Route names, headsigns and former route numbers |
| `data/service-profile.json` | Service hours, headways and speed |
| `data/stop_names.csv` | Stop names, made from OpenStreetMap crossings with `scripts/name_stops.py`; can be corrected by hand |
| `data/source/` | Archived route lines, stops and stop order; see [PROVENANCE.md](data/source/PROVENANCE.md) |

## Building and releasing

```sh
pip install 'holidays>=0.60,<1'
python scripts/build_gtfs.py
```

This writes `build/gtfs-neiva.zip`. The calendar covers three months from the build date; use `--start` for another date.

*Build and validate GTFS* does the same with tests and the MobilityData validator. *Release GTFS* publishes the feed when the data or scripts change on `main`, and every month to extend the calendar. The download address stays the same.

## Sources

- **Lines and stops:** [MoviNeiva](https://repository.unad.edu.co/handle/10596/72684), Walter Alejandro González Silva, UNAD (2025). Reuse for this project was confirmed by the maintainer on 12 December 2026.
- **Stop names:** © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).
- **Research:** [official sources](research/official-sources.md), [operating model](research/service/operating-model.md), [archived MIGO routes](research/setpmigo/maps.csv), [MoviNeiva](research/stops/movineiva.md), [stop order](research/stops/complete-pattern-review.md) and [route 112](research/stops/route112-geometry-decision.md).

The former MIGO website, setpmigo.com, no longer belongs to the operator and redirects to a gambling site. Use only the archived copies.

The older prereleases `v0.1.0-alpha.1` and `source-editor-20261210` are drafts for editing, not feeds for passengers.

## Realtime research

- [GTFS-Realtime investigation (27 December 2026)](research/neiva-realtime-2026-12-27.md) and [aggregate route crosswalk](research/neiva-realtime-audit-2026-12-27.json). No operational realtime endpoint verified; the official SGCF/SIU rollout is a follow-up lead.

## Next steps

- Ask SETP Neiva for the current operating plan, with stops and headways per route. A [request](research/service/solicitud-informacion.md) is drafted.
- Add the 2027 fares once they are published and the fare areas are clear.
- Check stop names and the stops of each route locally.
