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
import datetime, importlib.util, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import nycfeel_places as PL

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


def wrap(text, font, width):
    """text broken into rows no wider than width (at word breaks)."""
    rows, cur = [], ''
    for w_ in text.split():
        nxt = (cur + ' ' + w_).strip()
        if cur and font.getlength(nxt) > width: rows.append(cur); cur = w_
        else: cur = nxt
    return rows + ([cur] if cur else [])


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


# ============================================================================================ pass 7: formats (2026-12-17)
# Dylan on pass 6: "these variants are very similar. I feel like this whole thing needs to be improved so the long term
# can remain strong." Every post was one template (4-6 shots, the same HUD and the same yellow line). Now a video is one
# of several structures (knob `format`, nightly's subject, so two posts in a row differ), set in a real neighbourhood
# (knob `hood`, studio/nycfeel_places.py), on a day that is something (knob `event`). docs/brain/reviews/2026-12-17-nycfeel-engine.md
FORMATS = ['montage', 'oneplace', 'seasons', 'route', 'mission', 'cutscene', 'pov', 'map']
FORMAT_W = {'montage': 1, 'oneplace': 2, 'seasons': 2, 'route': 2, 'mission': 2, 'cutscene': 2, 'pov': 2, 'map': 2}
# GO-LIVE: the formats nightly may draw. ['montage'] is the behaviour before pass 7 (Dylan has not seen the samples yet);
# when he approves them, change this one line to `LIVE = list(FORMATS)`. CQ_NYC_FORMATS=all opens them all for a sample.
LIVE = ['montage']
HUDS = {'montage': 'full', 'oneplace': 'minimal', 'seasons': 'minimal', 'route': 'minimal', 'mission': 'full', 'cutscene': 'letterbox', 'pov': 'none', 'map': 'full'}
CAPTIONS = {'montage': ['feel'], 'oneplace': ['place', 'time', 'year'], 'seasons': ['place'], 'route': ['train', 'time', 'place'], 'mission': ['mission'],
            'cutscene': ['none'], 'pov': ['pov'], 'map': ['place', 'year', 'feel']}
# What a day can be: its light (times), who is out (season: what they wear), how many (crowd), the HUD clock's start.
EVENTS = {
    'none': dict(times=['rain', 'clear', 'dusk', 'morning'], season=None, crowd=1.0, w=5),
    'firstsnow': dict(times=['snow'], season='winter', crowd=0.8, w=1),
    'heatwave': dict(times=['dusk', 'clear'], season='summer', crowd=1.15, w=1),
    'blackout': dict(times=['blackout'], season=None, crowd=0.8, w=1),
    'rushhour': dict(times=['rush'], season=None, crowd=1.5, w=1),
    'empty': dict(times=['clear', 'rain'], season=None, crowd=0.15, w=1, clock=4 * 60 + 12),
    'halloween': dict(times=['dusk', 'clear'], season=None, crowd=1.1, w=1, clock=20 * 60 + 5),
    'xmas': dict(times=['clear', 'snow'], season='winter', crowd=1.0, w=1),
    'nye': dict(times=['clear'], season='winter', crowd=1.2, w=1),
}
GRADES['rush'] = dict(gain=1.08, lift=(0.04, 0.025, 0.03), tint=(1.05, 0.96, 0.95), sat=1.05, crush=0.035)
GRADES['blackout'] = dict(gain=1.15, lift=(0.0, 0.005, 0.02), tint=(0.92, 0.97, 1.1), sat=0.95, crush=0.02)
CLOCK.update(rush=17 * 60 + 48, blackout=21 * 60 + 34)
# Where a camera holds still for the whole video (oneplace, seasons): pans and stills outdoors.
LOCKED = [('bodega', 'corner'), ('avenue', 'cctv'), ('avenue', 'corner'), ('el', 'corner'), ('stoop', 'corner'), ('block', 'cctv'), ('plaza', 'cctv'),
          ('court', 'cctv'), ('bridge', 'still'), ('boardwalk', 'still')]
# One continuous take behind someone walking (or the cab): route, pov, map. And where the walk is going (route's waypoint).
WALKS = [('bodega', 'walk'), ('el', 'walk'), ('chinatown', 'walk'), ('bridge', 'walk'), ('boardwalk', 'walk'), ('park', 'walk'), ('plaza', 'walk'), ('block', 'party'),
         ('platform', 'arrive')]
WALKS.remove(('block', 'party'))          # a party, not a walk somewhere
GOAL = {'bodega': 'THE BODEGA', 'el': 'THE STATION', 'chinatown': 'DUMPLINGS', 'bridge': 'MANHATTAN', 'boardwalk': 'THE WHEEL', 'park': 'THE GATE', 'plaza': 'THE SQUARE',
        'block': 'THE SPEAKERS', 'platform': 'THE LAST CAR', 'avenue': 'THE DROP-OFF'}
MONTHS = [('APRIL', 'none', 'rush', None, 'APRIL SHOWERS'), ('JULY', 'heatwave', 'dusk', 'summer', '94°F'), ('OCTOBER', 'halloween', 'clear', None, 'THE 31ST'),
          ('DECEMBER', 'xmas', 'snow', 'winter', 'FIRST SNOW')]
