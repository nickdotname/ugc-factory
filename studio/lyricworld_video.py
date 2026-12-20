#!/usr/bin/env python3
"""lyricworld (2026-12-19): the song's lyrics BUILT INTO a 3D world, one phrase a shot, cut on the line starts.

    python studio/lyricworld_video.py SONG_DIR SEED OUT.mp4           (CQ_WINDOW="t0,t1": the stretch of the song)
    python studio/lyricworld_video.py SONG_DIR SEED SHEET.png         (a contact sheet: one frame of every staging)
    python studio/lyricworld_video.py SONG_DIR SEED SHEET.png --frames 20,140,250     (those frames)
    CQ_KNOBS='{"open":"neon","palette":"candy"}' forces knobs; CQ_BLOX_SCALE=0.6 draws the 3D picture smaller (faster).

Why: a reel Dylan sent (2026-12-19): a block city where every lyric phrase is part of the scene (lit windows, a neon
sign, a speech bubble, flowers in a field) and the camera is somewhere new on each phrase. The idea is taken, nothing
else: the world is what.if.town's own blox kit (studio/animkit/skills/blox/lyrics.html, three.js through HyperFrames),
our own avatars and fonts, no game's characters, textures or logos.

The words and their times are the song's lines.json read through studio/sync_check.load_lines, the one rule every
lyric renderer follows: a line whose timing is trusted lights word by word as it is sung; a line that is not comes
whole, its phrases spread over the line on the beat grid; words past the vocal stem are dropped. A stretch with no
lyrics (or CQ_LYRICS=none) exits 3: there is nothing to build.

Stagings (never the same one twice running; each has two places in the town, and a line stays where it was built):
windows (lit windows on the night skyline), neon (a sign over a shop), chalk (the town's board), bubble (Red or Blue
says it), street (block letters standing in the road, the camera flying at them), hill (flowers on a hill from above),
stars (written across the night sky), crate (the line lands on a crate). The last shot pulls back over the town at
night with every line still lit, the song's title and the band on a sign over the towers.

The song is the sound, vocals in, no voice-over. The credit is on screen from frame 0."""
import json, os, random, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K

FPS = 30
SKIP = 3                                   # nightly's "no video in this stretch"
STAGINGS = ['windows', 'neon', 'chalk', 'bubble', 'street', 'hill', 'stars', 'crate']
MAXROW = {'windows': 8, 'hill': 8, 'stars': 9, 'street': 8, 'neon': 12, 'chalk': 13, 'bubble': 12, 'crate': 7}   # letters a row
MINDUR = {'crate': 1.1, 'street': 0.95, 'windows': 0.8, 'stars': 0.8, 'hill': 0.8}                             # seconds a staging needs to be read
NIGHT = {'windows', 'neon', 'stars'}
SLOTS = 2
MIN_LEN, MAX_LEN = 18.0, 35.0
FINALE = 3.6                               # the pull-back, at least
LEAD = 0.25                                # the first line is on screen this long before it is sung (frame 0 is a readable line)
CUT = 0.06                                 # a cut lands just ahead of its first word
PHRASE_CHARS, PHRASE_WORDS, PHRASE_SEC = 18, 4, 2.4
MIN_SHOT = 0.8                             # seconds: nothing shorter is a place you can read
PALETTES = {
    'toy':   dict(key='#ffd83b', neon='#ff5fa2', lit='#fff0c2', letters=['#e8483f', '#3f8fe8', '#49b06a', '#f08a3c'], flowers=['#ff6b8b', '#ffffff', '#b78cff', '#ff9d3c']),
    'candy': dict(key='#ff7ac8', neon='#6ff3ff', lit='#eaf6ff', letters=['#7ac6ff', '#b99cff', '#7fe0b0', '#ffb36b'], flowers=['#ffffff', '#8fd0ff', '#ffe27a', '#c9a6ff']),
    'ember': dict(key='#ff7a3c', neon='#ffc23b', lit='#ffe9c9', letters=['#d9442f', '#f2a23a', '#7a5fb0', '#3f9a8a'], flowers=['#ffd23f', '#ffffff', '#ff5a5a', '#ffa64d']),
    'mint':  dict(key='#5dffc0', neon='#fff36d', lit='#f1fff6', letters=['#2fa98c', '#3f8fe8', '#f2b632', '#e86a8a'], flowers=['#ffffff', '#ffe27a', '#ff8fb8', '#8fd0ff']),
}
WEAK = set("""a an the and or but so if of to in on at by for with from up out as is am are was were be been being
i i'm im me my mine you you're your yours he him his she her it it's its we us our they them their this that these those
what who how when where why not no yeah yea oh uh just like gonna wanna got get do don't does did can can't will won't
all some too very really then than there here now""".split())
GLYPHS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'!?-&")


