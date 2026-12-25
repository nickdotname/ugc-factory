#!/usr/bin/env python3
"""A lyric film that stages itself (style `lyricmat`, @zoom.into.art, 2026-12-23): cartoon Dylan and Nick in a world made of one stuff, every sung
word built in it as it is sung, and what the word means happening round them.

    python studio/lyricmat_video.py studio/songs/prologue SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png] [--ss 1.25]
    CQ_KNOBS='{"verse":"prologue-191","mat":"stitch","world":"sky","camera":"low","deck":"2"}' forces the choices

It stands in on days without a hand-made lyric film (studio/gags.json). The stuffs are the flagship film's (studio/materials/mats).
  studio/lyricmat/verses.json  the stretches (verses.py finds them; only those Dylan has checked are ever filmed)     gags.py     the dictionary: a sung word -> a thing, an act, a move
  studio/lyricmat/stage.py     the director: scenes on bar lines, props, camera      film.py     draws it: props.glsl (things), worlds.glsl (places)
A verse and a stuff meet once (CQ_LYRICMAT_SHOWN, from nightly.py), and no two nights running have the same stuff. Exits 3 when nothing is left."""
import json, os, random, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FPS = 30
MATS = ['vinyl', 'stitch', 'sushi', 'chalk', 'lava', 'xray', 'balloon', 'circuit', 'felt']
CAMERAS = ['sweeping', 'low', 'handheld', 'crane']


def choose(slug, seed, shown, forced=None):
    """(verse, stuff) for a song: a pair not made before, not the stuff of the film before, the verse and the stuff longest unseen first."""
    from lyricmat import verses as V
    vs = [v for v in V.load() if v['slug'] == slug]; rng = random.Random(seed); forced = forced or {}; pairs = {(s.get('verse'), s.get('mat')) for s in shown}; last = shown[-1].get('mat') if shown else None
    age = lambda key, val: next((i for i, s in enumerate(reversed(shown)) if s.get(key) == val), 999)
    C = [(v, m) for v in vs for m in MATS if (v['key'], m) not in pairs and m != last]
    for k, f in (('verse', lambda c: c[0]['key']), ('mat', lambda c: c[1])):           # a choice forced from outside is taken when it breaks neither rule
        C = [c for c in C if f(c) == forced.get(k)] or C
    if not C: return None
    return max(C, key=lambda c: (min(age('mat', c[1]), 8), min(age('verse', c[0]['key']), 60), rng.random()))


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); slug = os.path.basename(os.path.normpath(song_dir)); rng = random.Random(seed)
    import cv2, numpy as np, knobs as K, pagetake as PT
    from openers3d import join as COLD
    from lyricmat import film as F, stage as S, verses as V
    from materials.film import credit
    shown = json.loads(os.environ.get('CQ_LYRICMAT_SHOWN') or '[]'); got = choose(slug, seed, shown, K.FORCED)
    if not got: print('no verse left for', slug); sys.exit(3)
    v, mat = got; mine = [x['key'] for x in V.load()]
    K.FORCED.update(verse=v['key'], mat=mat); K.pick('verse', mine, rng); K.pick('mat', MATS, rng)
    world = K.pick('world', S.WORLDS, rng); camera = K.pick('camera', CAMERAS, rng); deck = int(K.pick('deck', [str(i) for i in range(6)], rng))
    opener = COLD.fine(COLD.ask(seed))                                              # a cold open in front (studio/openers3d); none until nightly.yaml `dice:` says otherwise
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as fh: L = json.load(fh)
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: song = json.load(fh)
    t0, dur = v['t0'], v['dur']; h = COLD.hook(slug, t0, t0 + dur) if opener != 'none' else None
    if h: t1 = t0 + dur; t0 = COLD.onset(song_dir, h); dur = t1 - t0                   # with a cold open the film is staged from its most quotable line on, not cut into halfway through a scene
    n = int(round(dur * FPS)); words, ends = [], set()
    for _e, ws in L:
        for w, t in ws:
            if t0 - (.1 if h else 0) <= t < t0 + dur - .06: words.append((w, max(0., round(t - t0, 3))))
        if words: ends.add(len(words) - 1)
    bar = v['bar']; m = S.Stage(words, ends, bar, V.bar_line(song, t0, bar) - t0, dur, seed, world, camera, deck, lead=opener != 'none')
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    print(v['key'], mat, world, camera, deck, '%.2f s' % dur); print('  '.join('%s:%s' % (sh.wname, '+'.join('%s.%s@%.1f' % (p['k'], p['m'], p['t']) for p in sh.props) + ('+rain:' + sh.rain if sh.rain else '')) for sh in m.shots), flush=True)
    if '--plan' in sys.argv: return
    f = F.Film(m, mat, float(arg('--ss', os.environ.get('CQ_SS', '1')))); cr = credit('%s  ·  @close__quarters' % song['title']); draw = lambda i: cr(f.frame(i / FPS))
    at = arg('--frames')
    if at:
        ims = [draw(min(n - 1, int(round(float(x) * FPS)))) for x in at.split(',')]
        if len(ims) > 1: c = min(8, len(ims)); w = 540 if len(ims) < 5 else 360; ims = [cv2.resize(x, (w, w * 16 // 9), interpolation=cv2.INTER_AREA) for x in ims]; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); ims = [np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])]
        X = arg('--sheet', out); cv2.imwrite(X, ims[0]); print('sheet', X); return
    tmp = tempfile.mkdtemp(prefix='lyricmat-'); vid = os.path.join(tmp, 'v.mp4')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', os.environ.get('CQ_MAXRATE', '16M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '32M'), '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    for i in range(n):
        enc.stdin.write(draw(i).tobytes())
        if i % 50 == 0: print('frame', i, 'of', n, flush=True)
    enc.stdin.close()
    if enc.wait(): sys.exit('encode failed')
    d = n / FPS; r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % t0, '-t', '%.3f' % d, '-i', PT.master_of(song_dir), '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.012,afade=t=out:st=%.3f:d=0.03' % (d - .035), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-600:])
    with open(out[:-4] + '.json', 'w') as fh: json.dump(dict(K.record(), plan=dict(t0=t0, t1=round(t0 + d, 3), story=m.story)), fh, ensure_ascii=False)
    os.remove(vid); os.rmdir(tmp); COLD.put(out, song_dir, opener, t0, t0 if h else t0 + words[0][1]); print('done', out, '%.1f s' % d)


if __name__ == '__main__': main()
