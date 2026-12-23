#!/usr/bin/env python3
"""what.if.town, rebuilt (style `blox`, 2026-12-19): an "in this town" story told in a Roblox-like world. A rule with a
cost, somebody who wants something, a detail planted early, a twist near the end; narrated fast in the first person
with one big word of caption at a time, the two characters' own lines in their own voices, a cut every second or two. Since 2026-12-21 (after a scout measured shots of ~1.7 s in the pages that work): the world has nine
sets, things (blox_stories.P: a piano, a bus, a volcano, a dog) and cameras of its own (C), a phrase of caption at a time with
the mouth of whoever speaks moving, sound effects (studio/sfx.py) and the mix at -11 LUFS.

    python studio/blox_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1": where the music bed starts)
    python studio/blox_video.py SONG_DIR SEED X --frames 1,5,9        (snapshots; no voice needed)
    CQ_KNOBS='{"story":"words"}' forces the story.

Why: Dylan, 2026-12-19, on the low-poly what.if.town with new captions: "based on our old style and not nearly high
quality enough". The bar is the 'in this town' reels Muse measured (Story Formats: Plot and Voices 2026-12-19;
studsidestories 186x its followers): lit sets, close-ups, cutaway rooms, writing in the world, karaoke captions, the
cost of the rule landing on one relationship, the twist planted in the first seconds. The picture is three.js through
HyperFrames (studio/animkit/skills/blox/story.html); the voices are Kokoro (studio/voice.py), so a full video is made
in CI; without Kokoro the timing is estimated and the video is silent of speech (a preview).

A story is a list of beats: (who, text, shots, extra). who: 'n' the narrator (Red, first person), 'red' / 'blue' a
spoken line. *word* marks a keyword (yellow). shots: one or two shot dicts for story.html (set, cam, night, who, acts,
moods, card, fx, extras...). extra: {'n': counter value from this beat}."""
import json, os, random, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K
import blox_stories as B
import blox_physics as B3

VOICES = {'n': 'am_puck', 'red': 'am_puck', 'blue': 'am_eric',      # Red tells the story; Blue is the drier, lower voice
          'green': 'am_liam', 'dog': 'bm_lewis', 'suit': 'am_onyx', 'mayor': 'bm_george', 'kim': 'af_sarah', 'mail': 'am_liam'}   # 2026-12-21: the third brother, the dog (a very serious one), the men in suits
# 2026-12-22 (Dylan on Kokoro: "a little too robotic"; on Chatterbox: "this one is perfect"): studio/narrator.py's storytellers read
# the story, a paragraph a breath, from the bank in studio/voices; the Kokoro voices above are the fallback for a whole story.
CAST = {'n': 'narrator', 'red': 'narrator', 'blue': 'blue', 'green': 'kid', 'dog': 'elder', 'suit': 'suit', 'mayor': 'elder', 'kim': 'woman', 'mail': 'kid'}
SPEED = {'kim': 1.0, 'mail': 1.0, 'n': 1.18, 'red': 1.08, 'blue': 1.0, 'green': 1.05, 'dog': .95, 'suit': 1.0, 'mayor': 1.0}
GAP = 0.12
TAIL = 2.0                                         # the last picture, with the song named (2.6 until 2026-12-21: too long a wait on a still frame)


S, P, C = B.S, B.P, B.C                             # a shot, a prop, a camera of its own (blox_stories.py)


