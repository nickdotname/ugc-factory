#!/usr/bin/env python3
"""Render tonight's new videos for every target in studio/nightly.yaml and add them to the libraries.

    python studio/nightly.py [--only CAMPAIGN] [--count N] [--no-ingest]
    python studio/nightly.py --proof skit,receipt        (one of each, paused or not, through this whole script; nothing is uploaded or recorded)

For each target it lists every (song, stretch of lyrics) the campaign can use, prefers the ones
with the fewest videos so far, gives each a seed nothing has used, renders it with that style's
renderer, and hands the files to `ugc ingest`, which checks them and uploads them to the song's
clip library. What each video is made of is appended to the campaign's recipes.json under
"nightly", which is also how the next night knows what already exists.

Choosing what each video looks like is where it improves itself. Every choice a renderer makes is a "knob"
(studio/knobs.py) with a menu of options; learn.py scores every option from the posts' numbers. For each
new video, each knob is set by Thompson sampling: every option draws a plausible score from what its posts
have shown so far (a wide guess when it has few, a narrow one when it has many) and the highest draw wins.
So what has worked is used most, what has hardly been tried still gets tried, and what keeps losing
(learn.py "retires" it) stops being chosen. One video in ten (EXPLORE) is left entirely to the renderer's
own dice, which keeps the comparison honest and lets new looks in.
"""
import argparse, datetime, json, os, random, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import yaml

if 'nightly' in sys.modules: raise ImportError('studio/nightly.py runs the whole night when imported; read it as text, or use tests/test_nightly.py')      # two helpers did it by mistake, 2026-12-23

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument('--only', default=''); ap.add_argument('--count', type=int, default=0); ap.add_argument('--no-ingest', action='store_true')
ap.add_argument('--set', default='', help='knobs every video of this run must use, e.g. "scene=bridge" or "topic=zeta,target=sun"')
ap.add_argument('--proof', default='', help='styles to prove end to end, paused or not: rendered here with tonight\'s own steps, checked by `ugc ingest --dry-run`; nothing uploaded, no recipe written')
a = ap.parse_args(); cfg = yaml.safe_load(open(os.path.join(HERE, 'nightly.yaml'))); today = datetime.date.today().isoformat()
MINC = cfg.get('min_confidence', 0.45); failed = False
PROOF = {x for x in a.proof.replace(' ', '').split(',') if x}      # 2026-12-22: a format that has only run on a -try branch is not known to run here
LEARNED = (json.load(open(os.path.join(HERE, 'weights.json'))) if os.path.exists(os.path.join(HERE, 'weights.json')) else {}).get('campaigns', {})   # from learn.py

def stretches(song, join, floor=None, sync=None):
    """Each usable section on its own, plus neighbours glued together up to `join` seconds.
    A section is usable when its lyric timing scored at least `floor` (min_confidence unless given) and, when `sync` is
    given ({section id: passed}, studio/sync_check.py), its words measured as sung on time against the vocal stem."""
    floor = MINC if floor is None else floor
    good = [s for s in song.get('sections', []) if s.get('confidence', 1) >= floor and (sync is None or sync.get(s['id'], False))]; out = {s['id']: (s['start'], s['end']) for s in good}
    cur = None
    for s in good:
        if cur and s['start'] - cur[2] < 4 and s['end'] - cur[1] <= join: cur = [cur[0].split('-')[0] + '-' + s['id'], cur[1], s['end']]
        else:
            if cur: out[cur[0]] = (cur[1], cur[2])
            cur = [s['id'], s['start'], s['end']]
    if cur: out[cur[0]] = (cur[1], cur[2])
    return {k: v for k, v in out.items() if v[1] - v[0] >= 11}

def levels(song_dir):
    """How loud each stem is, second by second, as a share of its own loud passages (0..1+). -> {stem: array}"""
    import numpy as np, soundfile as sf
    out = {}
    for stem in ('Vocals', 'Drums', 'Bass', 'Other'):
        p = next((os.path.join(song_dir, 'stems', stem + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'stems', stem + e))), None)
        if not p: continue
        y, sr = sf.read(p, always_2d=True, dtype='float32'); y = y.mean(1); n = len(y) // sr
        env = np.sqrt((y[:n * sr].reshape(n, sr) ** 2).mean(1)) if n else np.zeros(1)
        out[stem.lower()] = env / (np.percentile(env, 95) + 1e-9)
    return out

def playing(lv, win):
    """Share of full level each stem averages over a window. A stem under PLAYS is not really in that stretch."""
    a, b = int(win[0]), max(int(win[0]) + 1, int(win[1])); return {k: round(float(v[a:b].mean()) if len(v[a:b]) else 0.0, 2) for k, v in lv.items()}

PLAYS = 0.25
# Styles that are pictures to the music, with no lyrics on screen, and the script that draws each.
VISUAL = {'psy': 'psy_video.py', 'liminal': 'liminal_video.py', 'math': 'math_video.py', 'glitch': 'glitch_video.py', 'physics': 'physics_video.py',
          'ascii': 'ascii_video.py', 'earth': 'earth_video.py'}
# Lyric styles with a renderer of their own (the rest are drawn by lyric_video.py): they set the proven lyrics, so
# they use only stretches whose lyric timing passed (like band and producer), never the picture styles' free ones.
LYRIC = {'type': 'type_video.py'}
LYRIC['lofi'] = 'lofi_video.py'      # the band's own dance footage, cut out, in a Y2K media player (studio/lofi/index.json says where there is footage)
LYRIC['cursor'] = 'cursor_video.py'  # the band rebuilt out of mouse cursors in a 3D Windows 98 world (any song: the dance clips loop where it has none)
LYRIC['mv'] = 'mv_video.py'          # the band's own posted music video, a stretch of it upright with the words (studio/mv/index.json says where its picture is usable)
LYRIC['cutout'] = 'cutout_video.py'  # the same dance footage, full screen and thrown around on the beat (dev_lemons-style), now and then trippy
NEEDS_PROJECT = {'physics', 'songcity'}
# Styles whose renderer cuts from a footage library and skips what the account has shown (studio/used.py, CQ_USED):
# rendered one at a time, so each sees what the night's earlier videos took.
# nycfeel (2026-12-17) reads the page's record (neighbourhood, event) through CQ_USED: rendered one at a time, the night's two see each other
SHOWS_FOOTAGE = {'nyclight', 'unmosh', 'touch', 'glitch', 'cinema', 'nyc', 'toon', 'zoom', 'artplay', 'rocket', 'retro', 'lofi', 'bandworlds', 'mv', 'spot', 'years', 'nycfeel', 'detail', 'flight'}   # styles whose hits come from the song's Ableton project (project_hits.json)
VISUAL['collage'] = 'collage_video.py'
NO_SURROUND = {'epilogue-dismissal', 'notta-problem', 'passage-waiting', 'recess-rewind'}      # the drums and the bass never play through a stretch long enough (studio/surround_video.py exits 3)
LOOSE_GRID = {'epilogue-dismissal', 'notta-problem', 'passage-waiting', 'recess-rewind', 'silver-and-gold'}      # drums a median 14 ms or more off the beat grid (measured 2026-12-24): nothing that must land on the grid itself (studio/missed_video.py)
NO_FOLLOW = {'epilogue-dismissal', 'notta-problem', 'passage-waiting', 'recess-rewind', 'silver-and-gold'}      # their drums sit a median 14 ms or more off the beat grid (measured 2026-12-24); studio/follow_video.py moves on the grid
NO_CROWD = {'epilogue-dismissal', 'passage-waiting', 'recess-rewind', 'notta-problem', 'subway-maintenance'}      # no 48-beat stretch any of the crowd games fits (studio/crowd_video.py exits 3)
STORY = {'townlaw', 'lowpoly', 'blox'}   # a premise, 3-5 steps and a payoff need 10-20 s: never the 6-9 s loop (2026-12-01: 2 of 4 posted stories were cut before their payoff)
WHOLE = {'townlaw', 'drops', 'paper', 'seek', 'unsent_her', 'unsent_him', 'unsent_date', 'unsent_college', 'edit_her', 'edit_him', 'edit_date', 'edit_college', 'bytes', 'under', 'people', 'corner', 'claw', 'nycdata', 'slice', 'penletter', 'bytes', 'places', 'crowd', 'surround', 'drain', 'sign_her', 'sign_him', 'sign_date', 'sign_college', 'nyclight', 'unmosh', 'sinksort', 'downhill', 'dominoes', 'fits', 'timing', 'marblerace', 'mazerun', 'touch', 'spirit', 'holo', 'kickgame', 'triptake', 'memorytake', 'arcadetake', 'mind', 'fight', 'lyricworld', 'onetake', 'blox', 'memory', 'postcard', 'sandart', 'soapfilm', 'math', 'race', 'race2', 'tests8', 'stare', 'ebru', 'measure', 'hue', 'angle', 'depth', 'turing', 'planet', 'escalate', 'nycfeel', 'breakdown', 'ghost', 'still', 'lift', 'oddone', 'reveal', 'defrag', 'harmo', 'track', 'morph', 'brick', 'duel', 'hose', 'spot', 'years', 'listen', 'familiar', 'cs', 'arcade3d', 'nycroute', 'tripintro', 'feel', 'bassspot', 'tubes', 'detail', 'math3d', 'pentip', 'portrait', 'bandtake', 'receipt', 'skit', 'cane', 'hollow', 'spinodd', 'boss', 'onenight', 'flight'}   # styles choreographed to a fixed number of beats: never cut shorter
EXPLORE = 0.1         # share of videos whose look is left entirely to chance (0.2 until 2026-11-26: with retirement now automatic, less re-testing of known losers)
# Cosmetic knobs held at one value so the posts go to what can be learned at 2-5 posts a night: subject x cut x hook.
# Set 2026-11-26 for two weeks (the review found 1,565 option weights all within 0.87-1.13: a dozen knobs varying at once
# is not learnable at this volume); after FREEZE_UNTIL the learner gets them back. Values are the option that led, or the
# renderer's default, that day. A target's own `freeze: {knob: value}` in nightly.yaml adds to or overrides these.
FREEZE_UNTIL = '2026-12-10'
FROZEN = {'math': {'theme': 'chalk', 'font': 'montserrat', 'grid': 'none', 'shake': '0.6', 'glow': '1.0'},
          'tinycode': {'palette': 'neon', 'glow': '1.0'},
          'psy': {'pal': 'ice', 'sym': '8', 'feedback': 'false', 'mirror': 'true'},
          'physics': {'palette': 'neon', 'trail': 'ribbon'},
          'earth': {'palette': 'paper'},
          'glitch': {'tone': 'natural', 'label': 'none'},
          'vintage': {'tint': 'bw', 'crank': '1'},
          'cinema': {'look': 'phosphor', 'crt': 'on'}}

def frozen_for(style, target, today=None):
    """The knobs nightly holds fixed for one target tonight: FROZEN[style] plus the target's own `freeze:`, none after FREEZE_UNTIL."""
    today = today or datetime.date.today().isoformat()
    if today > FREEZE_UNTIL: return {}
    return {str(k): str(v) for k, v in dict(FROZEN.get(style) or {}, **(target.get('freeze') or {})).items()}
VISUAL['rocket'] = 'rocket_video.py'
# What we want an option to start from before any post has scored it ([_, posts, mean score], as learn.py writes):
# an option with real results uses those instead. The ASCII account is about the code, so most videos show it.
PRIOR = {'ascii': {'layout': {'code': [0, 3, 0.7], 'clean': [0, 3, 0.35]}},
         # 2026-11-28: cloud and shadow draw a new object every post and won 6 of 6; group and wheel repeated one picture
         # and won only their first post. Starting odds until the renderer's own weights are on file (odds_prior).
         'illusion': {'kind': {'cloud': [0, 3, 0.8], 'shadow': [0, 3, 0.7], 'group': [0, 3, 0.4], 'wheel': [0, 3, 0.3],
                               'stripes': [0, 3, 0.3], 'necker': [0, 3, 0.3], 'walker': [0, 3, 0.3], 'ames': [0, 3, 0.3],
                               'motion': [0, 3, 0.6]}}}   # 2026-12-13 trial: a shape hidden in the noise, seen only in motion
sys.path.insert(0, HERE); import hook as _hook
import mv_lib as _mv               # the band's own posted videos, whole (the mv style only plays where one covers the stretch)
import lyricmat_video as _lyricmat    # which songs have a verse Dylan has checked and a stuff it has not been seen in
import paper_video as _paper            # which songs have paper gags written, and for which stretch (no Blender needed to ask)
import look as _look                     # the colour a finished video reads as, for its recipe
import used as _used                    # footage an account has already shown: never twice (studio/used.py)
import math_topics as _mt          # the math style's topics as plain data: the fresh-subject rule sees a topic the night it is added
sys.path.append(REPO); from src import variety as _variety      # how often a style and a subject may come round, shared with booking (src/cli.py)
import sync_check as _sync          # the lyric sync gate: a stretch carries lyrics only where its words measure as on time
import songcard as _songcard          # the small card with the song on it over the last seconds (off until nightly.yaml says so)
VISUAL['retro'] = 'retro_video.py'
VISUAL['fluid'] = 'fluid_video.py'    # wind-tunnel sims for the physics account (lattice Boltzmann; every gust a kick)
VISUAL['vintage'] = 'vintage_video.py'   # vintage.media.archive: films from before 1931 as old prints (footage theme silent)
for _p in ('her', 'him', 'date', 'college'): VISUAL['sign_' + _p] = 'sign_%s_video.py' % _p   # the notes pages (2026-12-21, paused targets until Dylan has seen the samples): the line on a real-looking thing that moves to finish it (studio/sign_video.py)
for _f in ('unsent', 'edit'):
    for _p in ('her', 'him', 'date', 'college'): VISUAL['%s_%s' % (_f, _p)] = '%s_%s_video.py' % (_f, _p)   # the notes pages (2026-12-22, paused targets until Dylan has seen the samples): an answer typed and deleted; a note corrected line by line (studio/typed_video.py)
