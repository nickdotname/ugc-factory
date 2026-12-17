#!/usr/bin/env python3
"""How New York must feel: New York as a 2002 PS2 open-world game, cut on bars (style `nycfeel`).

    python studio/nycfeel_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/nycfeel_video.py SONG_DIR SEED SHEET.png --frames 0,90,200

After a reel Dylan sent on 2026-12-16 for @nyc.daily.aesthetic (@alex_animate, "How Krakow must feel like...", 22.5K
likes, 10.4K sends), then his notes on three passes (docs/brain/reviews/2026-12-16-nycfeel.md): "old GTA style", "it
should actually look like people and real GTA graphics". So every scene is gameplay from a made-up 2002 PS2 New York:
chasing a cab up an avenue at night, walking behind someone over the bridge, a bodega corner, under the el, a train
window, a subway platform, a block party; textured streets end to end, MakeHuman people (CC0) on walk cycles, coronas
on every lamp, headlight and signal, wet-street reflections, haze for a draw distance, light trails, and a HUD (radar,
clock, money, the area's name) in our own fonts. All our own 3D (studio/planet/nycgta.py, Cycles, unlit and vertex-lit):
no game assets, no brands, no real people. The pixel-font line of the trend sits in the upper third.

Knobs (studio/knobs.py): borough (the subject: brooklyn, manhattan, queens, bronx, staten, subway, mixed), time (rain, clear, dusk, snow,
morning, or mixed: dusk into a wet night, shot by shot), line (the overlay, one of the lines for that borough and time).
Exits 3 (no video) where Blender's Python module is missing.
"""
import importlib.util, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
LW, LH = int(os.environ.get('CQ_NYC_W', '360')), int(os.environ.get('CQ_NYC_H', '640'))   # a PS2 frame's pixel density (640 x 448), blown up 3x
HOLD = 2                           # each picture is held for two frames (15 a second)
SHOT_SEC = 2.6                     # each scene holds at least this long (whole bars)
MAX_SEC = 24.0
FONT = os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf')   # fonts/LICENSE-DejaVu.txt; drawn at 12 px without smoothing and blown up: a pixel font
HUD_FONT = os.path.join(REPO, 'fonts', 'BarlowCondensed-Medium.ttf'); AREA_FONT = os.path.join(REPO, 'fonts', 'Fraunces-Italic.ttf')

# The scenes studio/planet/nycgta.py builds: (boroughs, shots it can be filmed with). tests/test_nycfeel.py checks this
# table against the @scene lines in nycgta.py. Every scene works at every time of day.
SCENES = {
    'avenue':    (('manhattan', 'brooklyn', 'queens', 'bronx', 'mixed'), ('chase', 'cctv', 'corner')),
    'plaza':     (('manhattan', 'mixed'), ('cctv', 'corner', 'walk')),
    'bridge':    (('brooklyn', 'manhattan', 'mixed'), ('walk', 'still')),
    'roof':      (('brooklyn', 'manhattan', 'queens', 'bronx', 'mixed'), ('pan',)),
    'park':      (('manhattan', 'brooklyn', 'queens', 'bronx', 'staten', 'mixed'), ('track', 'walk')),
    'chinatown': (('manhattan', 'queens', 'brooklyn', 'mixed'), ('walk', 'track')),
    'bodega':    (('brooklyn', 'bronx', 'queens', 'manhattan', 'staten', 'mixed'), ('walk', 'track', 'corner')),
    'counter':   (('brooklyn', 'bronx', 'queens', 'manhattan', 'staten', 'mixed'), ('two', 'cctv')),
    'stoop':     (('brooklyn', 'bronx', 'manhattan', 'queens', 'mixed'), ('track', 'corner')),
    'pizza':     (('manhattan', 'brooklyn', 'queens', 'bronx', 'staten', 'mixed'), ('two', 'cctv')),
    'laundromat': (('brooklyn', 'bronx', 'queens', 'manhattan', 'staten', 'mixed'), ('cctv', 'track')),
    'diner':     (('manhattan', 'queens', 'brooklyn', 'bronx', 'staten', 'mixed'), ('booth', 'track')),
    'el':        (('queens', 'bronx', 'brooklyn', 'subway', 'mixed'), ('walk', 'track', 'corner')),
    'court':     (('queens', 'bronx', 'brooklyn', 'mixed'), ('courtside', 'cctv')),
    'block':     (('bronx', 'brooklyn', 'staten', 'queens', 'mixed'), ('party', 'cctv', 'track')),
    'boardwalk': (('brooklyn', 'queens', 'staten', 'mixed'), ('walk', 'still', 'track')),
    'train':     (('queens', 'bronx', 'brooklyn', 'subway', 'staten', 'mixed'), ('window',)),
    'platform':  (('subway', 'manhattan', 'brooklyn', 'queens', 'bronx', 'mixed'), ('arrive', 'track')),
}
# what kind of camera each shot is: a montage never uses the same kind twice in a row and walks behind someone at most twice
FAMILY = {'chase': 'chase', 'walk': 'walk', 'party': 'walk', 'arrive': 'walk', 'track': 'track', 'cctv': 'high', 'corner': 'low', 'still': 'low',
          'pan': 'pan', 'two': 'cutscene', 'booth': 'cutscene', 'courtside': 'low', 'window': 'window'}