def clean(w):
    """A word as it is built: capitals, no punctuation but an apostrophe inside it."""
    w = w.upper().replace('\u2019', "'")
    w = re.sub(r"^[^A-Z0-9]+|[^A-Z0-9']+$", '', w)
    return ''.join(c for c in w if c in GLYPHS).strip("'") if w else ''


def strong(w):
    b = w.lower()
    return len(b.strip("'")) >= 3 and b not in WEAK


def chars(ws): return sum(len(w[0]) for w in ws) + max(0, len(ws) - 1)


def read_phrases(song_dir, beats, t0, t1):
    """[[start, end, [(word, time)], its line's start]] from t0 on: lines.json through sync_check (trusted lines word by word; the others
    whole, cut into phrases on the beat). Lines that start before t0 are left out; t1 is not a wall (see plan)."""
    import sync_check
    lines = []
    for e, ws in sync_check.load_lines(song_dir):
        ws = [(clean(w), float(t)) for w, t in ws]; ws = [(w, t) for w, t in ws if w]
        if ws and ws[0][1] >= t0 - 0.05: lines.append((float(e), ws))
    out = []
    for i, (e, ws) in enumerate(lines):
        nxt = lines[i + 1][1][0][1] if i + 1 < len(lines) else 1e9
        end = min(nxt, max(e, ws[-1][1] + 0.5))
        whole = len(ws) > 1 and len({t for _, t in ws}) == 1
        groups, cur = [], []
        for w, t in ws:
            if cur and (chars(cur + [(w, t)]) > PHRASE_CHARS or len(cur) >= PHRASE_WORDS or (not whole and (t - cur[-1][1] > 0.7 or t - cur[0][1] > PHRASE_SEC))):
                groups.append(cur); cur = []
            cur.append((w, t))
        groups.append(cur)
        if whole:                                              # nobody stands behind the word times: phrases on the beat, across the line
            a, n = ws[0][1], len(groups); span = max(0.6 * n, min(end, a + 2.2 * n) - a); last = a - 1
            for j, g in enumerate(groups):
                t = a + span * j / n
                if j:
                    near = min(beats, key=lambda b: abs(b - t)) if beats else t
                    if abs(near - t) < 0.25 and near > last + 0.5: t = near
                groups[j] = [(w, t) for w, _ in g]; last = t
        else:                                                  # a word or two left over joins its neighbour
            j = 0
            while j < len(groups) and len(groups) > 1:
                g = groups[j]; dur = (groups[j + 1][0][1] if j + 1 < len(groups) else end) - g[0][1]
                if dur < 0.55 or (len(g) == 1 and len(g[0][0]) < 4 and dur < 0.8):
                    k = j - 1 if j > 0 and (j + 1 == len(groups) or chars(groups[j - 1]) <= chars(groups[j + 1])) else j + 1
                    if 0 <= k < len(groups) and chars(groups[min(j, k)] + groups[max(j, k)]) <= PHRASE_CHARS + 6:
                        groups[min(j, k)] = groups[min(j, k)] + groups[max(j, k)]; del groups[max(j, k)]; j = max(0, j - 1); continue
                j += 1
        for j, g in enumerate(groups):
            out.append([g[0][1], groups[j + 1][0][1] if j + 1 < len(groups) else end, g, ws[0][1]])
    j = 0                                                      # no shot under MIN_SHOT: a scrap joins the phrase before it (or after)
    while j < len(out) and len(out) > 1:
        a, b, g, la = out[j]
        if b - a < MIN_SHOT:
            if j > 0 and a - out[j - 1][1] < 0.3 and chars(out[j - 1][2] + g) <= PHRASE_CHARS + 8: out[j - 1][1] = b; out[j - 1][2] = out[j - 1][2] + g; del out[j]; continue
            if j + 1 < len(out) and out[j + 1][0] - b < 0.3 and chars(g + out[j + 1][2]) <= PHRASE_CHARS + 8: out[j + 1][0] = a; out[j + 1][2] = g + out[j + 1][2]; out[j + 1][3] = la; del out[j]; continue
        j += 1
    return out


