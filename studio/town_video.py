#!/usr/bin/env python3
"""@what.if.town: a "what if" rule changes a little low-poly town a step at a time, on the beat, until it pays off.

    python studio/town_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/town_video.py SONG_DIR SEED SHEET.png --frames 0,60,200   (a contact sheet; renders only those frames)

A story (studio/lowpoly/whatif.txt: since 2026-12-06 the music-industry bank; the general stories are retired to
whatif_general.txt) is a premise, a rule (grow, clone, float, flood, snow, rain, stack, vanish, counter), 3-5 step labels
with the rule's value after each, and a payoff line (optionally a board, an end, a flip and a studio set). The video:
  frame 0 ..   the premise in words at the top, over the town with the thing it is about in the middle of the frame;
  each step    lands on a beat: the rule moves one step (with weight: overshoot, squash, a landing), the camera cuts to
               a new angle, and the step's label pops in (the count on screen is the count in the label);
  the hush     0.4 s before the payoff the song cuts out on a record scratch and the label clears (a held breath);
  the payoff   the last ~3 s: the camera pulls back, the flip happens (the pile shrinks away, the board turns red) and the
               payoff line lands.
Blender (studio/lowpoly/town.py, Workbench on the CPU, run as its own process) draws the town on a transparent
background; this script paints the sky under it, grades it, sets the words and muxes the song. Frames are read as
Blender writes them and deleted at once, so a render never holds more than a few frames on disk.

Knobs (studio/knobs.py): story; light (day, golden, dusk: the sky and the grade); voice (always on since 2026-12-02:
studio/voice.py reads the premise from 0.1 s over the first steps, a short line on each step where one fits, and the
payoff line; the song ducks VOICE_DUCK_DB under it and the singer is muted; the effects duck too. Only a host with no
narrator renders voice: off).
The .json beside the video carries plan.caption (the premise), which src/cli.py puts first in the post's caption.

If the kits or Blender are missing, or the new renderer fails, the classic renderer (studio/lowpoly_video.py) makes
the video instead, so a night never loses the page.
"""
import json, math, os, random, re, shutil, subprocess, sys, tempfile, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import polish as _polish

W, H, FPS = 1080, 1920, 30
RW, RH = 720, 1280                        # Blender renders at this size; scaled up under the words
SAFE_TOP, SAFE_BOTTOM = 250, H - 420      # Instagram's own chrome sits outside this band
STORIES = os.path.join(HERE, 'lowpoly', 'whatif.txt')            # the music-industry bank (2026-12-06), the rotation
RETIRED = os.path.join(HERE, 'lowpoly', 'whatif_general.txt')    # the general town stories (2026-12-01/02), kept, not drawn
HUSH = 0.4                                # seconds of held breath before the payoff: the song cuts out on a record scratch,
                                          # the step label clears, then the payoff line lands on the beat
HOOK_MIN, STEP_MIN, PAYOFF_MIN = 0.33, 1.25, 2.6    # seconds: the first step lands on the first beat after this (the rule is
                                                    # acted out from the opening second, under the premise), the least between steps, the payoff's hold
VOICE_LUFS = -9.5                         # the songs are mastered loud (~-9 LUFS): at voice.py's -16 the narration dipped
                                          # the clip ~5 dB; at -11 the voice stood ~6-8 dB over the ducked bed (town-check samples, 2026-12-02)
VOICE_DUCK_DB = -10.0                     # the song under the narrator (voice.py ramps it: 120 ms down, 400 ms back)
MAX_LEN = 18.0                            # a longer stretch is cut to this: a story's steps a beat or two apart, not five seconds
SKIES = {   # top, horizon; the grade multiplies the town
    'day': ((118, 178, 238), (214, 236, 250), (1.0, 1.0, 1.0)),
    'golden': ((246, 160, 128), (255, 224, 178), (1.06, 0.98, 0.88)),
    'dusk': ((96, 92, 178), (244, 168, 176), (0.92, 0.88, 1.04)),
}
PILL = {'day': (255, 92, 92), 'golden': (60, 120, 230), 'dusk': (255, 170, 40)}


