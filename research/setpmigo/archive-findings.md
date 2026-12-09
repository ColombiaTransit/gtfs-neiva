# Recovered SETP MIGO website — 2024

Source: [archive recovery run 48364359988](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48364359988), artifact 16313283760. All 82 manifest records downloaded and SHA-256 hashes checked against the ZIP. 13 HTML payloads require gzip decompression despite the .html extension.

- All 17 distinct route pages recovered, with 34 nonempty Ida/Vuelta descriptions. Route 146 (former 90) is actually at ruta-106-ant-ruta-20; route 106 at ruta-106-ant-ruta-20-2. The earlier URL-only routes.csv is historical inventory; maps.csv supersedes its inferred route identifiers.
- 112 page title and homepage both confirm former 13 and 18.
- Route 949 (former 62) in homepage and route page, but 948 in the operator page; unresolved current legal ID.
- 17 unique embedded Google My Maps IDs plus one stop map, all recorded in maps.csv. KML accessibility and geometry content remain unverified.
- Stops page states 573 planned stops, including 500 flags, 19 totems, 54 M10, and embeds the dedicated map. No actual stop count confirmed yet.
- Operators page lists the two consortia and all 17 routes, but does not establish a per-route allocation to each consortium. Its footer contains demo text, not actual service hours.
- Homepage lists route 936 twice; route 946 is nevertheless recovered as its own page.
- 59 July 2024 images recovered; some route page image references are not present in the archive.
- No current service frequencies confirmed. Text descriptions and map geometry must be reconciled with subsequent resolutions.

Run the Process SETP MIGO archive workflow to extract the descriptions and attempt public My Maps KML exports. Output is an Actions artifact, not a published GTFS. The original source artifact is temporary; the workflow currently references its run ID. Review rights, currentness, direction, geometry and stop inventory before any feed publication.

## My Maps export test
[Process run 48367536719](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48367536719) completed successfully, but all 18 KML requests returned HTTP 404 (17 routes and one stop map). The 17 route descriptions were extracted. The user also reports 404 on the map viewer pages. Do not treat the map IDs as recoverable geometries. Next: check archived Google-hosted map URLs, then reconstruct routes from historical itinerary descriptions and map images using OSM/GraphHopper; seek official stop inventory independently. No verified shapes yet.
