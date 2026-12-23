# Playbook: drawing a page film ourselves (shoot.mjs)

Back to [[README]] · styles: [[styles]] · what broke before: [[traps]].

Our three.js styles are pages. HyperFrames opens a page, tells it a time, takes a screenshot, and does that for every frame. For
`townlaw` that took **4.1 s a frame for a picture the page draws in 0.2 to 0.4 s**: 73 minutes for 35 seconds. `studio/animkit/kit/shoot.mjs`
does the same three things and nothing else: **9 minutes** for the same film (2026-12-23, one GitHub runner, 1080x1920; the drummer,
a heavier scene, 15). The two files were compared frame by frame: the same film, no frame repeated.

## Who can use it
A page that is a pure function of the time it is told: it draws on the event `hf-seek` (every three.js page we have) or its motion is a
GSAP timeline in `window.__timelines`. Not a page that plays, counts frames, or draws with `Math.random()` while it runs.

## Switching a style
1. **Compare first.** Push to `townlaw-try` with the message `check <style>` (or run the style's own stills with `CQ_SHOOT_CHECK=1`). Each
   moment is taken by both tools; the log says how far apart the pictures are (0 to 255) and what a frame costs. Look at the sheet
   too: `frame-*.png` is HyperFrames, `*-direct.png` is ours.
2. Under 2 everywhere, and the sheet looks the same: set `CQ_DIRECT=1` for the style. `anim.render` then uses shoot.mjs, and goes back to
   HyperFrames by itself when the capture fails.
3. Render one whole film and look at it before it goes into the night.

If the pictures differ: fonts that had not arrived, or data still loading. Set `window.pageReady = false` at the top of the page and `true`
when it can be drawn; shoot.mjs waits for it.

## Making the page itself cheaper (software GL pays per pixel)
`bench <story> <times>` on townlaw-try prints what each pass of law.html costs. What it showed, a frame at 0.75 size, before and after:

| | before | now, at full size |
|---|---|---|
| whole frame | 380-520 ms | 170-200 ms |
| ambient occlusion | ~40% of it | half size: it is soft anyway |
| glow | 30-70 ms | half size |
| depth of field | draws the whole scene again | gone; at our apertures nobody saw it |
| shadows | ~5 ms | not worth touching |

**Smooth edges:** EffectComposer's own targets have none. Do not give them `samples`: three.js throws the picture away after resolving it, and
GTAOPass, which blends over it, turns every frame black under its captions. Draw the scene into a multisampled target of its own and copy it
in (law.html, `ScenePass`). shoot.mjs stops when the 3D picture is one flat colour.

## Which live styles would gain
Render minutes in the night of 2026-12-23, from the studio logs (all styles together 842; styles drawn as pages about half of that). The
gain is only known once `check` has run for the style: a page whose own drawing is slow gains less.

| style | page | minutes that night | videos | minutes each | checked |
|---|---|---|---|---|---|
| spirit | psy_station | 95.5 | 2 | 47.7 | CHECK_spirit |
| tripintro | psy_station | 85.1 | 4 | 21.3 | CHECK_tripintro |
| blox | lowpoly_stories | 62.3 | 2 | 31.2 | CHECK_blox |
| held | nyc_daily | 38.3 | 1 | 38.3 | CHECK_held |
| holo | psy_station | 21.2 | 1 | 21.2 | CHECK_holo |
| triptake | psy_station | 19.2 | 1 | 19.2 | CHECK_triptake |
| onenight | nostalgia | 18.7 | 1 | 18.7 | CHECK_onenight |
| onetake | lowpoly_stories | 16.2 | 1 | 16.2 | CHECK_onetake |
| memory | nostalgia | 13.8 | 2 | 6.9 | CHECK_memory |
| arcade3d | retro_arcade | 11.5 | 2 | 5.7 | CHECK_arcade3d |
| mind | psy_station | 8.4 | 1 | 8.4 | CHECK_mind |
| math3d | toon_edits | 7.8 | 1 | 7.8 | CHECK_math3d |
| mazerun | algo_races | 7.7 | 1 | 7.7 | CHECK_mazerun |
| boss | retro_arcade | 5.4 | 1 | 5.4 | CHECK_boss |
