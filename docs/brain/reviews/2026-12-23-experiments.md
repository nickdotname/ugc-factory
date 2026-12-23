# Experiments, 2026-12-23

Back to [[../learning]]. Read off `studio/EXPERIMENTS.md` / `studio/experiments.json` on main (learn.py, 2026-12-23). Rule:
winning (1.3x+, 5+ posts) gets +1 a night; losing (0.6x or worse, 8+ posts) loses its weakest knob values or a slot;
running / level is left alone. A style raised in the last two days is raised again only at 1.5x+ with new posts. Today's
Muse builder (#618) had already moved digital.petri.dish (sand + pink mix), 8bit.tests (oddone 3 -> 4, tests8 3 -> 2) and
ascii.terminal.dreams (nighttrain retired), and #597 / #608 changed zoom.into.art and nyc.daily.aesthetic, so those are not touched twice.

## Changed

| page | style | verdict | numbers | change |
|---|---|---|---|---|
| earth.data.live | duel | winning | 1,328 vs 202 (6.57x, n=9, 3 new); 7 of 9 passed 800 | per_night 2 -> 3 (its slot went to the unmeasured `people` on 12-22), style_quota duel 3, posts_per_day 9 -> 10 (max_buffer_queue 18 -> 20) |
| algorithm.races | race2 | winning | 1,614 vs 347 (4.66x, n=7, 1 new); 6 of 7 passed 800 | per_night 1 -> 2, style_quota race2 2, posts_per_day 8 -> 9 (max_buffer_queue 16 -> 18). Raised 12-22, again because it is far over 1.5x with a new post |
| nostalgia.hub.vhs | memory | winning | 143 vs 38 (3.76x, n=5, 3 new); none past 800 | per_night 2 -> 3, style_quota memory 3, posts_per_day 4 -> 5. Raised 12-22, again at 3.76x with new posts |

## Looked at and left alone

- **earth.data.live track** 8.51x (1,719, n=7, 7 of 7 past 800): #622 (Dylan's yes, merged while this PR was open) moved one of
  its slots to the new `drops`, so it is 2 a night; one change a page a day, and duel's slot was the one taken. Next in line on that page.
- **physics.bounce.lab stopit** (trial lane) 8.07x (1,283, n=8, 8 of 8 past 800): already 4 of the page's posts. Held, as on 12-22.
- **zoom.into.art artplay** 1.67x (n=16) / `zoom` 1.39x: the page became the lyric films' page this morning (#597). Untouched.
- **ascii.terminal.dreams cover_ascii** 2.12x (n=31) / `ascii` losing 0.47x: Dylan's half-volume test until 12-28; `ascii` already off.
- **digital.petri.dish satisfy** 1.94x / `alife` losing (off), **8bit.tests tests8** losing 0.08x (n=60): Muse builder moved both today.
- **nostalgia defrag** flipped winning -> losing (6 median, n=7): under 8 posts and already per_night 0 since 12-22. `liminal` off.
- **nyc.daily.aesthetic postcard** losing 0.19x (n=5): replaced by `slice` this morning (#608). `nyc` "winning" is the paused old format.
- **zoom.into.art spot** losing (n=6), **physics marble** losing (trial, n=5): under 8 posts and both already at 0.
- **retro.vibes.arcade retro** losing 0.44x: paused. **earth** losing 0.14x: per_night 0.
- Running / level: everything else (new today: algorithm.races `fight`, breakdown on cq_producer, illusions `lift`, petri `ebru`,
  8bit `kickgame` 27,273 on its first post). Band pages and close__quarters / dylancantor23 trial-reel settings untouched.

## Pages with no experiment

Every live page has at least one style under 21 days old on the board, except **rocket.league.lit** (waits on clips). Paused
or empty pages (colour_lies, eye_tricks, fourier_reveal, hidden_depth, ink_marbling, math_time, notes_app, one_angle,
ruler_says_no, two_chemicals) were not given one: they post nothing to compare against.

## Proposals (need Dylan's OK; not built by this job)

- **rocket.league.lit:** a code-drawn arena format while it waits on clips.
- **glitch.archive.exe:** a "corrupted file" loop (a JPEG decaying on the beat) against glitch / touch / bytes.
- Still open: text pages' notes `block` as a one-a-day trial; *Which year is this room?* (nostalgia); *Guess the painting*
  (ascii.cinema); *Guess the part* (dylancantor23).
