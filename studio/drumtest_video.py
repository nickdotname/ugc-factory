#!/usr/bin/env python3
"""@8bit.tests, style `drumtest` (2026-12-30, Dylan: more playing the part to the song, "feet ones" too): CAN YOU PLAY THIS DRUM PART?
Your own hands and foot seen from above, the song's real kick, snare and hi-hat (its Ableton session) coming down three lanes. Level 1 is
the foot, level 2 adds the left hand, level 3 the right, and then you are playing the actual drums of the song. The record plays whole.

    python studio/drumtest_video.py studio/songs/talk SEED OUT.mp4 [--frames 0,40,90]"""
import json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, 'pixscene'), HERE]
import kit
from kit import text, outline, sheet, put, shade, mix, dark, light, INK, PAPER, LW, LH, W, H, FPS
# tracks of the session, the beat the video starts on and how many beats each level lasts. The three hits a person can really play
SONGS = dict(talk=dict(kick='19', snare='18', hat='16', start=80, levels=(8, 16, 16)),
             # no drum tracks in the session: the hits as they are in the drum stem, from beat 108 (72.12 s), an old straight groove
             **{'subway-maintenance': dict(start=108, levels=(4, 4, 8), hits=dict(kick=[0, 2, 4, 6, 6.75, 8, 10, 12, 14, 16, 18], snare=[1, 3, 5, 6.25, 7, 9, 10.25, 11, 13, 13.75, 14.25, 15, 17, 19], hat=[8.5, 9, 9.5, 10, 11, 11.5, 12.5, 13, 13.5, 15, 15.5, 16.5, 17]))})
PALS = [dict(bg=(176, 156, 246), dot=(160, 138, 234), lane=(46, 34, 66), foot=(232, 66, 74), slv=(64, 118, 220)), dict(bg=(112, 206, 214), dot=(92, 190, 200), lane=(40, 36, 74), foot=(255, 138, 60), slv=(214, 72, 120))]
X = dict(snare=68, kick=165, hat=262); C = dict(snare=(255, 110, 150), kick=(255, 214, 80), hat=(120, 230, 170)); NAME = dict(snare='LEFT HAND', kick='FOOT', hat='RIGHT HAND'); PADY = 352; TOP = 178; SKIN = (206, 142, 100)
LV = [('LEVEL 1', 'JUST YOUR FOOT'), ('LEVEL 2', '+ LEFT HAND'), ('LEVEL 3', '+ RIGHT HAND')]


def hand(slv, right):
    s, d = sheet(92, 340)                                                    # a left hand, palm down, fingers up
    for x, y, h in ((14, 34, 60), (29, 14, 78), (45, 8, 84), (61, 18, 76)): d.rounded_rectangle((x, y, x + 13, y + h), 6, fill=SKIN)
    d.polygon([(70, 104), (84, 74), (90, 78), (88, 92), (74, 128)], fill=SKIN); d.rounded_rectangle((13, 72, 75, 146), 14, fill=SKIN); d.rectangle((22, 130, 66, 176), fill=SKIN); d.rounded_rectangle((14, 160, 74, 339), 6, fill=slv)
    s = shade(s, light(SKIN, .3), None, lambda m: [m.rectangle((x, y, x + 2, y + h), fill=255) for x, y, h in ((17, 40, 40), (32, 20, 56), (48, 14, 62), (64, 24, 54))])
    s = shade(s, light(SKIN, .55), None, lambda m: [m.rounded_rectangle((x + 3, y + 2, x + 10, y + 10), 3, fill=255) for x, y in ((14, 34), (29, 14), (45, 8), (61, 18))])
    s = shade(s, dark(SKIN, .28), None, lambda m: [m.line((x, 78, x, 98), fill=255) for x in (28, 44, 60)]); s = shade(s, light(slv, .3), None, lambda m: m.rectangle((14, 160, 74, 168), fill=255)); s = shade(s, dark(slv, .25), None, lambda m: m.rectangle((66, 169, 74, 339), fill=255))
    s = outline(s); return s.transpose(Image.FLIP_LEFT_RIGHT) if right else s


