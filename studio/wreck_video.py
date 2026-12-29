#!/usr/bin/env python3
"""Four things, the same brick wall, the same swings: which one gets through first? (@physics.bounce.lab, style `wreck`, a film made by hand).

    python studio/wreck_video.py plan OUT_DIR                 the four runs (studio/wreck/sim.py), a minute, no Blender
    python studio/wreck/draw.py OUT_DIR/run.npz steel ...     one room (Blender, about 1 GB; on Actions: wreck_try.yml)
    python studio/wreck_video.py join OUT_DIR ROOMS_DIR OUT.mp4 | sheet OUT_DIR STILLS_DIR OUT.jpg --frames 0,90

A swing lands on every beat of Prologue: steel on one, rubber on two, jelly on three, the melon on four. The song's drums come in on
69.28 s; the sixth swing of the steel is on that bar line, and that is the swing that opens the wall. Real: everything that falls. Chosen: the strength of the
mortar (so that it takes about six swings), the four weights, the aim (the same for all), and the line at 90% that counts as through."""
import json, math, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, 'wreck')]
SONG, DROP, SPB, BARS, FPS = 'prologue', 69.28, 60 / 110, 5, 30
ROOMS = ('steel', 'rubber', 'jelly', 'melon'); NAMES = dict(steel='STEEL', rubber='RUBBER BANDS', jelly='JELLY', melon='WATERMELON')
LINE, MORTAR = .90, 21300.; N = int(round((1 + 4 * BARS + 6) * SPB * FPS)); T0 = DROP - (1 + 4 * BARS) * SPB


def plan(out):
    import sim; o = {}; os.makedirs(out, exist_ok=True)
    for p, nm in enumerate(ROOMS):
        x = p * SPB * FPS; pre = math.ceil(x - 1e-6); r = sim.run(nm, SPB, 8, MORTAR, tail=.5, phase=pre - x); back, pv, L = sim_start(sim, nm); P, V = [], []
        for f in range(pre):                                     # before its clock starts: held back, then let go
            t = f / FPS - p * SPB; th, w = sim.BACK, 0.
            for _ in range(max(0, int((t - (SPB - quarter(sim, L))) / .0005))): w -= 9.81 / L * math.sin(th) * .0005; th += w * .0005
            q = r['pose'][0].copy(); q[0] = [pv[0], pv[1] - L * math.sin(th), pv[2] - L * math.cos(th), math.cos(th / 2), -math.sin(th / 2), 0, 0]; P.append(q); V.append(r['vis'][0])
        r['pose'] = np.concatenate([np.array(P, np.float32).reshape(-1, *r['pose'].shape[1:]), r['pose']])[:N]; r['vis'] = np.concatenate([np.array(V, np.float32).reshape(-1, r['vis'].shape[1]), r['vis']])[:N]; r['open'] = np.concatenate([np.zeros(pre, np.float32), r['open']])[:N]; o['phase_' + nm] = pre - x - pre
        for k, v in r.items(): o[f'{nm}_{k}'] = v
        c = np.argmax(r['open'] >= LINE) if (r['open'] >= LINE).any() else None; print(nm, 'through at', c and round(c / FPS, 2), 'the drop is at', round(DROP - T0, 2), 'ends at', round(float(r['open'][-1]), 2), 'frames', len(r['open']))
    np.savez_compressed(os.path.join(out, 'run.npz'), **o)


def sim_start(sim, nm): x, z = sim.AIM[0]; L = sim.PIV - z; y0 = -(sim.THINGS[nm]['r'] + sim.BY / 2 + .01); return None, (x, y0, sim.PIV), L


def quarter(sim, L):
    th, w, t = sim.BACK, 0., 0.
    while th > 0: w -= 9.81 / L * math.sin(th) * .0005; th += w * .0005; t += .0005
    return t


