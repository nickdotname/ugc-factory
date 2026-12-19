#!/usr/bin/env python3
"""what.if.town, rebuilt (style `blox`, 2026-12-19): an "in this town" story told in a Roblox-like world. A rule with a
cost, somebody who wants something, a detail planted early, a twist near the end; narrated fast in the first person
with one big word of caption at a time, the two characters' own lines in their own voices, a cut on every beat.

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

VOICES = {'n': 'am_puck', 'red': 'am_puck', 'blue': 'am_eric'}      # Red tells the story; Blue is the drier, lower voice
SPEED = {'n': 1.18, 'red': 1.08, 'blue': 1.0}
GAP = 0.12


def S(set_, cam, **kw): return dict(set=set_, cam=cam, **kw)


STORIES = {
    # the cost of the rule lands on a brother; the plant is the bedtime stories; the twist is what he kept one word for
    'words': dict(counter="BLUE'S WORDS LEFT", beats=[
        ('n', "In this town you're born with *ten thousand* words. Then you're silent. Forever.",
         [S('town', 'wide', extras=6, acts={'red': 'look'}), S('town', 'board', who=[], card='10,000 WORDS|EACH')], {'n': 10000}),
        ('n', "My brother Blue spent his on *bedtime stories*. For me.",
         [S('bedroom', 'bed', night=True, acts={'red': 'sleep', 'blue': 'talk'}, moods={'red': 'smile'})], {'n': 6200}),
        ('n', "By high school he had *forty* left.", [S('classroom', 'board', who=[], extras=6, card='BLUE|40 LEFT')], {'n': 40}),
        ('n', "So I stopped asking him things.", [S('town', 'close', who=['red'], moods={'red': 'blank'})], {}),
        ('n', "Yesterday I fell off the swing.", [S('town', 'two', acts={'red': 'sit'}, moods={'red': 'shock', 'blue': 'worried'}, fx='shake')], {}),
        ('blue', "Are you *okay*, bro?", [S('town', 'close', who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'worried'})], {'n': 36}),
        ('n', "Four words. He had thirty six left, and he *still* asked.", [S('town', 'two', acts={'blue': 'look'}, moods={'red': 'sad', 'blue': 'smile'})], {}),
        ('red', "Stop. *Save* them.", [S('town', 'close2', who=['red'], acts={'red': 'talk'}, moods={'red': 'worried'})], {}),
        ('n', "He just smiled. And wrote on the board.", [S('classroom', 'two', acts={'blue': 'point'}, moods={'blue': 'grin'}), S('classroom', 'board', who=[], card='I KEPT ONE|FOR YOUR|WEDDING')], {}),
        ('n', "I have nine thousand left. So tonight, *I* read to *him*.",
         [S('bedroom', 'bed', night=True, acts={'blue': 'sleep', 'red': 'talk'}, moods={'blue': 'smile'}), S('bedroom', 'top', night=True, acts={'blue': 'sleep', 'red': 'talk'})], {}),
    ]),
    # the comic one: the plant is the house; the twist is what falls on it
    'bro': dict(counter='THINGS FALLEN', beats=[
        ('n', "In this town, something *falls from the sky* every time you say bro.",
         [S('town', 'wide', extras=6, acts={'red': 'talk', 'blue': 'look'}), S('town', 'board', who=[], card='DO NOT SAY|THE B WORD')], {'n': 4379}),
        ('n', "I have said it four thousand times.", [S('town', 'close', who=['red'], moods={'red': 'grin'})], {}),
        ('red', "*Bro*. Watch this.", [S('town', 'two', acts={'red': 'point'}, moods={'red': 'grin', 'blue': 'worried'}, fx='fall')], {'n': 4380}),
        ('n', "A fridge. A piano. Mrs. Kim's *car*.", [S('town', 'sky', fx='fall', extras=6, crowdact='run', crowdmood='shock')], {'n': 4383}),
        ('blue', "Please. Stop. *Talking*.", [S('town', 'close', who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'worried'})], {}),
        ('n', "So Blue made me a deal. One week of silence, and he'd build me a *house*.", [S('town', 'two', acts={'blue': 'talk', 'red': 'look'}), S('classroom', 'board', who=[], card='7 DAYS|NO B WORD')], {}),
        ('n', "I made it six days.", [S('bedroom', 'bed', night=True, who=['red'], acts={'red': 'sleep'}, moods={'red': 'worried'})], {}),
        ('n', "On the seventh, I saw it.", [S('town', 'wide', acts={'red': 'cheer', 'blue': 'wave'}, moods={'red': 'grin', 'blue': 'grin'}, extras=4, crowdact='cheer')], {}),
        ('red', "*Bro*...", [S('town', 'close', who=['red'], acts={'red': 'talk'}, moods={'red': 'shock'})], {'n': 4384}),
        ('n', "A house fell on the house.", [S('town', 'sky', fx='fall'), S('town', 'two', fx='shake', moods={'red': 'shock', 'blue': 'blank'})], {}),
        ('blue', "...bro.", [S('town', 'close', who=['blue'], focusOn='blue', moods={'blue': 'blank'}, fx='fall')], {'n': 4385}),
    ]),
    # the plant is the band he lied about; the twist is the one time the lie is true (and the song playing is "his new song")
    'lies': dict(counter='MY HEIGHT (INCHES)', beats=[
        ('n', "In this town, every *lie* makes you an inch shorter.",
         [S('town', 'wide', extras=6, acts={'red': 'look'}), S('town', 'board', who=[], card='ONE LIE|ONE INCH')], {'n': 70}),
        ('n', "I used to be tall. Then I told Blue I loved his *band*.",
         [S('town', 'two', acts={'blue': 'talk'}, moods={'red': 'worried', 'blue': 'grin'}, sz={'red': [1, .8]})], {'n': 58}),
        ('n', "And his haircut. And his soup.", [S('town', 'two', moods={'red': 'shock', 'blue': 'grin'}, sz={'red': [.8, .62]})], {'n': 49}),
        ('blue', "You're the only one who's *honest* with me.", [S('town', 'close', who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'smile'})], {}),
        ('n', "He's six foot one. He has never lied. It's *annoying*.", [S('town', 'two', moods={'red': 'blank', 'blue': 'grin'}, sz={'red': .62})], {}),
        ('n', "Last night he played me his new song.", [S('town', 'two', night=True, acts={'blue': 'talk', 'red': 'look'}, sz={'red': .62})], {}),
        ('blue', "Tell me the *truth*.", [S('town', 'close', night=True, who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'worried'})], {}),
        ('n', "I checked my legs. I had maybe *one* lie left.", [S('town', 'close', night=True, who=['red'], moods={'red': 'worried'}, sz={'red': .62})], {}),
        ('red', "It's the *best* thing I've ever heard.", [S('town', 'close2', night=True, who=['red'], acts={'red': 'talk'}, moods={'red': 'worried'}, sz={'red': .62})], {}),
        ('n', "I didn't shrink.", [S('town', 'two', night=True, moods={'red': 'shock', 'blue': 'grin'}, acts={'blue': 'cheer'}, sz={'red': .62})], {'n': 49}),
        ('n', "It was actually *good*. Now he plays it every single day.",
         [S('town', 'wide', extras=4, crowdact='cheer', acts={'blue': 'cheer', 'red': 'down'}, moods={'blue': 'grin', 'red': 'blank'}, sz={'red': .62}),
          S('town', 'close', who=['red'], moods={'red': 'blank'}, sz={'red': .62})], {}),
    ]),
    # the cost of being loved lands on the top bunk; the twist is that the insult is the kind thing
    'grow': dict(counter="BLUE'S HEIGHT (FEET)", beats=[
        ('n', "In this town, every *compliment* makes you grow.",
         [S('town', 'wide', extras=6, crowdact='wave', acts={'blue': 'wave'}), S('town', 'board', who=[], card='BE NICE|GET BIG')], {'n': 6}),
        ('n', "And everyone loves my brother Blue.", [S('town', 'two', extras=4, crowdact='cheer', moods={'blue': 'grin'}, sz={'blue': [1, 1.5]})], {'n': 9}),
        ('n', "Nice hat. Great guy. *Love* that guy.", [S('town', 'wide', extras=6, crowdact='cheer', moods={'blue': 'worried', 'red': 'shock'}, sz={'blue': [1.5, 2.1]})], {'n': 14}),
        ('n', "He stopped fitting in the classroom.", [S('classroom', 'board', who=[], extras=6, card='BLUE: PLEASE|SIT OUTSIDE')], {}),
        ('n', "Then in our *room*.", [S('bedroom', 'bed', night=True, who=['red'], acts={'red': 'sleep'}, moods={'red': 'sad'})], {}),
        ('blue', "I miss the top *bunk*.", [S('town', 'close', who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'sad'}, sz={'blue': 2.1})], {}),
        ('n', "So I did the only thing a brother can do.", [S('town', 'close', who=['red'], moods={'red': 'blank'})], {}),
        ('red', "Your hat is *stupid*.", [S('town', 'two', acts={'red': 'point'}, moods={'red': 'blank', 'blue': 'shock'}, sz={'blue': [2.1, 1.6]})], {'n': 10}),
        ('red', "You snore. Your band is *mid*.", [S('town', 'two', acts={'red': 'talk'}, moods={'red': 'blank', 'blue': 'shock'}, sz={'blue': [1.6, 1]})], {'n': 6}),
        ('blue', "...thank you.", [S('town', 'close', who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'smile'})], {}),
        ('n', "He's home now. I insult him every morning. It's how we say *I love you*.",
         [S('bedroom', 'bed', night=True, acts={'blue': 'sleep', 'red': 'talk'}, moods={'blue': 'smile'}), S('bedroom', 'top', night=True, acts={'blue': 'sleep', 'red': 'talk'})], {}),
    ]),
    # the plant is "bro"; the twist is how he gets the one name right
    'names': dict(counter='PEOPLE IN TOWN', beats=[
        ('n', "In this town, if you forget someone's *name*, they vanish.",
         [S('town', 'wide', extras=6, acts={'red': 'look'}), S('town', 'board', who=[], card='REMEMBER|EVERYONE')], {'n': 412}),
        ('n', "I am *terrible* with names.", [S('town', 'close', who=['red'], moods={'red': 'worried'})], {}),
        ('n', "The mailman. My dentist. A whole *choir*.", [S('town', 'wide', extras=2, crowdact='run', crowdmood='shock', moods={'red': 'shock', 'blue': 'worried'})], {'n': 371}),
        ('n', "So I call everybody the same thing.", [S('town', 'two', acts={'red': 'wave'}, moods={'red': 'grin'})], {}),
        ('red', "Hey... *bro*.", [S('town', 'close2', who=['red'], acts={'red': 'talk'}, moods={'red': 'grin'})], {}),
        ('n', "It works. Nobody vanishes if you never try.", [S('classroom', 'board', who=[], card='NAMES RED|KNOWS: 0')], {}),
        ('n', "Then one day Blue stopped walking.", [S('town', 'two', acts={'blue': 'look'}, moods={'blue': 'blank', 'red': 'smile'})], {}),
        ('blue', "Say my *name*.", [S('town', 'close', who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'worried'})], {}),
        ('n', "Twelve years. Same room. I had *nothing*.", [S('town', 'close', who=['red'], moods={'red': 'shock'})], {}),
        ('red', "...*Blue*?", [S('town', 'close2', who=['red'], acts={'red': 'talk'}, moods={'red': 'worried'})], {}),
        ('n', "He didn't vanish.", [S('town', 'two', moods={'red': 'shock', 'blue': 'blank'})], {'n': 371}),
        ('blue', "You just read my *shirt*.", [S('town', 'close', who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'blank'})], {}),
        ('n', "It still counts. I checked.", [S('town', 'board', who=[], card='READING|THE SHIRT|COUNTS')], {}),
    ]),
    # the plant is the sleep-talking; the twist is what he said the one night nobody was listening
    'sleep': dict(counter='NIGHTS I STAYED UP', beats=[
        ('n', "In this town, whatever you say in your *sleep* comes true by morning.",
         [S('town', 'wide', night=True, acts={'red': 'look'}), S('town', 'board', night=True, who=[], card='SLEEP|QUIETLY')], {'n': 0}),
        ('n', "My brother Blue *talks* in his sleep.", [S('bedroom', 'bed', night=True, acts={'blue': 'sleep', 'red': 'look'}, moods={'red': 'worried'})], {}),
        ('blue', "...pianos...", [S('bedroom', 'top', night=True, acts={'blue': 'sleep', 'red': 'look'}, moods={'red': 'shock'})], {}),
        ('n', "Tuesday, it rained *pianos*.", [S('town', 'sky', fx='fall', extras=6, crowdact='run', crowdmood='shock')], {}),
        ('n', "So every night I stay up, and I *undo* it.", [S('bedroom', 'bed', night=True, acts={'blue': 'sleep', 'red': 'talk'}, moods={'red': 'worried'})], {'n': 1}),
        ('red', "No pianos. No sharks. No *Mondays*.", [S('bedroom', 'close2', night=True, who=['red'], acts={'red': 'talk'}, moods={'red': 'worried'})], {'n': 87}),
        ('n', "Two hundred nights. I have not slept.", [S('classroom', 'two', acts={'red': 'down', 'blue': 'look'}, moods={'red': 'blank', 'blue': 'worried'})], {'n': 200}),
        ('n', "Last night I closed my eyes for *one* second.", [S('bedroom', 'bed', night=True, who=['red'], acts={'red': 'sleep'}, moods={'red': 'blank'})], {}),
        ('n', "Morning. I ran outside.", [S('town', 'wide', acts={'red': 'run'}, moods={'red': 'shock'}, who=['red'])], {}),
        ('n', "Nothing. No pianos. Just *quiet*.", [S('town', 'two', moods={'red': 'shock', 'blue': 'smile'})], {}),
        ('n', "So I asked what he said.", [S('town', 'close', who=['red'], moods={'red': 'worried'})], {}),
        ('blue', "...let Red... *sleep*.", [S('bedroom', 'top', night=True, who=['blue'], acts={'blue': 'sleep'}, moods={'blue': 'smile'})], {}),
    ]),
    # the plant is the soup; the twist is why future him sent the warning
    'soup': dict(counter=None, beats=[
        ('n', "In this town, everyone gets *one* text from their future self.",
         [S('town', 'wide', extras=6, acts={'red': 'look'}), S('town', 'board', who=[], card='ONE TEXT|PER LIFE')], {}),
        ('n', "Mine said: do not eat the *soup*.", [S('classroom', 'board', who=[], card='DO NOT|EAT THE|SOUP')], {}),
        ('n', "So for nine years, no soup. Not once.", [S('town', 'close', who=['red'], moods={'red': 'blank'})], {}),
        ('n', "Then Blue cooked for my birthday.", [S('town', 'two', acts={'blue': 'cheer'}, moods={'blue': 'grin', 'red': 'worried'})], {}),
        ('blue', "I made *soup*.", [S('town', 'close', who=['blue'], focusOn='blue', acts={'blue': 'talk'}, moods={'blue': 'grin'})], {}),
        ('n', "He looked so proud. Then he showed me *his* text.",
         [S('town', 'two', acts={'blue': 'point'}, moods={'blue': 'grin', 'red': 'worried'}), S('classroom', 'board', who=[], card='HE EATS IT|ANYWAY')], {}),
        ('n', "So I ate it.", [S('town', 'close2', who=['red'], moods={'red': 'shock'})], {}),
        ('n', "I was sick for a *week*.", [S('bedroom', 'bed', night=True, who=['red'], acts={'red': 'sleep'}, moods={'red': 'sad'})], {}),
        ('n', "No school. No chores. Blue read to me every night.", [S('bedroom', 'bed', night=True, acts={'red': 'sleep', 'blue': 'talk'}, moods={'red': 'smile'})], {}),
        ('n', "Future me wasn't warning me. He was *jealous*.", [S('bedroom', 'top', night=True, acts={'red': 'sleep', 'blue': 'talk'}, moods={'red': 'grin'})], {}),
    ]),}


def clean(text): return text.replace('*', '')


def keywords(text): return {re.sub(r"[^a-z0-9']", '', w.lower()) for m in re.findall(r'\*([^*]+)\*', text) for w in m.split()}


def estimate(text, who):
    """Word timings without a voice: ~0.3 s a word at the narrator's pace."""
    ws = clean(text).split(); per = 0.3 / SPEED[who] * 1.1
    return len(ws) * per + 0.25, [(w, i * per, (i + 1) * per) for i, w in enumerate(ws)]


