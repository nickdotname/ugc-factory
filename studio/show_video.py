#!/usr/bin/env python3
"""Style `show` (@the.loose.change): one episode of the 30-day story (studio/show/episodes.py) as a comic that moves.

    python studio/show_video.py SONG_DIR DAY OUT.mp4 --voices DIR [--n 312] [--frames auto --sheet OUT.png]

DIR holds the lines already spoken (<name>.json: who, text, wav, dur, heard words with times). The song runs the whole way
under it, singer out and low while they talk, and comes up in full, with its words on screen, when the band plays. The
page is build_show.py on the skit engine. --n: @close__quarters' real follower count that day."""
import difflib, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, soundfile as sf
import pagetake as PT, voice as VO
from show import episodes as EP
if '--book' in sys.argv:          # another set of stories told with the same kit: studio/<book>/episodes.py
    import importlib; EP = importlib.import_module(sys.argv[sys.argv.index('--book') + 1] + '.episodes')
from receipt_video import sung_words
import sync_check as SC

GAP, DAY = .13, 0
SK = os.path.join(HERE, 'animkit', 'skills'); BUILD = os.path.join(SK, 'clay', 'build_clay.py')
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def shot(x, t0, t1, n):
    s = dict(t0=round(t0, 3), t1=round(t1, 3), cam=x.get('cam', 'two'), text=''); c = x.get('cast') or {}
    s['cast'] = {k: list(v[1:]) for k, v in c.items()}; s.update({k: v[0] for k, v in c.items()})
    for k in ('set', 'look', 'go', 'move', 'paddle', 'mic', 'wear', 'sing', 'rally', 'snow', 'boat', 'broom', 'gown', 'mk', 'tilt', 'car', 'win', 'cof', 'cofz', 'open', 'splat', 'dogs', 'cash', 'lit', 'bq', 'eyes', 'foc', 'fit', 'stache', 'clip', 'size', 'yak', 'crew', 'water', 'wk', 'blow', 'broke', 'shake', 'dial', 'steam', 'jet', 'pk', 'therm', 'fine'):
        if k in x: s[k] = x[k]
    if 'prop' in x: s['prop'] = fill(x['prop'], n)
    return s


clean = lambda w: re.sub(r'(?i)\b(f|b|s)(uck|itch|hit)', lambda m: m[1] + '*' * len(m[2]), w)          # a swear is sung whole and printed f***
KEY = lambda w: re.sub(r"[^a-z0-9']", '', w.lower())


def facts(n): return {'{n}': n, '{m}': was(n)}


def fill(s, n):
    for k, v in facts(n).items() if isinstance(s, str) else (): s = s.replace(k, format(v, ','))
    return s


def was(n): return EP.WAS.get(DAY, n - 1)


def say(s, n):
    """What the narrator reads: numbers as words."""
    for k, v in facts(n).items(): s = s.replace(k, words_of(v))
    return s


