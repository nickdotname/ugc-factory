# Openers: the first second of every video (the `opener` knob)

Research and audit for `studio/opener.py`, 2026-12-02. Asked by Dylan after @tiny.code.loops' typing opener: "see how
we can optimize the beginning of more videos... make every account experiment w its own sort of attention grabber".
Back to [[styles]] and [[learning]].

## What the typing opener did on tiny.code.loops (honest numbers)

The typing opener went in on 2026-11-27 (`be562123`: an empty editor and an empty square on frame 0, the program typed
in, the picture landing on a kick); on 2026-11-28 (`38fe5969`) typing was capped at 1.5 s and the picture made to land
within a beat (it used to wait up to 4.2 s). Posts joined to their recipe by render date (campaigns/tiny_code
posts.json + history.json + recipes.json, every post >20 h old on 2026-12-02):

| videos | n | median views | median avg watch | median skip rate (3 s) | shares + saves | median completion |
|---|---|---|---|---|---|---|
| before typing (made 11-23..11-25) | 15 | 145 | 3.37 s | 75.5% | 19 | 0.25 |
| typing, before the 11-28 cap (made 11-27, 11-28) | 2 | 194, 146 | 3.6, 3.0 s | 66.7%, 77.4% | 3 | |
| typing + picture by ~2 s (made 11-29..12-01) | 5 | 1,110 | 4.1 s | 67.3% | 47 | 0.59 |
| all typed (11-27..12-01) | 7 | 222 | 3.6 s | 67.3% | 50 | 0.40 |

The five since 11-29: 168, 222, **1,110, 2,094, 1,363** views (previous best 242); skip 71.7, 70.2, 67.3, 56.6, 65.8%;
saves 2, 1, 19, 11, 9. Over the same days the rest of the network did not jump (median views per account per day were
flat on 11-30 and 12-01 everywhere except illusions/stare, which were already high), so it is not a platform-wide lift.

