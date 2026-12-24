"""Who speaks on which page: the one casting table for ElevenLabs (studio/eleven.py reads it, studio/voice.py uses it).

One narrator a page, for good: a page is recognised by its voice. A second voice only where a script has a second person.
Every voice is a Voice Library voice with a two-year notice period (or an ElevenLabs "Infinity" voice, which stays): the old
Default voices (Adam, Brian, Liam, Jessica...) end on 2026-12-31 and Adam is the one people name as the sound of AI slop.
No imitations of real people or characters. Reasons and numbers: docs/brain/playbooks/voices.md.

`live` is Dylan's switch: False = the page keeps its free voice (Kokoro, Chatterbox). CQ_ELEVEN_PAGES=blox,trip tries a page
without touching the table.

tempo: v4 has no speed setting and reads at 2.4-3.0 words a second; the reading Dylan called perfect runs at 3.9. So a
read is sped up here (pitch kept) and its silences are capped at `cap` seconds. stability: lower = livelier."""

MODEL = 'eleven_v4_turbo'                          # half the price of eleven_v4
CREDITS = {'eleven_v4': .55, 'eleven_v3': 1.0, 'eleven_multilingual_v2': 1.0, 'eleven_v4_turbo': .28, 'eleven_flash_v2_5': .5}      # an estimate, on the high side; the ledger books what was charged (measured 2026-12-22: .40 and .20)

# ---- the allowance (credits; the plan gives 40,000 a month, reset about the 22nd) ---------------------------------
MONTH = 39000        # never past this on the account's own counter, whatever the plan's limit is
NIGHT = 3200         # never past this in one UTC day, all pages together
SHOW_DAY = 620       # kept back for every day left until the reset: the show comes first, the other pages spend what is over
# What it costs (credits charged, 2026-12-22): an episode of the show ~510 in eleven_v4; a blox story ~135, a trip ~55, a mind
# ~170 in turbo, and those three come from finite script banks that are paid for once: a repeat is free.


def V(name, id, why, tempo=1.0, cap=0.0, stability=0.5, similarity=0.8):
    return dict(name=name, id=id, why=why, tempo=tempo, cap=cap, stability=stability, similarity=similarity)


CHRIS = V('Chris - Dry Sarcastic Sardonic Straight', 'cG5aywCwo02La1qAJKNJ', 'dry and straight: the story carries the joke; rarely used', 1.2, .3)
ED = V('Ed - Sarcastic Funny Narrator', '3IwIPyXc0WRkgKBE8KXP', 'tells ordinary things as if they mattered', 1.15, .3)
DREW = V('Drew - Casual, Curious & Fun', 'q0IMILNRPxOgtBTS4taI', 'a young man telling a friend', 1.12, .26)
LAWRENCE = V('Lawrence - Bright and Informative', 'ktkP7Nsj67dw2zcplQYt', 'young, quick, an Infinity voice (never removed)', 1.08, .26)
WARREN = V('Warren - Effortless and Cool', '7QN34D2r3hCNwbOYIeK0', 'lower and lazier than Red; an Infinity voice', 1.05, .3)
MATTHEW = V('Matthew George - Soul soothing & Dreamy', '3ASTpjemjUpG9vLSPWvZ', 'close, low, calm: a thought, not an announcer', 1.12, .45)
HOLLIS = V('Hollis - Calm British Sleep Storyteller', 'M3N6yvFtYp3v8ssdeGjP', 'soft and close', 1.12, .45)
SAWYER = V('Sawyer - Midnight Storyteller', '8dEUmyPMdDdK91vboYih', 'gravel baritone; an Infinity voice', 1.12, .45)

SORREL = V('Sorrel - Warm, Natural, Conversational', 'U8IgIt6wJwcg8P18O4tl', 'the aunt and the mother: a warm woman in her forties', 1.1, .3)
JESSE = V('Jesse - Warm, Grounded Storyteller', 'h2xIjZ55vV0VPubOhQSe', 'the teacher and the father: an easy, ordinary man', 1.1, .3)

