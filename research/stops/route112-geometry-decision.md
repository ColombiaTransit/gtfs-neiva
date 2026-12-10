# Route 112 geometry decision — 2026-12-10

Source: [run 48481405013](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48481405013), artifact 16370543453 (neiva-local112-final-review).

User decision: fix zone 3 and accept the specific roundabout deviation in zone 4; do not keep optimizing minor metric differences.

- Ida-3: boundary extended from 7270 to 7350 m, OSM way 918876561, boundary road distance 1.59 m. Start/end snap 1.21/1.62 m; bidirectional P95 15.45/14.84 m; local reverse votes 53 -> 0. Passed existing screen.
- Ida-4: accept Glorieta Las Antípodas (OSM way 312274180) as a documented local exception. P95 candidate-to-source 31.39 m; all five samples above 30 m occur at the roundabout, outside P95 14.61 m; 53 forward ring steps and zero reverse steps. No general threshold change.
- All four Ida zones and one Regreso zone screened. Whole Ida reverse votes 146 -> 0; Regreso zero after prior correction. Adopt both composite_research_only geometries as the working geometry for subsequent stop matching. This is a geometry decision, not proof of official authorization, current service, boarding assignments or reuse permission.
- Keep other 32 shapes unchanged. Next: recompute stop candidate projection/side/order for 112 using the corrected composite geometries, compare with original 578-stop inventory, flag missing termini and long gaps. Preserve all uncertain stops; no invented stops. No production release until provenance and service data are resolved.

Artifact expires 2026-12-17. Raw third-party geometry remains in research artifacts pending reuse clearance.
