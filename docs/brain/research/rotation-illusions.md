# Rotation and motion illusions: what makes them work, and what the big pages post

Research for @rotation.illusions (`illusion` style, studio/illusion_video.py) on 2026-12-02, after Dylan asked for it to
be "more high quality like similar accounts" and for illusions that visibly work. Back to [[styles]].

## Our own numbers first (cqdash/data.json, 2026-12-02 17:06Z, 32 published posts)

- cloud: median ~2,390 views (n=10; best cloud·hourglass 3,118, worst cloud·helix 488). shadow: median ~1,780 (n=7;
  shadow·heart 216 the floor). ames 1,684 and 2,068 (2 of 2). group 2,224 on its first varied figure after four
  identical figures at 226-311. wheel 2,005 then 195-473. cone 201-622 (retired).
- Watch: 7.5-12 s on the winners, 19 s on two (group·mug, cloud·cube); skip 35-50 %. The account is still the
  network's best on skip rate.
- What the frames show (posted files from render-illusions-2026-11-29..12-02, sheets in the PR's session
  /tmp/review/illusions2/posted/):
  - cloud: works. Shape on frame 0 with the question, the cue makes the near side brighter and bigger: you can see
    the flip. "now it turns right →" did not say *what* moves right.
  - shadow: the one that broke. The silhouette was drawn with 11 px aliased circles closed by a square kernel:
    stair-stepped edges and black square holes inside the shape (shadow·heart, the 216-view post, has two on frame 0).
    The switch to dots was a hard cut.
  - walker: 15 dots 520 px tall, the far-side cue barely visible (dim 0.35, size x0.7): on a phone it read as a few
    dots, not a person.
  - group: 20 bare dots read as noise until the lines come in; it only works with the lines.
  - ames: good; the far side dim cue is obvious.

## The perception science (what makes each strong)

