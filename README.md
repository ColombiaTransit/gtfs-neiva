# GTFS Neiva

Open data research towards a GTFS feed for urban public transport in Neiva, Huila, Colombia (SETP MIGO).

## Editor draft

17 routes, 34 working shapes, 578 stop candidates (492 provisionally linked, 86 unassigned), 1,479 stop-pattern associations. Geometry and stop assignments are frozen for manual review in Datatools. Route 949 retains the archived identifier pending resolution of the official 948/949 discrepancy.

The [editor build workflow](https://github.com/ColombiaTransit/gtfs-neiva/actions/workflows/build-editor-gtfs.yml) produces `gtfs-neiva-editor-draft.zip` and MobilityData validator reports as an Actions artifact. The frozen [v0.1.0-alpha.1 prerelease](https://github.com/ColombiaTransit/gtfs-neiva/releases/tag/v0.1.0-alpha.1) contains the original ZIP and validation reports, with zero errors and 189 warnings (86 unused stops intentionally retained, 102 missing recommended fields and one missing feed contact). This is an editor-only release, not a production feed.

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

No verified current passenger timetable, official stop assignments or complete operator allocation. The maintainer confirmed source reuse on 12 December 2026; retain attribution and applicable licensing obligations. Do not publish this draft as a production GTFS. The editor build now uses the permanent [source snapshot](https://github.com/ColombiaTransit/gtfs-neiva/releases/tag/source-editor-20261210), published by the successful [archive workflow](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48992755752). The source ZIP and internal files are checksum-verified; the original holiday library version is recovered from the pinned build summary. The build compares regenerated tables with the frozen prerelease (exact CSV bytes for the original service profile; unchanged geometry and stop-pattern sequences for deliberate profile changes). No expiring research artifacts or live MoviNeiva geometry downloads are required by the standard editor build. See [provenance and reuse decision](research/editor-source-snapshot.md). [Reproduction run #3](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48993444739) passed on 12 December 2026: all ten GTFS CSV tables are byte-identical to the original prerelease, all seven unit tests passed, and canonical validation completed successfully. ZIP container metadata may differ. The [archived baseline verification workflow](.github/workflows/verify-editor-baseline.yml) downloads the permanent prerelease ZIP and build summary, checks both SHA-256 digests, verifies the 34 frozen stop sequences and all table counts, and reruns the same MobilityData 9.0.1 validator without requiring the original Actions artifacts. It does not regenerate or modify geometry, stop assignments, estimated service, or publish a new release. Manual Datatools review remains the next data-editing step.
