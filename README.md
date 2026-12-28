# Close Quarters Explains: the video kit
Everything needed to make another video for [Close Quarters Explains](https://www.youtube.com/@CloseQuartersExplains): 8 to 14 minute explainers, drawn in code as an inked 3D cartoon, narrated by an AI voice (Drew), scored with Close Quarters songs without the singing.

`guides/look-examples.jpg` shows nine frames, three from each video so far.

## Set up (any Linux computer, no graphics card needed)
The kit is a branch of its own in `nickdotname/ugc-factory`. This gets only that branch:
```
git clone --single-branch --depth 1 -b youtube-explainer-kit https://github.com/nickdotname/ugc-factory explainer-kit
cd explainer-kit
bash setup.sh words
python3 make.py sheet starter 1 build/try.png
```
Our songs and Drew's recordings are on other branches of the same repository. `make.py songs` and `make.py voice` reach them from this clone, so there's nothing else to download.

A cloud computer forgets everything it isn't told to keep. Commit your `videos/NAME` folder often, and send big files somewhere lasting: `export KIT_BUILD=/path/that/lasts KIT_SONGS=/path/that/lasts/songs`.

## How a video gets made
| Step | What | Guide |
| --- | --- | --- |
| 1 | Topic, then script, each with a yes | `guides/topics-and-scripts.md` |
| 2 | Scene 1 as a finished sample | `guides/making-a-video.md` |
| 3 | The voice, after a yes to the credits | `guides/voice.md` |
| 4 | The other scenes, checks, one file | `guides/making-a-video.md` |
| 5 | Title, thumbnail, description, upload | `guides/upload.md` |
| 6 | Shorts cut from it | `guides/shorts.md` |

`PROMPTS.md` has a message to paste for each step. `WHAT-EXISTS.md` lists the videos made so far, ideas nobody has made, and what was turned down.

## What's in here
- `make.py`: every command. Run it alone to see them all.
- `engine/`: the renderer and the parts box. `parts.py` has people, hands, wires, knobs, rooms, equations; `sounds.py` has instruments, rooms and small sounds, all made from waves.
- `tools/`: what `make.py` runs.
- `videos/starter/`: a 22 second example. Copy it to start a video.
- `examples/`: the code, scripts and word times of the three videos and the five Shorts. `python3 make.py example synth-keys 4 20 out.png` draws a frame of one. Pictures run as they are. Their sound code is there to read, because it needs recordings and songs that aren't included.