VISUAL['seek'] = 'seek_video.py'   # zoom.into.art (2026-12-22, paused target until Dylan has seen the sample): find it before the camera has gone past
VISUAL['nyclight'] = 'nyclight_video.py'   # nyc.daily.aesthetic (2026-12-21, paused target until Dylan has seen the samples): tonight's sunset time over today's New York going dark (studio/sunclock.py)
VISUAL['bytes'] = 'bytes_video.py'   # glitch.archive.exe (2026-12-22, paused target until Dylan has seen the samples): a famous picture's JPEG, one byte of it changed a beat, all put back on a bar line
VISUAL['unmosh'] = 'unmosh_video.py'   # glitch.archive.exe (2026-12-21, paused target until Dylan has seen the samples): a datamosh that repairs itself on the drop
VISUAL['nyc'] = 'nyc_video.py'           # nyc.daily.aesthetic: New York footage as a meme or a fact (footage theme nyc)
VISUAL['tinycode'] = 'tinycode_video.py' # tiny.code.loops: a few lines of numpy in an editor, and what they draw
VISUAL['cinema'] = 'cinema_video.py'     # ascii.cinema.tty: a public-domain film clip played back as coloured ASCII in a terminal
VISUAL['stopit'] = 'stopit_video.py'    # physics.bounce.lab: 'can you stop this?' (pause it inside the red line)
VISUAL['marble'] = 'marble_video.py'    # physics.bounce.lab: marbles rain into a hidden animal, a 2048 number doubling to 8,192
VISUAL['smoke'] = 'smoke_video.py'      # physics.bounce.lab: Santa & Navier-Stokes, a 2D buoyant smoke sim of a blocked chimney (seasonal)
VISUAL['alife'] = 'alife_video.py'       # digital.petri.dish: a slime-mould simulation, the music as its weather
VISUAL['satisfy'] = 'satisfy_video.py'   # digital.petri.dish: satisfying dishes (a comb bar healing a scoop, ferrofluid, a sand table), simulated and lit
VISUAL['sandart'] = 'sandart_video.py'   # digital.petri.dish experiment (2026-12-16): coloured sand combed into chevrons, a sand pendulum, a Chladni plate
VISUAL['soapfilm'] = 'soapfilm_video.py' # digital.petri.dish experiment (2026-12-16): a soap film's real interference colours, swirled on the beat, then it pops
VISUAL['illusion'] = 'illusion_video.py' # rotation.illusions: dot shapes whose turning direction is up to your eyes
VISUAL['race'] = 'race_video.py'       # algorithm.races: sorting and pathfinding algorithms racing on the same problem
VISUAL['tests8'] = 'tests8_video.py'   # 8bit.tests: pixel-art tests you take along with the song
VISUAL['notes'] = 'text_video.py'      # moth.ate.my.notes: one thought on a gradient, like a text post
VISUAL['notes_her'] = 'text_her_video.py'   # crying.in.trader.joes: the same card in a girl's voice
VISUAL['notes_him'] = 'text_him_video.py'   # grip.tape.thoughts: the same card in a skater guy's voice
VISUAL['notes_date'] = 'text_date_video.py'       # situationship page: the same card, talking stages and mixed signals
VISUAL['notes_college'] = 'text_college_video.py' # broke-college-kid page: the same card, dorms, deadlines and the dining hall
# 2026-12-21 (Dylan: "make the song the punchline"): a setup on the page's card, the sung line answers it on a cue
# (studio/punchline_video.py; the moments and setups in studio/punchlines.json). One style per notes page.
PUNCH = {'punch_her': 'her', 'punch_him': 'him', 'punch_date': 'date', 'punch_college': 'college'}
for _s, _p in PUNCH.items(): VISUAL[_s] = 'punch_%s_video.py' % _p
PUNCH['skit'] = 'loose'; VISUAL['skit'] = 'skit_video.py'            # the Loose Change (2026-12-21): a cartoon skit of the hat duo, the sung line the punchline (studio/skits.py)
PUNCH['receipt'] = 'loose'; VISUAL['receipt'] = 'receipt_video.py'   # the Loose Change (2026-12-21): the setup is a till receipt, the TOTAL the sung line (studio/receipts.py)
VISUAL['gags'] = 'gags_video.py'   # close__quarters (2026-12-22, Dylan): a verse as staged jokes, one a phrase; the verses are in studio/gags.json
VISUAL['penletter'] = 'penletter_video.py'   # the notes pages (2026-12-22, paused until Dylan has seen the sample): a stretch of a song as one letter in ink, a red pen correcting it; only songs with a letter written (studio/penletter/letters/), once each per page
VISUAL['bandtake'] = 'bandtake_video.py'   # close__quarters (2026-12-21, paused until Dylan has seen the sample): a one-take school day that ends on a stage, the sung words written in the places
VISUAL['lowpoly'] = 'town_video.py'     # what.if.town: a "what if" rule changes a low-poly town step by step on the beat (Blender, studio/lowpoly/town.py; the classic lowpoly_video.py is its fallback)
VISUAL['toon'] = 'toon_video.py'       # rubber-hose page: cartoons from before 1931 cut as a modern edit (footage theme toons)
VISUAL['stare'] = 'stare_video.py'    # stare.lab (planned): afterimages, a spiral's aftereffect, the lilac chaser
VISUAL['measure'] = 'measure_video.py'  # ruler.says.no (planned): classic size/straightness/grey illusions, asked, then measured on the beat
VISUAL['ebru'] = 'ebru_video.py'      # marbled.by.math (planned): paper marbling by exact equations, drops on the beat, then a comb
VISUAL['depth'] = 'depth_video.py'    # hidden.in.dots (planned): magic-eye pictures of our own shapes, solved by shifting a copy one repeat
VISUAL['turing'] = 'turing_video.py'  # two.chemicals (planned): Turing patterns (Gray-Scott) grown live from drops on the kicks, then scratched and regrown
VISUAL['angle'] = 'angle_video.py'    # one.angle.only (planned): impossible objects built in 3D, turned on the beat to show the gap
VISUAL['planet'] = 'planet_video.py'  # what.if.town (live since 2026-12-15, 1 a night): choose a planet, then one tiny world and its creatures up close
VISUAL['sides'] = 'sides_video.py'    # no target yet (rebuilt 2026-12-16; each page's sample goes to Dylan first): pick a side, a game played with the song, one skin a page (studio/sideskins/)
VISUAL['songcity'] = 'songcity_video.py'   # dylancantor23 (2026-12-22, live 12-23): the song's session as a city, a building a track, a window a hit
VISUAL['clones'] = 'clones_video.py'   # close__quarters (2026-12-22, paused until Dylan has seen the sample): the band's dance footage, every part of the song gets its own copy, then a crowd of them
VISUAL['rhymes'] = 'rhymes_video.py'   # close__quarters (2026-12-22, paused likewise): a verse of ours on one page, every rhyme struck in the colour of its sound
VISUAL['bandworlds'] = 'bandworlds_video.py'   # close__quarters (2026-12-23, paused until Dylan has seen the samples): the band dancing in one take, the world remade in another material on every bar, the real footage on the drop
VISUAL['breakdown'] = 'breakdown_video.py'   # close__quarters (2026-12-15, Dylan: "this one looks very good"): the song taken apart, each part heard alone (full-quality stems separated per video, studio/hifi.py)
VISUAL['escalate'] = 'escalate_video.py'  # what.if.town (+ `set: band` for close__quarters), 2026-12-16, no target until Dylan has seen the samples: a number that climbs, a street that reacts more each bar (Blender, studio/planet/escalate.py)
VISUAL['postcard'] = 'postcard_render.py'   # nyc.daily.aesthetic's only style from 2026-12-17: moving postcard moments (studio/planet/moments.py) cut on beats
VISUAL['nycfeel'] = 'nycfeel_video.py'   # nyc.daily.aesthetic's only style since 2026-12-16 (replaced `nyc`): "how brooklyn must feel like...", New York as a 2002 PS2 game, gameplay shots cut on bars (Blender, studio/planet/nycgta.py)
VISUAL['ghost'] = 'ghost_video.py'    # rotation.illusions (2026-12-15): words hidden in moving noise, readable only while it plays; the last one is the song's title
VISUAL['still'] = 'still_video.py'    # rotation.illusions (2026-12-15): a carousel where nothing moves; rims and bodies change light a quarter-period apart (no target until Dylan has seen the sample)
VISUAL['lift'] = 'lift_video.py'      # rotation.illusions (2026-12-15): one ball, one path, two shadows: it rolls away, then floats up (no target until Dylan has seen the sample)
VISUAL['cane'] = 'cane_video.py'      # digital.petri.dish (2026-12-21): a clay cane sliced on the beat, every slice the next frame of the picture inside it (paused until Dylan has seen the sample)
VISUAL['spinodd'] = 'spinodd_video.py' # rotation.illusions (2026-12-21): a pool of over a hundred turning bath toys, one turning the wrong way, never answered (paused until Dylan has seen the sample)
VISUAL['hollow'] = 'hollow_video.py'  # rotation.illusions (2026-12-21): the hollow-face illusion, a mask that seems to turn back (paused until Dylan has seen the sample)
VISUAL['wash'] = 'wash_video.py'   # digital.petri.dish (2026-12-22, paused target until Dylan has seen the sample): a pressure washer takes a filthy tiled floor back to its pattern, row by row
VISUAL['rink'] = 'rink_video.py'   # digital.petri.dish (2026-12-22, paused target until Dylan has seen the sample): an ice resurfacer closes a skated-up rink, one lap in at a time
VISUAL['turbine'] = 'turbine_video.py'   # rotation.illusions (2026-12-22, paused target until Dylan has seen the sample): a wind turbine in silhouette: facing you, or facing away
VISUAL['vacuum'] = 'vacuum_video.py'   # algorithm.races (2026-12-22, paused target until Dylan has seen the sample): four robot vacuums, one messy room, first to 100%
VISUAL['league'] = 'league_video.py'   # algorithm.races (2026-12-24, paused target until Dylan has seen day 1): Vacuum League, the same four vacuums, a table, a final (studio/vacuumleague.py)
VISUAL['stunt'] = 'stunt_video.py'   # ascii.cinema.tty (2026-12-24, paused target until Dylan has seen the sample): real stunts of 1920s films in ASCII, landing on the song's drop
VISUAL['mower'] = 'mower_video.py'   # algorithm.races (2026-12-24, paused target until Dylan has seen the sample): vacuum's race on a long lawn, stripes left behind
VISUAL['poolbot'] = 'poolbot_video.py'; VISUAL['sweeper'] = 'sweeper_video.py'; VISUAL['windows'] = 'windows_video.py'; VISUAL['harvest'] = 'harvest_video.py'   # algorithm.races (2026-12-27, paused until Dylan has seen the samples): vacuum's race in a green pool, on a street under leaves, on a dirty glass front
VISUAL['phonebook'] = 'phonebook_video.py'; VISUAL['boarding'] = 'boarding_video.py'; VISUAL['crossing'] = 'crossing_video.py'; VISUAL['checkout'] = 'checkout_video.py'; VISUAL['socks'] = 'socks_video.py'; VISUAL['bulbs'] = 'bulbs_video.py'   # algorithm.races (2026-12-27, paused until Dylan has seen the samples): races with everyday objects
VISUAL['plow'] = 'plow_video.py'   # algorithm.races (2026-12-24, paused target until Dylan has seen the sample): vacuum's race on a snowed-in lot or a street grid
VISUAL['smash'] = 'smash_video.py'   # physics.bounce.lab (2026-12-22, paused target until Dylan has seen the sample): a ball breaks one glass floor on every hit, down to a gold one
VISUAL['mystery'] = 'mystery_video.py'   # fourier.reveal (2026-12-22, paused target until Dylan has seen the sample): one line drawn by 160 circles; what is it, before it closes
VISUAL['blocks'] = 'blocks_video.py'   # math.explainer (2026-12-22, paused target until Dylan has seen the sample): two blocks and a wall count out pi, 3, 31, 314, ...
VISUAL['doubling'] = 'doubling_video.py'   # math.explainer (2026-12-22, paused target until Dylan has seen the samples): +50,000 or x2, 100 blocks x2 or one x3: the hopeless side wins on a bar line
VISUAL.update(finespin='finespin_video.py', stillswim='stillswim_video.py')   # 2026-12-26, rotation.illusions and eye.trick.lab, paused until Dylan has seen the samples
VISUAL['freeze'] = 'freeze_video.py'   # rotation.illusions (2026-12-23, paused target until Dylan has seen the sample): hundreds of balls that never stop changing colour and seem to stop when they turn; on the drop the camera turns with them
VISUAL['remade'] = 'remade_video.py'   # retro.vibes.arcade (2026-12-27, paused until Dylan has seen the sample): an old kind of game that turns into a real, lit thing while it is played; wayin: a field of blocks behind three walls with one gap each; moth: a maze whose lamps are eaten
VISUAL['corners'] = 'corners_video.py'   # sonic.dancer (2026-12-29, paused until Dylan has seen the sample): a triangle rolls along a marimba, one side a beat; its corners break off until it is round, on the drop
VISUAL['toys'] = 'toys_video.py'       # nostalgia.hub.vhs (2026-12-27, paused until Dylan has seen the sample): a toy everybody had, doing the one thing it did; water (one ring left), bands (rubber bands that spring into shapes), marble (the tenth marble)
VISUAL['crush'] = 'crush_video.py'   # physics.bounce.lab (live 2026-12-27, Dylan: "This is all good"): an octopus squeezes what is in the ring; what she catches becomes two
VISUAL['ring'] = 'ring_video.py'       # physics.bounce.lab (2026-12-27, live: Dylan, after two reels he sent): a machine doubles what is in a ring on the beat until it goes on the drop
VISUAL['restore'] = 'restore_video.py'   # zoom.into.art (2026-12-27, live: Dylan): a painting under brown varnish, a cotton swab, the face last
VISUAL['burst'] = 'burst_video.py'   # physics.bounce.lab (2026-12-23, paused target until Dylan has seen the sample): twice the balls every time into one tank of glass, until it bursts on the drop
VISUAL['shadowplay'] = 'shadowplay_video.py'   # rotation.illusions (2026-12-24, paused target until Dylan has seen the sample): a toy's shadow on a sunlit paper screen, either way round; the screen lifts on the drop (needs bpy)
VISUAL['mirrorshape'] = 'mirrorshape_video.py'   # rotation.illusions (2026-12-24, paused target until Dylan has seen the sample): one block, a circle on the table and a square in the mirror (needs bpy)
VISUAL['afterglow'] = 'afterglow_video.py'   # eye.trick.lab (2026-12-24, paused target until Dylan has seen the sample): stare at a frozen place in the wrong colours; on the drop it moves, black and white, and you see it in colour (needs bpy)
VISUAL['medium'] = 'medium_video.py'   # psychedelic.station (2026-12-23, paused target until Dylan has seen the samples): every video a trip in another physical medium (studio/media/)
WHOLE |= {'doubling'}
VISUAL['turn'] = 'turn_video.py'   # psychedelic.station, math.explainer (2026-12-23, paused targets until Dylan has seen the samples): a true physics fact that turns on the viewer and comes back when the song comes in (studio/turn/scripts.py)
WHOLE |= {'turn'}
VISUAL['tale'] = 'tale_video.py'   # psychedelic.station (2026-12-23, paused target until Dylan has seen the samples): short voiced stories, each in its own medium and cast (studio/tale/scripts.py)
WHOLE |= {'tale'}
WHOLE |= {'wash', 'rink', 'turbine', 'vacuum', 'smash', 'mystery', 'blocks'}      # planned in whole beats to a bar line (studio/onewait.py): never cut
VISUAL['oddone'] = 'oddone_video.py'  # 8bit.tests (2026-12-15): a grid moving on the beat, one cell breaks the rule, the answer is boxed at the end (no target until Dylan has seen the sample)
VISUAL['hue'] = 'hue_video.py'        # colour.lies (planned): one colour that looks like two; an eyedropper reads both hex codes off the frame
VISUAL['reveal'] = 'reveal_video.py'  # circle.atlas (planned): a country's outline drawn by Fourier circles, the name at the end
VISUAL['cover'] = 'cover_video.py'     # ascii.cinema.tty since 2026-12-07: ASCII cover art (a picture in letters, the Python that draws it running underneath)
VISUAL['cover_ascii'] = 'cover_ascii_video.py'   # ascii.terminal.dreams: the fine-grid 3D code scenes only (2026-12-08)
VISUAL['artplay'] = 'artplay_video.py'      # zoom.into.art: a painting as a game (reveal, puzzle, restyle, swap), 2026-12-08
VISUAL['dream'] = 'dream_video.py'          # nostalgia.hub.vhs: a liminal place rendered in Blender, one slow push in (2026-12-08)
VISUAL['cover_band'] = 'cover_band_video.py'   # close__quarters: the same format from the band's own cover and footage, trial reels
VISUAL['strings'] = 'strings_video.py'   # physics.bounce.lab (2026-12-16, no target until Dylan has seen the sample): a ball whose weight doubles on the beat tears down through a column of simulated strings
VISUAL['bauhaus'] = 'bauhaus_video.py'   # tiny.code.loops (2026-12-16, no target until Dylan has seen the sample): Bauhaus/Swiss motion graphics (rotating cylinders the hero) and the few lines that draw them
VISUAL['zoom'] = 'zoom_video.py'       # museum-zoom page: a public-domain painting, then a dive into one detail on the drop (studio/art.py)
# 2026-12-16, Dylan: "fourier, earth data live, retro vibes arcade, nostalgia hub, and psychedelic could all experiment with
# more formats that could potentially be their new format" (docs/brain/reviews/2026-12-16-page-formats.md). No targets
# until Dylan has seen the samples.
VISUAL['defrag'] = 'defrag_video.py'  # nostalgia.hub.vhs: an old PC's defragmenter putting a scrambled drive in order on the beats
VISUAL['harmo'] = 'harmo_video.py'    # psychedelic.station: a harmonograph (two damped pendulums, one pen) drawing until it runs down
VISUAL['track'] = 'track_video.py'    # earth.data.live: one day of the ISS, its ground track weaving round a turning Earth, a lap a beat
VISUAL['morph'] = 'morph_video.py'    # fourier.reveal: the same 60 Fourier circles morph one country into the next, a seamless loop
VISUAL['brick'] = 'brick_video.py'    # retro.vibes.arcade (paused page): a pixel brick breaker, one brick a beat, the song's title behind the wall
# 2026-12-16 (branch more-formats): new formats, paused targets until Dylan has seen the samples.
VISUAL['feel'] = 'feel_video.py'      # sonic.dancer (2026-12-18): which beat do you feel? two neon dancers, every beat vs every other beat
VISUAL['under'] = 'under_video.py'; VISUAL['people'] = 'people_video.py'      # earth.data.live in 3D (2026-12-22): earthquakes at their true depth; where half of a country lives
VISUAL['insides'] = 'insides_video.py'; WHOLE |= {'insides'}      # retro.vibes.arcade (2026-12-22, paused until Dylan has seen the sample): why the aliens speed up, on a machine of our own with its front open
VISUAL['inside'] = 'inside_video.py'     # nostalgia.hub.vhs, 2026-12-23: a paper plane through worlds inside toys, Blender Cycles (studio/inside/), one camera, ends where it starts
VISUAL['jump'] = 'jump_video.py'     # retro.vibes.arcade, 2026-12-23: an original game where every jump is ten times as high as the last (animkit/skills/jump)
VISUAL['corner'] = 'corner_video.py'; VISUAL['claw'] = 'claw_video.py'      # 2026-12-22 (studio/suspense_video.py): will it hit the corner (nostalgia) / will it hold on (retro arcade)
VISUAL['held'] = 'held_video.py'; WHOLE |= {'held'}      # nyc.daily.aesthetic (2026-12-22, paused until Dylan has seen the sample): a whole subway line in 20 seconds, held at one stop with the song
VISUAL['nycdata'] = 'nycdata_video.py'      # nyc.daily.aesthetic (2026-12-22): the city's own records as towers on a night map, or every subway train
VISUAL['slice'] = 'slice_video.py'          # nyc.daily.aesthetic (2026-12-22): one take round a New York block after a stolen slice; plans its own ten beats
VISUAL['places'] = 'places_video.py'      # sonic.dancer (2026-12-22): the same song from a phone, a car outside, next door, a club bathroom, earbuds, under water, the studio
VISUAL['crowd'] = 'crowd_video.py'        # sonic.dancer (2026-12-22): four games for your body on one crowd (pick a side, freeze, catch the wave, get low), each with a running joke
VISUAL['accel'] = 'accel_video.py'        # sonic.dancer (2026-12-24, paused until Dylan has seen the sample): the song's own drums as a beat that never stops speeding up (Risset), a handcar, a tortoise
VISUAL['unhear'] = 'unhear_video.py'      # sonic.dancer (2026-12-24, paused until Dylan has seen the sample): a confirmed line as tones and hiss, then sung, then the same sound again
NO_ACCEL = {'epilogue-dismissal', 'notta-problem', 'passage-waiting', 'recess-rewind', 'subway-maintenance'}      # no steady bar of drums with bass after it (studio/accel_video.py exits 3)
HAS_LINE = {'fixation', 'subway-maintenance', 'wont-be-the-same-again'}      # songs with confirmed words (studio/unhear_video.py); add a song here when Dylan confirms lines of it
VISUAL['surround'] = 'surround_video.py'  # sonic.dancer (2026-12-22, paused until Dylan has seen the sample): the same song on 2 speakers, then up to 20, through measured ears (headphones)
VISUAL['spots'] = 'spots_video.py'; WHOLE |= {'spots'}      # sonic.dancer (2026-12-22, paused until Dylan has seen the samples): one camera flight through a 3D place, the sound worked out from its walls at every point (studio/spots/)
VISUAL['bassspot'] = 'bassspot_video.py'  # sonic.dancer (2026-12-18): where's the best spot for bass? the song's bass note as a room heat map, the bass rising as they walk
VISUAL['blox'] = 'blox_video.py'    # what.if.town, rebuilt (2026-12-19): an 'in this town' story in a Roblox-like world (three.js, studio/animkit/skills/blox), voiced by Kokoro
VISUAL['townlaw'] = 'townlaw_video.py'   # what.if.town (2026-12-23, paused target until Dylan has seen the sample): one rule, a whole town living with it (studio/townlaw_stories.py)
VISUAL['lyricworld'] = 'lyricworld_video.py'   # what.if.town / the band page (2026-12-19, paused target until Dylan has seen the sample): the song's lyrics built into the blox town, a new staging every line (studio/animkit/skills/blox/lyrics.html)
VISUAL['lyricmat'] = 'lyricmat_video.py'   # zoom.into.art (2026-12-23): a lyric film that stages itself in one of nine stuffs, on days without a hand-made one (`stands_in_for: gags`)
VISUAL['paper'] = 'paper_video.py'    # psychedelic.station (2026-12-22, paused target until Dylan has seen the sample): lyric gags in cut paper, Blender; only songs with a script in studio/paper/songs/
NEEDS_WORDS = {'lyricworld', 'bandtake'}   # a picture style made of the lyrics: only stretches whose timing is proven (its renderer exits 3 on any other)
VISUAL['onetake'] = 'onetake_video.py'   # close__quarters (trial reels) + the.loose.change (2026-12-19, paused until Dylan has seen the sample): one camera move through a chain of 3D worlds, a stunt on every downbeat, the duo performing in each (three.js, studio/animkit/skills/blox/onetake.html)
VISUAL['tubes'] = 'tubes_video.py'   # physics.bounce.lab (2026-12-19): the marble plays the song's melody on lit tubes (after @marblemusic4d)
VISUAL['cs'] = 'cs_video.py'  # algorithm.races (live 2026-12-17): CS explainers drawn with cairo (studio/csviz/)
VISUAL['mazedash'] = 'mazedash_video.py'  # algorithm.races (live 2026-12-23): four rules run up one maze ahead of the lava
WHOLE |= {'mazedash'}
VISUAL['carts'] = 'carts_video.py'; WHOLE |= {'carts'}      # retro.vibes.arcade (2026-12-23, paused target until Dylan has seen the samples): twelve invented games, each from another machine (studio/carts/)
VISUAL['fight'] = 'fight_video.py'  # algorithm.races (2026-12-20, paused target until Dylan has seen the samples): algorithms fight for one arena (studio/fight_sim.py)
VISUAL['race2'] = 'race2_video.py'  # algorithm.races: two newer races, pi (4 ways to 3.14159) and primes (trial division vs the sieve)
VISUAL['hose'] = 'hose_video.py'    # rubberhose.radio: our own 1930s rubber-hose band (a drum and a horn player), drawn in code, on the beat
VISUAL['math3d'] = 'math3d_video.py'  # math.explainer (2026-12-21): one idea as a solid object, three.js (studio/animkit/skills/math3d)
VISUAL['rise'] = 'rise_video.py'        # earth.data.live (2026-12-24): the sea going up to the most it could, over real ground; paused until Dylan has seen it
VISUAL['pangea'] = 'pangea_video.py'    # earth.data.live (2026-12-24): a pin on New York through 250 million years; paused until Dylan has seen it
VISUAL['journeys'] = 'journeys_video.py'  # earth.data.live (2026-12-24): a text message followed from New York to Tokyo; paused until Dylan has seen it
VISUAL['drops'] = 'drops_video.py'      # earth.data.live (2026-12-22): three raindrops from one summit, each followed to where it ends; paused until Dylan has seen it
VISUAL['drain'] = 'drain_video.py'      # earth.data.live (2026-12-22): the oceans drained in 3D, NOAA's relief of the whole Earth; paused until Dylan has seen it
VISUAL['gears'] = 'gears_video.py'; VISUAL['artstory'] = 'artstory_video.py'      # 2026-12-27, paused until Dylan has seen the samples: a gear, a ring and a pen (fourier.reveal); one person in one painting, line by line (zoom.into.art)
VISUAL['pens'] = 'pens_video.py'    # fourier.reveal (2026-12-27): one pen, then 48, one map; paused until Dylan has said yes
VISUAL['pentip'] = 'pentip_video.py'    # fourier.reveal (2026-12-21): riding the pen tip through 700 circles, back to a face; paused until Dylan has said yes
VISUAL['portrait'] = 'portrait_video.py'  # fourier.reveal (2026-12-18, from PR #414): GUESS WHO, a public-domain portrait drawn by 3 to 2,000 Fourier circles
VISUAL['flight'] = 'flight_video.py'  # zoom.into.art (2026-12-21): a painting in planes, one camera path through it (studio/flight/)
VISUAL['detail'] = 'detail_video.py'  # zoom.into.art (2026-12-21): a famous painting, a claim on frame 0, and a flight to the hidden things that prove it (studio/detail/works.json)
VISUAL['spot'] = 'spot_video.py'    # zoom.into.art: spot the difference in a public-domain painting (changes made in code; never circled, 2026-12-21)
VISUAL['years'] = 'years_video.py'  # vintage.media.archive: pre-1931 film, one year a cut in year order, in our own gate with a rolling year counter and museum labels
VISUAL['duel'] = 'duel_video.py'    # earth.data.live: "does your state have more X or Y?" (or the most of one thing), a US map filling in on the beats (data: studio/data/duel/)
VISUAL['familiar'] = 'familiar_video.py'  # retro.vibes.arcade (2026-12-17, Dylan: "good enough to post"): one held PS2 vista (rooftop at dusk), a nostalgia line
VISUAL['memory'] = 'nostalgia_video.py'   # nostalgia.hub.vhs (2026-12-18, Dylan: "go for it"): Muse's nap and POV day-arc formats in the PS2-look suburb
VISUAL['tripintro'] = 'tripintro_video.py'  # psychedelic.station (2026-12-18, Dylan: "psych trip is amazing and ready to be posted"): a whole trip in the life-sim look (studio/animkit/skills/sims/trip.html)
VISUAL['arcade3d'] = 'arcade3d_video.py'  # retro.vibes.arcade: every video another 3D game of 1995-2006 that never existed (studio/animkit/skills/worlds, 2026-12-23; the two template scenes of 12-18 are gone)
VISUAL['nycroute'] = 'nycroute_video.py'  # nyc.daily.aesthetic (2026-12-18): a 3D map, a route to a New York spot, a hook line (studio/animkit/)
VISUAL['listen'] = 'listen_video.py'  # retro.vibes.arcade (2026-12-16, paused target until Dylan has seen the sample): the song on every retro device, PS2 sets in Blender, the audio processed per device
# 2026-12-20 (Dylan: "The other account styles need to be separate renders in their own styles ... Roblox characters are only for
# what if town"): onetake's idea, one camera move through 5-6 places with a stunt landing on every downbeat, built again in each
# page's own kit (studio/pagetake.py shares only the planner). Paused targets until Dylan has seen the samples.
VISUAL['triptake'] = 'triptake_video.py'      # psychedelic.station: the duo through the page's places in the sims trip kit, the perception pass coming on place by place
VISUAL['onenight'] = 'onenight_video.py'  # nostalgia.hub.vhs: pick one of four places (a grid, a stake, a count), then each: two comforts, one wrong detail
VISUAL['boss'] = 'boss_video.py'          # retro.vibes.arcade: a PS2-era boss fight against an alarm clock / a printer / ..., a hit a beat
VISUAL['memorytake'] = 'memorytake_video.py'  # nostalgia.hub.vhs: a childhood day in one move through the PS2-sims suburb, camcorder stamp, 15-bit dither
VISUAL['arcadetake'] = 'arcadetake_video.py'  # retro.vibes.arcade: the duo through the listen/familiar PS2 sets in Blender (needs bpy), ps2look finish
VISUAL['mind'] = 'mind_video.py'   # psychedelic.station (live 2026-12-20, Dylan: "These are strong but let's do some w voiceovers"; knob voice on/off): captioned brain-science explainers told as a day with a clock, the duo in the sims look (studio/animkit/skills/sims/mind.html); kind mind (no drug) 2 : drug 2 : mystery 1 (trippy topics x2), target `dice:`; knob look sims 2 : stick 1 (2026-12-20)
VISUAL['touch'] = 'touch_video.py'  # glitch.archive.exe (2026-12-21, Dylan's own first-person clips): plain until a hand touches something, then a long hard glitch run by the song
VISUAL['kickgame'] = 'kickgame_video.py'  # 8bit.tests (2026-12-20, paused target until Dylan has seen the samples): PAUSE ON THE KICK, a party with sound only on the song's real kicks (the mix muffled between them), levels bar / faster / traps
VISUAL['mind'] = 'mind_video.py'   # psychedelic.station (live 2026-12-20, Dylan: "These are strong but let's do some w voiceovers"; knob voice on/off): captioned brain-science explainers told as a day with a clock, the duo in the sims look (studio/animkit/skills/sims/mind.html); kind mind (no drug) 3 : drug 1, target `dice:`
VISUAL['spirit'] = 'spirit_video.py'   # psychedelic.station (live 2026-12-20; Red is Dylan, Blue is Nick, by name in the lines): the duo talk with a huge spirit face on their trip, every line voiced (Kokoro), studio/animkit/skills/sims/spirit.html
VISUAL['mazerun'] = 'mazerun_video.py'        # algorithm.races (2026-12-21, paused target until Dylan has seen the sample): one maze turned four ways, in 3D, four algorithms, first to the middle
VISUAL['sinksort'] = 'sinksort_video.py'      # algorithm.races (2026-12-21, paused target until Dylan has seen the sample): SORT OR SINK, four sorts on slabs over lava, 3D (studio/race3d.py, animkit/skills/arena)
VISUAL['downhill'] = 'downhill_video.py'      # algorithm.races (2026-12-21, paused): four optimizers let go on one mountain, first into the lake
VISUAL['dominoes'] = 'dominoes_video.py'      # physics.bounce.lab (2026-12-21, paused): 2,000 dominoes to zero, a loop let go on every hit
VISUAL['fits'] = 'fits_video.py'              # earth.data.live (2026-12-21, paused): what fits inside Africa, countries flown over the globe at true size
VISUAL['timing'] = 'timing_video.py'          # 8bit.tests (2026-12-21, paused): keep the beat / who stops playing / pause on the snare
VISUAL['missed'] = 'missed_video.py'          # 8bit.tests (2026-12-24, paused until Dylan has seen the sample): a shell game on the beat, and the sofa (duck, chicken, canoe) you did not see; the replay shows it
VISUAL['oddscene'] = 'oddscene_video.py'; VISUAL['playtest'] = 'playtest_video.py'      # 8bit.tests (2026-12-27): Odd One Out in four places (cats, washers, neighbors, sushi), and two more tests (a tangle of cables, a room that changes in the dark); studio/pixscene/
VISUAL['follow'] = 'follow_video.py'          # 8bit.tests (2026-12-24, paused until Dylan has seen the sample): twelve clay creatures, one has swallowed a disco ball; ray-marched (studio/shaders/chum.glsl)
VISUAL['marblerace'] = 'marblerace_video.py'  # physics.bounce.lab (2026-12-21, paused target until Dylan has seen the sample): six marbles down a course whose spinners and bumpers run on the beat
VISUAL['holo'] = 'holo_video.py'      # psychedelic.station (live 2026-12-20): an iridescent ornate figure, worlds dissolving behind it on the bars (studio/animkit/skills/sims/holo.html)

