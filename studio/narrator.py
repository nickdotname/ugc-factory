#!/usr/bin/env python3
"""The storytellers of the voiced pages (@what.if.town, @psychedelic.station): Chatterbox (MIT, Resemble AI) reads a whole story.

Dylan, 2026-12-22, on Kokoro: "a little too robotic"; on Chatterbox reading the show: "this one is perfect". What made it sound
told and not assembled: whole paragraphs in one breath, several takes, and the take kept is the one a recogniser hears right,
at a storyteller's pace (~3.7 words/s) with the widest swing in pitch.

A story's words never change from night to night, so each is read ONCE, on a runner, and the readings live in the repo
(studio/voices/bank/<pack>.ogg + .json, ~6 KB a second); a render only looks them up (voice.perform). A story that is not in the
bank yet is read live when Chatterbox is installed (CQ_NARRATOR = its own virtualenv's python), and by Kokoro when it is not.

    python studio/narrator.py --packs                      every pack and how many of its paragraphs are not in the bank
    python studio/narrator.py --missing                    the packs that need reading (what a runner should do)
    CQ_NARRATOR's python: narrator.py --read PACK OUTDIR    reads what is missing; writes OUTDIR/PACK.ogg + .json (copy to the bank)
    CQ_NARRATOR's python: narrator.py --read-all OUTDIR SECONDS  every unread pack, until the time is up
    CQ_NARRATOR's python: narrator.py --check DIR [PACK...]      listens to the finished files again: words, pace, holes, level
    CQ_NARRATOR's python: narrator.py --jobs JOBS.json      voice.perform's live path

VOICES. The narrator is Chatterbox's own stock voice. Everybody else is INVENTED: a reference clip in studio/voices/ref made by
averaging two or three of Kokoro's stock voices and shifting the result (REFS, make_refs), so it is nobody's voice, stock or real.
Never put a recording of a person in ref/."""
import difflib, hashlib, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
BANK, REF = os.path.join(HERE, 'voices', 'bank'), os.path.join(HERE, 'voices', 'ref')

# ex: Chatterbox's exaggeration per take, cfg: how closely it keeps the reference's pace; pace: words a second we want
TELL = dict(ex=(.6, .75, .7, .85), cfg=(.4, .35, .3, .35), pace=3.7)
VOICES = {
    'narrator': dict(TELL),                                                          # the stock voice: the storyteller, and Red
    'blue': dict(TELL, ref='blue', ex=(.55, .7, .6, .8), pace=3.3),                  # drier, lower, slower than Red
    'kid': dict(TELL, ref='kid', pace=3.4), 'woman': dict(TELL, ref='woman', pace=3.4),
    'suit': dict(TELL, ref='suit', ex=(.4, .5, .45, .6), pace=2.9), 'elder': dict(TELL, ref='elder', ex=(.55, .7, .65, .8), pace=2.9),
    # the spirits: unhurried, close, sure of themselves; the being's own treatment (spirit_video.SPIRIT_FX) goes on top
    'deep': dict(ref='deep', ex=(.5, .65, .6, .75), cfg=(.35, .3, .3, .35), pace=2.7), 'hush': dict(ref='hush', ex=(.5, .65, .6, .75), cfg=(.35, .3, .3, .35), pace=2.7),
    'reed': dict(ref='reed', ex=(.6, .75, .7, .85), cfg=(.35, .3, .3, .35), pace=3.0), 'glass': dict(ref='glass', ex=(.55, .7, .65, .8), cfg=(.35, .3, .3, .35), pace=2.9)}
