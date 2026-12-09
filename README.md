# GTFS Neiva

Open data research towards a GTFS feed for urban public transport in Neiva, Huila, Colombia (SETP MIGO).

## Status

Research only. No validated or published GTFS feed yet. Archived 2024 information must be checked against current official resolutions and operating conditions.

## Sources

- [Wayback Machine: SETP MIGO](https://web.archive.org/web/20240725072539/https://setpmigo.com/)
- `research/setpmigo/cdx.json`: user-supplied CDX index, 314 capture records (not the archived payloads).
- `research/setpmigo/routes.csv`: 17 archived route pages, 16 distinct route numbers inferred from URLs. A second page for 106 is not yet classified.
- Route 146 is a candidate based on archived image filenames, not yet verified.
- 59 archived images in the July 2024 upload directory are candidates for further review.

## Next steps

1. Recover original route HTML and relevant map images; extract external map links and route descriptions.
2. Confirm route numbers, route variants and operators against official resolutions, applied chronologically.
3. Recover geometry and stops; use GraphHopper for reconstruction where necessary and record provenance.
4. Verify operating hours and frequencies; evaluate GTFS Flex where fixed stops are unavailable.
5. Generate and validate a GTFS feed before publishing releases.

Do not infer route geometries, service dates or frequencies from the CDX index alone.
