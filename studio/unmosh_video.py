#!/usr/bin/env python3
"""glitch.archive.exe, style `unmosh`: a datamosh that repairs itself on the drop.

    python studio/unmosh_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]        (CQ_WINDOW="t0,t1")

2026-12-21. Every datamosh page breaks a clean picture, ours included, and once it is broken there is nothing left to
wait for (glitch posts: 2-5 s watched). This runs it the other way: frame 0 is wreckage, every kick shoves the pixels a
step closer to where they belong, and on the drop the picture is whole, on the moment worth seeing (our Rocket League
goal, a NASA launch). Then the last half second runs it back to the wreckage, which is frame 0 again.

How: the clip is moshed backwards in time (the P-frame arithmetic of glitch_video.full_step: this frame's motion pushes
whatever is on screen, the residual shows only where the motion failed), starting from the clean frame on the drop and
walking to the start, and the frames are then played forwards. So the footage runs the right way and the pixels really
do flow back to their own places; nothing is cross-faded.

One line is up until the drop (knob `line`, statements, never a question), then what the clip is. Sources (knob
`source`): rocket (our own clips; the goal lands just after the drop) and space (NASA launches and Earth, by name).
A clip is used once by this style (keys `unmosh:<asset>` in studio/used.py); nothing unseen exits 3.
"""
import json, math, os, random, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import used as _used
import glitch_video as G

