#!/usr/bin/env python3
"""Style `receipt` (the Loose Change, 2026-12-21, paused until Dylan has seen the samples): the song as the punchline,
told by a till receipt. A printer on a corner-shop counter at night prints a small bad day, one item a beat; the TOTAL
is the sung line, row by row as it is sung, loose change landing on the kicks. Then it is torn off and the next one
starts: the last frame is the first.

    python studio/receipt_video.py SONG_DIR SEED OUT.mp4
    python studio/receipt_video.py SONG_DIR SEED X --frames 0,2.1,4.5,7 --sheet OUT.png       (seconds, or `auto`)

Why this page: its lyric posts looked like the band page's and the producer page's, and nothing in them needed the
page's name. The idea is studio/punchline_video.py's (the notes pages): the line, not a drop, is the payoff of a rap or
rock song. The moments and their measured attacks are studio/punchlines.json, the items studio/receipts.py.

Knobs: moment (SUBJECT, chosen by nightly.py), receipt (which wording), night (the shop's lights), paper, coins.
Vocals in, always. The song is the receipt's last row, the page's name its first. Exits 3 when the song has no receipt."""
import json, os, random, re, subprocess, sys, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K
import receipts as R

SHOP, LEAD_ITEMS = 'THE LOOSE CHANGE', 2          # items already printed on frame 0
STEP = 0.62                                       # seconds an item needs to be read, at least
TAIL = 1.7                                        # how long the whole receipt stays after the line
TEAR = 0.72                                       # the tear and the next receipt's first rows
MAXROW = 11                                       # letters in a big row
NIGHTS = ['amber', 'blue', 'green', 'red']
PAPERS = ['white', 'cream', 'yellow', 'pink']
BUILDER = os.path.join(HERE, 'animkit', 'skills', 'receipt', 'build_receipt.py')


def moments(slug=None):
    with open(os.path.join(HERE, 'punchlines.json'), encoding='utf-8') as f: ms = json.load(f)['moments']
    return [m for m in ms if m['id'] in R.RECEIPTS and (slug is None or m['slug'] == slug)]


def big_rows(words):
    """The sung line as rows of at most MAXROW letters, each with the time of its first word."""
    rows = []
    for w, t in words:
        w = re.sub(r'[,.;:"]+', '', w).upper()
        if not w: continue
        if rows and len(rows[-1][0]) + 1 + len(w) <= MAXROW: rows[-1][0] += ' ' + w
        else: rows.append([w, t])
    return rows


def plan(m, items, beats, sung):
    """Times in the video's own seconds. beats and sung are in the song's. The items land on beats counted back from the
    line's first attack, far enough apart to be read; the TOTAL bar is out one beat before the line."""
    spb = beats[1] - beats[0] if len(beats) > 1 else 0.5
    step = spb
    while step < STEP: step *= 2 if step * 2 <= 1.3 else 1.5
    late = items[LEAD_ITEMS:]; lead = min(1.0, max(spb, 0.45))
    cue = lead + step * len(late) + 1.0                        # a second alone with the first two items
    cue = min(max(cue, float(m.get('min_cue') or 0)), m['hit'], 5.2)
    t0 = m['hit'] - cue
    out = [dict(k='head', text=SHOP, t=-1), dict(k='sub', text='open late', t=-1), dict(k='rule', t=-1)]
    out += [dict(k='item', what=a, how=b, t=-1) for a, b in items[:LEAD_ITEMS]]
    out += [dict(k='item', what=a, how=b, t=round(cue - lead - step * (len(late) - i), 3)) for i, (a, b) in enumerate(late)]
    out += [dict(k='total', text='', t=round(cue - lead, 3))]
    rows = big_rows([(w, t - t0) for w, t in sung]); n = len(rows)
    size = 176 if n <= 3 else 150 if n <= 5 else 126           # the longer lines print a little smaller, so the TOTAL stays in frame
    out += [dict(k='big', text=w, t=round(max(cue, t) if i else cue, 3), h=size) for i, (w, t) in enumerate(rows)]
    end = max(m['t_end'] - t0, out[-1]['t'] + 0.4)
    return dict(t0=round(t0, 3), hit=round(cue, 3), rows=out, end=round(end, 3), tear=round(end + TAIL, 3), dur=round(end + TAIL + TEAR, 3))