STORIES = {
    # 2026-12-19, Muse's harsh pass on the first seven (what.if.town Scripts Critique): the twist must be planted in the
    # first seconds and land as a re-read, the rule must hurt somebody else first, exact rules get exact numbers, Blue
    # speaks at most twice (the crisis and the end). `names` was cut (5/10: its twist hung on a shirt nobody was shown).
    # words, rewritten 2026-12-22: it ended on a moral ("I'm spending every one of them on him") and half of it was two people standing in the
    # street. Plant: "every night I asked for one more. He always said yes." The last two lines are that, the other way round
    'words': dict(counter="BLUE'S WORDS LEFT", beats=[
        ('n', "In this town, you're born with *ten thousand* words. Then you're silent. Forever.",
         [S('town', C((0, 2.9, 11.6), (0, 2.5, 2)), pos={'red': [-1.35, 2.6, 20], 'blue': [1.35, 2.6, -20]}, acts={'red': 'talk', 'blue': 'still'}, moods={'red': 'grin', 'blue': 'blank'}, props=[P('sign', (0, .85, 4.2), text='BLUE: 40|RED: 9,412', w=2.6, h=1.2)]), S('town', C((.8, 2.6, 7.8), (0, 2.5, 4)), who=['blue'], pos={'blue': [0, 4, 6]}, acts={'blue': 'still'}, moods={'blue': 'blank'})], {'n': 40}),
        ('n', "Our neighbor ran out at *nineteen*. He has waved at his kids ever since.",
         [S('town', C((-1.4, 2.4, 11), (.1, 1.9, 2.6)), who=['mail', 'green'], pos={'mail': [-1.1, 2.6, 60], 'green': [1.2, 3.2, -60]}, sz={'green': .55}, acts={'mail': 'wave', 'green': 'wave'}, moods={'mail': 'sad', 'green': 'smile'})], {}),
        ('n', "My brother Blue spent his on *bedtime stories*. For me.", [S('bedroom', 'top', night=True, acts={'red': 'sleep', 'blue': 'talk'}, moods={'red': 'smile'})], {}),
        ('n', "Every night, I asked for one more. He always said *yes*.", [S('bedroom', C((4.6, 3.4, 5.4), (-1.4, 2.1, -1.2)), night=True, pos={'blue': [.5, -.6, -95]}, acts={'red': 'sleep', 'blue': 'talk'}, moods={'red': 'grin', 'blue': 'grin'})], {}),
        ('n', "By high school, he had *forty* left.", [S('classroom', 'board', who=[], extras=6, card='BLUE|40 LEFT')], {}),
        ('n', "So I stopped *asking* him things.", [S('kitchen', C((-1.0, 3.3, 8.0), (.1, 2.2, -.6)), pos={'red': [-1.15, -1.0, -60], 'blue': [1.15, -1.0, -80]}, acts={'red': 'still', 'blue': 'still'}, moods={'red': 'sad', 'blue': 'worried'}, props=[P('bowl', (-1.0, 1.56, 1.0), s=.8), P('bowl', (1.0, 1.56, 1.0), s=.8)])], {}),
        ('n', "Yesterday, I fell off the *roof*.", [S('town', C((1.4, 2.2, 13), (-.4, 3.0, 1)), pos={'red': [-1.2, 2.6, 20, 7], 'blue': [1.5, 2.6, -50]}, go={'red': [-1.2, 2.6, 0]}, drop=1, acts={'red': 'fall', 'blue': 'look'}, moods={'red': 'shock', 'blue': 'shock'}, fx='hit', hitat=.6)], {'sfx': [('whoosh', .3), ('thud', 1.2)]}),
        ('blue', "Are you *okay*?", [S('town', 'close', who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'worried'})], {'n': 37}),
        ('n', "Three words. Gone. On *me*.", [S('town', C((-1.2, 1.6, 9), (0, 1.8, 2.6)), pos={'red': [-.9, 2.8, 30], 'blue': [1.0, 2.6, -40]}, acts={'red': 'sit', 'blue': 'look'}, moods={'red': 'shock', 'blue': 'smile'})], {}),
        ('red', "Stop. *Save* them.", [S('town', 'close2', who=['red'], acts={'red': 'talk'}, moods={'red': 'worried'})], {}),
        ('n', "Last night, he couldn't *sleep*. So I told him a story.", [S('bedroom', C((5, 5, 6), (-1.6, 1.6, -1.4)), night=True, pos={'red': [.5, -.6, -95], 'blue': [-2.3, -1.9, 0]}, acts={'blue': 'sleep', 'red': 'talk'}, moods={'red': 'smile', 'blue': 'worried'})], {}),
        ('n', "I used four *thousand* words. There was a dragon.", [S('bedroom', C((1.6, 2.7, 4.6), (.5, 2.5, -.6)), night=True, who=['red'], pos={'red': [.5, -.6, 20]}, acts={'red': 'cheer'}, moods={'red': 'grin'})], {}),
        ('blue', "One *more*?", [S('bedroom', C((.4, 5.4, 1.8), (-2.3, 1.5, -2.0)), night=True, who=['blue'], acts={'blue': 'sleep'}, moods={'blue': 'smile'})], {'n': 35}),
        ('red', "*Yes*.", [S('bedroom', C((1.3, 2.6, 3.6), (.5, 2.5, -.6)), night=True, who=['red'], pos={'red': [.5, -.6, 15]}, moods={'red': 'smile'})], {'sfx': [('chime', .4)]}),
    ]),
    # bro (6.5: the page's best hook family. The tally is on the board, the house is planted in the second line, and
    # the fatal "bro" is a thank-you)
    'bro': dict(counter='THINGS FALLEN', beats=[
        ('n', "In this town, something *falls from the sky* every time you say bro.",
         [S('town', C((1, 3.2, 14), (0, 3.0, 2)), pos={'red': [-1.8, 4, 20], 'blue': [1.9, 4.2, -20]}, acts={'red': 'talk', 'blue': 'look'}, moods={'blue': 'shock'}, extras=4, crowdat=[0, -6], line=2, fx='hit', hitat=.45, props=[P('piano', (0, 20, 1), to=(0, 0, 1), rz=6, ease='drop', land=.45)]), S('town', 'board', who=[], card='B WORD:|4,379 TIMES')], {'n': 4379, 'sfx': [('crash', .9)]}),
        ('n', "My brother Blue is building me a *house*. If I can shut up for one week.", [S('town', 'two', acts={'blue': 'talk', 'red': 'look'}, moods={'blue': 'worried', 'red': 'grin'})], {}),
        ('red', "*Bro*. Watch this.", [S('town', C((1, 3.2, 14), (0, 2.6, 2)), pos={'red': [-1.8, 4, 20], 'blue': [1.9, 4.4, -20]}, moods={'blue': 'shock'}, fx='hit', hitat=.5, props=[P('fridge', (0, 22, 1), to=(0, 0, 1), ease='drop', land=.5)])], {'n': 4380, 'sfx': [('crash', .7)]}),
        ('n', "A fridge. A piano. Mrs. Kim's *car*.", [S('town', C((-2, 3.4, 15), (0, 3, 0)), who=[], extras=6, crowdact='run', crowdmood='shock', fx='hit', hitat=.45, props=[P('fridge', (-3, 0, 0), rz=14), P('piano', (.8, 24, 1), to=(.8, 0, 1), rz=8, ease='drop', land=.45)]), S('town', C((3, 3.6, 15), (0, 2.6, 0)), who=['kim'], pos={'kim': [-2, 4, 20]}, moods={'kim': 'shock'}, fx='hit', hitat=.45, props=[P('piano', (3, 0, -2), rz=20), P('car', (.6, 24, 0), to=(.6, .3, 0), rz=-16, ry=20, ease='drop', land=.45)])], {'n': 4383, 'sfx': [('crash', .7), ('crash', 2.2)]}),
        ('n', "So. Seven days. Not one word.", [S('classroom', 'board', who=[], card='7 DAYS|NO B WORD')], {}),
        ('n', "I made it six.", [S('bedroom', 'bed', night=True, who=['red'], acts={'red': 'sleep'}, moods={'red': 'worried'})], {}),
        ('n', "On the seventh, he showed me.", [S('town', C((-2, 3.4, 19), (0, 3.6, -4)), pos={'red': [-1.6, 6, 160], 'blue': [1.6, 5, -20]}, acts={'red': 'cheer', 'blue': 'wave'}, moods={'blue': 'grin'}, props=[P('house', (0, 0, -8), k=2, text='FOR RED')])], {'sfx': [('chime', .8)]}),
        ('n', "I opened my mouth to say *thank you*.", [S('town', 'close', who=['red'], moods={'red': 'grin'})], {}),
        ('red', "*Bro*...", [S('town', 'close2', who=['red'], acts={'red': 'talk'}, moods={'red': 'shock'})], {'n': 4384}),
        ('n', "A house fell on the house.", [S('town', C((2, 4, 24), (0, 5, -8)), who=[], fx='hit', hitat=.6, props=[P('house', (0, 0, -8), k=2), P('house', (0, 40, -8), to=(0, 6.8, -8), rz=7, k=3, ease='drop', land=.6)]), S('town', C((0, 3.4, 17), (0, 4.4, -4)), pos={'red': [-1.1, 6, 175], 'blue': [1.1, 6, 185]}, acts={'red': 'still', 'blue': 'still'}, props=[P('house', (0, 0, -8), k=2, rx=0), P('house', (0, 6.8, -8), rz=7, k=3)])], {'sfx': [('boom', .75), ('crash', .8)]}),
        ('blue', "...bro.", [S('town', 'close', who=['blue'], focusOn='blue', moods={'blue': 'blank'}, fx='fall')], {'n': 4385}),
    ]),
    # chalk (Muse's premise 5): the plant is that he is up first every morning; the twist is what he has been writing
    'chalk': dict(counter=None, beats=[
        ('n', "In this town, whatever is written on the chalkboard is *true*. For one day.",
         [S('town', C((0, 3.0, 13), (0, 3.0, 1)), extras=6, crowdat=[0, -3], line=1.6, crowdact='cheer', crowdmood='grin', acts={'red': 'cheer', 'blue': 'cheer'}, moods={'red': 'grin', 'blue': 'grin'}, props=[P('pizza', (x, y, z), to=(x, y - 9, z), ease='lin', s=.9, rx=50, rz=20 * x) for x, y, z in ((-2.4, 9, 1), (.2, 11, 2.4), (2.5, 8, .4), (-.9, 14, -1), (1.5, 13, 1.5))]), S('town', 'board', who=[], card='TODAY:|FREE PIZZA')], {}),
        ('n', "Monday somebody wrote no gravity. We lost the *mailman*.", [S('town', 'board', who=[], card='NO GRAVITY'), S('town', C((0, 1.4, 15), (0, 6, -2)), who=['mail', 'kim'], pos={'mail': [0, 0, 10, 3], 'kim': [-2.4, -2, 20, 1]}, go={'mail': [.6, 0, 12], 'kim': [-2.2, -2, 5]}, acts={'mail': 'fall', 'kim': 'float'}, moods={'mail': 'shock', 'kim': 'shock'}, props=[P('car', (3, 2, -5), to=(3.2, 6, -5), rz=20, spin=.2), P('dog', (-1, 1, 3), to=(-1.2, 4.4, 3), rz=30)])], {'sfx': [('whoosh', 1.4)]}),
        ('n', "My brother Blue is up before everyone. Every single morning.", [S('bedroom', 'bed', night=True, who=['red'], acts={'red': 'sleep'}, moods={'red': 'smile'})], {}),
        ('n', "I thought he just liked the *quiet*.", [S('hill', C((-2.6, 2.4, 9), (0, 2.2, 0)), who=['blue'], pos={'blue': [-.2, 2, 150]}, acts={'blue': 'still'}, moods={'blue': 'smile'})], {}),
        ('n', "Today I woke up early. And I followed him.", [S('town', 'wide', night=True, who=['red'], acts={'red': 'walk'}, moods={'red': 'worried'})], {}),
        ('n', "He was at the board. Writing what he writes *every day*.", [S('classroom', 'two', acts={'blue': 'point', 'red': 'look'}, moods={'blue': 'blank', 'red': 'shock'})], {}),
        ('n', "Red is my *brother*.", [S('classroom', 'board', who=[], card='RED IS MY|BROTHER')], {}),
        ('red', "How long?", [S('town', 'close2', who=['red'], acts={'red': 'talk'}, moods={'red': 'shock'})], {}),
        ('blue', "Since you showed up at our *door*. You were four.", [S('town', 'close', who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'smile'}), S('town', C((1.6, 3.0, 13), (0, 2.2, -3)), night=True, pos={'red': [-.5, 0, 180], 'blue': [.7, -2.6, 0]}, sz={'red': .5, 'blue': .75}, acts={'red': 'still', 'blue': 'wave'}, moods={'blue': 'shock'}, props=[P('house', (0, 0, -7), k=2, text='HOME')])], {}),
        ('n', "Nine years of mornings. He never missed *one*.", [S('classroom', C((-2.4, 3, 9.4), (0, 2.6, 0)), night=True, who=['blue'], pos={'blue': [-.4, 3.4, 160]}, sz={'blue': [.7, .8]}, acts={'blue': 'point'}, card='RED IS MY|BROTHER')], {'sfx': [('tick', .4), ('tick', 1.0), ('tick', 1.6)]}),
        ('n', "Tomorrow I'm getting up *first*. I know what I'm writing.",
         [S('bedroom', 'bed', night=True, acts={'blue': 'sleep', 'red': 'look'}, moods={'blue': 'smile'}), S('town', 'board', who=[], card='BLUE IS MY|BROTHER')], {}),
    ]),
    # dream (Muse's premise 6): the plant is "asleep by eight"; the twist is whose nightmares he has been having
    'dream': dict(counter=None, beats=[
        ('n', "In this town, whoever falls asleep *first* gets the other one's dreams.",
         [S('bedroom', 'bed', night=True, acts={'blue': 'sleep', 'red': 'look'}), S('town', 'board', night=True, who=[], card='FIRST ASLEEP|GETS THE|DREAMS')], {}),
        ('n', "I have *nightmares*. Teeth. Falling. The one with the stairs.", [S('basement', C((0, 2.6, 13), (0, 3.2, 0)), night=True, who=['red'], pos={'red': [0, 4, 180]}, acts={'red': 'still'}, props=[P('teeth', (0, 0, 0))]), S('town', C((0, 8, 14), (0, 7, 0)), night=True, who=['red'], pos={'red': [0, 1, 0, 11]}, go={'red': [0, 1, 3]}, acts={'red': 'fall'}, moods={'red': 'shock'}), S('hill', C((0, 3, 12), (0, 6.5, -14)), night=True, who=['red'], pos={'red': [0, 3, 180]}, acts={'red': 'still'}, props=[P('stairs', (0, .4, 1))])], {'sfx': [('boom', .4), ('whoosh', 1.4), ('boom', 2.6)]}),
        ('n', "But I haven't had one in years.", [S('bedroom', C((4.6, 3.4, 5.4), (-1.4, 2.1, -1.2)), who=['red'], acts={'red': 'sleep'}, moods={'red': 'grin'})], {}),
        ('n', "Blue is asleep by eight. Every night. I thought he was just *boring*.", [S('bedroom', 'top', night=True, acts={'blue': 'sleep', 'red': 'look'}, moods={'red': 'blank'})], {}),
        ('n', "He wakes up tired. I never asked why.", [S('kitchen', C((0, 3.7, 7.6), (0, 1.8, 0)), pos={'red': [-1.3, -1.0, 40], 'blue': [1.3, -1.0, -10]}, acts={'blue': 'down'}, moods={'blue': 'closed', 'red': 'grin'}, props=[P('bowl', (-1.1, 1.56, 1.0), s=.8), P('bowl', (1.1, 1.56, 1.0), s=.8)])], {}),
        ('n', "Last night I fell asleep first. By accident.", [S('bedroom', 'bed', night=True, who=['red'], acts={'red': 'sleep'}, moods={'red': 'blank'})], {}),
        ('n', "I got *his* dream. A beach. A dog. Me, laughing.", [S('beach', C((-3, 3, 14), (0, 2, 0)), who=['blue'], pos={'blue': [-1, 1, 20]}, go={'blue': [1.4, 3]}, acts={'blue': 'run'}, moods={'blue': 'grin'}, props=[P('dog', (-2.4, 0, 2), to=(2.8, 0, 4), ry=-30)]), S('beach', 'close', who=['red'], acts={'red': 'cheer'}, moods={'red': 'grin'})], {'sfx': [('rain', 0, .4), ('bark', 1.0)]}),
        ('n', "Then I did the math. Asleep by eight. Since I was *six*.", [S('town', 'close', who=['red'], moods={'red': 'shock'})], {}),
        ('red', "You've been taking my *nightmares*.", [S('bedroom', C((-2.0, 2.9, 7.2), (.5, 2.3, 1.2)), night=True, pos={'red': [-.4, 1.8, 50], 'blue': [1.6, 1.2, -40]}, acts={'red': 'talk', 'blue': 'still'}, moods={'red': 'sad', 'blue': 'blank'})], {}),
        ('blue', "Somebody has to do the *stairs* one.", [S('bedroom', C((1.1, 2.5, 6.0), (1.7, 2.45, 1.9), push=.6), night=True, who=['blue'], pos={'blue': [1.7, 1.9, 0]}, moods={'blue': 'smile'})], {}),
    ]),
}


