# Places for the `made` films ("invented in new york")

One `<place>.json` a film: the state, the song and its drop, the things (label, town, year, lat/lon), where the camera stands. A new state is a new file plus
its outline (`python scripts/build_made.py outline FIPS states-10m.json studio/data/made/<place>`), its ground (`ground <place>`, on Actions, kept on
branch `swarm-earth-out`) and, for a thing not drawn yet, a function in `studio/madein/things.py`. Every fact needs two sources; label only what they say.

- Outline: US Census Bureau shapes (public domain) through us-atlas (ISC).
- Picture: Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2016 & 2017), CC BY 4.0, the 2016
  mosaic only. Changed here: resized, relit, recoloured, clouds and open sea filled in. **The caption has to carry this credit.**
- Heights: Copernicus DEM GLO-90, (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union
  and ESA; all rights reserved. Hills are drawn 6 times as high.
