# nycfeel engine, 2026-12-17 (pass 7: formats, real neighbourhoods, no repeats)

Back to [[../styles]] and [[2026-12-16-nycfeel]] (passes 1-6, the look checklist that still holds).

Dylan on the pass 5/6 variants: "Bruh is Greenpoint even the Bronx tho? And these variants are very similar. I feel
like this whole thing needs to be improved so the long term can remain strong." Greenpoint was fixed in pass 6, but
he is right about the rest: every post was the same template (4-6 short shots, the same HUD, the same yellow "how X
must feel..." line, the camera at the same distance). At 2 posts a day a viewer sees the pattern inside a week.

## 1. Formats within the format (knob `format`)

Each is its own structure, so two posts in a row look different. All keep the approved look (textured PS2 city,
MakeHuman peds, coronas, haze, our own HUD), and every cut still lands on a bar.

| format | structure | camera | HUD | caption |
|---|---|---|---|---|
| `montage` | today's 4-6 places cut on bars (kept, rarer) | mixed | full | "how X must feel..." |
| `oneplace` | ONE corner of one neighbourhood held for the whole video; time-lapse dissolves dusk -> night -> rain (or -> snow); people come and go (each stretch is a later moment of the same street) | locked, one slow push over the whole video | clock spins between stretches | about that place ("greenpoint, 7pm to 2am") |
| `seasons` | the same corner in four months, hard cuts on bars, big month label (JULY heat / OCTOBER Halloween / DECEMBER lights / FEBRUARY snow); cast dressed for each | the same camera every time | minimal | "one corner in bushwick, four times" |
| `route` | one continuous take, no cuts: walking from the subway to the bodega to the stoop, the cab up the avenue, the bridge | follow cam | minimal + waypoint distance | "the walk home from the J" |
| `mission` | title card (our own type, "CHOPPED CHEESE RUN"), objective line, 2-3 gameplay shots of one small story, an end card ("RUN COMPLETE +$6.50") | game cams | full | "mission: ..." |
| `cutscene` | 2-3 angles of one scene with the same people (same layout), letterboxed, subtitles between 2-3 characters (missed the last train, the bodega at 2am, neighbours on the stoop) | two-shot, reverse, wide | none (letterbox) | none; the subtitles are the text |
| `pov` | first person: a slice or a coffee in hand walking the block, waiting on the platform, out the train window | eye height, head bob | none | "pov: ..." |
| `map` | starts on a full-screen map of the neighbourhood (streets, a route line, the name), zooms and dives from 70 m down to the street, then walks it | top-down -> follow | full | the place name alone |

The cut-off: `montage` weight 1, every other format 2 (so montage is ~1 in 15 once live).

## 2. Neighbourhood identity (`HOOD`, studio/nycfeel_places.py, no Blender)

A table of ~34 real neighbourhoods, each with its borough, building kinds (brownstone rows in Bed-Stuy and Crown
Heights, 6-storey prewar walk-ups on the Grand Concourse and in Washington Heights, tenements with fire escapes on the
LES, low rowhouses with awnings in Astoria, Ridgewood and New Dorp, towers in Midtown and LIC), the avenues and side
streets that are really there, the subway lines that really serve it (with real station names, and the el's line
where there is one: the 7 over Roosevelt Av, the N/W over 31 St, the J/M/Z over Broadway, the 4 over Jerome Av, the
6 over Westchester Av, the 1 over Broadway in Inwood/Kingsbridge, the B/Q over Brighton Beach Av), its shops, and the
language on its signs (Spanish in Bushwick, Washington Heights, Corona and Mott Haven; Polish in Greenpoint and
Ridgewood; Russian in Brighton Beach; Greek in Astoria; Caribbean shops in Flatbush and Crown Heights). Scenes are
drawn from the neighbourhood (`HOOD[h]['scenes']`): no boardwalk in Bushwick, no el in Park Slope.
tests/test_nycfeel_places.py checks every street, line and station against its borough (no G in Manhattan, no 7 in
Brooklyn, nothing but the SIR on Staten Island), and that a line named on a station sign serves that borough.

## 3. Variety axes (each a knob)

- `event`: none, firstsnow, heatwave (open hydrant, tees), blackout (no street lamps or rooms, flashlights and
  headlights), rushhour (wet dusk, crowds), empty (4am, almost nobody), halloween (orange stoop lights), xmas (strung
  bulbs on the fire escapes), nye (fireworks over the roofs, the clock at 23:59). Each sets the light, the crowd, the
  decorations and the cast's clothes (`season`: winter coats and puffers, summer tees).
- `hud`: full, minimal (clock and area only), none, letterbox (cutscene). Fixed by format, recorded so it is learned.
- `caption`: the family of the line: `feel` ("how X must feel..."), `pov`, `year` ("nyc in 2002"), `train`
  ("the 7 at 1am"), `mission`, `place` (the name alone, "bed-stuy, brooklyn"), `time` ("greenpoint, 4:12am").
  Not every family is drawn the same way: the trend's yellow pixel font for `feel`, a small white HUD-style tag for
  `place`/`time`, a lower-third caption for `pov`.

## 4. Anti-repetition

- nightly's subject (`SUBJECT`) becomes `format`: no format twice in a row on the page (freshen keeps it off the last
  ~5 posts while there are 7 formats).
