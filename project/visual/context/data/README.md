# Context data

| File | What | Source and licence |
| --- | --- | --- |
| `RHQ-DGM1-2m.asc.gz` | Terrain heights round the site, 2 m grid, EPSG:25832, metres above sea level (DHHN2016) | Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (https://www.govdata.de/dl-de/by-2-0). Changed: DGM1 tiles 449_5428 and 451_5428 merged, clipped to 450 900–452 300 E, 5 428 600–5 429 700 N, averaged to 2 m, converted to an ASCII grid and compressed. |
| `RHQ-context.osm.gz` | Buildings, streets, railways, water and land use round the harbour, fetched through the Overpass API on 2026-12-16 | © OpenStreetMap contributors, Open Database Licence (https://www.openstreetmap.org/copyright) |

`../context.json` is made from `RHQ-context.osm.gz` by `../prepare.py`, and is under the ODbL too.
