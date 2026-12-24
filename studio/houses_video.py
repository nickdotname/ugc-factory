#!/usr/bin/env python3
"""what.if.town, "pick one, each has a catch" (style `houses`, 2026-12-24): four houses, one drop, in Blender.

    python studio/houses_video.py SONG_DIR SEED X --plan DIR [--silent]          voice, timing, sound: DIR/plan.json + sound.m4a
    python studio/houses_video.py SONG_DIR SEED X --draw DIR PART PARTS          that part of the frames -> DIR/partNN.mp4
    python studio/houses_video.py SONG_DIR SEED OUT.mp4 --join DIR               parts + sound -> the film
    python studio/houses_video.py SONG_DIR SEED SHEET.jpg --frames 1.0,4.2 [--with DIR]     stills; --frames auto = one a shot

Same arguments as history_video.py, whose song beds, word cards, finish and joining it uses; the pictures: studio/houses/ (estate.py,
four_houses.py on the kit of studio/history). Unlike history, the picture is laid out in beats and the voice is fitted to it, so another
reading never moves a cut. The song is a faint thing behind a wall until house D: the floor goes and it is the band downstairs.
The voice is the free one (a timing guide) unless CQ_HOUSES_READER=eleven asks for page `houses` of studio/cast.py."""
import glob, json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path.insert(0, HERE)
import houses_stories as H
import history_video as V
import knobs as K

FPS, SR, W, HT = V.FPS, V.SR, V.W, V.HT
COLOUR = dict(A='#f2683c', B='#3f9a4b', C='#8a4fb5', D='#2f6fd6')


def lay_out(story, per, read):
    """Shots on whole beats; the words where the script puts them. read(i, text) -> (seconds, [(word, start, end)])"""
    st = H.STORIES[story]; beats, at, b = [], {}, 0
    for shot, n, x in st['shots']: at[shot] = b; beats.append(dict({k: v for k, v in x.items() if k != 'drop'}, shot=shot, t0=round(b * per, 4), t1=round((b + n) * per, 4), cap=1430)); drop = b * per if x.get('drop') else locals().get('drop', 0); b += n
    ix = {q['shot']: i for i, q in enumerate(beats)}; words, voices, late, over = [], [], [], []
    for i, (shot, off, text) in enumerate(st['lines']):
        d, ws = read(i, text); t = (at[shot] + off) * per; src = text.split(); voices.append((i, round(t, 3), d)); end = t + (ws[-1][2] if ws else d)
        for k, w in enumerate(ws):
            c = src[k] if len(src) == len(ws) else w[0]
            if len(c.strip('.')) > 1 or c == 'a' or beats[ix[shot]].get('stack'): words.append(dict(w=c, t0=round(t + w[1], 3), t1=round(t + w[2], 3), b=ix[shot]))      # a letter on its own is the badge
        if end > beats[ix[shot]]['t1']: over.append((text, round(end - beats[ix[shot]]['t1'], 2)))
        nxt = (at[st['lines'][i + 1][0]] + st['lines'][i + 1][1]) * per if i + 1 < len(st['lines']) else b * per
        if end > nxt - .05: late.append((text, round(end - nxt, 2)))
    tg = [((at[s] + o) * per, s, x) for s, o, x in st['tags']]; tags = []
    for i, (t, s, x) in enumerate(tg): z = next(q['t1'] for q in beats if q['shot'] == s); house = beats[ix[s]]['house']; last = i + 1 == len(tg) or beats[ix[tg[i + 1][1]]]['house'] != house; tags.append((round(t, 4), round(max(q['t1'] for q in beats if q.get('house') == house) if last else tg[i + 1][0], 4), x))
    beds = [dict(bed=q, t0=round(a * per, 4), t1=round((st['beds'][i + 1][0] if i + 1 < len(st['beds']) else b) * per, 4)) for i, (a, q) in enumerate(st['beds'])]
    return dict(story=st['film'], name=story, per=per, drop=round(drop, 4), dur=round(b * per, 4), beats=beats, words=words, voices=voices, tags=tags, beds=beds, sounds=[(s_, round((at[a] + o) * per, 3), g) for a, o, s_, g in st['sounds']], late=late, over=over)


