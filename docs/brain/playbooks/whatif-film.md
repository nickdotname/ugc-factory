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
