#!/usr/bin/env python3
"""nostalgia.hub.vhs: a liminal place, one slow push toward the one thing in it, set to a stretch of a song.

    python studio/dream_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/dream_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

The place is built and rendered once in Blender (studio/dream/scenes.py: doorway, hill, pool; knob `scene`), a still a
little larger than the screen with a second picture saying how far every pixel is and where the water is. This file
moves it: a slow push in with the near things sliding more than the far ones (the distance picture), water that
shimmers, the bright thing glowing a little more on each kick, fine grain. No words but the song credit; nothing
flashes. Why and what it copies: docs/brain/reviews/2026-12-08.md (the posts that lead "liminal spaces").
"""
import json, os, random, subprocess, sys, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'dream'))
import beat as audio
import knobs as K

W, H, FPS = 1080, 1920, 30
SCENES = ['doorway', 'hill', 'pool']
PUSH = 1.14                                   # how far the picture has grown by the last frame
SAFE_BOTTOM = 420
# The line over the picture (knob `words`: line 3 in 4, none 1 in 4). Dylan, 2026-12-08, on the first samples: "they
# need something more over it ... stuff like 'do you remember this from a dream'". Said to one person, about a place
# they half know; never an ask to comment, tag or follow. A scene's own lines come up as often as the general ones.
LINES = {
    'any': ['do you remember this from a dream?', 'you have been here before', 'nobody else remembers this place',
            'it looks smaller than you remember', 'you were six the last time you saw this', 'this is where you always wake up',
            'you can stay as long as you like', 'it was always this quiet'],
    'doorway': ['you left this light on', 'do you remember where this door goes?', 'it only shows up at dusk', 'someone is still waiting inside'],
    'hill': ['the door was not here yesterday', 'you dreamed about this hill as a kid', 'it has never been locked', 'you already know what is behind it'],
    'pool': ['the pool from the dream you keep having', 'everyone went home years ago', 'you learned to swim here, remember?', 'the lights never went off'],
}