def make_plan(song_dir, seed, story, d, voiced=True):
    import numpy as np, soundfile as sf
    st = H.STORIES[story]; song = json.load(open(os.path.join(song_dir, 'song.json'))); per = 60 / float(song['tempo']); os.makedirs(d, exist_ok=True); wavs = {}
    if voiced:
        import voice
        if os.environ.get('CQ_HOUSES_READER') == 'eleven' and not voice.book('houses', [('n', l[2], st['voice'], st['speed']) for l in st['lines']]): sys.exit('houses: the paid voice did not come')
        def read(i, text): p = os.path.join(d, 'say%02d.wav' % i); wavs[i], s, ws = voice.speak(text, voice=st['voice'], speed=st['speed'], out_wav=p); return s, ws
    else: read = lambda i, text: V.guess(text)
    plan = lay_out(story, per, read); y, kick, mid = V.bed(dict(plan, beats=plan['beds']), song_dir); n = int(round(plan['dur'] * FPS)); plan.update(n=n, song=os.path.basename(os.path.normpath(song_dir)), seed=seed, credit='%s – %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')), kick=[round(float(v), 3) for v in kick[:n]], mid=[round(float(v), 3) for v in mid[:n]], mouth=[0.0] * n, reader='none')
    if voiced:
        import voice, sfx
        plan['reader'] = voice.engine(); s = os.path.join(d, 'song.wav'); sf.write(s, np.clip(y, -1, 1), SR); a = voice.mix(s, [(wavs[i], at, dur) for i, at, dur in plan['voices']], os.path.join(d, 'mix.m4a'), duck_db=-6.0)
        a = sfx.lay(a, sfx.track(plan['sounds'], plan['dur'], os.path.join(d, 'sfx.wav')), os.path.join(d, 'laid.wav'), db=-9)
        b = os.path.join(d, 'step.wav'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-af', "volume='if(lt(t,%.3f),0.63,1)':eval=frame" % plan['drop'], b], check=True); a = b          # everything before the drop 4 dB down, so that the drop is one
        sfx.master(a, os.path.join(d, 'sound.m4a'))
    if plan['over']: print('houses: lines still spoken after their shot:', plan['over'])
    if plan['late']: print('houses: lines that run into the next one:', plan['late'])
    json.dump(plan, open(os.path.join(d, 'plan.json'), 'w')); return plan


# ---- pictures ------------------------------------------------------------------------------------------------------------------
def draw(d, frames, scale=V.SCALE):
    r = subprocess.run([os.environ.get('CQ_BPY') or sys.executable, os.path.join(HERE, 'houses', 'draw.py'), os.path.join(d, 'plan.json'), os.path.join(d, 'raw'), ','.join(map(str, frames))], env=dict(os.environ, CQ_HISTORY_SCALE=str(scale)))
    if r.returncode: sys.exit('houses: Blender stopped (%d)' % r.returncode)


def badge(letter):
    """The house's letter, as on the coin over its roof. -> RGBA"""
    import numpy as np
    from PIL import Image, ImageDraw
    n = 236; im = Image.new('RGBA', (n, n + 12)); q = ImageDraw.Draw(im); q.ellipse((4, 14, n - 4, n + 6), fill='#26120a'); q.ellipse((4, 4, n - 4, n - 4), fill='#fff6e2', outline='#26120a', width=8); q.ellipse((26, 26, n - 26, n - 26), fill=COLOUR[letter]); q.text((n / 2, n / 2 - 2), letter, font=V.font(150), anchor='mm', fill='#fff6e2', stroke_width=7, stroke_fill='#26120a'); return np.array(im)
def tag(text):
    """The small sign beside it. -> RGBA"""
    import numpy as np
    from PIL import Image, ImageDraw
    f = V.font(62); w = int(f.getlength(text)) + 64; im = Image.new('RGBA', (w + 8, 120)); q = ImageDraw.Draw(im); q.rounded_rectangle((4, 14, w, 116), 26, fill='#26120a'); q.rounded_rectangle((4, 4, w, 104), 26, fill='#fff6e2', outline='#26120a', width=7); q.text((w / 2 + 2, 52), text, font=f, anchor='mm', fill='#26120a'); return np.array(im)


def cards_of(plan):
    c = V.cards_of(plan); runs = []
    for g, _ in c['words']: g['t1'] = min(g['t1'], plan['beats'][g['b']]['t1'])          # no words left over from the house before
    for b in plan['beats']:
        if b.get('house') and runs and runs[-1][2] == b['house']: runs[-1][1] = b['t1']
        elif b.get('house'): runs.append([b['t0'], b['t1'], b['house']])
    return dict(c, badges=[(a, z, badge(h)) for a, z, h in runs], tags=[(a, z, tag(x)) for a, z, x in plan['tags']])


def finish(raw, i, plan, cards):
    import numpy as np
    x = V.finish(raw, i, plan, cards).astype('f4'); t = i / FPS; pop = lambda k: .72 + .28 * (1 + 2.6 * (k - 1) ** 3 + 1.6 * (k - 1) ** 2)
    for a, z, c in cards['badges']:
        if a - 1e-6 <= t < z - 1e-6: x = V.paste(x, c, 168, 452, pop(min(1, (t - a + .05) / .16)) * .98)
    for a, z, c in cards['tags']:
        if a - 1e-6 <= t < z - 1e-6: x = V.paste(x, c, 306 + c.shape[1] / 2, 452, pop(min(1, (t - a + .05) / .12)), -2.0)
    return np.clip(x, 0, 255).astype('u1')


def encode(d, frames, out, plan):
    import cv2
    cards = cards_of(plan); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, HT), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '17'), '-preset', 'medium', '-pix_fmt', 'yuv420p', '-g', '30', out], stdin=subprocess.PIPE)
    for i in frames: p.stdin.write(finish(cv2.imread(os.path.join(d, 'raw', '%05d.png' % i))[..., ::-1], i, plan, cards).tobytes())
    p.stdin.close(); p.wait()