# the order a montage goes in: the big establishing views first, then the streets, the close and underground ones last
ORDER = ['avenue', 'plaza', 'bridge', 'roof', 'park', 'chinatown', 'bodega', 'counter', 'stoop', 'pizza', 'laundromat', 'diner', 'el', 'court', 'block', 'boardwalk',
         'train', 'platform']
BOROUGHS = ('brooklyn', 'manhattan', 'queens', 'bronx', 'staten', 'subway', 'mixed')
TIMES = ('rain', 'clear', 'dusk', 'snow', 'morning', 'mixed')
MIXED = ['dusk', 'dusk', 'clear', 'clear', 'rain', 'rain']      # `mixed`: the montage goes from dusk into a wet night
# the line over every scene (our own; the trend's wording, "must feel like", kept as people write it)
LINES = {
    'brooklyn': ['how brooklyn must feel like...', 'how brooklyn must feel at 2am...'],
    'manhattan': ['how manhattan must feel like...', 'how new york must feel like...', 'how midtown must feel at night...'],
    'queens': ['how queens must feel like...', 'how queens must feel under the 7...'],
    'bronx': ['how the bronx must feel like...', 'how the bronx must feel in the summer...'],
    'staten': ['how staten island must feel like...'],
    'subway': ['how the subway must feel at 2am...', 'how the subway must feel like...'],
    'mixed': ['how new york must feel like...', 'how nyc must feel like...', 'how nyc must have felt in 2002...'],
}
TIME_LINES = {'rain': ['how new york must feel after the rain...', 'how new york must feel at night...'], 'clear': ['how new york must feel at night...'],
              'dusk': ['how new york must feel at golden hour...'], 'snow': ['how new york must feel in the snow...'],
              'morning': ['how new york must feel at 6am...'], 'mixed': ['how new york must feel from dusk till 2am...']}
GRADES = {   # the colour filter over each shot: night blue-magenta (Vice City), dusk a warm brown haze and morning a grey-green
             # one (San Andreas), snow cold and lifted
    'rain': dict(gain=1.08, lift=(0.008, 0.002, 0.022), tint=(1.02, 0.95, 1.06), sat=1.14, crush=0.035),
    'clear': dict(gain=1.1, lift=(0.0, 0.006, 0.02), tint=(0.96, 0.98, 1.08), sat=1.1, crush=0.03),
    'dusk': dict(gain=1.08, lift=(0.06, 0.035, 0.02), tint=(1.08, 0.98, 0.86), sat=1.05, crush=0.04),
    'snow': dict(gain=1.05, lift=(0.03, 0.035, 0.05), tint=(0.95, 0.99, 1.08), sat=0.88, crush=0.02),
    'morning': dict(gain=1.0, lift=(0.03, 0.035, 0.025), tint=(1.0, 1.02, 0.97), sat=0.82, crush=0.03),
}
CLOCK = {'dusk': 19 * 60 + 12, 'clear': 22 * 60 + 31, 'rain': 23 * 60 + 41, 'snow': 60 + 20, 'morning': 6 * 60 + 35}
AREAS = {'brooklyn': 'BROOKLYN', 'manhattan': 'MANHATTAN', 'queens': 'QUEENS', 'bronx': 'THE BRONX', 'staten': 'STATEN ISLAND', 'subway': 'UNDERGROUND', 'mixed': 'NEW YORK'}


def lines_for(borough, time):
    """The lines that fit the borough and the time: no '2am' or 'at night' over dusk or morning, no summer in the snow."""
    out = list(LINES[borough])
    if borough in ('mixed', 'manhattan'): out += TIME_LINES[time]
    bad = {'dusk': ('2am', 'at night'), 'morning': ('2am', 'at night'), 'snow': ('summer',), 'mixed': ('6am', 'golden hour', '2am')}.get(time, ())
    out = [l for l in out if not any(b in l for b in bad)] or [LINES[borough][0]]
    return list(dict.fromkeys(out))


