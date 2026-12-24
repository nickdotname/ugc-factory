# evolution: "this is your grandparent."

Back to [[README]] and [[styles]]. `studio/evolution_video.py`, `studio/shaders/evolution.glsl`; @digital.petri.dish, paused (2026-12-24).

**How it works.** Every stage is the same 57 round bones (back, skull, snout, jaw, tail, four limbs with four digits each, fins, ears, hair) placed by a
function of the beat (`POSES`), so a morph is the bones travelling: front of the body first, the tail and limbs after. The shader draws them as one
distance field (fur is marched through its strands; the cell and the colony are see-through). Places are grown out of the ground and spread from the
animal's feet (`PLACE`, `GROW`, `LIGHT`). The body is drawn in 60 px tiles, each with only the bones near it. New stage: a pose, a row in each table.

**Rendering.** Measured on GitHub runners: 50 runner-minutes for the 688 frames (3 to 6 s a frame), so 17 minutes in four parts plus 2 to join. `--part a,b` renders some frames, `--join` puts the parts together, so
it can be split over jobs. `CQ_WORLD` (0.5) is the scale the places are drawn at; the sample used 0.6667.

**What it may say.** "A cell like this", never that bacteria became humans. The animals are fossils' kinds, "something like X", and the small print says
"relatives and stand-ins, not exact ancestors". No living species as an ancestor, no ladder. Colours, eyes, fur and the early human's hide clothing are
guesses.

**Who the people are (keep it so).** An ape-to-human line that ends on a person of one visible race can be read as racist either way, so the last person is
nobody in particular: hood up, sleeves over the hands, no face, skin or hair anywhere, and they turn to the window (`turned`) so we only see a back. The
early human is one body in one dark tone, an outline against a low sun; no costume, no face, no joke.

**Numbers.** A date and a name are only up while their own animal is there (`label`): both fade out as a morph starts and the next pair comes up as it
lands. The first version ran the counter during the morph, and stills showed "419 million" beside Tiktaalik.

| stage | on screen | source | read on 2026-12-24? |
|---|---|---|---|
| cell | about 4 billion | Moody et al. 2024, *Nature Ecology & Evolution* 8 (last common ancestor of all life, about 4.2, range 4.09 to 4.33). Wikipedia's timeline says 3.8 to 3.9 | paper found, not opened; Wikipedia read |
| cells that stayed together | about 950 million | Wikipedia, Timeline of human evolution: split of animals and choanoflagellates. A molecular-clock estimate, the least certain date here; the split is not the first colony | read |
| like Ikaria | about 555 million | Evans et al. 2020, PNAS; UC Riverside release | found, not opened; Wikipedia puts the first bilaterians at 567 |
| like Haikouichthys | about 518 million | Natural History Museum, London, prehistoric fish timeline | read |
| like Tiktaalik | about 375 million | the same page | read |
| like Hylonomus | about 318 million | Wikipedia gives 330 to 300; 318 is the usual figure for Joggins, Nova Scotia | range read, 318 from memory |
| like Juramaia | about 160 million | Luo et al. 2011, *Nature* 476:442 | found, not opened; Wikipedia gives 170 to 120 (its age is debated) |
| like Archicebus | about 55 million | Ni et al. 2013, *Nature* 498:60 | title confirmed again, not opened |
| like Ekembo | about 18 million | McNulty et al. 2015, *J. Human Evolution* | the paper exists (title found); 18 is from memory |
| Homo erectus | about 1.5 million | Natural History Museum, London: about 2 million to at least 250,000; the first with human-like proportions; most agree it can be called an ancestor | read |
| you | today | | |

Before it goes live, somebody should open the four papers marked "not opened" (Moody, Evans, Luo, Ni) and the Ekembo and Hylonomus dates.

**Next episodes on the same engine** (not built; the sources are from memory and must be opened first):
- *fin to hand*: "your hand used to be a fin." One limb, the same bones, from lobe fin to thumb. Shubin, Daeschler & Jenkins 2006, *Nature* 440:764.
- *light patch to eye*: "this could only tell day from night." A flat patch cups, pinches into a pinhole and grows a lens. Nilsson & Pelger 1994, *Proc. R. Soc. B* 256:53.
- *jaw bone to ear*: "you hear with bits of an old jaw." Two jaw-joint bones shrink and move into the middle ear. Luo 2011, *Annu. Rev. Ecol. Evol. Syst.* 42:355.
- *the cell that kept its dinner*: "it swallowed this and never digested it." One cell takes in another, which becomes the mitochondrion. Sagan (Margulis) 1967, *J. Theor. Biol.* 14:225.

**Flicker, measured on the sample (2026-12-24).** Large shared changes of brightness come at most twice (one flash) in any second. In the last push into the
phone, for a sixth of a second's worth of windows, 29% of the picture has edges (rug, hoodie, phone) crossing it 3 or more times a second: movement, not flashing.
