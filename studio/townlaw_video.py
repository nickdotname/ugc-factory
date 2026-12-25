#!/usr/bin/env python3
"""what.if.town, a town with one law (style `townlaw`, 2026-12-23): one rule everybody gets at once, a roll call of people
living with it, one kid it goes wrong for, and a last line that is the first picture again.

    python studio/townlaw_video.py SONG_DIR SEED OUT.mp4                  (CQ_WINDOW="t0,t1": where the music bed starts)
    python studio/townlaw_video.py SONG_DIR SEED X --frames auto|1,5,9    (snapshots; no voice needed)
    CQ_KNOBS='{"story":"hiccups"}' forces the story.

Why: Dylan, 2026-12-23, for the fourth time: "still sub par compared to what actually goes viral". The comparison, second by
second, is docs/brain/research/what-if-town.md section 10. Stories: studio/townlaw_stories.py (data). Their staged actions:
studio/animkit/skills/blox/law_actions.js. The scene kit: law.html. Voices: studio/voice.py book('townlaw') (ElevenLabs through
studio/cast.py), else Kokoro."""
import json, os, random, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K
import blox_video as BV
import townlaw_stories as L

VOICES = {'n': 'am_puck', 'red': 'am_puck', 'blue': 'am_eric', 'crowd': 'am_onyx', 'kid': 'am_liam', 'mom': 'af_sarah'}
SPEED = {'n': 1.2, 'red': 1.1, 'blue': 1.08, 'crowd': 1.0, 'kid': 1.05, 'mom': 1.0}
LEAD = .25                                          # the first song beat: frame 0 is in the air, the first landing is on it
GAP = .07


def READY(slug=None):
    """The stories a song may carry: one that is made of a track (`song`) is told with that track only."""
    return sorted(k for k, v in L.STORIES.items() if not v.get('draft') and (slug is None or (v.get('song', slug) == slug and not v.get('shown'))))        # shown: it has been on the page, the night does not draw it again


def drum_hits(song_dir, a, b):
    """[(song time, 'k' | 's', how hard 0..1)] of the drum stem between a and b: what the picture is animated from."""
    import numpy as np
    out = []
    for kind, af, need in (('k', 'lowpass=f=110', .45), ('s', 'highpass=f=1500', .35)):
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(song_dir, 'stems', 'Drums.ogg'), '-af', af, '-ac', '1', '-ar', '22050', '-f', 'f32le', '-'], capture_output=True, check=True)
        y = np.frombuffer(r.stdout, 'float32'); h = 220; n = len(y) // h; e = np.sqrt((y[:n * h].reshape(-1, h) ** 2).mean(1)); e = e / max(1e-6, np.percentile(e, 97)); last = -1
        for i in range(max(4, int(a * 22050 / h)), min(n - 3, int(b * 22050 / h))):
            t = i * h / 22050
            if e[i:i + 3].max() - e[i - 4:i].min() > need and e[i] - e[i - 1] > .12 and t - last > .13: out.append((round(t, 3), kind, round(float(min(1, e[i:i + 4].max() / 1.2)), 2))); last = t
    return sorted(out)


def said(b): return b[3].get('say') or BV.clean(b[1])