W, H, FPS = G.W, G.H, G.FPS; HW, HH = G.HW, G.HH
SKIP = 3
BREAK = (2.8, 5.5)                       # seconds of wreckage before the drop: long enough to wonder, never a long wait
AFTER = 3.4                              # at least this much of the whole picture after it
REWIND = 12                              # frames the end takes to run back to the wreckage
LEAD = 0.5                               # rocket: the goal lands this long after the drop
SPACE = re.compile(r'launch|lift.?off|saturn v|antares|titan ii|galileo flyby|earth from orbit', re.I)
LINES = ['this file is broken. it fixes itself on the drop', 'every pixel is on its way back', 'the pixels know where they go',
         'a datamosh, but it heals', 'nothing here is lost yet']


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed)
        song = self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        b0 = int(math.ceil(audio.beat_of_time(song, t0) / 4 - 1e-6)) * 4; at = lambda k: float(audio.time_of_beat(song, b0 + 4 * k))
        self.t0 = at(0); drop = next((k for k in range(1, 12) if at(k) - self.t0 >= BREAK[0]), None)
        if drop is None or at(drop) - self.t0 > BREAK[1] + 1: sys.exit('no bar line for the drop')
        end = next(k for k in range(drop + 1, 24) if at(k) - at(drop) >= AFTER)
        self.D = int(round((at(drop) - self.t0) * FPS)); self.t1 = at(end)
        self.n = int(round((self.t1 - self.t0) * FPS))
        a = audio.load(self.slug, self.t0, self.t1); P = audio.project(self.slug, self.t0, self.t1)
        kicks = [int(round(t * FPS)) for t, _s in (P or {}).get('kick', [])] or [int(k) for k in a['kicks']]
        self.kick = audio.hits(sorted(k for k in kicks if 0 <= k < self.n), self.n, 7.0)
        U = _used.load(); pools = {}
        for src in ('rocket', 'space'):
            lib = [e for e in G.library(src) if not _used.seen(U, 'unmosh:' + e['asset']) and (src == 'rocket' or SPACE.search(e.get('title', '')))]
            pools[src] = [p for p in (self.place(e, src) for e in lib) if p]
        have = [s for s in ('rocket', 'space') if pools[s]]
        if not have: print('skip: no clip left this style has not shown'); sys.exit(SKIP)
        self.source = K.pick('source', have, r, weights=[{'rocket': 3, 'space': 2}[s] for s in have])
        best = sorted(pools[self.source], key=lambda p: -p[2])[:6]
        self.e, self.start, _ = r.choice(best); self.line = K.pick('line', LINES, r, weights=[3, 1, 1, 1, 1])
        self.name = G.name(self.e)
        self.f_line = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 58)
        self.f_credit = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Inter-Medium.otf'), 30)
        self.credit = '%s \u2014 close quarters' % song.get('title', self.slug).lower()
        self.build()

    def place(self, e, src):
        """(clip, the clip second frame 0 shows, score), or None when the clip cannot carry it: the drop frame and
        AFTER seconds past it must exist and be clean picture; before the clip starts, its first frame is held."""
        s = G.survey(e)
        if not s: return None
        fps = G.src_fps(e); dur = s['n'] / fps; post = (self.n - self.D) / FPS; pre = self.D / FPS
        if src == 'rocket':
            if e.get('at') is None or e.get('event') not in ('goal', 'save'): return None
            t = float(e['at']) - LEAD
            if t + post > dur: t = dur - post - 0.05                          # the goal a little later after the drop
            if t < 1.5 or float(e['at']) - t > 2.0: return None
            score = -abs(float(e['at']) - LEAD - t)
        else:
            c = [(float(s['mot'][int(u * fps):int((u + post) * fps)].mean()) * (0.5 + s['sat']), u) for u in np.arange(min(pre, dur - post - 0.1), dur - post, 0.5) if u > 1.5
                 and not s['bad'][int(max(0, u - 1) * fps):int((u + post) * fps)].any()]
            if not c: return None
            score, t = max(c)
        return e, t - pre, score

    def read(self):
        """Every frame of the video's clean picture at half size, cropped 9:16 (rocket: the crop follows the ball)."""
        x0, y0, x1, y1 = G.survey(self.e)['crop']; fps = G.src_fps(self.e); cap = cv2.VideoCapture(G.path_of(self.e)); out = []; pos = -1; f = None
        import rocket_video as RV
        for i in range(self.n):
            t = max(0.0, self.start + i / FPS); want = int(round(t * fps))
            while pos < want:
                ok, g = cap.read()
                if not ok: break
                pos += 1; f = g
            p = f[y0:y1, x0:x1]; h, w = p.shape[:2]; cw = min(w, h * 9 / 16); ch = cw * 16 / 9
            cx = RV.Video.ball_x(self.e, t) * w if self.source == 'rocket' else w / 2
            a = int(np.clip(cx - cw / 2, 0, w - cw)); b = int((h - ch) / 2)
            out.append(np.ascontiguousarray(p[b:b + int(ch), a:a + int(cw)]))
        cap.release(); return out

    def build(self):
        """self.pre: the D wrecked frames, moshed from the drop back to the start and stored in playing order."""
        self.clean = self.read(); half = lambda f: cv2.resize(f, (HW, HH), interpolation=cv2.INTER_AREA).astype(np.float32)
        acc = half(self.clean[self.D]); prev = acc.copy(); pg = G.qgray(self.clean[self.D]); pre = [None] * self.D; F = None; don = self.donor()
        for i in range(self.D - 1, -1, -1):
            cur = half(self.clean[i]); g = G.qgray(self.clean[i]); fl = G.block_flow(pg, g); m = float(np.median(np.hypot(fl[..., 0], fl[..., 1])))
            if m < 0.05 and F is not None: fl = F * 0.9                          # a held frame: the last motion runs on
            if don is not None: fl = fl + don[i]; m = float(np.median(np.hypot(fl[..., 0], fl[..., 1])))
            F = fl; far = (self.D - i) / self.D                                 # 0 at the drop, 1 at frame 0
            gain = min(7.0, max(1.0, 1.5 / max(m, 1e-3))) * (0.5 + 2.6 * float(self.kick[i])) * (0.6 + 0.8 * far)   # still between kicks, a shove on each
            res = cur - G.push(prev, fl if don is None else fl - don[i]); acc = np.clip(G.push(acc, fl * gain) + res * (0.55 if don is None else 0.2) * (1 - 0.5 * far), 0, 255)
            pre[i] = acc.astype(np.uint8); prev, pg = cur, g
        self.pre = pre

    def donor(self):
        """Motion for a slow subject (a rocket climbing dead centre barely moves a block): one of our Rocket League clips'
        motion, one field a frame, the way a mosh borrows another file's P-frames. None for a rocket clip (its own does)."""
        if self.source == 'rocket': return None
        lib = [e for e in G.library('rocket') if e['dur'] * FPS > self.D + 10]
        if not lib: return None
        e = random.Random(self.e['asset'] + self.slug).choice(sorted(lib, key=lambda c: c['asset'])); cap = cv2.VideoCapture(G.path_of(e)); prev, out = None, []
        step = max(1, int(round(G.src_fps(e) / FPS)))
        while len(out) < self.D:
            ok, f = cap.read()
            for _ in range(step - 1): cap.grab()
            if not ok: break
            h, w = f.shape[:2]; cw = int(h * 9 / 16); g = G.qgray(f[:, (w - cw) // 2:(w + cw) // 2])
            if prev is not None: out.append(-G.block_flow(prev, g))
            prev = g
        cap.release(); return out if len(out) == self.D else None

    def picture(self, i):
        """BGR, full size, before words: wreckage, the whole picture, or the run back."""
        back = self.n - REWIND
        if i >= back:
            u = (i - back + 1) / REWIND; f = self.pre[int(round((1 - u) * (self.D - 1)))]
        elif i < self.D: f = self.pre[i]
        else: f = self.clean[i]
        z = 1.0 + (0.05 * math.exp(-(i - self.D) / 5) if self.D <= i < back else 0)          # the drop punches in and settles
        img = cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC if self.D <= i < back else cv2.INTER_LINEAR).astype(np.float32)
        if z > 1.002:
            M = np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]]); img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        if i < self.D or i >= back:
            g = img.mean(-1, keepdims=True); img = g + (img - g) * 1.2
        elif i < self.D + 4: img = img + (255 - img) * 0.5 * (1 - (i - self.D) / 4)          # a flash on the drop
        return img * (1 + 0.08 * self.kick[i])

    def frame(self, i):
        im = Image.fromarray(np.clip(self.picture(i), 0, 255).astype(np.uint8)[..., ::-1].copy()); d = ImageDraw.Draw(im)
        text = self.line if (i < self.D or i >= self.n - REWIND) else self.name if i < self.D + 66 else ''
        rows, cur = [], ''; wide = 820 if d.textlength(text, font=self.f_line) > 1500 else max(560, d.textlength(text, font=self.f_line) * 0.62)   # even rows, no lone last word
        for w in text.split():
            t = (cur + ' ' + w).strip()
            if cur and d.textlength(t, font=self.f_line) > wide: rows.append(cur); cur = w
            else: cur = t
        for k, row in enumerate([x for x in rows + [cur] if x]):
            d.text((W / 2, 330 + 74 * k), row, font=self.f_line, fill=(255, 255, 255), anchor='ms', stroke_width=6, stroke_fill=(0, 0, 0))
        d.text((W / 2, 1476), self.credit, font=self.f_credit, fill=(240, 240, 240), anchor='ms', stroke_width=3, stroke_fill=(0, 0, 0))
        return np.asarray(im)

    def record(self):
        k = 'unmosh:' + self.e['asset']; a = max(0.0, self.start)
        return dict(K.record(), footage=[k], segments=[[k, round(a, 2), round(self.start + self.n / FPS, 2)]], plan=dict(t0=self.t0, t1=self.t1, drop=self.D / FPS, clip=self.name))

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; sheet = Image.new('RGB', (360 * len(fs), 640))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)), (360 * j, 0))
            sheet.save(out); print('sheet', out, self.record(), 'drop frame', self.D, 'frames', self.n); return
        tmp, aud = out[:-4] + '.part.mp4', out[:-4] + '.m4a'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                              '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close()
        if p.wait(): sys.exit('encode failed')
        audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as fh: json.dump(self.record(), fh)
        print('done', out, K.record()['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); a, b = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    Video(sys.argv[1], int(sys.argv[2]), a, b).render(sys.argv[3])