def words_of(n):
    ones = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(); tens = '- - twenty thirty forty fifty sixty seventy eighty ninety'.split()
    if n < 20: return ones[n]
    if n < 100: return tens[n // 10] + ('-' + ones[n % 10] if n % 10 else '')
    if n < 1000: return ones[n // 100] + ' hundred' + (' and ' + words_of(n % 100) if n % 100 else '')
    return words_of(n // 1000) + ' thousand' + (' ' + words_of(n % 1000) if n % 1000 else '')


def still(y, sr, end, word):
    """The quietest instant between one line's last sound and the middle of the next line's first WORD: a recogniser often hears that word start too early."""
    lo, hi = end - .02, max(end + .06, (word[1] + word[2]) / 2); ts = np.arange(lo, hi, .01); h = int(.02 * sr)
    return float(ts[int(np.argmin([np.mean(np.square(y[max(int(t * sr) - h, 0):int(t * sr) + h])) for t in ts]))])


def on_words(lines, heard, dur):
    """Each written word's (start, end) in the paragraph's recording, from what a recogniser heard; gaps are filled by length."""
    W = [w for l in lines for w in l.replace('-', ' ').split()]; a = [KEY(w) for w in W]; b = [KEY(h[0]) for h in heard]; T = [None] * len(W)
    for q in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(q.size): T[q.a + k] = (heard[q.b + k][1], heard[q.b + k][2])
    i = 0
    while i < len(W):
        if T[i]: i += 1; continue
        j = i
        while j < len(W) and T[j] is None: j += 1
        t0, t1 = (T[i - 1][1] if i else 0.0), (T[j][0] if j < len(W) else dur); L = [len(x) + 1 for x in a[i:j]]; c = 0
        for k in range(i, j): T[k] = (t0 + (t1 - t0) * c / sum(L), t0 + (t1 - t0) * (c + L[k - i]) / sum(L)); c += L[k - i]
        i = j
    out, i = [], 0
    for l in lines: m = len(l.replace('-', ' ').split()); out.append([(W[k],) + T[k] for k in range(i, i + m)]); i += m
    return out


def phrase_rows(W, end):
    """Two or three words at a time, a new one at every stop."""
    out, cur = [], []
    for i, (w, a, b) in enumerate(W):
        cur.append((w, a, b)); nxt = W[i + 1][0] if i + 1 < len(W) else ''
        if w[-1] in '.,?!' or len(cur) == 3 or len(' '.join(x[0] for x in cur) + ' ' + nxt) > 17 or not nxt: out.append(cur); cur = []
    if len(out) > 1 and len(out[-1]) == 1 and len(out[-1][0][0]) < 5 and out[-2][-1][0][-1] not in '.,?!': out[-1] = [out[-2].pop()] + out[-1]
    rows = [dict(text=' '.join(x[0] for x in c).rstrip('.,'), t0=round(c[0][1], 3)) for c in out if c]
    for r, q in zip(rows, rows[1:]): r['t1'] = q['t0']
    rows[-1]['t1'] = round(end, 3); return rows


def open_(path, text):
    with open(path, 'w', encoding='utf-8') as f: f.write(text)


PARTS = int(os.environ.get('CQ_PARTS', 4))      # more, smaller parts need less room: a frame waiting to be encoded is about 8 MB on disk


def draw_part(sp, k, tmp):
    """Part k of PARTS of the picture, every frame counted. 2026-12-24: the renderer tore three frames of day 3 and said nothing; so
    each stretch is checked (all its frames there, no frame torn black at the bottom)."""
    F = round(sp['dur'] * 30); return stretch(sp, F * k // PARTS, F * (k + 1) // PARTS, tmp)


def stretch(sp, f0, f1, tmp, again=2):
    """Frames f0 to f1 as a video. The runner tore the same three frames at every try, and another cut did not: so what is not whole is drawn
    again as two halves, not once more."""
    raw, out, sj = (os.path.join(tmp, 'f%d-%d.%s' % (f0, f1, e)) for e in ('raw.mp4', 'mp4', 'json'))
    open_(sj, json.dumps(dict(sp, out=raw, span=(f1 - f0) / 30, **{'from': f0 / 30}), ensure_ascii=False))
    rr = subprocess.run([sys.executable, BUILD, sj], env=PT.chrome_env(), capture_output=True, text=True); why = 'nothing drawn: ' + rr.stdout[-900:] + rr.stderr[-900:]
    if os.path.exists(raw):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-frames:v', str(f1 - f0), '-an', '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', '30', out], check=True)
        os.remove(raw); why = faults(out, f1 - f0)
    print('frames %d-%d: %s' % (f0, f1, why or 'whole'), flush=True)
    if not why: return out
    if not again and mend(out): print('frames %d-%d: the torn pose is held over' % (f0, f1), flush=True); return out
    if not again: sys.exit('frames %d-%d could not be drawn whole' % (f0, f1))
    m = (f0 + f1) // 2; return join([stretch(sp, f0, m, tmp, again - 1), stretch(sp, m, f1, tmp, again - 1)], out)


def torn(path):
    """The numbers of the frames that are black at the bottom, and how many frames there are. The darkest set is #0d0e12."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', 'crop=iw:16:0:ih-16,scale=32:1:flags=area,format=gray', '-f', 'rawvideo', '-'], capture_output=True, check=True)
    low = np.frombuffer(r.stdout, 'uint8').reshape(-1, 32).max(1); return np.nonzero(low < 6)[0].tolist(), len(low)


def mend(path):
    """The runner tears the same pose at every try (day 3: frames 1715-1717, day 4: 1296-1297). When that is all that is wrong, the pose
    beside it is held for those frames, a tenth of a second at most, which clay that moves in steps does not show."""
    bad, n = torn(path)
    if not bad or len(bad) > 3 or bad[-1] - bad[0] != len(bad) - 1: return False
    keep = bad[0] - 1 if bad[0] else bad[-1] + 1; tmp = path + '.m.mp4'
    if keep >= n: return False
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-filter_complex', '[0:v]split[a][b];[a][b]freezeframes=first=%d:last=%d:replace=%d' % (bad[0], bad[-1], keep), '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', '30', tmp], check=True)
    os.replace(tmp, path); return torn(path) == ([], n)


def join(ps, out):
    lst = out + '.txt'; open_(lst, ''.join("file '%s'\n" % p for p in ps)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out], check=True); return out


def lead_in(song_dir, song0, dur, tmp, beats):
    """(the song, its stems, where in them the episode starts). When the band's line comes sooner in the song than in the episode, song0 is
    below zero: the missing seconds are taken from later in the song, cut so that the beat goes on through the join. 2026-12-24: without this
    ffmpeg started the song at once, seven seconds early, and the episode lost its last seven."""
    files = dict(master=PT.master_of(song_dir), **(VO.stems_of(song_dir) or {}))
    if song0 >= 0: return files.pop('master'), files or None, song0
    need = -song0; at = next(b - beats[0] for k, b in enumerate(beats) if k % 16 == 0 and b - beats[0] > need + .1); got = {}
    for k, f in files.items():
        y, sr = sf.read(f, always_2d=True); q = int(.012 * sr); a = y[int(round((at - need) * sr)) - q:int(round(at * sr))].copy(); b = y[:int((dur + song0 + 1) * sr)].copy()      # a runs q samples ahead of the start and is cut there
        a = a[q:]; r = np.linspace(0, 1, q)[:, None]; a[-q:] *= 1 - r; b[:q] *= r; got[k] = os.path.join(tmp, 'lead_%s.wav' % k); sf.write(got[k], np.concatenate([a, b]), sr)
    return got.pop('master'), got or None, 0.0


def faults(path, want):
    """What is wrong with a drawn part, or ''. The darkest set is #0d0e12, so a bottom edge of pure black is a torn frame."""
    bad, n = torn(path); return '%d of %d frames' % (n, want) if n != want else 'torn frames %s' % bad[:8] if bad else ''


def main():
    global DAY
    song_dir, day, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); ep = EP.E[day]; n = int(arg('--n', '312')); vdir = arg('--voices'); speed = float(arg('--speed', '1')); DAY = day
    if '--script' in sys.argv: json.dump([[say(l, n) for l, _ in para] for para in ep if para[0] != 'song'], open(out, 'w'), indent=1); print(out); return
    V = {' '.join(v['lines']): v for v in json.load(open(os.path.join(vdir, 'read.json')))}          # by its words, so a line can be cut into two shots after it is read
    M = {m['id']: m for m in json.load(open(os.path.join(HERE, 'punchlines.json'), encoding='utf-8'))['moments']}; tmp = tempfile.mkdtemp(prefix='show-')
    t, shots, lines, stamps, wavs, hit, sung, send, song0, votes, count = .0, [], [], [], [], None, [], 0, 0, {}, [[-1, was(n)]]; debt, sfx = [], []
    for pi, para in enumerate(ep):
        if para[0] == 'song':
            ms = [M[i] for i in para[1]]; hit = t; song0 = ms[0]['hit'] - t; until = para[3] if len(para) > 3 else None; send = (until or ms[-1]['t_end'] + 1.3) - song0; x = para[2]          # until: the song runs on to this second of it, the words after the moment on screen too
            X = x if isinstance(x, list) else [(0, x)]          # one shot, or several, each from so many seconds after the first word
            for (a, y), b in zip(X, [q[0] for q in X[1:]] + [None]): shots.append(shot(y, t + a, send if b is None else t + b, n)); sfx += [(fx[0], round(t + a + fx[1], 3), *fx[2:]) for fx in y.get('sfx', [])]
            for m in ms + ([None] if until else []):
                row = []
                for w, a in sung_words(song_dir, m) if m else [(w, a) for _, l in SC.load_lines(song_dir) for w, a in l if ms[-1]['t_end'] <= a < until - .1]:
                    if row and (len(' '.join(q for q, _ in row)) + 1 + len(w) > 22 or len(row) == 5): sung.append(row); row = []
                    row.append([clean(w.strip(',.;:"')), round(a - song0, 3)])
                if row and len(row) == 1 and sung: sung[-1] += row          # one word never stands alone
                elif row: sung.append(row)
            t = send + .1; continue
        L = [say(l, n) for l, _ in para]; v = V[' '.join(L)]; y, sr = sf.read(os.path.join(vdir, v['wav'])); y = y if y.ndim == 1 else y.mean(1); T = on_words(L, v['heard'], len(y) / sr)
        cuts = [0.0] + [still(y, sr, p[-1][2], q[0]) if x.get('hold') else (p[-1][2] + q[0][1]) / 2 for (_l, x), p, q in zip(para, T, T[1:])] + [len(y) / sr]
        for k, ((_l, x), W) in enumerate(zip(para, T)):              # the reading stays whole; it is only opened up where a line asks for a silence
            a, b = cuts[k], cuts[k + 1]; f = os.path.join(tmp, '%d_%d.wav' % (pi, k)); piece = y[int(a * sr):int(b * sr)].copy(); q = int(.006 * sr); piece[:q] *= np.linspace(0, 1, q); piece[-q:] *= np.linspace(1, 0, q); sf.write(f, piece, sr)
            d = len(piece) / sr; end = t + d + x.get('hold', 0) + (.16 if k == len(T) - 1 else 0); at = [(w, round(t + max(p - a, 0), 3), round(t + r - a, 3)) for w, p, r in W]; wavs.append((f, t, d)); lines.append(dict(who='nar', t0=round(t, 3), t1=round(t + d, 3), env=[], phrases=phrase_rows(at, end)))
            when = lambda c: at[0][1] if c == 0 else t + c if not isinstance(c, str) else ([q[1] for q in at if KEY(q[0]) == KEY(say(c.split('#')[0], n).split()[0])][int((c + '#1').split('#')[1]) - 1:] or [t])[0]      # 'twelve#2': the second time it is said
            s = shot(x, t, end, n); s['cues'] = [round(when(c), 3) for c in x.get('cues', [])]
            if 'dm' in x: s['dm'] = [dict(by=by, text=txt, t0=round(when(c) - .06, 3), dots=txt == '...') for by, txt, c in x['dm']]
            if 'bub' in x: s['bub'] = [dict(text=fill(tx, n), t0=round(when(c), 3), x=bx, y=by, **({'tail': r[0]} if r else {})) for tx, c, bx, by, *r in x['bub']]
            if 'debt' in x: debt.append([round(when(x['debt'][1]), 3), x['debt'][0], *x['debt'][2:]])
            for fx in x.get('sfx', []): sfx.append((fx[0], round(when(fx[1]) if isinstance(fx[1], str) else t + fx[1], 3), *fx[2:]))
            shots.append(s)
            if 'stamp' in x: stamps.append(dict(text=fill(x['stamp'][0], n), color=x['stamp'][1], t0=0.0 if x['stamp'][2] == 0 else round(when(x['stamp'][2]) - .04, 3), t1=round(end, 3)))
            if 'count' in x: count.append([round(when(x['count']), 3), n])
            if 'vote' in x: votes[x['vote']] = round(t + .1, 3)
            t = end
    song = PT.song_of(song_dir); dur = round(t, 3); beats = [round(b - song0, 3) for b in song['beat_times'] if -4 <= b - song0 < dur + 1]; step = np.median(np.diff(song['beat_times'][:32]))
    while beats and beats[0] > 0: beats.insert(0, round(beats[0] - step, 3))          # the lead-in has beats too
    import segno
    qr = [''.join('1' if c else '0' for c in r) for r in segno.make('https://closequarters.vip', error='m', micro=False).matrix]
    sp = dict(beats=beats, shots=shots, sung=sung, sungEnd=send, hit=hit or 0, dur=dur, title=song['title'], seed=7, qr=qr, credit='\u266a %s / close quarters' % song['title'].lower(),
              show=dict(day=day, left=EP.DAYS + 1 - day, n=n, goal=EP.GOAL, lines=lines, stamps=stamps, count=count, debt=debt, vote=EP.VOTE.get(day), voteT=[votes.get('ask', votes.get('A')), votes.get('B', 1e9), votes['how']] if 'how' in votes else None, **getattr(EP, 'SHOW', {}).get(day, {})), scale=float(os.environ.get('CQ_TAKE_SCALE', '.75')))
    rough = os.environ.get('CQ_ROUGH') or EP.SHOW.get(day, {}).get('rough')      # a rough cut: fewer pixels, to judge the timing
    if rough: sp['rough'] = float(rough)
    vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json'); sp['out'] = vid; json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    print('show: day %d, %.1f s, the band at %.1f-%.1f' % (day, dur, hit or 0, send), flush=True)
    if '--sfx' in sys.argv: json.dump(sfx, open(arg('--sfx'), 'w'))
    if '--frames' in sys.argv:
        a = arg('--frames'); times = [.02] + [(s['t0'] * .35 + s['t1'] * .65) for s in shots] if a == 'auto' else [float(q) for q in a.split(',')]
        rr = subprocess.run([sys.executable, BUILD, sj, '--snap', ','.join('%.3f' % q for q in times)], env=PT.chrome_env(), capture_output=True, text=True); print(rr.stdout[-400:], rr.stderr[-1500:]); snaps = sj[:-5] + '.snaps'
        files = sorted(os.path.join(snaps, f) for f in os.listdir(snaps) if f.endswith('.png')) if os.path.isdir(snaps) else []
        if files: PT.OT.sheet(files, [os.path.basename(f).split('-at-')[-1][:-4] for f in files], arg('--sheet', out[:-4] + '.png'))
        return
    if '--part' in sys.argv: shutil.copy(draw_part(sp, int(arg('--part')), tmp), out); shutil.rmtree(tmp, ignore_errors=True); return          # 0..PARTS-1: only the picture of that part
    ps = [os.path.join(os.path.abspath(arg('--join')), 'part%d.mp4' % k) for k in range(PARTS)] if '--join' in sys.argv else [draw_part(sp, k, tmp) for k in range(PARTS)]
    join(ps, vid)
    why = faults(vid, round(dur * 30))
    if why: sys.exit('the joined picture is not whole: ' + why)
    clip, mix = os.path.join(tmp, 's.wav'), os.path.join(tmp, 'm.m4a')
    master, stems, start = lead_in(song_dir, song0, dur, tmp, song['beat_times'])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % start, '-t', '%.3f' % dur, '-i', master, '-af', 'afade=t=out:st=%.2f:d=0.7' % (dur - .7), clip], check=True)
    talk = [(0.0, hit - .12), (send, dur)] if hit else [(0.0, dur)]
    r = subprocess.run(VO.mix_cmd(clip, wavs, mix, -15.0, stems, start, mute=talk, duck=talk), capture_output=True, text=True)
    if r.returncode: sys.exit('mix failed: ' + r.stderr[-600:])
    if sfx:          # the little sounds, under the voice
        import sfx as SX; mix = SX.lay(mix, SX.track(sfx, dur, os.path.join(tmp, 'fx.wav')), os.path.join(tmp, 'mfx.wav'), -14.0)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', mix, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-maxrate', '8M', '-bufsize', '16M', '-pix_fmt', 'yuv420p', '-af', 'volume=5dB,alimiter=limit=0.89:attack=3:release=60:level=disabled,apad', '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', out], check=True)
    # 128k: over that Buffer says it encodes a video again before it hands it on
    why = faults(out, round(dur * 30))          # -shortest cuts to the shorter one: the sound is padded (apad), or a few ms missing at its end cost day 5 its last frame
    if why: os.remove(out); sys.exit('the finished episode is not whole: ' + why)
    json.dump(dict(knobs=dict(day=day), plan=dict(t0=round(song0, 3), t1=round(song0 + dur, 3), n=n)), open(out[:-4] + '.json', 'w')); shutil.rmtree(tmp, ignore_errors=True); print('done', out)


if __name__ == '__main__':
    main()
