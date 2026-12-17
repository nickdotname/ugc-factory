# Experiments

Updated by studio/learn.py. Each style against the page's other styles in the same lane (median views; trials
against trials). A verdict needs 5 posts: winning is 1.3x the others or better, losing 0.6x or worse. (new) = started within
21 days or marked `experiment: true` in nightly.yaml.

| page | style | lane | posts | median views | others | ratio | sends/1k | verdict |
|---|---|---|---|---|---|---|---|---|
| ascii_art | ascii | normal | 75 | 210.0 | 394.0 | 0.53x | 2.44 | **losing** |
| ascii_art | cover_ascii (new) | normal | 20 | 394.0 | 210.0 | 1.88x | 2.2 | **winning** |
| ascii_cinema | cinema | normal | 37 | 91.0 | 126.0 | 0.72x | 0.45 | **level** |
| ascii_cinema | cover (new) | normal | 14 | 126.0 | 91.0 | 1.38x | 0.0 | **winning** |
| circle_atlas | reveal (new) | normal | 38 | 174.5 | None | - | 0.24 | **running** |
| cq_band | band | normal | 37 | 104.0 | 112.0 | 0.93x | 2.91 | **level** |
| cq_band | cover_band (new) | normal | 2 | 91.0 | 112.0 | 0.81x | 0.0 | **running** |
| cq_band | cursor | normal | 19 | 118.0 | 108.0 | 1.09x | 0.44 | **level** |
| cq_band | cutout | normal | 19 | 108.0 | 112.0 | 0.96x | 4.58 | **level** |
| cq_band | lofi | normal | 29 | 112.0 | 108.0 | 1.04x | 5.47 | **level** |
| cq_band | mv (new) | normal | 2 | 114.0 | 108.0 | 1.06x | 0.0 | **running** |
| cq_producer | mv (new) | normal | 8 | 41.0 | 55.0 | 0.75x | 0.0 | **level** |
| cq_producer | producer | normal | 63 | 55.0 | 41.0 | 1.34x | 0.26 | **winning** |
| earth_data | earth | normal | 105 | 174.0 | None | - | 0.47 | **running** |
| glitch_archive | glitch | normal | 40 | 86.0 | None | - | 2.04 | **running** |
| illusions | depth (new) | normal | 2 | 1645.0 | 1757.0 | 0.94x | 0.0 | **running** |
| illusions | illusion | normal | 111 | 1757.0 | 1645.0 | 1.07x | 0.24 | **level** |
| nick_studio | type | normal | 30 | 26.0 | None | - | 1.11 | **running** |
| nostalgia | dream (new) | normal | 7 | 44.0 | 29.0 | 1.52x | 0.0 | **winning** |
| nostalgia | liminal | normal | 39 | 29.0 | 44.0 | 0.66x | 0.14 | **level** |
| nyc_daily | nyc | normal | 43 | 94.0 | None | - | 0.78 | **running** |
| petri_dish | alife | normal | 33 | 198.0 | 2568.0 | 0.08x | 0.95 | **losing** |
| petri_dish | ebru (new) | normal | 1 | 264.0 | 1383.0 | 0.19x | 0.0 | **running** |
| petri_dish | satisfy (new) | normal | 43 | 2568.0 | 198.0 | 12.97x | 0.01 | **winning** |
| petri_dish | turing (new) | normal | 1 | 353.0 | 1383.0 | 0.26x | 0.0 | **running** |
| physics_sims | fluid | normal | 64 | 162.5 | 183.5 | 0.89x | 0.94 | **level** |
| physics_sims | marble (new) | normal | 2 | 151.0 | 183.5 | 0.82x | 0.0 | **running** |
| physics_sims | physics | normal | 32 | 183.5 | 162.5 | 1.13x | 1.4 | **level** |
| physics_sims | smoke (new) | normal | 1 | 143.0 | 173.0 | 0.83x | 0.0 | **running** |
| physics_sims | stopit (new) | normal | 19 | 201.0 | 162.5 | 1.24x | 0.42 | **level** |
| psy_station | collage | normal | 12 | 78.0 | 46.0 | 1.70x | 3.62 | **winning** |
| psy_station | psy | normal | 64 | 46.0 | 78.0 | 0.59x | 9.2 | **losing** |
| retro_arcade | retro | normal | 18 | 60.0 | None | - | 0.0 | **running** |
| rocket_league | rocket | normal | 29 | 143.0 | None | - | 3.64 | **running** |
| stare_lab | hue (new) | normal | 17 | 1594.0 | 198.5 | 8.03x | 0.22 | **winning** |
| stare_lab | measure (new) | normal | 1 | 1722.0 | 896.25 | 1.92x | 0.0 | **running** |
| stare_lab | stare (new) | normal | 40 | 198.5 | 1594.0 | 0.12x | 0.09 | **losing** |
| tiny_code | tinycode | normal | 74 | 1040.0 | None | - | 1.59 | **running** |
| vintage_archive | vintage | normal | 17 | 54.0 | None | - | 3.92 | **running** |

## Knobs inside the experiments

Each value of each knob of a style marked `experiment: true`, against that style's median views in the same lane. Same
thresholds as above; `retired` = learn.py stopped choosing it.

| page | style | knob | value | lane | posts | median views | style | ratio | verdict |
|---|---|---|---|---|---|---|---|---|---|
| none yet | | | | | | | | | |

## nycfeel coverage (nyc.daily.aesthetic)

How often each format, neighbourhood, borough and event has been made (studio/nycfeel_places.py). Their views are in the knob table above (knobs format, hood, event, borough, caption).

- format: montage 8
- borough: bronx 3, mixed 2, brooklyn 2, queens 1
- event: none yet
- hood: none yet
- never shown: astoria, bayridge, bedstuy, brighton, bushwick, chinatown, concourse, coney, corona, crownheights, dumbo, eastvillage, flatbush, flushing, fordham, greenpoint, harlem, heights, hellskitchen, huntspoint, inwood, jacksonhts, kingsbridge, les, lic, longwood, midland, midtown, motthaven, newdorp, pelhambay, portrichmond, ridgewood, rockaway, stapleton, stgeorge, sunsetpark, washheights, williamsburg, woodside

