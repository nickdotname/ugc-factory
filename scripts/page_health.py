#!/usr/bin/env python3
"""Is each page improving, and if not, why? Writes docs/brain/HEALTH.md (read-only on everything else).

    python scripts/page_health.py            # print it
    python scripts/page_health.py --write    # and write docs/brain/HEALTH.md

Views come in two heaps: about 130 (Instagram's first test audience, then nothing) and 1,000+ (it passed). So a page is
judged on its PASS RATE, the share of posts at 450 views or more, this week against the two weeks before, not on an average.
Why and the numbers behind the limits: docs/brain/reviews/2026-12-23-page-health.md
"""
import argparse, collections, datetime, json, os, statistics
import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASS = 450            # views: over the gap between the two heaps
SETTLED = 1.5         # days before a post's views say anything
SKIP, WATCH = 48, 6.0 # under this skip rate and over this watch time most posts pass
UNSEEN = 60           # views: Instagram's first test audience is about 130, so a median under this means posts are hardly shown at all
DROP_AFTER = 8        # posts of one format with not one pass: stop making it


def share(posts): return sum(p['v'] >= PASS for p in posts) / len(posts) if posts else None


def med(posts, k):
    v = [p[k] for p in posts if p.get(k)]
    return statistics.median(v) if len(v) >= 3 else None


def settled(data, now):
    """handle -> its counted posts, oldest first."""
    out = collections.defaultdict(list)
    for p in data['posts']:
        m = p.get('m') or {}
        if p.get('status') != 'published' or not p.get('posted') or m.get('views') is None: continue
        age = (now - datetime.datetime.fromisoformat(p['posted'].replace('Z', '+00:00'))).total_seconds() / 86400
        if age >= SETTLED:
            out[p['handle']].append(dict(v=m['views'], skip=m.get('skip'), watch=m.get('watch'), age=age, style=p.get('style') or '', campaign=p.get('campaign')))
    return {h: sorted(q, key=lambda p: -p['age']) for h, q in out.items()}


def verdict(posts):
    """(state, why) from a page's counted posts."""
    new, old = [p for p in posts if p['age'] < 8.5], [p for p in posts if 8.5 <= p['age'] < 22.5]
    if len(new) < 4: return 'too few posts', '%d counted this week' % len(new)
    a, b = share(new), share(old)
    skip, watch = med(new, 'skip'), med(new, 'watch')
    if statistics.median(p['v'] for p in new) < UNSEEN: return 'hardly shown', 'less than the usual first test audience, so not about the videos alone: look at Account Status on the phone'
    if a >= .5: return ('slipping', 'was %d%%' % round(100 * b)) if b and b - a >= .25 else ('growing', '')
    if b is not None and len(old) >= 4 and a - b >= .12: return 'improving', 'was %d%%' % round(100 * b)
    if b is not None and len(old) >= 4 and b - a >= .15: return 'slipping', 'was %d%%' % round(100 * b)
    if a >= .15: return 'mixed', 'some formats pass, some never do'
    if skip is None or watch is None: return 'stuck', 'no skip or watch numbers from Instagram, so the reason is a guess'
    if skip <= SKIP and watch >= WATCH: return 'held back', 'people stay (%d%% skip, %.0f s) and it still stops early: look at Account Status on the phone' % (skip, watch)
    if skip > SKIP: return 'stuck', 'the opening: %d%% swipe away' % skip
    return 'stuck', 'they stay for the start, then leave after %.0f s' % watch


def live_styles(cfg):
    return {(t['campaign'], t['style']) for t in cfg['targets'] if t.get('per_night') and not t.get('paused')}


def drops(posts, live):
    """Formats still being made with DROP_AFTER posts in three weeks and not one pass: (style, posts, median)."""
    by = collections.defaultdict(list)
    for p in posts:
        if p['age'] < 22.5 and (p['campaign'], p['style']) in live: by[p['style']].append(p)
    return sorted((s, len(q), int(statistics.median(p['v'] for p in q))) for s, q in by.items() if len(q) >= DROP_AFTER and not share(q))


ORDER = ('growing', 'improving', 'mixed', 'slipping', 'held back', 'hardly shown', 'stuck', 'too few posts')


def report(data, cfg, now):
    live, pages = live_styles(cfg), settled(data, now)
    fol = {a['handle']: (a.get('followers'), a.get('follows')) for a in data.get('accounts') or []}
    pc = lambda x: '–' if x is None else '%d%%' % round(100 * x)
    rows, cut = [], []
    for h, q in pages.items():
        new, old = [p for p in q if p['age'] < 8.5], [p for p in q if 8.5 <= p['age'] < 22.5]
        if not new and not old: continue
        s, why = verdict(q); sk, wa = med(new, 'skip'), med(new, 'watch')
        rows.append((ORDER.index(s), -(share(new) or 0), '| %s | **%s** | %s | %s | %s | %s | %s | %s | %s |' % (h, s, pc(share(new)), pc(share(old)), int(statistics.median(p['v'] for p in new)) if new else '–',
                     '–' if sk is None else '%d%%' % sk, '–' if wa is None else '%.1f s' % wa, (fol.get(h) or ('–',))[0], why)))
        cut += ['- @%s `%s`: %d posts, none passed, median %d' % ((h,) + d) for d in drops(q, live)]
    return '\n'.join(['# Page health', '', 'Back to [[README]]. Written by `scripts/page_health.py` on %s; do not edit. Why these limits: [[reviews/2026-12-23-page-health]].' % now.strftime('%Y-%m-%d'), '',
                      'A post **passes** at %d views. This week = the last 7 counted days, before = the two weeks before that.' % PASS, '',
                      '| page | state | pass this week | before | median views | skip | watch | followers | why |', '|---|---|---|---|---|---|---|---|---|',
                      *[r[2] for r in sorted(rows)], '', '## Stop making these', '', *(cut or ['Nothing: every live format with %d posts has passed at least once.' % DROP_AFTER]), ''])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    txt = report(json.load(open(os.path.join(REPO, 'cqdash', 'data.json'))), yaml.safe_load(open(os.path.join(REPO, 'studio', 'nightly.yaml'))), datetime.datetime.now(datetime.timezone.utc))
    print(txt)
    if a.write: open(os.path.join(REPO, 'docs', 'brain', 'HEALTH.md'), 'w').write(txt)


if __name__ == '__main__': main()
