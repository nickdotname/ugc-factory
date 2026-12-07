#!/usr/bin/env python3
"""Spotify Canvas loops for EDUCATION: a 3-8 s seamless vertical loop per track, from the network's best picture styles.

    python studio/canvas.py OUT_DIR [slug ...] [--source plasma|cloud|groove|metaballs|rose|tunnel] [--seconds 7.5]

A Canvas replaces the album art in Spotify's Now Playing view while the track plays (Spotify's Canvas guidelines,
checked 2026-12-07: 3-8 seconds, vertical 9:16, 720-1080 px tall, MP4 or JPG; no talking or singing in the picture,
no rapid cuts or intense flashing, key content away from the edges, the song and artist name best left out since
Now Playing already shows them). So every loop here is a picture only: no words, no credit, no logo, no band.

Each track gets one of the styles that did best on the network (docs/brain/reviews/2026-12-06.md), in turn by its
track number: tiny.code.loops' plasma / metaballs / tunnel fields and its rose (studio/tinycode_video.py, the
program's picture alone, without the editor), rotation.illusions' turning dot cloud (studio/illusion_video.py, one
whole turn a loop, no question, no cue), and digital.petri.dish's sand groove (studio/satisfy_video.py, no line).
They move to the track's own beat, taken from its loudest stretch, though a Canvas does not play in sync with the
song: the motion is the song's tempo, never a flash.

Seamless: a loop of L frames is drawn L + XF frames long and its first XF frames are cross-faded from the frames after
L, so the last frame runs straight into the first (the dot cloud is also exactly one turn). check() measures the jump
from the last frame to the first against the typical frame-to-frame change and prints it.

Output: OUT_DIR/NN-<slug>.mp4, 608x1080 (9:16 at Spotify's 1080 px ceiling), 30 fps, H.264, no sound, plus
OUT_DIR/canvas.json (which style each track got and its seam measure). The canvas.yml workflow renders all 15
into a release (canvas-<date>); Dylan uploads them in Spotify for Artists (docs/brain/playbooks/spotify-canvas.md).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
FPS = 30
OUT_W, OUT_H = 608, 1080          # 9:16, 1080 tall (Spotify: 720-1080 px tall)
XF = 24                           # cross-fade frames that close the loop (0.8 s)
SOURCES = ['plasma', 'cloud', 'groove', 'metaballs', 'rose', 'tunnel']
SONGS = os.path.join(HERE, 'songs')


def song_list():
    out = []
    for slug in sorted(os.listdir(SONGS)):
        p = os.path.join(SONGS, slug, 'song.json')
        if os.path.exists(p):
            with open(p) as fh: s = json.load(fh)
            out.append((int(s.get('track') or 99), slug, s))
    return sorted(out)


def loudest(slug, song, need):
    """The start (s) of the loudest `need`-second stretch that begins on a section or a bar line: the track's own groove."""
    import soundfile as sf
    sd = os.path.join(SONGS, slug)
    m = next((os.path.join(sd, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(sd, 'master' + e))), None)
    beats = [float(b) for b in (song.get('beat_times') or [])]
    starts = [float(s['start']) for s in song.get('sections') or []] + beats[::16]
    if not m or not starts: return 30.0
    y, sr = sf.read(m, always_2d=True, dtype='float32'); y = y.mean(1); dur = len(y) / sr
    best, at = -1.0, starts[0]
    for st in starts:
        if st < 2 or st + need > dur - 1: continue
        e = float(np.sqrt(np.mean(y[int(st * sr):int((st + need) * sr)] ** 2)))
        if e > best: best, at = e, st
    return round(at, 2)


def loop_frames(song, seconds):
    """Whole beats closest to `seconds`, kept inside 3.5-7.9 s."""
    spb = 60.0 / float(song.get('tempo') or 120.0)
    beats = max(1, round(seconds / spb))
    while beats * spb > 7.9: beats -= 1
    while beats * spb < 3.5: beats += 1
    return int(round(beats * spb * FPS))


def _force(**kn):
    import knobs as K
    K.FORCED.clear(); K.FORCED.update({k: str(v) for k, v in kn.items()})


def pulse(spb, frames, amount=0.6):
    """A soft swell on every beat (peak on the beat, no edge), in place of the drum hits: the renderers' kick punches the
    picture on the frame of the hit, which on Spotify, out of sync with the song, would be the flashing it asks us to avoid.
    Whole beats a loop, so it repeats exactly."""
    ph = (np.arange(frames) / FPS / spb) % 1.0
    return amount * (0.5 + 0.5 * np.cos(2 * np.pi * ph)) ** 3