for _k in B.CUT: STORIES.pop(_k, None)
STORIES.update(B.STORIES); STORIES.update(B3.STORIES)                          # 2026-12-21: ten new ones and soup rewritten (studio/blox_stories.py); 2026-12-22: twelve where one law of physics is different (studio/blox_physics.py)


def clean(text): return text.replace('*', '')


def keywords(text): return {re.sub(r"[^a-z0-9']", '', w.lower()) for m in re.findall(r'\*([^*]+)\*', text) for w in m.split()}


def estimate(text, who):
    """Word timings without a voice: ~0.3 s a word at the narrator's pace."""
    ws = clean(text).split(); per = 0.3 / SPEED[who] * 1.1
    return len(ws) * per + 0.25, [(w, i * per, (i + 1) * per) for i, w in enumerate(ws)]


PHRASE = 15                                        # characters on screen at once: a phrase of up to three words, popping in as they are said


def phrases(words):
    """Gives every word its phrase number `g`: up to three words and PHRASE characters, never across a sentence end or a speaker."""
    g, n, c = 0, 0, 0
    for i, w in enumerate(words):
        prev = words[i - 1] if i else None
        if prev and (n >= 3 or c + 1 + len(w['w']) > PHRASE or prev.pop('stop', 0) or prev['c'] != w['c'] or w['t0'] - prev['t1'] > .35): g += 1; n = c = 0
        n += 1; c += len(w['w']) + 1; w['g'] = g
    for w in words: w.pop('stop', None)
    return words