# The area card of each shot names a place in the borough the line names. A scene's card is drawn from its own names
# in that borough (SCENE_AREAS) or else from the borough's neighbourhoods (HOODS) and the scene's placeless names
# (ANYWHERE). tests/test_nycfeel.py checks that no borough's names turn up under another borough's line.
HOODS = {
    'manhattan': ['MIDTOWN', 'HARLEM', 'KIPS BAY', 'CHELSEA', 'THE LOWER EAST SIDE', 'THE EAST VILLAGE', 'WASHINGTON HEIGHTS', 'HELLS KITCHEN', 'INWOOD'],
    'brooklyn': ['BED-STUY', 'BUSHWICK', 'CROWN HEIGHTS', 'FLATBUSH', 'GREENPOINT', 'SUNSET PARK', 'BAY RIDGE', 'WILLIAMSBURG', 'DUMBO'],
    'queens': ['ASTORIA', 'JACKSON HEIGHTS', 'WOODSIDE', 'CORONA', 'FLUSHING', 'SUNNYSIDE', 'RIDGEWOOD', 'ELMHURST'],
    'bronx': ['MOTT HAVEN', 'THE GRAND CONCOURSE', 'FORDHAM', 'HUNTS POINT', 'MORRISANIA', 'PELHAM BAY', 'KINGSBRIDGE'],
    'staten': ['ST. GEORGE', 'STAPLETON', 'PORT RICHMOND', 'NEW DORP', 'TOTTENVILLE', 'WEST BRIGHTON'],
}
SCENE_AREAS = {
    'avenue': {'manhattan': ['MIDTOWN', 'HARLEM', 'KIPS BAY', 'CHELSEA'], 'brooklyn': ['DOWNTOWN BROOKLYN', 'FLATBUSH', 'BAY RIDGE'], 'queens': ['JACKSON HEIGHTS', 'ASTORIA', 'LONG ISLAND CITY'],
               'bronx': ['THE GRAND CONCOURSE', 'FORDHAM', 'MOTT HAVEN']},
    'plaza': {'manhattan': ['TIMES SQUARE', 'THE CROSSROADS', 'MIDTOWN']},
    'bridge': {'manhattan': ['TWO BRIDGES', 'CITY HALL'], 'brooklyn': ['DUMBO', 'BROOKLYN HEIGHTS']},
    'park': {'manhattan': ['THE RAMBLE', 'THE GREAT LAWN', 'INWOOD HILL'], 'brooklyn': ['PROSPECT PARK', 'FORT GREENE PARK'], 'queens': ['FLUSHING MEADOWS', 'ASTORIA PARK'],
             'bronx': ['CROTONA PARK', 'VAN CORTLANDT'], 'staten': ['CLOVE LAKES', 'SILVER LAKE']},
    'chinatown': {'manhattan': ['CHINATOWN'], 'queens': ['FLUSHING'], 'brooklyn': ['SUNSET PARK']},
    'el': {'queens': ['JACKSON HEIGHTS', 'WOODSIDE', 'SUNNYSIDE'], 'bronx': ['WESTCHESTER AV', 'JEROME AV', 'PARKCHESTER'], 'brooklyn': ['BUSHWICK', 'BROADWAY', 'NEW LOTS']},
    'court': {'queens': ['CORONA'], 'bronx': ['MORRISANIA', 'MOTT HAVEN'], 'brooklyn': ['BROWNSVILLE', 'BUSHWICK']},
    'train': {'queens': ['QUEENSBORO PLAZA', '61 ST WOODSIDE'], 'bronx': ['149 ST', 'FORDHAM RD'], 'brooklyn': ['MARCY AV', 'MYRTLE AV'], 'staten': ['THE SIR', 'ST. GEORGE']},
    'platform': {'manhattan': ['14 ST', 'CANAL ST', '125 ST'], 'brooklyn': ['DEKALB AV', 'BROADWAY JCT', 'BERGEN ST'], 'queens': ['74 ST', 'QUEENSBORO PLAZA'], 'bronx': ['149 ST', 'FORDHAM RD']},
    'boardwalk': {'brooklyn': ['CONEY ISLAND', 'BRIGHTON BEACH'], 'queens': ['THE ROCKAWAYS'], 'staten': ['MIDLAND BEACH', 'SOUTH BEACH']},
}
ANYWHERE = {'roof': ['TAR BEACH', 'THE ROOF'], 'counter': ['THE BODEGA', 'THE CORNER STORE'], 'block': ['THE BLOCK'], 'court': ['THE COURTS'], 'park': ['THE PARK'],
            'platform': ['UNDERGROUND'], 'train': ['THE ELEVATED'], 'laundromat': ['THE LAUNDROMAT', 'WASH & FOLD'], 'pizza': ['THE SLICE SHOP', '$1 SLICE'],
            'diner': ['THE DINER', 'LATE NIGHT'], 'stoop': ['THE STOOP', 'THE BLOCK'], 'bridge': ['THE BRIDGE']}
