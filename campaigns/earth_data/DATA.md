# Where the data comes from

Everything drawn in these videos is real and taken fresh each morning by `studio/earthdata.py`.

| What | Source | Terms |
|---|---|---|
| Satellites (orbits) | [CelesTrak](https://celestrak.org) GP data, active satellites, propagated with SGP4 | free to use, credited on screen |
| Airliners (positions) | [ADSB.lol](https://adsb.lol) public API, by aircraft type | Open Database License 1.0: credited on screen ("ADSB.lol (ODbL)") |
| Earthquakes | [USGS](https://earthquake.usgs.gov) M2.5+ feed, past 30 days | US government work, public domain |
| Store counts per state (style `duel`) | [All The Places](https://alltheplaces.xyz) (CC0) via scripts/fetch_duel_data.py; the hand-checked files cite company store locators (github.com/stiles/locations) | facts; source credited on screen |
| Lighthouses, ski areas (style `duel`) | OpenStreetMap via Overpass | ODbL: credited on screen |
| US states (style `duel`) | Natural Earth 1:50m admin-1 | public domain |
| Coastlines, land | [Natural Earth](https://www.naturalearthdata.com) 1:50m / 1:110m | public domain |

Not used: OpenSky Network and ADS-B Exchange (their live data is for non-commercial use only).