def lines_of(story): return [(CAST[b[0]], clean(b[1])) for b in STORIES[story]['beats']]


def timed(story, tmp, speak, tell):
    """When every beat is said: [(start, seconds, [(word, start, end)])], the voice clips, and when the talking ends. tell: voice.perform
    (whole paragraphs, the pauses are the storyteller's own); speak: Kokoro, a beat at a time; neither: an estimate."""
    beats = STORIES[story]['beats']; t = .25; out, voices = [], []
    if tell:
        takes = tell('blox-' + story, lines_of(story), tmp)
        for take in takes:
            if take is takes[-1]: t += .3                                                      # and one before the last line
            if beats[take['lines'][0][0]][1].startswith('...'): t += .25                       # a held breath
            voices.append((take['wav'], t, take['dur']))
            for k, a, b, ws in take['lines']: out.append((t + a, b - a, [(w, s - a, e - a) for w, s, e in ws]))
            t += take['dur'] + GAP
        return out, voices, t
    for k, (who, text, _shs, _x) in enumerate(beats):
        if speak:
            wav, d, ws = speak(clean(text), voice=VOICES[who], speed=SPEED[who], out_wav=os.path.join(tmp, 'b%02d.wav' % k)); voices.append((wav, t, d))
        else: d, ws = estimate(text, who)
        if text.endswith('...') or text.startswith('...'): d += 0.25
        out.append((t, d, ws)); t += d + GAP
    return out, voices, t