SPIRITS = ('deep', 'hush', 'reed', 'glass')
# name -> (Kokoro voices averaged, speed, semitones)
REFS = {'blue': ('am_eric,am_michael', 1.0, -.6), 'kid': ('am_puck,af_sky,am_liam', 1.05, 1.6), 'woman': ('af_sarah,af_bella,bf_emma', 1.0, -.5),
        'suit': ('am_onyx,am_echo', .92, -1.2), 'elder': ('bm_george,am_michael,bm_lewis', .9, -.4), 'deep': ('bm_lewis,am_onyx,bm_fable', .86, -1.6),
        'hush': ('af_nicole,bf_emma,af_heart', .9, -.8), 'reed': ('bm_fable,am_fenrir,bf_isabella', .95, 1.0), 'glass': ('af_aoede,bf_isabella,af_sky', .92, .8)}
REF_TEXT = ("Oh, you noticed! Good. Nobody ever looks up, do they? I have been standing here the whole time, waiting for one of you to ask me the obvious question. "
            "So go on. Ask me. What is the worst thing that could happen?")
BREATH = 42                                         # words: the longest paragraph read in one go (past ~50 Chatterbox starts to wander)
SEED = int(os.environ.get('CQ_NARRATOR_SEED') or 0)      # another number = other takes of the same words (a reading that --check turned down)
QUICK = os.environ.get('CQ_NARRATOR_QUICK')              # a backlog: one take is enough when it is heard perfectly, at the right pace, and alive
TAKES, GOOD = 4, .97                                # up to this many takes; a take heard this well, brisk and alive ends the search after two


def clean(text): return re.sub(r'\s+', ' ', text.replace('*', '')).strip()


def key(who, text): return hashlib.sha1(('%s|%s' % (who, clean(text))).encode()).hexdigest()[:12]


def paragraphs(lines, breath=BREATH):
    """[(who, text)] -> [(who, [line numbers])]: what one voice says in a row is one breath, up to `breath` words."""
    out = []
    for i, (who, text) in enumerate(lines):
        n = len(clean(text).split())
        if out and out[-1][0] == who and out[-1][2] + n <= breath: out[-1][1].append(i); out[-1][2] += n
        else: out.append([who, [i], n])
    return [(w, ks) for w, ks, _n in out]


# ---- what the recogniser heard -> the written words' times --------------------------------------------------------
_ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
_TENS = 'zero ten twenty thirty forty fifty sixty seventy eighty ninety'.split()


