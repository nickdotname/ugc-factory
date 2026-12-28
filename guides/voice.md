# The voice: Drew

The voice is Drew ("Casual, Curious & Fun") from ElevenLabs, on the model Eleven v4 Turbo. Every directed line of two videos is in `examples/echo/directions.json` and `examples/synth-keys/lines.json`. Copy how they do it.

## Before recording
1. **Give each scene a shape.** Start small, open up, end somewhere new. The first scene of the echo video goes whisper, shout, frightened whisper, amused aside, wonder, then quick and playful.
2. **One note per change of mood**, in square brackets right before the words it's for. Never stack two moods that fight each other.
3. **Describe a person, not a sound.** "[conspiratorial, amused]" works. "[dramatic]" is too vague.
4. **Capitals for the one word that carries the line.** One or two a paragraph: "NOBODY has ever told you".
5. **Dots for a held breath**: "And something... answers you." Save them for a reveal.
6. **Slow for new and important, quick for lists and jokes.**
7. The words themselves stay as the script has them.

## Notes that worked, measured on this recording
| Note | What came out |
| --- | --- |
| [whispers, close, tense] | a real whisper, almost no voice in it, and it opened up by itself on "so you call out" |
| [whispers, frightened] | a full whisper |
| [exhales] | a real breath before the next line |
| [calling out into the dark, nervous] then [shouting] | one timid hello, one loud one |
| [conspiratorial, amused], then [animated, wide-eyed] | pitch climbs a lot through the paragraph |
| [creeped out, slow] | drops low and quiet |
| [awed, soft], [tender, sad] | quieter and slower for each myth |
| [building excitement], [playful, quick] | fast and high energy |

"[warm, leaning in]" came out flat, so that line was redone.

## Settings
- Stability 0.3 (0.5 is safer and flatter), similarity 0.8.
- Record a paragraph or two at a time, so one weak line doesn't mean paying for everything again.
- Notes in brackets cost credits like words do, so keep them to two or three words.

## Whispering
- Up to about 10 seconds, then open up. Longer gets tiring.
- Keep it about 3 dB under the normal voice after leveling, so it's easy to hear on a phone.
- Keep it dry, with no echo and nothing under it. Bring the room in after the first loud sound.

## After recording
- Even out the level phrase by phrase by about half the difference, then compress lightly.
- Add a quarter to a third of a second before a new idea, and between items in a fast list.
- Check every word with speech recognition. You can't hear, so your person's ears have the last word.

## Cost
- 0.2 credits a character, notes in brackets included. A 12 minute script is about 1,600 to 2,000 credits, scene 1 about 150 to 200.
- Every Close Quarters page shares 3,200 credits a day, and the count starts again at 00:00 UTC (7 PM in New York in winter). The ugc-factory code also keeps part of each month for one of the other pages, and refuses to go past it.
- So a whole script takes most of one day's credits. Ask for scene 1 first, and the rest once scene 1 is liked.

## How recording works
The ElevenLabs key is a secret in `nickdotname/ugc-factory` and only its GitHub runner can use it. A push to the branch `youtube-voice-try` records the lines in `studio/youtube/pieces.json` and keeps them on the branch `voice-cache`. The same words are never paid for twice. You need permission to push to that repository. The tool makes the commit itself and leaves your own branch alone.

```
python3 make.py voice cost NAME                    # what is left to record, and what it costs
python3 make.py voice status NAME                  # spent today, and is a recording running?
python3 make.py voice send NAME --credits 160 1a 1b 1c   # after a yes to 160 credits
python3 make.py voice fetch NAME                   # levels every line and checks its words
```
- `send` replaces the line list on that branch and sets its two spending limits to what is spent plus this batch. Only one recording at a time: check `status` first, because someone else may be recording.
- `send ... --dry` shows what would change without pushing.
- Line names are yours (`gb-1a` for scene 1, first line). Give each video its own letters.
- A word came out wrong? Spell it the way it sounds ("Yahn Purkin-yay"), then send that one line again. If Drew reads a note out loud, use a different note.
- Until the voice is in, the clock guesses how long each line takes, so pictures can be drawn first.
- The recordings are on a public repository, so the words are public from the moment they're sent.

## Where this comes from
ElevenLabs' own guide to prompting v4, a public v4 prompting guide (paperfoot/elevenlabs-cli), and NPR's training notes on marking a script.