def build(story, tmp, speak, tell=None):
    """-> (spec for story.html, [(wav, offset, dur)], [(sound, at)])"""
    st = STORIES[story]; shots, words, counter, sounds = [], [], [], []
    when, voices, over = timed(story, tmp, speak, tell)
    for k, (who, text, shs, extra) in enumerate(st['beats']):
        t, d, ws = when[k]; end = when[k + 1][0] if k + 1 < len(when) else over
        keys = keywords(text); src = clean(text).split()
        for i, w in enumerate(ws):
            word, a = w[0], w[1]; b = ws[i + 1][1] if i + 1 < len(ws) else max(w[2], min(d, end - t) - 0.05)
            bare = re.sub(r"[^a-z0-9']", '', word.lower())
            words.append(dict(t0=round(t + a, 3), t1=round(t + b, 3), w=word.upper().strip('.,'), k=1 if bare in keys else 0, c=who if who != 'n' else '',
                              stop=1 if (src[i] if len(src) == len(ws) else word)[-1:] in '.,?!:' else 0))
        if 'n' in extra: counter.append([round(t + (0.0 if k == 0 else d * 0.5), 2), extra['n']])
        k_ = min(1.5, max(.6, (end - t) / (estimate(text, who)[0] + GAP))) if tell else 1.0           # a sound is written for the estimated read: it keeps its place in the picture
        sounds += [(x[0], round(t + x[1] * k_, 3)) + tuple(x[2:]) for x in extra.get('sfx') or []]
        n = min(len(shs), max(1, int(d / 0.85)))
        for j in range(n):
            a, b = t + (end - t) * j / n, t + (end - t) * (j + 1) / n
            shots.append(dict(shs[j if n == len(shs) else j - n], t0=round(a, 3), t1=round(b, 3)))
    t = over; shots[0]['t0'] = 0.0; shots[-1]['t1'] = round(t + TAIL, 3)                     # the last picture holds under the credit
    return dict(shots=shots, words=phrases(words), counter=dict(label=st['counter'], values=counter, pre=st.get('pre', '')) if counter else None, dur=round(t + TAIL, 2)), voices, sounds


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 40.0
    r = random.Random(seed * 7919 + 77)
    story = K.pick('story', sorted(STORIES), r)
    song = json.load(open(os.path.join(song_dir, 'song.json')))
    tmp = tempfile.mkdtemp(prefix='blox-')
    speak = tell = None
    if '--frames' not in sys.argv and K.pick('voice', ['on'], r) == 'on':
        # who reads: ElevenLabs for the whole story (voice.book: its casting table and limits decide), else the storyteller's bank, else Kokoro
        try:
            import voice
            paid = voice.book('blox', [(who, clean(text), VOICES[who], SPEED[who]) for who, text, _s, _x in STORIES[story]['beats']])
            if not paid:
                try:
                    if os.environ.get('CQ_NARRATOR_OFF'): raise voice.VoiceUnavailable('off')
                    takes = voice.perform('blox-' + story, lines_of(story), tmp); tell = lambda *_a: takes
                except voice.VoiceUnavailable as exc: print('blox: the storyteller is not here (%s): Kokoro reads it' % exc, file=sys.stderr)
            if not tell:
                if not paid or any(x[0] not in ('n', 'red', 'blue') for x in STORIES[story]['beats']): voice.warm(VOICES['n'])
                speak = voice.speak
        except Exception as exc:
            if os.environ.get('CQ_NEED_VOICE'): sys.exit('blox: no voice (%s)' % exc)
            print('blox: no voice (%s): a silent preview' % exc, file=sys.stderr); K.CHOSEN['voice'] = 'off'
    sp, voices, sounds = build(story, tmp, speak, tell)
    sp['light'] = K.pick('light', ['day', 'gold'], random.Random(seed * 131 + 9)); sp['seed'] = seed; sp['scale'] = float(os.environ.get('CQ_BLOX_SCALE') or 0.75); sp['credit'] = '\u266a %s \u2014 %s' % (song.get('title', ''), song.get('artist', 'Close Quarters'))
    vid = os.path.join(tmp, 'v.mp4'); sp['out'] = vid; sj = os.path.join(tmp, 'v.json'); json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    builder = os.path.join(HERE, 'animkit', 'skills', 'blox', 'build_story.py')
    if '--frames' in sys.argv:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        if ts == 'auto': ts = ','.join('%.2f' % (x['t0'] + (x['t1'] - x['t0']) * .62) for x in sp['shots'])   # one still a shot
        rr = subprocess.run([sys.executable, builder, sj, '--snap', ts], env=env, capture_output=True, text=True)
        print(rr.stdout[-900:], rr.stderr[-1200:]); print('snaps in', sj[:-5] + '.snaps', 'dur', sp['dur']); return tmp
    rr = subprocess.run([sys.executable, builder, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('blox scene failed:\n' + rr.stdout[-2000:] + rr.stderr[-2000:])
    song_wav = os.path.join(tmp, 'song.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % t0, '-t', '%.3f' % sp['dur'], '-i', os.path.join(song_dir, 'master.ogg'),
                    '-af', 'afade=t=in:d=0.05,afade=t=out:st=%.2f:d=0.8' % (sp['dur'] - 0.8), song_wav], check=True)
    audio = song_wav
    if voices:
        import voice
        audio = voice.mix(song_wav, voices, os.path.join(tmp, 'mix.m4a'), duck_db=-13.0, stems=voice.stems_of(song_dir), t0=t0)
    import sfx
    audio = sfx.lay(audio, sfx.track(sounds, sp['dur'], os.path.join(tmp, 'sfx.wav')), os.path.join(tmp, 'laid.wav'), db=-11)
    audio = sfx.master(audio, os.path.join(tmp, 'master.m4a'))                      # -11 LUFS: the stories went out at -17, the quietest thing in the feed
    rr = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '20'),
                         '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if rr.returncode: sys.exit('mux failed: ' + rr.stderr[-800:])
    rec = K.record(); json.dump(dict(rec, plan=dict(t0=t0, t1=t0 + sp['dur'], story=story, words=len(sp['words']), reader=voice.engine() if voices else 'none', narrator='chatterbox' if tell else voice.engine().replace('free', 'kokoro') if speak else 'none')), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % sp['dur'])


if __name__ == '__main__':
    main()
