#!/usr/bin/env python3
"""psychedelic.station, style `paper` (2026-12-22, paused until Dylan has seen the sample): lyric gags in cut paper.

    python studio/paper_video.py SONG_DIR SEED OUT.mp4
    python studio/paper_video.py SONG_DIR SEED SHEET.png --frames 0,60,200     (30 fps frame numbers; --keep DIR saves them full size)

Every phrase of the lyric is its own staged gag, built from sheets of coloured card in Blender (bpy, Cycles: the thickness, the
torn white edges, the fibre and the shadows between the layers are really there) and moved by hand-like stop motion: 12 poses a
second, each held two or three frames, every touched piece set down a hair differently each time. Letters are cut out of the same
six colours and land on the word as it is sung.

  studio/paper/kit.py        card, cutting and tearing, words, timing, the lamp and the camera
  studio/paper/cast.py       Chump (the main character) and the girl, as jointed puppets with swappable faces
  studio/paper/songs/<slug>.py   one song's gags: T0, DUR, WORDS (checked against lines.json), SPAN, build(times, beats) -> scenes

A song needs its own script, because a gag is written, not generated: a song without one exits 3. To add one, copy the shape of
wont_be_the_same_again.py. The script picks the stretch of the song; CQ_WINDOW does not move it.
Env: CQ_PAPER_SCALE (percent, 100), CQ_PAPER_SPP (samples, 3: the denoiser makes it look like 8), CQ_PAPER_CACHE (a folder that keeps
the poses, so a stopped render goes on where it was). A pose takes about half the time of 8 samples."""
import importlib, json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FPS, TPS = 30, 12


def script_of(slug):
    p = os.path.join(HERE, 'paper', 'songs', slug.replace('-', '_') + '.py'); return p if os.path.exists(p) else None


def gag_stretch(slug):
    """(start, end) of the stretch a song's paper gags are written for (studio/paper/songs/<slug>.py), or None."""
    p = script_of(slug)
    if not p: return None
    with open(p, encoding='utf-8') as f: m = re.search(r'^T0, DUR = ([\d.]+), ([\d.]+)', f.read(), re.M)
    return float(m[1]), float(m[1]) + float(m[2])


def times_of(song_dir, mod):
    """The start of every word of the script, from the song's own lines.json (it has to hold the words the gags were written to)."""
    with open(os.path.join(song_dir, 'lines.json')) as f: ws = [w for l in json.load(f) for w in l[1] if mod.SPAN[0] <= w[1] <= mod.SPAN[1]]
    if len(ws) != len(mod.WORDS): raise SystemExit('lines.json has %d words in the script\'s stretch, the script %d' % (len(ws), len(mod.WORDS)))
    for (a, _), b in zip(ws, mod.WORDS):
        if b != '#' and re.sub(r'[^a-z]', '', a.lower()) != b: raise SystemExit('lines.json says %r where the script has %r' % (a, b))
    return [w[1] - mod.T0 for w in ws]


def main():
    song_dir, seed, out = sys.argv[1].rstrip('/'), int(sys.argv[2]), os.path.abspath(sys.argv[3]); slug = os.path.basename(song_dir)
    if not script_of(slug): print('paper: no gags written for %s' % slug); sys.exit(3)
    try: import bpy
    except ImportError:
        if os.environ.get('CQ_BPY_TRIED'): raise
        os.execvpe('python3.11', ['python3.11', os.path.abspath(__file__)] + sys.argv[1:], dict(os.environ, CQ_BPY_TRIED='1'))
    import knobs as K, random
    from paper import kit
    mod = importlib.import_module('paper.songs.' + slug.replace('-', '_')); song = json.load(open(os.path.join(song_dir, 'song.json')))
    K.pick('gags', [slug], random.Random(seed)); tm = times_of(song_dir, mod); beats = [b - mod.T0 for b in song['beat_times'] if mod.T0 - .5 <= b <= mod.T0 + mod.DUR]
    scale = int(os.environ.get('CQ_PAPER_SCALE', 100)); kit.stage(int(os.environ.get('CQ_PAPER_SPP', 3)), scale); scenes = mod.build(tm, beats)
    cr = kit.group(None); cr.rest['z'] = 1000; L, w = kit.glyphs(song['title'].lower() + '  @close__quarters', 17, font=kit.SMALL)
    kit.sheet(cr, kit.rect(w + 32, 37), 'cream', curl=0, cut='torn', edge=5, th=3); [kit.sheet(cr, l, 'plum', z=4, curl=0, th=1, cut='clean') for _, l in L]
    k = 2 / 3; cr.at(540 + (495 - 540) * k, 960 + (222 - 960) * k, r=-.6, s_=k)            # 1000 px up toward the lens and 2/3 the size: the same place on screen, over everything
    for n in cr.kids + [q for c in cr.kids for q in c.kids]: n.o.visible_shadow = False
    N = int(round(mod.DUR * FPS)); tmp = os.environ.get('CQ_PAPER_CACHE') or tempfile.mkdtemp(prefix='paper-'); os.makedirs(tmp, exist_ok=True); s = kit.bpy.context.scene

    def draw(tick):
        p = os.path.join(tmp, '%05d.jpg' % tick)
        if os.path.exists(p): return p
        t = tick / TPS
        for c in scenes:
            on = c.a <= t < c.b
            if on: c.root.show(True); c.pose(t)
            if not on: c.root.at(show=False)
            c.root.flush(on, tick, 1)
        cr.flush(True, 0, 0); s.render.filepath = p; kit.bpy.ops.render.render(write_still=True); return p
    if '--frames' in sys.argv:
        from PIL import Image
        fr = [min(N - 1, int(x)) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; ims = [Image.open(draw(f * TPS // FPS)).convert('RGB') for f in fr]
        if '--keep' in sys.argv:
            d = sys.argv[sys.argv.index('--keep') + 1]; os.makedirs(d, exist_ok=True); [im.save(os.path.join(d, '%03d.jpg' % f), quality=95) for f, im in zip(fr, ims)]
        cols = min(len(ims), 8); tw, th = 270, 480; sh = Image.new('RGB', (cols * tw, -(-len(ims) // cols) * th))
        for i, im in enumerate(ims): sh.paste(im.resize((tw, th), Image.LANCZOS), (i % cols * tw, i // cols * th))
        sh.save(out); shutil.rmtree(tmp); print('sheet', out); return
    t0 = time.time(); lst = os.path.join(tmp, 'l.txt'); n = 0
    with open(lst, 'w') as f:
        for i in range(N): f.write("file '%s'\n" % draw(i * TPS // FPS)); n = max(n, i * TPS // FPS)
        print('paper: %d poses in %.0f s' % (n + 1, time.time() - t0), flush=True)
    master = next(os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e)))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-r', str(FPS), '-f', 'concat', '-safe', '0', '-i', lst, '-ss', '%.3f' % mod.T0, '-t', '%.3f' % (N / FPS), '-i', master, '-map', '0:v', '-map', '1:a', '-vf', 'fps=30,scale=1080:1920:flags=lanczos:out_range=tv,format=yuv420p',
                    '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.06' % (N / FPS - .06), '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-maxrate', '14M', '-bufsize', '28M', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    with open(os.path.splitext(out)[0] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=mod.T0, t1=mod.T0 + N / FPS)), f)
    if not os.environ.get('CQ_PAPER_CACHE'): shutil.rmtree(tmp)
    print('done', out)


if __name__ == '__main__': main()