- The renderer records `footage: ["nycfeel|DATE|format|hood|event"]` (the existing studio/used.py record, as spot
  does for its works); nightly hands it back through CQ_USED. A video's menu of neighbourhoods leaves out the ones the
  page showed in the last 6 days, and the format+neighbourhood+event combination is never repeated inside 14 days.
- Coverage: `python studio/nycfeel_video.py --coverage` counts formats, neighbourhoods, boroughs and events posted
  (from campaigns/nyc_daily/recipes.json) and lists the neighbourhoods never shown; studio/EXPERIMENTS.md says how to
  read it. Every axis is a knob (format, hood, event, hud, caption, plus the old time/borough), so the experiment
  board scores them.

## 5. Retiring the old clips

Clips made before this engine carry no `format` knob. nightly.yaml gets `require: [format]` on the nycfeel target and
src/cli.py `_retired_clips` treats a recipe without a required knob as retired (the same path as `retire:`: never
booked, and `_cancel_retired` cancels any queued post of one). All six nycfeel clips in recipes.json today are from
before pass 6 (rendered 02:58 and ~04:00 UTC on 12-17; pass 6 merged 04:17). Any montage rendered between pass 6 and
this merge is retired too: the same montage, and the next night replaces it.

## Go-live

`LIVE` in studio/nycfeel_video.py lists the formats nightly may draw. It stays `['montage']` (today's behaviour: the
montage, its lead freshened by the renderer itself) until Dylan approves the samples; going live is that one line.

## What was built and how it looked (2026-12-17)

