# Experiments, 2026-12-18

Back to [[../learning]]. Read off `studio/EXPERIMENTS.md` / `studio/experiments.json` on main (learn.py, updated 2026-12-18)
and the knob stats in `studio/weights.json`. Rule: winning (1.3x+ the page's other styles, 5+ posts) gets +1 a night;
losing (0.6x or worse, 8+ posts) loses its weakest knob values or a slot; running / level is left alone. Medians are views.

**Extra rule today:** a style raised yesterday is raised again only if it is still 1.5x+ *and* has 3+ new posts since the
raise. A raise needs a few posts at the new rate before the next one, and tonight's 06:47 studio hit its 210-min timeout
(see [[../log]] 12:00 run), so new render slots are spent where the evidence is strongest; slot moves (loser to winner) cost nothing.

## Changed

| page | style | verdict | numbers | change |
|---|---|---|---|---|
| ascii.terminal.dreams | cover_ascii | winning | 398 vs ascii 213 (1.87x, n=21; 1.32x n=17 yesterday) | per_night 7 → 8, quota 8, posts_per_day 9 → 10; trial_share 0.25 kept |
| digital.petri.dish | satisfy | winning | 2,565 vs 198 (12.95x, n=47; n=42 yesterday) | per_night 5 → 6, quota 6, posts_per_day 10 → 11 |
| eye.trick.lab | stare → hue | stare losing / hue winning | stare 198.5 (0.16x, n=40); hue 1,595 vs 567 (2.81x, n=17) | stare 2 → 1, hue 3 → 4 a night (quota {stare 1, hue 4, measure 1}); posts_per_day stays 6 |
| ascii.terminal.dreams | ascii | losing (n=77) | 213 vs 398 (0.54x) | retired `ramp: texture` (n=9, 155 against classic 208); stays 1 a night (a trial) |
| psychedelic.station | psy | losing (n=65) | 45 vs 78 (0.58x) | retired `font: Poppins-Bold.ttf` (n=16, 37.5 against Poppins-Black 95, n=15); stays 1 a night (the page's main format) |

## Left alone, and why

- **nostalgia.hub.vhs dream** (winning, 46 vs 29, 1.59x, n=8): raised to 2 yesterday with n=7; one new post since. Each is a
  Cycles still (minutes of runner CPU). Re-read when 3+ posts at 2 a night are in.
- **physics.bounce.lab stopit** (winning, 220 vs 158.5, 1.39x, n=20): raised to 3 yesterday; under 1.5x and 2 new posts.
- **ascii.cinema.tty cover** (winning, 127 vs 91, 1.40x, n=15): its current picture pool now has 6 posts (median 126.5), but
  the only competitor, cinema, is off (per_night 0) and the pool rendered 1 of 3 wanted on 12-17 (`libraries_exhausted`):
  more slots would not fill. Needs more scenes first.
- **dylancantor23 producer** (winning 1.35x vs mv, n=64): mv has rendered nothing since 12-06, so the comparison is stale; a band
  account at 1 automated a day by the 12-06 review. Not touched.
- **psychedelic.station collage** (winning, n=12): dropped 2026-11-24, every post from before then; not brought back without Dylan.
- **digital.petri.dish alife** (losing, 0.08x): already per_night 0.
- Running / level: everything else, including the 12-16/12-17 formats (sides on every page n=1, depth, angle, lift, marble,
  smoke, ebru, turing, measure, mv, cover_band; and track, duel, morph, strings, bauhaus, defrag, harmo, race2, cs, spot,
  years, brick, listen, familiar, breakdown, postcard, not yet on the board).
- close__quarters and dylancantor23: untouched.

## Pages with no experiment

Same as yesterday: rocket.league.lit (rocket only, library dry) and the four text pages (Dylan 2026-12-01: plain cards only).
No built, Dylan-approved style fits them; rubberhose.radio is being remade as a 3D math page (hose paused). Proposals below.

## Proposals (need Dylan's OK; not built by this job)

- **rocket.league.lit:** a `sides` skin in a Rocket League-style arena drawn in code, so the page posts while it waits on clips.
- **Text pages:** the notes `block` setting is built (weight 0); a sample for Dylan, then one a day as a trial.
- *Which year is this room?* (nostalgia), *Guess the painting* (ascii.cinema, would also widen cover's thin pool),
  *Guess the part* (dylancantor23).
- Night length: split the nightly studio or raise its 210-min timeout before more slots are added.
