# Experiments

Updated by studio/learn.py. Each style against the page's other styles in the same lane (median views; trials
against trials). A verdict needs 5 posts: winning is 1.3x the others or better, losing 0.6x or worse. (new) = started within
21 days or marked `experiment: true` in nightly.yaml.

| page | style | lane | posts | median views | others | ratio | sends/1k | verdict |
|---|---|---|---|---|---|---|---|---|
| ascii_art | ascii | normal | 77 | 213.0 | 394.0 | 0.54x | 2.38 | **losing** |
| ascii_art | cover_ascii (new) | normal | 21 | 394.0 | 213.0 | 1.85x | 2.06 | **winning** |
| ascii_art | sides (new) | normal | 1 | 399.0 | 303.5 | 1.31x | 0.0 | **running** |
| ascii_cinema | cinema | normal | 37 | 91.0 | 127.0 | 0.72x | 0.45 | **level** |
| ascii_cinema | cover (new) | normal | 15 | 127.0 | 91.0 | 1.40x | 0.0 | **winning** |
| ascii_cinema | sides (new) | normal | 1 | 126.0 | 109.0 | 1.16x | 0.0 | **running** |
| circle_atlas | reveal | normal | 39 | 175.0 | None | - | 0.24 | **running** |
| cq_band | band | normal | 37 | 104.0 | 114.0 | 0.91x | 2.91 | **level** |
| cq_band | cover_band (new) | normal | 3 | 117.0 | 112.0 | 1.04x | 0.0 | **running** |
| cq_band | cursor | normal | 19 | 118.0 | 112.0 | 1.05x | 0.44 | **level** |
| cq_band | cutout | normal | 19 | 108.0 | 114.0 | 0.95x | 4.58 | **level** |
| cq_band | lofi | normal | 30 | 112.0 | 114.0 | 0.98x | 5.29 | **level** |
| cq_band | mv (new) | normal | 2 | 114.0 | 112.0 | 1.02x | 0.0 | **running** |
| cq_producer | mv (new) | normal | 8 | 41.0 | 55.5 | 0.74x | 0.0 | **level** |
| cq_producer | producer | normal | 64 | 55.5 | 41.0 | 1.35x | 0.26 | **winning** |
| earth_data | earth | normal | 108 | 176.5 | None | - | 0.46 | **running** |
| glitch_archive | glitch | normal | 41 | 90.0 | None | - | 1.99 | **running** |
| illusions | angle (new) | normal | 1 | 251.0 | 1703.0 | 0.15x | 0.0 | **running** |
| illusions | depth (new) | normal | 2 | 1649.0 | 1757.0 | 0.94x | 0.0 | **running** |
| illusions | illusion | normal | 113 | 1757.0 | 1649.0 | 1.07x | 0.24 | **level** |
| illusions | lift (new) | normal | 1 | 1673.0 | 1703.0 | 0.98x | 0.0 | **running** |
| illusions | sides (new) | normal | 1 | 175.0 | 1703.0 | 0.10x | 0.0 | **running** |
| nick_studio | type | normal | 30 | 26.0 | None | - | 1.11 | **running** |
| nostalgia | dream (new) | normal | 8 | 45.5 | 29.0 | 1.57x | 0.0 | **winning** |
| nostalgia | liminal | normal | 39 | 29.0 | 45.5 | 0.64x | 0.14 | **level** |
| nyc_daily | nyc | normal | 44 | 90.0 | None | - | 0.76 | **running** |
| petri_dish | alife | normal | 33 | 198.0 | 2563.0 | 0.08x | 0.95 | **losing** |
| petri_dish | ebru (new) | normal | 1 | 267.0 | 1380.5 | 0.19x | 0.0 | **running** |
| petri_dish | satisfy (new) | normal | 47 | 2563.0 | 198.0 | 12.94x | 0.01 | **winning** |
| petri_dish | turing (new) | normal | 1 | 361.0 | 1380.5 | 0.26x | 0.0 | **running** |
| physics_sims | fluid | normal | 65 | 165.0 | 167.75 | 0.98x | 0.92 | **level** |
| physics_sims | marble (new) | normal | 3 | 152.0 | 174.25 | 0.87x | 0.0 | **running** |
| physics_sims | physics | normal | 32 | 183.5 | 158.5 | 1.16x | 1.4 | **level** |
| physics_sims | smoke (new) | normal | 2 | 128.5 | 174.25 | 0.74x | 0.0 | **running** |
| physics_sims | stopit | normal | 20 | 218.5 | 158.5 | 1.38x | 0.4 | **winning** |
| psy_station | collage | normal | 12 | 78.0 | 45.0 | 1.73x | 3.62 | **winning** |
| psy_station | psy | normal | 65 | 45.0 | 78.0 | 0.58x | 9.05 | **losing** |
| retro_arcade | retro | normal | 18 | 60.0 | None | - | 0.0 | **running** |
| rocket_league | rocket | normal | 29 | 143.0 | None | - | 3.64 | **running** |
| stare_lab | hue (new) | normal | 17 | 1595.0 | 567.25 | 2.81x | 0.22 | **winning** |
| stare_lab | measure (new) | normal | 2 | 936.0 | 896.75 | 1.04x | 0.0 | **running** |
| stare_lab | stare | normal | 40 | 198.5 | 1265.5 | 0.16x | 0.09 | **losing** |
| tiny_code | tinycode | normal | 78 | 1040.0 | None | - | 1.62 | **running** |
| vintage_archive | vintage | normal | 17 | 54.0 | None | - | 3.92 | **running** |

## Knobs inside the experiments

Each value of each knob of a style marked `experiment: true`, against that style's median views in the same lane. Same
thresholds as above; `retired` = learn.py stopped choosing it.

| page | style | knob | value | lane | posts | median views | style | ratio | verdict |
|---|---|---|---|---|---|---|---|---|---|
| none yet | | | | | | | | | |

## nycfeel coverage (nyc.daily.aesthetic)

How often each format, neighbourhood, borough and event has been made (studio/nycfeel_places.py). Their views are in the knob table above (knobs format, hood, event, borough, caption).

- format: montage 10
- borough: bronx 3, mixed 2, brooklyn 2, queens 2, manhattan 1
- event: none yet
- hood: none yet
- never shown: astoria, bayridge, bedstuy, brighton, bushwick, chinatown, concourse, coney, corona, crownheights, dumbo, eastvillage, flatbush, flushing, fordham, greenpoint, harlem, heights, hellskitchen, huntspoint, inwood, jacksonhts, kingsbridge, les, lic, longwood, midland, midtown, motthaven, newdorp, pelhambay, portrichmond, ridgewood, rockaway, stapleton, stgeorge, sunsetpark, washheights, williamsburg, woodside