All eight formats are in studio/nycfeel_video.py; the Blender side (layouts, camera time, POV, dive, dissolves,
events, neighbourhood streets) is in studio/planet/nycgta.py. Samples (1080x1920, real song audio, ~16-20 s), rendered
on two cores in 80-200 s each: mission (Bushwick: the last train, and Greenpoint in the first snow: the chopped cheese
run), cutscene (Crown Heights, a laundromat: "that dryer is mine"), oneplace (Bed-Stuy, a block party from 7pm to midnight, dissolving into rain),
pov (Jackson Heights, a slice in hand, then the 7's window), map (Astoria at Christmas, the map diving to the street),
seasons (Greenpoint, one corner in April, July, October and December), route (Jackson Heights in a blackout, one take
behind a cab).

The coordinator's first look (mission and cutscene both in the same bodega) led to these changes: every bodega is now
its own (walls, floor, light, its name in the neighbourhood's language, a counter sign such as HERO SANDWICHES / ATM or
CAFE CON LECHE, a cat or none, a coffee machine, plexiglass at night in the Bronx and upper Manhattan, a different
clerk); the counter's garbled poster words are gone; the shelves are painted cans, bottles, chip bags and cereal boxes;
the mission's clock runs straight through; the end card sits on a blurred, dimmed frame. The samples were moved off the
bodega (the last train on the M, the laundromat), and the bodega that remains is a different shop. The stoop cutscene
is off (`CUTSCENE_OFF`) until the stoop has a close two-shot: its corner camera looked up the block and the two
speakers were specks. The last train keeps to the el's own line (walk under it, track along it, its window), since
the platform scene is underground.

Still weak: Christmas bulbs read small at 360 x 640; the street blades show mirrored text from behind; a passer-by
sometimes walks close in front of the follow camera; signal heads stay lit (their glow goes) in a blackout.

## Pass 8: real motion capture (2026-12-17)

Dylan on the eight samples: "This is closer but the walking is still messed up and the animation could be better ...
it's still incredibly amateur." The procedural walk (passes 5-6) could not get there, so people now move with recorded
motion.

**What the research said** (sources looked at: Blender's GSoC mocap retargeting tool (`retarget.py`, Benjy Cook) and
its manual, MakeWalk (MakeHuman's BVH retargeter), the MTA wiki's GTA San Andreas animation groups, Rune Skovbo
Johansen's thesis on semi-procedural locomotion, the "distance matching" threads on the Unreal forums, and the SIGGRAPH
2021 talk "The Right Foot in the Wrong Place"):
- **Retargeting between rigs** is done by matching what the bones *do*, not their numbers. The trunk (hips, spine,
  chest, neck, head) copies the source's world rotation relative to standing; each limb bone is turned so it points
  where the source bone points, working out from the hips. This copes with different rest poses (CMU's T-pose against
  our A-pose) and proportions. Twist is left out, which is invisible at our resolution.
- **Foot sliding** comes from the body moving at a speed the legs don't cover. Games fix it in one of two ways: drive
  the body by the animation's root motion, or drive the animation's phase by the distance the body moves ("distance
  matching", cadence = speed / stride). We do both. The stride is measured on *this body's* retargeted legs: pose it in
  place, find the planted (lower) ankle each frame, and move the body so that ankle stays put. That gives the loop's
  distance and the small forward surge within each step. The planted ankle then stays within ~1-2 cm over a whole stance.
- **What made GTA III/VC/SA crowds read** (the San Andreas animation groups): each ped type has its own walk set (old
  people, gang walks, women, fat, "pro" walks), idles, chat clips and gestures. Clips are blended (walk -> stop -> idle,
  turning), playback speed follows ground speed, and every ped starts at a random phase. Variety comes from many clips
  per role, not from procedural noise.
- **Data**: CMU (free for commercial use) has plenty of walks, standing, conversation and waving. Quaternius' Universal
  Animation Library (CC0) is the obvious next source, but itch/opengameart can't be reached from here (backlog: a
  workflow_dispatch job to pull it into a release). Bandai Namco's set, AMASS and LAFAN1 are non-commercial and Mixamo
  needs a login, so none of them is used.

**Built**: `studio/planet/mocap.py` (pure numpy: BVH parser, forward kinematics, clip extraction) bakes 15 clips into
`studio/planet/peds/anim/*.npz` (~0.5 MB): 10 walks (each two whole gait cycles cut on left heel strikes from the
steadiest straight stretch, so they loop), 2 idles and a conversation (calm stretches chosen automatically: chest
upright, standing in one place, looping with a half-second blend), a wave and a dance. Clips whose posture read wrong
were left out: wait-for-bus (leaning), the pregnant woman's stand (hands on the belly), the second conversation
(arms over the head). Credits are in `peds/anim/CREDITS.md`. In nycgta, `fit(clip, body)` solves a clip onto each body
once and measures its foot-locked stride. `Ped.play` blends between frames. `walk`, `idle`, `talk` and `dance` play
the ped's own clip (chosen per ped, slow walks for the old lady), each with its own rate and offset. The walk cadence
is the recorded one (+-5%). Recorded elbows pumping up to 90 degrees are limited to 42 degrees, and wrists follow the
forearm. Errand's walk/stop/turn blends now blend between recorded poses. `CQ_NYC_MOCAP=0` falls back to the
procedural motion.

Also: passers-by inside 1.4 m in front of the lens are not drawn for that frame, and street blades are two faces a
centimetre apart, so their text no longer shows mirrored.

## Pass 9: the postcard look (2026-12-17, night)

Dylan sent the reels he wants nyc.daily.aesthetic to match ("we're super close ... just need to make it way more
advanced; I've seen people code these"). They are probably AI-made, but we build the look in code.

**What the references do** (frames at 1 fps in /tmp/sd/nyc/refs on the session machine):
- *"how hong kong must feel like..."* (a white blackletter caption at the top): every 2-3 s a new postcard moment,
  each a slice of daily life with people filling the frame. Tai chi in front of a rainbow housing estate. A man in a
  cha chaan teng mid-sip of milk tea, eyes down, an old man reading a paper behind him. A green tram under bamboo
  scaffolding. A junk on the harbour at sunset, people at the rail. A neon street at night. A street wok throwing
  flames. The camera is cinematic (medium and close shots, low angles, slow push-ins), never gameplay.
- *"how California must feel like..."* (a yellow pixel caption, as ours): friends laughing in front of the Painted
  Ladies, a convertible on the Golden Gate with a surfboard, a cable car with people hanging off it, a garage
  startup, a Yosemite overlook, a skater over a bowl at sunset, a beach bonfire with a guitar.
- *The "3ddamien" story*: a recurring character (a man in a three-piece suit at a Brazilian beach bar) with a
  running joke (he won't take off the jacket), yellow subtitles at the bottom, reaction close-ups and a payoff (he
  dances, still in the shirt and tie).
- **The look**: late-PS2 / early-PS3 remaster: clean, higher resolution, a soft warm key, bounce light, occlusion,
  shallow depth of field, haze, warm and slightly desaturated, matte, a faint grain; faces with features, clothes with
  collars, buttons and folds; no HUD.

**Built so far** (studio/planet/hero.py, postcard.py, mhdata.py; the first moment `coffee`):
- People in front of the lens are the full MakeHuman body (CC0, pulled by mhdata.py), not the crowd peds. They have
  real eyes, lashes and teeth, the 163-bone skeleton with fingers (posed by world-axis turns, `turn`), expression
  shape keys (blink, open, smile, purse, press, brows), a 1024 px painted face (soft brows, lips, stubble shadow,
  pores), a skin/cloth mask, strand-card hair over a shell, glasses, and tops as cloth shells (a shirt with a
  pointed collar, placket, buttons, pocket and turned-up sleeves; a tee; a hoodie) with the skin under them removed.
- Lit in Cycles (AgX, Principled, area lights with spread, 3-4 bounces, denoised), then graded: warm, desaturated,
  lifted blacks, softer contrast, vignette, slight colour fringing, grain.
- Props: the Greek-key deli cup, steam wisps (kept off faces), a loafed tabby bodega cat, a chip rack, a deli case,
  a beer-fridge glow, signs, grime.

**Render budget, measured** (2 CPU cores, bpy 5.3): 16 s a frame at 540x960 with 12 samples; 98 s at 720x1280
with 40. A ~20 s video at 10 pictures a second is ~50 min at the lower setting. That does not fit a 15-minute CPU
job, and the coordinator's call is not to cut the look for it. **Plan**:
1. Render this style on Kaggle's T4s, like retro.vibes.arcade already does (studio/retro_gen.py, .github/workflows/
   retro.yml): a `studio/postcard_gen.py` writes a GPU script kernel with the night's jobs (moment, neighbourhood,
   time, caption, song stretch, seed). The kernel clones the public repo, pip-installs bpy (matching Kaggle's Python),
   runs `python studio/planet/mhdata.py`, and renders with `CQ_GPU=1` (postcard.setup picks OptiX or CUDA on every
   GPU found). Back on GitHub the mp4s are checked and uploaded to a release `postcard-library` with an index.
   nycfeel's `postcard` format only reads that library (like retro_video), so Kaggle being slow never stops a night.
   Cycles on a T4 should be 10-20x two CPU cores; 2 GPUs x ~30 h a week is far more than 2 videos a night need.
2. Static moments (a held tableau, a slow camera move) render few unique frames and move the camera in post.
3. Eevee where a GPU and a display context are available (not on Kaggle's headless kernels without extra setup).
Not built yet: postcard_gen.py and its workflow (next step, after the look is approved).

**The moment list** (each a 2-3 s postcard, people doing the thing, true to the neighbourhood): 1 a regular mid-sip
from the Greek-key deli cup at the bodega counter (built: `coffee`); 2 the bodega cat asleep by the lotto machine,
the clerk reaching past it; 3 a chopped cheese on the flat-top, the spatula chopping; 4 folding a dollar slice at
the pizza window, the first bite; 5 a domino table on a Washington Heights sidewalk at dusk, a tile slapped down;
6 stickball with the hydrant open; 7 kids running through the hydrant's spray; 8 abuela on the stoop with a fan;
9 the 7 on the el at sunset over Roosevelt Av, faces in the windows; 10 a busker in a subway car, a sleeping
commuter; 11 a pole-flip crew seen by the riders; 12 a yellow cab in the rain on Fifth Av, wipers going;
13 the Brooklyn Bridge walk at golden hour, a couple's photo; 14 Coney Island: the wheel and a hot dog at the rail;
15 a dim sum cart in a Chinatown banquet hall, a lid lifted; 16 a Mott Street fruit stand, oranges bagged; 17 a
steam stack at night, a cab through it; 18 a rooftop on the 4th of July, fireworks over the river; 19 a laundromat
at 2am, folding; 20 a Harlem barber's chair; 21 a Brighton Beach grandpa with a Russian paper; 22 Astoria: old men
with coffee outside a Greek cafe; 23 Flushing: hand-pulled noodles; 24 a hot-dog cart in the snow; 25 shovelling a
brownstone stoop in the first snow; 26 the halal cart at midnight, the grill flaring; 27 a dunk on a court under
the el; 28 a kickflip at a plaza at dusk; 29 a park chess hustler; 30 a Bronx block-party DJ and a dance circle;
31 a lit square in the rain under umbrellas (our own signs); 32 a deli man slicing pastrami; 33 a delivery rider in
the rain; 34 the ferry deck at sunset.

**Story format** (`episode`): a recurring character, a running joke across posts, subtitles, reaction close-ups and a
payoff. Candidates: the guy who won't take off his fitted cap; the tourist who keeps asking the way to where he is
standing; the bodega cat who judges every order.

## Pass 10: moments that move (2026-12-17, night)

The coordinator's review of the two pass-9 stills: the slice floated beside the face and the hands didn't hold
anything; the cap sat on a bald head; the hoodie was flat; faces were plasticky; the coffee background was pastel;
the framing didn't match the references. Then: animate everything, build at least eight moments and a story episode.

**Hands that hold things** (studio/planet/act.py). Each hand gets a frame from its own rest bones (Y along the
fingers, Z out of the palm found from the rest hand's natural cupping, T to the thumb side). MakeHuman's finger rolls
make a positive X turn *open* the fingers, so the old `curl` bent them backwards; the grips use the detected sign.
`Hand.set(palm, fingers, palm_dir)` (or `set_tz`) places one empty; a four-bone IK chain puts the wrist there, a Copy
Rotation turns it, the elbow's pole follows the hand. A prop is parented to the hand at its grip's spot (`GRIPS`):
cup, slice (the New York fold, the crust's U in the fingers, the slice running out past the index finger to the
mouth), plate, pinch, rod, phone, relax, fist, flat. Verified numerically (posed hand = asked frame) and by check
frames (hand, prop and face in shot) before the production renders.

**Recorded motion on the close-up people**: CMU clips mapped onto MakeHuman bones (trunk by world rotation, limbs by
direction), no depsgraph updates; `walker` (cadence from the stride), `sit`, `live` (breathing, sway, head drift,
blinks, glances).

**Faces and clothes** (hero.py): blotchy tone, redness (nose, cheeks, ears, chin), creases (nose to mouth, lid fold,
under the eye, crow's feet and forehead lines with age), a lash line, shaded lips, asymmetry; rougher skin with more
subsurface; coat on the eyes plus an eye light by the lens. Under a garment the trunk is skin and the neck is kept
(no dark collar ring). Hoodies: sag folds, ribbed cuffs and hem, a rolled hood, round cords with metal tips. The
fitted is rebuilt: six panels, button, a ~7 cm curved brim with the grey-green undervisor and the gold sticker (no
words, no logo); the hair is cut under the crown and kept as a painted taper at the sides and back. Caps and glasses
ride the rig.

**Moments** (`python studio/planet/moments.py --list`): pizza, coffee, dominoes, train7, busker, rooftop, hydrant,
dimsum, steamstack, coney; the episode `fitted` (Lenox Av barbershop: Marcus won't take off his fitted; 7 beats with
cameras and subtitles; payoff: Dee lines him up round the cap, "Clean.").

**Video** (studio/postcard_video.py): 12 fps shots motion-interpolated to 24, 1080x1920, cut on whole beats from a
section's downbeat, the trend's yellow pixel line (or a white serif variant), episode subtitles, the song's master.

**Render cost** (2 CPU cores): ~20 s a frame at 540x960, 16 samples; a 2.8 s moment ~11 min, the episode ~1 h.
**Kaggle** (studio/postcard_gen.py, studio/postcard/kernel.py, .github/workflows/postcard.yml): written like retro
(jobs baked into the kernel, one job per GPU with CQ_GPU=1, frames zipped, uploaded to the release `postcard-library`,
indexed in studio/postcard/index.json). **Not tested** (no Kaggle from this session). Dylan: no new secrets
(KAGGLE_USERNAME/KAGGLE_KEY already serve retro); run the "postcard" workflow by hand with `ref` = nyc-engine until it
merges. The kernel pip-installs bpy and falls back to Blender 4.2's build if no wheel fits; kernel.log comes back in
the output if it fails.

**Still weak**: MakeHuman bodies under simple light are a step below the references' detail; sets are sparser than
the AI-made refs (low-res facade textures up close); steam is noise sheets; episode mouths flap rather than lip-sync;
eyes under a cap brim stay dark; the job `seed` doesn't vary a moment yet; the postcard format isn't wired into
nycfeel_video FORMATS (`LIVE` stays ['montage']).
