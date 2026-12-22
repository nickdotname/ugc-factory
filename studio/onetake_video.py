#!/usr/bin/env python3
"""The one-take music video (style `onetake`, 2026-12-19): ONE camera move through a chain of 3D worlds, every change of
world a camera stunt that lands on a downbeat, the duo of the EDUCATION cover (Red in the Santa hat, Blue in the elf
hat) performing on the beat in each. For @close__quarters (trial reels) and @the.loose.change.

    python studio/onetake_video.py SONG_DIR SEED OUT.mp4              (CQ_WINDOW="t0,t1": where in the song)
    python studio/onetake_video.py SONG_DIR SEED X --frames 1,5,9     (snapshots; `auto` = every hold and stunt, `dense` = two of each; --sheet OUT.png lays them out)
    CQ_KNOBS='{"open":"reef","palette":"acid","pace":"six"}' forces knobs; CQ_ONETAKE_ROUTE="subway,moon,stage" the
    whole route and CQ_ONETAKE_STUNTS="whip,loop" the stunts (for looking at one thing).

Why: Dylan, 2026-12-19, sent a one-shot 3D music clip (a figure dancing through a train, a street, a car, a barrel roll
over the sky onto a stage, no cut anywhere) as what the band's reels should feel like, then: "3D but also through any
cool sort of scene. And it should be the elf characters". We took the idea, none of its scenes, characters or lettering.

How: the picture is three.js through HyperFrames (studio/animkit/skills/blox/onetake.html, a sibling of the blox story
page: same avatars). This file only plans: which worlds (WORLDS; the seed picks 5 or 6 of them), which stunt between
each pair (STUNTS, each once before any repeats), and when (every landing on a downbeat of the song's own beat grid,
the stunt taking the STUNTS[..] seconds before it). The song's title, the band's name and the album are signs, paint
and marquees inside the worlds; the credit is small from the first frame; the audio is the song itself with its vocals.

Looks (2026-12-20, knob `look`, studio/onetake_looks.py): Dylan, "we can occasionally post this type of content for all
the different accounts that make sense for this and keep their own style". The same flight goes out on other pages in
their own style: ps2 (retro.vibes.arcade), vhs (nostalgia.hub.vhs), trip (psychedelic.station), ascii
(ascii.terminal.dreams), glitch (glitch.archive.exe); blox is what.if.town's own. A look is never drawn by dice: it is
whatever nightly.yaml's `mix:` forces for the page (CQ_KNOBS look=...), blox otherwise, and its menu is recorded as that
one option, so the learner never moves a page off its own look. ps2 and vhs route through liminal places (mall, pool,
school hallway, suburb at dusk, arcade; onetake_looks.WORLDS); `--frames` snapshots get the look too.

Cost: software GL pays per pixel; the 3D is drawn at CQ_ONETAKE_SCALE (0.6) and stretched, the stunt frames are drawn
CQ_ONETAKE_MB (8) times each for the motion blur. See docs/brain/styles.md for the measured time."""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import knobs as K
import onetake_looks as LK

# every world in onetake.html. tight: no room to swing round the duo (no orbit out of it). last: a good place to end.
WORLDS = {'subway': dict(tight=True), 'street': {}, 'rooftop': {}, 'stage': dict(last=True), 'reef': {}, 'desert': {}, 'moon': {},
          'shrooms': {}, 'globe': dict(tight=True), 'clouds': dict(tight=True),
          # the liminal places (2026-12-20), only on the looks that route through them (onetake_looks.WORLDS: ps2, vhs)
          'mall': dict(liminal=True), 'pool': dict(liminal=True), 'hallway': dict(tight=True, liminal=True), 'suburb': dict(liminal=True),
          'arcade': dict(tight=True, liminal=True)}
LOOKS = sorted(LK.PAGE)


def pool_for(look):
    """The worlds a look's route is drawn from: the page's own list, or every world that is not a liminal place."""
    return sorted(LK.WORLDS.get(look) or [w for w in WORLDS if not WORLDS[w].get('liminal')])