class Source:
    """frame(i) -> a 1080x1920 RGB uint8 picture with no words on it."""

    def __init__(self, kind, slug, seed, t0, t1, n, spb=0.5):
        sd = os.path.join(SONGS, slug); self.kind = kind; self.n = n
        if kind in ('plasma', 'metaballs', 'tunnel', 'rose'):
            import tinycode_video as T
            pal = sorted(T.PALETTES)[seed % len(T.PALETTES)]
            _force(program=kind, palette=pal, trail='0.55', glow='1.0', opener='none', credit='none')
            v = T.Video(sd, seed, t0, t1); v.land = 0
            v.kick = pulse(spb, len(v.kick) + XF + 60, 0.45); v.bass = np.full(len(v.kick), float(np.mean(v.bass)))
            v.S = 1920 if kind != 'rose' else 1080                      # a field fills the frame (cropped to 9:16); the rose sits in the middle
            v.prev = np.zeros((v.S, v.S, 3), np.float32)
            self.v, self.T = v, T
        elif kind == 'cloud':
            import illusion_video as I
            shape = sorted(I.SHAPES)[seed % len(I.SHAPES)]
            _force(kind='cloud', shape=shape, credit='none')
            v = I.Video(sd, seed, t0, t1)
            v.turn = n                                                  # exactly one turn a loop: the last frame meets the first
            v.marks = [10 ** 9] * 3                                     # no depth cue: the dots just turn, either way
            v.kick = pulse(spb, n + XF + 60, 0.7)
            v.credit = ''; self.v = v
        elif kind == 'groove':
            # The dish is a story the renderer already loops (a disturbance on a strong kick, healed pass by pass, whole
            # turns, the last 9 frames fading into frame 0) and it needs 8 s or more: it is drawn whole at the shortest
            # length it allows and retimed to fit the loop (at most ~1.3x faster: a dish turning a little quicker).
            import satisfy_video as S
            _force(scene='groove', line='none', opener='none', credit='none')
            rev = (8 if 3.2 <= 8 * spb <= 6.4 else (16 if 8 * spb < 3.2 else 4)) * spb
            want = math.ceil(8.0 / (rev / 2)) * rev / 2 + 0.2
            v = S.Video(sd, seed, t0, t0 + want); v.says = ''; self.v = v
        else:
            raise SystemExit('unknown source %s' % kind)

    def frame(self, i):
        v = self.v
        if self.kind in ('plasma', 'metaballs', 'tunnel', 'rose'):
            sq = np.clip(v.canvas(i), 0, 255).astype(np.uint8)
            out = np.full((1920, 1080, 3), 6, np.uint8)
            if v.S >= 1920: out[:] = sq[:, (1920 - 1080) // 2:(1920 + 1080) // 2]
            else: y0 = (1920 - v.S) // 2; out[y0:y0 + v.S] = sq
            return out
        if self.kind == 'cloud':
            return np.ascontiguousarray(v.draw(i, top=False))
        f = np.ascontiguousarray(v.frame(i))                            # the dish fills the width: brought in from the edges,
        z = 0.86; h, w = int(1920 * z) // 2 * 2, int(1080 * z) // 2 * 2       # which some phones crop
        out = np.zeros_like(f); y0, x0 = (1920 - h) // 2, (1080 - w) // 2
        out[y0:y0 + h, x0:x0 + w] = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
        return out


def render(slug, song, kind, out, seconds=7.5, seed=None):
    seed = seed if seed is not None else int(song.get('track') or 1) * 101 + 7
    L = loop_frames(song, seconds); need = (L + XF) / FPS + 0.5
    t0 = loudest(slug, song, need)
    src = Source(kind, slug, seed, t0, t0 + need, L, spb=60.0 / float(song.get('tempo') or 120.0))
    if kind == 'groove':                                               # already a loop: retimed, not cross-faded
        n = src.v.n; full = [cv2.resize(src.frame(i), (OUT_W, OUT_H), interpolation=cv2.INTER_AREA) for i in range(n)]
        L = min(n, L if n > 7.9 * FPS else n); loop = [full[min(n - 1, int(j * n / L))] for j in range(L)]
        small = None
    else:
        frames = [src.frame(i) for i in range(L + XF)]
        small = [cv2.resize(f, (OUT_W, OUT_H), interpolation=cv2.INTER_AREA) for f in frames]
        loop = []
    for i in range(L if small is not None else 0):
        if i < XF:
            u = i / XF; w = u * u * (3 - 2 * u)                        # frame 0 IS the frame after the end; eased over to the real start
            loop.append((small[L + i].astype(np.float32) * (1 - w) + small[i].astype(np.float32) * w + 0.5).astype(np.uint8))
        else: loop.append(small[i])
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (OUT_W, OUT_H), '-r', str(FPS), '-i', '-',
                          '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in loop: p.stdin.write(f.tobytes())
    p.stdin.close()
    if p.wait(): raise SystemExit('ffmpeg failed for %s' % slug)
    return dict(slug=slug, title=song.get('title'), track=song.get('track'), source=kind, seconds=round(L / FPS, 2), window=[t0, round(t0 + L / FPS, 2)],
                seam=check(loop))


def check(loop):
    """How the jump from the last frame back to the first compares with a typical step between frames (1.0 = no seam)."""
    d = lambda a, b: float(np.mean(np.abs(a.astype(np.int16) - b.astype(np.int16))))
    steps = [d(loop[i], loop[i + 1]) for i in range(len(loop) - 1)]
    typical = float(np.median(steps)) or 1e-6
    return round(d(loop[-1], loop[0]) / typical, 2)


def main(argv):
    if not argv or argv[0].startswith('-'): raise SystemExit(__doc__)
    out_dir = argv[0]; os.makedirs(out_dir, exist_ok=True)
    want = [a for a in argv[1:] if not a.startswith('-') and a not in SOURCES and not a.replace('.', '').isdigit()]
    force = argv[argv.index('--source') + 1] if '--source' in argv else None
    secs = float(argv[argv.index('--seconds') + 1]) if '--seconds' in argv else 7.5
    made = []
    for track, slug, song in song_list():
        if want and slug not in want: continue
        kind = force or SOURCES[(track - 1) % len(SOURCES)]
        path = os.path.join(out_dir, '%02d-%s.mp4' % (track, slug))
        r = render(slug, song, kind, path, secs)
        made.append(r); print('%(track)2s %(slug)-24s %(source)-9s %(seconds)5.2fs  seam %(seam).2f' % r, flush=True)
    with open(os.path.join(out_dir, 'canvas.json'), 'w') as fh: json.dump(made, fh, indent=1)
    bad = [r['slug'] for r in made if r['seam'] > 3.0]
    if bad: print('::warning::visible seam in %s' % ', '.join(bad))


if __name__ == '__main__':
    main(sys.argv[1:])
