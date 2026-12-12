# MoviNeiva stop and route research — 2026-12-09

Source: Walter Alejandro González Silva, Herramienta de consulta para la movilidad en transporte público en Neiva / Huila, UNAD (2025), https://repository.unad.edu.co/handle/10596/72684. Technical manual pp. 56, 102–105, 118–119 identifies local GeoJSON assets and deployment at https://walejandrogs.github.io/movineiva/.

Public upstream repository: https://github.com/walejandrogs/movineiva
Pinned gh-pages commit: cb5fc5c1e3f814f49a4237ddf98b095d4d4dc0f1 (2025-05-08).
Stop asset: https://raw.githubusercontent.com/walejandrogs/movineiva/cb5fc5c1e3f814f49a4237ddf98b095d4d4dc0f1/assets/routes/paraderos.geojson
Stop blob: a72f5dba2873bd88712b8ddb0c8f26e90026d753.

Verified directly through GitHub: FeatureCollection, 581 Point features, 578 distinct coordinate tuples, 3 excess exact duplicates; properties empty. No official stop IDs, names or route assignments. The count is close to 579 pieces of stop furniture in the official 2024 report, but this does not prove equivalence or official provenance. Upstream tree includes all 34 route files (17 IDs, Ida and Regreso). Same assets exist under src/assets/routes on main. Shapes not yet individually validated.

No repository license identified in metadata or tree. Obtain permission and clarify original data provenance before redistribution. The public research repo stores links, methodology and aggregate metrics rather than copying the upstream dataset.

Next: validate coordinates and deduplication, compare the two candidate shape sources, project stops onto each route in both directions with distance and side-of-road diagnostics; compare OSM names and IDs where available. Geometric proximity does not prove boarding permission. Do not generate imaginary stops, or infer names or assign stops to both directions automatically. Service windows and frequencies remain unresolved.

## Reuse decision — 2026-12-12

The project maintainer confirmed reuse is permitted for Neiva. Retain the above author, thesis, repository and commit attribution and applicable licensing obligations. The earlier license-search finding is retained as historical context, not a current release blocker. Archive only the frozen generator inputs needed to reproduce the editor draft; do not treat reuse permission as validation of stop assignments or service.
