# Complete provisional stop pattern review — 2026-12-10

Source: [run 48481725377](https://github.com/ColombiaTransit/gtfs-neiva/actions/runs/48481725377), artifact 16371160182. All 34 directional patterns contain candidates; 1479 provisional pairs at 492 distinct stops out of 578, 86 unassigned. Other 32 patterns retained 1419 previous pairs; corrected route 112 adds 60 pairs (31 Ida, 29 Regreso).

| Direction | Geometry length m | Selected | Longest candidate gap m | Nearest start stop m | Nearest end stop m |
|---|---:|---:|---:|---:|---:|
| 112 Ida | 10911.12 | 31 | 1527.13 | 448.67 | 114.70 |
| 112 Regreso | 11041.47 | 29 | 1732.81 | 121.01 | 449.30 |

112 has three intervals over 1 km. The earlier uncorrected network review found 26 points beyond 100 m of both networks; that statistic is historical, not a recalculation after correction. The other unassigned stops need review for curbside and proximity ambiguity; absence from provisional patterns is not a deletion decision.

The 112 candidate screen uses corrected geometry distance, unlike the dual-original-source screen for the other directions. All assignments remain provisional, without official boarding confirmation. Do not invent terminal stops or repeatedly optimize geometry for small offsets. Next: review the 86 unassigned stops, distinguish network outliers from curbside exceptions and terminal gaps, then investigate service windows and frequencies. Data rights and official stop IDs/names remain unresolved. No production GTFS release.

Artifact expires 2026-12-17.