def shares(plan, parts):
    """Frames for each part, cut at equal weight (a part never has to build more shots than it must)."""
    n = plan['n']; return [list(range(n * i // parts, n * (i + 1) // parts)) for i in range(parts)]


def sheet(d, plan, times, out, scale):
    import cv2, numpy as np
    fr = [min(plan['n'] - 1, int(round(t * FPS))) for t in times]; draw(d, sorted(set(fr)), scale); cards = cards_of(plan); ims = [cv2.resize(finish(cv2.imread(os.path.join(d, 'raw', '%05d.png' % i))[..., ::-1], i, plan, cards), (360, 640), interpolation=cv2.INTER_AREA) for i in fr]; k = min(5, len(ims)); ims += [np.zeros_like(ims[0])] * (-len(ims) % k); cv2.imwrite(out, np.vstack([np.hstack(ims[j:j + k]) for j in range(0, len(ims), k)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); a = sys.argv[4:]; story = K.pick('story', sorted(H.STORIES), random.Random(seed)); mode = a[0] if a else ''
    if H.STORIES[story]['song'] != os.path.basename(os.path.normpath(song_dir)): print('houses: %s belongs to the song %s' % (story, H.STORIES[story]['song'])); sys.exit(3)
    if mode == '--plan': p = make_plan(song_dir, seed, story, a[1], voiced='--silent' not in a); print(json.dumps({k: p[k] for k in ('dur', 'drop', 'n', 'reader', 'voices', 'late', 'over')})); return
    if mode == '--draw': d, i, n = a[1], int(a[2]), int(a[3]); plan = json.load(open(os.path.join(d, 'plan.json'))); fr = shares(plan, n)[i]; draw(d, fr); encode(d, fr, os.path.join(d, 'part%02d.mp4' % i), plan); return
    d = a[1] if mode == '--join' else tempfile.mkdtemp(prefix='houses-')
    if mode == '--frames':
        plan = make_plan(song_dir, seed, story, d, voiced=False) if '--with' not in a else json.load(open(os.path.join(a[a.index('--with') + 1], 'plan.json'))); json.dump(plan, open(os.path.join(d, 'plan.json'), 'w'))
        ts = [b['t0'] + (b['t1'] - b['t0']) * .6 for b in plan['beats']] if a[1] == 'auto' else [float(x) for x in a[1].split(',')]; sheet(d, plan, ts, out, float(os.environ.get('CQ_HISTORY_SCALE') or .4)); shutil.rmtree(d, ignore_errors=True); return
    if mode != '--join': plan = make_plan(song_dir, seed, story, d); draw(d, range(plan['n'])); encode(d, range(plan['n']), os.path.join(d, 'part00.mp4'), plan)
    plan = json.load(open(os.path.join(d, 'plan.json'))); V.join(sorted(glob.glob(os.path.join(d, 'part*.mp4'))), os.path.join(d, 'sound.m4a'), out); at = V.DROPS[plan['song']]; K.CHOSEN['voice'] = plan['reader']
    json.dump(dict(K.record(), plan=dict(t0=at, t1=at + plan['dur'] - plan['drop'], story=story, reader=plan['reader'], drop=plan['drop'], cover_at=round(plan['beats'][0]['t1'] - .12, 3), shots=[(b['shot'], b['t0'], b['t1']) for b in plan['beats']])), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    if mode != '--join': shutil.rmtree(d, ignore_errors=True)
    print('done', out, '%.1f s' % plan['dur'])


if __name__ == '__main__': main()
