"""Topics of `journeys` that have stills but no film yet: `bottle` and `dust` (studio/journeys.json). Two views each: the thing itself, then its way over
the globe. bottle: the track of one real drifting buoy (NOAA Global Drifter Program, studio/data/journeys/buoy.json), New Jersey to Ireland. dust: from the
Bodele Depression in Chad to the Amazon; amounts from NASA, the line between the two is a typical one, not a measured one."""
import json, os
import earth3d as E, journeys_video as J


def plan(topic, song_dir, seed, t0, work, info):
    clock = E.Clock(song_dir, t0, 4, least=1.45); files = {}; J.world(files, work, .5); J.js(files, 'journey_more.js')
    if topic == 'bottle':
        with open(os.path.join(J.DATA, 'buoy.json'), encoding='utf-8') as fh: path = [p[1:] for p in json.load(fh)['track'][::3]]
    else:
        path = []; K = [(17, 18.5), (17.5, 4), (15.5, -10), (12, -22), (7.5, -35), (2, -46), (-2.5, -58)]
        for a, b in zip(K, K[1:]): path += J.arc(a, b, 14)[0][:-1]
    spec = dict(clock.spec(seed), film='journey_more.js', topic=topic, path=path, info=info, src=info['credit'] + '<br>' + clock.credit); return spec, files, clock, dict(topic=topic, points=len(path))
