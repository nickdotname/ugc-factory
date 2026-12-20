#!/usr/bin/env python3
"""The page one-takes (2026-12-20): `onetake`'s idea (ONE camera move through 5-6 places, a camera stunt landing on
every downbeat, performers dancing between, lettering in the places) built again from scratch in three pages' OWN kits.
Dylan: "The other account styles need to be separate renders in their own styles ... Roblox characters are only for
what if town." So no blox avatars and no blox worlds here; only the planner is shared (studio/onetake_video.py: the
beat grid, whole bars of 15-25 s, a stunt into each place ending on a downbeat, every stunt once before any repeats).

    triptake    psychedelic.station   studio/triptake_video.py    sims trip kit (trip.html's), the perception pass
    memorytake  nostalgia.hub.vhs     studio/memorytake_video.py  the PS2-sims suburb (nostalgia.html's), camcorder finish
    arcadetake  retro.vibes.arcade    studio/arcadetake_video.py  the listen/familiar PS2 sets in Blender

This file: the planner for a page's places and stunts, and the HyperFrames run + mux the two three.js takes share.
Heavy imports (PIL) stay inside functions: the CI test job imports this without them."""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import knobs as K
import onetake_video as OT

PACES = {'five': 5, 'six': 6}


def route(n, opening, rng, worlds, order=None):
    """n different places: the opening one first. order: a list fixing the order the places come in (memorytake's day
    runs morning to night), else shuffled; a `last` place goes to the end."""
    rest = [w for w in sorted(worlds) if w != opening]; rng.shuffle(rest)
    r = [opening] + rest[:n - 1]
    if order: r = [opening] + sorted(r[1:], key=order.index)
    ends = [w for w in r[1:] if worlds[w].get('last')]
    if ends: r.remove(ends[0]); r.append(ends[0])
    return r


def plan(song, t0, n, rng, opening, worlds, stunts, order=None, forced_route=None, forced_stunts=None):
    """onetake's plan (whole bars, every landing a downbeat) on this page's places and stunts."""
    r = list(forced_route) if forced_route else route(n, opening, rng, worlds, order)
    return OT.plan(song, t0, len(r), rng, opening, forced_route=r, forced_stunts=forced_stunts, worlds=worlds, stunts=stunts)


def forced_lists():
    """CQ_TAKE_ROUTE="home,street" and CQ_TAKE_STUNTS="whip,loop" (to look at one thing)."""
    split = lambda v: [x for x in (os.environ.get(v) or '').split(',') if x]
    return split('CQ_TAKE_ROUTE'), split('CQ_TAKE_STUNTS')


def window_start(default=40.0):
    w = os.environ.get('CQ_WINDOW'); return float(w.split(',')[0]) if w else default


def chrome_env():
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    return env


def master_of(song_dir):
    return next(os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e)))


def run_html(style, builder, sp, p, song_dir, out, extra=None):
    """Draws the take with HyperFrames (builder = the kit's build_<style>.py), or snapshots with --frames
    (auto = the middle of every hold and stunt, dense = two of each; --sheet OUT.png lays them out), then puts the
    song under it and writes the record (knobs + plan t0/t1, which nightly's `audio: instrumental` needs)."""
    tmp = tempfile.mkdtemp(prefix=style + '-')
    vid = os.path.join(tmp, 'v.mp4'); sp['out'] = vid; sj = os.path.join(tmp, 'v.json')
    with open(sj, 'w') as f: json.dump(sp, f, ensure_ascii=False)
    env = chrome_env()
    print('%s:' % style, ' > '.join('%s%s' % ('(%s) ' % s['stunt'] if 'stunt' in s else '', s['name']) for s in p['scenes']), '| %.1f s from %.2f' % (p['dur'], p['start']), flush=True)
    if '--frames' in sys.argv:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        times = OT.snap_times(p, ts == 'dense') if ts in ('auto', 'dense') else [float(x) for x in ts.split(',')]
        rr = subprocess.run([sys.executable, builder, sj, '--snap', ','.join('%g' % x for x in times)], env=env, capture_output=True, text=True)
        print(rr.stdout[-600:], rr.stderr[-1500:]); snaps = sj[:-5] + '.snaps'
        files = sorted(os.path.join(snaps, f) for f in os.listdir(snaps) if f.endswith('.png')) if os.path.isdir(snaps) else []
        keep = os.environ.get('CQ_TAKE_SNAPS')
        if keep and files: os.makedirs(keep, exist_ok=True); [shutil.copy(f, keep) for f in files]
        if '--sheet' in sys.argv and files:
            OT.sheet(files, [os.path.basename(f).split('-at-')[-1][:-4] for f in files], sys.argv[sys.argv.index('--sheet') + 1]); print('sheet', sys.argv[sys.argv.index('--sheet') + 1])
        return None
    rr = subprocess.run([sys.executable, builder, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('%s scene failed:\n%s%s' % (style, rr.stdout[-2000:], rr.stderr[-2000:]))
    mux(vid, song_dir, p['start'], p['dur'], out)
    rec = K.record()
    with open(out[:-4] + '.json', 'w') as f:
        json.dump(dict(rec, plan=dict(t0=p['start'], t1=p['start'] + p['dur'], route=[s['name'] for s in p['scenes']], stunts=[s['stunt'] for s in p['scenes'][1:]], **(extra or {}))), f, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % p['dur'])
    return out


def mux(vid, song_dir, start, dur, out):
    rr = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % start, '-t', '%.3f' % dur, '-i', master_of(song_dir), '-map', '0:v', '-map', '1:a',
                         '-af', 'afade=t=in:d=0.03,afade=t=out:st=%.2f:d=0.5' % (dur - 0.5), '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '19'), '-preset', 'veryfast',
                         '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if rr.returncode: sys.exit('mux failed: ' + rr.stderr[-800:])


def song_of(song_dir):
    with open(os.path.join(song_dir, 'song.json')) as f: return json.load(f)


def base_spec(song, p, seed):
    title = song.get('title', ''); artist = song.get('artist', 'Close Quarters')
    return dict(scenes=p['scenes'], beats=p['beats'], dur=p['dur'], seed=seed, title=title, artist=artist, album=song.get('album') or 'EDUCATION')