# the stations a platform shot can be in, by borough (the sign on the wall says the same; nycgta.STATIONS has their lines)
STATIONS = {'manhattan': ['14 ST', 'CANAL ST', '125 ST'], 'brooklyn': ['DEKALB AV', 'BROADWAY JCT', 'BERGEN ST'], 'queens': ['74 ST', 'QUEENSBORO PLAZA'], 'bronx': ['149 ST', 'FORDHAM RD']}
REAL = ('manhattan', 'brooklyn', 'queens', 'bronx', 'staten')


def areas_for(scene, boro):
    """The names an area card for this scene may show in this borough (boro one of REAL)."""
    own = SCENE_AREAS.get(scene, {}).get(boro)
    return list(own or HOODS[boro]) + ANYWHERE.get(scene, [])


def boro_of_shot(scene, borough, r):
    """The real borough a shot is in: the montage's own, or for `mixed` and `subway` one of the scene's boroughs."""
    if borough in REAL: return borough
    return r.choice([b for b in REAL if b in SCENES[scene][0]] or ['manhattan'])


OFF = set()          # built but kept out of the picker
SEASON = {'snow': {'block', 'court', 'boardwalk', 'stoop'}}     # summer scenes are not shown in the snow


def scenes_for(borough, time):
    return [s for s in ORDER if s not in OFF and borough in SCENES[s][0] and s not in SEASON.get(time, ())]


