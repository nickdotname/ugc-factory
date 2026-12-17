#!/usr/bin/env python3
"""The postcard format of nyc.daily.aesthetic (pass 10, 2026-12-17): a run of moving postcard moments
(studio/planet/moments.py, each a 2-3 s shot rendered at 12 fps) cut on the song's bars, with the trend's line at the
top ("how new york must feel like..."), or a story episode with its subtitles. No HUD.

    python studio/postcard_video.py PLAN.json OUT.mp4

PLAN.json: {"song": "talk", "section": 1, "line": "how new york must feel like...", "style": "pixel",
            "shots": ["/path/to/shots/pizza", ...]}                 (a montage)
           {"song": "talk", "section": 1, "episode": "/path/to/shots/fitted", "line": "..."}   (an episode)
A shot dir holds f0000.png ... and shot.json (moments.py writes both). Frames are doubled to 24 fps by motion
interpolation, scaled to 1080x1920, cut to whole beats; the song's own master under it.
"""
import json, os, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
W, H, FPS = 1080, 1920, 24
PIX = os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'); SUB = os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf')
SERIF = os.path.join(REPO, 'fonts', 'Fraunces-Italic.ttf')


def run(cmd): subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def pixel_line(text, y_frac=0.075, fill=(255, 236, 70), shade=(30, 18, 4)):
    """The trend's line: a 12 px monospace rasterised without smoothing and blown up hard-edged, outlined, with a drop
    shadow; two rows when long."""
    f = ImageFont.truetype(PIX, 12); words = text.split(); rows = [text]
    if len(text) > 24:
        best = None
        for k in range(1, len(words)):
            a, b = ' '.join(words[:k]), ' '.join(words[k:]); m = max(len(a), len(b))
            if best is None or m < best[0]: best = (m, [a, b])
        rows = best[1]
    smalls = []
    for row in rows:
        adv = [int(round(f.getlength(c))) for c in row]
        sm = Image.new('L', (sum(adv) + 6, 18), 0); d = ImageDraw.Draw(sm); d.fontmode = '1'; x = 1
        for c, a in zip(row, adv): d.text((x, 1), c, font=f, fill=255); x += a
        bx = sm.getbbox(); smalls.append(sm.crop((bx[0], 0, bx[2], 18)) if bx else sm)
    scale = max(3, min(6, int(980 // max(s.width for s in smalls))))
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); lh = 15 * scale; y0 = int(y_frac * H)
    for k, sm in enumerate(smalls):
        big = sm.resize((sm.width * scale, sm.height * scale), Image.NEAREST); x0 = (W - big.width) // 2; y = y0 + k * lh
        edge = big.filter(ImageFilter.MaxFilter(2 * (scale // 2) + 1))
        L.paste(Image.new('RGBA', big.size, (*shade, 255)), (x0 + scale, y + scale), edge)
        L.paste(Image.new('RGBA', big.size, (*shade, 255)), (x0, y), edge)
        L.paste(Image.new('RGBA', big.size, (*fill, 255)), (x0, y), big)
    return L


def serif_line(text, y_frac=0.08):
    """The other look of the line: white italic serif with a soft dark shadow (the Hong Kong reel's mood, our font)."""
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); f = ImageFont.truetype(SERIF, 64)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.text((W // 2 + 3, int(y_frac * H) + 4), text, font=f, fill=(0, 0, 0, 200), anchor='mt'); sh = sh.filter(ImageFilter.GaussianBlur(4))
    L = Image.alpha_composite(L, sh); d = ImageDraw.Draw(L)
    d.text((W // 2, int(y_frac * H)), text, font=f, fill=(250, 248, 240, 255), anchor='mt', stroke_width=2, stroke_fill=(20, 20, 20, 255))
    return L


def subtitle(text, y_frac=0.8):
    """A story line at the bottom, as the episode reels do it: bold yellow, a black outline, centred, wrapped."""
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); f = ImageFont.truetype(SUB, 54)
    words = text.split(); rows, cur = [], ''
    for w_ in words:
        nx = (cur + ' ' + w_).strip()
        if f.getlength(nx) > W * 0.82 and cur: rows.append(cur); cur = w_
        else: cur = nx
    rows.append(cur)
    for k, row in enumerate(rows):
        d.text((W // 2, int(y_frac * H) + k * 66), row, font=f, fill=(255, 228, 40, 255), anchor='mt', stroke_width=5, stroke_fill=(0, 0, 0, 255))
    return L


def song_start(song, section):
    """A downbeat at the start of the section (bars counted from the song's first beat)."""
    bt = song['beat_times']; sec = song['sections'][min(section, len(song['sections']) - 1)]['start']
    i = min(range(len(bt)), key=lambda j: abs(bt[j] - sec)); i -= i % 4
    return bt[i], 60.0 / song['tempo']


def shot_clip(d, out, dur, tmp):
    """One shot: 12 fps frames to 24 fps (motion-interpolated), 1080x1920, `dur` seconds from its start."""
    run(['ffmpeg', '-y', '-framerate', '12', '-i', os.path.join(d, 'f%04d.png'), '-vf',
         'minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,scale=%d:%d:flags=lanczos,unsharp=5:5:0.35' % (W, H),
         '-t', '%.3f' % dur, '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-an', out])


def main():
    plan = json.load(open(sys.argv[1])); out = sys.argv[2]
    song_dir = os.path.join(HERE, 'songs', plan['song']); song = json.load(open(os.path.join(song_dir, 'song.json')))
    t0, beat = song_start(song, plan.get('section', 1))
    if plan.get('t0') is not None:                           # a nightly window: start on the first downbeat at or after it
        bt = song['beat_times']; i = next((j for j in range(len(bt)) if bt[j] >= float(plan['t0']) - 0.05), 0); i += (-i) % 4
        t0 = bt[min(i, len(bt) - 1)]
    tmp = tempfile.mkdtemp(prefix='pcv_'); parts = []; overlays = []; total = 0.0
    if plan.get('episode'):
        d = plan['episode']; meta = json.load(open(os.path.join(d, 'shot.json'))); dur = meta['dur']
        p = os.path.join(tmp, 'ep.mp4'); shot_clip(d, p, dur, tmp); parts.append(p); total = dur
        for b in meta['beats']:
            if b.get('sub'): overlays.append((subtitle(b['sub']), b['t0'] + 0.08, b['t0'] + b['dur'] - 0.05))
    else:
        for d in plan['shots']:
            meta = json.load(open(os.path.join(d, 'shot.json')))
            n = max(1, int(min(meta['dur'] - 0.15, plan.get('shot_len', 2.4)) / beat)); dur = n * beat
            if dur > meta['dur'] - 0.1: dur = (n - 1) * beat
            p = os.path.join(tmp, 's%02d.mp4' % len(parts)); shot_clip(d, p, dur, tmp); parts.append(p); total += dur
    if plan.get('line'):
        L = pixel_line(plan['line']) if plan.get('style', 'pixel') == 'pixel' else serif_line(plan['line'])
        overlays.insert(0, (L, 0.0, total))
    lst = os.path.join(tmp, 'list.txt'); open(lst, 'w').write(''.join("file '%s'\n" % p for p in parts))
    body = os.path.join(tmp, 'body.mp4'); run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', body])
    cmd = ['ffmpeg', '-y', '-i', body, '-ss', '%.3f' % t0, '-t', '%.3f' % total, '-i', os.path.join(song_dir, 'master.ogg')]
    fc = []; last = '0:v'
    for k, (img, a, b) in enumerate(overlays):
        pth = os.path.join(tmp, 'ov%02d.png' % k); img.save(pth); cmd += ['-i', pth]
        fc.append('[%s][%d:v]overlay=0:0:enable=\'between(t,%.3f,%.3f)\'[v%d]' % (last, k + 2, a, b, k)); last = 'v%d' % k
    fc.append('[1:a]afade=t=in:d=0.08,afade=t=out:st=%.3f:d=0.7[a]' % max(0, total - 0.7))
    cmd += ['-filter_complex', ';'.join(fc), '-map', '[%s]' % last if overlays else '0:v', '-map', '[a]', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
            '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-r', str(FPS), '-shortest', '-movflags', '+faststart', out]
    run(cmd); shutil.rmtree(tmp, ignore_errors=True)
    print('%s  %.1fs  %s' % (out, total, plan['song']))


if __name__ == '__main__':
    main()