# Small stories in a few gameplay shots: the title card, the objective, the end card. Our own words and type.
MISSIONS = [
    dict(key='cheese', title='CHOPPED CHEESE RUN', goal='Get to the bodega before the grill shuts off.', done='RUN COMPLETE', pay='-$6.50',
         shots=[('bodega', 'walk'), ('counter', 'two'), ('counter', 'cctv')]),
    dict(key='lasttrain', title='LAST TRAIN', goal='Make the last {line} home.', done='MADE IT', pay='-$2.90', shots=[('el', 'walk'), ('el', 'track'), ('train', 'window')]),     # all on the el's own line (the platform scene is underground)
    dict(key='slice', title='LAST SLICE', goal='Get a slice before they pull the last pie.', done='SLICE SECURED', pay='-$3.50',
         shots=[('avenue', 'chase'), ('pizza', 'two'), ('pizza', 'cctv')]),
    dict(key='laundry', title='LAUNDRY DAY', goal='Get your stuff out before the dryer stops.', done='STILL WARM', pay='-$4.75',
         shots=[('bodega', 'track'), ('laundromat', 'track'), ('laundromat', 'cctv')]),
    dict(key='roof', title='TAR BEACH', goal='Get up to the roof before the {line} goes by.', done='YOU MADE IT UP', pay='+$0.00',
         shots=[('avenue', 'cctv'), ('stoop', 'track'), ('roof', 'pan')]),
    dict(key='diner', title='3AM BREAKFAST', goal='Get a booth before the bars let out.', done='BOOTH SECURED', pay='-$9.25',
         shots=[('avenue', 'chase'), ('diner', 'track'), ('diner', 'booth')]),
    dict(key='wheel', title='LAST RIDE', goal='Catch the wheel before they shut it down.', done='RIDE COMPLETE', pay='-$8.00',
         shots=[('boardwalk', 'walk'), ('boardwalk', 'still'), ('boardwalk', 'track')]),
    dict(key='next', title='GOT NEXT', goal='Get on the court before the lights go off.', done='WINNERS STAY', pay='+$20.00',
         shots=[('el', 'walk'), ('court', 'courtside'), ('court', 'cctv')]),
]
# Short scenes between two people, letterboxed, with subtitles. {line}: a line that stops in the neighbourhood.
CUTSCENES = {
    'counter': dict(shots=['two', 'cctv', 'two'], who=('YOU', 'BOSS'), scripts=[
        [('YOU', 'lemme get a chopped cheese'), ('BOSS', "grill's off. it's 2am."), ('YOU', 'you said that last night'), ('BOSS', '...salt pepper ketchup?')],
        [('YOU', 'you got change for a twenty?'), ('BOSS', 'for you? no.'), ('YOU', "i've been coming here six years"), ('BOSS', 'and still no change.')],
        [('BOSS', 'where you been? two days.'), ('YOU', 'upstate. my aunt.'), ('BOSS', 'the cat thought you moved.'), ('YOU', "tell the cat i'm back.")]]),
    'pizza': dict(shots=['two', 'cctv', 'two'], who=('YOU', 'SAL'), scripts=[
        [('SAL', 'plain slice. three fifty.'), ('YOU', 'it was a dollar last week'), ('SAL', 'that was the dollar place.'), ('SAL', 'this is the pizza place.')],
        [('YOU', 'can you heat it up again'), ('SAL', 'it just came out the oven'), ('YOU', "it's for the walk. it's cold out."), ('SAL', '...two minutes.')]]),
    'diner': dict(shots=['booth', 'track', 'booth'], who=('YOU', 'DOT'), scripts=[
        [('DOT', 'more coffee, hon?'), ('YOU', 'is this the same pot from before'), ('DOT', 'same pot since 1987.'), ('YOU', '...yeah fill it up')],
        [('YOU', 'eggs, rye toast, home fries'), ('DOT', 'at 3am?'), ('YOU', "it's breakfast somewhere"), ('DOT', "it's breakfast here. always.")]]),
    'laundromat': dict(shots=['cctv', 'track', 'cctv'], who=('YOU', 'MRS. K'), scripts=[
        [('MRS. K', 'that dryer is mine'), ('YOU', "it's been done an hour"), ('MRS. K', "and it's still mine."), ('YOU', "...i'll wait.")],
        [('YOU', 'you got quarters?'), ('MRS. K', 'it takes cards now.'), ('YOU', 'since when'), ('MRS. K', 'since you stopped coming.')]]),
    # the stoop has no close two-shot yet (its corner camera looks up the block): kept here, not drawn (CUTSCENE_OFF)
    'stoop': dict(shots=['corner'], who=('YOU', 'MS. JEAN'), scripts=[
        [('MS. JEAN', "you're home late"), ('YOU', 'missed the last {line}'), ('MS. JEAN', 'again?'), ('YOU', "it's the {line}, ms. jean.")],
        [('YOU', 'you been out here all night?'), ('MS. JEAN', "since '79."), ('YOU', '...fair'), ('MS. JEAN', "sit down. it's nice out.")]]),
    'roof': dict(shots=['pan'], who=('YOU', 'DEE'), scripts=[
        [('YOU', 'you hear the {line} from up here?'), ('DEE', 'every eight minutes.'), ('YOU', 'you stop hearing it?'), ('DEE', 'never.')],
        [('DEE', 'we should get out of here one day'), ('YOU', 'and go where'), ('DEE', '...a bigger roof.')]]),
    'platform': dict(shots=['arrive', 'track'], who=('YOU', 'STRANGER'), scripts=[
        [('STRANGER', 'this one going to the city?'), ('YOU', 'other side. up and over.'), ('STRANGER', "...it's pulling in right now isn't it"), ('YOU', 'yeah.')]]),
}
CUTSCENE_OFF = {'stoop'}
# First person: what's in the hand on the walk, and what the line says.
POV_LINES = {
    'slice': ['pov: you got the last slice and the {line} is 8 min away', 'pov: $1 slice, {hood}, 2am', 'pov: walking it off in {hood}'],
    'coffee': ['pov: coffee, {hood}, 7am', 'pov: you made the {line} with your coffee intact', 'pov: the bodega coffee hits different in {hood}'],
    'phone': ['pov: 2am in {hood} and the {line} is late', 'pov: you missed the last {line}', 'pov: walking home in {hood}'],
}
HOLD_ITEMS = ['slice', 'coffee', 'phone']


def walks_for(h, extra=()):
    """The follow-cam walks true to a neighbourhood. The side-street walk passes the stoops, so it is left out where most
    houses are brownstones: their stoops fill the sidewalk and the camera would cut through a railing."""
    brown = h['kinds'].count('brownstone') >= len(h['kinds']) / 2
    return [c for c in list(WALKS) + list(extra) if c[0] in h['scenes'] and not (brown and c == ('bodega', 'walk'))]


def recent_shown(today=None):
    """What the page posted lately, from the record nightly passes back (studio/used.py, CQ_USED): each of our videos
    writes `nycfeel|date|format|hood|event|lead` as its footage. Returns [(days ago, format, hood, event, lead)]."""
    sys.path.insert(0, HERE); import used as _used
    U = _used.load(); out = []
    today = today or datetime.date.today()
    for k in (U.get('keys') or {}):
        p = str(k).split('|')
        if len(p) == 6 and p[0] == 'nycfeel':
            try: d = (today - datetime.date.fromisoformat(p[1])).days
            except ValueError: continue
            out.append((d, p[2], p[3], p[4], p[5]))
    return out


