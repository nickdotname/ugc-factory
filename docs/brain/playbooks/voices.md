# Playbook: the ElevenLabs voices

Back to [[README]] · the free voice and the mix: [[narration]] · styles: [[styles]].

`studio/cast.py` says who speaks where and what may be spent. `studio/eleven.py` reads and keeps. `studio/voice.py`
`book(page, lines)` puts the two behind the `speak()` the renderers already call. **Every page is `live=False` until Dylan has
heard the samples**: then set `live=True` for that page (psychedelic.station: `trip` and `mind` together, one narrator a page).

## The cast (2026-12-22)
| page | narrator | runner-up | why |
|---|---|---|---|
| @the.loose.change, the show | Ed - Sarcastic Funny Narrator | Chris - Dry Sarcastic | the reading Dylan called perfect (Chatterbox) measures 3.85 words/s, median pitch 159 Hz, spread 6.1 semitones; Ed is the nearest (3.5, 147, 5.5). Chris is the drier, flatter one (3.6, 137, 4.1) |
| @retro.vibes.arcade, the arcade show (`quest`) | Sorrel, mood `bored` | Kokoro af_sarah, free | she is a person in the story, the help line of a 1998 game; she must not sound like the clay show. 3.93 words/s, 461 credits for day 1 |
| @what.if.town, blox | Drew - Casual, Curious & Fun (Red and the narration), Warren - Effortless and Cool (Blue) | Lawrence - Bright and Informative | the stories are Red's, told in the first person: a young man telling a friend, not an announcer. Blue is lazier |
| @psychedelic.station, tripintro and mind | Matthew George - Soul soothing & Dreamy | Hollis - Calm British Sleep Storyteller | the voice is the tripper's own thought: low, close, small pitch movement. Sorrel = the aunt and the mother, Jesse = the teacher and the father |
| the `tale` stories (psychedelic.station) | a cast each: `VOICES` in studio/tale/scripts.py | none | read once by studio/tale/read.py and kept in studio/tale/reads; not read at night |

Stay free: spirit (three voices in one conversation and a being whose voice changes: Kokoro), blox's one-line parts, hue.
Pages that are silent stay silent: the pages with the views (illusions, odd one out, data) ask you to look, not to listen.

**Rules.** Voice Library voices with a notice period of two years, or an "Infinity" voice. Never a Default voice (they end
2026-12-31), never Adam, Brian, Liam or Jessica (ElevenLabs' own list of the popular ones; "Adam" is the one viewers name as
the sign of slop), no imitations, no accent as a joke.

## What we learned
- **Pace is the difference.** v4 has no speed setting and reads at 2.4 words a second; the page's best reading runs at 3.9.
  Three free fixes, all in the table: the direction `[quickly]` before every paragraph (+25%), silences capped (`cap`), and
  `tempo` (atempo, same pitch). Changing `cap` or `tempo` costs nothing: the kept reading is processed again.
- **One take a voice.** Short lines read alone drift, so a voice's lines go out as one text and are cut apart on the word
  times (`read_lines`). Changing one word buys that voice's whole part again.
- v4's word starts are ~60 ms late (measured on 186 words); `LATE` takes it off.
- Directions in [brackets] are billed as characters. Stability .3 or .5 made no measurable difference; .5 it is.

## Money (40,000 credits a month, reset about the 22nd)
Charged on 2026-12-22: **0.40 a character in eleven_v4, 0.20 in eleven_v4_turbo** (ElevenLabs' price page works out at 0.53
and 0.27: the guard estimates with those).

| | characters | credits | a month |
|---|---|---|---|
| the show, v4, an episode a day | ~1,100 + directions | ~510 | ~15,500 |
| blox, turbo | 332-555 a story, 17 stories | ~135 | the whole bank once: ~2,100 |
| tripintro, turbo | ~250 a trip, 20 trips | ~55 | the whole bank once: ~1,000 |
| mind, turbo | ~820 a topic, 32 topics | ~170 | 1 a night: ~5,100; the bank once: ~5,300 |
| spirit (not cast) | ~820 a script, 45 scripts, words change with the being | ~165 | 2 a night: ~9,900 |

A story that comes round again is free. A rewritten story is bought again: rewrite first, switch on after.
**Limits:** 39,000 a month on the account's own counter, 3,200 a UTC day over all pages (a usual night is ~1,150), a limit for each page, and 620 a day
until the reset kept back for the show. Parallel jobs are checked one read at a time, so two at the same instant can pass a
night's limit by one read at most.

## Where the readings live
The branch `voice-cache`: `reads/<day>/<page>.<key>.<credits>.json` (text, settings, word times, Opus sound). It is the cache
and the ledger. Never delete it.

## The show, a day
**Not in use.** The show is read by Chatterbox (`show day`, step `read`); Dylan turned Ed down for it on 2026-12-26 ("This is the wrong voice"). What follows is only for the day Dylan asks for a change.
1. Write E[n]. 2. Run the workflow **show voice** (day, n). 3. On any machine with GITHUB_TOKEN and GITHUB_REPOSITORY:
`show_video.py SONG n day.json --script --n N`, then `python studio/show/eleven_read.py day.json studio/show/voice/dayN` (free: it is kept).
4. `show_video.py ... --voices studio/show/voice/dayN` as before. If it exits 3, read the episode with `read.py chatter`.

## Try a page without switching it on
`CQ_ELEVEN_PAGES=blox` in the job's environment (with the key, GITHUB_TOKEN and GITHUB_REPOSITORY).

## Runner-ups on trial reels (2026-12-22)

`trial=` in `studio/cast.py` holds a page's runner-up voices. While the page is not `live`, a video draws `reader: free | eleven`; an `eleven`
video is always a trial reel (`trial: {reader: [eleven]}` in `studio/nightly.yaml`). A read that fails is recorded as `free`.
Compare them with the page's free-voice **trials** (about 30% of its other videos), not with its regular posts: a trial starts from strangers.
To finish: move the winner into `roles`, set `live=True`, drop `trial=` and the `trial:` line.
The show does not do this: it is always a regular reel (the.loose.change can send trials through Buffer since 2026-12-23, [[learning]], but only its other videos do).
