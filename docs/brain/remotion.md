# Remotion

Back to [[README]]. [Remotion](https://www.remotion.dev) renders React/CSS/SVG to video in headless Chrome. We use
it where a format is typography, layout and motion (springs, typing, captions) rather than per-pixel simulation.
The project is `remotion/` (TypeScript, versions pinned in `package.json` and `package-lock.json`); Python drives it
through `studio/remotion.py`. First format: the text pages ([[styles]] `notes*`, knob `engine`).

## Licence (checked 2026-11-29)

**Free for us.** Close Quarters is a two-person project (Dylan and Nick), so it is a "team of individuals with up
to 3 people"; commercial use (promo videos) and automated rendering are both allowed under the Free License.

- npm `remotion@4.0.547` (the version pinned here), `LICENSE.md`: free if you are "an individual", "a for-profit
  organization with up to 3 employees", a non-profit, or evaluating; allowed use is "non-commercially or
  commercially for the purpose of creating videos and images". Not allowed: selling or relicensing a derivative of
  Remotion itself. Source: https://unpkg.com/remotion@4.0.547/LICENSE.md
- Pricing page: the Free License is "for individuals and companies of up to 3 people"; otherwise Remotion for
  Automators ($0.01 a render, $100/month minimum), Creators ($25/seat/month) or Enterprise.
  https://www.remotion.dev/docs/license/pricing
- FAQ: "Under the Free License, you can automate any number of renders locally or in the cloud"; being
  incorporated does not matter "as long as your total headcount is 3 or less". https://www.remotion.dev/docs/license/faq
- **Remotion 5.0** (not released yet; 4.0.x is current): the new Terms take effect "upon the release of Remotion
  5.0" and apply to 5.0 and later. Changes ([PR #3750](https://github.com/remotion-dev/remotion/pull/3750),
  https://www.remotion.dev/docs/license/terms): a Company License is needed when "the combined total headcount of all
  involved parties ... is 4 or more", headcount is "all personnel, regardless of whether they use the Remotion
  Software", and **contractors count**; telemetry becomes mandatory for Automators customers only.

What to watch: anyone else who works on this project (a hired editor, a freelancer running renders) counts towards
the 3, and from 5.0 contractors do too. At 4 people we need a Company License (Automators: ~50 renders a day is
~1,500 a month, so the $100 minimum). Re-read the licence before upgrading past 4.x; the pin keeps us on 4.0.

## How it runs

```
studio/text_video.py (decides the line, knobs, rows, timing)
   -> props.json -> npx remotion bundle (once per source change, remotion/build, file-locked)
   -> npx remotion render build NotesCard part.mp4 --props=... --codec=h264 --crf=18 --muted
   -> beat.audio_clip + ffmpeg mux (the renderer's own, unchanged) -> out.mp4 + out.json
```

- 1080x1920, 30 fps, h264 yuv420p, CRF from `CQ_CRF` (18 by default; nightly passes its own, like every renderer),
  x264 preset from `CQ_PRESET`, no audio: the song is muxed by the renderer exactly as before, so nightly.py sees
  no difference.
- Contact sheets still work: `--frames a,b,c` makes `npx remotion still` frames into the usual 360x640 strip.
- `remotion.available()` is False when `CQ_REMOTION=0`, when node/npx is missing, or when `remotion/node_modules`
  is not installed; `render()` raises `RemotionError` on any failure. A renderer then draws with its own code.
- `CQ_CHROME=/usr/bin/google-chrome` uses a local Chrome instead of Remotion's Chrome Headless Shell (cloud
  sessions cannot reach remotion.media to download it). `CQ_REMOTION_THREADS` = Chrome tabs (default 2).
- Fonts: `remotion/` serves the repo's `fonts/` as its public dir (OFL: Figtree, Barlow Condensed, Montserrat,
  ...). No Apple fonts or marks anywhere.
- CI: `studio.yml` installs node 22 (`actions/setup-node`, npm cache on `remotion/package-lock.json`), `npm ci`,
  and caches `remotion/node_modules/.remotion` (the browser), only when a `notes*` style is in nightly.yaml or the
  run is `--only notes_*`. Any failure there is a warning: the pages are drawn with PIL that night.