def pick_shots(scenes, r):
    """A camera for each scene: never the same kind twice running, behind-a-walker at most twice a montage (a small
    search over each scene's shots in a random order; if no montage meets both, the first rule gives)."""
    opts = [r.sample(list(SCENES[sc][1]), len(SCENES[sc][1])) for sc in scenes]
    def go(k, last, walks):
        if k == len(scenes): return []
        for sh in opts[k]:
            f = FAMILY[sh]
            if f == last or (f == 'walk' and walks >= 2): continue
            rest = go(k + 1, f, walks + (f == 'walk'))
            if rest is not None: return [sh] + rest
        return None
    out = go(0, None, 0)
    if out is None:
        out, last = [], None
        for o in opts:
            sh = next((s_ for s_ in o if FAMILY[s_] != last), o[0]); out.append(sh); last = FAMILY[sh]
    return out


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed
        r = random.Random(seed)
        # the lead scene is the subject nightly freshens (nightly.SUBJECT): a page never opens on the same place twice in 3 nights
        self.lead = K.pick('lead', list(ORDER), r)
        self.borough = K.pick('borough', [b for b in BOROUGHS if b in SCENES[self.lead][0]], r)
        if self.lead not in SCENES or self.borough not in SCENES[self.lead][0]: self.lead = scenes_for(self.borough, 'rain')[0]
        self.time = K.pick('time', list(TIMES), r, weights=[3, 2, 2, 1, 1, 3])
        if self.time not in TIMES: self.time = 'rain'
        if self.lead not in scenes_for(self.borough, self.time): self.lead = scenes_for(self.borough, self.time)[0]
        self.line = K.pick('line', lines_for(self.borough, self.time), r)
        if self.line not in lines_for(self.borough, self.time): self.line = lines_for(self.borough, self.time)[0]
        self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        spb = 60.0 / self.song['tempo']; bar = 4 * spb; self.bar = bar
        b0 = math.ceil(audio.beat_of_time(self.song, t0) / 4 - 1e-6) * 4; t0 = audio.time_of_beat(self.song, b0)
        per = max(1, math.ceil(SHOT_SEC / bar - 1e-6))                            # bars a scene
        pool = scenes_for(self.borough, self.time)
        n = r.randint(4, max(4, min(6, len(pool), int(MAX_SEC // (per * bar)))))        # 4-6 shots
        # the lead scene first, the rest drawn from the borough's pool in the montage's order
        first = self.lead; rest = [p_ for p_ in pool if p_ != first]
        pick = [first] + sorted(r.sample(rest, min(n - 1, len(rest))), key=ORDER.index)
        shots = pick_shots(pick, r); times = [MIXED[min(k, len(MIXED) - 1)] if self.time == 'mixed' else self.time for k in range(len(pick))]
        if os.environ.get('CQ_NYC_SCENES'): pick = os.environ['CQ_NYC_SCENES'].split(','); n = len(pick); shots = pick_shots(pick, r); times = [MIXED[min(k, 5)] if self.time == 'mixed' else self.time for k in range(n)]
        if os.environ.get('CQ_NYC_SHOTS'):                                     # a sample with chosen scene:shot:time
            trip = [x.split(':') for x in os.environ['CQ_NYC_SHOTS'].split(',')]; pick = [t_[0] for t_ in trip]; shots = [t_[1] for t_ in trip]; times = [t_[2] for t_ in trip]; n = len(pick)
        while len(pick) < n: pick.append(pick[len(pick) % len(pool)]); shots.append(r.choice(SCENES[pick[-1]][1])); times.append(times[-1])
        self.shots = []
        tb = lambda b: audio.time_of_beat(self.song, b0 + 4 * b) - t0
        for k, sc in enumerate(pick):
            self.shots.append(dict(scene=sc, shot=shots[k], time=times[k], t0=tb(k * per), t1=tb((k + 1) * per), bars=per))
        end_t = t0 + tb(n * per)
        self.t0, self.t1 = t0, end_t
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(song_dir, 'master.ogg')], capture_output=True, text=True).stdout.strip() or 0)
        if dur and end_t > dur - 0.2: print('not rendered: the song ends before the montage does'); sys.exit(3)
        a = audio.load(self.slug, t0, end_t); self.a = a
        self.n = a['n'] // HOLD * HOLD
        self.shots[-1]['t1'] = max(self.shots[-1]['t1'], self.n / FPS + 0.1)
        self.beats_t = [(f / FPS) for _b, f in a['beats']]
        self.kick = audio.hits(a['kicks'], self.n, 7.0)
        self.caption = self.line
        for s_ in self.shots:                                                   # the borough each shot is in and its area card
            s_['boro'] = boro_of_shot(s_['scene'], self.borough, r); s_['area'] = r.choice(areas_for(s_['scene'], s_['boro']))
            if s_['scene'] == 'platform': s_['station'] = r.choice(STATIONS[s_['boro']])
            if s_.get('station') and s_['area'] not in ANYWHERE['platform']: s_['area'] = s_['station']
        self.areas = [s_['area'] for s_ in self.shots]
        self._tmp = None; self._sheet = None
        self.overlay = self._overlay()

    # ---- the line, in a pixel font
    def _overlay(self):
        """The line, big, as a pixel font: DejaVu Sans Mono Bold rasterised at 12 px with no smoothing, thickened by
        one pixel, blown up with hard edges; broken into two lines where one would not fit big; yellow with a dark
        drop shadow and outline. RGBA, full size."""
        f = ImageFont.truetype(FONT, 12)
        words = self.line.split(); rows = [self.line]
        if len(self.line) > 20:                                    # two balanced rows
            best = None
            for k in range(1, len(words)):
                a_, b_ = ' '.join(words[:k]), ' '.join(words[k:]); m = max(len(a_), len(b_))
                if best is None or m < best[0]: best = (m, [a_, b_])
            rows = best[1]
        smalls = []
        for row in rows:
            adv = [int(round(f.getlength(c))) for c in row]
            sm = Image.new('L', (sum(adv) + 6, 18), 0); d = ImageDraw.Draw(sm); d.fontmode = '1'; x = 1
            for c, a in zip(row, adv): d.text((x, 1), c, font=f, fill=255); x += a
            box = sm.getbbox(); smalls.append(sm.crop((box[0], 0, box[2], 18)) if box else sm)
        wmax = max(s_.width for s_ in smalls)
        scale = max(3, min(8, int(960 // wmax))); self.px = scale
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        lh = 15 * scale; y0 = int(0.25 * H) - (lh * len(rows)) // 2; boxes = []
        for k, sm in enumerate(smalls):
            big = sm.resize((sm.width * scale, sm.height * scale), Image.NEAREST)
            x0 = (W - big.width) // 2; y = y0 + k * lh
            edge = big.filter(ImageFilter.MaxFilter(2 * (scale // 2) + 1))
            L.paste(Image.new('RGBA', big.size, (30, 18, 4, 255)), (x0 + scale, y + scale), edge)    # shadow
            L.paste(Image.new('RGBA', big.size, (30, 18, 4, 255)), (x0, y), edge)                    # outline
            L.paste(Image.new('RGBA', big.size, (255, 236, 70, 255)), (x0, y), big)
            boxes.append((x0, y, x0 + big.width + scale, y + big.height + scale))
        self.text_box = (min(b[0] for b in boxes), boxes[0][1], max(b[2] for b in boxes), boxes[-1][3])
        return L

    # ---- Blender
    def plan(self, frames):
        return dict(w=LW, h=LH, seed=self.seed, samples=int(os.environ.get('CQ_NYC_SAMPLES', '2')), time=self.time,
                    segments=[dict(scene=s['scene'], shot=s['shot'], time=s['time'], t0=s['t0'], t1=s['t1'], boro=s['boro'], area=s['area'], station=s.get('station')) for s in self.shots],
                    beats=self.beats_t, frames=[dict(i=i, t=i / FPS, kick=float(self.kick[min(i, self.n - 1)])) for i in frames])

    def blender(self, frames):
        if importlib.util.find_spec('bpy') is None: print('not rendered: no bpy (Blender as a Python module) on this host'); sys.exit(3)
        self._tmp = tempfile.mkdtemp(prefix='nycfeel_')
        json.dump(self.plan(frames), open(os.path.join(self._tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self._tmp, 'blender.log'), 'w')
        p = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'nycgta.py'), os.path.join(self._tmp, 'plan.json'), self._tmp], stdout=log, stderr=subprocess.STDOUT)
        if p.returncode: print(open(os.path.join(self._tmp, 'blender.log')).read()[-3000:]); sys.exit('nycfeel: Blender failed')
        for ln in open(os.path.join(self._tmp, 'blender.log')):                 # what the camera check found, shot by shot
            if ln.startswith(('camera check', 'built')): print(ln.rstrip())

    # ---- the PS2 pass: coronas, their reflections in the wet street, light trails, the colour filter
    def _sprite(self, px, kind):
        """A corona: a soft core, a wider glow and a four-point star (lamps get a fainter diagonal cross too)."""
        key = (int(px * 2), kind)
        if key in self._spr: return self._spr[key]
        s = max(2.0, px); R = int(s * 2.6) + 2
        yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        r2 = xx ** 2 + yy ** 2
        a = np.exp(-r2 / (2 * (0.22 * s) ** 2)) + 0.35 * np.exp(-r2 / (2 * (0.6 * s) ** 2))
        star = np.exp(-np.abs(yy) / 0.6) * np.clip(1 - np.abs(xx) / (2.5 * s), 0, 1) ** 2 + np.exp(-np.abs(xx) / 0.6) * np.clip(1 - np.abs(yy) / (2.5 * s), 0, 1) ** 2
        a += (0.55 if kind in ('lamp', 'head', 'signal', 'globe', 'beacon') else 0.25) * star
        if kind in ('lamp', 'head'):
            d1 = np.exp(-np.abs(xx - yy) / 0.8) * np.clip(1 - np.sqrt(r2) / (1.6 * s), 0, 1) ** 2
            d2 = np.exp(-np.abs(xx + yy) / 0.8) * np.clip(1 - np.sqrt(r2) / (1.6 * s), 0, 1) ** 2
            a += 0.18 * (d1 + d2)
        self._spr[key] = (a, R); return self._spr[key]

    def _streak(self, px):
        key = int(px * 2)
        if key in self._str: return self._str[key]
        s = max(2.0, px); Rx = int(s * 0.9) + 1; Ry = int(s * 4.5) + 2
        yy, xx = np.mgrid[-Ry:Ry + 1, -Rx:Rx + 1].astype(np.float32)
        a = np.exp(-xx ** 2 / (2 * (0.28 * s) ** 2)) * np.exp(-yy ** 2 / (2 * (1.6 * s) ** 2))
        self._str[key] = (a, Rx, Ry); return self._str[key]

    @staticmethod
    def _add(img, spr, x, y, rx, ry, col):
        h, w = img.shape[:2]; x, y = int(round(x)), int(round(y))
        x0, x1, y0, y1 = x - rx, x + rx + 1, y - ry, y + ry + 1
        sx0, sy0 = max(0, -x0), max(0, -y0); sx1, sy1 = spr.shape[1] - max(0, x1 - w), spr.shape[0] - max(0, y1 - h)
        if sx1 <= sx0 or sy1 <= sy0: return
        img[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] += spr[sy0:sy1, sx0:sx1, None] * np.asarray(col, np.float32)[None, None]

    def picture(self, i):
        k = i // HOLD * HOLD if not self._sheet else i
        if getattr(self, '_last', (None,))[0] == k: return self._last[1]
        if not hasattr(self, '_spr'): self._spr, self._str = {}, {}
        p = os.path.join(self._tmp, 'f%05d.png' % k); a = np.asarray(Image.open(p).convert('RGB'), np.float32) / 255.0
        info = json.load(open(p[:-4] + '.json'))
        if not self._sheet: os.remove(p); os.remove(p[:-4] + '.json')
        g = GRADES[info.get('time', 'rain') if info.get('time') in GRADES else 'rain']
        for x, y, px, r_, g_, b_, al in info['refl']:                         # wet street: the lights' streaks
            spr, rx, ry = self._streak(px * 0.8)
            self._add(a, spr, x, y + px * 1.2, rx, ry, (r_ * al * 0.42, g_ * al * 0.42, b_ * al * 0.42))
        for x, y, px, r_, g_, b_, al, kind in info['coronas']:
            if px < 0.6 or al < 0.03: continue
            k_ = {'lamp': 0.85, 'head': 0.95, 'tail': 0.7, 'signal': 0.9, 'globe': 0.8, 'bulb': 0.6, 'beacon': 0.9}.get(kind, 0.7)
            spr, R = self._sprite(min(px, 46), kind)
            self._add(a, spr, x, y, R, R, (r_ * al * k_, g_ * al * k_, b_ * al * k_))
        a = a * g['gain']
        grey = a.mean(-1, keepdims=True); a = grey + (a - grey) * g['sat']
        a = a * np.asarray(g['tint'], np.float32) + np.asarray(g['lift'], np.float32)
        a = (a - g['crush']) / (1 - g['crush'])
        a = a / (1 + 0.18 * np.clip(a - 0.8, 0, None))                         # bright things roll off, not clip hard
        a = np.clip(a, 0, 1)
        prev = getattr(self, '_trail', None)                                    # light trails: a third of the last picture stays
        cut = self.shot_at(k / FPS) != self.shot_at(max(0, k - HOLD) / FPS)
        if prev is not None and not self._sheet and not cut: a = 0.66 * a + 0.34 * np.maximum(prev, a * 0.9)
        self._trail = a
        im = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
        big = im.resize((W, H), Image.NEAREST).filter(ImageFilter.GaussianBlur(0.7))
        big = self._weather(big, k, info)
        self._last = (k, big, info); return big

    def _weather(self, img, k, info):
        """Rain as slanted streaks, snow as drifting flakes, over the picture (outdoors only)."""
        tm = info.get('time'); 
        if info.get('inside') or tm not in ('rain', 'snow'): return img
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); rs = random.Random(1000 + k)
        if tm == 'rain':
            for _ in range(260):
                x, y = rs.uniform(-100, W), rs.uniform(-100, H); L_ = rs.uniform(40, 110)
                d.line((x, y, x + 0.18 * L_, y + L_), fill=(200, 210, 235, rs.randint(40, 95)), width=2)
        else:
            t = k / FPS
            for j in range(320):
                r2 = random.Random(j); x0, y0, sp, sz = r2.uniform(0, W), r2.uniform(0, H), r2.uniform(60, 160), r2.uniform(3, 9)
                y = (y0 + sp * t) % H; x = (x0 + 30 * math.sin(t * 0.8 + j)) % W
                d.ellipse((x - sz / 2, y - sz / 2, x + sz / 2, y + sz / 2), fill=(240, 244, 255, r2.randint(120, 220)))
        img = img.convert('RGBA'); img.alpha_composite(lay); return img.convert('RGB')

    # ---- the HUD: radar, clock, money, the area's name (our own fonts and drawing; no game's marks)
    def _hud(self, img, i):
        info = self._last[2]; d = ImageDraw.Draw(img)
        t = i / FPS
        # radar, bottom-left above the caption area
        R = 150; cx, cy = 200, 1380
        if not hasattr(self, '_radar_bg'):
            m = Image.new('L', (2 * R + 1, 2 * R + 1), 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * R, 2 * R), fill=255); self._radar_mask = m
        layer = Image.new('RGBA', (2 * R + 1, 2 * R + 1), (34, 44, 38, 200)); ld = ImageDraw.Draw(layer)
        yaw = math.radians(info.get('yaw', 0.0)); px, py = info.get('pos', (0, 0)); sc = 1.05
        def to(x, y):
            dx, dy = (x - px) * sc, (y - py) * sc
            c_, s_ = math.cos(yaw), math.sin(yaw)
            rx, ry = dx * c_ - dy * s_, dx * s_ + dy * c_
            return R + rx, R - ry
        for x0, y0, x1, y1, wd in info.get('map', []):
            ld.line([to(x0, y0), to(x1, y1)], fill=(150, 156, 150, 255), width=max(3, int(wd * sc * 0.8)))
        for bx, by, bc in ((px + 60, py + 120, (240, 210, 40)), (px - 40, py + 260, (230, 60, 60)), (px + 110, py - 30, (90, 170, 255))):
            qx, qy = to(bx, by)
            if (qx - R) ** 2 + (qy - R) ** 2 < (R - 10) ** 2: ld.rectangle((qx - 7, qy - 7, qx + 7, qy + 7), fill=bc + (255,), outline=(0, 0, 0, 255), width=2)
        nx_, ny_ = to(px, py + 1e4); ang = math.atan2(ny_ - R, nx_ - R)
        img.paste(layer, (cx - R, cy - R), Image.composite(layer, Image.new('RGBA', layer.size, (0, 0, 0, 0)), self._radar_mask).split()[3])
        d.ellipse((cx - R - 6, cy - R - 6, cx + R + 6, cy + R + 6), outline=(10, 10, 10), width=9)
        d.ellipse((cx - R - 2, cy - R - 2, cx + R + 2, cy + R + 2), outline=(220, 220, 210), width=3)
        tri = [(cx, cy - 22), (cx - 14, cy + 14), (cx, cy + 6), (cx + 14, cy + 14)]
        d.polygon(tri, fill=(250, 250, 250), outline=(0, 0, 0)); d.line(tri + [tri[0]], fill=(0, 0, 0), width=3)
        nxp, nyp = cx + (R + 2) * math.cos(ang), cy + (R + 2) * math.sin(ang)
        d.ellipse((nxp - 20, nyp - 20, nxp + 20, nyp + 20), fill=(20, 20, 20), outline=(230, 230, 220), width=2)
        f = ImageFont.truetype(HUD_FONT, 34); d.text((nxp, nyp), 'N', font=f, fill=(250, 250, 250), anchor='mm')
        # clock and money, top right
        sh = self.shots[self.shot_at(t)]
        mins = (CLOCK.get(sh['time'], 23 * 60) + int(t)) % (24 * 60)
        fc = ImageFont.truetype(HUD_FONT, 92); fm = ImageFont.truetype(HUD_FONT, 76)
        clock = '%02d:%02d' % (mins // 60, mins % 60); money = '$%08d' % (420 + 25 * int(t * 0.8))
        for txt, f_, y, col in ((clock, fc, 70, (236, 230, 214)), (money, fm, 168, (126, 200, 120))):
            d.text((W - 60, y), txt, font=f_, fill=col, anchor='ra', stroke_width=6, stroke_fill=(8, 8, 8))
        d.rectangle((W - 330, 262, W - 60, 282), fill=(8, 8, 8)); d.rectangle((W - 326, 266, W - 64 - int(40 * (1 + math.sin(t * 0.2))), 278), fill=(200, 40, 40))
        # the area's name as you enter it: fades in and out at the start of each scene
        k = self.shot_at(t); u = t - self.shots[k]['t0']
        al = min(1.0, u / 0.3) * min(1.0, max(0.0, (2.2 - u) / 0.5))
        if al > 0.02:
            name = self.areas[k]
            sz = 104
            while sz > 50 and ImageFont.truetype(AREA_FONT, sz).getlength(name) > W - 160: sz -= 4
            fa = ImageFont.truetype(AREA_FONT, sz)
            lay = Image.new('RGBA', (W, 200), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            dl.text((W - 70, 100), name, font=fa, fill=(232, 226, 210, 255), anchor='rm', stroke_width=7, stroke_fill=(10, 10, 10, 255))
            r_, g_, b_, a_ = lay.split(); a_ = a_.point(lambda v: int(v * al))
            img.paste(lay, (0, 1080), Image.merge('RGBA', (r_, g_, b_, a_)).split()[3])
        return img

    def frame(self, i):
        img = self.picture(i).copy()
        k = self.shot_at(i / FPS); s = self.shots[k]; u = i / FPS - s['t0']
        if k > 0 and u < 0.1:                                                   # a hard cut with one dark frame, like a game's camera switch
            img = Image.fromarray((np.asarray(img, np.float32) * (0.4 + 6 * u)).clip(0, 255).astype(np.uint8))
        img = self._hud(img.convert('RGB'), i)
        img.paste(self.overlay, (0, 0), self.overlay)
        return np.asarray(img)

    def shot_at(self, t):
        return max([k for k, s in enumerate(self.shots) if s['t0'] <= t + 1e-6], default=0)

    # ---- out
    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; self._sheet = fs
            self.blender(sorted(set(fs)))
            ims = [Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS) for f in fs]
            if os.environ.get('CQ_FULL'):
                for f in fs: Image.fromarray(self.frame(f)).save(out[:-4] + '_f%d.png' % f)
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); shutil.rmtree(self._tmp, ignore_errors=True)
            print('sheet', out, K.record()['knobs'], self.n, 'frames; cuts', [(s['scene'], round(s['t0'], 2)) for s in self.shots]); return
        self.blender(list(range(0, self.n, HOLD)))
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-tune', 'grain', '-crf', os.environ.get('CQ_CRF', '15'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '18M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '36M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait(); shutil.rmtree(self._tmp, ignore_errors=True)
        aud = out[:-4] + '.m4a'
        audio.audio_clip(self.slug, self.t0, self.t0 + self.n / FPS, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption, scenes=[dict(scene=s['scene'], t=round(s['t0'], 3)) for s in self.shots])
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 50.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