def lofi_cover(slug, win):
    """How much of a stretch the band's dance footage covers (0..1)."""
    try: clips = json.load(open(os.path.join(HERE, 'lofi', 'index.json')))['clips']
    except (OSError, ValueError): return 0.0
    runs = [(c['offset'], c['offset'] + c['frames'] / c['fps']) for c in clips if c['song'] == slug]
    ts = [win[0] + k * 0.5 for k in range(int((win[1] - win[0]) / 0.5) + 1)]
    return sum(any(a <= t <= b for a, b in runs) for t in ts) / max(1, len(ts))

FOOTAGE = {'lofi', 'cutout', 'scene', 'clones', 'bandworlds'}   # styles built on the band's own dance footage (studio/lofi/index.json)
try: TRIAL_CLIPS = {c['id'] for c in json.load(open(os.path.join(HERE, 'lofi', 'index.json')))['clips'] if c.get('trial')}
except (OSError, ValueError, KeyError): TRIAL_CLIPS = set()
TRIAL_FIRST = 3                         # videos made from each trial clip's stretch before it waits its turn (two clips of one take: six in all)

def footage_windows(slug, length=16.0, step=8.0):
    """Stretches inside the band's footage of a song, whether or not the song's lyric timing covers them: the footage
    has its own lyrics (studio/lofi/lines/), and Notta Problem's clip starts where song.json's sections end, so
    sections alone never offered it."""
    try: clips = json.load(open(os.path.join(HERE, 'lofi', 'index.json')))['clips']
    except (OSError, ValueError): return {}
    out = {}
    for c in clips:
        if c['song'] != slug: continue
        a, b = c['offset'] + 0.3, c['offset'] + c['frames'] / c['fps'] - 0.3; t = a; k = 0
        while t + 11 <= b:
            out['%s-%d' % (c['id'], k)] = (round(t, 2), round(min(b, t + length), 2)); t += step; k += 1
    return out

def thompson(options, stats, r, retired=()):
    """One option: each draws from Beta(1 + wins, 1 + losses), where a post's score (0..1) counts as that much of
    a win, recent posts counting more (learn.py); untried options draw from Beta(1, 1)."""
    live = [o for o in options if o not in retired] or list(options)
    best, top = None, -1.0
    for o in live:
        n, m = (stats.get(o) or [0, 0, .5])[1:3]
        v = r.betavariate(1 + m * n, 1 + (1 - m) * n)
        if v > top: best, top = o, v
    return best

# A new style: add it on lines of its own (as mazedash and freeze do below), not inside the long
# lines: every branch that touched those met every other one there (2026-12-23). Booking reads both forms (src/variety.py read_subjects).
# The knob that says what a video is about, for each style. The learner would happily show a winning subject night
# after night (math posted Fourier four times running), so whatever the knobs come out as, a video's subject is never
# one the account showed in its last REPEAT_NIGHTS nights (see freshen).
SUBJECT = {'townlaw': 'story', 'drops': 'place', 'paper': 'gags', 'seek': 'set', 'unsent_her': 'script', 'unsent_him': 'script', 'unsent_date': 'script', 'unsent_college': 'script', 'edit_her': 'script', 'edit_him': 'script', 'edit_date': 'script', 'edit_college': 'script', 'bytes': 'photo', 'under': 'place', 'people': 'land', 'corner': 'room', 'claw': 'prize', 'nycdata': 'topic', 'slice': 'block', 'penletter': 'letter', 'bytes': 'photo', 'places': 'order', 'crowd': 'game', 'surround': 'game', 'drain': 'route', 'sign_her': 'sign', 'sign_him': 'sign', 'sign_date': 'sign', 'sign_college': 'sign', 'nyclight': 'closer', 'unmosh': 'line', 'sinksort': 'lineup', 'downhill': 'first', 'dominoes': 'palette', 'fits': 'host', 'timing': 'test', 'marblerace': 'palette', 'mazerun': 'lineup', 'duel': 'pair', 'track': 'subject', 'flight': 'work', 'onenight': 'choice', 'boss': 'boss', 'cane': 'roll', 'spinodd': 'thing', 'hollow': 'paint', 'skit': 'moment', 'bandtake': 'open', 'receipt': 'moment', 'detail': 'work', 'math3d': 'topic', 'pentip': 'work', 'portrait': 'work', 'touch': 'clip', 'spirit': 'script', 'holo': 'figure', 'kickgame': 'device', 'triptake': 'open', 'memorytake': 'open', 'arcadetake': 'open', 'mind': 'topic', 'fight': 'lineup', 'lyricworld': 'open', 'onetake': 'open', 'blox': 'story', 'tubes': 'palette', 'feel': 'ask', 'bassspot': 'room', 'memory': 'script', 'tripintro': 'message', 'arcade3d': 'skill', 'nycroute': 'place', 'cs': 'topic', 'postcard': 'lead', 'spot': 'work', 'race2': 'topic', 'hose': 'stage', 'harmo': 'ratio', 'morph': 'country', 'math': 'topic', 'physics': 'scene', 'ascii': 'scene', 'psy': 'field', 'liminal': 'place',
           'retro': 'theme', 'cursor': 'world', 'fluid': 'vessel', 'growth': 'look',
           'type': 'layout', 'band': 'wall', 'lofi': 'theme', 'collage': 'palette', 'vintage': 'tint', 'tinycode': 'program', 'alife': 'start', 'scene': 'place', 'illusion': 'shape', 'race': 'topic', 'familiar': 'line', 'tests8': 'test', 'notes': 'line', 'notes_her': 'line', 'notes_him': 'line', 'zoom': 'work', 'notes_date': 'line', 'notes_college': 'line', 'lowpoly': 'story', 'reveal': 'country', 'stopit': 'thing', 'marble': 'animal', 'planet': 'world', 'escalate': 'story', 'nycfeel': 'format', 'sides': 'script', 'breakdown': 'ask', 'ghost': 'script', 'still': 'cast', 'lift': 'palette', 'oddone': 'kind', 'smoke': 'palette', 'stare': 'scene', 'ebru': 'pattern', 'measure': 'kind', 'hue': 'kind', 'angle': 'orient', 'depth': 'shape', 'turing': 'pattern', 'cover': 'scene', 'cover_band': 'scene', 'cover_ascii': 'scene', 'dream': 'scene', 'artplay': 'play', 'strings': 'palette', 'bauhaus': 'look', 'sandart': 'scene', 'listen': 'first', 'arcade3d': 'world', 'nycroute': 'place', 'tripintro': 'message'}
SUBJECT.update(spots='place', wash='floor', rink='ice', turbine='scene', vacuum='room', smash='palette', mystery='thing', blocks='palette')      # 2026-12-22, the one-thing-to-wait-for formats
SUBJECT.update(doubling='question')
SUBJECT['brick'] = 'palette'      # 2026-12-23: three green brick games in twelve days; the palette is what tells two of them apart
# 2026-12-23: a trip's subject is its plot (20, five a place), not the toast in its corner: `message` lists only the place that was drawn, so the
# menu nightly saw was the last video's place's three lines; asked for those, a trip in another place drew its own ("Pop quiz" three nights
# running, both dinners in one night, one finished video thrown away). trip_menu gives every plot and trip_place its place.
SUBJECT['tripintro'] = 'plot'
# What else a viewer sees at once, for styles whose subject has few options: moved off the style's last videos the same way (rotate).
ALSO = {'holo': ['open', 'grade'], 'harmo': ['palette'], 'arcadetake': ['light']}
PRINT_DAYS = 24                                       # how long a video's print stays in recipes.json: the 14 days its render lives, a week, and some
REPEAT_NIGHTS = 7                                     # a subject is not shown again on an account for this many nights (2026-12-23, Dylan: "reposting the same thing way too much"; was 3)
# glitch is not in SUBJECT (2026-12-09): its subject was `source`, and with nyc offering no clips and band capped to 1 in 4,
# the only source fresh after a space night was rocket, whose clips glitch.archive had shown in full: four nights skipped
# ("nothing unseen on this account can open the video") and the page ran out of posts. glitch_video.py never re-shows a
# stretch of footage (studio/used.py) and now leaves out a source it has shown in full, as for cinema below.
# cinema is not in SUBJECT (2026-12-06): its subject was `look`, a cosmetic knob FROZEN to phosphor, so with 5 looks at 3
# posts a day top-up held almost every clip (12-05: 3 rendered, 0 booked, 28 h with no post); cinema_video.py never
# re-shows a stretch of film (studio/used.py), which is the repeat that matters, as for rocket, nyc and toon below.
# rocket, nyc and toon are not in SUBJECT either (2026-11-28): their renderers never re-show footage (studio/used.py), which
# is the repeat that costs reach; a two-option `format` or `kind` as a no-repeat subject only cut them to a video a night.
# earth is not in SUBJECT (2026-11-27): with four scenes and a 3-night rule it made one video a night. Its subject is the
# place now (the city a flights or ISS video dives on), and earth_video.py itself drops cities used in the last 3 nights.

# Text pages: a line is never posted twice until the whole bank has been. The renderer alone cannot promise that
# (videos of one night render side by side, before any of them is in recipes.json; 2026-11-24 moth.ate.my.notes
# posted the same line twice), so the line is chosen here, off everything already posted AND everything picked tonight.
BANKED = {'notes': ('lines.txt', 'n'), 'notes_her': ('her.txt', 'h'), 'notes_him': ('him.txt', 'm'), 'notes_date': ('date.txt', 'd'), 'notes_college': ('college.txt', 'c')}   # bank file, id letter


def window_of(t, menu, learned, sub, nights=REPEAT_NIGHTS):
    """How many of the account's latest videos count as recent for its subject: `nights` nights of per_night (REPEAT_NIGHTS, or
    a week for a style nobody is being shown: run_target), but
    never so many that no subject is left fresh for a whole night (2026-11-28 review: a short menu cut tiny_code,
    algo_races, nyc, rocket and toons to one video a night). Keeps at least per_night live options out of it."""
    live = [o for o in (menu.get(sub) or []) if o not in set((learned.get('retired') or {}).get('knob:%s' % sub, ()))]
    return min(max(1, t['per_night']) * nights, max(0, len(live) - max(1, t['per_night'])))


def live_subjects(style, menu, learned, retire=None):
    """The subjects a style can still be asked for on this page: on its menu, not retired (by the learner or by hand)."""
    sub = SUBJECT.get(style)
    gone = set((learned.get('retired') or {}).get('knob:%s' % sub, ())) | {str(o) for o in (retire or {}).get(sub) or ()}
    return [o for o in (menu.get(sub) or []) if o not in gone]


def style_menu(rec, style):
    """(menu, odds) of one style: what its renderer offers now, with the menus a renderer cannot record whole filled in."""
    menu, odds = offered(rec, style), (rec.get('odds') or {}).get(style)
    if style == 'math': menu, odds = math_menu(menu, odds)         # every live topic of studio/math_topics.py, before its first render
    if style == 'spirit': menu, odds = spirit_menu(menu, odds)     # every spirit script, weighted by depth, before its first render
    if style == 'tripintro': menu = trip_menu(menu)                # every plot of every place
    if style == 'held': menu = dict(menu, night=sorted(held_nights() - {(e.get('knobs') or {}).get('night') for e in rec.get('nightly', []) if e.get('style') == 'held'}))   # only the films not made yet
    if style == 'reveal' and reveal_shapes(): menu = dict(menu, country=sorted(reveal_shapes()))   # every outline in shapes.json, before the renderer has recorded its new menu
    if style == 'hue': menu = dict(menu, set=[x for v in HUE_SETS.values() for x in v])      # every pair, before its first render
    if style in FILMS: menu = dict(menu, **{SUBJECT[style]: list(FILMS[style])})      # every film of it, before its first render
    if style in CLEAN:                                             # every room of studio/cleanrooms.py, before the renderer has recorded its new menu
        import cleanrooms as _cl
        menu = _cl.menu_of(style, menu)
    name = SUBJECT.get(style); w = (odds or {}).get(name) or {}
    if name in menu and any(w.get(o, 1) > 0 for o in menu[name]): menu = dict(menu, **{name: [o for o in menu[name] if w.get(o, 1) > 0]})   # a subject at 0 is not a fresh one
    return menu, odds


