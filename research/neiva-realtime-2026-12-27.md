# Neiva: GTFS-Realtime investigation

Date: 2026-12-27. Scope: MIGO / SETP Transfederal, InfoBusetas and
MoviNeiva. **Result: no verified source of operational vehicle positions,
trip updates or structured service alerts.** The third-party route catalog
is still public; official fleet-management and passenger-information systems
are planned/being implemented. No static GTFS changes or production polling.

## 1. InfoBusetas route JSON

Existing [December 9 investigation](infobusetas/findings.md) identified
the public Neiva route catalog in the InfoBusetas/Yopal project. The exact
known rider-facing URL was tested once, without authentication, writes,
enumerating database branches or accessing passenger/driver information:

`https://rutas-busetas-yopal-default-rtdb.firebaseio.com/features/neiva/rutas.json`

[HTTP capture metadata](neiva-realtime-http-2026-12-27.json): HTTP 200,
256,362 bytes, retrieval completed 09:16:14 UTC (04:16:14 COT).
The [aggregate audit](neiva-realtime-audit-2026-12-27.json) records the source
SHA-256 and schema. No raw third-party data or geometry is committed.

| Field group | Observed |
| --- | --- |
| Route identity | nameRoute (Ruta NNN), numRuta (internal index, 1–17), enabled |
| Geometry | salida and llegada arrays; 3,993 and 3,794 coordinate pairs respectively |
| Null/invalid geometry items | 9 in each direction |
| Coordinate arrays with 3 elements | 2,110 salida, 2,061 llegada; first two values are lon/lat; third value not interpreted |
| Schedule | horarioLunVie, horarioSab, horarioDomFest |
| Headways | frecuenciaLunVie, frecuenciaSab, frecuenciaDomFest |
| Text references | sitios, sitiosExtend |

All 17 records have enabled=true. This indicates catalog visibility, not
that a corresponding bus is operating. All 51 frequency fields are x;
all weekday windows are 05:00–10:00, Saturday same except one 05:00–05:00,
and Sundays/holidays 05:00–08:00. The same aggregate counts and values were
observed on 9 December; this is not a byte-for-byte comparison, nor proof
of unchanged geometry. Do not treat these as verified departure windows.
No individual vehicle, measured GPS time, journey identity, stop prediction
or operational alert field occurs in this response. The geometry is a fixed
route description, distinct from vehicle telemetry. Firebase being a
realtime database is not evidence that the route catalog supplies GTFS-RT.

## 2. MoviNeiva and other app leads