# stunt -> seconds it takes; it ends on the downbeat. whip: a 90 degree pan thrown sideways; push: through a lit door at
# the back of the world; roll: the same with a full barrel roll; loop: up over the top (sky, the world upside down,
# straight down onto the next one); orbit: half way round the duo, then off over their heads.
STUNTS = {'whip': 0.36, 'push': 0.5, 'roll': 0.62, 'loop': 0.9, 'orbit': 1.0}
PALETTES = {'neon': 0, 'acid': 48, 'ember': -24}          # degrees every coloured light, sign and sky is turned
PACES = {'five': 5, 'six': 6}
MIN_S, MAX_S, AIM_S = 15.0, 25.0, 20.0


def beat_grid(song):
    """Every beat of the song in seconds; index 0 is the first downbeat (studio/beatmap.py), bars are four beats."""
    bt = [float(x) for x in song.get('beat_times') or []]
    if len(bt) < 16:
        per = 60.0 / float(song.get('tempo') or 120.0); off = float(song.get('offset_sec') or 0.0)
        bt = [off + i * per for i in range(int(600 / per))]
    return bt


def route(n, opening, rng, pool=None):
    """n different worlds (from `pool`, default the non-liminal ones): the opening one first; a `last` world, if drawn,
    goes to the end."""
    rest = [w for w in sorted(pool or pool_for('blox')) if w != opening]; rng.shuffle(rest)
    r = [opening] + rest[:n - 1]
    ends = [w for w in r[1:] if WORLDS[w].get('last')]
    if ends: r.remove(ends[0]); r.append(ends[0])
    return r


def stunts_for(r, rng, worlds=None, stunts=None):
    """One stunt into each world after the first: all five kinds before any repeats, never an orbit out of a tight
    world, never the same stunt twice running. worlds / stunts: another kit's (studio/pagetake.py), default this file's."""
    worlds = worlds or WORLDS; stunts = stunts or STUNTS
    out = []; bag = []
    for i in range(1, len(r)):
        if not bag: bag = sorted(stunts); rng.shuffle(bag)
        ok = [s for s in bag if not (s == 'orbit' and worlds[r[i - 1]].get('tight')) and (not out or s != out[-1])]
        s = ok[0] if ok else next(x for x in sorted(stunts) if x != 'orbit' and (not out or x != out[-1]))
        if s in bag: bag.remove(s)
        out.append(s)
    return out


def plan(song, t0, n, rng, opening, forced_route=None, forced_stunts=None, pool=None, worlds=None, stunts=None):
    """-> dict(start, dur, beats (seconds into the video), scenes [{name, t0, t1, stunt, sd, side}]). Scene k's t0 is a
    downbeat; the stunt into it occupies [t0 - sd, t0]. worlds / stunts: another kit's (studio/pagetake.py)."""
    stunts = stunts or STUNTS
    bt = beat_grid(song)
    b0 = next((i for i in range(0, len(bt), 4) if bt[i] >= t0 - 0.02), 0)
    bar = (bt[min(b0 + 4, len(bt) - 1)] - bt[b0]) or 2.0
    r = list(forced_route) if forced_route else route(n, opening, rng, pool); n = len(r)
    bars = [max(1, round(AIM_S / n / bar))] * n
    total = lambda: sum(bars) * bar
    k = 0
    while total() > MAX_S and max(bars) > 1: bars[bars.index(max(bars))] -= 1
    while total() < MIN_S: bars[k % n] += 1; k += 1
    while b0 + 4 * sum(bars) >= len(bt) and b0 >= 4: b0 -= 4          # too near the end of the song: start earlier
    st = stunts_for(r, rng, worlds, stunts)
    if forced_stunts: st = [forced_stunts[i % len(forced_stunts)] for i in range(n - 1)]
    at = lambda i: bt[min(i, len(bt) - 1)] - bt[b0]
    scenes = []; b = b0
    for i, name in enumerate(r):
        e = b + 4 * bars[i]
        sc = dict(name=name, t0=round(at(b), 3), t1=round(at(e), 3))
        if i: sc.update(stunt=st[i - 1], sd=min(stunts[st[i - 1]], 0.45 * (scenes[-1]['t1'] - scenes[-1]['t0'])), side=rng.choice([-1, 1]))
        scenes.append(sc); b = e
    dur = scenes[-1]['t1']
    return dict(start=bt[b0], dur=round(dur, 3), beats=[round(x - bt[b0], 3) for x in bt[b0:] if x - bt[b0] <= dur + 1.0], scenes=scenes)