ONCE = {'insides', 'held', 'league'}      # made for one song, once a story: never asked for an extra one


MAKE_AHEAD = 3            # nights before a target's `posts_from:` day that its videos are first made (nothing of it is booked before that day: src/cli.py _match_slots)


def resting(targets, rec, shared, today):
    """The styles that make nothing tonight: one that does not post for more than MAKE_AHEAD days yet, and of the styles that share a
    slot (`shared`: the campaign's style_quota keys that name several, "boarding|socks|crossing") all but those whose turn it is, the
    ones made longest ago. A style whose video failed last night is still the one made longest ago, so it is asked again."""
    day = datetime.date.fromisoformat(today); live = [t['style'] for t in targets if not t.get('paused') and int(t.get('per_night') or 0) > 0]
    off = {t['style'] for t in targets if t.get('posts_from') and day < datetime.date.fromisoformat(str(t['posts_from'])) - datetime.timedelta(days=MAKE_AHEAD)}
    last = {}
    for e in rec.get('nightly', []):
        if e.get('style'): last[e['style']] = max(last.get(e['style'], ''), str(e.get('date') or ''))
    for key, n in shared.items(): off |= set(_variety.turns([s for s in _variety.shared_slot(key) if s in live and s not in off], last)[int(n):])
    return off


def tonight_counts(targets, rec, history, posts, learned, today, shared=None):
    """How many videos each style of one page (its nightly.yaml `targets`) makes tonight (`counts`), with what booking needs to do
    the same (`allowed`, `subjects`, `extra`, `winners`: src/cli.py _varied_quota). per_night, less what is over a style's weekly
    allowance, the freed slots given to the page's other styles, never fewer in all (src/variety.py spread). `history`: the
    page's history entries; `posts`: its part of cqdash/data.json, for who is a winner. A style with two targets on the page
    keeps its numbers."""
    act = [t for t in targets if not t.get('paused')]; names = [t['style'] for t in act]
    styles = {(e.get('creative'), e.get('clip')): e['style'] for e in rec.get('nightly', []) if e.get('clip')}
    day = datetime.date.fromisoformat(today); first = _variety.since(day); seen = {}
    for h in history:
        st = styles.get((h.get('creative'), h.get('hook')))
        if st and str(h.get('timestamp') or '')[:10] >= first: seen[st] = seen.get(st, 0) + 1
    live = {}
    for t in act:
        if SUBJECT.get(t['style']) and t['style'] not in BANKED: live[t['style']] = (SUBJECT[t['style']], live_subjects(t['style'], style_menu(rec, t['style'])[0], learned, t.get('retire')))
    views = _variety.latest_views(posts, rec.get('nightly', []), live, day)
    wins = {st for st in names if _variety.winner(views.get(st, []), [v for s2, vs in views.items() if s2 != st for v in vs])}
    rows = {}; shared = {k: n for k, n in (shared or {}).items() if '|' in k}; off = resting(targets, rec, shared, today); one = {s for k in shared for s in _variety.shared_slot(k)}
    for t in act:
        st = t['style']
        if names.count(st) > 1 or st in off: continue
        ready = None                                         # how many it can still make: a film made once, or subjects kept off the page for weeks (REPEAT_DAYS)
        if st in REPEAT_DAYS: ready = len(set(live.get(st, ('', ()))[1]) - set(shown_within(rec.get('nightly', []), st, SUBJECT[st], today, REPEAT_DAYS[st]))) if live.get(st, ('', ()))[1] else None
        if st == 'insides': ready = int(insides_ok('evil-close-quarters', rec.get('nightly', [])))
        if st == 'held': ready = int(held_ok('subway-maintenance', rec.get('nightly', [])))
        free = st in wins or len(views.get(st, [])) < _variety.COUNTED
        rows[st] = _variety.Style(base=int(t.get('per_night') or 0), seen=seen.get(st, 0), allowed=_variety.allowance(len(live.get(st, ('', ()))[1]), t.get('weekly'), free),
                                  subjects=None if st in wins else len(live.get(st, ('', ()))[1]),      # a new format keeps its slots, but takes others' only as far as it has something new to show
                                  hard=t.get('weekly') is not None, extra=st not in NO_REFILL and st not in ONCE and st not in REPEAT_DAYS and st not in one and not t.get('posts_from'), stock=ready)
    return dict(counts=dict(_variety.spread(rows), **{s: 0 for s in off}), allowed={k: v.allowed for k, v in rows.items()}, subjects={k: v.subjects for k, v in rows.items()}, extra=sorted(k for k, v in rows.items() if v.extra and v.base), winners=sorted(wins))


def rotate(style, menu, kn, entries, learned, r):
    """kn with the style's ALSO knobs moved off what its last videos showed: the option seen longest ago is always free."""
    for name in ALSO.get(style, ()):
        opts = list(menu.get(name) or [])
        if len(opts) < 2: continue
        used = [str(v) for v in ((e.get('knobs') or {}).get(name) for e in entries if e.get('style') == style) if v is not None][-(len(opts) - 1):]
        fresh = [o for o in opts if o not in used]
        if fresh and kn.get(name) not in fresh: kn = dict(kn, **{name: thompson(fresh, (learned.get('stats') or {}).get('knob:' + name) or {}, r, (learned.get('retired') or {}).get('knob:' + name) or ())})
    return kn


def trip_plots():
    """{plot: the place it happens in} for every trip (studio/animkit/specs.py)."""
    from animkit import specs
    return {p['name']: place for place, ps in specs.TRIP_PLOTS.items() for p in ps}


def trip_menu(menu):
    """The trip's menu with every plot on it, and without `message`, whose options are only the last drawn place's: the renderer picks the line."""
    return dict({k: v for k, v in menu.items() if k != 'message'}, plot=sorted(trip_plots()))


def trip_place(kn, menu, recent, learned, r):
    """kn for one trip: its place is its plot's, and not the place of the trip before it while another place has a fresh plot."""
    where = trip_plots(); last = next((where[p] for p in reversed(recent) if p in where), None)
    gone = set((learned.get('retired') or {}).get('knob:plot', ()))
    other = [p for p in menu['plot'] if p not in recent and p not in gone and where[p] != last]
    if other and where.get(kn.get('plot')) == last: kn = dict(kn, plot=thompson(other, (learned.get('stats') or {}).get('knob:plot') or {}, r))
    return dict(kn, place=where[kn['plot']]) if kn.get('plot') in where else kn


