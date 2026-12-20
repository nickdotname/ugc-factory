# Experiments, 2026-12-20

Back to [[../learning]]. `studio/experiments.json` on main was still the 12-19 file: last night's studio never ran (the
`vcs.sync()` fetch bug, see [[../log]]) and the 12:43 UTC re-run had not committed yet. So the verdicts below come from
running `studio/learn.py` locally on main's `posts.json`/`history.json` at 16:30 UTC (its outputs not committed; the studio
run writes them). Rule: winning (1.3x+, 5+ posts) gets +1 a night; losing (0.6x or worse, 8+ posts) loses its weakest knob
values or a slot; running / level is left alone. A style raised in the last two days is raised again only at 1.5x+ with 3+ new
posts. Medians are views.

## Changed

| page | style | verdict | numbers | change |
|---|---|---|---|---|
| digital.petri.dish | satisfy | winning | 2,568.5 vs 1,421 (1.81x, n=56; 5 posts since 12-19's raise; posts 1.5-3.7 days old 1,702-11,584, one 264) | per_night 8 → 9, quota 9, posts_per_day 12 → 13; turing, ebru, sandart, soapfilm trials kept |

The ratio fell from 3.22x only because the trials improved (ebru 1,325, turing 1,517.5, sides 1,682); satisfy's own median is flat.

## Looked at and left alone

- **ascii.terminal.dreams cover_ascii** winning 1.79x (436.5 vs 243.5, n=34) and plain **ascii** losing 0.60x (n=80):
  the Muse builder already did both today (#463: cover_ascii 9 → 10, ascii 1 → 0). Not doubled.
- **tiny.code.loops tinycode** 1.41x (n=93) and **eye.trick.lab hue** 1.42x (n=20): raised 12-17/19, under 1.5x now. Held.
- **physics.bounce.lab stopit** 1.64x, n=22: no new measured posts since #459 put it at 6. Held.
- **earth.data.live earth** losing 0.13x (179 vs 1,369, n=115): against `track`/`duel` at n=4 and 2. #463 already moved a
  slot from earth to track today. Held.
- **psychedelic.station psy** losing 0.41x (n=68): already per_night 0 (12-18). `harmo` 1,396 at n=1; tripintro is the main format.
- **retro.vibes.arcade listen** losing 0.60x but n=5 (under 8): left running. `retro` and petri `alife` already off.
- **eye.trick.lab stare** losing 0.36x (n=43): history from the retired `hold: long`; already 1 a night.
- **nyc.daily.aesthetic nyc** "winning" 1.70x: the paused old format, against postcard's 2 posts. Nothing to do.
- **glitch.archive.exe glitch** is now level (1.08x vs two pick-a-side posts); **dylancantor23 producer** level. Band
  accounts and close__quarters / dylancantor23 trial-reel settings untouched.
- Running / level: everything else, incl. the new formats at n=1-6 (track 1,832 n=4, duel 1,369 n=2, defrag 202 n=3,
  measure 1,613.5 n=4, brick 141 n=4, angle 1,241 n=6, lift, ghost, depth, still, bauhaus, strings, marble, smoke, morph).

## Pages with no experiment

- **glitch.archive.exe** (glitch only; no built, approved style fits), **rocket.league.lit** (waiting on clips), the
  **five text pages** (plain cards, Dylan 12-01): as before.

## Proposals (need Dylan's OK; not built by this job)

- **glitch.archive.exe:** a second format against glitch: a code-drawn "corrupted file" loop (a JPEG decaying on the beat).
- **rocket.league.lit:** a code-drawn arena format while it waits on clips.
- Still open: text pages' notes `block` as a one-a-day trial; *Which year is this room?* (nostalgia); *Guess the painting*
  (ascii.cinema); *Guess the part* (dylancantor23).
