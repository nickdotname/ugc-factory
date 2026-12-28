# The look and the sound

The look started from a reel about a jet engine: 3D that looks drawn by hand. We keep that craft with our own places, characters and colors. See look-examples.jpg.

## The look in five rules
1. **An inked cartoon that is really 3D.** Flat color in two or three steps, hard-edged shadows, thin dark lines, and small drawn details (cracks, nails, tufts of grass). Never glossy 3D and never flat stick figures.
2. **One bright color for the thing you can't see.** Sound is always cyan, electricity is green, and what a brain makes up is pink. Nothing else in a frame gets that color. A new subject can have its own.
3. **Cut things open.** If something happens inside a wall, a pipe or a balloon, slice it and show the inside.
4. **The camera is always moving a little.** Slow push or slide inside a shot, then a hard cut. Never a still frame.
5. **One joke or surprise every 10 seconds or so.** Eyes in the wall, a cushion landing, mountains in a beer.

## Writing "See" notes for this look
- Write each note as one place, one action and one camera move. Example: "Cutaway of the cave. The shout runs to the back wall and bounces. The camera follows it."
- Change the picture every 2 to 5 seconds, so about one note per sentence of voiceover.
- Name the object that shows the idea. "Cushions soak up the sound" works. "Absorption is explained" gives nothing to draw.
- Bring places back. A new place costs far more work than a new shot in an old one, so aim for 6 to 8 places in a 10 minute video.
- People are best small, from behind or in simple poses. Avoid long close-ups of talking faces.
- Real people: show them from behind, or show their hands and tools. No cartoon likeness.

## Color
| Use | Color |
| --- | --- |
| Sound, always | cyan #1FD6F5, darker each time it bounces |
| Key words | yellow #FFD63D |
| Ink lines | near black #1E121E, never pure black |
| Dark places | deep blue and teal, never grey |
| Day | strong blue sky, green or ochre ground |
| Indoors | orange wood and one opposite color, like teal |

## Words and equations on screen
- Font: Poppins (free). Bold yellow for the term, smaller white under it, both with a dark outline.
- Only new terms, names and numbers go on screen. The narration isn't captioned word for word.
- Equations are solid 3D letters standing in the scene, next to the thing they measure. Bring in one piece at a time as it's said: `eq()` in engine/kit.py does this.
- Show the words first ("distance = speed × time ÷ 2") and the numbers second.
- Use a real ruler, clock or counter in the scene whenever there's a number.

## Sound
- Every cyan streak has a sound, and it lands on the same frame as the picture.
- Each place has its own echo. The narrator stays clear, with only a touch of it.
- Music is Close Quarters instrumentals, only passages with no singing. It stays about 13 dB or more under the voice, and stops when the video wants you to listen.
- Quiet or scary parts get one held chord (first video: Passage (Waiting)). Stories get something that builds, and a fast part starts on the beat drop (first video: Won't Be the Same Again).
- Use a wide spread of Close Quarters songs. Each part of the story gets its own song, songs change where the story turns, and none comes back in the same video.
- Silence under every sound demo.

## Known weak spots
- People: faces, hands and big movements. Keep people small, or show them from behind.
- Small detail. Add cracks, nails, papers, cables, anything a hand would have drawn.
- Nothing may flash. `make.py flash` has to stay under 25 percent.
