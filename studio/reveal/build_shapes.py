#!/usr/bin/env python3
"""Builds studio/reveal/shapes.json: one closed outline per country and per US state for the reveal page
(studio/reveal_video.py).

Source: Natural Earth 1:110m Admin 0 countries (public domain, naturalearthdata.com), as bundled in the
geopandas 0.14 wheel (geopandas/datasets/naturalearth_lowres). Run once by hand:
    pip download --no-deps geopandas==0.14.4 && unzip geopandas-*.whl 'geopandas/datasets/*'
    pip install pyshp && python studio/reveal/build_shapes.py geopandas/datasets/naturalearth_lowres/naturalearth_lowres.shp
Each country's largest landmass is kept (projected at its own latitude so it is not stretched), y up, centred,
scaled so its longer side is 1. Disputed-border countries are left out on purpose.

2026-12-19 (no subject twice in 60 days needs ~120 subjects at two a night; there were 37): every other country of
the same file joins by rule (MORE): one landmass holding at least 90% of its area, at least 18 points at 1:110m, and
not on DISPUTED. US states (kind `state`) come from studio/data/us_states.json (Natural Earth 1:50m Admin 1, public
domain, already in the repo for the duel maps): the largest polygon of each, resampled to at most 160 points;
Colorado and Wyoming (the same rectangle), the District of Columbia and Hawaii (islands) are left out.
"""
import json, math, os, sys
import numpy as np, shapefile

# name in Natural Earth -> what the video calls it
KEEP = {'United States of America': 'the USA', 'Brazil': 'Brazil', 'Australia': 'Australia', 'Mexico': 'Mexico',
        'Italy': 'Italy', 'Japan': 'Japan', 'United Kingdom': 'Great Britain', 'France': 'France', 'Spain': 'Spain',
        'Germany': 'Germany', 'Egypt': 'Egypt', 'South Africa': 'South Africa', 'Madagascar': 'Madagascar',
        'Iceland': 'Iceland', 'Turkey': 'Turkey', 'Norway': 'Norway', 'Sweden': 'Sweden', 'Argentina': 'Argentina',
        'Greenland': 'Greenland', 'Vietnam': 'Vietnam', 'Thailand': 'Thailand', 'Peru': 'Peru', 'Mongolia': 'Mongolia',
        'Ireland': 'Ireland', 'New Zealand': 'New Zealand', 'Cuba': 'Cuba', 'Sri Lanka': 'Sri Lanka',
        'Portugal': 'Portugal', 'Greece': 'Greece', 'Chile': 'Chile', 'Canada': 'Canada', 'Finland': 'Finland',
        'Poland': 'Poland', 'Colombia': 'Colombia', 'Saudi Arabia': 'Saudi Arabia', 'Libya': 'Libya',
        'Somalia': 'Somalia', 'Nigeria': 'Nigeria', 'Kenya': 'Kenya', 'Bolivia': 'Bolivia', 'Venezuela': 'Venezuela',
        'Iran': 'Iran', 'Philippines': None, 'Malaysia': None}


# Natural Earth's short names, written out; None = never (islands whose largest part is not the country, tiny at 1:110m)
MORE = {'Bosnia and Herz.': 'Bosnia and Herzegovina', 'Central African Rep.': 'Central African Republic', 'Dem. Rep. Congo': 'DR Congo',
        'Congo': 'Republic of the Congo', 'Dominican Rep.': 'Dominican Republic', "C\u00f4te d'Ivoire": 'Ivory Coast',
        'United Arab Emirates': 'the UAE', 'Netherlands': 'the Netherlands'}
# drawn with a border somebody contests, or not a country: never a guessing game
DISPUTED = {'Israel', 'Palestine', 'W. Sahara', 'Morocco', 'Kosovo', 'Serbia', 'Taiwan', 'China', 'India', 'Pakistan', 'N. Cyprus',
            'Cyprus', 'Somaliland', 'Russia', 'Ukraine', 'Georgia', 'Armenia', 'Azerbaijan', 'Sudan', 'S. Sudan', 'Falkland Is.',
            'Antarctica', 'Fr. S. Antarctic Lands', 'Syria', 'Lebanon', 'North Korea', 'South Korea', 'Guyana', 'Puerto Rico', 'New Caledonia'}