def caption_text(fam, h, line, clock, event, r, extra=None):
    """The video's line in one of the families (all lowercase, nothing asked of the viewer)."""
    hood_s = h['says'] if h else 'new york'; boro = PL.BORO_NAME.get(h['boro'], 'new york') if h else 'new york'
    ln = line or 'train'; ck = '%d:%02d%s' % ((clock // 60) % 12 or 12, clock % 60, 'am' if (clock // 60) % 24 < 12 else 'pm')
    if fam == 'place': return '%s, %s' % (hood_s, boro) if hood_s != boro else hood_s
    if fam == 'time': return '%s, %s' % (hood_s, ck)
    if fam == 'year': return r.choice(['%s in 2002' % hood_s, '%s, 2003' % hood_s, '%s in 2002' % boro])
    if fam == 'train': return r.choice(['the walk home from the %s' % ln, 'last %s home' % ln, 'off the %s at %s' % (ln, ck)]) if line else '%s, %s' % (hood_s, ck)
    if fam == 'feel':
        when = {'firstsnow': 'in the first snow', 'heatwave': 'in july', 'blackout': 'in a blackout', 'rushhour': 'at rush hour', 'empty': 'at 4am',
                'halloween': 'on halloween', 'xmas': 'at christmas', 'nye': "on new year's eve"}.get(event) or r.choice(['like', 'at night', 'at 2am'])
        return 'how %s must feel %s...' % (hood_s, when)
    if fam == 'pov': return r.choice(POV_LINES[(extra or {}).get('item', 'phone')]).format(line=ln, hood=hood_s)
    if fam == 'mission': return 'mission: %s' % (extra or {}).get('title', '').lower()
    return ''


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed
        r = random.Random(seed)
        live = list(FORMATS) if os.environ.get('CQ_NYC_FORMATS') == 'all' else list(LIVE)
        self.fmt = K.pick('format', live, r, weights=[FORMAT_W[f] for f in live])
        self.past = recent_shown()
        self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        spb = 60.0 / self.song['tempo']; bar = 4 * spb; self.bar = bar
        b0 = math.ceil(audio.beat_of_time(self.song, t0) / 4 - 1e-6) * 4; t0 = audio.time_of_beat(self.song, b0)
        self.hood = None; self.event = 'none'; self.hud = HUDS[self.fmt]; self.family = CAPTIONS[self.fmt][0]; self.lead = None
        self.mission = None; self.script = None; self.item = None; self.goal = None; self.line_name = None
        segs = self._montage(r) if self.fmt == 'montage' else getattr(self, '_' + self.fmt)(r)
        if os.environ.get('CQ_NYC_SHOTS') and self.fmt == 'montage':          # a sample with chosen scene:shot:time
            trip = [x.split(':') for x in os.environ['CQ_NYC_SHOTS'].split(',')]
            segs = [dict(scene=t_[0], shot=t_[1], time=t_[2], bars=segs[0]['bars']) for t_ in trip]
        self.shots = []; b = 0
        tb = lambda b: audio.time_of_beat(self.song, b0 + 4 * b) - t0
        for sg in segs:
            nb = sg['bars']; sg.update(t0=tb(b), t1=tb(b + nb)); b += nb; self.shots.append(sg)
        end_t = t0 + tb(b)
        self.t0, self.t1 = t0, end_t
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(song_dir, 'master.ogg')], capture_output=True, text=True).stdout.strip() or 0)
        if dur and end_t > dur - 0.2: print('not rendered: the song ends before the video does'); sys.exit(3)
        a = audio.load(self.slug, t0, end_t); self.a = a
        self.n = a['n'] // HOLD * HOLD
        self.shots[-1]['t1'] = max(self.shots[-1]['t1'], self.n / FPS + 0.1)
        self.beats_t = [(f / FPS) for _b, f in a['beats']]
        self.kick = audio.hits(a['kicks'], self.n, 7.0)
        if self.fmt == 'montage':
            self.caption = self.line
            for s_ in self.shots:                                               # the borough each shot is in and its area card
                s_['boro'] = boro_of_shot(s_['scene'], self.borough, r); s_['area'] = r.choice(areas_for(s_['scene'], s_['boro']))
                if s_['scene'] == 'platform': s_['station'] = r.choice(STATIONS[s_['boro']])
                if s_.get('station') and s_['area'] not in ANYWHERE['platform']: s_['area'] = s_['station']
        else:
            h = PL.H[self.hood]
            for s_ in self.shots:
                s_.setdefault('boro', h['boro']); s_['hood'] = PL.for_blender(self.hood)
                if 'area' not in s_: s_['area'] = h['name']
                elif s_['area'] is None: s_['area'] = ''                          # no card (oneplace after its first stretch, seasons)
                s_.setdefault('event', self.event); ev = EVENTS.get(s_['event']) or EVENTS['none']
                s_.setdefault('season', ev['season'] or ('winter' if s_['time'] == 'snow' else None)); s_.setdefault('crowd', ev['crowd'])
                s_['clock'] = ev.get('clock', CLOCK.get(s_['time'], 23 * 60))
                if s_['scene'] == 'platform' and h['stations'] and not s_.get('station'):     # one station for the whole video
                    if not getattr(self, 'station', None):                         # the platform is underground: not a station of the el
                        self.station = r.choice([x for x in h['stations'] if not h['el'] or x[1] != h['el'][1]] or h['stations'])
                    if self.fmt in ('pov', 'cutscene', 'route'): self.line_name = self.station[1]
                    st, ln = self.station; s_['station'] = st; s_['bullet'] = [ln, list(PL.LINE_COL[ln])]; s_['area'] = st
            if self.event == 'nye':                                             # midnight lands in the middle of the video
                for s_ in self.shots: s_['clock'] = 24 * 60 - int(self.n / FPS / 2)
            self.caption = caption_text(self.family, h, self.line_name, self.shots[0]['clock'], self.event, r, dict(item=self.item, title=(self.mission or {}).get('title', '')))
            if self.fmt == 'oneplace' and self.family == 'time':                 # the clock runs from one stretch to the next: say both ends
                ck = lambda c: '%d%s' % ((c // 60) % 12 or 12, 'am' if (c // 60) % 24 < 12 else 'pm')
                self.caption = '%s, %s to %s' % (h['says'], ck(self.shots[0]['clock']), ck(self.shots[-1]['clock'] + 60))
        self.areas = [s_['area'] for s_ in self.shots]
        self._tmp = None; self._sheet = None
        self.overlay = self._overlay()

    # ---- the formats: each returns its segments [{scene, shot, time, bars, ...}] and sets the video's knobs
    def bars(self, sec):
        return max(1, int(round(sec / self.bar)))

    def _montage(self, r):
        """Today's format (passes 4-6): 4-6 places of one borough cut on bars, under the trend's yellow line."""
        # the lead scene: the page never opens on the same place twice in 3 nights (nightly's subject is now `format`,
        # so the renderer keeps the leads apart itself, from the page's record)
        stale = {p[4] for p in self.past if p[0] <= 3 and p[1] == 'montage'}
        if stale and len(stale) < len(ORDER): K.EXCLUDE.setdefault('lead', set()).update(stale)
        self.lead = K.pick('lead', list(ORDER), r)
        self.borough = K.pick('borough', [b for b in BOROUGHS if b in SCENES[self.lead][0]], r)
        if self.lead not in SCENES or self.borough not in SCENES[self.lead][0]: self.lead = scenes_for(self.borough, 'rain')[0]
        self.time = K.pick('time', list(TIMES), r, weights=[3, 2, 2, 1, 1, 3])
        if self.time not in TIMES: self.time = 'rain'
        if self.lead not in scenes_for(self.borough, self.time): self.lead = scenes_for(self.borough, self.time)[0]
        self.line = K.pick('line', lines_for(self.borough, self.time), r)
        if self.line not in lines_for(self.borough, self.time): self.line = lines_for(self.borough, self.time)[0]
        per = max(1, math.ceil(SHOT_SEC / self.bar - 1e-6))                     # bars a scene
        pool = scenes_for(self.borough, self.time)
        n = r.randint(4, max(4, min(6, len(pool), int(MAX_SEC // (per * self.bar)))))   # 4-6 shots
        first = self.lead; rest = [p_ for p_ in pool if p_ != first]           # the lead first, the rest in the montage's order
        pick = [first] + sorted(r.sample(rest, min(n - 1, len(rest))), key=ORDER.index)
        if os.environ.get('CQ_NYC_SCENES'): pick = os.environ['CQ_NYC_SCENES'].split(','); n = len(pick)
        shots = pick_shots(pick, r); times = [MIXED[min(k, len(MIXED) - 1)] if self.time == 'mixed' else self.time for k in range(len(pick))]
        while len(pick) < n: pick.append(pick[len(pick) % len(pool)]); shots.append(r.choice(SCENES[pick[-1]][1])); times.append(times[-1])
        return [dict(scene=sc, shot=shots[k], time=times[k], bars=per) for k, sc in enumerate(pick)]

    def _place(self, r, ok):
        """The borough, then a neighbourhood in it where the format can be filmed (ok(row)), not one the page showed in
        the last 6 days. Both are knobs; the neighbourhood's full menu is recorded (its odds are not: they are this
        video's borough only)."""
        good = [k for k, h in PL.H.items() if ok(h)]
        boros = [b for b in REAL if any(PL.H[k]['boro'] == b for k in good)]
        boro = K.pick('borough', boros, r, weights=[sum(PL.H[k]['boro'] == b for k in good) for b in boros])
        if boro not in boros: boro = boros[0]
        stale = {p[2] for p in self.past if p[0] <= 6}
        if stale - {None}: K.EXCLUDE.setdefault('hood', set()).update(stale)
        allh = sorted(PL.H)
        key = K.pick('hood', allh, r, weights=[1.0 if (k in good and PL.H[k]['boro'] == boro) else 0.0 for k in allh])
        K.WEIGHTS.pop('hood', None)
        if key not in good:
            key = r.choice([k for k in good if PL.H[k]['boro'] == boro]); K.CHOSEN['hood'] = key
        if PL.H[key]['boro'] != boro: K.CHOSEN['borough'] = PL.H[key]['boro']
        self.hood = key; self.borough = PL.H[key]['boro']; self.line_name = PL.line_of(PL.H[key], r)
        return PL.H[key]

    def _day(self, r, allowed=None):
        """The event (and its light): never the same format, neighbourhood and event inside 14 days."""
        evs = [e for e in EVENTS if allowed is None or e in allowed]
        seen = {p[3] for p in self.past if p[0] <= 14 and p[1] == self.fmt and p[2] == self.hood}
        if seen and len(seen & set(evs)) < len(evs): K.EXCLUDE.setdefault('event', set()).update(seen)
        self.event = K.pick('event', evs, r, weights=[EVENTS[e]['w'] for e in evs])
        return r.choice(EVENTS[self.event]['times'])

    def _family(self, r):
        fams = CAPTIONS[self.fmt]
        if len(fams) > 1: self.family = K.pick('caption', fams, r)
        if self.family == 'train' and not self.line_name: self.family = 'place'; K.CHOSEN['caption'] = 'place'

    def _oneplace(self, r):
        """One corner held for the whole video: the same street at three later moments, dissolving from one light into
        the next (dusk into night into rain, or into snow, or the lights going out), the camera creeping all the way."""
        h = self._place(r, lambda h: any(sc in h['scenes'] for sc, _ in LOCKED))
        tm = self._day(r)
        arcs = {'none': [['dusk', 'clear', 'rain'], ['morning', 'dusk', 'clear'], ['dusk', 'rush', 'rain']], 'firstsnow': [['dusk', 'clear', 'snow']],
                'heatwave': [['dusk', 'dusk', 'clear']], 'blackout': [['dusk', 'clear', 'blackout']], 'rushhour': [['dusk', 'rush', 'rain']],
                'empty': [['clear', 'clear', 'rain']], 'halloween': [['dusk', 'clear', 'clear']], 'xmas': [['dusk', 'clear', 'snow']], 'nye': [['dusk', 'clear', 'clear']]}
        arc = r.choice(arcs[self.event])
        sc, sh = r.choice([c for c in LOCKED if c[0] in h['scenes']])
        self._family(r)
        per = self.bars(min(6.5, MAX_SEC / 3)); camk = 4.0 / (3 * per * self.bar)
        segs = []
        for k, t_ in enumerate(arc):
            ev = self.event if not (self.event == 'blackout' and k < 2) else 'none'
            segs.append(dict(scene=sc, shot=sh, time=t_, bars=per, layout='one', toff=11.0 + 37.0 * k, camk=camk, pre=0.7 if k else 0.0, event=ev,
                             season=EVENTS[self.event]['season'], area=h['name'] if k == 0 else None))
        return segs

    def _seasons(self, r):
        """The same corner in four months, cut on bars: April rain, a July heatwave, Halloween, the first snow in
        December. The people are dressed for each (tees, coats)."""
        h = self._place(r, lambda h: any(sc in h['scenes'] for sc, _ in LOCKED))
        self.event = 'allyear'
        sc, sh = r.choice([c for c in LOCKED if c[0] in h['scenes']])
        per = self.bars(min(4.6, MAX_SEC / 4)); camk = 4.0 / (4 * per * self.bar)
        return [dict(scene=sc, shot=sh, time=t_, bars=per, layout='yr', toff=7.0 + 23.0 * k, camk=camk, event=ev, season=sea, month=(m, sub), area=None)
                for k, (m, ev, t_, sea, sub) in enumerate(MONTHS)]

    def _route(self, r):
        """One continuous take, no cuts: walking the block to the bodega, under the el to the station, over the
        bridge, or the cab up the avenue; a waypoint counting down to where they're going."""
        walks = WALKS + [('avenue', 'chase')]
        h = self._place(r, lambda h: bool(walks_for(h, [('avenue', 'chase')])))
        tm = self._day(r)
        sc, sh = r.choice(walks_for(h, [('avenue', 'chase')]))
        self._family(r)
        self.goal = (GOAL.get(sc, 'HOME'), r.randint(9, 24) * 10)
        return [dict(scene=sc, shot=sh, time=tm, bars=self.bars(min(MAX_SEC - 2, 19.0)))]

    def _mission(self, r):
        """A small job in three gameplay shots: the title card, the objective, the end card."""
        ok_m = [m for m in MISSIONS if any(self._mission_ok(m, h) for h in PL.H.values())]
        key = K.pick('mission', [m['key'] for m in ok_m], r)
        m = next((m_ for m_ in ok_m if m_['key'] == key), ok_m[0]); self.mission = dict(m)
        h = self._place(r, lambda h: self._mission_ok(m, h))
        if '{line}' in m['goal'] and m['key'] in ('lasttrain',) and h['el']: self.line_name = h['el'][1]
        late = m['key'] in ('lasttrain', 'diner', 'cheese')                     # the late-night ones are not at rush hour or in the morning
        tm = self._day(r, [e for e in EVENTS if (e != 'heatwave' or m['key'] in ('wheel', 'next', 'roof')) and not (late and e == 'rushhour')])
        if late and tm in ('morning', 'dusk'): tm = 'clear'
        self.mission['goal'] = m['goal'].format(line=self.line_name or 'train')
        per = self.bars(min(6.0, MAX_SEC / 3))
        return [dict(scene=sc, shot=sh, time=tm, bars=per) for sc, sh in m['shots']]

    @staticmethod
    def _mission_ok(m, h):
        if not all(sc in h['scenes'] for sc, _ in m['shots']): return False
        if m['key'] == 'lasttrain' and not h['el']: return False
        if '{line}' in m['goal'] and not (h['stations'] or h['el']): return False
        return True

    def _cutscene(self, r):
        """Two people, two or three angles of the same moment (the same layout), letterboxed, subtitles."""
        ok_s = [s for s in CUTSCENES if s not in CUTSCENE_OFF and any(s in h['scenes'] for h in PL.H.values())]
        sc = K.pick('talk', ok_s, r)
        h = self._place(r, lambda h: sc in h['scenes'] and (sc != 'platform' or h['stations']))
        tm = self._day(r, ['none', 'firstsnow', 'blackout', 'empty', 'halloween', 'xmas', 'rushhour'])
        cs = CUTSCENES[sc]; script = r.choice(cs['scripts'])
        ln = self.line_name or 'bus'
        self.script = [(who, txt.format(line=ln)) for who, txt in script]; self.who = cs['who']
        total = min(MAX_SEC - 2, 17.0 if len(self.script) <= 3 else 19.0); shots = cs['shots']
        per = self.bars(total / len(shots))
        segs = [dict(scene=sc, shot=sh, time=tm, bars=per, layout='cs', toff='cont') for sh in shots]
        if len(segs) == 1: segs[0]['camk'] = 4.0 / (per * self.bar)            # one angle: its slow move spread over the whole scene
        return segs

    def _pov(self, r):
        """First person: something in the hand, walking the block, then the platform or the train window."""
        povw = [c for c in WALKS if c[0] not in ('platform',)]
        h = self._place(r, lambda h: bool([c for c in walks_for(h) if c in povw]))
        tm = self._day(r, ['none', 'firstsnow', 'rushhour', 'empty', 'halloween', 'xmas', 'heatwave'])
        self.item = K.pick('item', HOLD_ITEMS, r)
        if self.item == 'coffee' and tm in ('clear', 'rain'): tm = 'morning' if self.event == 'none' else tm
        self._family(r)
        sc, sh = r.choice([c for c in walks_for(h) if c in povw])
        segs = [dict(scene=sc, shot=sh, time=tm, bars=self.bars(10.0), pov=True, item=self.item)]
        if 'train' in h['scenes'] and h['el']:                                  # then up on the el, at the window (its line in the caption)
            segs.append(dict(scene='train', shot='window', time=tm, bars=self.bars(7.0))); self.line_name = h['el'][1]
        elif 'platform' in h['scenes'] and h['stations']:                       # or down on the platform
            segs.append(dict(scene='platform', shot='arrive', time=tm, bars=self.bars(7.0), pov=True, item=self.item))
        if len(segs) == 1: segs[0]['bars'] = self.bars(17.0)
        return segs

    def _map(self, r):
        """It opens on the neighbourhood's map, zooms in and dives from 70 m down to the street, and walks it; then
        one more place of the neighbourhood."""
        walks = WALKS + [('avenue', 'chase')]
        h = self._place(r, lambda h: bool(walks_for(h, [('avenue', 'chase')])))
        tm = self._day(r)
        self._family(r)
        sc, sh = r.choice(walks_for(h, [('avenue', 'chase')]))
        rest = [s for s in h['scenes'] if s != sc and s in SCENES and s not in ('train',)]
        sc2 = r.choice(rest) if rest else sc
        sh2 = r.choice([s_ for s_ in SCENES[sc2][1] if (sc2, s_) not in WALKS] or list(SCENES[sc2][1]))
        return [dict(scene=sc, shot=sh, time=tm, bars=self.bars(11.0), dive=2.6), dict(scene=sc2, shot=sh2, time=tm, bars=self.bars(6.0))]

    # ---- the line, in a pixel font
    def _overlay(self):
        """The video's line, drawn the way its family is: the trend's yellow pixel font (feel, and smaller for time and
        year), a place stamp top left, a line bullet and its words, a first-person caption, or nothing (the mission's
        cards and the cutscene's subtitles carry the words)."""
        fam = getattr(self, 'family', 'feel')
        if fam in ('feel', 'year', 'time'):
            return self._pixel_line(self.caption if self.fmt != 'montage' else self.line, fam)
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); self.px = 3
        if fam == 'place':
            h = PL.H[self.hood]; f1 = ImageFont.truetype(HUD_FONT, 96); f2 = ImageFont.truetype(HUD_FONT, 46)
            top = h['name']; sub = PL.BORO_NAME[h['boro']].upper()
            if self.fmt == 'seasons': sub = 'ONE CORNER  ·  ALL YEAR'
            d.text((64, 96), top, font=f1, fill=(250, 246, 236), stroke_width=6, stroke_fill=(8, 8, 8))
            d.rectangle((66, 214, 66 + int(f1.getlength(top)), 222), fill=(250, 200, 60))
            d.text((66, 236), sub, font=f2, fill=(220, 216, 204), stroke_width=4, stroke_fill=(8, 8, 8))
            self.text_box = (60, 96, 70 + int(max(f1.getlength(top), f2.getlength(sub))), 290)
        elif fam == 'train':
            ln = self.line_name; f = ImageFont.truetype(HUD_FONT, 78); txt = self.caption
            tw = f.getlength(txt); R = 46; x0 = int((W - (tw + 2 * R + 26)) / 2); y = int(0.24 * H)
            col = PL.LINE_COL.get(ln, (128, 128, 128))
            d.ellipse((x0, y - R, x0 + 2 * R, y + R), fill=col, outline=(8, 8, 8), width=5)
            fb = ImageFont.truetype(HUD_FONT, 64 if len(ln) == 1 else 34)
            d.text((x0 + R, y + 2), ln, font=fb, fill=(20, 20, 20) if ln in 'NQRW' else (255, 255, 255), anchor='mm')
            d.text((x0 + 2 * R + 26, y), txt, font=f, fill=(250, 246, 236), anchor='lm', stroke_width=6, stroke_fill=(8, 8, 8))
            self.text_box = (x0, y - R, x0 + int(tw) + 2 * R + 26, y + R)
        elif fam == 'pov':
            f = ImageFont.truetype(HUD_FONT, 72); rows = wrap(self.caption, f, W - 140); y = int(0.2 * H) - 44 * len(rows)
            for k, row in enumerate(rows):
                d.text((W // 2, y + 88 * k), row, font=f, fill=(255, 255, 255), anchor='mt', stroke_width=7, stroke_fill=(0, 0, 0))
            self.text_box = (70, y, W - 70, y + 88 * len(rows))
        else:
            self.text_box = None
        return L

    def _pixel_line(self, text, fam='feel'):
        """The line, big, as a pixel font: DejaVu Sans Mono Bold rasterised at 12 px with no smoothing, thickened by
        one pixel, blown up with hard edges; broken into two lines where one would not fit big; yellow with a dark
        drop shadow and outline (white for `year`, smaller for `time`). RGBA, full size."""
        f = ImageFont.truetype(FONT, 12)
        self_line = text
        words = self_line.split(); rows = [self_line]
        if len(self_line) > 20:                                    # two balanced rows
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
        scale = max(3, min(8 if fam != 'time' else 6, int(960 // wmax))); self.px = scale
        fill, shade = {'year': ((244, 244, 240, 255), (70, 20, 80, 255))}.get(fam, ((255, 236, 70, 255), (30, 18, 4, 255)))
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        lh = 15 * scale; y0 = int(0.25 * H) - (lh * len(rows)) // 2; boxes = []
        for k, sm in enumerate(smalls):
            big = sm.resize((sm.width * scale, sm.height * scale), Image.NEAREST)
            x0 = (W - big.width) // 2; y = y0 + k * lh
            edge = big.filter(ImageFilter.MaxFilter(2 * (scale // 2) + 1))
            L.paste(Image.new('RGBA', big.size, shade), (x0 + scale, y + scale), edge)    # shadow
            L.paste(Image.new('RGBA', big.size, shade), (x0, y), edge)                    # outline
            L.paste(Image.new('RGBA', big.size, fill), (x0, y), big)
            boxes.append((x0, y, x0 + big.width + scale, y + big.height + scale))
        self.text_box = (min(b[0] for b in boxes), boxes[0][1], max(b[2] for b in boxes), boxes[-1][3])
        return L

    # ---- Blender
    def plan(self, frames):
        segs = []
        for s in self.shots:
            d = dict(scene=s['scene'], shot=s['shot'], time=s['time'], t0=s['t0'], t1=s['t1'], boro=s['boro'], area=s['area'], station=s.get('station'))
            for k in ('hood', 'event', 'season', 'crowd', 'layout', 'pov', 'item', 'dive', 'pre', 'bullet'):
                if s.get(k) is not None: d[k] = s[k]
            if s.get('camk'): d['camk'] = s['camk']; d['cam0'] = s['t0'] * s['camk']          # one slow camera move across the whole video
            if s.get('toff') is not None: d['toff'] = s['t0'] if s['toff'] == 'cont' else s['toff']
            segs.append(d)
        return dict(w=LW, h=LH, seed=self.seed, samples=int(os.environ.get('CQ_NYC_SAMPLES', '2')), time=self.shots[0]['time'], segments=segs,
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
        a, info = self._ps2(os.path.join(self._tmp, 'f%05d.png' % k), k)
        xp = os.path.join(self._tmp, 'x%05d.png' % k)
        if os.path.exists(xp):                                                  # a dissolve into the next stretch (time-lapse)
            b, info_b = self._ps2(xp, k); t = k / FPS
            nxt = next((s_ for s_ in self.shots if s_.get('pre') and s_['t0'] - s_['pre'] - 1e-6 <= t < s_['t0']), None)
            w = ((t - (nxt['t0'] - nxt['pre'])) / nxt['pre']) if nxt else 0.5; w = w * w * (3 - 2 * w)
            a = a * (1 - w) + b * w
            if w > 0.5: info = info_b
        prev = getattr(self, '_trail', None)                                    # light trails: a third of the last picture stays
        cut = self.shot_at(k / FPS) != self.shot_at(max(0, k - HOLD) / FPS)
        if prev is not None and not self._sheet and not cut: a = 0.66 * a + 0.34 * np.maximum(prev, a * 0.9)
        self._trail = a
        im = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
        big = im.resize((W, H), Image.NEAREST).filter(ImageFilter.GaussianBlur(0.7))
        big = self._weather(big, k, info)
        self._last = (k, big, info); return big

    def _fireworks(self, a, t):
        """New Year's: a burst on every other beat over the roofs, sparks falling and fading, only where the sky is."""
        h, w = a.shape[:2]; sky = a.mean(-1) < 0.16
        for bt in self.beats_t[::2]:
            u = t - bt
            if not (0.0 <= u < 1.7): continue
            rs = random.Random(int(bt * 1000) + self.seed)
            cx, cy = rs.uniform(0.15, 0.85) * w, rs.uniform(0.06, 0.3) * h
            col = np.array(rs.choice([(1.0, 0.3, 0.25), (0.4, 0.9, 1.0), (1.0, 0.85, 0.3), (0.75, 0.45, 1.0), (0.45, 1.0, 0.55)]), np.float32)
            R = rs.uniform(26, 48) * (1 - (1 - min(u / 0.45, 1.0)) ** 2); fade = max(0.0, 1 - u / 1.7) ** 1.4
            spr, Rs = self._sprite(2.2, 'bulb')
            for j in range(34):
                ang = 2 * math.pi * j / 34 + rs.uniform(-0.06, 0.06); rr = R * rs.uniform(0.85, 1.05)
                for tr in (0.0, 0.12, 0.24):                                     # the spark and its trail
                    x = cx + rr * (1 - tr) * math.cos(ang); y = cy + rr * (1 - tr) * math.sin(ang) + 14 * u * u
                    xi, yi = int(x), int(y)
                    if 0 <= xi < w and 0 <= yi < h and sky[yi, xi]:
                        self._add(a, spr, x, y, Rs, Rs, col * fade * (1.0 - 2.5 * tr) * 0.9)
        return a

    def _ps2(self, p, k):
        """One rendered picture through the PS2 pass (coronas, wet streaks, the colour filter), and its info."""
        a = np.asarray(Image.open(p).convert('RGB'), np.float32) / 255.0
        info = json.load(open(p[:-4] + '.json'))
        if not self._sheet: os.remove(p); os.remove(p[:-4] + '.json')
        g = GRADES[info.get('time') if info.get('time') in GRADES else 'rain']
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
        if info.get('event') == 'nye' and not info.get('inside'): a = self._fireworks(a, k / FPS)
        return np.clip(a, 0, 1), info

    def _weather(self, img, k, info):
        """Rain as slanted streaks, snow as drifting flakes, over the picture (outdoors only)."""
        tm = info.get('time'); 
        if info.get('inside') or tm not in ('rain', 'snow', 'rush'): return img
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); rs = random.Random(1000 + k)
        if tm in ('rain', 'rush'):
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
    def clock_at(self, t):
        """The HUD clock in minutes: the stretch's own clock running a minute a second; in a time-lapse dissolve it
        spins forward to the next stretch's."""
        k = self.shot_at(t); s_ = self.shots[k]
        if self.fmt not in ('montage', 'oneplace', 'seasons'):                  # one story: one clock running through it
            return int(self.shots[0].get('clock', 23 * 60) + t) % (24 * 60)
        base = s_.get('clock', CLOCK.get(s_['time'], 23 * 60)) + (t - s_['t0'])
        nxt = self.shots[k + 1] if k + 1 < len(self.shots) else None
        if nxt and nxt.get('pre') and t >= nxt['t0'] - nxt['pre']:
            u = (t - (nxt['t0'] - nxt['pre'])) / nxt['pre']; gap = (nxt.get('clock', base) - base) % (24 * 60)
            base += gap * u * u * (3 - 2 * u)
        return int(base) % (24 * 60)

    def _hud(self, img, i):
        info = self._last[2]; d = ImageDraw.Draw(img)
        t = i / FPS; mode = self.hud
        if mode in ('none', 'letterbox'): return img
        if mode == 'minimal': return self._hud_min(img, t)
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
        mins = self.clock_at(t)
        fc = ImageFont.truetype(HUD_FONT, 92); fm = ImageFont.truetype(HUD_FONT, 76)
        clock = '%02d:%02d' % (mins // 60, mins % 60); money = '$%08d' % (420 + 25 * int(t * 0.8))
        for txt, f_, y, col in ((clock, fc, 70, (236, 230, 214)), (money, fm, 168, (126, 200, 120))):
            d.text((W - 60, y), txt, font=f_, fill=col, anchor='ra', stroke_width=6, stroke_fill=(8, 8, 8))
        d.rectangle((W - 330, 262, W - 60, 282), fill=(8, 8, 8)); d.rectangle((W - 326, 266, W - 64 - int(40 * (1 + math.sin(t * 0.2))), 278), fill=(200, 40, 40))
        # the area's name as you enter it: fades in and out at the start of each scene
        self._area(img, t)
        return img

    def _area(self, img, t):
        """The area's name as you enter it: fades in and out at the start of each scene (none where it is empty)."""
        k = self.shot_at(t); u = t - self.shots[k]['t0']
        al = min(1.0, u / 0.3) * min(1.0, max(0.0, (2.2 - u) / 0.5))
        if self.fmt in ('mission', 'map') and k == 0: return                    # the title card (the map) names the place
        if self.fmt != 'montage' and k > 0 and self.areas[k] == self.areas[k - 1]: return   # the same place: named once
        if al > 0.02 and self.areas[k]:
            name = self.areas[k]
            sz = 104
            while sz > 50 and ImageFont.truetype(AREA_FONT, sz).getlength(name) > W - 160: sz -= 4
            fa = ImageFont.truetype(AREA_FONT, sz)
            lay = Image.new('RGBA', (W, 200), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            dl.text((W - 70, 100), name, font=fa, fill=(232, 226, 210, 255), anchor='rm', stroke_width=7, stroke_fill=(10, 10, 10, 255))
            r_, g_, b_, a_ = lay.split(); a_ = a_.point(lambda v: int(v * al))
            img.paste(lay, (0, 1080), Image.merge('RGBA', (r_, g_, b_, a_)).split()[3])

    def _hud_min(self, img, t):
        """The quiet HUD: the clock top right and the area's name; in `seasons` the month instead."""
        d = ImageDraw.Draw(img); mins = self.clock_at(t)
        d.text((W - 60, 70), '%02d:%02d' % (mins // 60, mins % 60), font=ImageFont.truetype(HUD_FONT, 92), fill=(236, 230, 214), anchor='ra', stroke_width=6, stroke_fill=(8, 8, 8))
        k = self.shot_at(t); s_ = self.shots[k]
        if s_.get('month'):
            u = t - s_['t0']; al = min(1.0, u / 0.25)
            m, sub = s_['month']; lay = Image.new('RGBA', (W, 330), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            fm = ImageFont.truetype(AREA_FONT, 150); fs = ImageFont.truetype(HUD_FONT, 58)
            dl.text((70, 40), m.capitalize(), font=fm, fill=(246, 240, 226, 255), stroke_width=8, stroke_fill=(10, 10, 10, 255))
            dl.text((76, 236), sub, font=fs, fill=(250, 200, 70, 255), stroke_width=5, stroke_fill=(10, 10, 10, 255))
            r_, g_, b_, a_ = lay.split(); a_ = a_.point(lambda v: int(v * al))
            img.paste(lay, (0, 1240), Image.merge('RGBA', (r_, g_, b_, a_)).split()[3])
        else: self._area(img, t)
        if self.goal:                                                           # route: where the walk is going, the distance counting down
            name, dist = self.goal; T = self.n / FPS; left = max(8, int(dist * (1 - t / T) + 8 * t / T))
            f = ImageFont.truetype(HUD_FONT, 50); x, y = 62, 92
            d.polygon([(x, y + 26), (x + 22, y + 4), (x + 44, y + 26), (x + 22, y + 48)], fill=(250, 210, 60), outline=(8, 8, 8))
            d.text((x + 62, y + 26), name, font=f, fill=(246, 242, 230), anchor='lm', stroke_width=5, stroke_fill=(8, 8, 8))
            d.text((x + 62, y + 82), '%d m' % left, font=ImageFont.truetype(HUD_FONT, 42), fill=(200, 230, 200), anchor='lm', stroke_width=4, stroke_fill=(8, 8, 8))
        return img

    # ---- the formats' own cards: the mission's title, objective and end card; the cutscene's bars and subtitles; the map
    def _band(self, img, y0, y1, al):
        a = np.asarray(img, np.float32); a[y0:y1] *= 1 - 0.62 * al; return Image.fromarray(a.clip(0, 255).astype(np.uint8))

    def _text(self, img, xy, txt, font, fill, al, anchor='mm', stroke=6):
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).text(xy, txt, font=font, fill=fill + (255,), anchor=anchor, stroke_width=stroke, stroke_fill=(8, 8, 8, 255))
        r_, g_, b_, a_ = lay.split(); a_ = a_.point(lambda v: int(v * al)); img.paste(lay, (0, 0), a_)

    def _mission_cards(self, img, t):
        m = self.mission; T = self.n / FPS
        a1 = min(1.0, max(0.0, (t - 0.15) / 0.3)) * min(1.0, max(0.0, (2.9 - t) / 0.4))
        if a1 > 0.01:                                                           # the title card
            img = self._band(img, 760, 1140, a1)
            self._text(img, (W // 2, 820), 'NEW JOB  ·  %s' % PL.H[self.hood]['name'], ImageFont.truetype(HUD_FONT, 44), (250, 210, 70), a1, stroke=4)
            ft = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Anton-Regular.ttf'), 132)
            while ft.getlength(m['title']) > W - 120: ft = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Anton-Regular.ttf'), ft.size - 6)
            self._text(img, (W // 2, 960), m['title'], ft, (248, 246, 240), a1, stroke=7)
            d = ImageDraw.Draw(img); wbar = int(ft.getlength(m['title']) * min(1.0, t / 1.2))
            if a1 > 0.5: d.rectangle((W // 2 - wbar // 2, 1060, W // 2 + wbar // 2, 1068), fill=(110, 220, 140))
        a2 = min(1.0, max(0.0, (t - 2.6) / 0.3)) * min(1.0, max(0.0, (5.6 - t) / 0.4))
        f = ImageFont.truetype(HUD_FONT, 58); rows = wrap(m['goal'], f, W - 160)
        if a2 > 0.01:                                                           # the objective
            for k, row in enumerate(rows): self._text(img, (W // 2, 1560 + 70 * k), row, f, (246, 242, 230), a2)
        if 5.4 < t < T - 2.6:                                                   # ... then kept small, top left
            fs = ImageFont.truetype(HUD_FONT, 40); d = ImageDraw.Draw(img); x, y = 60, 300
            d.polygon([(x, y + 20), (x + 16, y + 4), (x + 32, y + 20), (x + 16, y + 36)], fill=(110, 220, 140), outline=(8, 8, 8))
            for k, row in enumerate(wrap(m['goal'], fs, 900)): d.text((x + 46, y + 20 + 46 * k), row, font=fs, fill=(240, 236, 224), anchor='lm', stroke_width=4, stroke_fill=(8, 8, 8))
        a3 = min(1.0, max(0.0, (t - (T - 2.4)) / 0.3))
        if a3 > 0.01:                                                           # the end card: the game behind it blurred and dimmed, a solid band
            soft = img.filter(ImageFilter.GaussianBlur(9)); soft = Image.fromarray((np.asarray(soft, np.float32) * 0.45).astype(np.uint8))
            img = Image.blend(img, soft, a3)
            band = Image.new('RGB', (W, 330), (6, 8, 10)); img.paste(Image.blend(img.crop((0, 790, W, 1120)), band, 0.78 * a3), (0, 790))
            d = ImageDraw.Draw(img)
            if a3 > 0.5: d.rectangle((W // 2 - 260, 1000, W // 2 + 260, 1006), fill=(110, 220, 140))
            ft = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Anton-Regular.ttf'), 120)
            self._text(img, (W // 2, 920), m['done'], ft, (246, 244, 238), a3, stroke=7)
            self._text(img, (W // 2, 1050), m['pay'], ImageFont.truetype(HUD_FONT, 72), (110, 220, 140) if m['pay'].startswith('+') else (240, 120, 110), a3)
        return img

    def _cutscene_bars(self, img, t):
        d = ImageDraw.Draw(img); bar = 300
        d.rectangle((0, 0, W, bar), fill=(0, 0, 0)); d.rectangle((0, H - bar, W, H), fill=(0, 0, 0))
        T = self.n / FPS; mins = self.clock_at(0.0)
        if t < 3.2:                                                             # where and when, in the top bar
            al = min(1.0, t / 0.4) * min(1.0, (3.2 - t) / 0.5)
            ck = '%d:%02d %s' % ((mins // 60) % 12 or 12, mins % 60, 'AM' if mins < 720 else 'PM')
            self._text(img, (W // 2, 180), '%s  ·  %s' % (PL.H[self.hood]['name'], ck), ImageFont.truetype(HUD_FONT, 50), (220, 214, 200), al, stroke=0)
        n = len(self.script); slot = (T - 0.6) / n; k = int((t - 0.4) // slot)
        if 0 <= k < n and (t - 0.4) - k * slot < slot - 0.25:
            who, txt = self.script[k]; f = ImageFont.truetype(HUD_FONT, 56); fw = ImageFont.truetype(HUD_FONT, 44)
            col = (250, 210, 70) if who == self.who[0] else (120, 200, 255)
            d.text((W // 2, H - bar + 60), who, font=fw, fill=col, anchor='mm')
            for j, row in enumerate(wrap(txt, f, W - 140)):
                d.text((W // 2, H - bar + 128 + 66 * j), row, font=f, fill=(248, 246, 240), anchor='mm')
        return img

    def _map_intro(self, img, t, info):
        """The neighbourhood's map, full screen, zooming in on where we are, dissolving into the dive."""
        D = 2.6
        if t >= D: return img
        al = 1.0 if t < 0.9 else max(0.0, 1 - (t - 0.9) / (D - 0.9)); al = al * al * (3 - 2 * al)
        zoom = 2.4 * (9.0 / 2.4) ** min(1.0, t / D)
        lay = Image.new('RGB', (W, H), (26, 34, 30)); d = ImageDraw.Draw(lay)
        px, py = info.get('pos', (0, 0)); cx, cy = W / 2, H * 0.58
        to = lambda x, y: (cx + (x - px) * zoom, cy - (y - py) * zoom)
        h = PL.H[self.hood]
        for g in range(-14, 15):                                                # the neighbourhood's grid around the street we're on
            x = cx + (g * 90 + 45 - px % 90) * zoom; d.line([(x, 0), (x, H)], fill=(70, 78, 72), width=max(2, int(7 * zoom)))
            y = cy - (g * 80 + 40 - py % 80) * zoom; d.line([(0, y), (W, y)], fill=(70, 78, 72), width=max(2, int(5 * zoom)))
        if zoom < 5.0 and (h['cross'] or h['sides']):                           # street names while the map is wide
            fn = ImageFont.truetype(HUD_FONT, 30); names = h['cross'] or h['sides']
            for g in range(-6, 7):
                y = cy - (g * 80 + 40 - py % 80) * zoom
                if 330 < y < H - 120: d.text((40, y - 34), names[g % len(names)], font=fn, fill=(150, 158, 148))
        for x0, y0, x1, y1, wd in info.get('map', []):
            d.line([to(x0, y0), to(x1, y1)], fill=(104, 112, 104), width=max(4, int(wd * zoom * 0.8)))
        for x0, y0, x1, y1, wd in info.get('map', []):
            d.line([to(x0, y0), to(x1, y1)], fill=(150, 156, 146), width=max(2, int(wd * zoom * 0.18)))
        tx, ty = to(px, py + 90)
        d.line([to(px, py), (tx, ty)], fill=(250, 210, 60), width=10)
        d.rectangle((tx - 18, ty - 18, tx + 18, ty + 18), fill=(250, 210, 60), outline=(8, 8, 8), width=4)
        tri = [(cx, cy - 30), (cx - 20, cy + 20), (cx, cy + 8), (cx + 20, cy + 20)]
        d.polygon(tri, fill=(250, 250, 250), outline=(0, 0, 0))
        if h['avenues']: d.text((cx + 22 + 6 * zoom, cy + 60), h['avenues'][0] if self.shots[0]['scene'] in ('avenue', 'el') else (h['sides'] or h['avenues'])[0], font=ImageFont.truetype(HUD_FONT, 34), fill=(230, 226, 210), stroke_width=3, stroke_fill=(8, 8, 8))
        d.text((70, 150), h['name'], font=ImageFont.truetype(AREA_FONT, 110), fill=(240, 236, 222), stroke_width=6, stroke_fill=(8, 8, 8))
        d.text((74, 290), PL.BORO_NAME[h['boro']].upper(), font=ImageFont.truetype(HUD_FONT, 56), fill=(250, 210, 60))
        return Image.blend(img, lay, al)

    def frame(self, i):
        img = self.picture(i).copy(); t = i / FPS
        k = self.shot_at(t); s = self.shots[k]; u = t - s['t0']
        if k > 0 and u < 0.1 and self.fmt in ('montage', 'mission', 'map', 'pov'):    # a hard cut with one dark frame, like a game's camera switch
            img = Image.fromarray((np.asarray(img, np.float32) * (0.4 + 6 * u)).clip(0, 255).astype(np.uint8))
        img = self._hud(img.convert('RGB'), i)
        if self.fmt == 'map': img = self._map_intro(img, t, self._last[2])
        if self.fmt == 'mission': img = self._mission_cards(img, t)
        if self.fmt == 'cutscene': img = self._cutscene_bars(img, t)
        if self.fmt == 'map' and t < 2.6: return np.asarray(img)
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
            print('sheet', out, K.record()['knobs'], self.n, 'frames; cuts', [(s['scene'], s['shot'], s['time'], round(s['t0'], 2)) for s in self.shots], repr(self.caption)); return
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
        rec = K.record(); rec['plan'] = dict(caption=self.caption, format=self.fmt, hood=self.hood, event=self.event, scenes=[dict(scene=s['scene'], t=round(s['t0'], 3)) for s in self.shots])
        # what this video showed, for the page's record (studio/used.py): the next videos keep off the neighbourhood for
        # 6 days and off this format + neighbourhood + event for 14 (recent_shown)
        rec['footage'] = ['nycfeel|%s|%s|%s|%s|%s' % (datetime.date.today().isoformat(), self.fmt, self.hood or '-', self.event, self.lead or '-')]
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


if __name__ == '__main__':
    if '--coverage' in sys.argv: print('\n'.join(PL.coverage_md(json.load(open(os.path.join(REPO, 'campaigns', 'nyc_daily', 'recipes.json'))), LIVE))); sys.exit(0)
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 50.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
