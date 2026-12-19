# Experiments, 2026-12-19

Back to [[../learning]]. Read off `studio/EXPERIMENTS.md` / `studio/experiments.json` on main (learn.py, 2026-12-19) and
each style's posts by knob and by age (learn.py's own rows). Rule: winning (1.3x+, 5+ posts) gets +1 a night; losing (0.6x
or worse, 8+ posts) loses its weakest knob values or a slot; running / level is left alone. Medians are views. As on 12-18, a
style raised yesterday is raised again only if it is still 1.5x+ with 3+ new posts. The studio's limit went to 330 min
(#446) and a failed ingest now waits for the GitHub hour (#449), so a few more render slots are affordable.

**Freed slots:** #449 set the niche `sides` targets to per_night 0 (Dylan 12-18: band pages only). On petri, illusions,
physics and ascii_art the slot had already gone to a style; on six pages it was left empty (posts_per_day one above what the
night renders): tiny_code 9/8, glitch_archive 2/1, earth_data 8/7, psy_station 5/4, nostalgia 5/4, ascii_cinema 3/2. Where the
page has a winner it takes the slot; elsewhere the page simply posts one fewer until a verdict says what to grow.

## Changed

| page | style | verdict | numbers | change |
|---|---|---|---|---|
| digital.petri.dish | satisfy | winning | 2,565 vs 796 (3.22x, n=51; 4 posts since 12-18's raise; posts 1-6 days old 2,193-3,196) | per_night 7 → 8, quota 8, posts_per_day 11 → 12 |
| rotation.illusions | illusion | winning (new verdict) | 1,757 vs the trials' 1,088 (1.62x, n=115) | per_night 6 → 7, quota 7, posts_per_day 11 → 12 |
| tiny.code.loops | tinycode | winning | 1,040.5 vs 575 (1.81x, n=86) | per_night 7 → 8 into the freed slot; posts_per_day stays 9; bauhaus trial and the trial-lane programs kept |
| glitch.archive.exe | glitch | winning | 88 vs 23.5 (n=42) | per_night 1 → 2 into the freed slot (its queue ran dry on 12-19); posts_per_day stays 2; band cap stays 1 in 4 |

The tinycode and glitch verdicts are against thin pools (3 and 2 other posts, mostly the retired pick-a-side), so they only
fill a slot the page already books; no page volume added there.

## Looked at and left alone

- **rotation.illusions, palette `bone`** (474 vs 1,776-2,005, n=17) looked like a loser, but within cloud/shadow/ames it is
  1,784.5 (n=12): the low ones were the retired motion/group kinds. Not retired. The recent dip (posts 2-3 days old, 15-221)
  is the motion kind, retired 12-16.
- **eye.trick.lab stare** (losing, 389.5 vs 1,531.5, 0.25x, n=42): that is its history. Since `hold: long` was retired
  (182 vs short 1,383) its last nine posts are 1,371-9,584 except one autumn (116). Already 1 a night; nothing cut.
- **ascii.terminal.dreams cover_ascii** (winning 1.43x, n=26; was 1.87x): raised yesterday, under 1.5x now. Held.
- **eye.trick.lab hue** (1.67x, n=19) and **physics.bounce.lab stopit** (1.64x, n=22): raised 12-17/18, 2 new posts each. Held.
- **nostalgia liminal** (losing 0.57x), **retro.vibes.arcade retro** (losing 0.50x), **petri alife** (0.14x): already off
  (per_night 0 / paused).
- **dylancantor23 producer** (winning 1.39x vs mv): band account, untouched. **psy collage** (winning, n=12, dropped
  11-24): not brought back without Dylan.
- Running / level: everything else (ascii, cinema, cover, earth, fluid, physics, psy, dream, the band styles, and every
  format at n=1-4: track 1,593 (n=1), defrag 205 (n=1), turing 1,448 (n=3), measure 1,491 (n=3), brick, listen, sandart, ...).
- close__quarters and dylancantor23 trial-reel settings: untouched.

## Pages with no experiment

- **glitch.archive.exe**: with pick-a-side retired its only format is glitch. No other built, approved style fits (sides is
  band pages only now). Proposal below.
- **rocket.league.lit** (rocket only, waiting on clips) and the **five text pages** (Dylan 12-01: plain cards only): as before.

## Proposals (need Dylan's OK; not built by this job)

- **glitch.archive.exe:** a second format to test against glitch, e.g. a "corrupted file" loop drawn in code (a JPEG
  decaying on the beat, no footage) or the glitch skin from `sides` remade as a non-game visual.
- **rocket.league.lit:** a code-drawn arena format so the page posts while it waits on clips.
- **Text pages:** the notes `block` setting (built, weight 0) as a one-a-day trial, after a sample.
- Earlier ones still open: *Which year is this room?* (nostalgia), *Guess the painting* (ascii.cinema; would widen cover's
  thin pool), *Guess the part* (dylancantor23).
