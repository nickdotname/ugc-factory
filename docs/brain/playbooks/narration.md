# Playbook: narration (the voice on @what.if.town)

Back to [[README]] · see [[styles]], [[accounts]], [[learning]], [[traps]].

Only one account speaks: **@what.if.town** (`lowpoly_stories`, `studio/lowpoly_video.py`). The notes pages stay silent
text over the song. The voice is `studio/voice.py`; the renderer calls it, the publisher appends the disclosure.

## The storytellers (2026-12-22): read this first
Dylan on Kokoro: "a little too robotic"; on Chatterbox reading the show: "this one is perfect". Since then the story pages
(`blox`, `spirit`, and the voiced `tripintro` and `mind`) are read by **`studio/narrator.py`** (Chatterbox, MIT). Kokoro, below, is their fallback for
a WHOLE story (a narrator never changes halfway) and still reads every other voiced style.

- **Each script is read once.** The words never change from night to night, so a runner reads a script once and the reading
  is kept in the repo: `studio/voices/bank/<pack>.ogg` (opus, ~6 KB a second) + `.json` (every paragraph's words with times, which take, how well it was
  heard). Packs: `blox-<story>`, `spirit-<script>`, `trip-<plot>`, `mind-<topic>`. A night costs nothing extra. The key is the voice + the exact text: **change one word
  and that paragraph is unread again.**
- **A new or changed script:** `python studio/narrator.py --packs` lists what is unread. Read it on a runner: branch `story-voice-try`, whose `try_do.sh` runs
  `narrator.py --read-all new SECONDS` (every unread pack, trips first, only what fits in the time) and keeps what earlier runs read in `story-voice-out/bank/`; push again
  until nothing is missing, then copy `bank/*` into `studio/voices/bank/`. **One run at a time**, 40 minutes, not between 05:30 and 10:00 UTC: on 2026-12-22 six runners made
  live posts late. ~4-6 s of runner per word. Not done in time? With 1 to 12 unread scripts `studio.yml` (what.if.town's and psychedelic.station's own runs only) installs Chatterbox
  and reads live, at most `CQ_NARRATOR_SECONDS` (1,500) a render; with more than 12, or past that, Kokoro.
- **Listen again before it goes in the bank:** `narrator.py --check DIR` transcribes the finished files with a bigger recogniser (medium.en) than the one that chose the take, and
  measures seconds a word, the longest hole and the level. `BAD` = look at the two texts; numbers and spellings (11 / eleven) are not mistakes. To read one paragraph again, delete its
  entry from the pack's .json and set `CQ_NARRATOR_SEED=1000` (other takes of the same words).
- **What makes it sound told:** one voice's lines in a row are one paragraph, one breath (max 42 words); 2 to 4 takes (6 for a line of 1-3 words); the take kept is
  the one a recogniser (faster-whisper small.en) hears right, near the voice's pace (narrator 3.7 words/s, spirits ~2.8), with the widest pitch swing. ~5-7 s of
  work per second of speech per take on a runner.
- **Voices** (`VOICES`): the narrator, and Red, is Chatterbox's stock voice. Everybody else is invented: `studio/voices/ref/*.flac` are averages of 2-3 of
  Kokoro's stock voices, shifted in pitch (`REFS`, `--refs`). Never put a recording of a person there.
- **Spirits:** four readers (deep, hush, reed, glass), one per script; the being changes the reading (`BEING_PITCH`, `SPIRIT_FX`: a black hole is three semitones down
  and slower, a jellyfish wobbles). The trips keep their time-modulated inner voice (`moment_video.inner_fx`).
- **Code:** `voice.perform(pack, lines, tmp)` = paragraphs with line and word times; `voice.clips()` = one clip a line; `voice.faster()`. `CQ_NARRATOR_OFF=1`
  forces Kokoro (for a before/after).

## How it works (Kokoro, the fallback)
1. **Speech.** Kokoro-82M (Apache 2.0, runs on the CPU, no key) reads the story through `voice.speak(text, voice=
   voice.VOICES['lowpoly_stories'])` → `(wav, seconds, [(word, start, end)])`, 24 kHz mono. One fixed voice per
   account (`VOICES`, `af_heart`), so the page sounds like itself. Kokoro 0.9 stamps every token with start/end
   (the renderer lands caption chunks on the spoken words); an older build gets a per-character guess.
