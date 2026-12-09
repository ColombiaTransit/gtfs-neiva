# Shape comparison — 2026-12-09
Source: https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48374130843 (artifact 16318278177, neiva-shape-review). Results from shape_comparison.csv and summary.json.
- 17 route labels, 34 directional pairs; salida matches Ida as a geometric corridor and llegada matches Regreso for all 17, but coordinate ordering is reversed in 29 pairs and same in 5. This is a relative ordering observation, not proof which source has correct travel direction. Verify against official itineraries and road direction before ordering stops.
- 20 pairs have zero maximum sampled deviation (rounded to 0.01 m); 14 others have bidirectional P95 at most 18.43 m. Likely shared source data; not independent validation. Length difference at most 2.02%.
- Local deviations above 50 m: 641 llegada (51.67 m), 949 salida (52.19 m), 949 llegada (108.24 m), 999 salida (86.89 m). Max endpoint difference after accounting for reversal 52.19 m. 949/948 legal label discrepancy remains.
- All 581 MoviNeiva stop features have valid coordinates in broad Neiva bounds; 3 excess exact duplicates; 578 unique points.
- Nearest network distance thresholds (cumulative, InfoBusetas / MoviNeiva / both): 15 m 500/489/487; 30 m 529/529/529; 50 m 538/538/538; 100 m 552/552/552. 26 points beyond 100 m of both. Counts are not boarding assignments.
- All 34 flagged high priority by initial screening because of relative reversal or skipped app items, not because all paths diverge. Separate direction validation from lateral alignment.
- MoviNeiva is a candidate reference baseline for further analysis, not a published feed or final source choice. No license found yet. Do not automatically reverse all geometries, assign stops on both sides, or remove outlier points.
- Previous OSM run 48371870915 returned HTTP 403. Still need external OSM/road/official-stop inventory checks.