- **Ambiguous rotation (kinetic depth effect, spinning dancer).** An orthographic projection of a turning object has
  no depth sign, so the brain picks one and flips now and then. The [spinning dancer](https://en.wikipedia.org/wiki/Spinning_dancer)
  (Kayahara 2003) is the canonical one: about two-thirds see it clockwise first in a 1,600-person survey, a follow-up
  found a *viewing-from-above* bias that grows with camera elevation, and versions with white edges drawn on the legs
  fix the direction (exactly our cue phase). Ways to make it switch: look at the foot / the shadow, look away, blink.
  Reversals are governed by physical plausibility ([Pastukhov, Vonau & Braun 2012](https://alexander-pastukhov.github.io/pdf/Pastukhov,%20Vonau,%20Braun%20-%202012%20-%20Believable%20change%20Bistable%20reversals%20are%20governed%20by%20physical%20plausibility.pdf));
  rated depth in multidot displays rises with dot count and with rotation that is not too fast
  ([Dosher, Landy & Sperling 1989](https://sites.socsci.uci.edu/~whipl/staff/sperling/PDFs/Dosher_et_al_KDE_rating_JEP_1989.pdf)).
  For us: keep the elevation small (ours is 0.2 rad), no perspective, every dot the same size and brightness while
  undecided; a filled silhouette must be clean (any ragged edge or hole is a cue or just looks cheap).
- **Dual-axis illusion** (Frank Force, finalist, Best Illusion of the Year 2019; 1.2M+ YouTube views by 2019, 2M+ by
  2022: [The New Daily](https://thenewdaily.com.au/life/science/2019/12/19/optical-illusion-dual-axis),
  [Creative Bloq](https://creativebloq.com/news/dual-axis-optical-illusion), [ZME](https://www.zmescience.com/science/frank-force-illusion-of-the-year-162594)).
  A Lissajous curve whose phase slides seems to turn about the vertical *and* the horizontal axis; which one you see
  depends on where you look. Why (our derivation): (sin(a t + ph), sin(b t)) with t -> t + d/a is
  (sin(a t), sin(b t - b d/a)), so sliding x's phase is the same picture as sliding y's: a wire on an upright cylinder
  spinning, and on a lying one rolling.
- **Stepping feet** (Anstis 2001; [Wikipedia](https://en.wikipedia.org/wiki/Stepping_feet_illusion),
  [Michael Bach](https://michaelbach.de/ot/mot-feetLin/), [Kitaoka's review](https://www.psy.ritsumei.ac.jp/akitaoka/footstepillusion-movies-figures.html)).
  A dark blue and a yellow block glide at one speed over black and white stripes and seem to step in turn: higher
  contrast looks faster, so the blue block slows on black and the yellow on white. Strongest when each block's
  luminance matches one stripe colour (its edges vanish there), with an even number of stripes per foot (Bach: 4; odd
  gives a worm-like stretch instead), and when you look between the feet. Taking the grating away kills it, which
  is the proof.
- **Pinna-Brelstaff rings** ([Bach](https://michaelbach.de/ot/mot-PinnaBrelstaff/), [MathWorld](https://mathworld.wolfram.com/Pinna-BrelstaffIllusion.html),
  [Perrinet](https://laurentperrinet.github.io/sciblog/posts/2010-08-05-Pinna-illusion.html)). Two rings of squares,
  each square with two black and two white sides, the two rings with the polarity reversed. Moving towards/away from
  it, or just scaling it while you fixate the centre, makes the rings seem to counter-rotate: the edges' luminance
  profile drives motion detectors ~45° off the true (radial) motion. Removing the slant/polarity kills it.
- **Motion binding** (Lorenceau & Shiffrar 1992; [Bach](https://michaelbach.de/ot/mot-motionBinding/)). A diamond
  going round in a small circle behind four covers at its corners: with visible covers you see one diamond circling;
  with covers the colour of the page the four sides seem to slide separately in pairs, though nothing changed but the
  covers' colour. The line ends become the lines' own and carry the wrong motion.
- **Peripheral drift / rotating snakes** ([Kitaoka](https://www.psy.ritsumei.ac.jp/akitaoka/VSJ03sab.html)): motion
  runs black -> dark grey and white -> light grey; strongest in peripheral vision, with fragmented curved edges in
  polar layouts, probably driven by eye movements. Weak on a small phone screen held centrally, and the famous figures
  are Kitaoka's artwork: not built (an idea for later, our own pattern only).
- **Motion aftereffect spiral** ([Bach](https://michaelbach.de/ot/mot-adaptSpiral/)): ~20 s of staring, levels off at
  ~30 s; already eye.trick.lab's `stare` spiral, so not here (the two accounts keep separate formats).

## What the big pages do

- The viral ones are a single ambiguous turning thing and a one-line question: the spinning dancer, the rotating horse
  (TrippyHub on TikTok, 6.1M views, 290k likes: "what direction is the horse rotating?",
  [Creative Bloq](https://www.creativebloq.com/news/rotating-horse)), the dual-axis shape. Comments fill with people
  disagreeing and describing how they made it switch; the post never needs to ask for that.
- They show it big, clean, high contrast, from frame 0; no intro.
- Our extra, which they lack: the video *proves* it (flips it for you, takes the stripes away, uncovers the corners,
  marks the square that never turns). Keep that: it is the reason to watch to the end.

## What we built (2026-12-02)

| kind | what | proof | weight |
|---|---|---|---|
| axis | Lissajous (3:2, 5:4, 4:3, 5:3 per video) sliding phase, 11-14 px line | near half bright/thick with a black gap where it crosses in front, for the spin reading, then the roll reading | 2 |
| feet | 44 px stripes, feet 4 stripes long (176 x 100 px), blue (20,30,165) / yellow (250,235,40), one crossing per 4 bars (~150 px/s at 120 bpm) | stripes fade to grey: they glide together; stripes back | 2 |
| pinna | rings r 250 / 415, squares 40 / 50 px, 6 px edges on grey 128, scale 1 ± 0.16 every 2 beats, fixation dot | one square per ring marked red with its radius: it only moves in and out | 2 |
| binding | diamond half-diagonal 360, circle r 55 every 2 beats, covers 200 px | covers grey (one square), then gone (plainly a square), then page-black again | 2 |

Improved: shadow silhouette (2x supersampled, round kernel, smoothed, small holes filled, area-downsampled: no holes,
no stair steps) and cross-fades into the dots; a `dancer` shape (our own: capsules for limbs, a tutu); walker 580 px tall
with dots 19 px and a stronger far-side cue; cloud's cue line says what moves ("now the front moves right →"); every
on-screen line shrinks to fit the safe width.

## Ideas not built

- Opener ideas for the `opener` knob (another branch): a 0.5 s "freeze" of the undecided shape with the question,
  then motion; or start mid-turn at the most ambiguous angle (edge-on).
- Two shells turning opposite ways; a hollow-mask dot shell; a peripheral-drift pattern of our own on a full-screen
  ring (test on a phone first).
- Per-kind caption banks: `src/cli.py` BANK_KNOBS is only `("scene",)`; adding `kind` would let
  `captions/illusion-feet.txt` etc. carry questions true of one kind. Shared code, so left for the operator.

## Built 2026-12-24 (paused)

`shadowplay` and `mirrorshape`: the same ambiguity as something filmed, with a reveal on the drop ([[styles]]).