- Local setup: `cd remotion && npm ci` (~375 MB with the compositor), then `npx remotion browser ensure` (or set
  `CQ_CHROME`). `npm run studio` opens Remotion Studio with the default props.

## Which formats benefit (ranked)

1. **Text pages** (`notes`, `notes_her`, `notes_him`, `notes_date`, `notes_college`; text_video.py). Pure type on
   a flat or soft background, five accounts, no per-pixel work. **Ported (pilot)**.
2. **Fact-reel cards** (post_factreel.py / `CQ_CARDS`, studio/cards.py) on psychedelic.station and
   nostalgia.hub.vhs: headline and fact cards are layout and type; draw them in Remotion as a transparent overlay
   (ProRes 4444 or PNG sequence) and composite over the numpy background (psy/liminal stay numpy). The format that
   carries two accounts.
3. **Lyric captions on @close__quarters / @dylancantor23** (mv `line`/`word`, lofi subtitles, cutout words and
   hook lines): word-timed karaoke from lines.json is what `@remotion/captions` and springs are for; again as an
   overlay over the footage.
4. **type** (the.loose.change kinetic print): justified rows, per-word inking, springs on the snare; the riso
   texture can be an SVG filter/turbulence. A full port, not an overlay.
5. **Title cards / slates on archive accounts** (vintage slate, cinema '<film>, <year>' title, glitch `NAMES`,
   rocket situation line): small, but one shared Remotion title component would give them all one quality bar.
6. **earth.data.live HUD** (opening line, count, clock, source): text over the numpy/GL globe; overlay.
7. **math typography** (chips, formulas, headers): KaTeX in Remotion would set the formulas properly, but the text
   is tied frame by frame to geometry drawn in numpy, so it is the most work for the least gain.

Keep in numpy/GLSL: psy, physics, fluid, ascii, stare/illusion/depth, glitch datamosh, vintage/cinema film
treatment, liminal ray-casting, earth's globe: per-pixel work that a browser would only slow down.

## The pilot: text pages (`engine` knob)

**Ended 2026-12-01**: the text pages are still gradient cards only (Dylan: "no animations, no extra bs"); `text_video.py`
no longer has an `engine` knob or any Remotion path, and nightly.yaml retires `engine: remotion` on every text page.
`studio/remotion.py` and `remotion/src/NotesCard.tsx` are left in place; what follows is the pilot as it was.

`text_video.py` picks `engine` (`pil` 1 : `remotion` 1) on dice of its own, so forcing it changes nothing else: the
same seed gives the same line, look, ink, face and payoff frame in both, and nightly's learner A/Bs the drawing
alone, page by page. The knob is only offered where Remotion can run (else no knob is recorded); a failed Remotion
render falls back to PIL and is recorded as `pil`. `plan.engine` says which drew the video. To stop the A/B on a
page: `retire: {engine: [remotion]}` (or `[pil]`) on its nightly.yaml target.

`remotion/src/NotesCard.tsx` draws what Python decided (rows and baselines from the same `layout()`, so the rows
break in the same places):
- **notes look**: a notes-app page of our own: warm paper, an amber back chevron + "notes", share and "more"
  buttons drawn in SVG, the time stamp, the handle as the bold title, the setup from frame 0 with a blinking caret,
  and the payoff **typed** at 42 characters a second, its first row on the reveal downbeat and each further row on
  the next beat (within 1.5 s; never before the row above has finished).
- **gradient looks** (dusk, orchid, rainbow, citrus, asphalt, meadow, lagoon, sunset, paper): the same blob formula
  on a canvas, breathing with the kick, easing back to frame 0 over the last 9 frames; the payoff rows rise on a
  spring, one a beat. White ink keeps its soft shadow.

Render time (this cloud machine, 2 vCPU, a 9 s card: the style's own cap, including audio load and mux):
notes look Remotion 23 s vs PIL 25 s; dusk gradient Remotion 29 s vs PIL 30 s; plus one 16 s bundle per run.
The Remotion files are much smaller (no grain: 0.3 MB vs 10 MB for the notes page). Estimate on the 4-vCPU
runner with nightly's `medium` preset: ~15-25 s a card, about the same as PIL; 8-10 text cards a night add
nothing noticeable. Samples: `/tmp/review/remotion/` (not in the repo).
