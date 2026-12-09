# InfoBusetas Neiva research

Candidate third-party public transit information source, identified during the Yopal app research. The public route endpoint is https://rutas-busetas-yopal-default-rtdb.firebaseio.com/features/neiva/rutas.json . No credentials, writes, or other database paths are used.

Run the "Research InfoBusetas Neiva" workflow. It captures the source response, records source URL, retrieval time and hash, inventories raw timetable/frequency fields and geometry, and compares current/former route numbers against the 2024 SETP MIGO inventory. 948/949 is explicitly unresolved; 13/18 are candidates for 112. Match by number does not establish equivalent paths, direction, current service, or authorization.

The artifact is research only. Confirm reuse rights and compare against official route descriptions and applicable resolutions before publishing derived geometries or service data. Do not equate reference points (sitios) with official boarding stops. No GTFS is generated or released by this workflow.
