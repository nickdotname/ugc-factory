#!/usr/bin/env python3
"""Style `arcadetake` (retro.vibes.arcade, 2026-12-20, paused until Dylan has seen the sample): the one-take music video
in the page's OWN PS2-era kit, the Blender sets of `listen` and `familiar` (studio/listen/rooms.py, ps2kit.py,
textures.py) and their finish (studio/ps2look.py: bloom, 35% trails, the San Andreas haze, ordered dither, a soft
upscale). ONE camera move through 5-6 of the page's places, the record store, a bedroom with the record player, the
diner with the jukebox, the brownstone stoop, the basketball court, the park at night, the rooftop at dusk (always the
last when drawn), each change of place a stunt landing on a downbeat (whip pan, push, barrel roll, loop up to the sky
and down, orbit round the duo): the stunt's first half plays in the place it leaves, its second half in the next, the
cut hidden in its fastest moment and a sub-frame motion blur. The duo (red shirt + Santa hat, blue shirt + elf hat,
studio/duo.py) are PS2 box people built like the rooftop's sitter, dancing on the beat in every place. Lettering: the
song's title as a pixel neon sign in the store, the diner and over the rooftop parapet, the title block at the top in
listen's type (TITLE / BY CLOSE QUARTERS / a line), the place's name popping in on each landing like a GTA district,
the small credit line. The plain song (the page's `audio: instrumental` may swap the vocal out); nightly's end card.

    python3.11 studio/arcadetake_video.py SONG_DIR SEED OUT.mp4               (CQ_WINDOW="t0,t1")
    python3.11 studio/arcadetake_video.py SONG_DIR SEED SHEET.png --frames 20,140,250 (or auto)
    CQ_TAKE_ROUTE="store,diner,rooftop" CQ_TAKE_STUNTS="whip,loop"

Knobs: open (the first place; SUBJECT), pace (five / six), light (night / golden / snow), grade (sa / vc / cold), tag
(the line under the title), duo (who stands left)."""
import json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'listen'))
import knobs as K
import pagetake as PT
import listen_video as L
from listen_video import audio, fx, ps2look, FPS, W, H, RW, RH, SAFE_TOP, SAFE_BOTTOM
import onetake_video as OT

# place -> the set and its setting, where the duo stand, the camera's hold (from, to, looking at), a neon (x, y, z, max
# width) for the title, the name on the landing. Local coordinates of the set (Blender: z up, the camera looks along +y).
PLACES = {
    'store':   dict(set='vinyl', place='store', duo=[(-0.55, -0.1), (0.55, -0.1)], cam=((0.35, -4.2, 1.75), (0.15, -3.6, 1.65), (0.0, 2.0, 1.25)), neon=(0.0, 1.97, 1.6, 0.8), name='RECORD STORE'),
    'bedroom': dict(set='vinyl', place='', duo=[(-0.42, 0.2), (0.45, 0.2)], cam=((-0.2, -3.6, 1.7), (-0.1, -3.1, 1.62), (0.0, 2.0, 1.1)), neon=None, name='MY ROOM'),
    'diner':   dict(set='jukebox', place='', duo=[(0.05, 0.25), (0.9, 0.25)], cam=((0.6, -3.9, 1.6), (0.5, -3.4, 1.55), (0.5, 2.4, 1.15)), neon=(0.7, 2.43, 1.42, 1.3), name='THE DINER'),
    'stoop':   dict(set='boombox', place='', duo=[(-0.2, -0.45), (-0.2, -1.4)], cam=((-4.3, -0.6, 1.62), (-3.8, -0.75, 1.55), (1.5, -0.9, 1.15)), neon=None, name='THE STOOP'),
    'court':   dict(set='boombox', place='court', duo=[(-0.9, 2.0), (0.0, 2.0)], cam=((0.55, -3.0, 1.75), (0.3, -2.35, 1.65), (-0.45, 7.0, 1.45)), neon=None, name='THE COURT'),
    'park':    dict(set='walkman', place='park', duo=[(0.15, -0.75), (1.1, -0.75)], cam=((1.1, -4.9, 1.55), (0.9, -4.3, 1.5), (0.6, 2.5, 1.1)), neon=None, name='THE PARK'),
    'rooftop': dict(set='rooftop', place='', duo=[(-0.5, 1.7), (0.5, 1.7)], cam=((0.8, -2.6, 1.7), (0.45, -2.0, 1.6), (0.0, 4.5, 1.25)), neon=(-3.4, 3.78, 1.25, 2.6), name='THE ROOFTOP'),
}
WORLDS = {k: {} for k in PLACES}
WORLDS['rooftop']['last'] = True
STUNTS = {'whip': 0.36, 'push': 0.5, 'roll': 0.62, 'loop': 0.9, 'orbit': 1.0}
TAGS = {'take': 'ONE TAKE. NO CUTS.', 'levels': 'THROUGH EVERY LEVEL', 'summer': 'SUMMER 2002, ONE TAKE'}
MOVES = ['groove', 'point', 'jump', 'arms', 'nod', 'spin']


