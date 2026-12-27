"""Which trial reels to share with everyone now (Dylan, 2026-12-27: "once a trial reel starts to go viral and then slows down ... post it
to everyone at the right moment").

Instagram shares a good trial by itself, but only 3 to 4 days in (30.8K and 20K on digital.petri.dish, seen 2026-12-27), and its API has no
call for it: a person taps "Share to everyone". So this reads the views in cqdash/data.json as they come (every 3 hours), keeps them in
cqdash/trials.json, and says `share` when a trial that broke out has clearly slowed down: over 5,000 views and 3x its page's usual, and the
last hours bringing under half of its best hourly rate. `climbing` = broke out, still growing: leave it alone."""
import json, os, statistics, sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIG, TIMES, SLOW, DAYS = 5000, 3, .5, 3.5


def when(s): return datetime.fromisoformat(s.replace('Z', '+00:00'))


def state(posted, points, usual):
    """'share', 'climbing' or None for one trial: points = [[time read, views], ...] oldest first."""
    if len(points) < 2 or points[-1][1] < max(BIG, TIMES * usual): return None
    P = [[posted, 0]] + points
    rates = [(b[1] - a[1]) / max(.5, (when(b[0]) - when(a[0])).total_seconds() / 3600) for a, b in zip(P, P[1:])]
    return 'share' if rates[-1] < SLOW * max(rates) else 'climbing'


def update(data, kept, now):
    seen, out = kept.get('views', {}), []
    byacc = {}
    for p in data['posts']:
        v = (p.get('m') or {}).get('views')
        if p.get('posted') and v is not None: byacc.setdefault(p['account'], []).append(v)
    H = {a['name']: a['handle'] for a in data['accounts']}; live = {}
    for p in data['posts']:
        v = (p.get('m') or {}).get('views')
        if not (p.get('trial') and p.get('posted') and v is not None and p.get('mt')): continue
        if (now - when(p['posted'])).total_seconds() > DAYS * 86400: continue
        pts = [x for x in seen.get(p['id'], []) if x[0] < p['mt']] + [[p['mt'], int(v)]]
        if len(pts) > 1 and pts[-1][1] < pts[-2][1]: pts.pop()                      # an older read
        live[p['id']] = pts; usual = statistics.median(byacc[p['account']]); s = state(p['posted'], pts, usual)
        if s: out.append(dict(id=p['id'], page=H.get(p['account'], p['account']), state=s, views=int(v), posted=p['posted'], what=p.get('what'), style=p.get('style'),
                              caption=(p.get('caption') or '').split('\n')[0][:90], since=next((o['since'] for o in kept.get('now', []) if o['id'] == p['id'] and o['state'] == s), now.isoformat(timespec='minutes'))))
    out.sort(key=lambda o: (o['state'] != 'share', -o['views']))
    return dict(now=out, views=live)


def main():
    path = os.path.join(HERE, 'cqdash', 'trials.json')
    with open(os.path.join(HERE, 'cqdash', 'data.json'), encoding='utf-8') as fh: data = json.load(fh)
    kept = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as fh: kept = json.load(fh)
    new = update(data, kept, datetime.now(timezone.utc))
    if new != kept:
        with open(path, 'w', encoding='utf-8') as fh: json.dump(new, fh, indent=0, sort_keys=True)
    for o in new['now']: print(o['state'], o['page'], o['views'], o['what'])


if __name__ == '__main__': main()
