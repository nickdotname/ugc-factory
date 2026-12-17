# Experiments

Updated by studio/learn.py. Each style against the page's other styles in the same lane (median views; trials
against trials). A verdict needs 5 posts: winning is 1.3x the others or better, losing 0.6x or worse. (new) = started within
21 days or marked `experiment: true` in nightly.yaml.

| page | style | lane | posts | median views | others | ratio | sends/1k | verdict |
|---|---|---|---|---|---|---|---|---|
| ascii_art | ascii | normal | 75 | 210.0 | 277.0 | 0.76x | 2.44 | **level** |
| ascii_art | cover_ascii (new) | normal | 17 | 277.0 | 210.0 | 1.32x | 1.7 | **winning** |
| ascii_cinema | cinema | normal | 37 | 91.0 | 125.0 | 0.73x | 0.45 | **level** |
| ascii_cinema | cover (new) | normal | 13 | 125.0 | 91.0 | 1.37x | 0.0 | **winning** |
| circle_atlas | reveal (new) | normal | 37 | 175.0 | None | - | 0.25 | **running** |
| cq_band | band | normal | 37 | 104.0 | 112.0 | 0.93x | 2.91 | **level** |
| cq_band | cover_band (new) | normal | 2 | 91.0 | 112.0 | 0.81x | 0.0 | **running** |
| cq_band | cursor | normal | 19 | 118.0 | 109.0 | 1.08x | 0.44 | **level** |
| cq_band | cutout | normal | 18 | 109.0 | 112.0 | 0.97x | 4.83 | **level** |
| cq_band | lofi | normal | 28 | 112.0 | 109.0 | 1.03x | 5.29 | **level** |
| cq_band | mv (new) | normal | 2 | 114.0 | 109.0 | 1.05x | 0.0 | **running** |
| cq_producer | mv (new) | normal | 8 | 41.0 | 51.0 | 0.80x | 0.0 | **level** |
| cq_producer | producer | normal | 62 | 51.0 | 41.0 | 1.24x | 0.26 | **level** |
| earth_data | earth | normal | 102 | 176.5 | None | - | 0.48 | **running** |
| glitch_archive | glitch | normal | 40 | 85.0 | None | - | 2.04 | **running** |
| illusions | depth (new) | normal | 1 | 1819.0 | 1766.5 | 1.03x | 0.0 | **running** |
| illusions | illusion | normal | 108 | 1766.5 | None | - | 0.24 | **running** |
| nick_studio | type | normal | 29 | 27.0 | None | - | 1.15 | **running** |
| nostalgia | dream (new) | normal | 7 | 44.0 | 29.0 | 1.52x | 0.0 | **winning** |
| nostalgia | liminal | normal | 39 | 29.0 | 44.0 | 0.66x | 0.14 | **level** |
| nyc_daily | nyc | normal | 43 | 94.0 | None | - | 0.78 | **running** |
| petri_dish | alife | normal | 33 | 198.0 | 2564.0 | 0.08x | 0.95 | **losing** |
| petri_dish | satisfy (new) | normal | 42 | 2564.0 | 198.0 | 12.95x | 0.01 | **winning** |
| physics_sims | fluid | normal | 63 | 160.0 | 183.5 | 0.87x | 0.95 | **level** |
| physics_sims | marble (new) | normal | 2 | 149.0 | 183.5 | 0.81x | 0.0 | **running** |
| physics_sims | physics | normal | 32 | 183.5 | 160.0 | 1.15x | 1.4 | **level** |
| physics_sims | stopit (new) | normal | 18 | 217.0 | 160.0 | 1.36x | 0.44 | **winning** |
| psy_station | collage | normal | 12 | 78.0 | 46.0 | 1.70x | 3.62 | **winning** |
| psy_station | psy | normal | 64 | 46.0 | 78.0 | 0.59x | 9.2 | **losing** |
| retro_arcade | retro | normal | 18 | 60.0 | None | - | 0.0 | **running** |
| rocket_league | rocket | normal | 29 | 143.0 | None | - | 3.64 | **running** |
| stare_lab | hue (new) | normal | 16 | 1582.5 | 198.5 | 7.97x | 0.19 | **winning** |
| stare_lab | measure (new) | normal | 1 | 1722.0 | 890.5 | 1.93x | 0.0 | **running** |
| stare_lab | stare (new) | normal | 38 | 198.5 | 1582.5 | 0.13x | 0.1 | **losing** |
| tiny_code | tinycode | normal | 71 | 1118.0 | None | - | 1.61 | **running** |
| vintage_archive | vintage | normal | 17 | 54.0 | None | - | 3.92 | **running** |

## Knobs inside the experiments

Each value of each knob of a style marked `experiment: true`, against that style's median views in the same lane. Same
thresholds as above; `retired` = learn.py stopped choosing it.

| page | style | knob | value | lane | posts | median views | style | ratio | verdict |
|---|---|---|---|---|---|---|---|---|---|
| none yet | | | | | | | | | |
