# Experiments, 2026-12-22

Back to [[../learning]]. Read off `studio/EXPERIMENTS.md` / `studio/experiments.json` on main (learn.py, 2026-12-22). Rule:
winning (1.3x+, 5+ posts) gets +1 a night; losing (0.6x or worse, 8+ posts) loses its weakest knob values or a slot;
running / level is left alone. A style raised in the last two days is raised again only at 1.5x+ with new posts. Today's
Muse builder (#526) had already moved digital.petri.dish (soapfilm off, sandart 2), 8bit.tests (oddone 3) and
algorithm.races' `race` (sorts retired), so those are not touched twice.

## Changed

| page | style | verdict | numbers | change |
|---|---|---|---|---|
| algorithm.races | race2 | winning | 1,590 vs 167 (9.52x, n=6); 5 of 6 passed 800 | per_night 0 → 1 (its slot went to the 12-21 switch-ons), style_quota race2: 1, posts_per_day 7 → 8 (max_buffer_queue 14 → 16) |
| zoom.into.art | artplay | winning | 147.5 vs 86 (1.72x, n=10); none past 800 yet | per_night 2 → 3, style_quota artplay 3, posts_per_day 4 → 5 |

## Looked at and left alone

- **earth.data.live duel** winning 6.96x (1,405, n=6, 6 of 6 past 800) and **track** 8.74x (1,766, n=5): both raised on
  12-21 (duel 2 → 3 by the review, track 3 → 4 here) and the page went 8 → 9. Track has no new measured posts; duel does,
  but 9 a day is already one every 73 min in the 11 h window (the 12-21 physics finding), so one more would book every
  other slot. Held; the next free slot goes to duel. `earth` losing 0.13x is already per_night 0.
- **physics.bounce.lab stopit** (trial lane) 7.74x (1,242, n=6): already 4 of the page's 9, the window's ceiling. Held.
- **nostalgia defrag** 3.84x (188 vs 49, n=5): Dylan OK'd 2 → 3 on 12-21; those posts are not measured yet. Held.
- **ascii.terminal.dreams cover_ascii** 2.18x (n=28) / `ascii` losing: the page is in Dylan's half-volume test until
  12-28; `ascii` is already off. Untouched.
- **digital.petri.dish satisfy** 1.94x / `alife` losing, **8bit.tests tests8** losing 0.26x (n=19): Muse builder moved both
  pages this morning. Not overridden.
- **zoom.into.art spot** losing 0.32x (44, n=5): under 8 posts, kept running. `zoom` "winning" 1.34x is the old dive, off
  since 12-08 for the games.
- Already off: retro `retro`, nostalgia `liminal`. **nyc.daily.aesthetic nyc** "winning" is the paused old format.
- Running / level: everything else. Band pages and close__quarters / dylancantor23 trial-reel settings untouched.

## Pages with no experiment

- **glitch.archive.exe** (glitch only), **rocket.league.lit** (waiting on clips), **studio.nick** (own runner) and the text
  pages (plain cards, Dylan 12-01): as before. The new illusion / chemistry pages and math.time are still paused.

## Proposals (need Dylan's OK; not built by this job)

- **glitch.archive.exe:** a code-drawn "corrupted file" loop (a JPEG decaying on the beat) to test against glitch.
- **rocket.league.lit:** a code-drawn arena format while it waits on clips.
- Still open: text pages' notes `block` as a one-a-day trial; *Which year is this room?* (nostalgia); *Guess the painting*
  (ascii.cinema); *Guess the part* (dylancantor23).
