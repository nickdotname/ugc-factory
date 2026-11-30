# Munker's illusion (and the confetti illusion): how a strong one is built

Research for the `hue` style (studio/hue_video.py) on 2026-11-30, after @eye.trick.lab's first hue post (confetti,
red/green) drew "Bro you forgot the illusion" (7 likes). Back to [[styles]].

## Sources

- Michael Bach, "Munker Illusion": https://michaelbach.de/ot/col-Munker/ (and White's effect: https://michaelbach.de/ot/lum-white/)
- Wikipedia, "White's illusion" (Munker is its coloured form): https://en.wikipedia.org/wiki/White%27s_illusion
- Akiyoshi Kitaoka, "Munker illusion": https://www.psy.ritsumei.ac.jp/akitaoka/Munkere.html ("the chromatic White
  effect is the Munker illusion"); colour illusions incl. confetti: https://www.psy.ritsumei.ac.jp/akitaoka/color18e.html
- Novick, "The confetti illusion" (Journal of Illusion, 2021): https://www.psy.ritsumei.ac.jp/akitaoka/confetti_illusion-JOI2021-6152-Article.pdf
- Novick, "How the Munker illusion works": https://www.utep.edu/engineering/novick/colors/explanation/explanation1.html
  and the basic examples: https://www.utep.edu/engineering/novick/colors/basic%20munker/
- Live Science on the confetti/spheres version: https://www.livescience.com/confetti-munker-white-optical-illusion.html
- Kitaoka's 2010 review of colour illusions: https://www.psy.ritsumei.ac.jp/akitaoka/CDC-colorillusions-review2010.pdf

## What makes it work

- History: White's lightness version (grey bars set into a black/white grating); Munker's coloured one is from his
  1970 habilitation "Farbige Gitter". Kitaoka: the chromatic White effect *is* the Munker illusion.
- Mechanism: **assimilation**. The target takes on the colour of the stripes that run **in front of** it (Novick:
  "the apparent color of the central circle is a mix of the foreground framing color and the circle's color";
  the background stripes hardly matter). Our acuity for shape beats our acuity for colour, so colour bleeds.
- Construction (Bach, Kitaoka, Novick):
  - two saturated colours alternate in stripes over the **whole** field, stripe width = gap width, **no black gaps**
    (a black stripe pulls the target towards black: it just looks dark grey);
  - identical targets (discs, bars, or shaded spheres, which read more strongly) of one colour: a third colour
    (red/pink between yellow and blue: orange vs violet, Kitaoka's pair) or a pale neutral (confetti);
  - one half: the targets fill the B stripes, so A runs over them; the other half: they fill A and B runs over;
  - opposite stripe hues give the biggest shift (Novick); desaturating the stripes weakens it;
  - fine stripes relative to the target (many across a dot). Novick: the effect is inversely proportional to the
    distance between stripes, but stripes so fine they blur become plain additive mixing; many colours (narrow
    stripes per colour) weaken it.
  - stripes with similar luminance keep it a hue effect; a light/dark pair (yellow/blue) adds White's lightness shift.

## What we draw (2026-11-30)

- 12 px stripes at 1080 wide, starting on even rows: whole 2x2 chroma blocks, and still 8 px (4 chroma px) when a
  copy is scaled to 720. Targets 192 px across (munker, 8 stripes of each colour) or 168 px (confetti, 7).
- Sets: yellow/blue over a red-pink (orange vs violet); red/cyan over pale pink; green/magenta over white;
  orange/blue over pale yellow; confetti greys (~200) in red/cyan, yellow/blue, green/magenta.
- Right-hand targets sit one stripe lower than their left twins, so the eyedropper reads the same pixel of each
  (same shading on a sphere) and the hex codes are honestly equal.
- Proof: swatches + hex codes, then the stripes in front fade off the targets and the ground goes grey: the targets
  are left as they are, identical.
- Checked: a frame through x264 CRF 32 at 1080 and at 720 (`/tmp/review/hue/compressed_check.png` in the PR's
  session) still shows orange vs violet. The old confetti (black gaps, 10 px stripes over 2-3 rows of a small dot)
  read as grey dots with dark bands.