def stories(path=STORIES):
    """{name: dict(rule, subject, premise, steps, values, payoff)} from the story file."""
    out, cur = {}, None
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('#') or not line.strip(): continue
        if line.startswith('==='): cur = line[3:].strip(); out[cur] = {}; continue
        if cur is None or ':' not in line: continue
        key, val = line.split(':', 1); key = key.strip(); val = val.strip()
        if key == 'rule':
            w = val.split(); out[cur]['rule'] = w[0]; out[cur]['subject'] = w[1] if len(w) > 1 else None
        elif key in ('steps', 'values', 'say'):
            out[cur][key] = [x.strip() for x in val.split('|')]
        else: out[cur][key] = val                 # premise, payoff, say_payoff, board, end, flip, set, pose
    for name, s in out.items():
        if s.get('rule') in ('float', 'vanish'): s['values'] = [None if v == 'none' else v for v in s['values']]
        else: s['values'] = [float(v) for v in s['values']]
    return out


def keep_steps(story, k):
    """The story with only k of its steps: the first and the last kept, the middle ones thinned evenly. values keeps
    v0 and the value after each kept step, so every label still matches what it shows."""
    n = len(story['steps'])
    if k >= n: return dict(story)
    idx = sorted(set([0, n - 1] + [round(j * (n - 1) / (k - 1)) for j in range(k)]))[:k] if k > 1 else [n - 1]
    out = dict(story, steps=[story['steps'][j] for j in idx], values=[story['values'][0]] + [story['values'][j + 1] for j in idx])
    if story.get('say'): out['say'] = [story['say'][j] for j in idx]
    return out


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def wrap(text, fnt, width):
    rows = []
    for w in text.split():
        t = (rows[-1] + ' ' + w) if rows else w
        if rows and fnt.getlength(t) <= width: rows[-1] = t
        else: rows.append(w)
    return rows


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        t1 = min(t1, t0 + MAX_LEN)
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir = song_dir; self.t0, self.t1 = t0, t1
        r = random.Random(seed); self.seed = seed
        bank = stories()
        self.name = K.pick('story', sorted(bank), r)
        self.light = K.pick('light', ['day', 'golden', 'dusk'], r, weights=[3, 2, 1])
        self.voice = K.pick('voice', ['on'], r)                 # 2026-12-02 Dylan: every what.if.town video has the voice-over
        self.intro = K.pick('intro', ['town', 'none'], r, weights=[1, 2])   # 2026-12-10 trial: a cold-open "in this town…" card, then the premise reveals
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']
        self.kick = audio.hits(a['kicks'], n, 6.0)
        self.beats = [(b, int(round(fr))) for b, fr in a['beats'] if 0 <= fr < n]
        self.story = bank[self.name]
        self.voices, self.vdir = [], None
        self.events = None
        sheet = '--frames' in sys.argv                    # a contact sheet has no sound: no narrator needed
        if self.voice == 'on' and not sheet: self.speak_premise()
        self.plan_steps(HOOK_MIN)                  # the steps play under the premise's narration: no waiting for it
        if self.voices: self.speak_steps()
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        self.f_prem = font('Montserrat-ExtraBold.ttf', 66); self.f_label = font('Montserrat-ExtraBold.ttf', 92)
        self.f_pay = font('Montserrat-ExtraBold.ttf', 70); self.f_intro = font('Montserrat-ExtraBold.ttf', 104)
        self.intro_end = int(1.0 * FPS) if self.intro == 'town' else 0   # the cold-open card holds ~1 s, then cross-fades to the premise
        sans = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
        self.f_credit = ImageFont.truetype(sans, 30) if os.path.exists(sans) else font('Figtree.ttf', 30)
        self.prem_rows = wrap(self.story['premise'].lower(), self.f_prem, W - 180)
        self.pay_rows = wrap(self.story['payoff'].lower(), self.f_pay, W - 220)
        self.sky = self.make_sky()

    # ---------------------------------------------------------------- timing
    def speak_premise(self):
        """The premise read aloud from 0.1 s (over the first steps), the payoff line at the payoff: True, or None."""
        import voice as narr
        self.vdir = tempfile.mkdtemp(prefix='town-voice-')
        lead = ('in this town… ' + self.story['premise']) if self.intro == 'town' else self.story['premise']   # the voice opens on the cold-open card
        try:
            wav, dur, _w = narr.speak(lead, voice=narr.VOICES['lowpoly_stories'], out_wav=os.path.join(self.vdir, 'premise.wav'))
            if dur > 4.6:
                wav, dur, _w = narr.speak(lead, voice=narr.VOICES['lowpoly_stories'], speed=min(1.3, dur / 4.1), out_wav=os.path.join(self.vdir, 'premise.wav'))
            pw, pd, _ = narr.speak(self.story.get('say_payoff') or self.story['payoff'], voice=narr.VOICES['lowpoly_stories'], out_wav=os.path.join(self.vdir, 'payoff.wav'))
        except narr.VoiceUnavailable as exc:
            print('no voice tonight: %s' % exc, flush=True); self.voice = K.CHOSEN['voice'] = 'off'; self.cleanup(); return None
        self.voices = [(wav, 0.1, dur), (pw, None, pd)]
        return True

    def step_lines(self):
        """What the narrator says on each kept step: the story's `say:` line, else the label when it reads aloud well
        (no clock times like 0:10; "x5" -> "5 times"; quotes and colons dropped). '' = say nothing on that step."""
        lines = self.st.get('say') or [None] * len(self.st['steps'])
        out = []
        for label, say in zip(self.st['steps'], lines):
            if say is not None: out.append('' if say.strip() in ('-', '') else say.strip()); continue
            t = label.lower()
            if re.search(r'\d:\d', t): out.append(''); continue
            t = re.sub(r'\bx(\d+)', r'\1 times', t).replace('"', '').replace(':', ',')
            out.append(t.strip())
        return out

    def speak_steps(self):
        """Short step lines where they fit: after the previous line has ended, finished before the next step lands."""
        import voice as narr
        ends = [self.voices[0][1] + self.voices[0][2]]
        nxt = self.steps[1:] + [self.payoff - int(HUSH * FPS)]          # the last line is done before the hush
        for k, (f, line) in enumerate(zip(self.steps, self.step_lines())):
            if not line: continue
            start = max(f / FPS + 0.08, ends[-1] + 0.15); room = nxt[k] / FPS - 0.12 - start
            if room < 0.5: continue
            try:
                wav, dur, _w = narr.speak(line + '.', voice=narr.VOICES['lowpoly_stories'], out_wav=os.path.join(self.vdir, 'step%d.wav' % k), tail=0.1)
                if dur > room and dur <= room * 1.25:
                    wav, dur, _w = narr.speak(line + '.', voice=narr.VOICES['lowpoly_stories'], speed=dur / room, out_wav=os.path.join(self.vdir, 'step%d.wav' % k), tail=0.1)
            except narr.VoiceUnavailable: continue
            if dur > room: continue
            self.voices.append((wav, start, dur)); ends.append(start + dur)

    def voice_ranges(self):
        return [(round(o, 2), round(o + d, 2)) for _w, o, d in self.voices if o is not None]

    def plan_steps(self, hook):
        """Steps on beats: the first after the hook, the payoff with PAYOFF_MIN (and its narration) left after it, as
        many steps between as fit STEP_MIN apart (middle ones dropped), each on the beat nearest an even spacing."""
        n, fps = self.n, FPS
        frames = [f for _b, f in self.beats] or list(range(0, n, 15))
        down = {f for b, f in self.beats if b % 2 == 0} or set(frames)
        tail = PAYOFF_MIN
        if self.voices: tail = max(tail, self.voices[1][2] + 0.5)
        first = next((f for f in frames if f >= hook * fps), int(hook * fps))
        pay_c = [f for f in frames if f <= n - tail * fps and f > first]
        payoff = max(pay_c) if pay_c else int(n - tail * fps)
        room = (payoff - first) / fps
        k = max(1, min(len(self.story['steps']), int((room + 0.01) // STEP_MIN)))      # the payoff comes STEP_MIN after the last step too
        st = keep_steps(self.story, k)
        steps = []
        for j in range(k):
            want = first + (payoff - first) * j / k
            pool = [f for f in frames if f >= (steps[-1] + int(STEP_MIN * fps * 0.8) if steps else first) and f <= payoff - int(STEP_MIN * fps * 0.8)]
            if not pool: break
            best = min(pool, key=lambda f: abs(f - want) - (3 if f in down else 0))
            steps.append(best)
        st = keep_steps(self.story, len(steps)) if len(steps) < k else st
        self.st, self.steps, self.payoff, self.first = st, steps, payoff, first
        if self.voices: self.voices[1] = (self.voices[1][0], payoff / fps + 0.05, self.voices[1][2])
        print('plan: %s, %d of %d steps at %s, payoff %d of %d' % (self.name, len(steps), len(self.story['steps']), steps, payoff, n), flush=True)

    def cleanup(self):
        if self.vdir: shutil.rmtree(self.vdir, ignore_errors=True); self.vdir = None

    # ---------------------------------------------------------------- picture
    def make_sky(self):
        top, bot, _g = SKIES[self.light]
        y = np.linspace(0, 1, RH)[:, None, None] ** 0.8
        g = np.array(top)[None, None, :] * (1 - y) + np.array(bot)[None, None, :] * y
        sky = np.repeat(g, RW, axis=1).astype(np.float32)
        return sky

    def plan_json(self, only=None):
        st = self.st
        return dict(w=RW, h=RH, fps=FPS, n=self.n, seed=self.seed, rule=st['rule'], subject=st.get('subject'), values=st['values'],
                    steps=self.steps, payoff=self.payoff, light=self.light, only=sorted(only) if only else None,
                    board=st.get('board'), end=st.get('end'), flip=st.get('flip'), set=st.get('set'), pose=st.get('pose'), phones=True)

    def blender(self, only=None):
        """Start town.py on the plan: -> (process, folder its frames appear in)."""
        sys.path.insert(0, os.path.join(HERE, 'lowpoly'))
        import fetch; fetch.pull()
        tmp = tempfile.mkdtemp(prefix='town-')
        json.dump(self.plan_json(only), open(os.path.join(tmp, 'plan.json'), 'w'))
        log = open(os.path.join(tmp, 'log.txt'), 'w')
        p = subprocess.Popen([sys.executable, os.path.join(HERE, 'lowpoly', 'town.py'), os.path.join(tmp, 'plan.json'), tmp], stdout=log, stderr=subprocess.STDOUT)
        return p, tmp

    def read_events(self, p, tmp):
        """town.py's events.json (cuts, whips, landings, pop-ins), written before its first frame."""
        path = os.path.join(tmp, 'events.json')
        while not os.path.exists(path) and p.poll() is None: time.sleep(0.1)
        try: self.events = json.load(open(path))
        except (OSError, ValueError): self.events = {}
        return self.events

    def sound_events(self):
        ev = dict(self.events or {}); ev['labels'] = list(self.steps) + [self.payoff]
        return ev

    def frames_of(self, p, tmp, wanted):
        """Yield (i, RGBA array) as Blender writes them; frame i is complete once frame i+1 exists or Blender has exited."""
        wanted = list(wanted)
        for k, i in enumerate(wanted):
            path = os.path.join(tmp, '%05d.png' % i); nxt = os.path.join(tmp, '%05d.png' % wanted[k + 1]) if k + 1 < len(wanted) else None
            while True:
                done = p.poll() is not None
                if os.path.exists(path) and (done or (nxt and os.path.exists(nxt))): break
                if done and not os.path.exists(path):
                    tail = open(os.path.join(tmp, 'log.txt')).read()[-1500:]
                    raise RuntimeError('town.py stopped before frame %d (exit %s):\n%s' % (i, p.returncode, tail))
                time.sleep(0.05)
            time.sleep(0.02 if done else 0.0)
            im = np.asarray(Image.open(path).convert('RGBA'), dtype=np.float32); os.remove(path)
            yield i, im

    def whip(self, i, rgb):
        """Motion blur on a cut's whip pan: the frame smeared sideways, strongest on the cut, gone after WHIP frames."""
        for c, sgn in (self.events or {}).get('whips', []):
            k = i - c
            if 0 <= k < 5:
                amt = int(46 * (1 - k / 5) ** 2)
                if amt < 3: return rgb
                acc = np.zeros_like(rgb); taps = 7
                for j in range(taps):
                    acc += np.roll(rgb, int(sgn * (j - taps // 2) * amt / taps), axis=1)
                return acc / taps
        return rgb

    def compose(self, i, rgba):
        a = rgba[..., 3:4] / 255.0
        g = np.array(SKIES[self.light][2], np.float32)
        town = rgba[..., :3] * g * 1.10 + 10
        rgb = self.whip(i, town * a + self.sky * (1 - a))
        im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        z = 1.0 + 0.022 * float(self.kick[min(i, len(self.kick) - 1)])
        if z > 1.001:
            cw, ch = W / z, H / z; im = im.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((W, H), Image.BICUBIC)
        return self.words(i, im)

    def text(self, d, xy, s, fnt, fill, stroke=8):
        d.text((xy[0], xy[1] + 6), s, font=fnt, fill=(0, 0, 0, 90), anchor='mm', stroke_width=stroke, stroke_fill=(0, 0, 0, 90))
        d.text(xy, s, font=fnt, fill=fill, anchor='mm', stroke_width=stroke, stroke_fill=(24, 20, 40))

    def pill(self, im, i, at, rows, fnt, bg, fg=(255, 255, 255), y=1250):
        """A rounded label that pops in on its beat (scale 0.6 -> 1.08 -> 1 over 8 frames)."""
        age = i - at; u = min(1.0, age / 8.0)
        s = 0.6 + 0.48 * math.sin(u * math.pi * 0.62) / math.sin(math.pi * 0.62) if u < 1 else 1.0
        s = max(0.6, min(1.08, s)) if u < 1 else 1.0
        lh = fnt.size * 1.12; wmax = max(fnt.getlength(r) for r in rows)
        bw, bh = int(wmax + 90), int(lh * len(rows) + 50)
        layer = Image.new('RGBA', (bw + 20, bh + 26), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
        d.rounded_rectangle((10, 16, bw + 10, bh + 16), radius=36, fill=(0, 0, 0, 70))
        d.rounded_rectangle((10, 6, bw + 10, bh + 6), radius=36, fill=bg + (255,), outline=(24, 20, 40), width=6)
        for k, row in enumerate(rows):
            d.text((bw / 2 + 10, 6 + 25 + lh * (k + 0.5)), row, font=fnt, fill=fg, anchor='mm')
        if s != 1.0: layer = layer.resize((max(1, int(layer.width * s)), max(1, int(layer.height * s))), Image.BICUBIC)
        im.alpha_composite(layer, (int(W / 2 - layer.width / 2), int(y - layer.height / 2)))

    def _fade_text(self, im, rows, fnt, y, a, line_h=80):
        """Draw centered rows onto `im` at opacity a (0..1); the cold open and the premise cross-fade with this."""
        if a <= 0: return im
        layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
        yy = y
        for row in rows:
            self.text(d, (W / 2, yy), row, fnt, (255, 255, 255)); yy += line_h
        if a < 1:
            layer.putalpha(layer.getchannel('A').point(lambda v: int(v * a)))
        return Image.alpha_composite(im, layer)

    def words(self, i, im):
        im = im.convert('RGBA')
        # a cold-open "in this town…" card (intro trial, 2026-12-10) cross-fades into the premise; without it the premise
        # is up whole from frame 0 (the cover asks the question; a late viewer still knows it).
        if self.intro == 'town' and i < self.intro_end:
            fade = 1.0 if i <= self.intro_end - 8 else max(0.0, (self.intro_end - i) / 8.0)
            prem_a = max(0.0, min(1.0, (i - (self.intro_end - 8)) / 8.0))
            im = self._fade_text(im, self.prem_rows, self.f_prem, SAFE_TOP + 70, prem_a)
            im = self._fade_text(im, ['in this town…'], self.f_intro, 940, fade, line_h=0)
        else:
            im = self._fade_text(im, self.prem_rows, self.f_prem, SAFE_TOP + 70, 1.0)
        if i >= self.intro_end:                                         # the step/payoff pills wait out the cold open
            cur = [k for k, f in enumerate(self.steps) if f <= i]
            if i >= self.payoff:
                self.pill(im, i, self.payoff, self.pay_rows, self.f_pay, (255, 214, 64), fg=(30, 24, 40), y=1270)
            elif i >= self.payoff - int(HUSH * FPS):
                pass                                                    # the hush: an empty beat before the payoff
            elif cur:
                k = cur[-1]; label = self.st['steps'][k].upper()
                self.pill(im, i, self.steps[k], wrap(label, self.f_label, W - 260), self.f_label, PILL[self.light], y=1270)
        d = ImageDraw.Draw(im)
        d.text((W / 2, SAFE_BOTTOM - 24), self.credit, font=self.f_credit, fill=(255, 255, 255), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        return np.asarray(im.convert('RGB'))

    # ---------------------------------------------------------------- output
    def record(self):
        return dict(K.record(), plan=dict(caption=self.story['premise'], story=self.name, rule=self.st['rule'], steps=len(self.steps), hush=HUSH,
                                          step_sec=[round(f / FPS, 2) for f in self.steps], payoff_sec=round(self.payoff / FPS, 2), engine='town',
                                          voice_sec=self.voice_ranges() if self.voice == 'on' else []))

    def render(self, out):
        if '--frames' in sys.argv:
            fs = sorted(set(min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')))
            p, tmp = self.blender(set(fs)); ims = []
            try:
                self.read_events(p, tmp)
                for i, rgba in self.frames_of(p, tmp, fs):
                    fr = self.compose(i, rgba); ims.append(Image.fromarray(fr).resize((360, 640)))
                    if '--full' in sys.argv: Image.fromarray(fr).save(out[:-4] + '_f%d.png' % i)
            finally:
                p.wait()
                if os.environ.get('CQ_TOWN_LOG'): print(''.join(l for l in open(os.path.join(tmp, 'log.txt')) if l.startswith(('cam', 'Trace', '  File', 'Error'))))
                shutil.rmtree(tmp, ignore_errors=True); self.cleanup()
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.steps, self.payoff); return
        p, tmp = self.blender()
        part = out[:-4] + '.part.mp4'
        enc = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                                '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                                '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', part], stdin=subprocess.PIPE)
        try:
            self.read_events(p, tmp)
            for i, rgba in self.frames_of(p, tmp, range(self.n)):
                enc.stdin.write(self.compose(i, rgba).tobytes())
        except Exception:
            p.kill(); enc.kill(); raise
        finally:
            p.wait(); shutil.rmtree(tmp, ignore_errors=True)
        enc.stdin.close(); enc.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        if self.voices:
            import voice as narr
            song = json.load(open(os.path.join(self.song_dir, 'song.json'))); mixed = out[:-4] + '.voice.m4a'
            try:
                narr.mix(aud, self.voices, mixed, duck_db=VOICE_DUCK_DB, lufs=VOICE_LUFS, stems=narr.stems_of(self.song_dir), t0=self.t0 - float(song.get('stems_start_sec') or 0))
                os.replace(mixed, aud)
            except RuntimeError as exc:
                print('::warning::voice mix failed, silent clip: %s' % exc, flush=True); self.voice = K.CHOSEN['voice'] = 'off'
        self.cleanup()
        if os.environ.get('CQ_TOWN_SFX', '1') != '0':           # whooshes, pops, thuds, splashes under the song
            sys.path.insert(0, os.path.join(HERE, 'lowpoly'))
            try:
                import sfx; withfx = out[:-4] + '.fx.m4a'
                sfx.mix(aud, self.sound_events(), FPS, withfx, seed=self.seed, voice=self.voice_ranges() if self.voice == 'on' else [],
                        hush=(self.payoff / FPS - HUSH, self.payoff / FPS)); os.replace(withfx, aud)
            except Exception as exc:
                print('::warning::sound design failed, song only: %s' % exc, flush=True)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', part, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(part); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(self.record(), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


Video.compose = _polish.wrap(Video.compose, 'lowpoly')      # bloom, grain, vignette (studio/polish.py)


def classic(argv):
    """The old renderer (studio/lowpoly_video.py), with its own knobs: tonight's page still posts."""
    env = dict(os.environ); env.pop('CQ_KNOBS', None)
    print('::warning::town renderer unavailable, using the classic low-poly renderer', flush=True)
    return subprocess.run([sys.executable, os.path.join(HERE, 'lowpoly_video.py')] + argv, env=env).returncode


def ready():
    """Blender and the kits: the new renderer can run here."""
    try:
        import importlib.util
        if importlib.util.find_spec('bpy') is None: return False
    except Exception: return False
    sys.path.insert(0, os.path.join(HERE, 'lowpoly'))
    import fetch; fetch.pull()
    return all(os.path.exists(os.path.join(HERE, 'lowpoly', 'cache', k)) for k in ('suburban', 'roads', 'blocky', 'cars', 'commercial'))


_credit.attach(Video, 'lowpoly', method='words')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    if os.environ.get('CQ_TOWN') == 'classic': sys.exit(classic(sys.argv[1:]))
    if not ready():
        if os.environ.get('CQ_TOWN') == 'strict': sys.exit('town renderer not ready: no bpy or no kits (CQ_TOWN=strict)')
        sys.exit(classic(sys.argv[1:]))
    try:
        Video(song_dir, seed, t0, t1).render(out)
    except Exception as exc:
        if os.environ.get('CQ_TOWN') == 'strict': raise
        import traceback; traceback.print_exc()
        sys.exit(classic(sys.argv[1:]))