What can be said: skip rate (Instagram's "left within 3 seconds") fell about 8 points, consistently, on every typed
post; views and saves broke out on 3 of 5. What cannot: the sample is 7 typed posts and 3 breakouts; the three
breakouts were also short cuts (11.9, 8.7, 5.9 s) and the newest posts on a growing account, and the 11-28 change (the
picture up ~2 s sooner) landed with them, so typing vs. the faster payoff cannot be separated. That is why every account
now tests its own opener against `none` instead of copying it everywhere.

## Frame-0 audit, 2026-12-02 (one posted video per account, frames 0, 8, 15, 30, 45)

| account / style | frame 0 as cover | motion in the first 0.5 s | verdict |
|---|---|---|---|
| tiny.code.loops / tinycode | empty editor + empty square (weak cover) | typing | the reference; `peek` puts the result in the square on frame 0 |
| physics.bounce.lab / fluid | question + flow, strong | slow swirl | fine cover, little reason to stay in 0.5 s |
| physics.bounce.lab / escape | "1,500 rings" question, strong | almost none (tiny ball) | static for 1.5 s |
| physics.bounce.lab / stopit | question + street, good | the thing approaching | ok |
| earth.data.live / satellites | question + globe | barely | static |
| glitch.archive.exe | footage + its name | slow NASA footage | slow |
| digital.petri.dish | two blobs, question | growing rings | ok |
| algorithm.races (paths) | title + three mazes, "0 cells checked" | **none for 1.5 s** | the weakest opener on the network |
| fourier.reveal | question + circles | the pen draws from frame 0 | good already |
| 8bit.tests | title + cups | none until ~1.5 s | static |
| ascii.cinema.tty | film in type, title | the film | ok, dark |
| nyc.daily.aesthetic | caption + subway | people walking | ok |
| rubberhose.radio / toon | cartoon, line | fast cuts | good |
| zoom.into.art | line + painting small in the middle | **none until ~1.5 s** | static |
| rocket.league.lit | 16:9 strip in a blurred frame, no line | the play | small picture |
| psychedelic.station | "WHAT DO YOU SEE?" + field | moving | good |
| the.loose.change / type | the lyric in outline | ink on the words | ok |
| eye.trick.lab / stare | instruction + dots | the illusion | good (not touched) |
| ascii.terminal.dreams | pixel world + code | sparks | ok (not touched) |

## What the research says

- Instagram's own definition: `reels_skip_rate` is "the percentage of views where viewers skip a Reel within the first
  3 seconds", and "can indicate how engaging a Reel's opening is" (Meta for Developers, Instagram API updates,
  2025-12-03: https://developers.facebook.com/blog/post/2025/12/03/instragram-api-updates/). Metricool: "the first 3
  seconds of your Reel are make-or-break"; no official benchmark exists (https://metricool.com/instagram-reel-analytics/).
- Meta's Reels guidance to advertisers: "great Reels nail the hook within the first few seconds"; A/B test hooks, "small
  changes in your hook can yield significant improvements"; a hook delivered with both a visual and sound did 1.5x
  better on its measure (Social Media Today on Meta's tips:
  https://socialmediatoday.com/news/meta-shares-tips-on-reels-hooks-creative-diversification-in-ads-and-threa/808182 and
  https://www.socialmediatoday.com/news/meta-shares-reels-tips-for-marketers/806808/).
- Visual hook formats that work without sound (BlitzCut, https://blitzcutai.com/blog/visual-hooks-instagram-reels):
  start mid-action, show the end result first then the process, text on frame one, an obscured reveal that pays off
  within 2 s ("if the reveal takes more than two seconds, you've spent the attention you bought"), a hard cut between two
  states.
- Pattern interrupts: a sudden zoom or a hit in the first ~0.8 s; most Reels start muted, so the hook must be visual
  (Hook Engineering, https://dev.to/bulkdl/hook-engineering-the-science-of-the-first-3-seconds-in-short-form-video-2026-2jp9;
  its numbers are the author's own and unverified: decision time ~1.4 s on Reels).
- Other hook lists seen: https://www.opus.pro/blog/instagram-reels-hook-formulas, https://creatorflow.so/blog/visual-hooks/.

Our reading: what worked on tiny.code.loops is a **process starting** on frame 0 (something is being made, and the
viewer wants to see what it makes) with the payoff inside ~2 s. Each format has its own version of that: a run command,
a countdown to a race, data being fetched and counted, a file being corrupted, a film being printed. Generic motion
(a punch-in, a hit) is the cheaper control for "is it just motion?".

## What was built (studio/opener.py; knob `opener`, 'none' = control, 1:1:1 on its own dice)

All draw over the video, which runs underneath from frame 0 (no payoff is delayed), move by frame 1, and are gone by
1.2 s. Samples: /tmp/review/openers/ (not in the repo).

| style | openers |
|---|---|
| tinycode | `peek` (the finished picture in the square for 6 frames, then the typing), `fast` (the program typed in 0.6 s, picture ~1 s sooner) |
| physics | `typed` ("$ python escape.py --rings 1,500", per scene), `punch` |
| fluid | `typed` ("$ solve navier-stokes --shape guitar"), `punch` |
| stopit | `count` (3-2-1), `punch` |
| earth | `typed` (the real source: "$ curl celestrak.org --active", adsb.lol, usgs, "sgp4 --norad 25544"), `ticker` (the real count ticking up: "15,805 active satellites") |
| glitch | `progress` ("corrupting... 100%" while the frame breaks into 16 px blocks), `typed` ("$ mosh arctic_sea_ice_minimum_2026.mp4") |
| nyc | `rec` (REC dot + running timecode), `punch` |
| cinema | `print` (the film printed down the terminal in 10 frames), `typed` ("$ ascii --film metropolis_1929") |
| alife | `typed` ("$ spawn 1,200,000 agents --smell --turn"), `punch` |
| race | `typed` ("$ race --solvers 3 --same-maze"), `punch` (a 3-2-1 was tried and dropped: the race already counts 3-2-1-go at ~1.5 s, two countdowns read as a mistake) |
| tests8 | `hit`, `punch` (no 3-2-1: each test counts down to its own answer) |
| reveal | `typed` ("$ draw --fourier --circles 3"; never the country), `punch` |
| toon, type, rocket, psy | `hit` / `punch` (psy `hit`, `sweep`) |
| zoom | `punch`, `sweep` (a light glint across the varnish) |
| satisfy | `punch` (the camera settling on the dish), `sweep` (the key light glinting across it); the dish is already turning and the tool already gliding in on frame 0 (2026-12-02) |

Not built (files other work had open), ideas for when they plug in (`opener.Opener(style, seed, **ctx)`, add to MENU):
- **ascii** (ascii.terminal.dreams): `typed` "$ python bridge.py" then the world renders in row by row (`print`); or
  the voxel count ticking up as blocks drop in.
- **illusion** (rotation.illusions): "stare at the centre" typed in; a 3-2-1 then the spin starts; the dots flying in
  to form the shape. **stare / hue** (eye.trick.lab): the countdown already in the format is the hook; try a 3-2-1 on
  frame 0 and the instruction typed. Never grain/glow (polish rule).
- **lowpoly / town** (what.if.town): the "what if" line typed in like a prompt over the town; the camera dropping in
  from above.
- Band accounts (close__quarters, dylancantor23): not touched. Their frame 0 is a face by design (2026-11-28) and
  hook.py's lines are their opener; a `punch` on the dancer is the one that would fit, Dylan's call.
- Native ideas for later (need renderer work): physics, the ball dropping in from the top on frame 0; fluid, the shape
  flying into the tunnel; alife, the seed placed and the first agents bursting out; race, the bars shuffling into place.

## How to read it

`knob:opener` appears in studio/LEARNED.md and weights.json once posts have numbers. Watch **skip rate** first (it is
the opener's own metric), then completion and views. With 2-5 posts a night per account, expect ~2 weeks before an
option has the 4-8 posts learn.py needs to weight or retire it.
