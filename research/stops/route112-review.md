# Route 112 targeted routing review — 2026-12-09

[Successful workflow 48405019892](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48405019892), artifact 16336126034. GraphHopper GET /route with bus profile works without Cloudflare Access credentials. Previous POST returned 403; the intermediate mandatory credential check also failed.

| Direction / spacing | Original projected km | Router distance km | Source within 30 m of proposal | Source-to-proposal P95 m |
|---|---:|---:|---:|---:|
| Ida 700 m | 10.812 | 9.277 | 57.56% | 1250.48 |
| Ida 1400 m | 10.812 | 9.205 | 49.63% | 1250.48 |
| Regreso 700 m | 11.087 | 9.321 | 51.98% | 1404.27 |
| Regreso 1400 m | 11.087 | 9.091 | 33.63% | 1404.27 |

All proposals have endpoint gaps below 3 m, but substantial corridor deviation. None is accepted. Do not replace source geometries or publish them as official route 112. Next: use the ordered street itinerary and OSM junctions to identify local conflicting sections; route only those sections with verified intermediate anchors, compare both directions and retain unaffected geometry. The differences alone do not prove which road is authorized.

The run reproduces 1,419 provisional stop-direction pairs at 484 distinct points for 32 non-112 patterns, and the 41 long interval classifications (30 side-review, 5 distance-review, 6 no interior candidate). These remain research candidates.