def fresh_line(style, recent, r):
    name, pre = BANKED[style]
    with open(os.path.join(HERE, 'notes', name), encoding='utf-8') as fh: blocks = fh.read().split('\n---\n')[1:]
    ids = ['%s%03d' % (pre, k + 1) for k, b in enumerate(blocks) if b.strip()]   # the same ids text_video.bank() gives
    used = [x for x in recent if x]
    left = [i for i in ids if i not in used]
    if not left:                                                # every line out once: the longest-unused half again
        last = {i: k for k, i in enumerate(used)}
        left = sorted(ids, key=lambda i: last.get(i, -1))[:max(1, len(ids) // 2)]
        left = [i for i in left if i not in recent[-len(ids) // 2:]] or left
    lists = {i for i, b in zip(['%s%03d' % (pre, k + 1) for k in range(len(blocks))], blocks) if ROLE_LIST.search(b.strip('\n'))}
    rare = [i for i in left if i in lists]
    if rare and len(rare) < len(left) and r.random() < 0.4: return r.choice(rare)   # role lists 2 in 5 while they last (they are ~1 in 8 of a bank), so they get a read
    return r.choice([i for i in left if i not in lists] or left)


# a header, a blank line, three rows or more: studio/text_video.py roster(), told apart here without its numpy
ROLE_LIST = re.compile(r'\A[^\n]+\n\n(?:[^\n]+\n){2,}[^\n]+\Z')


def punch_moments(style, slug):
    """The punchline moment ids of a song that have setups for the style's page (studio/punchlines.json)."""
    try:
        with open(os.path.join(HERE, 'punchlines.json'), encoding='utf-8') as fh: ms = json.load(fh)['moments']
    except (OSError, ValueError): return []
    if style in ('receipt', 'skit'):
        import receipts, skits
        return [m['id'] for m in ms if m['slug'] == slug and m['id'] in (receipts.RECEIPTS if style == 'receipt' else skits.SKITS)]
    return [m['id'] for m in ms if m['slug'] == slug and (m.get('setups') or {}).get(PUNCH[style])]


def gags_shown(past):
    """The lyric-gag verses a page has made, as song/verse."""
    return ['%s/%s' % (e.get('song'), (e.get('knobs') or {}).get('verse')) for e in past if e.get('style') == 'gags']


def insides_ok(slug, past):
    """`insides` is Evil Close Quarters only (its tempo is the point), and a story is one film: made once."""
    if slug != 'evil-close-quarters': return False
    with open(os.path.join(HERE, 'insides_video.py'), encoding='utf-8') as fh: stories = set(re.findall(r"'(\w+)'", re.search(r"^STORIES = \[(.*?)\]", fh.read(), re.M).group(1)))
    return bool(stories - {(e.get('knobs') or {}).get('story') for e in past if e.get('style') == 'insides'})


def gags_ok(slug, past):
    """A song with a live verse in studio/gags.json that the page has not shown: a verse is staged by hand and is one film."""
    with open(os.path.join(HERE, 'gags.json'), encoding='utf-8') as fh: vs = json.load(fh).get(slug) or []
    return any(v.get('live') and '%s/%s' % (slug, v['key']) not in gags_shown(past) for v in vs)


def lyricmat_shown(past):
    """What the self-staging lyric films of a page were made of, in order."""
    return [{k: (e.get('knobs') or {}).get(k) for k in ('verse', 'mat')} for e in past if e.get('style') == 'lyricmat']


# What a subject comes back in: the knob that changes what a viewer sees at once takes another value than the last times the
# page showed that subject, so its return is not the same video over (2026-12-26, Dylan, after the L train went out twice in
# two days: a returning idea has to look different). Booking keeps apart by a week what still looks the same (src/lookalike.py).
NEW_LOOK = {'kickgame': ['palette', 'crowd'], 'oddone': ['palette'], 'timing': ['palette'], 'tinycode': ['palette'], 'bauhaus': ['palette'], 'track': ['palette'], 'fits': ['inks'],
            'fluid': ['paint'], 'race2': ['theme'], 'fight': ['shape'], 'hue': ['set', 'page'], 'illusion': ['palette'], 'sandart': ['palette'], 'sides': ['palette']}
RETURNS = {'illusion': 'kind'}      # what comes back, where it is not the style's SUBJECT (the window and the walker have no shape)


def new_look(style, menu, kn, entries, learned, r, odds=None):
    """kn with the style's NEW_LOOK knobs moved off what this same subject last wore. Nothing changes for a subject the page has not shown."""
    sub = RETURNS.get(style, SUBJECT.get(style))
    if style not in NEW_LOOK or not kn.get(sub): return kn
    before = [e.get('knobs') or {} for e in entries if e.get('style') == style and str((e.get('knobs') or {}).get(sub)) == str(kn[sub])]
    for name in NEW_LOOK[style]:
        w = (odds or {}).get(name) or {}; opts = [o for o in menu.get(name) or [] if w.get(o, 1) > 0]
        if len(opts) < 2: continue
        used = [str(b[name]) for b in before if b.get(name) is not None][-(len(opts) - 1):]
        fresh = [o for o in opts if o not in used]
        if used and fresh and kn.get(name) not in fresh: kn = dict(kn, **{name: thompson(fresh, (learned.get('stats') or {}).get('knob:' + name) or {}, r, (learned.get('retired') or {}).get('knob:' + name) or ())})
    return kn


def last_one(style, menu, kn, rec):
    """kn asking for the one subject left when style_menu has cut the menu down to it. choose() and freshen() pass over a knob with one
    option, so nothing was asked and the renderer rolled its own dice over every subject it has: `held` had only the 7 left on 2026-12-24
    and drew the L again, which went out two days after the first."""
    sub = SUBJECT.get(style); left = list(menu.get(sub) or [])
    if len(left) != 1 or kn.get(sub) == left[0] or set(left) == set(offered(rec, style).get(sub) or ()): return kn
    return dict(kn, **{sub: left[0]})


def held_nights():
    """The nights of held_video.NIGHTS that are live (one marked `soon=True` waits until Dylan has seen a sample)."""
    with open(os.path.join(HERE, 'held_video.py'), encoding='utf-8') as fh: return set(re.findall(r"^(?:NIGHTS = \{|          )'(\w+)': dict\(line=", fh.read(), re.M))


def held_ok(slug, past):
    """`held` is Subway Maintenance only, and each night in held_video.NIGHTS is one film: nothing once every one has been made."""
    return slug == 'subway-maintenance' and bool(held_nights() - {(e.get('knobs') or {}).get('night') for e in past if e.get('style') == 'held'})


def penletter_ok(slug, past):
    """A song the pen letter can do tonight: it has a letter and the page has not posted it."""
    return os.path.exists(os.path.join(HERE, 'penletter', 'letters', slug.replace('-', '_') + '.py')) and not any(e.get('style') == 'penletter' and e.get('song') == slug for e in past)


def punch_moment(style, slug, past, learned, r):
    """Which of the song's lines a punch video uses: one the page has not posted (or the one posted longest ago), the
    learner's favourite among those (knob:moment). A moment is per song, so it is chosen here and not by choose(),
    whose menu spans every song's lines."""
    ids = punch_moments(style, slug)
    if not ids: return None
    used = [x for x in past if x]
    fresh = [i for i in ids if i not in used]
    if not fresh:
        last = {v: k for k, v in enumerate(used)}
        fresh = [min(ids, key=lambda i: last.get(i, -1))]
    st, ret = learned.get('stats') or {}, learned.get('retired') or {}
    return thompson(fresh, st.get('knob:moment') or {}, r, ret.get('knob:moment') or ())


# 2026-12-19, fourier.reveal: "never repeat a subject within 60 days" (the 12-18 audit: reused subjects fell from 1,346
# views to 133). REPEAT_NIGHTS is a count of videos; these styles also keep every subject of the last N days out, and
# when none is left the video is skipped (freshen alone would bring back the one shown longest ago).
REPEAT_DAYS = {'reveal': 60, 'turn': 60, 'carts': 60, 'tale': 45}
# 2026-12-27, eye.trick.lab: a colour pair the page had not shown for a week passed 800 views on 12 of 13 posts, one shown inside the
# week on 4 of 14 (munker and confetti since 11-30; Fisher p = 0.001). So a hue video is about its colours, and they rest 8 days.
# stare's scene rests a week too (Dylan, 12-26: copies almost a week apart or more).
REPEAT_DAYS.update(hue=8, stare=7); SUBJECT.update(hue='set')
HUE_SETS = {'munker': ('yb_red', 'rc_pink', 'gm_white', 'ob_yellow', 'om_teal', 'rg_gold', 'rb_violet', 'yb_green', 'gv_white', 'ym_orange', 'yv_pink', 'cm_white'),
            'confetti': ('rc_grey', 'yb_grey', 'gm_grey', 'ob_grey', 'rg_grey', 'ym_grey', 'cm_grey', 'gv_grey', 'om_grey', 'yv_grey')}      # studio/hue_video.py's, tests/test_hue_rest.py


def hue_kind(kn):
    """A colour pair belongs to one kind of picture: the kind follows the pair (asked for apart, the renderer drew another pair)."""
    k = next((k for k, v in HUE_SETS.items() if kn.get('set') in v), None)
    return dict(kn, kind=k) if k else kn


def shown_within(entries, style, sub, today, days):
    """The subjects a style's videos showed in the last `days` days, oldest first (entries: recipes.json `nightly`)."""
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat()
    return [(e.get('knobs') or {}).get(sub) for e in entries
            if e.get('style') == style and str(e.get('date') or '') > since and (e.get('knobs') or {}).get(sub)]


def reveal_shapes():
    """{subject: kind} for every outline reveal_video.py may draw (studio/reveal/shapes.json, less its `drop` list)."""
    try: d = json.load(open(os.path.join(HERE, 'reveal', 'shapes.json')))
    except (OSError, ValueError): return {}
    return {n: v.get('kind', 'country') for n, v in d['shapes'].items() if n not in set(d.get('drop') or ())}


def same_kind(kinds, opts, recent):
    """Rotating subject classes (countries, US states): the still-fresh subjects of the class the page showed last,
    which are kept out too as long as another class has a fresh subject. [] when it has not."""
    last = next((kinds[v] for v in reversed(recent) if v in kinds), None)
    fresh = [o for o in opts if o in kinds and o not in recent]
    if last is None or not any(kinds[o] != last for o in fresh): return []
    return [o for o in fresh if kinds[o] == last]


def freshen(style, menu, kn, recent, learned, r, first=True, odds=None):
    """kn with its subject knob moved off everything the account showed in its recent videos (recent, oldest first:
    the last REPEAT_NIGHTS nights plus tonight). A subject the account showed in the last few days did half the views
    of a fresh one (median 61 vs 119, 2026-11-25). When every subject has been shown, the first video of the night
    takes the one shown longest ago; any further video that night is skipped (None): posting less beats repeating.
    odds: the renderer's own odds (as choose() takes them); the fresh pick starts from them where the learner has no numbers
    yet (2026-12-21: the spirit's deep scripts are drawn 4 : 1 against the light ones, and a forced pick ignored that)."""
    name = SUBJECT.get(style); opts = list(menu.get(name) or [])
    gone = set((learned.get('retired') or {}).get('knob:' + (name or ''), ()))
    opts = [o for o in opts if o not in gone] or opts      # a retired subject is not fresh either
    if not name or len(opts) < 2: return kn
    used = [v for v in recent if v in opts]
    fresh = [o for o in opts if o not in used]
    if not fresh:
        if not first: return None
        last = {v: k for k, v in enumerate(used)}
        fresh = [min(opts, key=lambda o: last.get(o, -1))]
    if kn.get(name) in fresh: return kn
    st, ret = learned.get('stats') or {}, learned.get('retired') or {}
    belief = {**odds_prior((odds or {}).get(name))[0], **(st.get('knob:' + name) or {})}
    return dict(kn, **{name: thompson(fresh, belief, r, ret.get('knob:' + name) or ())})

def math_menu(menu, odds=None):
    """The math style's menu and renderer odds with every live topic of studio/math_topics.py on them. recipes.json
    only learns an option once a video with it is recorded, and nightly forces `topic` from that menu, so a topic
    added to the renderer was never asked for (2026-12-19: 14 six-bar topics; the page's menu had 5)."""
    topics = [t for t in list(menu.get('topic') or []) if t in _mt.TOPICS] + [t for t in _mt.LIVE if t not in (menu.get('topic') or [])]
    return dict(menu, topic=topics), dict(odds or {}, topic={t: float(w) for t, w in _mt.TOPICS.items()})


def spirit_menu(menu, odds=None):
    """The spirit style's menu and renderer odds with every script of studio/spirit/scripts.py on them, weighted by its
    depth (scripts.DEPTH_WEIGHT; weight 0 = not offered): recipes.json only learns a script once a video with it is recorded,
    so the new ones would not be asked for until then (2026-12-21: fourteen big-question scripts)."""
    from spirit import scripts as _ss
    keys = [k for k, w in zip(sorted(_ss.SCRIPTS), _ss.weights()) if w]
    return dict(menu, script=keys), dict(odds or {}, script=dict(zip(keys, map(float, _ss.weights(keys)))))


def own_fresh(menu, kn, entries, learned, r):
    """kn with the math topic's own knob (which number, which curve, which place: math_topics.OWN) moved off the values
    that topic's latest videos on this account used, so the same topic comes back as a different video. Left alone
    when the renderer has not recorded that knob's menu yet (its own seeded draw decides) or it has one option."""
    own = _mt.OWN.get(kn.get('topic')); opts = list(menu.get(own) or []) if own else []
    if len(opts) < 2: return kn
    used = [str((e.get('knobs') or {}).get(own)) for e in entries if e.get('style') == 'math' and (e.get('knobs') or {}).get('topic') == kn.get('topic') and (e.get('knobs') or {}).get(own) is not None]
    used = used[-(len(opts) - 1):]
    fresh = [o for o in opts if o not in used]
    if not fresh or kn.get(own) in fresh: return kn
    return dict(kn, **{own: thompson(fresh, (learned.get('stats') or {}).get('knob:' + own) or {}, r, (learned.get('retired') or {}).get('knob:' + own) or ())})


def offered(rec, style):
    """The style's knob menu cut to what its renderer offers now. recipes.json's `menu` only ever grows, so it kept
    options a renderer had dropped, and freshen could ask for one: knobs.pick ignores a forced value that is not on its
    menu and rolls its own dice. On 2026-11-29 ascii was asked for fireworks (gone since 11-24) and drew court, the
    scene asked for one video earlier, so the account got two courts in one night. What the renderer offers is its
    latest render's menu (`offers`, written as each video is recorded), or for older records the knobs it weights
    (`odds`); an option on neither is out."""
    menu = (rec.get('menu') or {}).get(style) or {}
    now = dict((rec.get('odds') or {}).get(style) or {}, **((rec.get('offers') or {}).get(style) or {}))
    out = {}
    for name, opts in menu.items():
        have = now.get(name)
        out[name] = [o for o in opts if o in have] if have else list(opts)
        if not out[name]: out[name] = list(opts)
    return out


def drew_other(asked, got, sub, recent):
    """Why a rendered video must be dropped, or ''. The renderer records what it drew, which can differ from what was
    asked (an option it no longer has); when what it drew is a subject the account showed in the window or earlier
    tonight (`recent`, the subjects actually drawn), keeping it would post a repeat."""
    if not sub or not asked.get(sub) or not got.get(sub) or str(got[sub]) == str(asked[sub]): return ''
    if str(got[sub]) in [str(v) for v in recent]:
        return 'asked for %s=%s, the renderer drew %s, which the account showed recently' % (sub, asked[sub], got[sub])
    return ''


# 2026-12-19 Dylan: "why aren't all the accounts posting trial reels? the accounts that can". Every target without its
# own `trial:`/`trial_share:` sends about this share of its videos out as trials. A trial only goes out as one on an
# account with accounts.yaml `trial_lane` (now every niche page); where Instagram has not given that page trial reels
# yet, the publisher's refusal path posts it as a normal reel (src/publishers/instagram.py, trial_optional).
DEFAULT_TRIAL_SHARE = 0.3


def lane(t, plan, kn):
    """The trial lane (nightly.yaml `trial:` on a target): `true` sends every video of the target out as a trial reel,
    `{knob: [options]}` only the ones that drew one of those options. A trial reel is shown to people who do not follow
    the account and joins the profile by itself if it does well (accounts.yaml trial_graduation), so an experiment
    costs the page nothing. The mark is the recipe's plan.trial, which src/cli.py `_trial_clips` reads when it posts."""
    want = t.get('trial'); share = t.get('trial_share', 0 if want is False else DEFAULT_TRIAL_SHARE)
    hit = want is True or (isinstance(want, dict) and any((kn or {}).get(k) in v for k, v in want.items()))
    # `trial_share: 0.3` on a proven style: about that share of its videos go out as trials too, to reach people who do not
    # follow the page yet (2026-12-16, Dylan: "occasionally do some of our successful formats ... in front of more people
    # who aren't following yet"). Chosen by the video's own knobs and plan, so it is stable for a video.
    if not hit and share:
        import hashlib
        h = int(hashlib.md5(json.dumps([kn or {}, (plan or {}).get('caption')], sort_keys=True, default=str).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
        hit = h < float(share)
    return dict(plan or {}, trial=True) if hit else plan


def mix_for(mix, k, learned, r, sub=None, recent=(), tonight=()):
    """The knobs the k-th video of tonight (from 0) must take under a target's `mix:` ({knob: {option: videos}}).
    The night's first videos take the listed options in order, so `mix: {scene: {flights: 3, quakes: 1}}` makes
    videos 0-2 flights and video 3 quakes, and any further video is the learner's. An option may name a group,
    'cloud|shadow': 3, and the learner picks within it. Videos the renderer skips are not made up.
    When the mixed knob is the style's subject (`sub`, e.g. tiny_code's program), a group's pick keeps off what the
    account showed recently (`recent`: the window plus tonight) where the group allows, and off tonight's subjects
    whenever it can: a mix of winners must not post the same program twice in a night (2026-12-06)."""
    out = {}
    for knob, counts in (mix or {}).items():
        slots = [str(o) for o, n in (counts or {}).items() for _ in range(int(n))]
        if k < len(slots):
            opts = slots[k].split('|')
            if len(opts) > 1 and sub and str(knob) == sub:
                opts = ([o for o in opts if o not in {str(v) for v in recent}]
                        or [o for o in opts if o not in {str(v) for v in tonight}] or opts)
            out[str(knob)] = opts[0] if len(opts) == 1 else thompson(opts, (learned.get('stats') or {}).get('knob:' + str(knob)) or {}, r)
    return out


def capped(cap, past, tonight):
    """nightly.yaml `cap: {knob: {options: [...], every: N}}` on a target: at most one video in every N on the account
    takes one of `options` (2026-12-07, Dylan: band pieces at most 1 in 4 on ascii.cinema.tty and glitch.archive.exe).
    `past` is the campaign's recorded videos' knobs (oldest first), `tonight` the knobs chosen so far tonight. Returns
    {knob: [options]} that this video must not take (sent to the renderer as CQ_EXCLUDE; knobs.pick draws from the rest)."""
    out = {}
    for knob, c in (cap or {}).items():
        opts = [str(o) for o in (c or {}).get('options') or ()]
        every = max(1, int((c or {}).get('every') or 4))
        seen = [str((k or {}).get(knob)) for k in list(past) + list(tonight)][-(every - 1):] if every > 1 else []
        if every == 1 or any(v in opts for v in seen): out[str(knob)] = opts
    return out


def odds_prior(odds):
    """A renderer's weights for one knob as Thompson's starting belief: three posts' worth, the favourite at 0.8, the
    rest down to 0.2 in proportion; weight 0 is never drawn. Without this the renderer's weights only reached the
    EXPLORE videos and the learner drew from flat odds (2026-11-28: illusions posted 'group' four times in five on
    one early win while its renderer weighted cloud and shadow highest)."""
    top = max([w for w in (odds or {}).values() if w > 0] or [0])
    if not top: return {}, ()
    return {o: [0, 3, 0.2 + 0.6 * w / top] for o, w in odds.items() if w > 0}, tuple(o for o, w in odds.items() if w <= 0)


def choose(style, menu, learned, seed, frozen=None, odds=None):
    """The knobs and settings nightly fixes for one video, and whether it was left to chance. Frozen knobs are fixed either way."""
    r = random.Random(seed * 2654435761 % 2 ** 32)
    if r.random() < EXPLORE: return dict(frozen or {}), {}, 'free'
    st, ret = learned.get('stats') or {}, learned.get('retired') or {}
    kn = {}
    for name, opts in sorted(menu.items()):
        if len(opts) < 2 or name == 'audio': continue          # audio: the vocals experiment, off since 2026-12-26 (old records still list it)
        start, never = odds_prior((odds or {}).get(name))
        # Later beliefs win: renderer odds < hand prior < learned stats. (dict(a, **b, **c) raised on a key in both b and c:
        # ascii's 'clean' layout is in PRIOR and in its renderer odds, and studio died there on 2026-11-29.)
        belief = {**start, **PRIOR.get(style, {}).get(name, {}), **(st.get('knob:' + name) or {})}
        kn[name] = thompson(opts, belief, r, tuple(ret.get('knob:' + name) or ()) + never)
    kn.update(frozen or {})
    env = {}
    if style in _hook.ANGLES:                                   # the opening line: which angle (or none), and flashed or held
        ang = _hook.lead(style, seed) or thompson(sorted(_hook.ANGLES[style]) + ['none'], st.get('hook angle') or {}, r, ret.get('hook angle') or ())
        if ang == 'none': env['CQ_HOOK'] = 'none'
        else: env['CQ_HOOK_ANGLE'] = ang
        env['CQ_HOOK_MODE'] = thompson(['flash', 'hold'], st.get('hook style') or {}, r, ret.get('hook style') or ())
        env['CQ_FACES'] = '1' if thompson(['with', 'without'], st.get('faces') or {}, r, ret.get('faces') or ()) == 'with' else '0'
    elif thompson(['with', 'without'], st.get('opening line') or {}, r, ret.get('opening line') or ()) == 'without':
        env['CQ_HOOK'] = 'none'
    return kn, env, 'learned'

def band_ok(style, sd):
    """The songs `clones` (footage of one of them where every part plays) and `rhymes` (a marked verse, timed) can be made from."""
    keep = sys.argv
    try:
        sys.argv = [keep[0], sd, '1']                        # lofi_video reads the song folder from argv when it is imported: only `find` is used here
        if style == 'rhymes':
            import rhymes_video; return bool(rhymes_video.verses_of(os.path.basename(os.path.normpath(sd))))
        if style == 'bandworlds':
            import bandworlds_video; return bandworlds_video.usable(sd)
        import clones_video; return clones_video.usable(sd)
    except Exception as e:
        print('   %s check failed (%s): offering the song anyway' % (style, e)); return True
    finally: sys.argv = keep


def songcity_ok(sd):
    import songcity_video
    return bool(songcity_video.choose(sd, 40.0))


def breakdown_ok(sd):
    """The breakdown's own test of a song (studio/breakdown_video.py `usable`), asked before the song is offered: the
    renderer exits 3 on a song it cannot take apart and the night's one breakdown is then lost (2026-12-16)."""
    try:
        import breakdown_video
        return breakdown_video.usable(sd)
    except Exception as e:
        print('   breakdown check failed (%s): offering the song anyway' % e); return True


def sides_skins(campaign):
    """The pick-a-side skins that belong to a page: studio/sideskins/<name>.py whose CAMPAIGN is it; the band's page
    also has `sprouts` (the 3D show) where Blender is installed."""
    try:
        import sideskins
        import importlib.util
        can3d = importlib.util.find_spec('bpy') is not None
        own = sorted(n for n, m in sideskins.load().items() if campaign in (getattr(m, 'CAMPAIGNS', None) or (getattr(m, 'CAMPAIGN', None),)) and (can3d or not getattr(m, 'THREE_D', False)))
    except Exception as e:
        print('   sides: the skins could not be loaded (%s)' % e); return []
    if campaign in ('cq_band', 'nick_studio') and importlib.util.find_spec('bpy') is not None: own.append('sprouts')    # the 3D show: the band's page and, since 2026-12-16 (Dylan), the Loose Change
    return own


def sides_ok(sd):
    """The game's own test of a song (studio/sides_video.py `usable`): the drums and the bass both play for a whole game."""
    try:
        import sides_video
        return sides_video.usable(sd)
    except Exception as e:
        print('   sides: could not test %s (%s)' % (sd, e)); return False


def suits(style, lv):
    """Whether a stretch has what a style shows. A drumless spoken intro makes an empty stems view and a still visualiser,
    and it is where a caption about the drums would be a lie."""
    on = {k for k, v in lv.items() if v >= PLAYS}
    if not lv: return True
    if style in ('breakdown', 'sides'): return {'drums', 'bass'} <= on        # it plays each alone: both must be in (the renderer checks again, harder)
    if style in VISUAL: return bool(on & {'drums', 'bass'})
    if style == 'producer': return len(on) >= 3
    return 'vocals' in on

TIGHT = 0.75          # share of lyric videos cut short, hook first; the rest keep the whole stretch so the two can be compared
# Where a picture style's cut starts from before its own posts say otherwise, as pseudo-posts in learn.py's [_, posts, mean]
# shape (like PRIOR): short 3 : tight 2 : full 1. Network-wide, completion was 0.46 under 10 s against 0.17 at 20-35 s
# (2026-11-26 review), so a 6-9 s loop is the default; real results on `knob:cut` replace these, so data can still say otherwise.
CUT_PRIOR = {'short': [0, 3, 0.7], 'tight': [0, 2, 0.5], 'full': [0, 1, 0.3]}

HOOK_W = 0.3     # how much a sung, recurring stretch is preferred (at most 1.3x): what a viewer can search or Shazam
_LINES = {}

def _words(ws):
    import re
    return [w for w in (re.sub(r"[^a-z']", '', str(x).lower()) for x, _ in ws) if w]

def hookiness(song_dir, win, lv=None):
    """0..1: how much of a stretch is the song's hook, so a viewer who wants the song can find it. Its sung lines that come
    back elsewhere in the song (a chorus or refrain: the same words, give or take a word, 8+ s apart; 70%) and whether the
    vocal is really in it (30%). An instrumental, or a song whose lines.json is missing, is 0 everywhere (no preference).
    Shazam matches any unaltered stretch of the master, so this is about the words people remember and type into search."""
    if song_dir not in _LINES:
        try:
            with open(os.path.join(song_dir, 'lines.json')) as fh: lines = json.load(fh)
        except (OSError, ValueError):
            lines = []
        ws = [(_words(w), w[0][1]) for _, w in lines if w]
        def back(i):
            a, t = ws[i]
            return len(a) >= 3 and any(j != i and abs(ws[j][1] - t) > 8 and len(set(a) & set(ws[j][0])) / max(1, len(set(a) | set(ws[j][0]))) >= 0.6 for j in range(len(ws)))
        _LINES[song_dir] = [(t, back(i)) for i, (_, t) in enumerate(ws)]
    rows = [r for t, r in _LINES[song_dir] if win[0] - 0.05 <= t < win[1]]
    if not _LINES[song_dir]: return 0.0
    rep = sum(rows) / len(rows) if rows else 0.0
    voc = 1.0 if rows and (lv is None or playing(lv, win).get('vocals', 1.0) >= PLAYS) else 0.0
    return round(0.7 * rep + 0.3 * voc, 3)

def tighten(song_dir, win, rng, short=False):
    """A 10-20 second (short: 6-9 second) piece of `win` that starts on its strongest line and lasts a whole number of bars, so it
    loops cleanly. A line is strong when it recurs in the song (a hook) and the music under it is loud."""
    import numpy as np, soundfile as sf, re
    try:
        lines = json.load(open(os.path.join(song_dir, 'lines.json'))); song = json.load(open(os.path.join(song_dir, 'song.json')))
    except (OSError, ValueError):
        return win
    key = lambda ws: re.sub(r'[^a-z ]', '', ' '.join(w for w, _ in ws).lower()).strip()
    count = {}
    for _, ws in lines: count[key(ws)] = count.get(key(ws), 0) + 1
    m = next((os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e))), None)
    y, sr = sf.read(m, always_2d=True, dtype='float32') if m else (np.zeros((1, 1)), 1)
    loud = lambda t: float(np.sqrt(np.mean(y[int(t * sr):int((t + 4) * sr)] ** 2))) if m else 0.0
    bar = 4 * 60.0 / (song.get('tempo') or 120.0)
    while bar < 1.5: bar *= 2
    while bar > 4.0: bar /= 2
    t0, t1 = win; opts = []
    for _, ws in lines:
        st = ws[0][1] - 0.06
        if st < t0 - 0.05 or st + (6 if short else 10) > t1: continue
        opts.append((count[key(ws)] + 4 * loud(st), st))
    if not opts: return win
    opts.sort(reverse=True); st = rng.choice(opts[:3])[1]
    want = rng.uniform(6, 9) if short else rng.uniform(10, 20)
    dur = max(bar * round(want / bar), bar * (2 if short else 5))
    while short and dur < 5.5: dur += bar
    while st + dur > t1 + 0.05 and dur - bar >= (5.5 if short else 9.5): dur -= bar
    return (round(max(0.0, st), 2), round(min(t1, st + dur), 2))

def cuts_for(style):
    """The lengths a style's video can have. The picture styles and the band's own footage styles (cutout, lofi) can be a
    6-9 s loop too (2026-11-26 review: on the band account completion was 0.29 under 12 s against 0.16 at 12-20 s, and
    the footage carries without words); the other lyric styles keep the whole stretch or its strongest 10-20 s; the
    WHOLE styles are choreographed in beats and never cut (math and race have their own `beats` knob for this)."""
    if style in WHOLE: return ['full']
    if style in STORY: return ['tight']
    return ['full', 'tight', 'short'] if style in VISUAL or style in FOOTAGE else ['full', 'tight']

def choose_cut(style, how, learned, rng, seed):
    """How much of its stretch one video gets: 'full', 'tight' (10-20 s from its strongest line) or 'short' (a 6-9 s
    loop). Left to chance (`how` 'free') a style that offers short follows CUT_PRIOR's odds and the rest TIGHT; otherwise
    Thompson sampling on the account's own knob:cut results, over CUT_PRIOR where short is offered."""
    gone = (learned.get('retired') or {}).get('knob:cut') or ()
    cuts = [c for c in cuts_for(style) if c not in gone] or cuts_for(style)   # a cut retired in nightly.yaml is out even on a free video
    if len(cuts) == 1: return cuts[0]
    if how == 'free': return rng.choices(cuts, weights=[CUT_PRIOR[c][1] for c in cuts])[0] if 'short' in cuts else ('full' if rng.random() >= TIGHT else 'tight')
    stats = dict(CUT_PRIOR if 'short' in cuts else {}, **((learned.get('stats') or {}).get('knob:cut') or {}))
    return thompson(cuts, stats, random.Random(seed + 1), (learned.get('retired') or {}).get('knob:cut') or ())

SET = dict(x.split('=', 1) for x in a.set.replace(' ', '').split(',') if '=' in x)
SKIP = 3              # a renderer's exit code for "no video in this stretch" (studio/physics_video.py)
SOLO = {k: '1' for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS', 'OPENCV_FOR_THREADS_NUM')}

# Every video keeps the song's vocal. 2026-12-18 to 12-26 a target could ask for `audio: instrumental` and one of its videos
# in four lost the vocal after the render; Dylan, 2026-12-26: "I think we honestly just turn that off". It is gone, for new
# targets too (tests/test_vocals_stay.py). What still has none: stare and afterglow, whose own mix is the format, and the
# three songs without a vocal. Styles that speak over the music, in their own mix:
SPEAKS = {'townlaw', 'tripintro', 'lowpoly', 'zd', 'blox', 'mind', 'spirit', 'turn'}   # mind: its narrated half (knob voice); spirit: every line voiced
# 2026-12-19: styles that make their own sound, whatever their target says. stare is ALWAYS instrumental (its renderer
# mixes the stems itself, drums held low until the switch: the page's stare winner sat on a calm continuous sound, its
# losers had a rap vocal under "hold still").
OWN_SOUND = {'penletter', 'skit', 'bandtake', 'receipt', 'touch', 'stare', 'lyricworld', 'kickgame', 'timing', 'punch_her', 'punch_him', 'punch_date', 'punch_college'}   # kickgame: its mix is the game (muffled between kicks)   # lyricworld (2026-12-19): the words on screen are the sung ones, so the vocal always stays in
# Styles whose on-screen wording turns with each video instead of being learned: the renderer gets CQ_TURN (how many
# videos of the style the account has made, tonight's included) and takes the next line of its bank, so a headline
# comes round again only after every other one has been out (hue's question and payoff, stare's instruction).
TURNS = {'hue', 'stare'}


def turn_env(style, made, tonight):
    """{'CQ_TURN': n} for a style whose lines turn: n counts the account's videos of the style so far."""
    return {'CQ_TURN': str(int(made) + int(tonight))} if style in TURNS else {}


# Styles that already put the song on screen at the end (or all through): end_credit leaves them alone.
# stare (2026-12-19): the card's band (y 36-56 %) would sit on the dot for the last 2.2 s, right where the afterimage is.
# 2026-12-21: illusion, measure and satisfy too. The band crossed the turning shape, the measured answer or the healed dish for
# the whole last act (a third of a 5.9 s walker), and it broke their seamless loops; all three already name the song at the foot.
OWN_CREDIT = {'arcade3d', 'townlaw', 'drops', 'spots', 'paper', 'seek', 'unsent_her', 'unsent_him', 'unsent_date', 'unsent_college', 'edit_her', 'edit_him', 'edit_date', 'edit_college', 'bytes', 'under', 'people', 'corner', 'claw', 'nycdata', 'slice', 'penletter', 'bytes', 'places', 'crowd', 'surround', 'drain', 'sign_her', 'sign_him', 'sign_date', 'sign_college', 'nyclight', 'unmosh', 'sinksort', 'downhill', 'dominoes', 'fits', 'timing', 'marblerace', 'mazerun', 'duel', 'track', 'race', 'race2', 'tests8', 'oddone', 'flight', 'defrag', 'brick', 'harmo', 'onenight', 'boss', 'touch', 'illusion', 'measure', 'satisfy', 'cane', 'hollow', 'spinodd', 'punch_her', 'punch_him', 'punch_date', 'punch_college', 'spirit', 'holo', 'kickgame', 'memorytake', 'mind', 'fight', 'lyricworld', 'onetake', 'notes', 'notes_her', 'notes_him', 'notes_date', 'notes_college', 'blox', 'feel', 'bassspot', 'memory', 'lowpoly', 'cs', 'breakdown', 'cutout', 'lyric', 'type', 'mv', 'stare', 'hue', 'artplay', 'math', 'spot', 'zoom', 'detail', 'math3d', 'pentip', 'portrait', 'bandtake', 'receipt', 'skit'}   # hue (Dylan 2026-12-19): the card covered its payoff   # notes pages (Dylan 2026-12-19): no song card at the end, "too much ... doesn't look like the actual content"


# 2026-12-22, read off the published videos: the band also sat on stopit's red outline (the thing you pause on), the full vessel of the
# pour, the last combed pattern of a sand dish and the finished picture of tinycode. All of these can name the song themselves (the
# `credit` knob, studio/credit.py), and the caption and first comment always do.
OWN_CREDIT |= {'stopit', 'physics', 'fluid', 'sandart', 'ebru', 'turing', 'tinycode', 'depth', 'angle', 'lift', 'ghost', 'glitch', 'sides'}      # glitch and sides 2026-12-22: over the melt, and over "did the dog stop?", the question the whole game ends on
OWN_CREDIT |= {'cover_ascii'}      # 2026-12-28 (reviews/2026-12-26-slowing-pages): the big end title, 12 of 28 past 800 with it, 22 of 27 without; the status line names the song
OWN_CREDIT |= {'held'}; OWN_SOUND |= {'held', 'spots'}; SUBJECT.update(held='night')      # 2026-12-22: it stops the song itself, so its sound is never swapped
WHOLE |= {'accel', 'unhear'}; OWN_CREDIT |= {'accel', 'unhear'}; OWN_SOUND |= {'accel', 'unhear'}; SUBJECT.update(accel='route', unhear='line')      # 2026-12-24, sonic.dancer: the sound is the trick, never swapped, cut or carded
WHOLE |= {'jump'}; OWN_CREDIT |= {'jump'}; SUBJECT.update(jump='start')      # 2026-12-23, retro.vibes.arcade: every landing is on a beat (studio/jump_video.py)


REAL = ('phonebook', 'boarding', 'crossing', 'checkout', 'socks', 'bulbs'); FILMS = {'phonebook': ('half', 'guess'), 'boarding': ('any', 'window'), 'crossing': ('ring', 'none'), 'checkout': ('one', 'short', 'items'), 'socks': ('colour', 'table'), 'bulbs': ('half', 'eight'), 'toys': ('water', 'bands', 'marble')}; WHOLE |= {*REAL}; OWN_CREDIT |= {*REAL}; SUBJECT.update(phonebook='winner', boarding='winner', crossing='winner', checkout='winner', socks='winner', bulbs='winner')      # 2026-12-27, algorithm.races
CLEAN = ('vacuum', 'mower', 'plow', 'poolbot', 'sweeper', 'windows', 'harvest'); WHOLE |= {*CLEAN, 'league'}; OWN_CREDIT |= {*CLEAN, 'league'}; SUBJECT.update(mower='room', plow='room', poolbot='room', sweeper='room', windows='room', harvest='room')      # 2026-12-24, algorithm.races: the clean-up races; who races in the room is studio/cleanrooms.py fresh()
WHOLE |= {'stunt'}; OWN_CREDIT |= {'stunt'}; SUBJECT.update(stunt='stunt')      # 2026-12-24, ascii.cinema.tty (studio/stunt_video.py): planned in whole bars to the song's drop
OWN_CREDIT |= {'mazedash'}; SUBJECT['mazedash'] = 'winner'      # 2026-12-23: another rule wins every night
OWN_CREDIT |= {'insides'}; OWN_SOUND |= {'insides'}; SUBJECT.update(insides='story')      # 2026-12-22: the march is part of its sound, so the sound is never swapped
WHOLE |= {'gears', 'artstory'}; OWN_CREDIT |= {'gears', 'artstory'}; SUBJECT.update(gears='gear', artstory='work')      # 2026-12-27: both pick their own stretch (pens_video.drop_of)
WHOLE |= {'pens'}; OWN_CREDIT |= {'pens'}; SUBJECT.update(pens='start')      # 2026-12-27: it picks its own stretch, ends on the song's step up, credit on screen
VISUAL['walkin'] = 'walkin_video.py'; WHOLE |= {'walkin'}; OWN_CREDIT |= {'walkin'}; OWN_SOUND |= {'walkin'}; SUBJECT.update(walkin='painting')      # 2026-12-25, zoom.into.art: into a painting and through its shut door; the sound opens with the door, so it is never swapped
WHOLE |= {'inside'}; OWN_CREDIT |= {'inside'}; SUBJECT.update(inside='route')      # 2026-12-23, nostalgia.hub.vhs: every way through is on a beat, its last frame is its first (studio/inside_video.py)
WHOLE |= {'clones', 'rhymes', 'gags'}; OWN_CREDIT |= {'clones', 'rhymes', 'gags'}; SUBJECT.update(clones='ask', rhymes='verse')      # 2026-12-22, close__quarters (studio/clones_video.py, rhymes_video.py)
WHOLE |= {'clones', 'rhymes', 'gags', 'lyricmat'}; OWN_CREDIT |= {'clones', 'rhymes', 'gags', 'lyricmat'}; SUBJECT.update(clones='ask', rhymes='verse')      # 2026-12-22, close__quarters (studio/clones_video.py, rhymes_video.py)
WHOLE |= {'bandworlds'}; OWN_CREDIT |= {'bandworlds'}; SUBJECT.update(bandworlds='opens')      # 2026-12-23, close__quarters: whole bars, its last one turns back into frame 0
WHOLE |= {'songcity'}; OWN_CREDIT |= {'songcity'}; OWN_SOUND |= {'songcity'}; SUBJECT.update(songcity='sky')      # 2026-12-22, dylancantor23: its parts come in on bar lines, its sound is stems and master
WHOLE |= {'finespin', 'stillswim'}; OWN_CREDIT |= {'finespin', 'stillswim'}; SUBJECT.update(finespin='thing', stillswim='shoal')      # 2026-12-26, planned in whole bars
WHOLE |= {'freeze'}; OWN_CREDIT |= {'freeze'}; SUBJECT.update(freeze='form')      # 2026-12-23, planned in whole beats to the song's drop (studio/spheres/drop.py)
WHOLE |= {'shadowplay', 'mirrorshape'}; OWN_CREDIT |= {'shadowplay', 'mirrorshape'}; SUBJECT.update(shadowplay='toy', mirrorshape='pair')      # 2026-12-24, planned in whole beats to the song's drop (studio/spheres/drop.py)
WHOLE |= {'afterglow'}; OWN_CREDIT |= {'afterglow'}; OWN_SOUND |= {'afterglow'}; SUBJECT.update(afterglow='place')      # 2026-12-24, whole beats to the song's drop; its sound is stare's own mix (no vocal, the drums held until the drop)
WHOLE |= {'remade', 'toys'}; OWN_CREDIT |= {'remade', 'toys'}; SUBJECT.update(remade='game', toys='toy')      # 2026-12-27; both run to their song's own drop (ring_video.DROPS), whatever stretch they are given
WHOLE |= {'corners'}; OWN_CREDIT |= {'corners'}; SUBJECT.update(corners='look')      # 2026-12-29; it runs to its song's own drop too
WHOLE |= {'ring', 'restore', 'crush'}; OWN_CREDIT |= {'ring', 'restore', 'crush'}; SUBJECT.update(ring='thing', restore='work', crush='palette')      # 2026-12-27; ring runs to its song's own drop (ring_video.DROPS), whatever stretch it is given
VISUAL['escape'] = 'escape_video.py'; WHOLE |= {'escape'}; OWN_CREDIT |= {'escape'}; SUBJECT.update(escape='ink')      # physics.bounce.lab, live 2026-12-28: one ball among some 1,800 rings, and the song is locked in with it
WHOLE |= {'burst'}; OWN_CREDIT |= {'burst'}; SUBJECT.update(burst='balls')      # 2026-12-23, planned in whole beats to the song's drop (studio/spheres/drop.py)
WHOLE |= {'medium'}; OWN_CREDIT |= {'medium'}; SUBJECT.update(medium='scene')      # 2026-12-23, planned in whole beats to the song's drop; the last frames run into the first
WHOLE |= {'missed'}; OWN_CREDIT |= {'missed'}; OWN_SOUND |= {'missed'}; SUBJECT.update(missed='act')      # 2026-12-24, 8bit.tests: whole bars; its drums version makes its own sound
VISUAL['madeof'] = 'madeof_video.py'; WHOLE |= {'madeof'}; OWN_CREDIT |= {'madeof'}; SUBJECT.update(madeof='work')      # 2026-12-24, zoom.into.art (paused until Dylan has seen the sample): a famous picture poured into jars by colour, whole again on the drop
WHOLE |= {'oddscene', 'playtest'}; OWN_CREDIT |= {'oddscene', 'playtest'}; SUBJECT.update(oddscene='scene', playtest='test')      # 2026-12-27, 8bit.tests: whole bars, everything lands on the beat grid
WHOLE |= {'follow'}; OWN_CREDIT |= {'follow'}; OWN_SOUND |= {'follow'}; SUBJECT.update(follow='thing')      # 2026-12-24, 8bit.tests: whole bars; the gulp and the burps are in its mix
OWN_CREDIT |= {'carts'}; OWN_SOUND |= {'carts'}; SUBJECT.update(carts='play')      # 2026-12-23: the game's own small sounds are in its mix
OWN_CREDIT |= {'turn'}; SUBJECT.update(turn='script')      # 2026-12-23, studio/turn_video.py
WHOLE |= {'rise', 'pangea'}; OWN_CREDIT |= {'rise', 'pangea'}; OWN_SOUND |= {'rise', 'pangea'}; SUBJECT.update(rise='film', pangea='film')
WHOLE |= {'journeys'}; OWN_CREDIT |= {'journeys'}; OWN_SOUND |= {'journeys'}; SUBJECT.update(journeys='topic')
OWN_CREDIT |= {'tale'}; SUBJECT.update(tale='story'); SPEAKS |= {'tale'}      # 2026-12-23, studio/tale_video.py
END_CARD_MIN = 9.0     # seconds: on a 6-9 s loop the card's 2.2 s was up to a third of the video (4 until 2026-12-21)


def end_credit(out, song_dir, seed, forced=None):
    """2026-12-19 Dylan: "for all of these accounts we should experiment with putting on screen at the end the song name".
    Knob `endcard` (on | off, even odds until learn.py has numbers): the last 2.2 s carry the song title, big, and
    "Close Quarters · EDUCATION" under it, faded in over a dark band. Burned in with ffmpeg after the render."""
    import random as _r, tempfile as _tf
    pick = (forced or {}).get('endcard') or _r.Random('endcard:%s' % seed).choice(['on', 'off'])
    meta = out[:-4] + '.json'; done = False
    try:
        if os.path.exists(meta) and json.load(open(meta)).get('own_credit'): return     # the video credits the song all through and ends on a frame to keep clean (reveal, long)
    except (ValueError, OSError): pass
    if pick == 'on':
        try:
            song = json.load(open(os.path.join(song_dir, 'song.json')))
            d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout or 0)
            if d >= END_CARD_MIN:
                fd, t1 = _tf.mkstemp(suffix='.txt'); os.write(fd, song.get('title', '').encode()); os.close(fd)
                fd, t2 = _tf.mkstemp(suffix='.txt'); os.write(fd, ('%s \u00b7 EDUCATION' % song.get('artist', 'Close Quarters')).encode('utf-8')); os.close(fd)
                fd, t3 = _tf.mkstemp(suffix='.txt'); os.write(fd, b'SONG'); os.close(fd)
                fb = os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'); fm = os.path.join(REPO, 'fonts', 'JetBrainsMono-Bold.ttf')
                from PIL import ImageFont as _IF
                fs = 0.05                                         # the title's height, a share of the frame's: a long one shrinks until it fits ("Won't Be the Same Again" ran off both sides until 2026-12-21)
                while fs > 0.02 and _IF.truetype(fb, max(1, int(1920 * fs))).getlength(song.get('title', '')) > 940: fs -= 0.002
                st = d - 2.2; a = "alpha='min(1,max(0,(t-%.2f)/0.3))'" % st
                vf = ("drawbox=x=0:y=ih*0.36:w=iw:h=ih*0.2:color=black@0.55:t=fill:enable='gte(t,%.2f)',"
                      "drawtext=fontfile=%s:textfile=%s:fontcolor=0xb8bcc8:fontsize=h*0.022:x=(w-tw)/2:y=h*0.385:%s,"
                      "drawtext=fontfile=%s:textfile=%s:fontcolor=white:fontsize=h*%.3f:x=(w-tw)/2:y=h*0.42:%s,"
                      "drawtext=fontfile=%s:textfile=%s:fontcolor=0xffd84a:fontsize=h*0.022:x=(w-tw)/2:y=h*0.505:%s"
                      ) % (st, fm, t3, a, fb, t1, fs, a, fm, t2, a)
                tmp = out[:-4] + '.card.mp4'
                r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-vf', vf, '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '16'), '-preset', 'medium',
                                    '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', tmp], capture_output=True, text=True)
                for f in (t1, t2, t3): os.remove(f)
                if r.returncode == 0 and os.path.exists(tmp): os.replace(tmp, out); done = True
                else: print('   end card failed: ' + r.stderr.strip()[-300:], flush=True)
        except (OSError, ValueError) as exc: print('   end card failed: %s' % exc, flush=True)
    if os.path.exists(meta):
        try:
            m = json.load(open(meta)); m.setdefault('knobs', {})['endcard'] = 'on' if done else 'off'
            m.setdefault('menu', {})['endcard'] = ['on', 'off']
            json.dump(m, open(meta, 'w'), ensure_ascii=False)
        except (ValueError, OSError): pass


_STARTED = __import__('time').time()


def past_budget():
    """Whether the run has used its time (CQ_BUDGET_MIN minutes, 0 or unset: no limit)."""
    budget = float(os.environ.get('CQ_BUDGET_MIN') or 0)
    return bool(budget) and (__import__('time').time() - _STARTED) / 60.0 > budget


def render(job, solo=False):
    song_dir, style, seed, out, (t0, t1) = job[:5]
    # 2026-12-19: the 12-18 night ran into the job's time limit (210 min) and was cancelled mid-render. Past the budget
    # (CQ_BUDGET_MIN, set by studio.yml under its timeout) a render is skipped, so the run ends on its own and every
    # finished video is recorded and ingested; the skipped ones come back the next night.
    if past_budget():
        print('   skip %s: past the night\'s %s-minute budget' % (os.path.basename(out), os.environ.get('CQ_BUDGET_MIN')), flush=True); return None
    # Moving colour fields fall apart into blocks at a low bitrate, and Instagram re-encodes whatever it is given. The cap
    # was 6M (4M for the flat styles) until 2026-12-25, when Dylan saw our busy videos "a little more pixely" than others':
    # quality now sets the size and the cap only stops a runaway, lower for a long video so it stays under the
    # 100 MB a post may weigh. The post step passes the file through untouched when it can (src/render.py).
    crf, most = ('17', 20) if style in VISUAL else ('18', 14)
    most = max(6, min(most, int(92 * 8 / max(1.0, float(t1) - float(t0)))))
    cap, buf = '%dM' % most, '%dM' % (2 * most)
    env = dict(os.environ, PYTHONFAULTHANDLER='1', CQ_WINDOW='%s,%s' % (t0, t1), CQ_CRF=os.environ.get('CQ_CRF', crf), CQ_PRESET=os.environ.get('CQ_PRESET', 'medium'),
               CQ_MAXRATE=os.environ.get('CQ_MAXRATE', cap), CQ_BUFSIZE=os.environ.get('CQ_BUFSIZE', buf))
    if len(job) > 6 and not job[6]: env['CQ_LYRICS'] = 'none'
    kn, extra = job[5]
    env.update(extra)
    if kn: env['CQ_KNOBS'] = json.dumps(kn)
    card = _songcard.pick(env, style, seed, kn); quality = (env['CQ_CRF'], env['CQ_MAXRATE'], env['CQ_BUFSIZE'], env['CQ_PRESET'])      # the small card at the end (studio/songcard.py; off until nightly.yaml `songcard: live`)
    if card == 'on': env.update(_songcard.FIRST_PASS, CQ_SONGCARD='on')
    if solo: env.update(SOLO)
    own = VISUAL.get(style) or LYRIC.get(style)
    cmd = [sys.executable, os.path.join(HERE, own), song_dir, str(seed), out] if own else [sys.executable, os.path.join(HERE, 'lyric_video.py'), song_dir, style, str(seed), out]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True); ok = r.returncode == 0 and os.path.exists(out)
    if r.returncode == SKIP:                       # the renderer judged the stretch unusable (a ball with nothing to hit): not a failure
        print('skip ' + os.path.basename(out) + '  ' + (r.stdout.strip().splitlines() or [''])[-1], flush=True); return None
    if os.path.exists(out[:-4] + '.wav'): os.remove(out[:-4] + '.wav')
    carded = bool(ok) and _songcard.finish(out, song_dir, style, card, quality)
    if ok and style not in OWN_CREDIT and not carded: end_credit(out, song_dir, seed, kn)      # never the band and the card both
    sig = {-9: 'killed: out of memory?', -11: 'crashed: segmentation fault', -6: 'aborted'}.get(r.returncode, 'signal %d' % -r.returncode if r.returncode < 0 else '')
    why = '' if ok else '\n   exit %s%s  knobs %s %s\n%s' % (r.returncode, ' (%s)' % sig if sig else '', json.dumps(kn), json.dumps(extra), (r.stderr.strip()[:2000] if r.returncode < 0 else (r.stderr.strip() or r.stdout.strip())[-600:]))
    print(('ok   ' if ok else 'FAIL ') + os.path.basename(out) + why, flush=True)
    return ok

