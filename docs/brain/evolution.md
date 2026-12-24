# evolution: "this is your grandparent."

Back to [[README]] and [[styles]]. `studio/evolution_video.py`, `studio/shaders/evolution.glsl`; @digital.petri.dish, paused (2026-12-24).

**How it works.** Every stage is the same 57 round bones (back, skull, snout, jaw, tail, four limbs with four digits each, fins, ears, hair) placed by a
function of the beat (`POSES`), so a morph is the bones travelling: front of the body first, the tail and limbs after. The shader draws them as one
distance field (fur is marched through its strands; the cell and the colony are see-through). Places are grown out of the ground and spread from the
animal's feet (`PLACE`, `GROW`, `LIGHT`). The body is drawn in 60 px tiles, each with only the bones near it. New stage: a pose, a row in each table.

**Rendering.** Measured on GitHub runners: 50 runner-minutes for the 688 frames (3 to 6 s a frame), so 17 minutes in four parts plus 2 to join. `--part a,b` renders some frames, `--join` puts the parts together, so
it can be split over jobs. `CQ_WORLD` (0.5) is the scale the places are drawn at; the sample used 0.6667.

**What it may say.** "A cell like this", never that bacteria became humans. The animals are fossils' kinds, "something like X", and the small print says
"relatives and stand-ins, not exact ancestors". No living species as an ancestor, no ladder. Colours, eyes, fur and the wrap round the early human's waist are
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
- *light patch to eye*: "this could only tell day from night." A flat patch cups, pinches into a pinhole and grows a lens. Nilsson & Pelger 1994, *Proc. R. Soc. B* 256:53.
- *jaw bone to ear*: "you hear with bits of an old jaw." Two jaw-joint bones shrink and move into the middle ear. Luo 2011, *Annu. Rev. Ecol. Evol. Syst.* 42:355.
- *the cell that kept its dinner*: "it swallowed this and never digested it." One cell takes in another, which becomes the mitochondrion. Sagan (Margulis) 1967, *J. Theor. Biol.* 14:225.

**Flicker, measured on the sample (2026-12-24).** Large shared changes of brightness come at most twice (one flash) in any second. In the last push into the
phone, up to 29% of the picture has edges (rug, hoodie, phone) crossing it 3 or more times a second: movement, not flashing.

## Film 2, `fin`: "your hand used to be a fin."

`studio/fin_video.py`, `studio/shaders/fin.glsl`; knob `film: fin` of the same style, own captions (`evolution-fin.txt`). 12 bars, so a song must give 18 to 24.2 s
for them, or exit 3. Run it as `CQ_KNOBS='{"film": "fin"}' python studio/evolution_video.py ...` (`--frames`, `--part`, `--join` as above).

**How it works.** A stage is a set of numbers (`POSES`: angles, lengths, curls, thicknesses, skin), not a drawing, and a morph moves the numbers, so no bone
stretches or tears on the way. `Limb` turns them into 57 round bones of skin, 42 of skeleton and one flat web (fin rays, toe webbing, wing, flipper; its outline
is 96 points, sent as a distance map). The shader finds the skin, then goes on inwards to the skeleton. The places are film 1's, out of focus, with cameras of their own.
Colours are the message: amber = one bone, red = two bones, green = small bones, blue = fingers, all the way through.

**What it may say.** The fin's end bones stay green until they are toes: whether fin radials *are* fingers is unresolved, so the film never calls them that.
Bat, whale and horse are "a cousin, not an ancestor" and carry no date. The hand is a knitted glove and a sleeve: nobody's skin.
Skin colours, webbing outlines and the exact number of small bones (seven are drawn everywhere; yours has eight) are simplified.

| on screen | source | read on 2026-12-24 (through a summary of the page)? |
|---|---|---|
| Eusthenopteron, about 385 million; humerus, radius, ulna in the fin | Wikipedia, Eusthenopteron; the three bones also in Homology (biology) | yes |
| Tiktaalik, about 375 million; wrist bones; "good for push-ups" (could prop itself up in shallow water); never claimed as a direct ancestor | Wikipedia, Tiktaalik (specimens 375 to 383) | yes |
| Acanthostega, about 365 million, eight digits on the hand, webbed, for paddling | Wikipedia, Acanthostega. It also says it "lacked wrists": the green bones there are a simplification | yes |
| Hylonomus, about 318 million; five toes | film 1's date (range 330 to 300 read). Five toes on its front foot is from memory | date range only |
| Juramaia, about 160 million; the paw | film 1's date (debated). The paw is a stand-in for an early mammal's | not opened |
| a bat's wing, a whale's flipper, a horse's leg, our hand: the same forelimb | Wikipedia, Homology (biology) | yes |
| bat: thin ulna fused to the radius, long webbed fingers | Wikipedia, Bat wing development. The short free thumb is from memory | yes |
| whale: five digits (toothed whales), extra finger bones | Wikipedia, Flipper (anatomy) | yes |
| horse: ulna fused to the radius, one toe (the middle), splint bones | Wikipedia, Limbs of the horse | yes |
| Ekembo, about 18 million, an early ape | Wikipedia, Ekembo: 20 to 11.6. The shape of its hand and its grip are from memory (general to apes) | date range |

**Measured on the sample (Talk, 23.6 s, 708 frames, places drawn at 0.6667).** 47 runner-minutes, 15 on the clock in four parts, plus 2 to join. The water level must travel
all the way from one stage's to the next: clamped, it jumped past the lens on the landing and the picture popped (frames 178 and 217 of the first render).
Flicker: no whole-picture flashing; at worst, in the whale to horse morph, about 19% of the picture has edges (the limb, the skyline) crossing it 3 or more times in a second.
