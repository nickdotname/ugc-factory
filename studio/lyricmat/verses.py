"""The stretches the nightly lyric film may play: studio/lyricmat/verses.json, made by this file and read over by eye.

    python studio/lyricmat/verses.py            # lists every stretch it finds, with its words and what gags.py has for them
    python studio/lyricmat/verses.py --write    # writes verses.json

A stretch is a whole number of bars, 14 to 20 s, that starts as a sung line starts, stops before the next one, holds only lines whose word
times are trusted (studio/sync_check.py) and nothing explicit (NO), and has enough words with a picture.

lines.json is a machine's transcription, and Dylan has found many wrong words in it. So a stretch is only ever filmed once he has read its words
and said yes: `"checked": true` (load()). `words` is what he read; when lines.json changes under it the stretch waits again (tests/test_lyricmat.py).
--write keeps the checked ones as they are."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.dirname(HERE); sys.path[:0] = [p for p in (ST,) if p not in sys.path]
from lyricmat import gags as Gg
OUT = os.path.join(HERE, 'verses.json')
# one of these in a line and the line is not used: sex, drugs, slurs, violence, and the lines that only work with them
NO = r"\bliz\b|\bberk\b|shrey|\bemma\b|nonnie|bitch|whore|pussy|horny|hard and|morning wood|condom|\bsex|naked|dick|knob|suck|\btip\b|shoot|laid|breast|booty|\bass\b|chick|hairless|begging|clapping her|fapping|smok|\bbong|\bweed\b|\bkite|\bbowl|\bbag\b|puff|\bcrack|drug|\bpill|dilated|gettin.? high|get high|hazy|hot boxing|tinted|sober|eighth|crossed,|molotov|kill|\bgun|\bhoe\b|\bho\b|thot|daddy|swirly|slipped in|temple of|hurl see|stripping|slums|\bpipe|diddy|swab|jeans|juicy|neutered|she ride|sampling|take your girl|taking yo|bateman|desperate|\brear\b|let me hit|rizzing|\btism|adhd|corpse|severed|protection|infection|baguette|sheets|soaked|\bpen\b|moaning|thumb in|pissed|bastard|toes|dorm|girl's|led nah|\bcoke|\bnose|lucy|gits|tricks|\bhorsie|girl you|fuck you|fuck is you|flip her|two wrongs|come in close|sulk|gunk|took the girl|faking it for you|give it to her|finished once|bedroom hiring|fucking on|girl home|spree|get the mood|in the mood"

FINE = ("are y'all bitches ready for 2030", "degrees up in this bitch", "these bitches ain't even know ain't even know", "plan up in this shit")      # read by eye: only the swear trips it, and that is drawn as signs
SKIP = {('silver-and-gold', t) for t in range(59, 65)}                                          # the transcription is garbled there ("I'm so I to make")


def bars_of(slug):
    s = json.load(open(os.path.join(ST, 'songs', slug, 'song.json'), encoding='utf-8')); return s['beat_times'], 60. / s['tempo'], s


def bar_line(song, t0, bar):
    """The first bar line at or after t0 (beat_times[0] is a downbeat; every fourth beat is one)."""
    B = song['beat_times'][::4]; return next((b for b in B if b >= t0 - .02), B[-1] + bar * -(-(t0 - B[-1]) // bar))
def bar_at(song, t):
    """How long a bar is round t: over the ten bars there, on the measured beats (some songs breathe)."""
    B = song['beat_times'][::4]; i = max(0, min(len(B) - 11, next((k for k, b in enumerate(B) if b >= t), len(B)) - 1)); x = (B[i + 10] - B[i]) / 10; nom = 240. / song['tempo']; return x if abs(x / nom - 1) < .04 else nom


def find(slug):
    import sync_check as SC
    d = os.path.join(ST, 'songs', slug); L = json.load(open(os.path.join(d, 'lines.json'), encoding='utf-8'))
    if not L: return []
    ok = SC.trusted_lines(d); bt, beat, song = bars_of(slug); good = []
    for i, (e, ws) in enumerate(L):
        tx = ' '.join(w for w, _ in ws).lower().replace('’', "'")
        good.append(bool(ws) and i in ok and (not re.search(NO, tx) or any(f in tx for f in FINE)) and bt[0] <= ws[0][1] <= bt[-1])
    W = [(w, t, i) for i, (_e, ws) in enumerate(L) for w, t in ws]; C = []      # a stretch may start and stop inside a line where the singer takes a breath
    gap = lambda k: W[k + 1][1] - W[k][1] if k + 1 < len(W) else 9.
    end = lambda k: k + 1 >= len(W) or W[k][2] != W[k + 1][2] or W[k][0].endswith((',', '.', '?', '!')) or gap(k) > .55
    for a in range(len(W)):
        if not good[W[a][2]] or not (a == 0 or end(a - 1)): continue
        first = W[a][1]; bar = bar_at(song, first); before = W[a - 1][1] if a else first - 9
        for n, lead in [(n, .05 + .1 * k) for n in range(6, 16) for k in range(7)]:      # up to two thirds of a second of picture before the first word
            D = n * bar; t0 = first - lead
            if not 13.9 <= D <= 20.3 or t0 < before + .16: continue
            t1 = t0 + D; z = a
            while z + 1 < len(W) and W[z + 1][1] < t1 - .06: z += 1
            if not all(good[W[k][2]] for k in range(a, z + 1)) or W[z][1] > t1 - .24 or not end(z): continue
            ws = [w[:2] for w in W[a:z + 1]]; T = [t for _w, t in ws]; hole = max(q - p for p, q in zip([t0] + T, T + [t1]))
            if hole > 3.4 or len(ws) < 13 or any(q - p < .02 for p, q in zip(T, T[1:])): continue
            pic = {}
            for w, t in ws:
                g = Gg.find(w)
                if g: pic[g['k'] + g['a']] = max(pic.get(g['k'] + g['a'], 0), g['p'])
            C.append(dict(slug=slug, t0=round(t0, 3), dur=round(D, 4), bars=n, score=round(sum(pic.values()) / D * 10 - max(0, hole - 1.5) - 2 * lead + (W[z][2] != W[min(z + 1, len(W) - 1)][2]), 2), last=ws[-1][0], words=' '.join(w for w, _ in ws), pics=sorted(pic)))
    C.sort(key=lambda c: -c['score']); pick = []
    for c in C:                                                           # stretches may share half of their length, no more
        if len(c['pics']) >= 5 and (slug, int(c['t0'])) not in SKIP and all(min(c['t0'] + c['dur'], p['t0'] + p['dur']) - max(c['t0'], p['t0']) < .5 * min(c['dur'], p['dur']) for p in pick): pick.append(c)
    return sorted(pick, key=lambda c: c['t0'])


def load(every=False):
    """The stretches Dylan has checked (every: the waiting ones too), each still sung as he read it."""
    V = json.load(open(OUT, encoding='utf-8')); return V if every else [v for v in V if v.get('checked') is True and v['words'] == sung(v)]

def sung(v):
    with open(os.path.join(ST, 'songs', v['slug'], 'lines.json'), encoding='utf-8') as fh: return ' '.join(w for _e, ws in json.load(fh) for w, t in ws if v['t0'] <= t < v['t0'] + v['dur'] - .06)


if __name__ == '__main__':
    V = [c for s in sorted(os.listdir(os.path.join(ST, 'songs'))) if os.path.exists(os.path.join(ST, 'songs', s, 'lines.json')) for c in find(s)]
    for c in V: print('%s %.1f-%.1f (%d bars) %.1f\n   %s\n   %s' % (c['slug'], c['t0'], c['t0'] + c['dur'], c['bars'], c['score'], c['words'], ' '.join(c['pics'])))
    print(len(V), 'stretches')
    if '--why' in sys.argv:
        import sync_check as SC
        for s in sorted(os.listdir(os.path.join(ST, 'songs'))):
            d = os.path.join(ST, 'songs', s); L = json.load(open(os.path.join(d, 'lines.json')))
            ok = SC.trusted_lines(d) if L else ()
            for i, (e, ws) in enumerate(L): tx = ' '.join(w for w, _ in ws); m = re.search(NO, tx.lower()); print(s[:9], '%6.1f' % ws[0][1], 'ok ' if i in ok else 'BAD', m and m.group(0) or '-', '|', tx)
    if '--write' in sys.argv:
        keep = [v for v in load(True) if v.get('checked')]; hit = lambda c: any(v['slug'] == c['slug'] and min(v['t0'] + v['dur'], c['t0'] + c['dur']) > max(v['t0'], c['t0']) + 7 for v in keep)
        V = keep + [dict(key='%s-%d' % (c['slug'], round(c['t0'])), checked=False, bar=round(c['dur'] / c['bars'], 5), **c) for c in V if not hit(c)]
        with open(OUT, 'w', encoding='utf-8') as fh: fh.write('[\n' + ',\n'.join(' ' + json.dumps({k: c[k] for k in ('key', 'checked', 'slug', 't0', 'dur', 'bar', 'words')}, ensure_ascii=False) for c in V) + '\n]\n')
