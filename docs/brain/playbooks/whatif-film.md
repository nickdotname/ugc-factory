# Playbook: a neighborhood film (style `whatif`, @nyc.daily.aesthetic)

Back to [[README]] · styles: [[styles]] · how frames are taken: `studio/animkit/kit/shoot.mjs`.

"hooking up with a guy in bushwick", "... with a girl in bushwick", "what if staten island disappeared" (2026-12-28). One place a film, about 24 s, a joke every two seconds,
a narrator who reads it like bad news, every word on screen as it is said, and the last picture is the first. Films are booked by hand; nothing here is drawn at night.

## What makes one (Dylan's notes on the way: science questions, a disaster film about a chicken shop and a rude cat were all "not quite it")
- Two short sentences, and the second kills the first: "he explained landlords for an hour. / his dad is one." Mean about habits, apartments and rent; never race, religion, bodies, sexuality, politics or crime. Both halves equally mean.
- The picture is the joke: readable with the sound off. Then a second gag for whoever watches again (the pigeon, the part number on the whiteboard, everybody's bangs).
- The two leads stay: she (pink coat) in the guy episodes, he (blue coat, buzz cut) in the girl episodes. They pass each other on the platform.
- The first line after the drop is the loudest picture.
- The last thing she or he carries comes from the night (Hannah's bag, the bangs, a MATT vest, the podcast), and it is on them in frame 0. The other lead walks past wearing theirs.

## Changed on 2026-12-28, after Dylan had watched four of them
"These are good but the voice isn't great and I feel like it's a little too much when it should be a little more connected/easier to keep track of."
- **One story, told by the person it happened to**, like a voice note: every line is caused by the one before (so, then, which is when). 8 or 9 beats of ~3 s, two or three places, the camera stays and people come in, one gag behind it, no clock, at most two words of colour.
- **One stranger carries it** (dev, kyle, other matt, jess): in every shot, beside the lead in frame 0, and in the last line: "___'s actually really nice." Texts: [[../reviews/2026-12-28-whatif-texts]].
- **The voice is Chatterbox**, not Kokoro (he had already called Kokoro "a little too robotic"): `studio/whatif/tell.py`, five invented voices; which two are the leads is his to say. Reading: put the script in `studio/whatif/tell/<name>.json`, one line `<name> <voice>` in `want.txt`, push to `whatif-read`; it comes back in `studio/whatif/tell/out` on that branch. About 5 minutes a script.

## Since 2026-12-29: the viewer asks, and the song gets its own part
- **A request opens the film**: `"comment": "do bensonhurst"` in the film's json shows a plain bubble with those words for the first 1.35 s, then the title takes its place. Never the name or the picture of who wrote it.
- **The song's part**: 7 to 11 s in the middle where nobody talks and the joke pays off (shots with `"words": []`, the first of them is `drop_shot`). `sung` puts confirmed lyrics on screen at their song seconds; `hits` are song seconds the shots can move on.
- **`song_cuts`**: [seconds from the drop, song second] for each piece. A quiet part of the same song plays under the story, the loud part starts on the drop shot, and a quiet part comes back for the last lines. Cuts are on the beat only, nothing is turned up or down (`tests/test_whatif.py` checks both).
- Films made this way: `bensonhurst_guy` (Subway Maintenance), `bushwick_girl_v2` (Fixation), `murray_hill_guy_v2` (Talk), `west_village_girl_v2` (Myth of Sisyphus).
- Rendering on a runner: `.github/workflows/whatif_try.yml`, one film name in `studio/whatif/render.txt`; about 11 to 35 minutes; the film comes back on a branch `whatif-out-<film>-<run>`.

## The files
| what | where |
|---|---|
| lines, lengths, song window | `studio/whatif/<name>.json`: `film` is a list of shots, `half` = their length in half beats, `*word` = yellow, `break` = the second sentence starts here, `cue` = a word whose moment the shot needs |
| the shots | `studio/animkit/skills/whatif/films/<name>.js` |
| people, moods, rooms, props, signs | `.../whatif/kit.js` (`person`, `pose`, `MOOD`, `room`, `mattress`, `phone`, `bus` ...) |
| the leads, the street, the platform, cats, van, chairs, sofa | `.../whatif/sets.js` |
| the reading | `studio/whatif/reads/<name>/` (Kokoro am_onyx, free, kept). New lines: `read.py lines.json OUTDIR` in a Python with kokoro-onnx and faster-whisper, run where `model_quantized.onnx` and `voices.bin` are; then to ogg |

    python studio/whatif_video.py <name> DIR --at 0,2.5,4           # stills, a second each
    python studio/whatif_video.py <name> part.mp4 --from 0 --to 8   # a part, no sound
    python studio/whatif_video.py <name> out.mp4                    # the film: about 5 minutes on two cores
`bash studio/animkit/setup.sh` first (three.js). **Say the lines first, then cut**: the lengths follow the reading, and the shots before the drop have to add up to where the drop is.

## Traps
- The frame is narrow: at 5.4 m and fov 44 you see 2.4 m. Keep people within 0.95 m of the middle.
- Captions stand at y 1200 to 1400: nothing that has to be read may be there (a bag, PAY, a sign).
- The song is at one level from first to last; only the voice is shaped, and where the sum would clip the voice gives way.
- A phone, a poster: words of our own, no app's look. No real people's names beyond first names.
- Say numbers as words, and listen: "one am" was heard as "one of them".