2. **The mix.** `voice.mix(song_clip, [(wav, offset_s, seconds), ...], out_m4a, stems=voice.stems_of(song_dir),
   t0=t0 - stems_start_sec)` is one ffmpeg run: each voice clip at its offset, levelled to about -16 LUFS; the song
   ducked 12 dB (`duck_db`) under every spoken range by a volume envelope (120 ms dive, 400 ms return: the ranges are
   known exactly, so nothing is left to a sidechain detector to guess); and, when `stems/` has Drums, Bass and Other,
   the master crossfades to the band without the singer for the padded speech ranges (`MUTE_PAD` 0.15 s, ranges
   closer than 0.6 s stay joined), so two voices never overlap, and the full mix comes back for the last shots.
   `mute=[(a, b), ...]` lets the renderer widen the mute to a whole shot. The repo's stems are the small mono 22 kHz
   copies, so under the speech the band is mono; at -12 dB it does not show. Full `.flac` stems are used first when
   they are on disk.
3. **Fallback.** Anything that stops speech (kokoro missing, model not cached and huggingface.co unreachable, a voice
   file that never downloaded) raises `voice.VoiceUnavailable`. The renderer catches it and renders the silent video
   with `voice=off` recorded; the nightly job never fails for a voice.
4. **Disclosure.** `voice.disclosure()` → `voice: ai narration`. Meta asks realistic AI-made voice to be labelled, so
   the publisher appends that line to the caption of every narrated post (the clip's record says `voice: on`).
   Statement, not an ask: it is not engagement bait.

## The knob
`voice: on | off` in the low-poly renderer (`Video.plan_spoken` / `plan_beats`), picked through `K.pick('voice',
['on', 'off'], r, weights=[3, 1])` like every other knob, so the learner measures whether a spoken story keeps people
longer than silent words on the beat. Force it for a night with `set=voice=on` (or `off`) on `studio.yml`. When the
voice is unavailable (or the mix fails) the clip is recorded as `off` whatever was picked, so the numbers stay honest.

With the voice on: one `speak()` per shot; a shot starts on the first beat after the previous narration ends (+0.3 s),
lasts at least as long as its words, and each caption chunk appears as its first word is spoken (the "what if" chunk
from frame 0, for the cover). A story longer than the clip is read again up to 1.3x faster; shots that still do not
fit are left out whole (the log says `voice: 4 of 5 shots fit`), never cut mid-sentence. The posting core
(`src/cli.py` `_voiced_clips` / `_disclosed`) appends the label to every caption of a clip whose recipe says `voice: on`.

## Where the model lives
`~/.cache/huggingface/hub/models--hexgrad--Kokoro-82M` (about 330 MB plus `voices/af_heart.pt`). `studio.yml`
installs torch (CPU wheel) and `kokoro>=0.9` only on nights `studio/nightly.yaml` has a `style: lowpoly` target,
caches that folder with `actions/cache` keyed `kokoro-model-<kokoro version>-af_heart`, and runs `voice.warm()` so a
cache miss downloads once per version. Kokoro needs Python < 3.13 (the job runs 3.11) and `espeak-ng` (its fallback
G2P, on the apt line).

## Testing
- **Unit tests** run anywhere: `python -W ignore -m pytest -q -p no:warnings tests/test_voice.py` (a fake pipeline, no
  download; two real ffmpeg mixes on synthetic tones check the duck depth and the singer swap).
- **The model itself only in Actions.** Cloud sessions cannot reach huggingface.co and run Python 3.13, so the real
  voice is never heard locally. Run `studio.yml` with `campaign=lowpoly_stories`, `count=1`, `set=voice=on`; the log
  shows `narrator ready` after the warm step and the renderer's `done` line with `voice: on`. Pull the clip from the
  library release (`gh release download assets-lowpoly_stories-<song>`), listen: the words should sit on the voice,
  the song should drop under it and come back clean, the singer should not be heard while the narrator speaks.
- If the warm step warns (`model could not be fetched`), that night's stories are silent, not missing: look at the
  Actions log for the huggingface error, re-run the workflow later; nothing to fix in the repo.
- A new Kokoro voice: change `VOICES['lowpoly_stories']` and the cache key suffix in `studio.yml`; one voice per
  account, never a menu (the page must stay recognisable).
