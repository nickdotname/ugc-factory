#!/usr/bin/env python3
"""ASCII cover art: a picture set in letters by code, with that code running underneath (@ascii.cinema.tty).

    python studio/cover_video.py SONG_DIR SEED OUT.mp4 [--frames 20,140,250]   (--frames: a contact sheet instead)

The format Dylan picked on 2026-12-07 from a viral reel ("ASCII cover art for ..."): the top half is a moving picture
made of letters, a HUD line above it counts the song's real bpm / bar / beat, a status line under it says which line
of code is running and the song; the bottom is an editor with the scene's own Python, the running line marked and
moving on with the beat (studio/coverviz/page.py). The `scene` knob is the piece:

  3D code scenes on a fine grid of 120 x 60 letters (studio/coverviz/space.py: a ray through every letter, strokes that
  follow the surface, lit): lighthouse, tunnel, record. Our own pictures, not copies of anyone's;
  hand-written code scenes of public-domain pictures on the same grid: starry (The Starry Night), wave (The Great Wave
  off Kanagawa), earthrise (Earthrise, Apollo 8);
  pictures set in shape letters with code-driven motion (studio/coverviz/picture.py) from studio/coverart (pinned
  public-domain paintings and NASA photographs) and studio/art (the museum page's public-domain library);
  band pieces (BAND): the EDUCATION cover and the band's own clips. Only heavily processed (letters over a blurred,
  posterised picture; dancers as flat glyph silhouettes), at most 1 in 4 of the page's posts (nightly.yaml `cap:`), and
  every band render is checked for faces (studio/facecheck.py): a render where a face is still found is drawn once more,
  coarser, and dropped (exit 3) if a face is still there. The band's own accounts get them from cover_band_video.py.

Every render is CQ_WINDOW clamped to whole bars of at most MAX_S seconds.
"""
import json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'coverviz')); sys.path.insert(0, HERE)
import importlib
import knobs as K

MAX_S = 15.5
SKIP = 3
# scene -> (module, band?, weight). Weight 0 (2026-12-22): never worked or not approved yet, the numbers are in nightly.yaml. Weights: the hero code scenes lead (the reference was a code scene); pictures next.
PIECES = {
    # the fine 3D scenes (space.py, 120 x 60 letters): lit, in strokes that follow the surface, one bright thing to watch
    # (2026-12-08, after @ascii.in.motion); the painted hero scenes run on the same fine grid.
    'lighthouse': ('lighthouse', False, 8), 'tunnel': ('tunnel', False, 8), 'record': ('record', False, 0),
    'starry': ('starry', False, 6), 'wave': ('wave', False, 4), 'earthrise': ('earthrise', False, 0),
    # 2026-12-09: a thing that moves through the picture (the ball hit on the beat; a train coming in, its board counting the bars; a moon crossing a planet)
    'rally': ('rally', False, 8), 'station': ('station', False, 8), 'saturn': ('saturn', False, 7),
    # 2026-12-10: the dot grid (page.py BACKING): a solid picture of ten thousand marks, things that happen on the bars
    'crossing': ('crossing', False, 9), 'spill': ('spill', False, 7), 'dragon': ('dragon', False, 0),
    # 2026-12-21: the page as a material (after spill, the best of them): a black hole eats it, it burns, and the donut gets eaten
    'horizon': ('horizon', False, 8), 'burn': ('burn', False, 8), 'donut': ('donut', False, 8),
    # 2026-12-22: one event to wait for, landing on a bar line. Live since Dylan said yes that evening
    'cube': ('cube', False, 8), 'glass': ('glass', False, 8), 'launch': ('launch', False, 8),
    # 2026-12-22: birth flowers, one a month, grown line by line (bloom.py). Weight 8 in its own month, else 0
    'narcissus': ('narcissus', False, 8), 'snowdrop': ('snowdrop', False, 0), 'violet': ('violet', False, 0), 'daffodil': ('daffodil', False, 0),
    # ---- 2026-12-23: fourteen new places and events (scenery.py). Live since 2026-12-23. @ascii.terminal.dreams only.
    'stormsea': ('stormsea', False, 8), 'waterfall': ('waterfall', False, 8), 'nightmarket': ('nightmarket', False, 8), 'whale': ('whale', False, 8), 'escalator': ('escalator', False, 8),
    'snowglobe': ('snowglobe', False, 8), 'campfire': ('campfire', False, 8), 'merrygoround': ('merrygoround', False, 8), 'planewindow': ('planewindow', False, 8), 'balloons': ('balloons', False, 8),
    'countdown': ('countdown', False, 0),      # 2026-12-26: New Year's Eve, 5 4 3 2 1 and the year in fireworks; by name only, Dec 30 to Jan 1
    'volcano': ('volcano', False, 8), 'coaster': ('coaster', False, 8), 'tornado': ('tornado', False, 8), 'bowling': ('bowling', False, 8),
    # ----
    # 2026-12-13: a cozy scene (after @terrydjo.arts / @shanef3d) — a night-train window, a winter town sliding past, the warm car below
    'nighttrain': ('nighttrain', False, 8),
    # 2026-12-21: the paintings moved from picture.py (77 x 32 letters on black: murk on a phone) to brush.py: the dot grid,
    # solid colour, and the paint running along its own strokes. That also brought back the six that were off for being
    # too dark or too busy in letters.
    'starry_night': ('brush', False, 3), 'great_wave': ('brush', False, 2), 'wheat_cypresses': ('brush', False, 2), 'scream': ('brush', False, 2),
    'awa': ('brush', False, 0), 'fuji_red': ('brush', False, 2), 'ryogoku': ('brush', False, 0), 'irises': ('brush', False, 1), 'water_lilies': ('brush', False, 1),
    'blue_marble': ('brush', False, 0), 'water_pitcher': ('brush', False, 1),
    # 2026-12-22: the painting sorted by colour puts itself back together, mark by mark, whole on a bar line (unsort.py).
    # Live since Dylan said yes that evening.
    'sorted_great_wave': ('unsort', False, 2), 'sorted_wheat_cypresses': ('unsort', False, 2), 'sorted_scream': ('unsort', False, 2),
    'sorted_starry_night': ('unsort', False, 2), 'sorted_irises': ('unsort', False, 2), 'sorted_fuji_red': ('unsort', False, 2),
    # 2026-12-22: the last two pictures of the still set, so that set can go (a painting that only breathes: 125 views at the median, 9 posts, 74% skipped, best 402)
    'sorted_water_lilies': ('unsort', False, 2), 'sorted_water_pitcher': ('unsort', False, 2),
    # 2026-12-27: ten more, from the art library
    'sorted_grande_jatte': ('unsort', False, 3), 'sorted_bedroom': ('unsort', False, 3), 'sorted_van_gogh': ('unsort', False, 3), 'sorted_parliament': ('unsort', False, 3), 'sorted_haystacks': ('unsort', False, 3), 'sorted_monet_garden': ('unsort', False, 3), 'sorted_sudden_shower': ('unsort', False, 3), 'sorted_tiger': ('unsort', False, 3), 'sorted_twilight': ('unsort', False, 3), 'sorted_poppies': ('unsort', False, 3),
    'sorted_two_sisters': ('unsort', False, 3), 'sorted_mousme': ('unsort', False, 3), 'sorted_farmhouse': ('unsort', False, 3), 'sorted_apples': ('unsort', False, 3), 'sorted_watering_can': ('unsort', False, 3), 'sorted_argenteuil': ('unsort', False, 3),
    # the band's own material, heavily processed; at most 1 in 4 of the page's posts (nightly.yaml cap)
    'dance': ('dance', True, 1), 'education': ('picture', True, 1), 'paris': ('picture', True, 1),
}
BAND = {k for k, v in PIECES.items() if v[1]}
HANDLE = '@ascii.cinema.tty'