def dress(ims, i, op, won):
    """The four rooms and what is written over them, 1080 x 1920."""
    from PIL import Image, ImageDraw, ImageFont
    F = lambda s, f='Montserrat-ExtraBold.ttf': ImageFont.truetype(os.path.join(HERE, '..', 'fonts', f), s)
    im = Image.new('RGB', (1080, 1920), (8, 14, 18)); at = [(0, 0), (542, 0), (0, 964), (542, 964)]
    for a, xy in zip(ims, at): im.paste(Image.fromarray(a), xy)
    d = ImageDraw.Draw(im, 'RGBA'); W = (255, 255, 255); K = (10, 14, 18); Y = (255, 200, 40)
    for nm, (x, y) in zip(ROOMS, at):
        v = float(op[nm][i]); y1 = y + (846 if y == 0 else 646); cx = x + 269; w = nm in won and i >= won[nm]; first = won and nm == min(won, key=won.get)
        d.text((cx, y1 - 88), NAMES[nm], font=F(38), fill=W, anchor='mm', stroke_width=5, stroke_fill=K)
        d.text((cx, y1 - 22), ('%d%%' % round(v * 100)), font=F(86), fill=Y if v >= LINE else W, anchor='mm', stroke_width=7, stroke_fill=K)
        b = (x + 60, y1 + 38, x + 478, y1 + 60); d.rounded_rectangle(b, 11, fill=(10, 14, 18, 220)); 
        if v > .03: d.rounded_rectangle((b[0] + 4, b[1] + 4, b[0] + 4 + (b[2] - b[0] - 8) * v, b[3] - 4), 7, fill=Y)
        lx = b[0] + 4 + (b[2] - b[0] - 8) * LINE; d.rectangle((lx - 3, b[1] - 9, lx + 3, b[3] + 9), fill=W)
        if w and first:
            u = min(1, (i - won[nm]) / 6); g = int(6 + 8 * u); d.rectangle((x + g // 2, y + g // 2, x + 537 - g // 2, y + 955 - g // 2), outline=Y, width=g)
            s = int(92 * (1.35 - .35 * u)); d.text((cx, y + 392), 'THROUGH', font=F(s), fill=Y, anchor='mm', stroke_width=9, stroke_fill=K)
    d.text((540, 172), 'SAME WALL. SAME SWINGS.', font=F(56), fill=W, anchor='mm', stroke_width=8, stroke_fill=K); d.text((540, 244), 'which one gets through first?', font=F(50), fill=Y, anchor='mm', stroke_width=8, stroke_fill=K)
    d.text((540, 1036), '♪ Prologue: Before · @close__quarters'.replace('♪ ', ''), font=F(30, 'Montserrat-ExtraBold.ttf'), fill=W, anchor='mm', stroke_width=5, stroke_fill=K)
    return np.asarray(im)


def load(out):
    Z = np.load(os.path.join(out, 'run.npz')); op = {n: Z[n + '_open'] for n in ROOMS}; return op, {n: int(np.argmax(v >= LINE)) for n, v in op.items() if (v >= LINE).any()}


def main():
    m = sys.argv[1]; out = sys.argv[2]
    if m == 'plan': return plan(out)
    from PIL import Image
    op, won = load(out)
    if m == 'sheet':
        fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
        for f in fs: Image.fromarray(dress([np.asarray(Image.open(f'{sys.argv[3]}/still_{n}_{f:04d}.png').convert('RGB')) for n in ROOMS], f, op, won)).save(sys.argv[4].replace('.jpg', f'_{f:04d}.jpg'), quality=93)
        return
    import glob
    rd = []
    for n in ROOMS:
        fs = sorted(glob.glob(f'{sys.argv[3]}/{n}_*.mp4')); lst = f'{out}/{n}.txt'; open(lst, 'w').write(''.join(f"file '{os.path.abspath(f)}'\n" for f in fs))
        rd.append(subprocess.Popen(['ffmpeg', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE))
    song = os.path.join(HERE, 'songs', SONG, 'master.ogg'); dur = N / FPS
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-ss', '%.4f' % T0, '-t', '%.4f' % dur, '-i', song, '-map', '0:v', '-map', '1:a', '-af', f'afade=t=in:d=0.02,afade=t=out:st={dur - .12:.3f}:d=0.12', '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', sys.argv[4]], stdin=subprocess.PIPE)
    for i in range(N):
        ims = [np.frombuffer(p.stdout.read(538 * 956 * 3), np.uint8).reshape(956, 538, 3) for p in rd]; ff.stdin.write(dress(ims, i, op, won).tobytes())
    ff.stdin.close(); ff.wait()
    json.dump(dict(style='wreck', song=SONG, t0=round(T0, 3), drop=DROP, frames=N, through={k: round(v / FPS, 2) for k, v in won.items()}, end={n: round(float(v[-1]), 2) for n, v in op.items()}), open(sys.argv[4].replace('.mp4', '.json'), 'w'), indent=1)


if __name__ == '__main__': main()
