# Experiments, 2026-12-17

Back to [[../learning]]. Read off `studio/EXPERIMENTS.md` / `studio/experiments.json` on main (learn.py, updated 2026-12-17)
and the knob stats in `studio/weights.json`. Rule: winning (1.3x+ the page's other styles, 5+ posts) gets +1 a night;
losing (0.6x or worse, 8+ posts) loses its weakest knob values or a slot; running / level is left alone. Medians are views.

## Changed

| page | style | verdict | numbers | change |
|---|---|---|---|---|
| ascii.terminal.dreams | cover_ascii | winning | 277 vs ascii 210 (1.32x, n=17) | per_night 6 → 7, quota 7, posts_per_day 8 → 9; trial_share 0.25 kept |
| digital.petri.dish | satisfy | winning | 2,564 vs 198 (12.95x, n=42) | per_night 4 → 5, quota 5, posts_per_day 9 → 10 |
| physics.bounce.lab | stopit | winning | 217 vs fluid 160 (1.36x, n=18) | per_night 2 → 3, quota 3, posts_per_day 11 → 12; still every video a trial |
| eye.trick.lab | hue | winning | 1,582.5 vs stare 198.5 (7.97x, n=16) | per_night 2 → 3, quota 3, posts_per_day 5 → 6 |
| nostalgia.hub.vhs | dream | winning | 44 vs liminal 29 (1.52x, n=7) | per_night 1 → 2, posts_per_day 3 → 4; `mix` one a night doorway or hill (85 / 85.5, n=2 each) since pool did 8 (n=3) |
| eye.trick.lab | stare | losing (new, n=38) | 198.5, 0.13x | **not paused**: the loss is one knob. `hold: long` n=18 median 182 against `short` n=15 1,371, and kind colour n=26 777. Retired `hold: long` (chaser and spiral were retired 12-06); stays 2 a night |
| psychedelic.station | psy | losing (n=64) | 46 vs 78 (0.59x) | retired `word_y: 0.5` (n=24, 34.5 against 0.72's 80) and `motif: none` (n=13, 33); stays 1 a night |

## Left alone, and why

- **ascii.cinema.tty cover** (winning, 125 vs 91, 1.37x, n=13): 9 of the 13 posts are scenes retired from this page on 12-15
  (they belong to ascii.terminal.dreams now). The page's current picture pool has 4 posts (awa 167, blue_marble 114, scream
  125, education 125): under the 5-post bar. Its competitor (cinema) is off. Re-read when the current pool has 5+.
- **psychedelic.station collage** (winning, 78 vs 46, n=12): dropped on 2026-11-24 ("flat and samey", 2.0 s watched); its
  posts are all from before then. No target to raise; not brought back without Dylan.
- **digital.petri.dish alife** (losing, 0.08x, n=33): already per_night 0.
- Running / level: everything else, including the new formats from 12-16 (defrag, harmo, track, duel, morph, strings,
  bauhaus, sandart, soapfilm, race2, hose, spot, years, brick, listen, breakdown, sides), which have 0-2 posts each.
- close__quarters and dylancantor23: untouched.
- learn.py has retired every stopit `thing` on score (cone, crate, bollard; car by hand) while bollard leads on views
  (1,216, n=5). With all retired nightly falls back to the full menu, so the extra slot still renders.

## Pages with no experiment

rocket.league.lit (rocket only, library dry) and the four text pages (moth.ate.my.notes, crying.in.trader.joes,
grip.tape.thoughts, dining.hall.philosopher; Dylan 2026-12-01: plain cards only). No built, Dylan-approved style fits them,
so nothing was added. Proposals below.

## Proposals (need Dylan's OK; not built by this job)

- **rocket.league.lit:** a `sides` skin in a Rocket League-style arena drawn in code, so the page posts while it waits on clips.
- **Text pages:** the notes `block` setting is built (weight 0); a sample for Dylan, then one a day as a trial.
- From [[2026-12-16-trials]], still open: *Which year is this room?* (dream room with era props, nostalgia), *Guess the
  painting* (cover drawn coarse-to-fine, ascii.cinema), *Guess the part* (one stem alone in the producer DAW, dylancantor23).
