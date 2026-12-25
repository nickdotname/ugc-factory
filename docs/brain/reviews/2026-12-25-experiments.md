# Experiments, 2026-12-25

Back to [[../learning]]. Read off `studio/EXPERIMENTS.md` / `studio/experiments.json` on main (learn.py, 2026-12-25). Rule:
winning (1.3x+, 5+ posts) gets +1 a night; losing (0.6x or worse, 8+ posts) loses its weakest knob values or a slot;
running / level is left alone. Pages already moved today are not touched twice: digital.petri.dish, physics.bounce.lab and
retro.vibes.arcade (#716 Muse builder: arcade3d off, brick 3), rotation.illusions (#715), moth.ate.my.notes (#717, back on).

## Changed

| page | style | verdict | numbers | change |
|---|---|---|---|---|
| algorithm.races | race2 | winning | 1,628 vs 383 (4.25x, n=7); 6 of 7 passed 800 | per_night 1 -> 2, style_quota race2 2, posts_per_day 9 -> 10 (max_buffer_queue 18 -> 20). Held on 12-24 only because the page had moved that day |

## Looked at and left alone

- **earth.data.live duel** winning 6.85x (1,314 vs 192, n=12, 9 of 12 past 800): the page is at 11 a day, already one an hour in its
  12:00-23:00 window (traps.md, "slot grid tighter than the hour gap"; `tests/test_booking_slots.py`). A 12th would need a running
  experiment's slot (drain / under / fits / drops, 1-2 posts each), so held. **track** 9.14x was raised 12-24. **earth** 0.24x: already 0.
- **zoom.into.art** artplay 1.66x / zoom 1.41x / spot 0.31x (n=7): the page is 2 a day by Dylan's 12-23 call (one film, one game). Left.
- **nyc.daily.aesthetic nyc** 8.18x: paused 12-16 by Dylan (replaced by nycfeel); **postcard** 0.33x: replaced by `slice` on 12-23.
- **nostalgia.hub.vhs defrag** 2.98x (n=11): at 0 since Dylan's 12-22 call; proposal below (rainbow only). memory 2.40x: raised 12-22/23.
  dream 0.38x / liminal 0.23x: already 0.
- **ascii.terminal.dreams cover_ascii** 2.13x / `ascii` 0.47x: Dylan's half-volume test until 12-28.
- **digital.petri.dish** satisfy 1.94x / alife 0.12x, **physics stopit** 8.14x, **retro** brick / familiar / listen winning and arcade3d /
  retro losing, **8bit.tests** oddone 1.67x / tests8 0.06x: all moved today or 12-24 (oddone took tests8's slot).
- **nick.studio type** 0.17x (n=42): already per_night 0.
- Knobs under 8 posts, left: toon_edits math `chip=tag` 0.53x (n=6), `grid=dots` 0.53x (n=5); retro listen `title=year` 0.49x (n=5);
  psy tripintro `angle=close` / `wallpaper=mustard` 1.78x (n=5) and `endcard=on` 1.42x (n=8, winning: already favoured by the dice).
- Running / level: everything else. close__quarters / dylancantor23 trial-reel settings untouched.

## Pages with no experiment

- **rocket.league.lit**: still waits on clips.
- **The notes pages** (moth.ate.my.notes back today, situationship.notes, grip.tape.thoughts, ...): the new voice (12-24) is the live test
  there, and Dylan turned the animated notes kinds off on 12-24, so no other style is added.

## Proposals (need Dylan's OK; not built by this job)

- **earth.data.live:** a longer window (11:00-23:00) or 12 a day with one more duel, if he wants the page bigger than 11.
- **nostalgia.hub.vhs:** defrag back at 1 a day, rainbow look only (`classic` retired): 155 median against the page's ~52.
- **rocket.league.lit:** a code-drawn arena format while it waits on clips.
- **glitch.archive.exe:** a "corrupted file" loop (a JPEG decaying on the beat).
