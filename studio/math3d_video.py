#!/usr/bin/env python3
"""math.explainer, style `math3d`: one maths idea a video, as a solid object turning in the light (Dylan, 2026-12-18:
"we ultimately want ... higher quality 3D").

    python studio/math3d_video.py SONG_DIR SEED OUT.mp4           (CQ_WINDOW="t0,t1": where in the song)
    python studio/math3d_video.py SONG_DIR SEED X --frames 0,3,6  (snapshots at those seconds, no render)
    CQ_KNOBS='{"topic":"hexcut","look":"cream"}' forces knobs.

The question is on frame 0 over the finished object, and stays; the object does the explaining, one step on each of
three bar lines with a few words under it; the formula is typeset only at the end, when it has been seen. 11-15 s,
the last 9 frames fading into frame 0. The picture is three.js through HyperFrames (studio/animkit/skills/math3d).
Topics (studio/math3d_video.py TOPICS; check() proves each claim with numbers before anything is rendered):
  hexcut   a cube cut square to its long diagonal: triangle, then a regular hexagon
  third    three equal pyramids close into a cube, so each is a third of it
  holes    one solid that fills a round, a square and a triangular hole
  cubes    1 + 8 + 27 + 64 cubes lie down into a 10 x 10 square
  mobius   a band with a half twist, cut down the middle, is still one band
Knobs: topic (the subject), look (ink, cream, plum)."""
import json, math, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K

FPS = 30
LOOKS = ['ink', 'cream', 'plum']
F = lambda a, b: '<span class="f"><i>%s</i><i>%s</i></span>' % (a, b)
TOPICS = {
    'hexcut': dict(hook='can you cut a hexagon out of a cube?', says=['cut across a corner: a triangle', 'keep going: six sides', 'halfway: all six are equal'],
                   math='side = ' + F('edge', '√<span class="r">2</span>'), note='a perfect hexagon, inside every cube'),
    'third': dict(hook='why is a pyramid a third of its box?', says=['a square base, a point in the corner', 'turn it. turn it again', 'three of them. no gaps'],
                  math='V = ' + F('1', '3') + ' a<sup>2</sup> h', note='three equal pyramids make the whole box'),
    'holes': dict(hook='one shape. three different holes', says=['a circle', 'a square', 'a triangle'],
                  math='1 solid, 3 outlines', note='it fills every one of them exactly'),
    'cubes': dict(hook='add up cubes and you get a square', says=['1 + 8 = 9', '1 + 8 + 27 = 36', '1 + 8 + 27 + 64 = 100'],
                  math='1<sup>3</sup> + 2<sup>3</sup> + 3<sup>3</sup> + 4<sup>3</sup> = 10<sup>2</sup>', note='always the square of 1 + 2 + 3 + 4 + …'),
    'mobius': dict(hook='cut this loop in half. how many pieces?', says=['it has one half twist', 'follow one piece all the way round', 'it comes back as the other half'],
                   math='1 piece', note='a Möbius strip, cut down the middle'),
}


