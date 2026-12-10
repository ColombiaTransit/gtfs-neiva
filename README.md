# GTFS Neiva

Open data research towards a GTFS feed for urban public transport in Neiva, Huila, Colombia (SETP MIGO).

## Editor draft

17 routes, 34 working shapes, 578 stop candidates (492 provisionally linked, 86 unassigned), 1,479 stop-pattern associations. Geometry and stop assignments are frozen for manual review in Datatools. Route 949 retains the archived identifier pending resolution of the official 948/949 discrepancy.

The [editor build workflow](https://github.com/ColombiaTransit/gtfs-neiva/actions/workflows/build-editor-gtfs.yml) produces `gtfs-neiva-editor-draft.zip` and MobilityData validator reports as an Actions artifact, not a public feed release.

### Provisional service profile

| Day | Service window | Peak headway | Off-peak headway |
|---|---|---|---|
| Mon–Fri | 05:00–22:00 | 8 min | 10 min |
| Saturday | 05:00–22:00 | — | 10 min |
| Sunday and Colombian holidays | 05:00–20:00 | — | 15 min |

User-approved draft service profile, not an official timetable. Peak hours 06:00–09:00 and 16:00–19:00 and commercial speed 18 km/h are modeling assumptions. `holidays.country_holidays("CO")` generates Colombian national holidays; weekday and Saturday services are replaced with Sunday service on holidays. The calendar is set from 2026-12-10 through 2027-12-31 for editor testing. Frequency bands are approximate and refer to departures from the first mapped stop. Placeholder stop names are clearly labeled provisional. All 578 stops are retained for editor review, including the 86 currently unassigned.

## Research and provenance

- [Archived MIGO route inventory](research/setpmigo/maps.csv)
- [Official-source research](research/official-sources.md)
- [MoviNeiva geometry and stops](research/stops/movineiva.md)
- [Route 112 geometry decision](research/stops/route112-geometry-decision.md)
- [Complete stop pattern review](research/stops/complete-pattern-review.md)
- [Operating model research](research/service/operating-model.md)
- [Editable service profile](data/service-profile.json)

No verified current passenger timetable, official stop assignments, complete operator allocation or source reuse clearance. Do not publish this draft as a production GTFS. Research inputs are currently retrieved from pinned Actions artifacts; these expire, so the existing editor draft and source snapshots need to be retained by the maintainer before expiry.
