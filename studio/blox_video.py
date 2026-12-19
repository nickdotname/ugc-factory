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
}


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
    sp['seed'] = seed; sp['credit'] = '\u266a %s \u2014 %s' % (song.get('title', ''), song.get('artist', 'Close Quarters'))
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