[MoviNeiva](https://github.com/walejandrogs/movineiva), Walter Alejandro
González Silva, UNAD 2025, is a public Angular/Leaflet research application
(see [prior source provenance](stops/movineiva.md)). The repository's
main-branch services (commit `94edbdcbbfb650fdd8f3a397156a18f0ad6edd06`) and map/filter components were reviewed. In
`src/app/services/routes.service.ts` routes and stops load local GeoJSON
assets; `neighborhood.service.ts` loads neighborhood GeoJSON.
`map.service.ts` displays OpenStreetMap tiles and uses browser
navigator.geolocation getCurrentPosition/watchPosition for the rider's
device location; no public fleet-position API is present in those reviewed
paths. Map and filter components subscribe to local asset requests to
display and combine routes. Do not confuse traveler geolocation or
interactive maps with live bus positions. Do not request the rider's
geolocation for this investigation.

Other leads:

- [Busetas Neiva by Terfess](https://www.appbrain.com/app/busetas-neiva/com.terfess.busetasneiva),
  Android package com.terfess.busetasneiva, version 1.0.2 (2024-11-25),
  advertised tracking, but AppBrain reports removal from Play on 2024-12-05.
  That listing is secondary evidence only. No APK for this application
  was identified in the user's saved files, so no binary inspection or
  API validation was performed; there is no established link to InfoBusetas.
- [APPMIGO (UNAL interdisciplinary project, 2025-1)](https://tpi.unal.edu.co/index.php/proyecto/appmigo/)
  describes realtime alerts, but the stated aim is prototyping a rider app.
  No verified official release or alert endpoint found.
- [MIGO's 2024 announcement](https://www.setpneiva.gov.co/noticias/347-usuarios-de-transporte-publico-podran-conocer-las-rutas-a-traves-de-internet)
  describes route maps and itinerary text. The former domain setpmigo.com
  is no longer the operator's site, per the repository README; use archives
  only. Do not visit or query the unrelated current domain.

## 3. Official SGCF, SRC and SIU rollout

Primary evidence distinguishes planned capability from deployment:

- [Municipal introduction (2023)](https://www.alcaldianeiva.gov.co/NuestraAlcaldia/SaladePrensa/Paginas/AS%C3%8D-SER%C3%81-EL-ARRANQUE-DEL-SISTEMA-ESTRAT%C3%89GICO-DE-TRANSPORTE-P%C3%9ABLICO-EN-NEIVA.aspx):
  passenger-facing real-time tracking was proposed alongside fleet control.
- [CONPES 4178, p.42](https://colaboracion.dnp.gov.co/CDT/Conpes/Econ%C3%B3micos/4178.pdf#page=42):
  Phase 1 planned by December 2026 includes the SGCF (fleet control), SRC
  (fare collection), SIU (passenger information), and 60% of the proposed
  route network. Phase 2, planned for the first half of 2027, targets full
  technology and network implementation. Planned design is 19 routes,
  not the 17-route transition inventory. These are milestones, not verified
  completion or a GTFS-RT publication promise.
- [2025 management report, p.9](https://www.setpneiva.gov.co/images/pdf/Informes/Informe-de-Gestin-2025.pdf#page=9)
  describes restructuring technology components and incorporating budget
  resources in 2026.
- [PETI 2026, p.8](https://www.setpneiva.gov.co/images/pdf/Planes/seguimiento-plan-de-accion/PETI-2026.pdf#page=8)
  effective January 29 describes missing citizen-facing mobile tools and
  lack of advanced mission-specific platforms at that time.
- [Resolution 001 of 2026, p.8](https://www.setpneiva.gov.co/sites/default/files/documentos/planeacion/Resolucin-001-de-2026.pdf#page=8):
  COP 10.12 billion budgeted for the three systems and COP 880 million
  for supervision.
- [Budget execution report through July 31, 2026, p.7](https://www.setpneiva.gov.co/sites/default/files/documentos/dependencias/8685fa4edac0e6651b34bd8a.pdf#page=7)
  displays 0.0% execution for both lines. The report's cutoff is July,
  not the December research date; it cannot establish the latest status.
- [Operational policies updated November 22, 2026](https://www.setpneiva.gov.co/nosotros/politicas)
  describe implementing data-driven fleet monitoring and fare systems.
  No public operational SIU/SGCF API, vendor interface, or native GTFS-RT
  feed was verified in the reviewed sources. A procurement or implementation
  decision may exist outside the material found; do not conclude that no
  GPS devices are installed.

## 4. Static GTFS association

Released asset [v2026.12.22-1](https://github.com/ColombiaTransit/gtfs-neiva/releases/tag/v2026.12.22-1),
feed version 20261222, valid 2026-12-22 – 2027-03-21. Downloaded release
returned HTTP 200, 152,076 bytes. The audit reads the exact ZIP:

- 17 route IDs, 34 distinct shape IDs, 492 stops, 102 trips.
- 238 frequency rows, all exact_times=0.
- 17 of 17 InfoBusetas nameRoute labels uniquely match the GTFS route IDs.
  numRuta is an internal catalog index, not the public route ID.
- Each mapped route has two candidate GTFS shapes; no validated mapping
  of salida/llegada to GTFS direction or equivalence of geometry is implied.
  The 948/949 legal discrepancy and 112/13+18 relationship are preserved
  from prior research; the catalog and feed both use 949. MoviNeiva's labels
  also duplicate former 61 for route 247 and route 947, whereas this feed
  uses former 28 and 61 respectively. Use current public route number only
  and confirm legal/operator assignments before a live adapter.

Do not automatically migrate to a proposed 19-route network. Stop names,
stop associations, headways and running times in the feed are estimates.
An eventual official feed may require a refreshed route and stop crosswalk.

## 5. GTFS-RT feasibility and next actions

| Component | Current conclusion |
| --- | --- |
| VehiclePositions | No operational GPS payload observed; obtain SGCF/SIU rider-facing data |
| TripUpdates | No trip identity/stop ETA observed; estimated frequency templates cannot substitute |
| ServiceAlerts | Prototype and institutional announcements exist; no structured live alert feed verified |
| Native GTFS-RT | Not identified in the sources searched |

Request from SETP Transfederal (official contact
[info@setpneiva.gov.co](https://www.setpneiva.gov.co/contacto/formulario)):
actual SGCF/SRC/SIU commissioning and vendor status, a public or authorized
API/GTFS-RT URL and documentation, route/stop/vehicle identifiers, timestamps,
direction and trip-start semantics, refresh intervals and data sharing terms,
coverage of 17 transition vs 19 planned routes, and service-disruption feed.
A Spanish request draft is in [solicitud-gtfs-rt-neiva.md](solicitud-gtfs-rt-neiva.md).
It has not been sent.

If data become available: perform a bounded operating-hours test, then
validate freshness, assignment and shape/stop matching before constructing
VehiclePositions. Only publish TripUpdates when trip identity, stop progress
and arrival prediction are validated; publish Alerts only with confirmed
affected entities, text and validity. Do not create synthetic realtime
data from route coordinates or estimated headways.

Revisit during the first half of 2027 or after public commissioning news.
This is a research recommendation, not an automated task.

## Reproduce

With authorized local copies of the route catalog and release ZIP:

```sh
python research/tools/audit_neiva_realtime.py /path/to/catalog.json /path/to/gtfs-neiva.zip
python -m unittest discover -s research/tools -p test_neiva_realtime.py -v
```

Four offline unit tests passed. No source geometry, APK, device location,
or raw proprietary content is committed in this PR.
