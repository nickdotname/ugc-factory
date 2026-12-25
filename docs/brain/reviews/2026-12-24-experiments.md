# Experiments, 2026-12-24

Back to [[../learning]]. Read off `studio/EXPERIMENTS.md` / `studio/experiments.json` on main (learn.py, 2026-12-24). Rule:
winning (1.3x+, 5+ posts) gets +1 a night; losing (0.6x or worse, 8+ posts) loses its weakest knob values or a slot;
running / level is left alone. One change a page a day; pages already moved today are not touched twice: algorithm.races
(#661, vacuum's second slot), illusions / hue (#666 Muse builder), zoom.into.art and psychedelic.station (#660).

## Changed

| page | style | verdict | numbers | change |
|---|---|---|---|---|
| earth.data.live | track | winning | 1,724 vs 202 (8.53x, n=9, 2 new); 9 of 9 passed 800 | per_night 2 -> 3, style_quota track 3, posts_per_day 10 -> 11 (max_buffer_queue 20 -> 22). Next in line since 12-23 |
| 8bit.tests | oddone / tests8 | winning / losing | oddone 2,569 vs 813 (3.16x, n=12, 1 new; 11 of 12 past 800); tests8 153 vs 2,021 (0.08x, n=62) | tests8's slot to oddone: oddone 4 -> 5, tests8 2 -> 1 (style_quota too); posts_per_day stays 8 |
| retro.vibes.arcade | brick | winning (was level) | 136 vs 94 (1.45x, n=7); none past 800 | per_night 1 -> 2, style_quota brick 2, posts_per_day 7 -> 8 (max_buffer_queue 14 -> 16) |

## Looked at and left alone

- **nostalgia.hub.vhs defrag** flipped losing -> winning: 155 vs 50 (3.13x, n=9). The split is the look: `classic` 6 median (n=5, 0.04x),
  `rainbow` 175 (n=4). It is at 0 since Dylan's 12-22 "nostalgia to its best formats", so it is not switched back here: proposal below.
- **nostalgia memory** 2.69x (n=6): raised 12-22 and 12-23. **dream** now losing 0.51x (n=12) and **liminal** 0.31x: both already 0.
- **algorithm.races race2** 4.53x (n=7, no new posts): page moved today (#661).
- **ascii.terminal.dreams cover_ascii** 2.16x / `ascii` 0.46x: Dylan's half-volume test until 12-28.
- **earth.data.live duel** 6.58x: no new posts since its raise on 12-23. **earth** 0.14x: already 0.
- **digital.petri.dish satisfy** 1.94x (n=64): already 4 of the page's posts (Muse builder, 12-23); `alife` 0.12x already 0.
- **physics.bounce.lab stopit** (trial) 8.33x (n=11, 10 of 11 past 800): already 4 a night, held as on 12-22/23.
- **zoom.into.art** artplay 1.66x / zoom 1.41x / spot losing (n=7): page moved today. **nyc.daily.aesthetic** postcard 0.30x: replaced by `slice` on 12-23.
- **nick.studio type** newly losing 0.18x (n=41): already per_night 0. **retro arcade3d** losing 0.56x (n=7, under 8). **retro** paused.
- **toon.edits math** knobs: `chip=tag` 0.54x and `endcard=on` 1.46x, n=5-7: under 8, left.
- Running / level: everything else (kickgame 27,633 on its first normal post, cq_producer breakdown 1,210 on its first).
  close__quarters / dylancantor23 trial-reel settings untouched.

## Pages with no experiment

Unchanged from 12-23: every live page has a style under 21 days old on the board except **rocket.league.lit** (waits on clips).

## Proposals (need Dylan's OK; not built by this job)

- **nostalgia.hub.vhs:** defrag back at 1 a day, rainbow look only (`classic` retired): 175 median against the page's ~50.
- **rocket.league.lit:** a code-drawn arena format while it waits on clips.
- **glitch.archive.exe:** a "corrupted file" loop (a JPEG decaying on the beat).
- Still open: notes `block` trial on the text pages; *Which year is this room?*; *Guess the painting*; *Guess the part*.
