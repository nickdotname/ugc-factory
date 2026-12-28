# Where the data comes from

Everything drawn in these videos is real and taken fresh each morning by `studio/earthdata.py`.

| What | Source | Terms |
|---|---|---|
| Satellites (orbits) | [CelesTrak](https://celestrak.org) GP data, active satellites, propagated with SGP4 | free to use, credited on screen |
| Airliners (positions) | [ADSB.lol](https://adsb.lol) public API, by aircraft type | Open Database License 1.0: credited on screen ("ADSB.lol (ODbL)") |
| Earthquakes | [USGS](https://earthquake.usgs.gov) M2.5+ feed, past 30 days | US government work, public domain |
| Fire detections (scene `fires`) | [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov) MODIS Collection 6.1 near-real-time, global, last 24 h CSV | NASA open data (no restrictions on reuse; credited on screen "NASA FIRMS (MODIS)") |
| Aurora forecast (scene `aurora`) | [NOAA SWPC](https://www.swpc.noaa.gov) OVATION 30-minute forecast and planetary K index (JSON) | US government work, public domain |
| Fireballs (scene `fireballs`) | [NASA/JPL CNEOS](https://cneos.jpl.nasa.gov/fireballs/) Fireball Data API | US government work, public domain; credited as "reported by US Government sensors" |
| Tropical storm tracks (scene `storms`) | [NOAA NCEI IBTrACS v4](https://www.ncei.noaa.gov/products/international-best-track-archive), last-three-years list; 1-minute winds from the US agencies | US government product, free to use with credit; newest tracks are provisional (said on screen) |
| Day length (scene `daylight`) | computed from the date with NOAA's solar-calculator equations | a calculation, no data file |
| Countries, cities (fires, fireballs, aurora, daylight, quakes by city) | [Natural Earth](https://www.naturalearthdata.com) 1:50m countries, 1:10m populated places (`studio/earthdata/countries.json.gz`, `places.json`) | public domain |
| Store counts per state (style `duel`) | [All The Places](https://alltheplaces.xyz) (CC0) via scripts/fetch_duel_data.py; the hand-checked files cite company store locators (github.com/stiles/locations) | facts; source credited on screen |
| Lighthouses, ski areas (style `duel`) | OpenStreetMap via Overpass | ODbL: credited on screen |
| US states (style `duel`) | Natural Earth 1:50m admin-1 | public domain |
| Rivers (style `drops`) | [HydroRIVERS v1.0](https://www.hydrosheds.org/products/hydrorivers) (HydroSHEDS, WWF) | free, commercial use included, with attribution (`studio/data/drops/README.md`); credited on screen. Not to be passed on as a data set: only pictures and routes made from it are in the repo |
| Ground, 30 and 90 m (style `drops`) | [Copernicus DEM GLO-30 / GLO-90](https://registry.opendata.aws/copernicus-dem/) (DLR, Airbus, ESA) | free with attribution; credited on screen |
| Big lakes, towns (style `drops`) | Natural Earth 1:10m lakes and populated places | public domain |
| Pictures of the ground (style `drops`) | [Sentinel-2 cloudless 2016](https://s2maps.eu) by EOX | CC BY 4.0 (2016 only; later years are non-commercial); credited on screen |
| Coastlines, land | [Natural Earth](https://www.naturalearthdata.com) 1:50m / 1:110m | public domain |

Not used: OpenSky Network and ADS-B Exchange (their live data is for non-commercial use only); TeleGeography's submarine cable map (CC BY-NC-SA) and Blitzortung lightning (non-commercial) for the same reason.