def shoe(col):
    s, d = sheet(66, 340); d.rounded_rectangle((9, 4, 57, 74), 23, fill=PAPER); d.rounded_rectangle((12, 40, 54, 150), 16, fill=col); d.rounded_rectangle((14, 8, 52, 52), 19, fill=light(col, .12)); d.rounded_rectangle((17, 110, 49, 339), 8, fill=(52, 72, 128))
    s = shade(s, PAPER, None, lambda m: [m.rectangle((23, y, 43, y + 3), fill=255) for y in (54, 64, 74, 84)]); s = shade(s, dark(col, .3), None, lambda m: (m.rectangle((49, 56, 54, 112), fill=255), m.rectangle((14, 100, 52, 103), fill=255))); s = shade(s, (84, 106, 168), None, lambda m: (m.rectangle((17, 112, 49, 120), fill=255), m.rectangle((21, 121, 23, 339), fill=255)))
    return outline(s)


class Video:
    def __init__(s, d, seed):
        s.d = d; s.slug = os.path.basename(d.rstrip('/')); c = SONGS[s.slug]; s.p = PALS[seed % len(PALS)]
        with open(os.path.join(d, 'song.json')) as f: g = json.load(f)
        s.title = g.get('title', s.slug); s.beats = sum(c['levels']); s.at = np.cumsum((0,) + c['levels']); s.on = dict(kick=0, snare=s.at[1], hat=s.at[2])
        if 'hits' in c: s.B = 60 / g['tempo']; s.t0 = g['beat_times'][c['start']]; s.hits = c['hits']
        else:
            with open(os.path.join(d, 'project_hits.json')) as f: j = json.load(f)
            T = {t['name'].split('-')[0]: t.get('notes') for t in j['tracks'] if t.get('notes')}; s.B = 60 / j['tempo'] * j['scale']; s.t0 = j['offset_sec'] + c['start'] * s.B; s.hits = {k: sorted({round(n[0] - c['start'], 3) for n in T[c[k]] if 0 <= n[0] - c['start'] < s.beats + 4}) for k in ('kick', 'snare', 'hat')}
        s.n = int(round(s.beats * s.B * FPS))
        s.limb = dict(snare=hand(s.p['slv'], False), hat=hand(s.p['slv'], True), kick=shoe(s.p['foot'])); s.bg = Image.new('RGB', (LW, LH), s.p['bg']); g = ImageDraw.Draw(s.bg)
        for y in range(0, LH, 18):
            for x in range((y // 18 % 2) * 9, LW, 18): g.rectangle((x, y, x + 3, y + 3), fill=s.p['dot'])

    def pad(s, d, k, h, live):
        x, y = X[k], PADY; r = 40 - int(3 * h); c = C[k] if live else mix(s.p['bg'], s.p['lane'], .35)
        if k == 'kick': d.rounded_rectangle((x - 27, y - 44, x + 27, y + 46), 8, fill=INK); d.rounded_rectangle((x - 25, y - 42, x + 25, y + 44), 7, fill=c); [d.rectangle((x - 18, q, x + 18, q + 3), fill=dark(c, .3)) for q in range(y - 34, y + 36, 10)]
        else:
            d.ellipse((x - r - 2, y - r - 2, x + r + 2, y + r + 2), fill=INK); d.ellipse((x - r, y - r, x + r, y + r), fill=c)
            if k == 'snare': d.ellipse((x - r + 6, y - r + 6, x + r - 6, y + r - 6), fill=PAPER if live else light(c, .3))
            else: [d.ellipse((x - q, y - q, x + q, y + q), outline=dark(c, .25)) for q in (r - 7, r - 14, r - 21)]; d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=dark(c, .35))

    def small(s, i):
        b = i / FPS / s.B; lv = int(np.searchsorted(s.at, b + 1e-6, 'right')) - 1; lv = min(lv, 2); im = s.bg.copy(); d = ImageDraw.Draw(im); P = {}
        for k in ('snare', 'kick', 'hat'):
            x = X[k]; live = b >= s.on[k] - 1e-6; soon = b >= s.on[k] - 4; past = [q for q in s.hits[k] if q <= b + 1e-6]; h = math.exp(-5.5 * (b - past[-1])) if live and past and past[-1] >= s.on[k] - 1e-6 else 0
            nxt = [q for q in s.hits[k] + [s.beats] if q > b + 1e-6 and q >= s.on[k]]; lift = 1 - h if h > .02 else 1.
            if nxt and nxt[0] - b < .16: lift = min(lift, (nxt[0] - b) / .16)
            P[k] = (live, h, lift if live else 1.); d.rounded_rectangle((x - 31, TOP - 2, x + 31, PADY + 20), 8, fill=INK); d.rounded_rectangle((x - 29, TOP, x + 29, PADY + 20), 7, fill=s.p['lane'] if live or soon else mix(s.p['lane'], s.p['bg'], .35)); d.line((x, TOP + 6, x, PADY), fill=mix(s.p['lane'], PAPER, .12))
            for q in s.hits[k]:
                u = q - b
                if 0 < u < 3.2 and q >= s.on[k]: y = PADY - u * (PADY - TOP) / 3.2; d.rounded_rectangle((x - 23, y - 8, x + 23, y + 8), 5, fill=INK); d.rounded_rectangle((x - 21, y - 6, x + 21, y + 6), 4, fill=C[k]); d.rectangle((x - 16, y - 4, x + 10, y - 3), fill=light(C[k], .6))
            if not live and not soon: w = 'LEVEL %d' % (2 if k == 'snare' else 3); text(im, w, x, TOP + 26, 1, mix(s.p['lane'], PAPER, .75))
            s.pad(d, k, h, live)
            if h > .08: r = int(42 + 20 * (1 - h)); d.ellipse((x - r, PADY - r, x + r, PADY + r), outline=C[k], width=max(1, int(5 * h)))
        for k in ('kick', 'snare', 'hat'):
            live, h, up = P[k]; sp = s.limb[k]; x = X[k] - sp.width // 2; y = (PADY - 22 if k == 'kick' else PADY - 24) + int(round(16 * up)) + (0 if live else 58)
            if not live: a = np.array(sp); a[..., :3] = (a[..., :3] * .45 + np.array(s.p['bg']) * .55).astype(np.uint8); sp = Image.fromarray(a)
            else: sh = Image.new('L', sp.size, 0); sh.paste(70, (0, 0), sp.split()[3]); im.paste(INK, (x + int(6 * up), y + int(9 * up)), sh)
            put(im, sp, x, y); text(im, NAME[k], X[k], 470, 1, PAPER if live else light(s.p['bg'], .5), edge=INK if live else None)
        [text(im, l, 165, 88 + 29 * q, 3, PAPER, edge=INK, drop=INK) for q, l in enumerate(['CAN YOU PLAY', 'THIS DRUM PART?'])]; a, t = LV[lv]; q = b - s.at[lv]; ps = q < .25 and lv; end = lv == 2 and b >= s.at[2] + 8; t = "THE REAL DRUM PART!" if end else t
        text(im, a + ': ' + t if not end else t, 165, 153, 2, C['kick'] if not ps else PAPER, edge=INK); text(im, '%s - CLOSE QUARTERS' % s.title, 165, 490, 1, PAPER, edge=INK); return im

    def frame(s, i): return np.array(s.small(i % s.n).resize((W, H), Image.NEAREST))


if __name__ == '__main__':
    v = Video(sys.argv[1], int(sys.argv[2])); out = sys.argv[3]
    if '--frames' in sys.argv:
        fs = [int(x) for x in sys.argv[-1].split(',')]; Image.fromarray(np.hstack([np.array(v.small(f).resize((540, 960), Image.NEAREST)) for f in fs])).save(out); print(v.n, v.t0, {k: len(x) for k, x in v.hits.items()}); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-ss', '%.4f' % v.t0, '-t', '%.4f' % (v.n / FPS), '-i', os.path.join(v.d, 'master.ogg'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-af', 'volume=-1dB', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(v.n): p.stdin.write(v.frame(i).tobytes())
    p.stdin.close(); sys.exit(p.wait())