# `trial` (2026-12-22, Dylan: "Let's trial reel the runner ups at first"): while a page is not live, about half its videos are read by
# these runner-up voices and go out as trial reels (knob `reader`, nightly.yaml `trial: {reader: [eleven]}`); the rest keep the free
# voice, so the two are compared on the same page. The show has none: it is always a regular reel.
PAGES = {
    'show': dict(account='the.loose.change', live=False, night=2000, model='eleven_v4', mood='brisk', roles=dict(narrator=ED)),
    'blox': dict(account='what.if.town', live=False, night=700, model='eleven_v4_turbo', mood='brisk', roles=dict(n=DREW, red=DREW, blue=WARREN),
                 trial=dict(n=LAWRENCE, red=LAWRENCE, blue=WARREN)),
    # the same page and the same people as `blox`; `crowd` is one shout, layered into many by the renderer
    'townlaw': dict(account='what.if.town', live=False, night=700, model='eleven_v4_turbo', mood='brisk', roles=dict(n=DREW, red=DREW, blue=WARREN, crowd=WARREN)),
    'trip': dict(account='psychedelic.station', live=False, night=500, model='eleven_v4_turbo', mood='plain',
                 roles=dict(INNER=MATTHEW, OUTER=MATTHEW, AUNT=SORREL, MOM=SORREL, TEACHER=JESSE, DAD=JESSE),
                 trial=dict(INNER=HOLLIS, OUTER=HOLLIS, AUNT=SORREL, MOM=SORREL, TEACHER=JESSE, DAD=JESSE)),
    # the fake-out films (studio/turn/scripts.py), one narrator over psychedelic.station and math.explainer; about 450 characters a film, each bought once
    'turn': dict(account='psychedelic.station', live=False, night=300, model='eleven_v4_turbo', mood='plain', roles=dict(narrator=MATTHEW)),
    # "What if <a moment of history> ran on our song?" (studio/history_stories.py): about 480 characters a film, each bought once.
    # An excited voice, and not the one of the page's stories (Drew)
    'history': dict(account='what.if.town', live=False, night=500, model='eleven_v4_turbo', mood='brisk', roles=dict(n=LAWRENCE)),
    # "pick one, each has a catch" (studio/houses_stories.py): about 330 characters a film. A suggestion, nothing bought yet: dry, because the picture makes the joke.
    # Asked for only with CQ_HOUSES_READER=eleven
    'houses': dict(account='what.if.town', live=False, night=500, model='eleven_v4_turbo', mood='plain', roles=dict(n=CHRIS)),
    # the stories that each have their own world (studio/tale/scripts.py VOICES has the casts): read once by studio/tale/read.py, kept in the repo, nothing is bought at night
    'tale': dict(account='psychedelic.station', live=False, night=1200, model='eleven_v4', mood='plain',
                 roles=dict(narrator=MATTHEW, guide=HOLLIS, woman=SORREL, ranger=SAWYER, crew=CHRIS, host=ED, dennis=WARREN)),
    # the arcade show (studio/quest): the woman on the game's help line, bored since 1998; read once an episode by studio/quest/read.py, never at night
    'quest': dict(account='retro.vibes.arcade', live=False, night=700, model='eleven_v4', mood='bored', roles=dict(narrator=SORREL)),
    # the same page's narrator, so the same voice; switch it on together with `trip`
    'mind': dict(account='psychedelic.station', live=False, night=400, model='eleven_v4_turbo', mood='plain', roles=dict(narrator=MATTHEW), trial=dict(narrator=HOLLIS)),
}
# Not here, on purpose: spirit (three voices in one conversation, the being's voice changes with the being: Kokoro has twelve
# free ones), the dog / men in suits / mayor of blox (one line each, Kokoro), eye.trick.lab's hue (silent, its knob is off).