class Take:
    def __init__(self, song_dir, seed, t0):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir = song_dir; self.seed = seed
        r = random.Random(seed * 4111 + 59); song = PT.song_of(song_dir); self.song = song
        opening = K.pick('open', sorted(w for w in WORLDS if not WORLDS[w].get('last')), r)
        pace = K.pick('pace', sorted(PT.PACES), r)
        self.light = K.pick('light', ['night', 'golden', 'snow'], r, weights=[3, 2, 1])
        self.grade = K.pick('grade', sorted(L.GRADES), r)
        self.tag = K.pick('tag', sorted(TAGS), r)
        left = K.pick('duo', ['santa', 'elf'], r)
        fr, fs = PT.forced_lists()
        p = PT.plan(song, t0, PT.PACES[pace], r, opening, WORLDS, STUNTS, forced_route=fr, forced_stunts=fs); self.p = p
        self.ts = p['start']; self.te = p['start'] + p['dur']; self.n = int(round(p['dur'] * FPS))
        self.kinds = [left, 'elf' if left == 'santa' else 'santa']
        self.scenes = []
        for i, s in enumerate(p['scenes']):
            pl = PLACES[s['name']]
            self.scenes.append(dict(s, key=s['name'], set=pl['set'], place=pl['place'], duo=[list(x) for x in pl['duo']], cam=[list(x) for x in pl['cam']], neon=pl['neon'],
                                    kinds=self.kinds, moves=[MOVES[(i * 2 + seed) % len(MOVES)], MOVES[(i * 2 + 3 + seed) % len(MOVES)]]))
        self.title = song.get('title', self.slug)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.f_title = L.font(90); self.f_by = L.font(32); self.f_sub = L.font(40); self.f_place = L.font(72)
        from PIL import ImageFont
        dj = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
        self.f_credit = ImageFont.truetype(dj, 30) if os.path.exists(dj) else L.font(30)
        self.sound()
        self.post = ps2look.Post(bloom=0.75, thr=0.6, trails=0.35, bits=6, **L.GRADES[self.grade])

    def sound(self):
        import soundfile as sf
        m = PT.master_of(self.song_dir); info = sf.info(m); sr = self.sr = info.samplerate
        y, _ = sf.read(m, start=int(self.ts * sr), stop=int(self.te * sr), dtype='float32', always_2d=True)
        if y.shape[1] == 1: y = np.repeat(y, 2, 1)
        fi, fo = int(0.03 * sr), int(0.5 * sr); y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]; y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        self.audio = y
        self.bands, self.rms = fx.bands(y, sr, FPS, self.n)
        a = audio.load(self.slug, self.ts, self.te)
        self.kick = audio.hits(a['kicks'], self.n, 7.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        bt = self.p['beats']
        self.beat = np.array([OT_beat(bt, i / FPS) for i in range(self.n)])

    # ------------------------------------------------------------------ Blender
    def start_blender(self, frames=None):
        self.tmp = tempfile.mkdtemp(prefix='arcadetake-')
        plan = dict(w=RW, h=RH, fps=FPS, seed=self.seed, n=self.n, frames=frames, light=self.light, title=self.title.upper(), mb=int(os.environ.get('CQ_TAKE_MB', '4')),
                    scenes=self.scenes,
                    feats=dict(kick=[round(float(x), 3) for x in self.kick], rms=[round(float(x), 3) for x in self.rms], beat=[round(float(x), 3) for x in self.beat],
                               bands=[[round(float(v), 3) for v in row] for row in self.bands]))
        with open(os.path.join(self.tmp, 'plan.json'), 'w') as f: json.dump(plan, f)
        self.log = open(os.path.join(self.tmp, 'blender.log'), 'w')
        self.p_ = subprocess.Popen([sys.executable, os.path.join(HERE, 'listen', 'take_render.py'), os.path.join(self.tmp, 'plan.json'), self.tmp],
                                   stdout=subprocess.PIPE, stderr=self.log, text=True, bufsize=1)

    def next_picture(self):
        while True:
            line = self.p_.stdout.readline()
            if not line:
                self.log.flush()
                with open(os.path.join(self.tmp, 'blender.log')) as f: sys.exit('arcadetake: Blender stopped:\n' + f.read()[-2500:])
            if line.startswith('@@done'):
                _, i, n = line.split(); i = int(i); n = int(n); acc = None
                for j in range(n):
                    path = os.path.join(self.tmp, '%05d_%d.png' % (i, j))
                    with Image.open(path) as im: a = np.asarray(im.convert('RGB'), np.float32)
                    os.remove(path); acc = a if acc is None else acc + a
                return i, (acc / n).astype(np.uint8), n

    def finish_blender(self):
        if getattr(self, 'p_', None):
            try: self.p_.wait(timeout=30)
            except Exception: self.p_.kill()
        if getattr(self, 'log', None): self.log.close()
        shutil.rmtree(getattr(self, 'tmp', '') or '/nonexistent', ignore_errors=True)

    # ------------------------------------------------------------------ the picture
    def scene_at(self, t):
        k = 0
        for i, s in enumerate(self.scenes):
            if t >= s['t0']: k = i
        return k

    def words(self, big, i):
        im = Image.fromarray(big); d = ImageDraw.Draw(im); t = i / FPS
        y = SAFE_TOP + 30; tt = self.title.upper(); f = self.f_title
        while f.getlength(tt) > W - 200 and f.size > 50: f = L.font(f.size - 6)
        L.Video.shadowed(d, (W / 2, y + f.size * 0.5), tt, f, (255, 226, 60), 7, (0, 0, 0)); y += f.size * 1.02
        L.Video.shadowed(d, (W / 2, y + 17), 'BY CLOSE QUARTERS', self.f_by, (255, 255, 255), 4, (0, 0, 0)); y += 42
        L.Video.shadowed(d, (W / 2, y + 22), TAGS[self.tag], self.f_sub, (120, 230, 255), 5, (0, 0, 0))
        k = self.scene_at(t); s = self.scenes[k]; age = t - s['t0']
        if age < 2.2:                                                          # the place's name, popping in on the landing (a GTA district name)
            pop = 1.0 + 0.25 * max(0.0, 1 - age / 0.18); a = min(1.0, (2.2 - age) / 0.3)
            f = L.font(int(self.f_place.size * pop)); nm = PLACES[s['key']]['name']
            col = tuple(int(c * a) for c in (255, 255, 255))
            L.Video.shadowed(d, (W / 2, 1250), nm, f, col, 7, (0, 0, 0), drop=(150, 40, 200))
        d.text((W / 2, SAFE_BOTTOM - 20), self.credit, font=self.f_credit, fill=(255, 255, 255), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        return np.asarray(im)

    def frame(self, i, raw):
        c = self.post(raw).copy()
        return self.words(ps2look.to_screen(c, W, H), i)

    def render(self, out):
        print('arcadetake:', ' > '.join('%s%s' % ('(%s) ' % s['stunt'] if 'stunt' in s else '', s['name']) for s in self.p['scenes']), '| %.1f s from %.2f' % (self.p['dur'], self.p['start']), flush=True)
        if '--frames' in sys.argv:
            arg = sys.argv[sys.argv.index('--frames') + 1]
            if arg in ('auto', 'dense'): fs = sorted(set(min(self.n - 1, int(round(x * FPS))) for x in OT.snap_times(self.p, arg == 'dense')))
            else: fs = sorted(min(int(x), self.n - 1) for x in arg.split(','))
            self.start_blender(fs); got = {}
            for _ in fs:
                i, im, _n = self.next_picture(); self.post.reset(); got[i] = self.frame(i, im)
            self.finish_blender()
            ims = [Image.fromarray(got[i]).resize((270, 480), Image.BILINEAR) for i in fs]
            cols = min(6, len(ims)); rows = (len(ims) + cols - 1) // cols
            sheet = Image.new('RGB', (270 * cols, 480 * rows))
            for j, im in enumerate(ims): sheet.paste(im, (270 * (j % cols), 480 * (j // cols)))
            sheet.save(out); print('sheet', out, K.record()['knobs'], fs); return
        import soundfile as sf
        part = out[:-4] + '.part.mp4'; wav = out[:-4] + '.wav'
        sf.write(wav, self.audio, self.sr)
        self.start_blender(None)
        pr = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                               '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', part], stdin=subprocess.PIPE)
        for _ in range(self.n):
            i, im, _n = self.next_picture(); pr.stdin.write(self.frame(i, im).tobytes())
        pr.stdin.close(); pr.wait(); self.finish_blender()
        rr = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', part, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out])
        os.remove(part); os.remove(wav)
        if rr.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as f:
            json.dump(dict(K.record(), plan=dict(t0=self.ts, t1=self.te, route=[s['name'] for s in self.p['scenes']], stunts=[s['stunt'] for s in self.p['scenes'][1:]])), f)
        print('done', out, K.record()['knobs'])


def OT_beat(bt, t):
    """Beats since the take started at second t (bt: the take's beat times, from 0)."""
    if len(bt) < 2: return t * 2.0
    i = 0
    while i < len(bt) - 2 and bt[i + 1] <= t: i += 1
    return i + (t - bt[i]) / max(1e-6, bt[i + 1] - bt[i])


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    Take(song_dir, seed, PT.window_start()).render(out)
