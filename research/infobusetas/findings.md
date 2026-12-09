# InfoBusetas Neiva research result — 2026-12-09

Sources: [InfoBusetas probe run 48370249927](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48370249927), artifact 16315679624; [Wayback archive recovery run 48364359988](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48364359988), artifact 16313283760. Both ZIPs inspected directly.

## Findings
- 17 route records, all enabled=true. numRuta is an array containing an internal index 1–17. nameRoute contains "Ruta NNN"; every one of the 17 MIGO IDs in maps.csv is represented once. The original probe's 17 unmatched result is a schema interpretation issue, not missing routes. 948/949 legal discrepancy remains; app label is 949.
- All 34 directional arrays contain geographic coordinates: 3993 salida + 3794 llegada = 7787 points; all within broad Neiva bounding box. Some arrays contain null/non-coordinate items (see comparison CSV). Lengths are sums of great-circle segment lengths after filtering non-coordinate items, not road-network distances or proof of valid bus alignment.
- All six schedule fields are populated syntactically but not usable as confirmed service: all 51 frequency values are x; all weekday windows 05:00–10:00, Saturday same except app ID 1 (05:00–05:00); Sundays/holidays 05:00–08:00. Likely placeholders. Do not infer PM or extrapolate.
- sitios and sitiosExtend are text references, not official stop coordinates.

## Cross-source comparison method
Extract official Ida/Vuelta text from archived Elementor HTML, decompressing gzip payloads where required. Normalize accents, case, punctuation, and abbreviations cra/crr/kr, cll/cl, av. Tokenize alphanumerics. Compare app sitiosExtend with concatenated official Ida and Vuelta using Python difflib.SequenceMatcher(autojunk=False). Score each app route against all 17 official routes. All 17 nameRoute matches are also the highest text score. Scores measure ordered text similarity, not shape agreement; review routes 999 (0.617) and 949 (0.782) first. Shared or copied source text is possible; this is not independent confirmation of current operations.
- Terminal gap A = distance from first salida point to last llegada point; B = last salida to first llegada. Rounded meters. Prioritize review for 910 (68 m), 246 (77 m), 210 (50 m); gaps may be legitimate separate terminal locations.
- Official historical names/alignments, app geometry and current legal route status must be reconciled before publication. Source reuse permission still unverified. Keep raw third-party data out of committed public research files for now. No production GTFS or verified frequency schedule exists yet.