def build(story, tmp, speak):
    """-> (spec for story.html, [(wav, offset, dur)])"""
    st = STORIES[story]; t = 0.4; shots, words, voices, counter = [], [], [], []
    for k, (who, text, shs, extra) in enumerate(st['beats']):
        if speak:
            wav, d, ws = speak(clean(text), voice=VOICES[who], speed=SPEED[who], out_wav=os.path.join(tmp, 'b%02d.wav' % k))
            voices.append((wav, t, d))
        else: d, ws = estimate(text, who)
        keys = keywords(text)
        for i, w in enumerate(ws):
            word, a = w[0], w[1]; b = ws[i + 1][1] if i + 1 < len(ws) else max(w[2], d - 0.05)
            bare = re.sub(r"[^a-z0-9']", '', word.lower())
            words.append(dict(t0=round(t + a, 3), t1=round(t + b, 3), w=word.upper().strip('.,'), k=1 if bare in keys else 0, c=who if who in ('red', 'blue') else ''))
        if 'n' in extra: counter.append([round(t + (0.0 if k == 0 else d * 0.5), 2), extra['n']])
        end = t + d + GAP; n = len(shs) if d > 2.0 else 1
        for j in range(n):
            a, b = t + (end - t) * j / n, t + (end - t) * (j + 1) / n
            shots.append(dict(shs[j], t0=round(a, 3), t1=round(b, 3)))
        t = end
    shots[0]['t0'] = 0.0; shots[-1]['t1'] = round(t + 2.6, 3)                      # the last picture holds under the credit
    return dict(shots=shots, words=words, counter=dict(label=st['counter'], values=counter) if counter else None, dur=round(t + 2.6, 2)), voices


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 40.0
    r = random.Random(seed * 7919 + 77)
    story = K.pick('story', sorted(STORIES), r)
    song = json.load(open(os.path.join(song_dir, 'song.json')))
    tmp = tempfile.mkdtemp(prefix='blox-')
    speak = None
    if '--frames' not in sys.argv and K.pick('voice', ['on'], r) == 'on':
        try:
            import voice; voice.warm(VOICES['n']); speak = voice.speak
        except Exception as exc:
            if os.environ.get('CQ_NEED_VOICE'): sys.exit('blox: no voice (%s)' % exc)
            print('blox: no voice (%s): a silent preview' % exc, file=sys.stderr); K.CHOSEN['voice'] = 'off'
    sp, voices = build(story, tmp, speak)
    sp['seed'] = seed; sp['scale'] = float(os.environ.get('CQ_BLOX_SCALE') or 0.75); sp['credit'] = '\u266a %s \u2014 %s' % (song.get('title', ''), song.get('artist', 'Close Quarters'))
    vid = os.path.join(tmp, 'v.mp4'); sp['out'] = vid; sj = os.path.join(tmp, 'v.json'); json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    builder = os.path.join(HERE, 'animkit', 'skills', 'blox', 'build_story.py')
    if '--frames' in sys.argv:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        rr = subprocess.run([sys.executable, builder, sj, '--snap', ts], env=env, capture_output=True, text=True)
        print(rr.stdout[-400:], rr.stderr[-800:]); print('snaps in', sj[:-5] + '.snaps', 'dur', sp['dur']); return
    rr = subprocess.run([sys.executable, builder, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('blox scene failed:\n' + rr.stdout[-2000:] + rr.stderr[-2000:])
    song_wav = os.path.join(tmp, 'song.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % t0, '-t', '%.3f' % sp['dur'], '-i', os.path.join(song_dir, 'master.ogg'),
                    '-af', 'afade=t=in:d=0.05,afade=t=out:st=%.2f:d=0.8' % (sp['dur'] - 0.8), song_wav], check=True)
    audio = song_wav
    if voices:
        import voice
        audio = voice.mix(song_wav, voices, os.path.join(tmp, 'mix.m4a'), duck_db=-15.0, stems=voice.stems_of(song_dir), t0=t0)
    rr = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '20'),
                         '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if rr.returncode: sys.exit('mux failed: ' + rr.stderr[-800:])
    rec = K.record(); json.dump(dict(rec, plan=dict(t0=t0, t1=t0 + sp['dur'], story=story, words=len(sp['words']))), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % sp['dur'])


if __name__ == '__main__':
    main()
