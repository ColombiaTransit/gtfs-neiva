# Neiva frozen editor inputs — 2026-12-10

The project maintainer confirmed on 12 December 2026 that reuse of the Neiva source transit data is permitted for this project. Record that confirmation, retain attribution and applicable source-license obligations; this is not an independently verified blanket license. MoviNeiva geometry and stop provenance: Walter Alejandro González Silva, UNAD (2025), https://repository.unad.edu.co/handle/10596/72684, https://github.com/walejandrogs/movineiva, pinned commit cb5fc5c1e3f814f49a4237ddf98b095d4d4dc0f1. MIGO archived route descriptions and additional geometry research are documented in research/official-sources.md and research/stops/. OpenStreetMap contributors (ODbL) for routing and road context where used.

The source prerelease is an archive of only the exact generator inputs for v0.1.0-alpha.1, not a passenger GTFS. It contains the 1,479 frozen provisional stop-pattern associations, 578 stop candidates, approved route 112 correction files and 32 remaining pinned original shape files. It also contains the original build summary and file checksums. No app packages, credentials or unrelated source files are included.

Sources: Actions artifacts 16371160182, 16320845693 and 16370543453 from runs 48481725377, 48375510904 and 48481405013 respectively; upstream shapes verified against the original build summary. All geometry, stop assignments and service assumptions remain frozen for manual Datatools review. Source rights confirmation does not verify actual routes, operating schedules, or boarding permission.

The archive is separate from the existing editor prerelease and must not be marked latest. Its publication does not change the existing GTFS release. The generator should use this checksum-verified snapshot for future builds once archival success is confirmed.

## Archive publication and regeneration

The archive was successfully published in run 48992755752 at https://github.com/ColombiaTransit/gtfs-neiva/releases/tag/source-editor-20261210 . The ZIP SHA-256 is `92d7c1203cb8913575f401c4c8cabcd80296a25b7892fd6f0836e4ced70ce680`. The updated editor workflow downloads that pinned ZIP and verifies each internal file. It compares rebuilt CSV tables and frozen stop sequences against the original editor prerelease before running the canonical validator. No new release or route/stop edits are performed. The first reproduction run has not yet been verified.