def sung_words(song_dir, m):
    """The moment's words with their times (lines.json through sync_check: only trusted lines are in punchlines.json)."""
    import sync_check as SC
    ws = [(w, t) for _, line in SC.load_lines(song_dir) for w, t in line if m['t'] - 0.06 <= t < m['t_end'] - 0.02]
    norm = lambda s: re.sub(r"[^a-z0-9]", '', s.lower())
    want = norm(m['line'])
    return ws if norm(''.join(w for w, _ in ws)) == want else [(w, m['hit'] + (m['t_end'] - m['hit']) * i / len(m['line'].split())) for i, w in enumerate(m['line'].split())]


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); slug = os.path.basename(os.path.normpath(song_dir))
    ms = moments(slug)
    if not ms: print('skip: no receipt for %s' % slug); sys.exit(3)
    r = random.Random(seed * 7919 + 41)
    mid = K.pick('moment', [m['id'] for m in ms], r); m = next(x for x in ms if x['id'] == mid)
    ids = ['%s#%d' % (mid, i + 1) for i in range(len(R.RECEIPTS[mid]))]
    items = R.RECEIPTS[mid][int(K.pick('receipt', ids, r).rsplit('#', 1)[1]) - 1]
    night = K.pick('night', NIGHTS, r); paper = K.pick('paper', PAPERS, r, weights=[4, 2, 1, 1]); coin = K.pick('coins', ['kicks', 'few'], r, weights=[2, 1])
    with open(os.path.join(song_dir, 'song.json')) as f: song = json.load(f)
    beats = [b for b in song.get('beat_times') or [] if b >= m['hit'] - 6]
    p = plan(m, items, beats, sung_words(song_dir, m))
    p['rows'] += [dict(k='rule', t=round(p['end'] + 0.12, 3)), dict(k='foot', text='%s / %s' % (song['title'].lower(), song.get('artist', 'Close Quarters').lower()), t=round(p['end'] + 0.3, 3)), dict(k='tail', t=round(p['end'] + 0.45, 3))]
    try:
        import beat as audio
        a = audio.load(slug, p['t0'], p['t0'] + p['dur']); kicks = [round(int(x) / 30, 3) for x in a['kicks']]; snares = [round(int(x) / 30, 3) for x in a['snares']]
    except Exception as exc: print('no drum hits (%r): beats only' % exc); kicks = [round(b - p['t0'], 3) for b in beats if 0 <= b - p['t0'] < p['dur']]; snares = []
    land = []
    for k in kicks:
        if k < p['tear'] - 0.4 and (not land or k - land[-1] > (0.4 if coin == 'kicks' else 1.6)): land.append(k)
    coins = ([-5, -5, -5] + land + [p['hit']] * (3 if coin == 'kicks' else 1))[:22]
    sp = dict(rows=p['rows'], hit=p['hit'], tear=p['tear'], dur=p['dur'], kicks=kicks, snares=snares, coins=coins, night=night, paper=paper, seed=seed)
    import pagetake as PT
    tmp = tempfile.mkdtemp(prefix='receipt-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json'); sp['out'] = vid
    with open(sj, 'w') as f: json.dump(sp, f, ensure_ascii=False)
    print('receipt:', mid, items, '| %.1f s, the line at %.2f' % (p['dur'], p['hit']), [(x['text'], x['t']) for x in p['rows'] if x['k'] == 'big'], flush=True)
    if '--frames' in sys.argv:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        times = [0.0, p['hit'] - 0.6, p['hit'] + 0.05, (p['hit'] + p['end']) / 2, p['end'] + 1.0, p['tear'] + 0.2] if ts == 'auto' else [float(x) for x in ts.split(',')]
        rr = subprocess.run([sys.executable, BUILDER, sj, '--snap', ','.join('%g' % x for x in times)], env=PT.chrome_env(), capture_output=True, text=True)
        print(rr.stdout[-600:], rr.stderr[-1500:]); snaps = sj[:-5] + '.snaps'
        files = sorted(os.path.join(snaps, f) for f in os.listdir(snaps) if f.endswith('.png')) if os.path.isdir(snaps) else []
        if '--sheet' in sys.argv and files: PT.OT.sheet(files, [os.path.basename(f).split('-at-')[-1][:-4] for f in files], sys.argv[sys.argv.index('--sheet') + 1])
        return
    rr = subprocess.run([sys.executable, BUILDER, sj], env=PT.chrome_env(), capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('receipt scene failed:\n%s%s' % (rr.stdout[-2000:], rr.stderr[-2000:]))
    PT.mux(vid, song_dir, p['t0'], p['dur'], out)
    with open(out[:-4] + '.json', 'w') as f:
        json.dump(dict(K.record(), plan=dict(t0=p['t0'], t1=round(p['t0'] + p['dur'], 3), hit=m['hit'], cue=p['hit'], moment=mid, line=m['line'], explicit=bool(m.get('explicit')), items=[' '.join(x) for x in items])), f, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, K.record()['knobs'], '%.1f s' % p['dur'])


if __name__ == '__main__':
    main()
