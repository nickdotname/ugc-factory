# Making a video, scene by scene

## Start
```
cp -r videos/starter videos/NAME      # then replace everything in it
```
- `lines.json`: what Drew says, one or two sentences a line, with the acting notes (guides/voice.md).
- `plan.py`: the order of lines and demos in each scene, with the gaps.
- `s1.py`, `s2.py`...: the pictures of each scene.
- `sound.py`: demos, small sounds and songs.
- `shorts.py`: only when you cut Shorts.

## Pictures
A scene is a list of shots, and each shot starts on a word: `(W('put your finger') - .14, finger)`. That way everything stays in time when the real voice arrives. A shot is a function `shot(F, t, T, D)` that builds what's in front of the camera and returns `F.go(world, eye, look_at, angle, [(mesh, casts_shadow), ...])`. `s1.py` in the starter shows a person, a hand, a wire and an equation. Then look through these:

| Where | What |
| --- | --- |
| `engine/parts.py`, `tkit.py`, `kit.py` | People (`hum`, `P3`), hands, wires, knobs, screens, tape machines, pianos, synths, rulers, clocks, boards, equations, plain rooms |
| `engine/human.py` | Clothes, hair, faces and poses for people |
| `engine/worlds.py` | Landscapes, trees, clouds, rocks |
| `examples/` | 30 finished scenes. Find one close to what you need and read it before you build |

Work small first: `make.py sheet NAME 1 build/s1.png mid 2` draws two small stills from every shot in a few seconds. Look at them. Fix what's empty, cut off, floating or unreadable, and look again. Change the picture every 2 to 5 seconds, and keep the camera moving a little.

Bring places back. A new place costs far more work than a new shot in an old one, so 6 to 8 places are enough for ten minutes.

## Sound
`tools/mixer.py` explains the three functions. Demos are made from waves with `engine/sounds.py` and `synth.py`, so nothing needs a license. The tool sets the loudness (-15.5 LUFS), ducks the music under Drew, and mutes it under demos.

Songs: `make.py songs` takes the singing out of every released song in ugc-factory. Use only released songs. `studio/songs/SONG/song.json` there has the tempo and where the first beat is, so a change in the story can land on a beat. The singing isn't gone everywhere: pick passages where the band doesn't sing.

## In what order
1. Scene 1 only: pictures as stills, voice (after a yes to the credits), sound, render, checks. Show it.
2. When it's liked, draw scenes 2 to 10 with estimated timing, then record them all.
3. Look at every sheet again once the real voice is in. A line can be much faster than the estimate.
4. `make.py render NAME 2 3 4 ...`. It works in 5 second pieces, so a restart carries on where it stopped.
5. `make.py sound`, `words`, `flash`, then `join`. Watch the joined file through stills every few seconds.

If the timing of a scene changes after rendering, its pieces are wrong from that point on: `make.py redo NAME 3 12 999` forgets everything after second 12.

## How long it takes
Drawing in full HD takes about 10 to 12 seconds of work for each second of video on a four core computer, so roughly two hours for ten minutes. Start long renders in the background and keep the work alive until they end. Copy finished pieces somewhere lasting as you go.

## Before you show it
- Every word heard (`words`), nothing flashing over 25 percent (`flash`), about -15.5 LUFS.
- No label under another label, nothing important in the bottom right corner (YouTube puts the length there).
- Say what you couldn't check. Nobody has listened to it yet, so ask for ears on the music, the demos and any leftover singing.

## Traps we fell into
- "Illegal instruction" from the renderer is a stale shader cache. `make.py` turns the cache off already.
- `from parts import *` brings hundreds of short names (V, A, H, m...). Do your own imports after it.
- Capital letters in a line are for Drew. Don't show them as text on screen.
- Files over about 500 MB may not fit where you keep them. `join` stays under that.
- A tunnel or stripes moving toward the camera can flicker. Slow it down or dim it.
