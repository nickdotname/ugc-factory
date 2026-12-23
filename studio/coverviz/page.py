"""The ASCII cover-art page: a picture made of letters on top, the Python that draws it underneath, running.

Layout (1080 x 1920), after the format Dylan sent (a viral "ASCII cover art" reel, 2026-12-07):
    y 210  HUD: "122 bpm   bar 23   beat 3" (the song's own beat grid, live) and the account at the right
    y 262  the art: 77 x 32 letter cells of 14 x 26 px, on black, each letter its own colour, a soft glow behind
    y 1132 status: "lines 41   talk" (the line of code running now, and the song)
    y 1180 the editor: the scene's own source with line numbers; the running line has a ">" and a coloured bar and
           moves on one line a beat through the draw function, the view scrolling with it.
A scene (studio/coverviz/<name>.py) is a module with setup(s) and draw(i) -> (letters, colours); what the panel
shows is that module's source from its `# ---` line down, so the code on screen is the code that drew the frame.
"""
import inspect, json, math, os, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); STUDIO = os.path.dirname(HERE); REPO = os.path.dirname(STUDIO)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(STUDIO, 'mathviz')); sys.path.insert(0, STUDIO)
import beat as audio

W, H, FPS = 1080, 1920, 30
CW, CH = 14, 26; R, C = 32, 77
ART_Y = 262; HUD_Y = 206; STATUS_Y = ART_Y + R * CH + 16; PANEL_Y = STATUS_Y + 50
LH = 34; GUTTER = 78
BOLD = os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf')
KW = {'def', 'return', 'for', 'in', 'if', 'else', 'elif', 'while', 'True', 'False', 'None', 'not', 'and', 'or', 'import', 'from', 'as', 'lambda', 'global'}
SYN = dict(kw=(255, 123, 114), fn=(210, 168, 255), num=(121, 192, 255), com=(125, 135, 150), str=(165, 214, 255), txt=(214, 220, 228), np=(255, 166, 87))
TOK = re.compile(r'(#.*$)|("[^"]*"|\'[^\']*\')|(\b\d+\.?\d*\b)|(\b[A-Za-z_]\w*\b)|(\s+)|(.)')


def source(mod):
    """The part of a scene module the panel shows: from its `# ---` line to the end."""
    lines = inspect.getsource(mod).split('\n')
    k = next((j for j, l in enumerate(lines) if l.startswith('# ---')), 0)
    body = lines[k + 1:]
    while body and not body[-1].strip(): body.pop()
    while body and not body[0].strip(): body.pop(0)
    return body


def running_lines(code):
    """The lines that run every frame: the body of draw(), comments and blank lines left out (0-based)."""
    k = next((j for j, l in enumerate(code) if l.startswith('def draw')), 0)
    out = []
    for j in range(k + 1, len(code)):
        l = code[j]
        if l and not l.startswith((' ', '\t')): break
        if l.strip() and not l.strip().startswith('#'): out.append(j)
    return out or list(range(len(code)))


class Atlas:
    """Letters drawn once at the cell size, looked up by code point."""
    def __init__(self, cw=CW, ch=CH, ink=0.86):
        self.cw, self.ch = cw, ch
        self.f = ImageFont.truetype(BOLD, int(round(ch * ink))); self.lut = np.zeros(0x3000, np.int32); self.glyphs = [np.zeros((ch, cw), np.float32)]

    def ids(self, ch):
        cp = ch.view(np.uint32).reshape(ch.shape)
        for c in np.unique(cp):
            if c and not self.lut[c] and c != 32:
                im = Image.new('L', (self.cw, self.ch)); ImageDraw.Draw(im).text((self.cw / 2, self.ch / 2 + (1 if self.ch > self.cw else 0)), chr(c), font=self.f, fill=255, anchor='mm')
                self.lut[c] = len(self.glyphs); self.glyphs.append(np.asarray(im, np.float32) / 255)
        return self.lut[np.minimum(cp, 0x2fff)]

    def draw(self, ch, col):
        k = self.ids(ch); g = np.stack(self.glyphs)[k]                            # R x C x CH x CW
        mask = g.transpose(0, 2, 1, 3).reshape(ch.shape[0] * self.ch, ch.shape[1] * self.cw)
        return mask[..., None] * np.repeat(np.repeat(col.astype(np.float32), self.ch, 0), self.cw, 1), mask