class Video:
    def __init__(self, song_dir, seed, t0, t1, small=False):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed); self.seed = seed
        self.scene = K.pick('scene', SCENES, r)
        self.words = K.pick('words', ['line', 'line', 'line', 'none'], r)
        own = r.random() < 0.5; self.line = r.choice(LINES[self.scene] if own else LINES['any']) if self.words == 'line' else ''
        a = audio.load(self.slug, t0, t1); self.n = a['n']
        self.kick = audio.hits([int(k) for k in a['kicks'] if 0 <= int(k) < self.n], self.n, 7.0)
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        sans = next((p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/Library/Fonts/Arial Unicode.ttf') if os.path.exists(p)), None)
        self.font = ImageFont.truetype(sans, 30) if sans else ImageFont.load_default()
        serif = os.path.join(REPO, 'fonts', 'Fraunces.ttf')
        self.f_line = ImageFont.truetype(serif, 62) if os.path.exists(serif) else self.font
        self.still(small)

    def still(self, small):
        """Render the place (or take it from CQ_DREAM_CACHE, where a sheet and its video can share one render)."""
        cache = os.environ.get('CQ_DREAM_CACHE') or os.path.join('/tmp', 'dream-%d' % os.getpid()); os.makedirs(cache, exist_ok=True)
        w, h, spp = (621, 1104, 20) if small else (1242, 2208, 48)
        png = os.path.join(cache, '%s-%d-%d.png' % (self.scene, self.seed, w))
        if not (os.path.exists(png) and os.path.exists(png[:-4] + '_aux.png')):
            t = time.time()
            r = subprocess.run([sys.executable, os.path.join(HERE, 'dream', 'scenes.py'), self.scene, str(self.seed), png, str(w), str(h), str(spp)], capture_output=True, text=True)
            if r.returncode or not os.path.exists(png): sys.exit('the place did not render: ' + (r.stderr or r.stdout)[-600:])
            print('rendered %s in %.0f s' % (self.scene, time.time() - t), flush=True)
        self.img = cv2.cvtColor(cv2.imread(png), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        aux = cv2.imread(png[:-4] + '_aux.png').astype(np.float32) / 255.0            # BGR: red = distance, green = water
        if self.img.shape[0] != 2208:
            self.img = cv2.resize(self.img, (1242, 2208), interpolation=cv2.INTER_CUBIC); aux = cv2.resize(aux, (1242, 2208), interpolation=cv2.INTER_NEAREST)
        self.far = cv2.GaussianBlur(aux[..., 2], (0, 0), 9)                            # soft, so an edge is not torn where near meets far
        self.wet = cv2.GaussianBlur((aux[..., 1] > 0.5).astype(np.float32), (0, 0), 1.5)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); self.X, self.Y = xx, yy
        hot = np.clip(self.img.max(-1) - 0.78, 0, 1) * 4.0                              # what glows: the brightest things
        self.glow = cv2.GaussianBlur(self.img * hot[..., None], (0, 0), 38)
        self.grain = [np.random.default_rng(self.seed + k).normal(0, 1, (H // 2, W // 2)).astype(np.float32) for k in range(6)]

    def frame(self, i):
        u = i / max(1, self.n - 1); e = u * u * (3 - 2 * u); t = i / FPS
        z = 1.0 + (PUSH - 1.0) * (0.15 * u + 0.85 * e)                                  # slow in, slow out
        sx = 1242 / W / z; cx, cy = 621.0, 1104.0
        mx = cx + (self.X - W / 2) * sx; my = cy + (self.Y - H / 2) * sx
        far = cv2.remap(self.far, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        wet = cv2.remap(self.wet, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        near = 1.0 - np.clip(far * 3.0, 0, 1)                                           # 1 right in front of us
        mx = mx + float(9.0 * np.sin(2 * np.pi * u * 0.5)) * near                           # the near things slide as we drift
        my = my - (12.0 * e) * near                                                     # and drop away under us as we go in
        amp = wet * (1.5 + 7.0 * near)                                                  # water: the reflection wobbles
        mx = mx + amp * np.sin(self.Y * 0.045 + 2.3 * t) * 0.8 + amp * 0.5 * np.sin(self.Y * 0.11 - 3.1 * t + self.X * 0.01)
        my = my + amp * 0.6 * np.sin(self.X * 0.02 + 1.7 * t)
        mx, my = mx.astype(np.float32), my.astype(np.float32)
        img = cv2.remap(self.img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        g = cv2.remap(self.glow, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        img = img + g * (0.30 + 0.45 * float(self.kick[i]))                             # the light breathes on the kick
        img = img + cv2.resize(self.grain[i % 6], (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * 0.014
        out = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)); d = ImageDraw.Draw(out)
        if self.line: self.say(out, d)
        d.text((96, H - SAFE_BOTTOM - 24), self.credit, font=self.font, fill=(240, 240, 240), anchor='ls', stroke_width=3, stroke_fill=(0, 0, 0))
        return np.asarray(out)

    def say(self, out, d):
        """The line, in a soft serif in the sky above the thing: white, a dark halo so it reads on any sky, there from frame 0."""
        words, rows = self.line.split(), ['']
        for w_ in words:
            t = (rows[-1] + ' ' + w_).strip()
            if d.textlength(t, font=self.f_line) <= W - 260 or not rows[-1]: rows[-1] = t
            else: rows.append(w_)
        y = 470 - 40 * (len(rows) - 1)
        halo = Image.new('L', out.size, 0); hd = ImageDraw.Draw(halo)
        for k, row in enumerate(rows): hd.text((W / 2, y + 80 * k), row, font=self.f_line, fill=255, anchor='mm', stroke_width=10, stroke_fill=255)
        soft = np.asarray(halo, np.float32) / 255.0; soft = cv2.GaussianBlur(soft, (0, 0), 12)[..., None] * 0.55
        a = np.asarray(out, np.float32) * (1 - soft); out.paste(Image.fromarray(a.astype(np.uint8)))
        for k, row in enumerate(rows): d.text((W / 2, y + 80 * k), row, font=self.f_line, fill=(255, 252, 244), anchor='mm')

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [self.n - 1 if int(x) < 0 else min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(f)).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs']); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['pictures'] = 'built and rendered in Blender from primitives (studio/dream/scenes.py)'; rec['plan'] = dict(scene=self.scene, push=PUSH, line=self.line)
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


import opener as _opener
_opener.attach(Video, 'dream')            # the `opener` knob: what moves in the first 1.2 s (studio/opener.py)

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    Video(song_dir, seed, t0, t1, small='--frames' in sys.argv).render(out)