def check(topic):
    """The claim of a topic, worked out from the same definition the scene draws. Raises when it is not so."""
    if topic == 'hexcut':                                          # x + y + z = 0 through the cube [-1, 1]^3
        mids = [(1, 0, -1), (1, -1, 0), (0, -1, 1), (-1, 0, 1), (-1, 1, 0), (0, 1, -1)]
        sides = [math.dist(a, b) for a, b in zip(mids, mids[1:] + mids[:1])]; radii = [math.dist(m, (0, 0, 0)) for m in mids]
        assert all(sum(m) == 0 and max(map(abs, m)) == 1 for m in mids)
        assert max(sides) - min(sides) < 1e-12 and max(radii) - min(radii) < 1e-12 and abs(sides[0] - 2 / math.sqrt(2)) < 1e-12
    elif topic == 'third':                                         # apex 0, bases x = 1, y = 1, z = 1: a point belongs to the pyramid of its largest coordinate
        r = random.Random(1); n = [0, 0, 0]
        for _ in range(30000): p = [r.random() for _ in range(3)]; n[p.index(max(p))] += 1
        assert max(abs(c / 30000 - 1 / 3) for c in n) < 0.012 and abs(sum(1 / 3 for _ in range(3)) - 1) < 1e-12
    elif topic == 'holes':                                         # disc of radius 1, height from -1 to 1 - 2|x|
        zs = [i / 200 for i in range(-200, 201)]
        for h in (-1, -0.5, 0, 0.5, 0.99):
            half = (1 - h) / 2                                     # how wide it is at height h: a triangle from the side
            assert abs(max(abs(x) for x in zs if 1 - 2 * abs(x) >= h - 1e-9) - half) < 0.006
            assert max(z for z in zs if z * z <= 1 and 1 - 0 >= h) == 1       # over x = 0 it is full width at every height: a square from the front
    elif topic == 'cubes':
        for n in range(1, 30): assert sum(k ** 3 for k in range(1, n + 1)) == (n * (n + 1) // 2) ** 2
        assert (1 + 2 + 3 + 4) ** 2 == 100 and [1 + 8, 1 + 8 + 27, 1 + 8 + 27 + 64] == [9, 36, 100]
    elif topic == 'mobius':                                        # going round once lands on the other side of the cut, twice comes home
        at = lambda th, w: ((1.5 + w * math.cos(th / 2)) * math.cos(th), w * math.sin(th / 2), (1.5 + w * math.cos(th / 2)) * math.sin(th))
        assert math.dist(at(2 * math.pi, 0.3), at(0, -0.3)) < 1e-9 and math.dist(at(4 * math.pi, 0.3), at(0, 0.3)) < 1e-9
    else: raise KeyError(topic)


def marks(beats, want=(2.4, 5.2, 8.0, 10.8), tail=3.2):
    """The four turning points and the end, each on a bar line within 0.75 s of where it is wanted, else the nearest
    beat. beats: [(number, seconds from the start)]."""
    out = []
    for w in want:
        bars = [t for b, t in beats if b % 4 == 0 and abs(t - w) <= 0.75]
        out.append(round(min(bars or [t for _, t in beats], key=lambda t: abs(t - w)), 3))
    return out, round(out[-1] + tail, 2)


def main():
    import beat as audio
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    r = random.Random(seed * 7919 + 101)
    topic = K.pick('topic', list(TOPICS), r); look = K.pick('look', LOOKS, r, weights=[3, 2, 2]); check(topic)
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 40.0
    song = json.load(open(os.path.join(song_dir, 'song.json'))); slug = os.path.basename(os.path.normpath(song_dir))
    b0 = math.ceil(audio.beat_of_time(song, t0) / 4) * 4; ts = audio.time_of_beat(song, b0)
    beats = [(b, audio.time_of_beat(song, b0 + b) - ts) for b in range(1, 80)]; beats = [x for x in beats if x[1] < 20]
    m, dur = marks(beats)
    master = next(os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e)))
    import soundfile as sf
    if ts + dur > sf.info(master).duration: print('skip: the song ends inside the video'); sys.exit(3)
    T = TOPICS[topic]
    tmp = tempfile.mkdtemp(prefix='math3d-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json')
    json.dump(dict(topic=topic, look=look, marks=m, beats=[round(t, 3) for _, t in beats if t < dur], dur=dur, hook=T['hook'], says=T['says'], math=T['math'], note=T['note'],
                   credit='♪ %s — %s' % (song.get('title', slug), song.get('artist', 'Close Quarters')), out=vid), open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    build = [sys.executable, os.path.join(HERE, 'animkit', 'skills', 'math3d', 'build.py'), sj]
    if '--frames' in sys.argv:
        q = subprocess.run(build + ['--snap', sys.argv[sys.argv.index('--frames') + 1]], env=env, capture_output=True, text=True)
        print(q.stdout[-600:], q.stderr[-1500:]); print(topic, look, 'marks', m, 'dur', dur, 'snaps in', sj[:-5] + '.snaps'); return
    q = subprocess.run(build, env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('math3d scene failed:\n' + q.stdout[-2000:] + q.stderr[-2000:])
    aud = os.path.join(tmp, 'a.m4a'); audio.audio_clip(slug, ts, ts + dur, aud)
    first = os.path.join(tmp, 'f0.png'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-frames:v', '1', first], check=True)
    fade = '[1:v]format=rgba,fade=t=in:st=%.3f:d=0.3:alpha=1[f];[0:v][f]overlay=shortest=1,format=yuv420p[v]' % (dur - 0.3)      # the last 9 frames fade into frame 0: it loops
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-loop', '1', '-framerate', str(FPS), '-t', '%.2f' % dur, '-i', first, '-i', aud, '-filter_complex', fade, '-map', '[v]', '-map', '2:a',
                        '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '20'), '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if p.returncode: sys.exit('mux failed: ' + p.stderr[-800:])
    json.dump(dict(K.record(), plan=dict(t0=round(ts, 3), t1=round(ts + dur, 3))), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, K.record()['knobs'], '%.1f s' % dur)


if __name__ == '__main__':
    main()