NO_STATE = {'CO', 'WY', 'DC', 'HI'}
DROP = ['Egypt', 'Greece', 'Iceland', 'Ireland', 'Sri Lanka']     # kept in the file (older videos drew them) but never drawn again: too coarse at 1:110m, or a stray inner line


def area(q):
    return 0.5 * abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]))


def unit(q):
    q = q - (q.max(0) + q.min(0)) / 2; q = q / (q.max(0) - q.min(0)).max()
    return [[round(x, 4), round(y, 4)] for x, y in q]


def more(shp, have):
    """Countries beyond KEEP, by rule (see the docstring)."""
    r = shapefile.Reader(shp); f = [x[0] for x in r.fields[1:]]; out = {}
    for sr in r.shapeRecords():
        rec = dict(zip(f, sr.record)); ne = rec['name']
        if ne in KEEP or ne in DISPUTED: continue
        s = sr.shape; parts = list(s.parts) + [len(s.points)]; qs = []
        for a, b in zip(parts[:-1], parts[1:]):
            p = np.array(s.points[a:b], float); qs.append(np.c_[p[:, 0] * math.cos(math.radians(p[:, 1].mean())), p[:, 1]])
        qs.sort(key=area, reverse=True); q = qs[0]
        if np.allclose(q[0], q[-1]): q = q[:-1]
        if len(q) < 18 or area(qs[0]) < 0.9 * sum(area(x) for x in qs): continue
        name = MORE.get(ne, ne)
        if name not in have: out[name] = {'kind': 'country', 'pts': unit(q)}
    return out


def states(path, have, cap=160):
    """US states from studio/data/us_states.json: the largest polygon, thinned to at most `cap` points."""
    out = {}
    for code, st in sorted(json.load(open(path))['states'].items()):
        if code in NO_STATE: continue
        qs = []
        for p in st['polys']:
            p = np.array(p, float); qs.append(np.c_[p[:, 0] * math.cos(math.radians(p[:, 1].mean())), p[:, 1]])
        qs.sort(key=area, reverse=True); q = qs[0]
        if np.allclose(q[0], q[-1]): q = q[:-1]
        if len(q) > cap: q = q[np.unique(np.linspace(0, len(q) - 1, cap).round().astype(int))]
        name = st['name'] if st['name'] not in have else st['name'] + ' (US state)'
        out[name] = {'kind': 'state', 'pts': unit(q)}
    return out


def main(shp):
    r = shapefile.Reader(shp); f = [x[0] for x in r.fields[1:]]; out = {}
    for sr in r.shapeRecords():
        rec = dict(zip(f, sr.record)); name = KEEP.get(rec['name'])
        if not name: continue
        s = sr.shape; parts = list(s.parts) + [len(s.points)]; best = None
        for a, b in zip(parts[:-1], parts[1:]):
            p = np.array(s.points[a:b], float); lat0 = p[:, 1].mean()
            q = np.c_[p[:, 0] * math.cos(math.radians(lat0)), p[:, 1]]
            area = 0.5 * abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]))
            if best is None or area > best[0]: best = (area, q)
        q = best[1]
        if np.allclose(q[0], q[-1]): q = q[:-1]
        if rec['name'] == 'New Zealand':          # the largest part is the South Island; the name says which
            name = 'New Zealand (South Island)'
        out[name] = {'kind': 'country', 'pts': unit(q)}
    here = os.path.dirname(os.path.abspath(__file__))
    out.update(more(shp, out))
    out.update(states(os.path.join(os.path.dirname(here), 'data', 'us_states.json'), out))
    path = os.path.join(here, 'shapes.json')
    json.dump({'source': 'Natural Earth 1:110m Admin 0 (countries) and 1:50m Admin 1 (US states), public domain', 'drop': DROP, 'shapes': out}, open(path, 'w'), separators=(',', ':'))
    print(len(out), 'shapes ->', path)


if __name__ == '__main__':
    main(sys.argv[1])