def clamp(song_dir, t0, t1):
    """t0..t1 cut to whole bars of at most MAX_S seconds (a 10-15 s piece, like the reference)."""
    song = json.load(open(os.path.join(song_dir, 'song.json'))); bar = 4 * 60.0 / (song.get('tempo') or 120)
    if t1 - t0 <= MAX_S: return t0, t1
    return t0, t0 + bar * max(1, int(MAX_S // bar))


def available(scene, slug, t0, t1):
    """Whether a piece can be drawn for this stretch (its picture is in a library; a band clip covers the stretch)."""
    import picture
    return picture.available(scene.replace('sorted_', ''), slug, t0, t1) if PIECES[scene][0] in ('picture', 'dance', 'brush', 'unsort') else True


def main(pieces=PIECES, handle=HANDLE, check_faces=True, fallback=None, clear=False, trial=False):
    """clear: the band's own accounts (the cover as it is, no blur, no face check); trial: every video a trial reel."""
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    t0, t1 = clamp(song_dir, t0, t1); slug = os.path.basename(os.path.normpath(song_dir))
    names = list(pieces); r = random.Random(seed * 7919)
    scene = K.pick('scene', names, r, weights=[pieces[n][2] for n in names])
    if not available(scene, slug, t0, t1):
        alt = [n for n in (fallback or names) if n in pieces and available(n, slug, t0, t1) and (n in BAND) == (scene in BAND)]
        if not alt: print('no picture for %s in this stretch' % scene); sys.exit(SKIP)
        print('%s is not available here; drawing %s' % (scene, alt[0])); scene = alt[0]; K.CHOSEN['scene'] = scene
    SC = importlib.import_module(pieces[scene][0])
    import page
    band = scene in BAND
    for strength in ((-1,) if clear else (0, 1)):
        if hasattr(SC, 'choose'): SC.choose(scene, slug, strength)
        v = page.Video(SC, song_dir, seed, t0, t1, handle=handle, strength=strength)
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            v.sheet(out, fs); print('sheet', out, K.record()['knobs'])
            if '--full' in sys.argv:
                from PIL import Image; Image.fromarray(v.frame(fs[-1])).save(out[:-4] + '_full.png')
            return
        v.render(out)
        if not (band and check_faces and not clear): break
        import facecheck
        share = facecheck.share(out)
        print('faces found in %.0f%% of sampled frames' % (100 * share))
        if share <= facecheck.MAX_SHARE: break
        os.remove(out)
        if strength == 1: print('a face is still recognisable: dropped'); sys.exit(SKIP)
    rec = K.record()
    meta = getattr(SC, 'meta', lambda: {})() or {}
    rec['plan'] = dict(window=[round(t0, 2), round(t1, 2)], piece=scene, band=band, trial=bool(trial), title=getattr(SC, 'TITLE', ''),
                       artist=getattr(SC, 'ARTIST', ''), year=getattr(SC, 'YEAR', ''), **meta)
    if meta.get('footage'): rec['footage'] = meta['footage']
    json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])
    return rec


import opener as _opener
import page as _page
_opener.attach(_page.Video, 'cover', lambda v: dict(file=v.SC.FILE), seed_arg=2)      # the `opener` knob (studio/opener.py)

if __name__ == '__main__':
    main()