def snap_times(p, dense=False):
    """A look at every hold (its middle; dense: just after the landing and just before the next stunt) and every stunt
    (its middle; dense: a third and two thirds of the way), in order."""
    ts = []
    for i, s in enumerate(p['scenes']):
        if i: ts += [round(s['t0'] - s['sd'] * k, 3) for k in ((0.67, 0.33) if dense else (0.5,))]
        nxt = p['scenes'][i + 1] if i + 1 < len(p['scenes']) else None
        end = nxt['t0'] - nxt['sd'] if nxt else s['t1'] - 0.6
        ts += [round(s['t0'] + 0.2, 3), round(end - 0.1, 3)] if dense else [round((s['t0'] + end) / 2, 3)]
    return ts


def sheet(files, labels, out, cols=6):
    from PIL import Image, ImageDraw
    tw, th = 270, 480; rows = (len(files) + cols - 1) // cols
    im = Image.new('RGB', (cols * tw, rows * th), (0, 0, 0)); d = ImageDraw.Draw(im)
    for i, f in enumerate(files):
        with Image.open(f) as fr: im.paste(fr.convert('RGB').resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
        d.text(((i % cols) * tw + 8, (i // cols) * th + 6), labels[i], fill=(255, 255, 0))
    im.save(out)


def look_with(world, odds, seed):
    """A look, by its odds, whose routes go through `world`."""
    names = [k for k in sorted(odds) if k in LK.PAGE and world in pool_for(k)] or ['blox']
    return random.Random(seed * 31 + 7).choices(names, weights=[odds.get(k, 1) for k in names])[0]


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 40.0
    r = random.Random(seed * 7919 + 131)
    # 2026-12-20 Dylan: the looks "all work for what if town but Roblox characters are only for what if town": every look is a
    # what.if.town variant (blox most nights), drawn on its own dice so a seed's route is the same whichever look it gets.
    LOOK_ODDS = {'blox': 4, 'trip': 1, 'vhs': 1, 'ps2': 1, 'glitch': 1, 'ascii': 1}
    look = K.FORCED.get('look') or os.environ.get('CQ_ONETAKE_LOOK')
    if not look:
        names = [k for k in sorted(LOOK_ODDS) if k in LK.PAGE]
        look = random.Random(seed * 31 + 7).choices(names, weights=[LOOK_ODDS[k] for k in names])[0]
    if look not in LK.PAGE: print('onetake: no look %r, drawing blox' % look, file=sys.stderr); look = 'blox'
    # The first world and the look are chosen apart (nightly.py keeps `open` fresh), and ps2 / vhs only go through some worlds.
    # The world wins: 2026-12-22 it was asked for shrooms, drew ps2 or vhs, opened on clouds again and was thrown away as a repeat.
    want = K.FORCED.get('open')
    if want in WORLDS and want not in pool_for(look) and not os.environ.get('CQ_ONETAKE_LOOK'):
        look = look_with(want, LOOK_ODDS, seed)
    opening = K.pick('open', pool_for(look), r)
    palette = K.pick('palette', sorted(PALETTES), r, weights=[1, 1, 2])            # neon is the look the worlds were lit for
    pace = K.pick('pace', sorted(PACES), r)
    with open(os.path.join(song_dir, 'song.json')) as f: song = json.load(f)
    fr_ = [x for x in (os.environ.get('CQ_ONETAKE_ROUTE') or '').split(',') if x]
    fs_ = [x for x in (os.environ.get('CQ_ONETAKE_STUNTS') or '').split(',') if x]
    p = plan(song, t0, PACES[pace], r, opening, fr_, fs_, pool_for(look))
    K.MENU['look'] = sorted(LOOK_ODDS); K.CHOSEN['look'] = look; K.WEIGHTS['look'] = dict(LOOK_ODDS)   # recorded with its menu and odds
    title = song.get('title', ''); artist = song.get('artist', 'Close Quarters')
    sp = dict(scenes=p['scenes'], beats=p['beats'], dur=p['dur'], seed=seed, hue=PALETTES[palette], title=title, artist=artist, album=song.get('album') or 'EDUCATION',
              credit='\u266a %s \u2014 %s' % (title, artist), scale=0.6, mb=8)
    sp.update(LK.PAGE[look], look=look)
    if os.environ.get('CQ_ONETAKE_SCALE'): sp['scale'] = float(os.environ['CQ_ONETAKE_SCALE'])
    if os.environ.get('CQ_ONETAKE_MB'): sp['mb'] = int(os.environ['CQ_ONETAKE_MB'])
    if look in LK.POST: sp['credit_text'], sp['credit'] = sp['credit'], ''         # the pass draws the credit after itself
    tmp = tempfile.mkdtemp(prefix='onetake-')
    vid = os.path.join(tmp, 'v.mp4'); sp['out'] = vid; sj = os.path.join(tmp, 'v.json')
    with open(sj, 'w') as f: json.dump(sp, f, ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    builder = os.path.join(HERE, 'animkit', 'skills', 'blox', 'build_onetake.py')
    print('onetake [%s]:' % look, ' > '.join('%s%s' % ('(%s) ' % s['stunt'] if 'stunt' in s else '', s['name']) for s in p['scenes']), '| %.1f s from %.2f' % (p['dur'], p['start']), flush=True)
    if '--frames' in sys.argv:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        times = snap_times(p, ts == 'dense') if ts in ('auto', 'dense') else [float(x) for x in ts.split(',')]
        rr = subprocess.run([sys.executable, builder, sj, '--snap', ','.join('%g' % x for x in times)], env=env, capture_output=True, text=True)
        print(rr.stdout[-400:], rr.stderr[-800:]); snaps = sj[:-5] + '.snaps'; print('snaps in', snaps, 'at', times)
        files = sorted(os.path.join(snaps, f) for f in os.listdir(snaps) if f.endswith('.png')) if os.path.isdir(snaps) else []
        if os.environ.get('CQ_ONETAKE_RAW') and files:                          # keep the page's own frames too (to tune a look)
            os.makedirs(os.environ['CQ_ONETAKE_RAW'], exist_ok=True); [shutil.copy(f, os.environ['CQ_ONETAKE_RAW']) for f in files]
        if look in LK.POST and files:
            LK.finish_stills(look, files, [float(os.path.basename(f).split('-at-')[-1][:-5]) for f in files], p, sp, seed, song_dir)
        if '--sheet' in sys.argv and files:
            sheet(files, [os.path.basename(f).split('-at-')[-1][:-4] for f in files], sys.argv[sys.argv.index('--sheet') + 1]); print('sheet', sys.argv[sys.argv.index('--sheet') + 1])
        return
    rr = subprocess.run([sys.executable, builder, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('onetake scene failed:\n' + rr.stdout[-2000:] + rr.stderr[-2000:])
    if look in LK.POST:
        import time; t_ = time.time(); fin = os.path.join(tmp, 'look.mp4')
        LK.finish(look, vid, fin, p, sp, seed, song_dir); vid = fin; print('look %s pass: %.0f s' % (look, time.time() - t_), flush=True)
    master = next(os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e)))
    rr = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % p['start'], '-t', '%.3f' % p['dur'], '-i', master, '-map', '0:v', '-map', '1:a',
                         '-af', 'afade=t=in:d=0.03,afade=t=out:st=%.2f:d=0.5' % (p['dur'] - 0.5), '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '19'), '-preset', 'veryfast', '-maxrate', '12M', '-bufsize', '24M',   # the tape grain alone made 22 Mbit/s
                         '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if rr.returncode: sys.exit('mux failed: ' + rr.stderr[-800:])
    rec = K.record()
    with open(out[:-4] + '.json', 'w') as f:
        json.dump(dict(rec, plan=dict(t0=p['start'], t1=p['start'] + p['dur'], route=[s['name'] for s in p['scenes']], stunts=[s['stunt'] for s in p['scenes'][1:]])), f, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % p['dur'])


if __name__ == '__main__':
    main()
