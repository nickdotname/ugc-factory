#!/usr/bin/env python3
"""How often each page repeats itself: the share of its last 14 posts whose style / scene / colour it had shown in the
3, 7 and 14 days before.

    python scripts/sameness.py [--colours FILE.json] [--json]

Posts and times from cqdash/data.json, what each clip is from campaigns/*/recipes.json. `--colours`: {"campaign/creative/clip": "purple dark"} for
clips rendered before recipes kept their colour. docs/brain/reviews/2026-12-23-sameness.md is the first reading.
"""
import argparse, collections, datetime, json, os, sys
import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, REPO)
from src import variety

#: Styles without a SUBJECT knob: the knob that comes closest to what the viewer sees.
SEEN = {'satisfy': 'material', 'glitch': 'source', 'cinema': 'film', 'earth': 'scene', 'illusion': 'kind', 'psy': 'field', 'rocket': 'format', 'nyc': 'kind'}


def scene_of(e, subject):
    knob = subject.get(e['style']) or SEEN.get(e['style'])
    if e['style'] in ('illusion', 'tripintro'): knob = {'illusion': 'kind', 'tripintro': 'place'}[e['style']]     # what is seen, not its name
    v = (e.get('knobs') or {}).get(knob) if knob else None
    return '%s:%s' % (e['style'], v) if v not in (None, '') else ''


def posts(data):
    """campaign -> its posts, oldest first, as (day, recipe or None, post)."""
    out = collections.defaultdict(list)
    for p in data['posts']:
        t = p.get('posted') or p.get('due')
        if t and p.get('campaign') and p.get('status') in ('published', 'scheduled', 'queued') and p.get('clip'): out[p['campaign']].append((t, p))
    return {c: sorted(v, key=lambda x: x[0]) for c, v in out.items()}


def table(colours=None):
    with open(os.path.join(REPO, 'studio', 'nightly.py'), encoding='utf-8') as fh: subject = variety.read_subjects(fh.read())
    with open(os.path.join(REPO, 'cqdash', 'data.json'), encoding='utf-8') as fh: data = json.load(fh)
    with open(os.path.join(REPO, 'studio', 'nightly.yaml'), encoding='utf-8') as fh: casts = {(t['campaign'], t['style']): t.get('cast') for t in yaml.safe_load(fh)['targets']}
    now = data['generated'][:10]; first = (datetime.date.fromisoformat(now) - datetime.timedelta(days=4)).isoformat(); rows = []
    for camp, ps in posts(data).items():
        path = os.path.join(REPO, 'campaigns', camp, 'recipes.json')
        if not os.path.exists(path) or ps[-1][0][:10] < first: continue                # a page that no longer posts
        with open(path, encoding='utf-8') as fh: rec = {(e.get('creative'), e.get('clip')): e for e in json.load(fh).get('nightly', []) if e.get('clip')}
        keys = collections.defaultdict(list)
        for t, p in ps:
            e = rec.get((p.get('creative'), p.get('clip'))); d = datetime.date.fromisoformat(t[:10])
            keys['style'].append((d, str(e['style'] if e else p.get('style') or '')))
            keys['scene'].append((d, scene_of(e, subject) if e else ''))
            keys['cast'].append((d, variety.cast_of(casts.get((camp, e['style'])), e.get('knobs') or {}) if e else ''))
            keys['colour'].append((d, ((e or {}).get('colour') or (colours or {}).get('%s/%s/%s' % (camp, p.get('creative'), p.get('clip'))) or '')))
        cast = sum(1 for _, v in keys['cast'][-14:] if v) / 14
        last = [v for _, v in keys['style'][-14:]]; sc = [v for _, v in keys['scene'][-14:]]; col = [v for _, v in keys['colour'][-14:] if v]
        r = dict(campaign=camp, handle=ps[-1][1].get('handle'), top_style=collections.Counter(last).most_common(1)[0], scenes=variety.distinct(sc), known=sum(1 for v in sc if v), cast=round(14 * cast),
                 colour=collections.Counter(v.split()[0] for v in col).most_common(2))
        for k in ('style', 'scene', 'colour'):
            for n in (3, 7, 14): r['%s%d' % (k, n)] = variety.returns(keys[k], n)
        r['views'] = sorted(v for v in ((p.get('m') or {}).get('views') for _, p in ps[-40:]) if v is not None); r['views'] = r['views'][len(r['views']) // 2] if r['views'] else None
        # the score: how much of the last 14 is a scene seen that week, how few scenes there are, how much is one style or one company (and one colour, where it is known)
        parts = [r['scene7'] if r['scene7'] is not None else .5, 1 - r['scenes'] / max(1, r['known']) if r['known'] else .5, max(r['top_style'][1] / len(last), cast)]
        if len(col) >= 8: parts.append(r['colour'][0][1] / len(col))
        r['score'] = sum(parts) / len(parts); rows.append(r)
    return sorted(rows, key=lambda r: -r['score'])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--colours', default=''); ap.add_argument('--json', action='store_true'); a = ap.parse_args()
    colours = {}
    if a.colours:
        with open(a.colours, encoding='utf-8') as fh: colours = json.load(fh)
    rows = table(colours)
    if a.json: print(json.dumps(rows, default=str)); return
    pc = lambda *v: ' / '.join('-' if x is None else '%d' % round(100 * x) for x in v)
    print('| # | page | score | style again in 3 / 7 / 14 days, % | scene again, % | colour again, % | scenes in 14 posts | biggest style | same company | colours | median views |\n|---|---|---|---|---|---|---|---|---|---|---|')
    for k, r in enumerate(rows, 1):
        print('| %d | %s | %.2f | %s | %s | %s | %d of %d | %s %d | %s | %s | %s |' % (k, r['campaign'], r['score'], pc(r['style3'], r['style7'], r['style14']), pc(r['scene3'], r['scene7'], r['scene14']),
              pc(r['colour3'], r['colour7'], r['colour14']), r['scenes'], r['known'], r['top_style'][0], r['top_style'][1], r['cast'] or '-', ', '.join('%s %d' % c for c in r['colour']) or '-', r['views']))


if __name__ == '__main__': main()