# librosa's compiled helpers are cached on disk the first time they run. Four renders starting together each wrote
# that cache at once and left it broken: every later render then died with a segmentation fault in peak_pick, alone
# or not (2026-11-23, the first run that began with four such renders). So it is built once here, by one process,
# in a folder of this run's own, before anything renders.
os.environ.setdefault('NUMBA_CACHE_DIR', os.path.join(tempfile.gettempdir(), 'cq-numba-%d' % os.getpid()))
warm = ("import numpy as np, librosa; y = np.random.default_rng(0).standard_normal(22050 * 4).astype('float32'); "
        "e = librosa.onset.onset_strength(y=y, sr=22050); librosa.util.peak_pick(e, pre_max=3, post_max=3, pre_avg=5, post_avg=5, delta=0.1, wait=5); "
        "librosa.onset.onset_detect(y=y, sr=22050); librosa.beat.beat_track(y=y, sr=22050); librosa.effects.hpss(y)")
r = subprocess.run([sys.executable, '-c', warm], capture_output=True, text=True)
if r.returncode: print('warm-up failed (%s): %s' % (r.returncode, r.stderr.strip()[-300:]), flush=True)

# The two ASCII pages (ascii.terminal.dreams / cover_ascii and ascii.cinema.tty / cover) draw cover scenes from one
# shared pool and each used to freshen only against its own history, so the same scene (lighthouse, record, station,
# rally, dragon) landed on both the same day (2026-12-13 review). Scene-freshness now crosses the two accounts: each
# page's `recent` (what freshen avoids) and `drawn` (what drew_other drops) include the scenes the other showed today
# and the day before. Targets render in nightly.yaml order, so the page that runs second avoids the first's picks of the
# same night; back=1 covers the adjacent day both ways.
SCENE_SIBLINGS = {'ascii_art': ['ascii_cinema'], 'ascii_cinema': ['ascii_art']}