def build(story, tmp, speak, per):
    """story: a name in STORIES, or a story itself. -> (spec for law.html, [(wav, offset, seconds)], [(sound, at, gain)], [(quiet from, to)]). per: seconds a song beat."""
    st = story if isinstance(story, dict) else L.STORIES[story]; beats, cue, stop, again = st['beats'], st.get('cue'), None, None; t = .1; shots, words, voices, hud, sounds, hush, cards = [], [], [], [], [], [], []
    for k, b in enumerate(beats):
        who, text, shs, x = b
        if x.get('mute'): d, ws = 0.0, []
        elif speak: wav, d, ws = speak(said(b), voice=VOICES[who], speed=SPEED[who], out_wav=os.path.join(tmp, 'b%02d.wav' % k))
        else: d, ws = BV.estimate(BV.clean(text), 'n')
        if 'pause' in x and shots: shots[-1]['t1'] = t + (x['pause'] + x['restart'] if 'restart' in x else 0)      # the pause belongs to the picture that waits
        t += x.get('pause', 0)
        if 'restart' in x: again = round(t + x['restart'], 3)
        if 'on' in x:                               # the thing that happens in this beat lands on the song's beat
            n = -(-(t + x['on'] - LEAD) // per); t = LEAD + n * per - x['on']
            if shots: shots[-1]['t1'] = t
        cut = again if 'restart' in x else t
        if 'gap' in x:                              # so many seconds after the record's drums stopped; the first of these is where they stop
            if stop is None: stop = t
            v = max(t, stop + x['gap']); cut = t if t == stop else max(t, v - .12); t = v
            if shots: shots[-1]['t1'] = cut
        if speak and ws: voices.append((wav, t, d, who))
        last = ws[-1][2] if ws else d
        at = lambda v: t + (last + v[1] if isinstance(v, tuple) else v)
        keys, src = BV.keywords(text), BV.clean(text).split()
        for i, w in enumerate(ws):
            e = ws[i + 1][1] if i + 1 < len(ws) else max(w[2], min(d, last) + .05) + (.25 if x.get('big') else 0)
            words.append(dict(t0=round(t + w[1], 3), t1=round(t + e, 3), w=(src[i] if len(src) == len(ws) else w[0]).upper().strip('.,'), k=int(re.sub(r"[^a-z0-9']", '', w[0].lower()) in keys), c='' if who == 'n' else who,
                              stop=int((src[i] if len(src) == len(ws) else w[0])[-1:] in '.,?!:'), **({'big': 1} if x.get('big') else {}), **({'up': 1} if i >= x.get('up', 99) else {}), **({'all': k} if x.get('whole') else {})))
        end = t + last + GAP + x.get('hold', 0); end = max(end, stop + x['until']) if 'until' in x else end; a = z0 = cut
        if not shs: shots[-1].update(t1=end, hic=round(t - shots[-1]['t0'], 3))                    # the shot before goes on through this beat
        for do, share, data in shs:
            z = a + (end - z0) * share; q = {n: (round(at(v) - a, 3) if n in ('ev', 'hic') else v) for n, v in data.items()}
            shots.append(dict(q, do=do, t0=a, t1=z)); a = z
        if 'hud' in x: (small, big), v = x['hud']; hud.append(dict(t0=round(at(v), 3), t1=end, a=small, b=big))
        if 'card' in x: cards.append(dict(t0=round(t, 3), t1=end, lines=x['card']))
        sounds += [(s[0], round(max(0, at(s[1])), 3)) + tuple(s[2:]) for s in x.get('sfx') or []]
        if x.get('hush'): hush.append((t - .05, end))
        if 'dip' in x: hush.append((t + x['dip'][0], t + x['dip'][1], .3))      # the song held down for a moment before something lands
        t = end
    shots[0]['t0'] = 0.0
    for s in shots:
        if s['do'] == 'hops':                       # a landing on every beat of the song, the number over it
            n = min(len(s['ft']), int((s['t1'] - LEAD - .05) // per) + 1); s['ft'] = s['ft'][:n]; s['hops'] = [round(LEAD + i * per, 3) for i in range(n)]
            for i in range(n): hud.insert(i, dict(t0=0 if i == 0 else round(s['hops'][i - 1] + .06, 3), t1=round(s['hops'][i] + .06, 3) if i < n - 1 else s['t1'], a=L.J(i + 1)[0][0], b=L.J(i + 1)[0][1], **({'still': 1} if i == 0 else {})))
            sounds += [('boing', max(0, h - .4), .25 + .1 * i) for i, h in enumerate(s['hops'])] + [('thud', h, .2 + .12 * i) for i, h in enumerate(s['hops'])]
        s['t0'], s['t1'] = round(s['t0'], 3), round(s['t1'], 3)
    if st.get('day') and words: words[0]['t0'] = 0.0                                  # the first picture has its words on it
    words = BV.phrases(words)                       # up to three words at a time, except a line that has to be read in one
    for w in words:
        if 'all' in w: w['g'] = 'line%d' % w.pop('all')
    if cue:                                         # the window of the song follows from the story: its stop is the record's stop
        sp = dict(quiet=[round(stop + c - cue[0], 3) for c in cue], song_t0=round(cue[0] - stop, 3)); left = int(cue[1] - cue[0]) if len(cue) > 1 else 0
        if st.get('count', True): hud += [dict(t0=round(sp['quiet'][1] - n - (0 if n > 1 else 0), 3), t1=round(sp['quiet'][1] - n + 1, 3), a='NO DRUMS', b='0:%02d' % n) for n in range(left, 0, -1)]
    else: sp = {}
    if again is not None: sp['again'] = again
    if cards: sp['cards'] = cards
    return dict(sp, shots=shots, words=words, hud=hud, dur=round(t, 2)), voices, sounds, hush


def sung(song_dir, a, b):
    """[(from, to)] in song time where the singer sings: what a town that stops with the singer lives on."""
    import numpy as np
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(song_dir, 'stems', 'Vocals.ogg'), '-ac', '1', '-ar', '11025', '-f', 'f32le', '-'], capture_output=True, check=True)
    y = np.frombuffer(r.stdout, 'float32'); h = 220; e = np.sqrt((y[:len(y) // h * h].reshape(-1, h) ** 2).mean(1)); dt = h / 11025; lo, hi = max(0, int(a / dt)), min(len(e), int(b / dt)); on = e > np.percentile(e[lo:hi], 90) * .10; out = []
    for i in range(lo, hi):
        if not on[i]: continue
        if out and i * dt - out[-1][1] < .16: out[-1][1] = i * dt
        else: out.append([i * dt, i * dt])
    return [(round(p, 3), round(q, 3)) for p, q in out if q - p > .06]


def loudness_of(song_dir, stem, a, dur, fps=30):
    """A stem's level at every frame, 0..1: what the town shakes with."""
    import numpy as np
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % max(0, a), '-t', '%.3f' % (dur + .5), '-i', os.path.join(song_dir, 'stems', stem + '.ogg'), '-ac', '1', '-ar', '12000', '-f', 'f32le', '-'], capture_output=True, check=True)
    y = np.frombuffer(r.stdout, 'float32'); h = 12000 // fps; e = np.sqrt((y[:len(y) // h * h].reshape(-1, h) ** 2).mean(1)); return [round(float(v), 2) for v in np.clip(e / max(1e-6, np.percentile(e, 96)), 0, 1)]


def crowd_of(wav, tmp):
    """One voice's shout as a street full: seven copies, each its own pitch, a few hundredths apart."""
    out = os.path.join(tmp, 'crowd.wav'); f = []; ps = [.8, .87, .94, 1.0, 1.09, 1.2, 1.36]
    for i, p in enumerate(ps): f.append('[c%d]asetrate=%d,aresample=24000,atempo=%.4f,adelay=%d,volume=%.2f[o%d]' % (i, 24000 * p, 1 / p, (i * 23) % 60, .55, i))
    g = '[0:a]aresample=24000,asplit=%d%s;' % (len(ps), ''.join('[c%d]' % i for i in range(len(ps)))) + ';'.join(f) + ';' + ''.join('[o%d]' % i for i in range(len(ps))) + 'amix=inputs=%d:normalize=0,alimiter=limit=.9[o]' % len(ps)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-filter_complex', g, '-map', '[o]', out], capture_output=True, text=True)
    return out if r.returncode == 0 else wav


def main(stories=None, style='townlaw', reader=None, extra=None):
    """stories, style: another book told with this kit (mayor_video.py). reader(story): a speak() for lines that were read once and are kept in
    the repo, or None. extra(story, spec): what else its page needs."""
    if stories is not None: L.STORIES = stories
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    song = json.load(open(os.path.join(song_dir, 'song.json'))); per = 60 / float(song['tempo'])
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 40.0
    off = float(song.get('offset_sec') or 0) - LEAD; t0 = max(0.0, off + round((t0 - off) / per) * per)      # a beat of the song falls on LEAD
    slug = os.path.basename(os.path.normpath(song_dir)); 
    asked = json.loads(os.environ.get('CQ_KNOBS') or '{}').get('story'); menu = READY(slug) or ([asked] if asked in L.STORIES else [])
    if not menu: print(style + ': no story left for %s' % slug, file=sys.stderr); sys.exit(3)
    story = asked if asked in L.STORIES else K.pick('story', menu, random.Random(seed * 7919 + 77)); K.CHOSEN['story'] = story; st = L.STORIES[story]
    if st.get('song', slug) != slug: sys.exit(style + ': %s is told with %s only' % (story, st['song']))
    tmp = tempfile.mkdtemp(prefix='townlaw-')
    speak, still = None, '--frames' in sys.argv
    kept = reader(st) if reader else None
    if kept: speak = kept                           # read once, timed to the word: the stills are where the film has them
    elif not still and K.pick('voice', ['on'], random.Random(1)) == 'on':
        try:
            import voice
            if not voice.book('townlaw', [(b[0], said(b), VOICES[b[0]], SPEED[b[0]]) for b in st['beats'] if not b[3].get('mute')]):
                if os.environ.get('CQ_NEED_ELEVEN'): sys.exit('townlaw: the paid voice did not come')
                voice.warm(VOICES['n'])
            speak = voice.speak if voice.engine() == 'eleven' else (lambda x, **k: voice.speak(re.sub(r'\[[^\]]*\]\s*', '', x), **k))
        except Exception as exc:
            if os.environ.get('CQ_NEED_VOICE'): sys.exit('townlaw: no voice (%s)' % exc)
            print('townlaw: no voice (%s): a silent preview' % exc, file=sys.stderr); K.CHOSEN['voice'] = 'off'
    sp, voices, sounds, hush = build(story, tmp, speak, per)
    if 'song_t0' in sp and st.get('sung'): end = sp['dur'] - st.get('end_mute', 0); sp['sung'] = [(round(p - sp['song_t0'], 3), round(min(q - sp['song_t0'], end), 3)) for p, q in sung(song_dir, sp['song_t0'] - 1, sp['song_t0'] + sp['dur'] + 1) if p - sp['song_t0'] < end]
    if 'song_t0' in sp and st.get('thin'): sp.update(thin=1, bass=loudness_of(song_dir, 'Bass', sp['song_t0'], sp['dur']))
    if 'song_t0' in sp: t0 = sp.pop('song_t0'); sp['drums'] = [(round(t - t0, 3), k, v) for t, k, v in drum_hits(song_dir, t0 - 1, t0 + sp['dur'] + .5)]
    sp.update(seed=seed, scale=float(os.environ.get('CQ_BLOX_SCALE') or 1), credit='♪ %s — %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')))
    if extra: extra(st, sp)
    if os.environ.get('CQ_BENCH'): sp['bench'] = [float(x) for x in os.environ['CQ_BENCH'].split(',')]
    vid = os.path.join(tmp, 'v.mp4'); sp['out'] = vid; sj = os.path.join(tmp, 'v.json'); json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    blox = os.path.join(HERE, 'animkit', 'skills', 'blox'); shoot = os.path.join(HERE, 'animkit', 'kit', 'shoot.mjs'); sound = '--sound' in sys.argv      # --sound: the voices, the song and the effects, no picture: is it on the record?
    if not sound:
        r = subprocess.run([sys.executable, os.path.join(blox, 'build_law.py'), sj, '--folder'], env=env, capture_output=True, text=True)
        if r.returncode: sys.exit('townlaw page failed:\n' + r.stdout[-1500:] + r.stderr[-1500:])
        page = r.stdout.strip().splitlines()[-1]
    if sp.get('bench'): return subprocess.run(['node', shoot, page, '-', '--bench'], env=env)                        # CQ_BENCH=14.5,28.5: what a frame costs, pass by pass
    if still:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        if ts == 'auto': ts = ','.join('%.2f' % (x['t0'] + (x['t1'] - x['t0']) * .62) for x in sp['shots'])
        r = subprocess.run(['node', shoot, page, sj[:-5] + '.snaps', '--at', ts], env=env, capture_output=True, text=True)
        print(r.stdout[-900:], r.stderr[-1500:]); print('snaps in', sj[:-5] + '.snaps', 'dur', sp['dur'], [(s['do'], s['t0'], s['t1']) for s in sp['shots']]); return
    if not sound:
        r = subprocess.run(['node', shoot, page, vid, '--dur', '%.3f' % sp['dur'], '--pages', os.environ.get('CQ_PAGES', '2')], env=env, stderr=subprocess.PIPE, text=True)
        if r.returncode or not os.path.exists(vid): sys.exit('townlaw scene failed:\n' + r.stderr[-2500:])
    import sfx
    wav = os.path.join(tmp, 'song.wav'); quiet = ''.join(",volume='if(between(t,%.2f,%.2f),%.2f,1)':eval=frame" % (q + (.45,))[:3] for q in hush)
    if len(sp.get('quiet') or []) > 1: quiet += ",volume='if(between(t,%.3f,%.3f),.62,1)':eval=frame" % (sp['quiet'][0] + .12, sp['quiet'][1] - .02)      # 4 dB under while the drums are away, so that their coming back is a landing
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % t0, '-t', '%.3f' % sp['dur'], '-i', os.path.join(song_dir, 'master.ogg'), '-af', 'afade=t=in:d=0.03' + quiet, wav], check=True)
    audio = wav
    if 'again' in sp:                               # the record to its end, nothing, and the record from its start
        o = os.path.join(tmp, 'twice.wav'); n = sp['dur'] - sp['again']
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % t0, '-i', os.path.join(song_dir, 'master.ogg'), '-t', '%.3f' % n, '-i', os.path.join(song_dir, 'master.ogg'), '-filter_complex',
                        '[0:a]afade=t=in:d=0.03,apad=whole_dur=%.3f,atrim=0:%.3f[a];[1:a]adelay=%d:all=1[b];[a][b]amix=inputs=2:normalize=0:duration=first[o]' % (sp['dur'], sp['dur'], round(sp['again'] * 1000)), '-map', '[o]', o], check=True); audio = o
    if voices:
        import voice
        vs = [(crowd_of(v[0], tmp) if v[3] == 'crowd' else v[0], v[1], v[2]) for v in voices]
        audio = voice.mix(audio, vs, os.path.join(tmp, 'mix.m4a'), duck_db=st.get('duck', -13.0), stems=None if 'again' in sp else voice.stems_of(song_dir), t0=t0, mute=[(sp['dur'] - st['end_mute'], sp['dur'] + 1)] if st.get('end_mute') else None)
    audio = sfx.lay(audio, sfx.track(sounds, sp['dur'], os.path.join(tmp, 'sfx.wav')), os.path.join(tmp, 'laid.wav'), db=-9)
    if st.get('thin'):                              # nobody has heard bass yet, and nor has the listener
        cut = "highpass=f=%d:p=2:enable='lt(t,%.3f)'" % (st['thin'], sp['quiet'][0]); o = os.path.join(tmp, 'thin.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', audio, '-af', cut + ',' + cut, o], check=True); audio = o
    audio = sfx.master(audio, os.path.join(tmp, 'master.m4a'))
    if sound:
        shutil.copy(audio, out); json.dump(dict(sp, sounds=sounds), open(out[:-4] + '.json', 'w'), ensure_ascii=False); shutil.rmtree(tmp, ignore_errors=True); return print('done', out)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', 'medium', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record(); json.dump(dict(rec, plan=dict(t0=t0, t1=t0 + sp['dur'], story=story, words=len(sp['words']), reader='kept' if kept else voice.engine() if voices else 'none', shots=[(s['do'], s['t0'], s['t1']) for s in sp['shots']])), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % sp['dur'])


if __name__ == '__main__': main()