def number(n):
    """212 -> 'two hundred twelve'."""
    if n < 20: return _ONES[n]
    if n < 100: return _TENS[n // 10] + ('' if n % 10 == 0 else ' ' + _ONES[n % 10])
    if n < 1000: return _ONES[n // 100] + ' hundred' + ('' if n % 100 == 0 else ' ' + number(n % 100))
    if n < 10 ** 6: return number(n // 1000) + ' thousand' + ('' if n % 1000 == 0 else ' ' + number(n % 1000))
    return str(n)


def year(n):
    if n % 1000 == 0: return number(n)
    if 2000 < n < 2010: return 'two thousand ' + _ONES[n - 2000]
    return number(n // 100) + (' hundred' if n % 100 == 0 else ' oh ' + _ONES[n % 100] if n % 100 < 10 else ' ' + number(n % 100))


def aloud(text):
    """What the reader is given: digits as words. Chatterbox reads "9:30" as "nine thousand thirty" (2026-12-23, the mind explainers' clocks).
    The bank's key, the captions and the script keep the digits."""
    t = re.sub(r'(?<=\d)\s*([ap])(?:\s?\.\s?m\b\.?|m\b)', lambda m: ' ' + m[1].upper() + 'M', text, flags=re.I)
    t = re.sub(r'\b(\d{1,2}):(\d\d)\b', lambda m: number(int(m[1])) + (" o'clock" if m[2] == '00' else ' oh ' + number(int(m[2])) if m[2][0] == '0' else ' ' + number(int(m[2]))), t)
    t = re.sub(r'\b(1[6-9]|20)(\d0)s\b', lambda m: (number(int(m[1])) + ' ' + (number(int(m[2])) if m[2] != '00' else 'hundred')).rstrip('y') + ('ies' if m[2] not in ('00', '10') else 's'), t)
    t = re.sub(r'\b(1[6-9]\d\d|20\d\d)\b(?!,\d)', lambda m: year(int(m[1])), t)
    t = re.sub(r'\b(\d{1,3}(?:,\d{3})+|\d+)(%?)(?![\d:])', lambda m: number(int(m[1].replace(',', ''))) + (' percent' if m[2] else ''), t)
    return re.sub(r'\s+', ' ', t).strip()


def bare(w): return re.sub(r'[^a-z]', '', aloud(w).lower())


def spelled(words): return re.sub('^a(?=hundred|thousand)', '', bare(' '.join(words)).replace('colour', 'color').replace('flavour', 'flavor').replace('hertz', 'hz').replace('ahundred', 'hundred').replace('onehundred', 'hundred').replace('athousand', 'thousand').replace('onethousand', 'thousand').replace('hundredand', 'hundred'))


def fit(text, heard):
    """The written words with times, from what was heard [(word, start, end)]: letters are matched one by one, so 'thirty' takes
    the time of '30' and a word heard as two still lands; a word nobody heard is laid between its neighbours."""
    src = clean(text).split()
    if not heard: return []
    a, own = '', []
    for i, w in enumerate(src): b = bare(w); a += b; own += [i] * len(b)
    h, at = '', []
    for w, s, e in heard:
        b = bare(w); h += b; at += [(s + (e - s) * j / max(1, len(b)), s + (e - s) * (j + 1) / max(1, len(b))) for j in range(len(b))]
    t = [None] * len(src)
    for i, j, n in difflib.SequenceMatcher(None, a, h, autojunk=False).get_matching_blocks():
        for q in range(n):
            k = own[i + q]; s, e = at[j + q]; t[k] = (min(t[k][0], s), max(t[k][1], e)) if t[k] else (s, e)
    end = heard[-1][2]; out = []
    for k, w in enumerate(src):
        if t[k] is None:
            a0 = out[-1][2] if out else heard[0][1]; nx = next((q for q in range(k + 1, len(src)) if t[q]), None); b0 = t[nx][0] if nx is not None else end
            t[k] = (a0, max(a0 + .04, a0 + (b0 - a0) / ((nx if nx is not None else len(src)) - k)))
        s = max(t[k][0], out[-1][1] + .02 if out else 0); out.append((w, round(s, 3), round(max(t[k][1], s + .04), 3)))
    return out


def alike(text, heard):
    """0..1: how much of the script a recogniser heard. It writes "nine thirty" as 930 or 9.30: read as a clock too, the better of the two counts."""
    clock = re.sub(r'\b(\d{1,2})\s?\.?(\d[1-9]|[1-5]0)(?=\s?[ap]\.?m|\b)', r'\1:\2', heard); a = spelled(text.split())
    return max(difflib.SequenceMatcher(None, a, spelled(h.split()), autojunk=False).ratio() for h in (heard, clock))


# ---- the packs: every story's lines -------------------------------------------------------------------------------
def packs():
    """{pack: [(voice, text)]}: every story the voiced pages can tell."""
    sys.path[:0] = [HERE]
    import blox_video as X, spirit_video as V
    from spirit import scripts as S
    out = {'blox-' + k: X.lines_of(k) for k in X.STORIES}
    out.update({'spirit-' + k: V.lines_of(k) for k in S.SCRIPTS if S.weights([k])[0]})
    sys.path[:0] = [os.path.join(HERE, 'animkit')]
    import specs, moment_video as MV, mind_video as MD
    out.update({'trip-' + p['name']: MV.lines_of(p['beats']) for pl in specs.TRIP_PLOTS.values() for p in pl})
    out.update({'mind-' + k: MD.lines_of(k) for k in MD.S.TOPICS})
    return out


def load(pack, bank=BANK):
    try:
        with open(os.path.join(bank, pack + '.json'), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {'takes': {}}


def missing(pack, lines):
    have = load(pack)['takes']
    return [(w, ks) for w, ks in paragraphs(lines) if key(w, ' '.join(lines[k][1] for k in ks)) not in have]


# ---- the reader (runs in its own virtualenv: chatterbox-tts, faster-whisper, librosa) -----------------------------
_M = {}


def models():
    if not _M:
        import torch
        torch.set_num_threads(os.cpu_count() or 4)
        from chatterbox.tts import ChatterboxTTS
        from faster_whisper import WhisperModel
        _M['tts'] = ChatterboxTTS.from_pretrained('cpu'); _M['stock'] = _M['tts'].conds
        _M['asr'] = WhisperModel('small.en', compute_type='int8'); _M['conds'] = {}
    return _M['tts'], _M['asr']


def conds(m, who):
    v = VOICES[who]
    if not v.get('ref'): m.conds = _M['stock']; return
    if who not in _M['conds']: m.prepare_conditionals(os.path.join(REF, v['ref'] + '.flac'), exaggeration=v['ex'][0]); _M['conds'][who] = m.conds
    m.conds = _M['conds'][who]


def tidy(y, sr, heard):
    """The take without its silence, and without what comes after the last word (Chatterbox likes to add a sigh or a syllable)."""
    import numpy as np
    k = np.nonzero(np.abs(y) > .012)[0]
    if not len(k): return y, 0.0
    a, b = max(0, k[0] - int(.03 * sr)), k[-1] + int(.12 * sr)
    if heard:
        e = int((heard[-1][2] + .12) * sr); w = int(.05 * sr)
        while e + w < b and np.sqrt(np.mean(y[e:e + w] ** 2)) > .010 and e < (heard[-1][2] + .6) * sr: e += w
        b = min(b, e + w)
    y = y[a:b].copy(); n = min(len(y), int(.03 * sr)); y[-n:] *= np.linspace(1, 0, n, dtype='float32')
    return y, a / sr


def pitch(y, sr):
    import librosa, numpy as np
    f, _v, _p = librosa.pyin(librosa.resample(y, orig_sr=sr, target_sr=16000), fmin=60, fmax=400, sr=16000); f = f[np.isfinite(f)]
    return [int(np.percentile(f, p)) for p in (10, 50, 90)] if len(f) else [0, 0, 0]


def read(who, text, deadline=None, log=print):
    """-> (samples, sample rate, [(written word, start, end)], notes) of the best take. None when time is up before one is done."""
    import numpy as np, torch
    m, asr = models(); v = VOICES[who]; text = clean(text); n = len(text.split()); best = None; conds(m, who); t0 = time.time(); one = 0
    for k in range(TAKES + (2 if n <= 3 else 0)):
        if best and deadline and time.time() + one > deadline: break
        torch.manual_seed(7 + SEED + 100 * k + int(key(who, text)[:4], 16)); t1 = time.time()
        y = np.asarray(m.generate(aloud(text), exaggeration=v['ex'][k % 4], cfg_weight=v['cfg'][k % 4], temperature=.8).squeeze(), 'float32').reshape(-1); sr = m.sr
        import librosa
        heard = [(x.word.strip(), float(x.start), float(x.end)) for s in asr.transcribe(librosa.resample(y, orig_sr=sr, target_sr=16000), word_timestamps=True, language='en', condition_on_previous_text=False)[0] for x in s.words]
        y, cut = tidy(y, sr, heard); heard = [(w, max(0, s - cut), max(.03, min(e - cut, len(y) / sr))) for w, s, e in heard]
        ok = alike(text, ' '.join(h[0] for h in heard)); rate = n / (len(y) / sr); p = pitch(y, sr)
        swing = min(1.2, float(np.log2(p[2] / p[0]))) if p[0] else 0; off = abs(rate - v['pace']) if n > 5 else max(0, len(y) / sr - .5 * n - .6)
        sc = 6 * ok - .5 * off + .7 * swing; one = time.time() - t1
        log('   %s %d  heard %.2f  %.2f words/s  pitch %s  = %.2f  (%d s)  %s' % (who, k, ok, rate, p, sc, one, ' '.join(h[0] for h in heard)))
        if best is None or sc > best[0]: best = (sc, y, heard, dict(take=k, heard=round(ok, 3), rate=round(rate, 2), pitch=p, score=round(sc, 2)))
        if QUICK and k == 0 and n > 5 and ok >= .985 and sc >= (6.1 if who in SPIRITS else 6.4): break
        if QUICK and k >= 2 and best[3]['heard'] >= .99: break
        if k >= 1 and best[3]['heard'] >= GOOD and best[0] >= (5.85 if who in SPIRITS else 6.2): break         # the spirits are calm: less swing is right for them
        if deadline and time.time() + one > deadline: break
    return best[1], m.sr, fit(text, best[2]), best[3]


def read_pack(pack, out, lines=None):
    """Every paragraph of the pack that the bank does not have, after the ones it has, in one ogg (opus)."""
    import numpy as np, soundfile as sf
    lines = lines or packs()[pack]; old = load(pack); os.makedirs(out, exist_ok=True); parts, takes, at, sr = [], {}, 0.0, 24000
    for who, ks in paragraphs(lines):
        text = clean(' '.join(lines[k][1] for k in ks)); q = key(who, text)
        if q in takes: continue
        if q in old['takes']:
            o = old['takes'][q]; raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(BANK, pack + '.ogg'), '-ss', '%.3f' % o['at'], '-t', '%.3f' % o['dur'], '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
            y, rec = np.frombuffer(raw, 'float32'), {k: o[k] for k in o if k != 'at'}
        else:
            y, sr, words, notes = read(who, text, log=lambda s: print(s, flush=True)); rec = dict(who=who, text=text, words=words, **notes, **({'seed': SEED} if SEED else {}), **({'aloud': 1} if aloud(text) != text else {}))
        y = np.concatenate([y, np.zeros(int(.25 * sr), 'float32')]); rec.update(at=round(at, 3), dur=round(len(y) / sr - .25, 3)); takes[q] = rec; parts.append(y); at += len(y) / sr
    wav = os.path.join(out, pack + '.wav'); sf.write(wav, np.concatenate(parts), sr)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-c:a', 'libopus', '-b:a', '48k', '-ac', '1', os.path.join(out, pack + '.ogg')], check=True); os.remove(wav)
    json.dump({'takes': takes}, open(os.path.join(out, pack + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('%s: %d paragraphs, %.0f s, worst heard %.2f' % (pack, len(takes), at, min(t['heard'] for t in takes.values())), flush=True)


ORDER = ('trip-', 'blox-', 'spirit-', 'mind-')


def read_all(out, seconds):
    """Every unread pack, the short ones people see most first, until the time is up (a pack is only begun if it should fit)."""
    end = time.time() + seconds; every = packs(); per = 3.5; spent = words = 0
    todo = sorted((p for p, ls in every.items() if missing(p, ls)), key=lambda p: [p.startswith(o) for o in ORDER].index(True))
    models()
    for p in todo:
        n = sum(len(clean(every[p][k][1]).split()) for _w, ks in missing(p, every[p]) for k in ks)
        if time.time() + n * per > end: continue
        t = time.time(); read_pack(p, out, every[p]); spent += time.time() - t; words += n; per = max(2.0, 1.15 * spent / words)
        print('   %.1f s a word, %d s left' % (spent / words, end - time.time()), flush=True)


def silences(y, sr, floor=.006, win=.02):
    """The longest stretch below `floor` inside a take, in seconds."""
    import numpy as np
    w = int(win * sr); q = np.array([np.sqrt(np.mean(y[i:i + w] ** 2)) for i in range(0, len(y) - w, w)]) < floor; best = run = 0
    for x in q: run = run + 1 if x else 0; best = max(best, run)
    return best * win


def check(folder, names=(), model='medium.en'):
    """Listen again, to the finished files, with a bigger recogniser than the one that chose the take: what it hears, seconds a word, the
    longest hole, the level. One line a paragraph; BAD in front of what needs reading again (CQ_NARRATOR_SEED) or an ear."""
    import numpy as np, librosa
    from faster_whisper import WhisperModel
    asr = WhisperModel(model, compute_type='int8'); bad = 0
    for pack in names or sorted(f[:-5] for f in os.listdir(folder) if f.endswith('.json')):
        for q, t in load(pack, folder)['takes'].items():
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(folder, pack + '.ogg'), '-ss', '%.3f' % t['at'], '-t', '%.3f' % t['dur'], '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
            y = np.frombuffer(raw, 'float32'); said = ' '.join(x.text.strip() for x in asr.transcribe(y, language='en', condition_on_previous_text=False)[0]); n = len(t['text'].split())
            ok = alike(t['text'], said); spw = len(y) / 16000 / n; hole = silences(y, 16000)
            loud = y[np.abs(y) > .01]; db = 20 * np.log10(np.sqrt(np.mean(loud ** 2)) + 1e-9) if len(loud) else -99; clip = float((np.abs(y) > .97).mean()) if len(y) else 0      # (a peak over 1 alone is the codec's overshoot)
            why = [w for w, c in (('words', ok < (.93 if n > 5 else .8)), ('slow', spw > (.5 if n > 8 else .5 + 1.2 / n)), ('fast', n > 5 and spw < .17), ('hole', hole > 1.0), ('quiet', db < -30), ('loud', db > -9), ('clipped', clip > .0005)) if c]; bad += bool(why)
            print('%s %-18s %s %-8s n %2d  heard %.2f  %.2f s/word  hole %.2f  %5.1f dB  %s%s' % ('BAD' if why else ' ok', pack, q, t['who'], n, ok, spw, hole, db, ','.join(why), ('  | ' + t['text'] + '  | ' + said) if ok < .985 else ''), flush=True)
    print('%d to look at' % bad)


def jobs(path):
    """voice.perform's live path: [{who, text, wav}] with `deadline` (seconds from now) -> each wav, and words + notes in wav.json."""
    import soundfile as sf
    d = json.load(open(path)); end = time.time() + d['seconds']; models()
    for j in d['jobs']:
        if time.time() > end: sys.exit(4)                                      # what was not read stays unread: the caller falls back for the whole story
        y, sr, words, notes = read(j['who'], j['text'], end, log=lambda s: print(s, flush=True))
        sf.write(j['wav'], y, sr); json.dump(dict(words=words, dur=round(len(y) / sr, 3), **notes), open(j['wav'] + '.json', 'w'))


def make_refs(out=REF):
    """The invented voices' reference clips (needs Kokoro; run once, the clips are in the repo)."""
    sys.path[:0] = [HERE]
    import voice
    os.makedirs(out, exist_ok=True)
    for name, (mix, speed, st) in REFS.items():
        w, d, _ = voice.speak(REF_TEXT, voice=mix, speed=speed); r = 2 ** (st / 12)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-af', 'asetrate=%d,aresample=24000,atempo=%.4f' % (24000 * r, 1 / r), '-t', '10.4', '-c:a', 'flac', '-sample_fmt', 's16', os.path.join(out, name + '.flac')], check=True)
        print(name, mix, '%.1f s' % d, flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--refs': make_refs(*a[1:])
    elif a[0] == '--jobs': jobs(a[1])
    elif a[0] == '--read': read_pack(a[1], a[2])
    elif a[0] == '--read-all': read_all(a[1], float(a[2]))
    elif a[0] == '--check': check(a[1], a[2:])
    else:
        for p, ls in packs().items():
            n = len(missing(p, ls))
            if a[0] == '--packs': print('%-24s %2d of %2d paragraphs to read, %3d words' % (p, n, len(paragraphs(ls)), sum(len(clean(t).split()) for _w, t in ls)))
            elif n: print(p)
