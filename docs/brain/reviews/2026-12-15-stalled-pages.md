# The pages that ran dry: what to make for them (2026-12-15)

Back to [[README]]. Dylan: "For these accounts that were running out we need to really deeply research and figure out what
we can do to make content for them and how to vary them ... get them finding their golden format."

## Which pages, and the one reason behind most of them

| page | state | why it stopped |
|---|---|---|
| rocket.league.lit | nothing since 12-02 | the library of our own gameplay ran out; repeats got 7-17 views |
| rubberhose.radio | off 12-15 | 14 of 39 reels shown to 1-13 people: public-domain cartoons matched as re-used |
| vintage.media.archive | paused 11-25 | Instagram originality notice on pre-1931 films |
| retro.vibes.arcade | paused 11-27 | Kaggle-made PS2 clips, 0 views a post in the 11-26 review |
| situationship.notes | paused 11-27 | its caption bank overlapped crying.in.trader.joes |
| math.explainers | deleted 11-27 | needs a new account from the operator |
| glitch.archive.exe, nyc.daily.aesthetic | 1 a day | footage-limited |

Every one of these depends on **footage that is finite or not ours in Instagram's eyes**. The pages that grow
(physics, illusions, tiny code, ASCII, petri) draw every pixel in code, so they never run out and never match anything.
The plan for each stalled page is the same move: keep the niche, replace the footage with something we generate.

## What Instagram says (checked 2026-12-15)

- 30 April 2026: accounts that mostly post unoriginal content lose recommendations (Explore, Reels, in-feed) across
  reels, photos and carousels; followers still see them. Eligible again when most of what was posted in a 30-day period
  is original. https://creators.instagram.com/blog/rewarding-original-creators-on-instagram
- Original = made by you, or third-party material "materially edited": additions that add information, narration or
  graphics the source did not have. Borders, watermarks, speed changes, crops and credits do not count. Meta's own test:
  take your contribution away; if what is left is largely the same, it is not original.
  https://creators.instagram.com/original-content-guidelines/
- Public domain is a copyright fact, not an originality fact: the matcher sees a film it has seen before. That is the
  vintage notice and the rubberhose reels with single-digit reach.

## Page by page

### rubberhose.radio: our own rubber-hose cartoons (build first)
- The style is in demand as *new* animation: AI "1930s rubber hose" shorts are a 2026 genre (tool pages, templates, a
  festival pilot made entirely that way), and its grammar is simple and fully describable: equal-width tube limbs with
  no joints, pie eyes, white gloves, big shoes, squash and stretch, everything on screen bouncing to the music, soft
  grey painted backgrounds, grain, iris-out.
- Tube limbs are curves: this is the easiest classic style to animate **in code**. Build `hose_video.py`: our own cast
  (instruments and objects with faces, a few characters), limbs as splines, a bounce cycle locked to the beat, the whole
  set swaying on the bar, then film damage. Nothing in it can match an existing film.
- Variation to find the format: `act` (a band playing the song's real hits from the stems / a walk cycle down a
  swaying street / objects dancing / a bouncing-ball sing-along of the lyric), `cast`, `stage`, `print` (clean, scratched,
  sepia). The sing-along is the Fleischer device and uses the lyrics we already have timed.
- Later: stills from our own SDXL plates on Kaggle as painted backgrounds (ours by the repo's rule).
- Characters: our own only. Early Betty Boop (1930) and the 1928 Mickey are public domain in the US, and the 1931
  cartoons follow on 2027-01-01, but trademarks remain and the page does not need them.

### vintage.media.archive: "now free to use" (timely: 1 January)
- Works from 1931 enter the US public domain on 2027-01-01 (Dracula and Frankenstein, more Mickey and Silly Symphonies,
  Bosko). Public Domain Day is an annual news moment.
- Format: a few seconds of the film inside our 35 mm strip, with what the source never had: the title, the year, what
  it is, the date it became free, a count of days. That is "information the original did not contain". Each film once.
- Risk stays: the matcher may still flag it. Run it as 1 a day for two weeks and read the account status; if the notice
  returns, the page moves to fully drawn title cards and posters (our lettering, no film frames).

### retro.vibes.arcade: games that never existed, drawn by us
- The PS2 / low-poly / Frutiger Aero / liminal nostalgia is still a live aesthetic in 2026 (design and culture press).
- The Kaggle video clips were the weak part. We have a Blender pipeline (what.if.town, planet, the sprout gig). Render
  our own low-poly rooms, lobbies, pools and menus at 240p with the era's faults (vertex wobble, affine texture swim,
  dithering, 15-30 fps), as a start screen, a save-file screen, a level select, a loading screen for a game that never
  shipped, the song as its menu music. All ours, no model, endless.
- Variation: `screen` (title, memory card, level select, pause menu, credits), `place`, `era` (PS1 / PS2 / Wii menu).

### rocket.league.lit: three ways, in order of independence from new recordings
1. **Dylan's replay files** (PC only): every saved match is a `.replay` in the game's Demos folder; open parsers
   (boxcars / rrrocket, subtr-actor) give every car and ball position. One folder would give hundreds of goals, and we
   draw them ourselves (top-down trails, a low-poly arena in our renderer, any camera). Needs: does he play on PC, and
   is the Demos folder reachable. Console replays cannot be exported.
2. **Bots** in RocketSim (an open, MIT-licensed simulator of the game's physics, with Python bindings) playing each
   other, drawn by us. Its README makes dumping the arenas' collision meshes from a game install a setup step
   (checked 2026-12-15, a stored copy of the page): those files are the game's, so they cannot sit in this public repo.
   Workable only with the meshes kept private (a secret-gated release), or with a plain box arena of our own.
3. **New recordings** from Dylan, as before. Epic's fan content policy allows videos of the game; our own rule is the
   limit ("no game footage we didn't record").
- The page's own numbers were weak when it had footage (143 a post, 49% skipped), so new clips alone are not the
  answer: the drawn replay ("this goal as a map", ball speed counter, the touch that mattered) is the format to test.

### situationship.notes (and the four live notes pages): text threads
- The proven faceless text format in 2026 is the **text-message story**: a thread that types itself bubble by bubble
  with typing dots, 15-30 s, no voice needed. Tool vendors' view counts are marketing, but the format's spread is real.
- It fits situationship.notes exactly (a thread *is* the subject) and gives the flat pages (130-160 a post on one
  thought per gradient) a second format to test: `thread_video.py`, our own phone UI (not a copy of iMessage: no Apple
  marks), our own scripts, the reveal on the last bubble, the song under it.
- Test on one page first (situationship.notes, re-opened at 2 a day with its own bank), compare with the gradient
  format on the other four, then roll out or drop. Scripts must be ours and non-repeating; the overlap that paused the
  page is a script-bank rule, checked in tests.

### math.explainers
- Needs a new account from the operator; the renderer and campaign are ready (`math_time`, paused).

### glitch.archive.exe, nyc.daily.aesthetic
- Not dry, but footage-bound. glitch changes every pixel (no notice so far). nyc depends on Pexels pulls; keep at 1.

## Order
1. `hose_video.py` sample for rubberhose.radio.
2. `thread_video.py` sample for situationship.notes.
3. retro "start screen" sample in Blender.
4. vintage "now free to use" for 1 January.
5. rocket.league.lit once we know where Dylan's replays are.
Each goes live only after Dylan has seen its sample.
