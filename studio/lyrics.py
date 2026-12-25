#!/usr/bin/env python3
"""The words a video may print: only lines the band has confirmed (studio/lyrics_confirmed.json), each word at the time it is sung.

    python studio/lyrics.py SONG_SLUG T0 T1           # what would be shown there, confirmed or not

songs/<slug>/lines.json is what a machine heard. Its times are good (sync_check.py proves them), its words are not always. A
confirmed stretch gives the right words; each takes the time of the heard word it matches, and a word the machine missed or misheard
is set between its neighbours. Nothing outside a confirmed stretch is ever returned, except with draft=True (samples for the band to check)."""
import difflib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); FILE = os.path.join(HERE, 'lyrics_confirmed.json')
WEAK = set("a an the to of in on at my your his her its our and or but so i i'm im you we they he she it it's that this for with is be was are am from like ain't no not can't don't as if all just".split())
ENDS = set('me it that this you them him so not'.split())                       # small words a handful may end on
norm = lambda w: re.sub(r"[^a-z0-9]", '', w.lower())


def confirmed(slug, path=FILE):
    with open(path, encoding='utf-8') as f: return json.load(f)['songs'].get(slug) or []


def heard(song_dir):
    """Every word the machine heard, [word, start, how sure its time is (False: only its line's start is known)], in order."""
    import sync_check
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as f: raw = [ws for _, ws in json.load(f)]
    out = []
    for i, (_, ws) in enumerate(sync_check.load_lines(song_dir, None)):
        ok = len({x for _, x in ws}) > 1 or len(ws) == 1
        # a line whose word times are not proven comes back with all its words on one moment: its handfuls would each be shown for no
        # time at all (Won't Be the Same Again 86.7 s, 2026-12-23). The heard times are near enough to turn the handfuls by.
        same = [r for r in raw if [w for w, _ in r] == [w for w, _ in ws] and abs(r[0][1] - ws[0][1]) < 1.5] if not ok else []
        out += [[w, float(t), ok] for w, t in (same[0] if same else ws)]
    return out


def right(entry, H):
    """The confirmed words of one entry on the times of the heard ones: [[word, start, sure]]."""
    old = [h for h in H if entry['from'] - .15 <= h[1] < entry['to']]; new = entry['text'].split(); starts = set(); n = 0
    for l in entry['text'].split('\n'): starts.add(n); n += len(l.split())            # a line break in the text is a new line on screen too
    out = [[w, None, True] for w in new]
    for a, b, n in difflib.SequenceMatcher(None, [norm(h[0]) for h in old], [norm(w) for w in new], autojunk=False).get_matching_blocks():
        for i in range(n): out[b + i][1:] = old[a + i][1:]
    i = 0
    while i < len(out):
        if out[i][1] is not None: i += 1; continue
        j = i
        while j < len(out) and out[j][1] is None: j += 1
        lo = out[i - 1][1] if i else None; hi = out[j][1] if j < len(out) else None; mid = [h[1] for h in old if (lo is None or h[1] > lo + 1e-6) and (hi is None or h[1] < hi - 1e-6)]
        if len(mid) == j - i: ts = mid                                              # misheard word for word: its own times
        else:
            a = mid[0] if mid else lo + .2 if lo is not None else entry['from']; b = hi if hi is not None else entry['to']; size = [max(2, len(w)) for w in new[i:j]]; ts = [a + (b - a) * sum(size[:k]) / sum(size) for k in range(j - i)]
        for k in range(j - i): out[i + k][1:] = [round(ts[k], 3), len(mid) == j - i]
        i = j
    return [w + [k in starts or new[k - 1][-1] in ',.?!'] for k, w in enumerate(out)]


def words(song_dir, t0, t1, draft=False, path=FILE):
    """The words that may be printed between t0 and t1, in order, [[word, start, sure, begins a phrase]]."""
    slug = os.path.basename(os.path.normpath(song_dir)); H = heard(song_dir); C = confirmed(slug, path); out = [w for e in C for w in right(e, H)]
    if draft: out += [h + [h[0][0].isupper() and norm(h[0]) not in ('i', 'im', 'ive')] for h in H if not any(e['from'] - .15 <= h[1] < e['to'] for e in C)]
    return sorted([w for w in out if t0 - .05 <= w[1] < t1 - .3], key=lambda w: w[1])


def cards(W, t1, most=5, wide=19):
    """The words in handfuls that are read at a glance: [(start, end, [[word, start], ...])]. Never over the end of a phrase or a
    line (`France, | I'm stuck`), nor after a small word if it can be helped; a handful stays until the next one, at most 1.3 s after its last word."""
    n = len(W); best = [0.] + [1e9] * n; frm = [0] * (n + 1)
    for j in range(1, n + 1):
        for i in range(max(0, j - most), j):
            ws = [w[0] for w in W[i:j]]; size = len(' '.join(ws)); gap = max([b[1] - a[1] for a, b in zip(W[i:j], W[i + 1:j])] or [0]); inner = sum(w[3] for w in W[i + 1:j])
            out_ = 0 if j == n or W[j][3] else 1 + 2.4 * (ws[-1].lower() in WEAK - ENDS); late = (W[j][1] if j < n else t1) - W[j - 1][1]; dur = (W[j][1] if j < n else W[j - 1][1] + .6) - W[i][1]
            c = 1. + (max(0, size - wide) * .5) + 3 * (gap > .6) * gap + 40 * inner + out_ + .2 * (len(ws) == 5) + 1.2 * (len(ws) == 1 and size < 7) + 6 * max(0, .55 - dur) / .55 + 1.5 * max(0, .24 - late) / .24
            if best[i] + c < best[j]: best[j], frm[j] = best[i] + c, i
    cut = []; j = n
    while j: cut.append((frm[j], j)); j = frm[j]
    cut = cut[::-1]; cut = cut[:-1] if len(cut) > 1 and W[cut[-1][0]][1] > t1 - .6 else cut      # no handful that is gone before it is read
    return [(W[i][1], min(W[j][1] if j < n else t1, W[j - 1][1] + 1.3, t1), [[w, t] if ok else [w, W[i][1]] for w, t, ok, _ in W[i:j]]) for i, j in cut]


if __name__ == '__main__':
    d = os.path.join(HERE, 'songs', sys.argv[1]); a, b = float(sys.argv[2]), float(sys.argv[3])
    for draft in (False, True):
        print('confirmed' if not draft else 'as the machine heard it, where nothing is confirmed')
        for c in cards(words(d, a, b, draft), b): print('  %.2f-%.2f  %s' % (c[0], c[1], ' '.join(w for w, _ in c[2])))
