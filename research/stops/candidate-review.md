# Stop candidate review — 2026-12-09

Source: [run 48375510904](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48375510904), artifact 16320845693 (neiva-stop-review). CSVs and summary inspected.

- 581 original points, 578 unique coordinates; 529 have at least one same-direction candidate within 30 m of both shape sources; 49 have no MoviNeiva directional candidate within 30 m (23 between 30 and 100 m of the network, 26 beyond 100 m of both networks).
- 3,467 candidate stop/direction pairs within 100 m of either source, including 2,868 within 30 m of both. 501 points near multiple MoviNeiva directions within 30 m, 28 near just one, maximum 24 directional candidates. Shared corridors are common, so proximity alone cannot determine routes or boarding sides.
- Among the 2,868 pairs, 1,466 left, 1,319 right, 83 on/indeterminate relative to MoviNeiva coordinate order; do not use these as travel-direction classifications until orientation is verified.
- 12 of 34 directions contain candidate-free intervals exceeding 1 km at the 30 m threshold, including possible gaps at terminals. Longest: 641 Ida 3186 m, 641 Regreso 2180 m, 247 Regreso 1821 m, 248 Regreso 1821 m, 146 Regreso 1806 m, 947 Regreso 1805 m, 106 Ida 1707 m, 936 Regreso 1480 m, 910 Regreso 1310 m, 949 Regreso 1292 m, 110 Regreso 1290 m, 936 Ida 1195 m. These are review intervals, not proof of missing stops; rural express segments may have legitimate gaps.
- 26 outliers beyond 100 m of both networks, maximum nearest MoviNeiva distance 364.58 m. By nearest MoviNeiva route: 106 (7), 947 (3), 999/938/110/946/112/936/949 (2 each), 941/146 (1 each). Nearby route is only a spatial hint, not an assignment.
- 34 directional candidate sets available; no final boarding assignments. Verify source geometry orientation against official archived descriptions and road direction, then curb-side matching and missing terminals. Do not delete outliers or invent stops. OSM retrieval previously returned HTTP 403. Reuse permission, stop names, official IDs, operational service and frequencies remain unresolved.

The artifact expires 2026-12-16. Keep source coordinates out of committed public files until provenance/reuse permission is clarified.