def rows_for(ws, cap):
    """The phrase on 1-3 rows of at most `cap` letters, as even as they come; None if it does not fit."""
    if any(len(w) > cap for w in ws): return None
    n = len(ws); best = None
    for a in range(1, n + 1):
        for b in range(a, n + 1):
            rows = [r for r in (ws[:a], ws[a:b], ws[b:]) if r]
            lens = [sum(map(len, r)) + len(r) - 1 for r in rows]
            if max(lens) > cap: continue
            score = (len(rows), max(lens) - min(lens))
            if best is None or score < best[0]: best = (score, rows)
    return best[1] if best else None


def plan(song_dir, song, t0, t1, order, speaker):
    """-> (start of the audio in the song, spec fields) or None when the stretch has too little to build."""
    beats = [float(b) for b in song.get('beat_times') or []]
    ph = read_phrases(song_dir, beats, t0, t1)
    if not ph or ph[0][0] >= t1: return None
    start = max(0.0, ph[0][0] - LEAD); keep = []
    for p in ph:
        span = p[0] - start
        if p[3] >= t1 and span >= MIN_LEN - FINALE: break                      # past the window only to finish a line, or as far as a full-length video needs
        if span > MAX_LEN - FINALE - 1.2: break
        if keep and p[0] - keep[-1][1] > 3.5 and span >= MIN_LEN - FINALE: break   # the singing stops: so do we
        keep.append(p)
    if len(keep) < 4: return None
    last = keep[-1]; end = min(last[1], last[2][-1][1] + 1.3, last[0] + 2.6, start + MAX_LEN - FINALE)
    nb = [b for b in beats if end - 0.05 <= b <= end + 0.4]
    if nb: end = nb[0]
    lyric = end - start
    if lyric < 11.0: return None
    dur = max(MIN_LEN, lyric + FINALE)
    nb = [b - start for b in beats if dur <= b - start <= dur + 0.6]            # the last frame on a beat
    if nb: dur = nb[0]
    dur = min(MAX_LEN, dur)
    shots, used, prev = [], {s: 0 for s in STAGINGS}, None
    ptr = 0
    for i, (a, b, ws, _) in enumerate(keep):
        nxt = keep[i + 1][0] if i + 1 < len(keep) else end
        s0 = 0.0 if i == 0 else a - CUT - start; s1 = (nxt - CUT if i + 1 < len(keep) else end) - start
        text = [w for w, _ in ws]
        fits = [s for s in order if s != prev and rows_for(text, MAXROW[s])]
        ok = [s for s in fits if s1 - s0 >= MINDUR.get(s, 0.6)] or fits
        if not ok:                                               # one word too long for every place: the board takes anything
            ok = ['chalk' if prev != 'chalk' else 'neon']; rows = [[w] for w in text][:3] if len(text) <= 3 else [text[:len(text) // 2], text[len(text) // 2:]]
        else: rows = None
        rot = order[ptr % len(order):] + order[:ptr % len(order)]
        st = min(ok, key=lambda s: (used[s], rot.index(s))) if i else (order[0] if order[0] in ok else ok[0])
        ptr = order.index(st) + 1
        rows = rows or rows_for(text, MAXROW[st])
        strongs = [w for w in text if strong(w)]; key = max(strongs, key=lambda w: (len(w), text.index(w))) if strongs and len(text) > 1 else None
        it = iter(ws); built = []
        for r in rows:
            row = []
            for w in r:
                _, t = next(it); row.append(dict(w=w, k=1 if w == key else 0, t=round(max(0.0, t - start), 3)))
            built.append(row)
        sh = dict(t0=round(s0, 3), t1=round(s1, 3), st=st, slot=used[st] % SLOTS, rows=built)
        if st == 'bubble': sh['who'] = speaker if (used[st] % 2 == 0) else ('blue' if speaker == 'red' else 'red')
        if st in ('chalk', 'neon'): sh['who'] = ('blue' if speaker == 'red' else 'red') if used[st] % 2 == 0 else speaker
        used[st] += 1; prev = st; shots.append(sh)
    title = clean_title(song.get('title', ''))
    fin = dict(t0=round(lyric, 3), title=[[dict(w=w, k=0, t=0) for w in r] for r in title] + [[dict(w='CLOSE', k=0, t=0), dict(w='QUARTERS', k=0, t=0)]])
    return start, dict(shots=shots, fin=fin, dur=round(dur, 3))


def clean_title(title):
    ws = [w for w in (re.sub(r"[^A-Z0-9'&!?-]", '', x.upper().replace('\u2019', "'")) for x in re.split(r'[\s:()]+', title)) if w]
    return rows_for(ws, 14) or rows_for(ws, 22) or [ws[:len(ws) // 2 + 1], ws[len(ws) // 2 + 1:]] if ws else [['EDUCATION']]


def sheet(snaps, labels, out):
    """One row of frames with what each is; the red frame is where words may sit (x 90-990, y 250-1500)."""
    from PIL import Image, ImageDraw, ImageFont
    tw, th = 360, 640; cols = min(5 if len(snaps) <= 10 else 6, len(snaps)); rows = (len(snaps) + cols - 1) // cols
    im = Image.new('RGB', (cols * tw, rows * (th + 30)), '#111'); d = ImageDraw.Draw(im)
    try: font = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 18)
    except OSError: font = ImageFont.load_default()
    for i, (p, lab) in enumerate(zip(snaps, labels)):
        with Image.open(p) as f: fr = f.convert('RGB').resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * (th + 30); im.paste(fr, (x, y + 30)); k = tw / 1080
        d.rectangle([x + 90 * k, y + 30 + 250 * k, x + 990 * k, y + 30 + 1500 * k], outline='#ff3b3b', width=2); d.text((x + 8, y + 5), lab, fill='#fff', font=font)
    im.save(out)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as f: song = json.load(f)
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (0.0, 1e9)
    r = random.Random(seed * 7919 + 191)
    palette = K.pick('palette', sorted(PALETTES), r)
    light = K.pick('light', ['noon', 'golden'], r)
    first = K.pick('open', STAGINGS, r)                        # the staging of the first line (frame 0, the cover)
    route = K.pick('route', ['a', 'b', 'c', 'd'], r)           # the order the others come in
    speaker = K.pick('speaker', ['red', 'blue'], r)            # who has the first speech bubble
    rest = [s for s in STAGINGS if s != first]; random.Random('lyricworld-' + route).shuffle(rest); order = [first] + rest
    if os.environ.get('CQ_LYRICS') == 'none': print('not rendered: no proven lyrics in this stretch (%s)' % os.path.basename(os.path.normpath(song_dir))); sys.exit(SKIP)
    got = plan(song_dir, song, t0, t1, order, speaker)
    if not got: print('not rendered: too few lyrics in %.1f-%.1f s of %s to build a world from' % (t0, min(t1, 9999), os.path.basename(os.path.normpath(song_dir)))); sys.exit(SKIP)
    start, sp = got
    K.CHOSEN['open'] = sp['shots'][0]['st']                    # what frame 0 really shows (a first line too long for the pick goes elsewhere)
    sp.update(seed=seed, scale=float(os.environ.get('CQ_BLOX_SCALE') or 0.75), pal=PALETTES[palette], light=light, debug=bool(os.environ.get('CQ_DEBUG')),
              credit='\u266a %s \u2014 %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')))
    tmp = tempfile.mkdtemp(prefix='lyricworld-'); vid = os.path.join(tmp, 'v.mp4'); sp['out'] = vid; sj = os.path.join(tmp, 'v.json')
    with open(sj, 'w', encoding='utf-8') as f: json.dump(sp, f, ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    builder = os.path.join(HERE, 'animkit', 'skills', 'blox', 'build_lyrics.py')
    if out.lower().endswith('.png') or '--frames' in sys.argv:
        want = sys.argv[sys.argv.index('--frames') + 1] if '--frames' in sys.argv else ''
        if want == 'all':                                        # every shot, early and late, and the pull-back
            ts, labels = [], []
            for i, sh in enumerate(sp['shots']):
                for u in (0.12, 0.9): ts.append(round(sh['t0'] + (sh['t1'] - sh['t0']) * u, 2)); labels.append('%d %s%d  %.1f s' % (i, sh['st'], sh['slot'], ts[-1]))
            for u in (0.15, 0.6, 0.98): ts.append(round(sp['fin']['t0'] + (sp['dur'] - sp['fin']['t0']) * u, 2)); labels.append('pull-back  %.1f s' % ts[-1])
        elif want: ts = [int(x) / FPS for x in want.split(',')]; labels = ['frame %d' % round(t * FPS) for t in ts]
        else:                                                    # frame 0, each staging's first shot once its words are lit, the pull-back
            ts, labels, seen = [0.0], ['frame 0: ' + sp['shots'][0]['st']], set()
            for sh in sp['shots']:
                if sh['st'] in seen: continue
                seen.add(sh['st']); ts.append(round(sh['t0'] + (sh['t1'] - sh['t0']) * 0.86, 2)); labels.append('%s  %.1f s' % (sh['st'], ts[-1]))
            ts.append(round(sp['dur'] - 0.1, 2)); labels.append('pull-back  %.1f s' % ts[-1])
        rr = subprocess.run([sys.executable, builder, sj, '--snap', ','.join('%g' % t for t in ts)], env=env, capture_output=True, text=True)
        snaps = sorted(os.path.join(sj[:-5] + '.snaps', f) for f in os.listdir(sj[:-5] + '.snaps')) if os.path.isdir(sj[:-5] + '.snaps') else []
        if len(snaps) < len(ts): sys.exit('lyricworld snapshots failed:\n' + rr.stdout[-1500:] + rr.stderr[-1500:])
        by = dict(enumerate(snaps))                              # frame-NN-at-..: in the order asked for
        if out.lower().endswith('.png'): sheet([by[i] for i in range(len(ts))], labels, out); print('sheet', out, K.record()['knobs'], [s['st'] for s in sp['shots']], '%.1f s' % sp['dur'])
        else: print('snaps in', sj[:-5] + '.snaps', 'dur', sp['dur'])
        if out.lower().endswith('.png') and not os.environ.get('CQ_KEEP'): shutil.rmtree(tmp, ignore_errors=True)
        return
    rr = subprocess.run([sys.executable, builder, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('lyricworld scene failed:\n' + rr.stdout[-2000:] + rr.stderr[-2000:])
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % start, '-t', '%.3f' % sp['dur'], '-i', os.path.join(song_dir, 'master.ogg'),
           '-af', 'afade=t=in:d=0.04,afade=t=out:st=%.2f:d=0.7' % (sp['dur'] - 0.7), '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '20'),
           '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-t', '%.3f' % sp['dur'], '-movflags', '+faststart', out]
    if os.environ.get('CQ_MAXRATE'): cmd[-3:-3] = ['-maxrate', os.environ['CQ_MAXRATE'], '-bufsize', os.environ.get('CQ_BUFSIZE', '12M')]
    rr = subprocess.run(cmd, capture_output=True, text=True)
    if rr.returncode: sys.exit('mux failed: ' + rr.stderr[-800:])
    rec = K.record()
    with open(out[:-4] + '.json', 'w', encoding='utf-8') as f:
        json.dump(dict(rec, plan=dict(t0=round(start, 3), t1=round(start + sp['dur'], 3), stagings=[s['st'] for s in sp['shots']],
                                      lines=[' '.join(w['w'] for row in s['rows'] for w in row) for s in sp['shots']])), f, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % sp['dur'])


if __name__ == '__main__':
    main()
