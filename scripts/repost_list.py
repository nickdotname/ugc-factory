#!/usr/bin/env python3
"""Yesterday's best network posts, for Dylan to repost by hand from @close__quarters / @dylancantor23 with the real track.

    python scripts/repost_list.py [DATA_JSON] [OUT_DIR]     (defaults cqdash/data.json, cqdash/)

Why: every automated post goes out as the account's own "original audio" (the API cannot attach Instagram's licensed
track), so none of the network's views count as plays of the song and nobody can tap through to it. A winner reposted by
hand from a band account, with the song added from Instagram's music library, carries the real audio sticker: a tap
opens the song's audio page and its "save" / Spotify link. This picks the posts worth that minute.

Reads the dashboard's data.json (scripts/dash_data.py already keeps it to Close Quarters posts, never the Clubs
campaign), keeps the posts published yesterday (New York) that have numbers, leaves out the two band accounts' own
posts, ranks them on what makes fans before what gets watched (SCORE: follows, then shares, saves, profile visits,
then views), and writes the top TOP to OUT_DIR/repost.md (a table with the video link and the song) and
OUT_DIR/repost.json. With fewer than MIN_ROWS posts from yesterday it looks back LOOKBACK_H hours instead.

scripts/dash_data.py calls write() on every refresh, so the list is always in the repo and on the dashboard
(data.json "repost").
"""
import json, os, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NY = ZoneInfo('America/New_York')
BAND = {'close_quarters_ig', 'dylancantor23_ig'}       # where the reposts go: their own posts are not candidates
TOP = 8
MIN_ROWS = 5
LOOKBACK_H = 48
# What a post did for the band, in rough "how much is this worth" units: a follow is worth more than a share, a share
# more than a save, and a hundred views about as much as a save.
SCORE = (('follows', 25.0), ('shares', 8.0), ('saves', 4.0), ('visits', 2.0), ('views', 0.01))


def _when(r):
    s = r.get('posted')
    if not s: return None
    try: return datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except ValueError: return None


def score(m):
    return sum(w * float(m.get(k) or 0) for k, w in SCORE)


def pick(rows, now=None, top=TOP):
    """The posts to repost: [(row, score)], best first. Never raises on odd rows."""
    now = now or datetime.now(timezone.utc)
    day = (now.astimezone(NY) - timedelta(days=1)).date()
    live = []
    for r in rows or []:
        if not isinstance(r, dict) or r.get('status') != 'published' or r.get('account') in BAND: continue
        m = r.get('m') or {}
        w = _when(r)
        if not w or not isinstance(m, dict) or m.get('views') is None or not r.get('video'): continue
        live.append((r, w, m))
    got = [(r, m) for r, w, m in live if w.astimezone(NY).date() == day]
    if len(got) < MIN_ROWS:
        got = [(r, m) for r, w, m in live if now - timedelta(hours=LOOKBACK_H) <= w <= now]
    ranked = sorted(((r, score(m)) for r, m in got), key=lambda x: (-x[1], str(x[0].get('posted'))))
    return ranked[:top], day


def entries(ranked):
    out = []
    for r, s in ranked:
        m = r.get('m') or {}
        out.append(dict(handle=r.get('handle') or r.get('account'), song=r.get('song') or '', style=r.get('style'), what=r.get('what'),
                        posted=r.get('posted'), video=r.get('video'), score=round(s, 1),
                        **{k: int(float(m[k])) for k in ('views', 'shares', 'saves', 'follows', 'visits') if m.get(k) is not None}))
    return out


def markdown(items, day):
    head = ['# Repost by hand', '',
            'Yesterday\'s (%s, New York) best network posts, ranked on follows, then shares, saves, profile visits, views. '
            'Rewritten by scripts/repost_list.py on every dashboard refresh.' % day, '',
            'For each one you want: download the video (the link), post it from @close__quarters or @dylancantor23 as a **trial reel**, '
            'turn the clip\'s own sound to 0 and add the song from Instagram\'s music at the same part, so the reel carries the '
            'real track and its audio page. Caption: the song credit and up to 5 hashtags, no asks.', '']
    if not items:
        return '\n'.join(head + ['Nothing yet: no post from yesterday has numbers.', ''])
    rows = ['| # | account | song | views | shares | saves | follows | what | video |', '|---|---|---|---|---|---|---|---|---|']
    for k, e in enumerate(items, 1):
        rows.append('| %d | %s | %s | %s | %s | %s | %s | %s | [mp4](%s) |' % (
            k, e['handle'], e['song'] or '?', e.get('views', ''), e.get('shares', ''), e.get('saves', ''),
            e.get('follows', '-'), ' '.join(str(x) for x in (e.get('style'), e.get('what')) if x), e['video']))
    return '\n'.join(head + rows + [''])


def write(rows, out_dir, now=None):
    """repost.md and repost.json in out_dir (only rewritten when they change). Returns the entries."""
    ranked, day = pick(rows, now)
    items = entries(ranked)
    md, js = markdown(items, day), json.dumps(dict(day=str(day), posts=items), indent=1, ensure_ascii=False) + '\n'
    for name, text in (('repost.md', md), ('repost.json', js)):
        p = os.path.join(out_dir, name)
        try:
            with open(p) as fh:
                if fh.read() == text: continue
        except OSError:
            pass
        with open(p + '.tmp', 'w') as fh: fh.write(text)
        os.replace(p + '.tmp', p)
    return items


if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'cqdash', 'data.json')
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(src))
    with open(src) as fh: data = json.load(fh)
    for e in write(data.get('posts') or [], out): print('%(handle)-24s %(score)7.1f  %(song)s  %(video)s' % e)
