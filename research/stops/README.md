# Stop inventory research

- SETP confirms completed field georeferencing: https://www.setpneiva.gov.co/12-obras/184-setp-avanza-en-proceso-de-georeferenciaci%C3%B3n-de-paraderos.html
- Municipality confirms signs carry stop number, name, address and route numbers: https://www.alcaldianeiva.gov.co/NuestraAlcaldia/SalaDePrensa/Paginas/NEIVA-CERCA-DE-50-PARADEROS-HAN-SIDO-VANDALIZADOS.aspx
- 2024 management report p.73: contract 067 received 2024-04-21, liquidated 2024-10-07; four terminals and 579 pieces of stop furniture, not necessarily 579 distinct boarding locations. https://www.setpneiva.gov.co/sites/default/files/documentos/planeacion/INFORME-DE-GESTIN_VIGENCIA-2024.pdf#page=73
- Supervision procurement CM 02 DE 2023 / CO1.NTC.4205335: https://colombialicita.com/licitacion/212008223 ; listed document "2. Anexo Técnico CCE-EICP-IDI-22 v3 - INTERV PARADEROS (DEF).pdf". SECOP link led to login; document contents not retrieved. Seek final as-built georeferenced stop inventory, installation sheets and route-stop assignments for 067 and 068.
- 2025 UNAD applied project explicitly describes a web app with routes and stops: https://repository.unad.edu.co/handle/10596/72684 ; technical manual wagonzalezsi.pdf inaccessible via web retrieval; deployment and dataset not verified.
- Official Google My Maps stop map returned 404; no official coordinates recovered.
- OSM inventory: query bounding box covering all app route candidate geometries plus margin. Stop features are candidates, not verified boarding points; retain tags and source IDs, review platform/stop_position pairs and travel direction before assigning to a route. Do not generate imaginary stops or use Flex without evidence of flexible boarding.
