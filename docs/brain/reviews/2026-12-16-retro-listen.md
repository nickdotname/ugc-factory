# retro.vibes.arcade: "this song on every retro device" (style `listen`), the PS2 checklist

Back to [[README]], [[styles]] (`listen`). Dylan, 2026-12-16: retro.vibes.arcade should be PS2-era low-poly 3D about
retro things, ideally about the song itself: "listening on different retro ways: vinyl, boombox, etc and different
EQing". He had just sent back a clean modern Blender NYC sample as "not PS2 enough", so the look is held to the list
below, frame by frame, before anything is shown to him.

## What makes a frame read as a PS2 game

The references: GTA San Andreas (orange smog, coronas round every lamp, trails), Tony Hawk's Pro Skater 3/4 (chunky
tiling textures, busy skate spots, the HUD), Bully (warm vertex-lit interiors full of props), Katamari Damacy (bright
flat colour, cluttered rooms full of small objects), Jet Set Radio Future (graffiti, bold colour; Xbox, same era).

1. **Low internal resolution, no anti-aliasing.** About 448 visible lines; edges stair-step and shimmer when the camera
   moves. Here: 360 x 640 rendered, one sample a pixel, a box filter of almost zero width, scaled up 3x with nearest
   neighbour. Never smooth.
2. **Small tiling textures, crunchy.** 32-256 px, repeated: wood grain, carpet, wallpaper, brick, speaker grille,
   checker lino, asphalt. Text on posters and sleeves is blocks and shapes, not legible type.
3. **Low-poly, hard-edged models.** 6-16 sided cylinders, boxes with flat faces, silhouettes you could count the
   corners of. Nothing subdivided, no bevel-smooth.
4. **Vertex (Gouraud) lighting, baked, warm.** Light comes from the colours painted on the vertices (a lamp's warm pool
   on the wall, the cold blue from a window), not from ray-traced shading; no soft shadows. Dark **blob shadows**
   under objects instead of real ones.
5. **Distance fog** in the scene's colour (orange dusk, blue night, brown smog) that swallows the far end of every room
   and street.
6. **Glow on bright things:** lamps, LEDs, VU meters, neon, headlights, a CRT. GTA's coronas: a soft halo round each
   light, plus a bloom pass.
7. **Reduced colour, dithered.** 16-bit-ish colour with an ordered dither pattern visible in gradients (fog, sky,
   lamp pools) and some banding.
8. **Trails.** The PS2 frame-blend smear (GTA SA's "trails"): a faint ghost of the last frame on fast motion.
9. **A little jitter.** The camera snaps to a coarse grid, so slow moves step rather than glide.
10. **Alpha-cut details.** Plant leaves, steam, rain streaks, chain-link: hard cut-out edges, no soft alpha.
11. **Busy, lived-in places.** Posters, shelves of tapes and records, a lamp, a plant, a cat, steam off a mug, rain on
    the window, a car passing outside. Every set has at least five things moving.
12. **Game camera.** Slow dolly / orbit like a cutscene or the attract mode of a menu; it never sits still.
13. **Game HUD typography.** Chunky outlined type with a hard drop shadow, a small framed panel (like a track select
    or a pause menu), not a clean social-media caption.

## Dylan's correction (2026-12-16, evening): old GTA, not flat low-poly

"PS2" means **old GTA** (III, Vice City, San Andreas), Tony Hawk 3/4, Bully. Flat-coloured low-poly with a hard pixel
upscale reads as Roblox / modern indie low-poly: rejected twice (NYC format, and the first pass of this one). So:

14. **Texture everything, muddy and photo-like.** 128-256 px textures that look like shrunk photos: wood with grain,
    knots and worn varnish; carpet with stains; wallpaper with a print, yellowing and water marks; posters and sleeves
    with printed art (gradients, halftone, creases, tape); speaker grille mesh; chrome with fake environment-map streaks;
    dashboard plastic with the buttons painted in. Bilinear filtered (PS2 filtered its textures; PS1 did not). No flat
    colour surfaces except tiny parts.
15. **Shapes with PS2-game detail.** Low poly but not simple: chamfered edges, every part a device really has (platter,
    mat, tonearm with counterweight and headshell, dust cover, knobs; handle, cassette door, cones with surrounds,
    dials; belt clip, keys, foam headphones on a band; dash vents, wheel spokes, gear stick, stitched seats), shelves
    holding individual records and tapes, curtains with folds, framed windows.
16. **The picture is soft, not pixel-crisp:** rendered around 432 x 768 (PS2's 640 x 448 turned upright) and scaled
    up smoothly, like a PS2 on a TV, plus a warm San Andreas haze filter and ~35% frame-blend trails.
17. **Star / cross coronas on every light:** lamps, LEDs, VU lights, headlights, neon.

## What fails (seen before on this page and on nyc.daily.aesthetic)

- Flat colour, untextured or barely textured boxes, chunky nearest-neighbour pixels: reads as Roblox, not PS2.

- Clean, smooth, anti-aliased renders with soft global illumination: reads as modern Blender, not PS2.
- Empty rooms with one hero object in the middle of a void.
- Model-made "PS2" clips (the page's old Kaggle clips): ~0 views, near-still, no subject.

## The format

"talk by close quarters on every retro device": the song cut on bars, every two bars a new device in its own PS2 set
(record player in a bedroom, boombox on a stoop, Walkman on a bus, tape deck in a car at night, jukebox in a diner,
handheld console on a bed), and the audio of that stretch actually processed to sound like that device
(studio/listen/fx.py: EQ, band limits, saturation, wow and flutter, crackle, hiss, bit crush, mono). A HUD panel shows the
device's frequency response, so the "EQing" is visible. A second mode, `decades`, plays the same song from the oldest
device to the newest and ends on the untouched master ("now").

## Frame reviews

1. First pass (flat colours, 360x640 nearest-neighbour, pixel-sharp): reads as a modern low-poly indie game. Cameras
   that aimed at points instead of the device lost it (a Walkman sheet of nothing but seat fabric, a boombox hidden by a
   step and a railing, a car shot from inside the seat). Fixed with orbit cameras round each device (it never leaves
   the frame) and a lens shift that lifts it above the words.
2. Dylan: "old GTA style", "the shapes are too simple". Second pass: every texture rebuilt as a muddy photo-like one
   (fractal grime, stains, knots, yellowing, printed art with halftone, creases and tape, chrome with env streaks),
   bilinear filtering, every whole box chamfered, devices modelled part by part, shelves of single records and tapes,
   curtains in folds, star coronas, 432x768 scaled up smoothly, warm haze, 35% trails. The stoop in orange smog and the
   jukebox now read as PS2-era; the car and the handheld are the weakest sets (car interior is still dark and plain,
   the carpet around the handheld is empty), next to improve if Dylan likes the direction.