def sibling_scenes(camp, today, back=1):
    """`scene` values a linked page recorded today or within `back` days, so the two ASCII pages never share a scene then."""
    base = datetime.date.fromisoformat(today)
    days = {(base - datetime.timedelta(days=d)).isoformat() for d in range(0, back + 1)}
    out = []
    for sib in SCENE_SIBLINGS.get(camp, ()):
        p = os.path.join(REPO, 'campaigns', sib, 'recipes.json')
        if not os.path.exists(p): continue
        try: night = json.load(open(p)).get('nightly', [])
        except Exception: continue
        out += [(e.get('knobs') or {}).get('scene') for e in night if e.get('date') in days]
    return [s for s in out if s]


def rate_wait(now=None, fetch=None, sleep=None):
    """After a failed ingest: if the repo's GitHub API hour is spent, sleep until it resets and return True (try again).
    2026-12-19: the night's studio ran the hour dry at 09:46 UTC and every ingest after it failed on "rate limit
    exhausted", so petri_dish, illusions, ascii_art, nick_studio and toon_edits rendered and recorded their videos and
    then lost them with the runner (digital.petri.dish, the network's best page, had 1 post left for the day). A render
    is worth an hour's wait. Waits only while the run has the time: never past CQ_BUDGET_MIN + 30 min (studio.yml's
    timeout is 330 at budget 285, leaving room for "Record what was made"). /rate_limit itself costs no quota."""
    import time
    now = now or time.time()
    try:
        if fetch is None:
            import requests
            tok = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or ''
            fetch = lambda: requests.get('https://api.github.com/rate_limit', timeout=20,
                                         headers={'Authorization': 'Bearer ' + tok} if tok else {}).json()
        core = (fetch().get('resources') or {}).get('core') or {}
        if int(core.get('remaining', 1)) > 0: return False      # not the rate limit: a real failure
        wait = max(0.0, float(core.get('reset', now)) - now) + 20
    except Exception as e:
        print('rate_wait: could not read the rate limit (%s)' % e, flush=True); return False
    budget = float(os.environ.get('CQ_BUDGET_MIN') or 0)
    if budget and (now + wait - _STARTED) / 60.0 > budget + 30:
        print('rate_wait: the GitHub hour resets in %d min, past this run\'s time; not waiting' % (wait // 60), flush=True)
        return False
    print('rate_wait: GitHub API hour spent; waiting %d min for the reset, then ingesting again' % (wait // 60 + 1), flush=True)
    (sleep or time.sleep)(wait)
    return True


def prove_clip(camp, style, folder, done, rec):
    """--proof: what this target made goes through ingest's own checks (length, size, streams, the next free name) and stays
    here. The recipes it would have written go to work/proof/, never to the campaign."""
    global failed
    mine = [e for e in rec.get('nightly', []) if e.get('date') == today and e.get('style') == style and os.path.exists(os.path.join(REPO, 'inbox', folder.get(e['creative'], '%s-%s' % (camp, e['creative'])), 'hooks', e['file']))]
    for cr in sorted(done):
        r = subprocess.run([sys.executable, '-m', 'src.cli', 'ingest', '--campaign', camp, '--creative', cr, '--dry-run'], cwd=REPO)
        if r.returncode: failed = True; print('::error::ingest would refuse %s / %s / %s' % (camp, cr, style), flush=True)
    os.makedirs(os.path.join(REPO, 'work', 'proof'), exist_ok=True)
    with open(os.path.join(REPO, 'work', 'proof', '%s-%s.json' % (camp, style)), 'w') as fh: json.dump(mine, fh, indent=1, ensure_ascii=False)
    if not mine: failed = True; print('::error::proof: %s / %s made no video' % (camp, style), flush=True)
    else: print('PROVEN %s / %s: %s' % (camp, style, ', '.join(e['file'] for e in mine)), flush=True)


REFILL = 2            # other stretches tried when a renderer refuses the one it was given (exit SKIP)
NO_REFILL = set(PUNCH) | {'postcard', 'penletter', 'gags', 'paper', 'lyricmat'}   # what they show is planned for the one stretch (a song's own line, tonight's lead moment)


def spares(cands, picked, refused):
    """Tonight's unused stretches, best first, the songs whose stretch was just refused last."""
    return sorted([c for c in cands if c not in picked], key=lambda c: c[0] in refused)


def refill(skipped, cands, picked, make, attempt, tries=REFILL):
    """A second chance for each skipped video, on another stretch. 2026-12-22: a renderer that said "not in this stretch"
    (8 snares to play, only 1 visible change) cost its page the video, though 40 other stretches were waiting: 8bit.tests,
    zoom.into.art and glitch.archive each came up short, night after night. make(k, cand) -> (job, meta) for slot k;
    attempt(job) -> True / False / None. Returns {slot: (job, meta, ok)} for the slots that got a video or a crash."""
    out, picked, refused = {}, list(picked), {picked[k][0] for k in skipped if k < len(picked)}
    for k in skipped:
        for _ in range(tries):
            left = spares(cands, picked, refused)
            if not left: return out
            c = left[0]; picked.append(c); job, meta = make(k, c)
            print('   instead: %s' % os.path.basename(job[3]), flush=True)
            ok = attempt(job)
            if ok is not None: out[k] = (job, meta, ok); break
            refused.add(c[0])
    return out


def push_recipes(camp, style, run=None, tries=4):
    """Commit this campaign's recipes.json and push it now, not when the whole night is over (CQ_PUSH_RECIPES=1, studio.yml).
    The clips are in the library the moment they are ingested, and the 08:30 render starts while the nightly is still going
    (until 11:06 on 12-22). It picked clips no recipe described yet: 20 of the 33 videos rendered at 09:33 that day had no style on record, so
    their style's reserved slot stayed empty and they got the page's general caption. It also keeps what was made when a
    run is cancelled. Never stops the night: a push that fails is left for the next one, and for the job's last step."""
    if os.environ.get('CQ_PUSH_RECIPES') != '1': return False
    # The commit is built beside the checkout (its own index, main's tree with this one file changed) and never touches the working tree:
    # a `rebase --autostash` here left conflict markers in studio/weights.json, which was then committed, and every later push of the run
    # failed (2026-12-23). The run's own HEAD stays where it was; the job's last step brings the rest.
    path = 'campaigns/%s/recipes.json' % camp
    idx = os.path.join(__import__('tempfile').gettempdir(), 'cq_push_%s_%d.index' % (camp, os.getpid()))
    env = dict(os.environ, GIT_INDEX_FILE=idx, GIT_AUTHOR_NAME='ugc-factory', GIT_COMMITTER_NAME='ugc-factory',
               GIT_AUTHOR_EMAIL='ugc-factory@users.noreply.github.com', GIT_COMMITTER_EMAIL='ugc-factory@users.noreply.github.com')
    def git(*args, timeout=90):
        try: r = (run or subprocess.run)(['git', *args], cwd=REPO, capture_output=True, text=True, timeout=timeout, env=env)
        except subprocess.TimeoutExpired: return None
        return (r.stdout or '').strip() or 'ok' if r.returncode == 0 else None
    with open(os.path.join(REPO, path), encoding='utf-8') as f: json.load(f)          # never push a broken file
    for k in range(tries):
        # the branch by name, no tags: a bare fetch on the job's shallow checkout takes minutes (docs/brain/traps.md 2026-12-20)
        if git('fetch', '-q', '--no-tags', 'origin', '+refs/heads/main:refs/remotes/origin/main') and git('read-tree', 'refs/remotes/origin/main'):
            blob = git('hash-object', '-w', '--', path)
            tree = blob and git('update-index', '--add', '--cacheinfo', '100644,%s,%s' % (blob, path)) and git('write-tree')
            if tree and tree == git('rev-parse', 'refs/remotes/origin/main^{tree}'): return True          # main has it already
            new = tree and git('commit-tree', tree, '-p', 'refs/remotes/origin/main', '-m', 'studio: %s %s [skip ci]' % (camp, style))
            if new and git('push', '-q', 'origin', '%s:refs/heads/main' % new): return True
        if k < tries - 1: __import__('time').sleep(3 * (k + 1))
    print('::warning::%s recipes not pushed yet; the next push takes them along' % camp, flush=True)
    return False


PLANNED = {}      # campaign -> tonight_counts, worked out when its first target runs


def page_plan(camp):
    """tonight_counts from the page's own files."""
    def read(name, empty, folder=os.path.join('campaigns', camp)):
        p = os.path.join(REPO, folder, name)
        if not os.path.exists(p): return empty
        with open(p, encoding='utf-8') as fh: return json.load(fh)
    with open(os.path.join(REPO, 'campaigns', camp, 'config.yaml'), encoding='utf-8') as fh: quota = ((yaml.safe_load(fh) or {}).get('selection') or {}).get('style_quota') or {}
    return tonight_counts([t for t in cfg['targets'] if t['campaign'] == camp], read('recipes.json', {}), read('history.json', {}).get('entries') or [], [p for p in read('data.json', {}, 'cqdash').get('posts') or [] if p.get('campaign') == camp], LEARNED.get(camp) or {}, today, quota)


def run_target(t):
    """Render one nightly.yaml target's videos and ingest them into their libraries."""
    global failed
    camp, style = t['campaign'], t['style']
    if a.only and a.only != camp: return
    if PROOF and style not in PROOF: return
    if not PROOF and t.get('paused') and (a.only != camp or camp in set(cfg.get('own_runner') or [])):   # own-runner nights pass --only too (2026-12-20: they rendered paused targets)
        print('skip', camp, style, '(paused)'); return
    if not PROOF and not a.only and camp in set(cfg.get('own_runner') or []):          # 2026-12-20: the heavy 3D pages render on their own runners
        print('skip', camp, '(own runner: publish.yml starts studio.yml with campaign=%s at 06:45)' % camp); return
    cdir = os.path.join(REPO, 'campaigns', camp)
    if not os.path.exists(os.path.join(cdir, 'config.yaml')): print('skip', camp, '(no such campaign)'); return
    if not PROOF and not a.count and camp not in PLANNED:      # the page's styles share out tonight's videos once, before any is made
        try: PLANNED[camp] = page_plan(camp)
        except Exception as e: PLANNED[camp] = {'counts': {}}; print('::warning::%s: no variety plan (%s: %s); per_night as written' % (camp, type(e).__name__, e), flush=True)
    if not PROOF and not a.count and PLANNED[camp]['counts'].get(style, t['per_night']) != t['per_night']:
        print('%s %s: %d tonight, not %d (variety: src/variety.py spread)' % (camp, style, PLANNED[camp]['counts'][style], t['per_night']), flush=True); t = dict(t, per_night=PLANNED[camp]['counts'][style])
    ccfg = yaml.safe_load(open(os.path.join(cdir, 'config.yaml'))).get('creatives') or []
    creatives = {c['name'] for c in ccfg}
    # The drop folder `ugc ingest` reads for a creative is its library's name without "assets-"
    # (src/config.py creative_library_key): a fresh library (-v2) has a fresh folder.
    folder = {c['name']: (c.get('assets_release') or '').removeprefix('assets-') or '%s-%s' % (camp, c['name']) for c in ccfg}
    recp = os.path.join(cdir, 'recipes.json'); rec = json.load(open(recp)) if os.path.exists(recp) else {'clips': {}}
    if (PLANNED.get(camp) or {}).get('allowed'): rec['variety'] = dict(date=today, allowed=PLANNED[camp]['allowed'], subjects=PLANNED[camp]['subjects'], extra=PLANNED[camp]['extra'], winners=PLANNED[camp]['winners'])      # booking spreads the day's slots by the same numbers (src/cli.py _varied_quota)
    if 'archive' in rec and not rec.get('since'):         # the libraries were started afresh: posts queued from now on are from the new ones
        rec['since'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    league = None
    if style == 'league' and not PROOF:                    # one race at a time: the next is not made before the last was posted (studio/vacuumleague.py)
        import vacuumleague as _vl
        league = _vl.coming(_vl.sync(REPO, camp, rec.get('nightly', [])))
        if league is None: print('   league: the last race is not posted yet, so no new one tonight', flush=True); return
        t = dict(t, per_night=1)
    made = [v for c in rec.get('clips', {}).values() if isinstance(c, dict) for v in c.values() if isinstance(v, dict) and 'seed' in v] + rec.get('nightly', [])
    seeds = {m['seed'] for m in made}; uses = {}
    for m in made: uses[(m.get('song'), m.get('section'))] = uses.get((m.get('song'), m.get('section')), 0) + 1
    if t.get('stands_in_for') == 'gags' and any(gags_ok(s, rec.get('nightly', [])) for s in os.listdir(os.path.join(HERE, 'songs')) if s.replace('-', '_') in creatives):
        print('skip', camp, style, '(a hand-made film is left for tomorrow)'); return
    cands = []; LV = {}; HOOK = {}
    for slug in sorted(os.listdir(os.path.join(HERE, 'songs'))):
        sd = os.path.join(HERE, 'songs', slug); cr = slug.replace('-', '_')
        if cr not in creatives or not os.path.exists(os.path.join(sd, 'song.json')): continue
        song = json.load(open(os.path.join(sd, 'song.json')))
        if not any(os.path.exists(os.path.join(sd, 'master' + e)) for e in ('.wav', '.flac', '.ogg')): continue
        if style in NEEDS_PROJECT and not os.path.exists(os.path.join(sd, 'project_hits.json')): continue
        if style == 'sides' and not sides_ok(sd): print('   skip %s for sides: no stretch where the drums and the bass both play for a whole game' % slug); continue
        if style == 'crowd' and slug in NO_CROWD: continue
        if style in ('missed', 'oddscene', 'playtest') and slug in LOOSE_GRID: continue
        if style == 'follow' and slug in NO_FOLLOW: continue
        if style == 'surround' and slug in NO_SURROUND: continue
        if style == 'accel' and slug in NO_ACCEL: continue
        if style == 'unhear' and slug not in HAS_LINE: continue
        gags = _paper.gag_stretch(slug) if style == 'paper' else None
        if style == 'paper' and (not gags or any(e.get('style') == 'paper' and e.get('song') == slug for e in rec.get('nightly', []))): continue      # written by hand per song, for one stretch of it: one film, shown once
        if style == 'insides' and not insides_ok(slug, rec.get('nightly', [])): continue
        if style == 'gags' and not gags_ok(slug, rec.get('nightly', [])): continue
        if style == 'lyricmat' and not _lyricmat.choose(slug, 0, lyricmat_shown(rec.get('nightly', []))): continue
        if style == 'penletter' and not penletter_ok(slug, rec.get('nightly', [])): continue      # a letter is written by hand, and it is the same film every time
        if style == 'held' and not held_ok(slug, rec.get('nightly', [])): continue
        if style in PUNCH and not punch_moments(style, slug): continue      # only songs with a line written up for this page
        if style == 'skit' and set(punch_moments(style, slug)) <= set(shown_within(rec.get('nightly', []), 'skit', 'moment', today, 14)): continue      # 2026-12-27: Notta Problem's one skit was made four nights running
        if style in ('clones', 'rhymes', 'bandworlds') and not band_ok(style, sd): print('   skip %s for %s: nothing of it can be cut' % (slug, style)); continue
        if style == 'songcity' and not songcity_ok(sd): print('   skip %s for songcity: no stretch where its parts play one after another' % slug); continue
        if style == 'breakdown' and not breakdown_ok(sd): print('   skip %s for breakdown: no stretch where the drums and the bass both play alone' % slug); continue
        lv = levels(sd)
        sure = stretches(song, t.get('join', 0), sync=_sync.sections_ok(sd)); every = dict(sure)     # lyrics only where they measure as in sync
        if style in VISUAL:                               # the visualiser can use any stretch: where the lyric timing is not proven it simply shows no lyrics
            for sid, win in stretches(song, t.get('join', 0), floor=0.0).items(): every.setdefault(sid, win)
        own = footage_windows(slug) if style in FOOTAGE else {}
        if style in FOOTAGE: every.update(own)
        own_lines = os.path.join(HERE, 'lofi', 'lines', slug + '.json')
        proven = {sid for sid, win in own.items() if _sync.window_ok(sd, win[0], win[1], own_lines if os.path.exists(own_lines) else None)}
        for sid, win in every.items():
            if style in FOOTAGE and lofi_cover(slug, win) < 0.7: continue          # only where the band filmed themselves
            if gags and min(win[1], gags[1]) - max(win[0], gags[0]) < .8 * (gags[1] - gags[0]): continue
            if style in NEEDS_WORDS and sid not in sure: continue                  # the words are the picture: only where they are proven
            if style == 'mv' and _mv.cover(slug, win) < 1.0: continue              # only inside a posted video's usable picture
            past = sid in own and all(len(v) < (win[0] + win[1]) / 2 for v in lv.values())   # footage beyond where the stems reach (Notta Problem): they are performing, so it suits
            if past or suits(style, playing(lv, win)):
                cands.append((slug, cr, sid, win, sid in sure or sid in proven)); HOOK[(slug, sid)] = hookiness(sd, win, lv)
            else: print('   skip %s %s for %s: %s' % (slug, sid, style, playing(lv, win)))
        LV[slug] = lv
    L = LEARNED.get(camp) or {}
    if t.get('retire'):                                       # options ruled out by hand in nightly.yaml (retire: {knob: [options]})
        ret = {k: list(v) for k, v in (L.get('retired') or {}).items()}
        for knob, opts in t['retire'].items(): ret.setdefault('knob:' + knob, []).extend(opts)
        L = dict(L, retired=ret)
    W = L.get('weights', {}); wsec = W.get('section', {})
    # A creative's `weight:` in the campaign's config.yaml (render's song odds) leans tonight's songs the same way, on top
    # of what the learner says (2026-12-06: Won't Be the Same Again and Notta Problem convert best on Spotify, 1.3).
    cw = {c['name']: float(c.get('weight', 1.0)) for c in ccfg}
    wsong = {cr: W.get('song', {}).get(cr, 1.0) * cw.get(cr, 1.0) for cr in creatives}
    # A target's `songs: {creative: weight}` leans one STYLE toward the songs it works under, whatever the page's other styles
    # do (2026-12-22: a stare or a colour proof under a calm song gets shown, under a busy one it does not; nightly.yaml).
    for cr, w in (t.get('songs') or {}).items():
        if cr in wsong: wsong[cr] *= float(w)
    menu, odds = style_menu(rec, style)                       # every knob this style's renderer offers now (not ones it dropped)
    rest = REPEAT_NIGHTS if style in (PLANNED.get(camp) or {}).get('winners', ()) else _variety.REST_DAYS   # a subject rests a week, or as before where people are being shown the style, so the learner goes on leaning on what works there
    if style == 'postcard':                                   # every moment that may lead, before the renderer has recorded its menu (2026-12-19: the menu had no `lead`, so nothing kept leads fresh)
        import postcard_plan as _pp
        menu = dict(menu, lead=_pp.leads()); pc_hist = _pp.history_of(rec.get('nightly', []))
    # fewest videos first, but a song or section that gets watched counts as having fewer (so it gets more), and vice versa
    # ... and in the footage styles, where only a few songs have footage and every stretch is new, the song with the
    # fewest videos of this style goes first (Notta Problem lost the same coin toss in every style, every run of a day)
    of_song = {}
    for m in made:
        if m.get('style') == style: of_song[m.get('song')] = of_song.get(m.get('song'), 0) + 1
    rng = random.Random(today + camp + style); rng.shuffle(cands)
    # New band footage marked `trial` (studio/lofi/index.json) goes first until TRIAL_FIRST videos are made from it: it was
    # added to be tried, and the song-spread rule below would otherwise leave a well-covered song's new clip waiting.
    fresh_trial = lambda c: style in FOOTAGE and c[2].split('-')[0] in TRIAL_CLIPS and uses.get((c[0], c[2]), 0) < TRIAL_FIRST
    # ... and a stretch with the song's hook in it (sung, and its words come back in the song) a little ahead (HOOK_W, 2026-12-07):
    # the clip is where a viewer hears the song they might go and look for
    cands.sort(key=lambda c: (not fresh_trial(c), of_song.get(c[0], 0) if style in FOOTAGE else 0, (uses.get((c[0], c[2]), 0) + 1) / (wsong.get(c[1], 1.0) * wsec.get('%s/%s' % (c[1], c[2]), 1.0) * (1 + HOOK_W * HOOK.get((c[0], c[2]), 0.0)))))
    have = len(rec.get('nightly', []))                       # what the current libraries hold
    want = a.count or max(t['per_night'], min(cfg.get('first_fill_cap', 16), t.get('first_fill', cfg.get('first_fill', 0)) - have) if t['style'] not in VISUAL else t['per_night'])
    picked, per_song = [], {}
    for lap in range(1, 6):                                   # go round the songs so one night is not all one track
        for c in cands:
            if len(picked) >= want: break
            if c not in picked and per_song.get(c[0], 0) < lap: picked.append(c); per_song[c[0]] = per_song.get(c[0], 0) + 1
    jobs, meta, tonight, used_cands = [], [], [], []         # used_cands: the stretch each job took, job for job
    tonight_knobs = []                                        # every knob set tonight, for `cap:`
    tonight_all = []                                          # every knob set tonight, for `rotate`
    tonight_moments = []                                      # punch styles: the lines picked tonight
    sib_scenes = sibling_scenes(camp, today) if SUBJECT.get(style) == 'scene' else []   # scenes a linked ASCII page just showed
    shown = os.path.join(cdir, 'shown.json')                 # footage shown before recipes kept the record (filled once by hand, from the posted videos)
    past_shown = json.load(open(shown)) if os.path.exists(shown) else []
    used_path = _used.write(past_shown + rec.get('nightly', []), os.path.join(tempfile.gettempdir(), 'cq_used_%s.json' % camp))   # footage this account has shown (studio/used.py)
    for slug, cr, sid, win, lyr in picked:
        seed = rng.randrange(1000, 10 ** 6)
        while seed in seeds: seed = rng.randrange(1000, 10 ** 6)
        kn, extra, how = choose(style, menu, L, seed, frozen_for(style, t, today), odds=odds)
        extra = dict(extra, CQ_USED=used_path, **_songcard.env(cfg, camp, style))
        if league: extra = dict(extra, CQ_LEAGUE=json.dumps(league))
        if style == 'gags': extra = dict(extra, CQ_GAG_SHOWN=json.dumps(gags_shown(rec.get('nightly', []))))
        if style == 'lyricmat': extra = dict(extra, CQ_LYRICMAT_SHOWN=json.dumps(lyricmat_shown(rec.get('nightly', []))))
        extra = dict(extra, **turn_env(style, sum(1 for e in rec.get('nightly', []) if e.get('style') == style), len(jobs)))
        sub = SUBJECT.get(style)
        past = [str(o) for o in t.get('shown') or ()] + [(e.get('knobs') or {}).get(sub) for e in rec.get('nightly', []) if e.get('style') == style]      # `shown:` in nightly.yaml: what was booked by hand before the nightly made any, oldest first
        window = window_of(t, menu, L, sub, rest)                      # never so wide that nothing is left fresh for a whole night
        recent = (past[-window:] if window else []) + tonight + sib_scenes
        if style == 'vacuum': recent = recent + shown_within(rec.get('nightly', []), 'league', 'room', today, 2)      # not the league's room of the day
        if style in REPEAT_DAYS:                                 # nothing shown in the last 60 days, and the class takes turns
            recent = shown_within(rec.get('nightly', []), style, sub, today, REPEAT_DAYS[style]) + recent
            if not [o for o in (menu.get(sub) or []) if o not in recent]:
                print('   %s: every %s was shown in the last %d days: one video fewer, not a repeat' % (style, sub, REPEAT_DAYS[style]), flush=True); continue
            if style == 'reveal': recent = recent + same_kind(reveal_shapes(), menu.get(sub) or [], recent)
        kn = freshen(style, menu, kn, recent, L, random.Random(seed + 2), first=not tonight, odds=odds)
        if kn is None: continue                                 # nothing fresh left tonight: one video fewer, not a repeat
        kn = last_one(style, menu, kn, rec)
        kn = rotate(style, menu, kn, rec.get('nightly', []) + [dict(style=style, knobs=k) for k in tonight_all], L, random.Random(seed + 7))
        kn = new_look(style, menu, kn, rec.get('nightly', []) + [dict(style=style, knobs=k) for k in tonight_all], L, random.Random(seed + 10), odds)
        if style == 'tripintro': kn = trip_place(kn, menu, recent, L, random.Random(seed + 8))
        if style == 'math': kn = own_fresh(menu, kn, rec.get('nightly', []) + [dict(style='math', knobs=k) for k in tonight_knobs], L, random.Random(seed + 3))
        if style in CLEAN:                                         # who races: never a line-up this room had within a week, and another winner than last time
            import cleanrooms as _cl
            kn = _cl.fresh(style, kn, rec.get('nightly', []) + [dict(style=style, knobs=k, date=today) for k in tonight_all], today, seed + 9)
            if kn is None: continue
        if style in BANKED: kn = dict(kn, **{sub: fresh_line(style, recent, random.Random(seed + 3))})
        if style in PUNCH:                                        # the line is the subject: one of this song's, fresh on the page (punch_moment)
            past_m = [(e.get('knobs') or {}).get('moment') for e in rec.get('nightly', []) if e.get('style') == style]
            kn = {k: v for k, v in kn.items() if k not in ('moment', 'setup')}
            kn['moment'] = punch_moment(style, slug, past_m + tonight_moments, L, random.Random(seed + 5)); tonight_moments.append(kn['moment'])
        kn = dict(kn, **mix_for(t.get('mix'), len(jobs), L, random.Random(seed + 4), sub, recent, tonight))   # the night's fixed share of a knob (nightly.yaml `mix:`)
        if style == 'hue': kn = hue_kind(kn)
        if style == 'sides':                                     # pick a side: each page only ever draws in its own skins (studio/sideskins/ CAMPAIGN)
            own = sides_skins(t['campaign'])
            if not own: continue
            if kn.get('skin') not in own: kn = dict(kn, skin=random.Random(seed + 6).choice(own))
        if SET: kn, how = dict(kn, **SET), 'set'                  # a run asked for a particular look (a new format to see now)
        if t.get('cap'):                                         # at most 1 in N of a kind (band pieces on a niche page)
            off = capped(t['cap'], [e.get('knobs') or {} for e in rec.get('nightly', [])], tonight_knobs)
            if off:
                kn = {k: v for k, v in kn.items() if not (k in off and str(v) in off[k])}
                extra = dict(extra, CQ_EXCLUDE=json.dumps(off))
            # a knob left to the renderer's dice may still come out as a capped option: count it as one (safe side)
            tonight_knobs.append(dict({k: [str(o) for o in c.get('options') or ()][0] for k, c in t['cap'].items() if k not in kn and c.get('options')}, **kn))
        if t.get('dice'):                                        # a knob's share set by hand (nightly.yaml `dice: {kind: {mind: 3, drug: 1}}`): the renderer rolls it
            dice = {str(k): {str(o): float(w) for o, w in (v or {}).items()} for k, v in t['dice'].items()}
            kn = {k: v for k, v in kn.items() if k not in dice or (SET.get(k) == v and dice[k].get(str(v), 0) > 0)}
            extra = dict(extra, CQ_DICE=json.dumps(dice))
        if style == 'postcard':                                  # what the page's earlier videos showed, tonight's included: the renderer keeps off it (studio/postcard_plan.py)
            pc_path = os.path.join(tempfile.gettempdir(), 'cq_pc_past_%s_%d.json' % (camp, seed))
            with open(pc_path, 'w') as fh: json.dump(pc_hist, fh)
            extra = dict(extra, CQ_PC_PAST=pc_path)
            pc_plan = _pp.plan(seed, kn, pc_hist); kn = dict(kn, lead=pc_plan['lead'])
            pc_hist = pc_hist + [['tonight', pc_plan['shots']]]
        if sub in kn: tonight.append(kn[sub])
        tonight_all.append(kn)
        if style == 'reveal':                                    # "No. 045" on screen: one past every drawing the page has made
            done_n = [e for e in rec.get('nightly', []) if e.get('style') == style]
            extra = dict(extra, CQ_SERIES=str(max([len(done_n)] + [int(e.get('series') or 0) for e in done_n]) + len(jobs) + 1))
        cut = choose_cut(style, how, L, rng, seed)              # how much of the stretch: the whole of it, 10-20s from its strongest line, or a 6-9s loop
        if cut != 'full': win = tighten(os.path.join(HERE, 'songs', slug), win, random.Random(seed), short=cut == 'short')
        if cut == 'short' and style in FOOTAGE: lyr, extra = False, dict(extra, CQ_LOOP='1')   # a 6-9 s loop of the band: no words on it (CQ_LYRICS=none), its last 9 frames fade into frame 0
        seeds.add(seed); inbox = os.path.join(REPO, 'inbox', folder.get(cr, '%s-%s' % (camp, cr)), 'hooks'); os.makedirs(inbox, exist_ok=True)
        out = os.path.join(inbox, '%s_%s_%s_%d.mp4' % (slug, sid, style, seed)); jobs.append((os.path.join(HERE, 'songs', slug), style, seed, out, win, (kn, extra), lyr)); meta.append((cr, slug, sid, cut, how)); used_cands.append(next(c for c in picked if c[0] == slug and c[2] == sid))
    def another(k, c):
        """Slot k's video on another stretch: the same knobs, a new seed, cut the same way."""
        slug, cr, sid, win, lyr = c; (kn, extra), how = jobs[k][5], meta[k][4]
        seed = rng.randrange(1000, 10 ** 6)
        while seed in seeds: seed = rng.randrange(1000, 10 ** 6)
        seeds.add(seed); cut = meta[k][3]; extra = {x: v for x, v in extra.items() if x != 'CQ_LOOP'}
        if cut != 'full': win = tighten(os.path.join(HERE, 'songs', slug), win, random.Random(seed), short=cut == 'short')
        if cut == 'short' and style in FOOTAGE: lyr, extra = False, dict(extra, CQ_LOOP='1')
        inbox = os.path.join(REPO, 'inbox', folder.get(cr, '%s-%s' % (camp, cr)), 'hooks'); os.makedirs(inbox, exist_ok=True)
        out = os.path.join(inbox, '%s_%s_%s_%d.mp4' % (slug, sid, style, seed))
        return (os.path.join(HERE, 'songs', slug), style, seed, out, win, (kn, extra), lyr), (cr, slug, sid, cut, how)

    def attempt(job):
        """One video made on its own; a footage style's is added to what the account has shown."""
        ok = render(job)
        if ok is False:
            print('   retrying %s on its own' % os.path.basename(job[3]), flush=True)
            ok = render(job, solo=True)
        if ok and style in SHOWS_FOOTAGE and os.path.exists(job[3][:-4] + '.json'):
            with open(job[3][:-4] + '.json') as fh: tonight_used.append(_used.of_recipe(json.load(fh)))
            _used.write(past_shown + rec.get('nightly', []) + tonight_used, used_path)
        return ok

    tonight_used = []
    print('== %s: %d videos (%s)' % (camp, len(jobs), style), flush=True)
    if style in SHOWS_FOOTAGE:
        # One at a time, each render's footage added to CQ_USED before the next starts: rendered side by side, two
        # videos of one night could not see each other (2026-11-29: both glitch videos showed the same 3.1 s of the
        # Shuttle launch, both nyc videos pexels:32641156).
        oks = [attempt(job) for job in jobs]
    else:
        with ThreadPoolExecutor(max(1, min(4, os.cpu_count() or 2))) as ex: oks = list(ex.map(render, jobs))
        # A render that crashed beside the others (numpy, OpenCV and ffmpeg each starting a thread per core, four
        # times over) gets one more go on its own, with one thread each, before it counts as a failure.
        for k, job in enumerate(jobs):
            if oks[k] is False:
                print('   retrying %s on its own' % os.path.basename(job[3]), flush=True)
                oks[k] = render(job, solo=True)
    skipped = [k for k, ok in enumerate(oks) if ok is None]
    if skipped and style not in NO_REFILL and not past_budget():
        for k, (job, m, ok) in refill(skipped, cands, used_cands, another, attempt).items(): jobs[k], meta[k], oks[k] = job, m, ok
    done = set()
    sub = SUBJECT.get(style)
    w = len(rec.get('nightly', [])) if style == 'held' else window_of(t, menu, L, sub, rest) if sub else 0      # a film made once: any earlier one is a repeat
    # the subjects actually drawn: the window, then tonight's as they are kept
    drawn = ([(e.get('knobs') or {}).get(sub) for e in rec.get('nightly', []) if e.get('style') == style][-w:] if w else []) + sib_scenes
    for (cr, slug, sid, cut, how), job, ok in zip(meta, jobs, oks):
        out = job[3]
        if ok is None: continue                                            # skipped by its renderer
        if not ok: failed = True; continue
        r = json.load(open(out[:-4] + '.json')) if os.path.exists(out[:-4] + '.json') else {}
        if os.path.exists(out[:-4] + '.json'): os.remove(out[:-4] + '.json')
        why = drew_other(job[5][0], r.get('knobs') or {}, sub, drawn) if how != 'set' else ''
        if why:                                                            # a repeat the renderer made on its own: not ingested
            print('drop ' + os.path.basename(out) + '  ' + why, flush=True)
            if os.path.exists(out): os.remove(out)
            continue
        if sub and (r.get('knobs') or {}).get(sub): drawn.append((r.get('knobs') or {}).get(sub))
        kn = dict(r.get('knobs') or {}, cut=cut)
        for name, opts in (r.get('menu') or {}).items():                  # the menu grows as renderers offer new options
            have = rec.setdefault('menu', {}).setdefault(style, {}).setdefault(name, [])
            have += [o for o in opts if o not in have]
        for name, opts in (r.get('menu') or {}).items():                  # what the renderer offers now, latest wins (offered())
            rec.setdefault('offers', {}).setdefault(style, {})[name] = list(opts)
        for name, w in (r.get('weights') or {}).items():                  # the renderer's own odds, latest wins (choose() starts from them)
            rec.setdefault('odds', {}).setdefault(style, {})[name] = w
        win_rec = [(r.get('plan') or {})['t0'], (r.get('plan') or {})['t1']] if (style in PUNCH or style in ('penletter', 'gags', 'paper', 'lyricmat')) and (r.get('plan') or {}).get('t0') is not None else list(job[4])   # a punch video cuts its own window
        rec.setdefault('nightly', []).append(dict(date=today, creative=cr, file=os.path.basename(out), song=slug, section=sid, style=style, seed=job[2], window=win_rec, plan=lane(t, r.get('plan'), kn), knobs=kn, chosen=how, colour=_look.colour(out), print=_look.print_of(out), playing=playing(LV.get(slug, {}), job[4]), lyrics_proven=bool(job[6]), **({'series': r['series']} if r.get('series') else {}), **_used.of_recipe(r))); done.add(cr)
    if PROOF: return prove_clip(camp, style, folder, done, rec)
    if not a.no_ingest:
        for cr in sorted(done):
            rep = os.path.join(REPO, 'work', 'ingest-%s-%s.json' % (camp, cr)); os.makedirs(os.path.dirname(rep), exist_ok=True)
            r = subprocess.run([sys.executable, '-m', 'src.cli', 'ingest', '--campaign', camp, '--creative', cr, '--report', rep], cwd=REPO)
            if r.returncode != 0 and rate_wait():               # the repo's GitHub hour ran out: wait for the reset, then once more
                r = subprocess.run([sys.executable, '-m', 'src.cli', 'ingest', '--campaign', camp, '--creative', cr, '--report', rep], cwd=REPO)
            if r.returncode != 0: failed = True; print('::error::ingest failed for %s / %s' % (camp, cr))
            if os.path.exists(rep):                         # which library name each video was given: that name is what a post records
                named = {row['asset'].split('__', 1)[-1]: row.get('target') for row in json.load(open(rep))}
                for e in rec['nightly']:
                    if e.get('creative') == cr and e.get('date') == today and e.get('file') in named: e['clip'] = named[e['file']]
    old = (datetime.date.fromisoformat(today) - datetime.timedelta(days=PRINT_DAYS)).isoformat()
    for e in rec.get('nightly', []):
        if str(e.get('date') or '') < old: e.pop('print', None)          # too old to be booked, or to be a week-old twin of what is: it is 2 KB
    json.dump(rec, open(recp, 'w'), indent=1)
    if league and not a.no_ingest: _vl.sync(REPO, camp, rec['nightly'])       # tonight's race goes into league.json; if this run dies first, the next one reads it off recipes.json
    if done and not a.no_ingest: push_recipes(camp, style)


# One target failing (a crash in its renderer's knob set-up, a bad song file) must not cost every target after it:
# on 2026-11-29 a duplicate-key error in ascii's knob prior stopped the job there, and the ~20 targets listed after it
# (illusions, petri, the text pages, stare_lab and its never-yet-rendered hue) made nothing that night.
for t in cfg['targets']:
    try: run_target(t)
    except Exception:
        import traceback
        failed = True; print('::error::nightly target %s / %s crashed:\n%s' % (t.get('campaign'), t.get('style'), traceback.format_exc()[-2000:]), flush=True)
sys.exit(1 if failed else 0)
