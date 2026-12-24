#!/usr/bin/env python3
"""earth.data.live, style `pangea` (2026-12-24, Dylan: "the earth over time w dinosaurs even or Pangea stuff"): one pin, on New York, while the globe runs
back 250 million years and home again, with two stops on the ground.

    python studio/pangea_video.py SONG_DIR SEED OUT.mp4 [--steps 0,2,5 | --frames a,b]

Ground: Scotese & Wright (2018) PALEOMAP PaleoDEMs, one every 5 million years, and the pin from the rotation model that comes with them
(scripts/build_journeys2.py; CC BY 4.0, doi 10.5281/zenodo.5460860). In between, land is carried from one map to the next along the way its pixels moved.
It is one published reconstruction: every place and date says "about". Colours are ours (height, no climate claimed). The animals: Dryptosaurus, about
67-66 million years ago, its bones found in New Jersey, a tyrannosaur relative about 7.5 m long with long arms; feathers are inferred from relatives, none
were found with it. Brachiosaurus, about 150 million years ago, known from the western United States, and the film says it is not from here. Knobs: film (SUBJECT)."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth3d as E, journeys_video as J

DATA = os.path.join(E.HERE, 'data', 'pangea'); STEPS = 10; HIT = 8; W, H = 1440, 720
#      step, millions of years ago
AGE = [(0, 0), (.45, 0), (2.0, 66), (4.0, 66), (5.5, 150), (7.0, 150), (8.0, 250), (8.75, 250), (9.75, 0), (10, 0)]
SAYS = [[.95, 1.95, 'the ground you stand on moves'], [2.35, 3.9, 'Dryptosaurus. its bones<br>were found in New Jersey'], [4.2, 5.35, 'the Atlantic closes'], [5.75, 6.95, 'Brachiosaurus. this one lived<br>out west, not here'], [7.25, 7.9, 'about 230: the first dinosaurs,<br>far to the south'], [8.0, 8.8, 'Pangea. Africa is next door,<br>the equator is close'], [9.1, 11, 'and back to now']]


def plan(song_dir, seed, t0, work):
    import knobs as K, random
    K.pick('film', ['pangea'], random.Random(seed))                          # one film a style: the record says so, and the page leaves it alone for a week
    import cv2, numpy as np
    clock = E.Clock(song_dir, J.lift(song_dir, J.beats(song_dir), STEPS, HIT), STEPS, least=1.45); files = {}; J.js(files, 'journey_pangea.js'); ages = list(range(0, 251, 5)); Z = []
    for a in ages:
        z = cv2.imread(os.path.join(DATA, 'ma_%05.1f.jp2' % a), cv2.IMREAD_UNCHANGED)
        if z is None: print('not rendered: no map of', a); raise SystemExit(3)
        z = cv2.resize(cv2.medianBlur(z, 3).astype(np.float32) - E.OFF, (W, H), interpolation=cv2.INTER_AREA); z = np.clip(z, -7000, 7000); Z.append(z); f = 'z%d.bin' % a; (z / 1000).astype('<f2').tofile(os.path.join(work, f)); files[f] = os.path.join(work, f)
    look = [cv2.GaussianBlur(np.clip((z + 3500) / 5500 * 200, 0, 255) + (z > 0) * 55, (0, 0), 1.6).clip(0, 255).astype(np.uint8) for z in Z]; look = [np.concatenate([l[:, -120:], l, l[:, :120]], 1) for l in look]; D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); D.setFinestScale(1)
    for a, p, q in zip(ages, look, look[1:]):
        fl = [cv2.resize(cv2.GaussianBlur(D.calc(x, y, None), (0, 0), 7)[:, 120:-120], (W // 4, H // 4), interpolation=cv2.INTER_AREA) / np.float32([W, H]) for x, y in ((p, q), (q, p))]; f = 'f%d.bin' % a; np.concatenate(fl, -1).astype('<f2').tofile(os.path.join(work, f)); files[f] = os.path.join(work, f)
    with open(os.path.join(DATA, 'newyork_past.json'), encoding='utf-8') as fh: pin = json.load(fh)['newyork']
    spec = dict(clock.spec(seed), film='journey_pangea.js', size=[W, H], ages=ages, pin=[pin[str(a)] for a in ages], age=AGE, says=SAYS, title='where was New York<br>when dinosaurs lived?',
                src='Places and dates that old are estimates. Maps: Scotese &amp; Wright 2018 (CC BY 4.0); colours are ours. The feathers are inferred from its relatives<br>'.replace('&amp;', '&') + clock.credit)
    T = lambda x: J.when(clock.st, x) / E.FPS; return spec, files, clock, dict(topic='pangea', fx=[('air', T(x), .9) for x in (1.95, 3.7, 5.2, 6.75, 8.8)])


if __name__ == '__main__': J.main(plan)
