# Route 112 local corrections

Run [48406232570](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48406232570), artifact 16335142492.

Three of five zones passed the unchanged geometric screen: Ida-1 (400 m), Ida-2 (725 m), Regreso-1 (8100 m). Ida-3 (1475 m, Calle 8) failed router endpoint matching; Ida-4 (1725 m, Avenida Carrera 7 and connecting streets) removed local reverse votes but failed the reverse-direction P95 distance limit (31.39 m vs 30 m). The rejected Ida patches were not incorporated.

Full composite Ida: 10.799 km vs 10.812 km source, 112 reverse votes vs 146. Regreso: 11.041 km vs 11.087 km source, zero reverse votes vs 303 under the same full-shape audit, 98.92% of source samples within 30 m. Passing geometry checks does not prove the official street order or authorized bus movement.

Retry workflow `retry-local112.yml` preserves the three previously passing patches and tries only Ida-3 and Ida-4 with 50 m or 25 m candidate anchor spacing, smaller routing batches and endpoint snap diagnostics. No thresholds relaxed; no production GTFS or stop assignment modified. The artifacts expire on 2026-12-16.