class Ctx(dict):
    __getattr__ = dict.get


class Video:
    """One cover-art video: scene module `SC`, the song stretch t0..t1, the account's handle for the HUD."""
    def __init__(self, SC, song_dir, seed, t0, t1, handle='@ascii.cinema.tty', strength=0):
        self.SC = SC; self.seed = seed; self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        self.song = json.load(open(os.path.join(song_dir, 'song.json'))); self.handle = handle
        # a scene may ask for its own letter grid: CELL = (px wide, px tall), GRID = (rows, columns). The fine 3D scenes
        # (space.py) use 9 x 16 cells, 60 x 120 of them: the art then runs from y 134 to the status line, under the HUD.
        self.cw, self.ch = getattr(SC, 'CELL', (CW, CH)); self.R, self.C = getattr(SC, 'GRID', (R, C))
        self.art_y = STATUS_Y - 16 - self.R * self.ch; self.fine = self.art_y < HUD_Y + 50
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']
        kick = audio.hits(a['kicks'], n, 5.0); snare = audio.hits(a['snares'], n, 8.0)
        bass = np.convolve(a['bass'], np.ones(3) / 3, 'same')
        self.beat = np.array([audio.beat_of_time(self.song, t0 + i / FPS) for i in range(n)])
        s = Ctx(R=self.R, C=self.C, title=self.song.get('title', self.slug), n=n, fps=FPS, dur=t1 - t0, seed=seed, kick=kick, snare=snare, bass=bass,
                pulse=np.clip(0.75 * kick + 0.4 * bass, 0, 1), beat=self.beat, strength=strength, t0=t0, lift=self._lift(song_dir))
        import ink; ink.CW, ink.CH = self.cw, self.ch
        SC.setup(s); self.s = s
        # A scene of dots (2026-12-10, the reference in docs/brain/research/ascii.md, fifth pass): square cells a third
        # the size, a mark in every one, and each cell's own colour, dimmed, behind its mark, so the picture is solid
        # and not marks on black. INK is the mark's size against its cell, BACKING how much of the colour lies behind.
        self.wash = float(getattr(SC, 'WASH', .30))       # letter grids: how much of a cell's colour lies behind its letter (a page of text: 0)
        self.backing = float(getattr(SC, 'BACKING', 0)); self.atlas = Atlas(self.cw, self.ch, getattr(SC, 'INK', 0.86))
        pal = getattr(SC, 'PALETTE', {}); self.accent = np.array(pal.get('accent', (150, 110, 255)), np.float32)
        self.hud = tuple(pal.get('hud', (170, 176, 190)))
        self.code = source(SC); self.run = running_lines(self.code)
        self.fc = ImageFont.truetype(BOLD, 22); self.fh = ImageFont.truetype(BOLD, 27); self.fs = ImageFont.truetype(BOLD, 26)
        self.panel = self._panel()

    def _lift(self, song_dir):
        """beat -> how much louder the song is in the bar after it than in the bar before (the master itself, measured): where
        a scene with one thing to wait for puts it."""
        def lift(b):
            T = lambda x: audio.time_of_beat(self.song, x); y, sr = audio.stretch(song_dir, 'Other', T(b - 4), T(b + 4)); h = int((T(b) - T(b - 4)) * sr); rms = lambda v: math.sqrt(float(np.mean(v * v)) + 1e-9) if len(v) else 1e-4
            return rms(y[h:]) / (rms(y[:h]) + .004)
        return lift

    def _panel(self):
        img = Image.new('RGB', (W, LH * (len(self.code) + 30)), (12, 14, 20)); d = ImageDraw.Draw(img)
        for k, line in enumerate(self.code):
            y = 6 + k * LH; d.text((GUTTER - 16, y), str(k + 1), font=self.fc, fill=(78, 86, 102), anchor='ra')
            x = GUTTER + 14; after = False
            for m in TOK.finditer(line):
                t = m.group(0); c = SYN['txt']
                if m.group(1): c = SYN['com']
                elif m.group(2): c = SYN['str']
                elif m.group(3): c = SYN['num']
                elif m.group(4): c = SYN['kw'] if t in KW else SYN['fn'] if after else SYN['np'] if t in ('np', 'ink') else SYN['txt']; after = t == 'def'
                d.text((x, y), t, font=self.fc, fill=c); x += self.fc.getlength(t)
        return np.asarray(img).astype(np.float32)

    def running(self, i):
        """(the line running now, 0-based; how far the view is scrolled, px): one line a beat through draw()."""
        if hasattr(self.SC, 'typing'):                       # a program that is being written: the line, and how far it is typed
            cur, _ = self.SC.typing(i); j = i
            while j > 0 and i - j < 6 and self.SC.typing(j - 1)[0] == cur: j -= 1
            u = min(1.0, (i - j + 1) / 6); prev = self.SC.typing(max(0, j - 1))[0]; u = u * u * (3 - 2 * u); at = lambda q: max(0, (q - 7) * LH)
            return cur, at(prev) + (at(cur) - at(prev)) * u
        b = self.beat[i] - self.beat[0]; k = int(b) % len(self.run); f = b - int(b)
        cur = self.run[k]; prev = self.run[(k - 1) % len(self.run)] if b >= 1 else cur
        u = min(1.0, f / 0.18); u = u * u * (3 - 2 * u)                         # the view eases to the new line
        at = lambda j: max(0, (j - 5) * LH)
        return cur, at(prev) + (at(cur) - at(prev)) * u

    def art(self, i):
        ch, col = self.SC.draw(i)
        if self.wash and not self.backing:                  # dim letters lifted (their hue kept): .3 of full light shows as .4
            top = np.maximum(col.max(-1, keepdims=True), 1).astype(np.float32) / 255
            col = col * np.minimum(top ** -.25, 1.6)
        layer, mask = self.atlas.draw(ch, col)
        if self.backing:
            under = np.repeat(np.repeat(col.astype(np.float32) * self.backing, self.ch, 0), self.cw, 1)
            layer = under + layer * (1 - self.backing); p = float(self.s.pulse[i])
            q = cv2.resize(layer, (layer.shape[1] // 4, layer.shape[0] // 4), interpolation=cv2.INTER_AREA)
            soft = cv2.resize(cv2.GaussianBlur(q, (0, 0), 2.2), (layer.shape[1], layer.shape[0]), interpolation=cv2.INTER_LINEAR)
            return np.clip(layer + soft * (0.22 + 0.12 * p), 0, 255), int((ch != ' ').sum())
        if self.wash:
            # 2026-12-22: a row of = or - leaves two thirds of its cell black, so a lit surface was dark stripes on a
            # phone. The cell's colour, smoothed, now lies behind its mark, as strong as the letter is heavy (light
            # still falls off): the surface is solid and the letter stays the brightest thing in its cell.
            ink_ = mask.reshape(self.R, self.ch, self.C, self.cw).mean((1, 3))
            c = col.astype(np.float32) * np.clip(ink_ / .30, 0, 1)[..., None]
            under = cv2.resize(c, (layer.shape[1], layer.shape[0]), interpolation=cv2.INTER_LINEAR) * self.wash
        else: under = 0
        q = cv2.resize(layer, (layer.shape[1] // 4, layer.shape[0] // 4), interpolation=cv2.INTER_AREA)
        up = lambda b: cv2.resize(b, (layer.shape[1], layer.shape[0]), interpolation=cv2.INTER_LINEAR)
        p = float(self.s.pulse[i])
        glow = up(cv2.GaussianBlur(q, (0, 0), 1.6)) * (0.55 + 0.3 * p) + up(cv2.GaussianBlur(q, (0, 0), 7)) * (0.35 + 0.35 * p)
        return np.clip(layer + (glow + under) * (1 - mask[..., None]), 0, 255), int((ch != ' ').sum())

    def frame(self, i):
        img = np.zeros((H, W, 3), np.float32)
        a, _ = self.art(i); x0 = (W - a.shape[1]) // 2; img[self.art_y:self.art_y + a.shape[0], x0:x0 + a.shape[1]] = a
        if self.fine:                                                           # the HUD sits on the art: a dark band under it
            band = np.clip(1 - np.abs(np.arange(H) - (HUD_Y + 18)) / 46.0, 0, 1)[:, None, None] ** 0.6
            img *= 1 - 0.82 * band
        cur, scroll = self.running(i); view = H - PANEL_Y - 52; s0 = int(scroll)
        crop = self.panel[s0:s0 + view].copy()
        y = cur * LH + 2 - s0
        if 0 <= y < view - LH:
            crop[y:y + LH, :] = crop[y:y + LH, :] * 0.55 + self.accent * 0.42
            crop[y:y + LH, :6] = self.accent
            if hasattr(self.SC, 'typing'):                   # the lines under it are not written yet; this one is, up to the cursor
                f = self.SC.typing(i)[1]; line = self.code[cur]; pad = len(line) - len(line.lstrip()); k = pad + int(round((len(line) - pad) * f)); x = int(GUTTER + 14 + self.fc.getlength(line[:k])); done = f >= 1 and cur == max(self.SC.typing(self.n - 1)[0], cur)
                if not done: crop[y + LH:] = (12, 14, 20)
                if f < 1: crop[y:y + LH, x:] = np.float32((12, 14, 20)) * .55 + self.accent * .42
                if f < 1 or (i // 15) % 2 == 0: crop[y + 5:y + LH - 5, x + 2:x + 15] = (240, 244, 250)
        img[PANEL_Y + 52:PANEL_Y + 52 + crop.shape[0]] = crop
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        b = self.beat[i]; bpm = int(round(self.song.get('tempo') or 120))
        d.text((40, HUD_Y), '%d bpm   bar %d   beat %d' % (bpm, int(b // 4) + 1, int(b % 4) + 1), font=self.fh, fill=self.hud)
        d.text((W - 40, HUD_Y), self.handle, font=self.fh, fill=self.hud, anchor='ra')
        if not self.fine: d.line([40, HUD_Y + 42, W - 40, HUD_Y + 42], fill=(48, 52, 64), width=2)
        d.text((40, STATUS_Y), 'lines %d   %s' % (cur + 1, self.song.get('title', self.slug).lower()), font=self.fs, fill=self.hud)
        if hasattr(self.SC, 'SIGN'):                 # what the picture is of, big enough to read on a phone: ("DECEMBER", "narcissus")
            d.text((40, HUD_Y + 58), self.SC.SIGN[0], font=ImageFont.truetype(BOLD, 62), fill=(246, 248, 255), stroke_width=5, stroke_fill=(0, 0, 0)); d.text((42, HUD_Y + 134), self.SC.SIGN[1], font=ImageFont.truetype(BOLD, 34), fill=tuple(int(v) for v in self.accent), stroke_width=4, stroke_fill=(0, 0, 0))
        if hasattr(self.SC, 'count'):                # a scene's own running number ("FOLD = 10   segments 1,024"), right of the status line
            d.text((W - 40, STATUS_Y), self.SC.count(i), font=self.fs, fill=tuple(self.SC.PALETTE['accent']), anchor='ra')
        d.rectangle([0, PANEL_Y, W, PANEL_Y + 52], fill=(22, 25, 33)); d.line([0, PANEL_Y, W, PANEL_Y], fill=(48, 54, 66), width=2)
        tab = self.SC.FILE; tw = self.fh.getlength(tab)
        d.rectangle([24, PANEL_Y + 8, 24 + tw + 36, PANEL_Y + 52], fill=(12, 14, 20)); d.text((42, PANEL_Y + 14), tab, font=self.fh, fill=(225, 230, 238))
        d.ellipse([W - 196, PANEL_Y + 20, W - 184, PANEL_Y + 32], fill=tuple(int(v) for v in self.accent) if (i // 15) % 2 == 0 else (60, 64, 80))
        d.text((W - 172, PANEL_Y + 14), 'running', font=self.fh, fill=(150, 156, 172))
        if 0 <= y < view - LH: d.text((GUTTER - 4, PANEL_Y + 52 + y + 4), '>', font=self.fc, fill=(255, 255, 255))
        return np.asarray(im)

    def sheet(self, out, frames):
        ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640), Image.LANCZOS) for f in frames]
        s = Image.new('RGB', (360 * len(ims), 640))
        for k, im in enumerate(ims): s.paste(im, (360 * k, 0))
        s.save(out)

    def render(self, out):
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out + '.mux.mp4'])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        os.replace(out + '.mux.mp4', out)


import polish as _polish
Video.frame = _polish.wrap(Video.frame, 'ascii')
