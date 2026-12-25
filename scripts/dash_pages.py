#!/usr/bin/env python3
"""The dashboard's small files (cqdash/d/): what dashboard.closequarters.vip loads, a little at a time.

scripts/dash_data.py calls write() on every refresh, after it has gathered every post. data.json (one 2.8 MB file with
everything of the last 60 days) stays as it was for the jobs that read it; the page itself reads only these:

  d/summary.json      every page's totals, its last 30 days, the week's biggest posts, the next few posts  (first screen)
  d/top.json          the biggest posts: last 24 hours, 7 days, 30 days, all time, for each platform
  d/latest.json       the newest posts with their numbers, and the ones that failed
  d/next.json         what is booked, and what is ready without a time
  d/p/<account>.json  one page's posts, the best and the newest
  d/a/<account>.jpg   one page's picture
  d/t/<post id>.jpg   a post's picture (scripts/dash_links.py)

Two logs live beside them:
  views.json          {accounts: {account: {day: [all-time views at the end of that New York day, moved]}}}: what "views in
                      the last 7 days" is counted from. When the first numbers of a post arrive days after it went out
                      (a token that could not read them until then), its views are moved from the day they arrived to
                      the day the post went out: `moved` is what that adds to, or takes from, the day's rise.
  links.json          {post id: its address on Instagram} (scripts/dash_links.py)

A file is only rewritten when what it says changed, so a quiet run changes nothing in the repository.
"""
from __future__ import annotations

import base64
import json
import os
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

NY = ZoneInfo('America/New_York')
NETWORKS = ('instagram', 'youtube', 'tiktok')
BOOKED = {'queued', 'scheduled', 'claimed', 'held', 'publishing'}
DAYS = 30                 # days of the views line
KEEP_LOG = 400            # days kept in views.json
LATE_DAYS = 2             # a post this old whose first numbers only arrive now did not get those views today
BEST, NEWEST = 150, 150   # posts kept in a page's own file (its totals always count every post)
TOP, LATEST = 40, 240
WINDOWS = {'day': 1, 'week': 7, 'month': 30, 'all': None}


def _load(path, default):
    try:
        with open(path) as f: return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data, same=lambda d: d):
    """Write JSON when it says something new. `same` strips what may differ without being news (the time it was made)."""
    text = json.dumps(data, separators=(',', ':'), ensure_ascii=False)
    old = _load(path, None)
    if old is not None and same(old) == same(json.loads(text)): return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w') as f: f.write(text)
    os.replace(path + '.tmp', path)
    return True


def when(r):
    s = r.get('posted') or r.get('due')
    if not s: return None
    try:
        d = datetime.fromisoformat(str(s).replace('Z', '+00:00'))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def views(r):
    return (r.get('m') or {}).get('views')


def slim(r, links, thumbs):
    """A post as the page needs it, empty fields left out."""
    m = r.get('m') or {}
    cap = (r.get('caption') or '').strip()
    out = dict(id=r['id'], a=r['account'], t=r.get('posted') or r.get('due'), st=r.get('status'), song=r.get('song'), what=r.get('what'),
               style=r.get('style'), cap=cap.split('\n')[0][:140], video=r.get('video'), image=r.get('image'),
               link=r.get('link') or links.get(r['id']), pic=1 if r['id'] in thumbs else None, trial=1 if r.get('trial') else None,
               pick=1 if r.get('lineup') else None, via=r.get('via'), err=r.get('error'), at=r.get('mt') if m else None)
    out['m'] = {k: (int(v) if float(v).is_integer() else round(v, 1)) for k, v in m.items() if v is not None}
    return {k: v for k, v in out.items() if v not in (None, '', {})}


def log_views(log, totals, late, day):
    """Today's row of the log for every page: its all-time total now. late: [(page, day it went out, views)] for posts whose
    first numbers came days after them."""
    for name, total in totals.items():
        rows = log.setdefault(name, {})
        rows[day] = [int(total), (rows.get(day) or [0, 0])[1]]
        for d in sorted(rows)[:-KEEP_LOG]: del rows[d]
    for name, out, n in late:
        rows = log[name]; out = min(out, day)
        eve = (date.fromisoformat(out) - timedelta(days=1)).isoformat()
        for d in (eve, out):                    # a day the log missed, or from before the page was in it
            if d not in rows: rows[d] = [max((rows[x][0] for x in rows if x < d), default=0), 0]
        rows[day][1] -= int(n); rows[out][1] += int(n)


def gains(rows, today, n=DAYS):
    """Views gained on each of the last n New York days, oldest first; None for a day the log does not know."""
    out = {}
    days = sorted(rows or {})
    for prev, d in zip(days, days[1:]):
        out[d] = max(0, rows[d][0] - rows[prev][0] + rows[d][1])
    return [out.get((today - timedelta(days=n - 1 - i)).isoformat()) for i in range(n)]


def write(out_dir, posts, accounts, extra, old_posts, not_counted, now=None):
    """posts: every counted post ever recorded (rows of dash_data.main). accounts: data.json's accounts. extra: the YouTube
    and TikTok accounts [{name, handle, network}]. old_posts: the posts of the data.json this run replaces."""
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(NY).date()
    d = os.path.join(out_dir, 'd')
    links = _load(os.path.join(out_dir, 'links.json'), {}).get('links') or {}
    tdir = os.path.join(d, 't')
    thumbs = {f[:-4] for f in os.listdir(tdir) if f.endswith('.jpg')} if os.path.isdir(tdir) else set()
    pages = [dict(a, network='instagram') for a in accounts] + [dict(a) for a in extra]
    net = {a['name']: a['network'] for a in pages}
    posts = [r for r in posts if r.get('account') in net]
    timed = sorted(((when(r), r) for r in posts if when(r)), key=lambda x: x[0], reverse=True)
    out = [(t, r) for t, r in timed if r['status'] == 'published']
    ranked = sorted((x for x in out if views(x[1]) is not None), key=lambda x: -views(x[1]))
    by = {a: dict(out=[], all=[]) for a in net}
    for t, r in timed: by[r['account']]['all'].append((t, r))
    for t, r in out: by[r['account']]['out'].append((t, r))
    row = lambda r: slim(r, links, thumbs)

    totals = {a: sum(views(r) or 0 for _, r in by[a]['out']) for a in net}
    known = {p['id'] for p in old_posts if views(p) is not None}
    late = []
    if old_posts:
        for t, r in out:
            if views(r) and r['id'] not in known and timedelta(days=LATE_DAYS) < now - t < timedelta(days=59):
                late.append((r['account'], t.astimezone(NY).date().isoformat(), views(r)))
    log_path = os.path.join(out_dir, 'views.json')
    log = _load(log_path, {}).get('accounts') or {}
    log_views(log, totals, late, today.isoformat())
    save(log_path, dict(accounts=log))

    week = now - timedelta(days=7)
    summary = []
    for a in pages:
        name = a['name']; mine = by[name]
        wk = [(t, r) for t, r in mine['out'] if t >= week]
        got = sorted(views(r) for _, r in wk if views(r) is not None)
        booked = sorted((x for x in mine['all'] if x[1]['status'] in BOOKED), key=lambda x: x[0])
        # Instagram answered nothing for a whole day: every post of the last 24 h is without numbers although the oldest
        # went out over 6 h ago, so the 3-hourly read has had its turn. Pages posted through Buffer are read once a day.
        day = [(t, r) for t, r in mine['out'] if t >= now - timedelta(days=1) and not r.get('via')]
        denied = bool(day) and any(now - t > timedelta(hours=6) for t, _ in day) and not any(views(r) is not None for _, r in day)
        line = gains(log.get(name), today)
        best = max((r for _, r in mine['out'] if views(r)), key=views, default=None)
        s = dict(name=name, handle=a.get('handle') or name, network=a['network'], total=int(totals[name]), posts=len(mine['out']),
                 counted=sum(views(r) is not None for _, r in mine['out']), days=line, today=line[-1] or 0,
                 week=sum(v or 0 for v in line[-7:]), month=sum(v or 0 for v in line),
                 followers=a.get('followers'), followers_7d=a.get('followers_7d'), followers_since=a.get('followers_since'),
                 best=row(best) if best else None, posts7=len(wk), median7=got[len(got) // 2] if got else None,
                 booked=len(booked), ready=sum(r['status'] == 'pending' for _, r in mine['all']),
                 failed7=sum(r['status'] == 'failed' and t >= week for t, r in mine['all']), denied=len(day) if denied else None,
                 last=mine['out'][0][1].get('posted') if mine['out'] else None, numbers_at=a.get('numbers_at'),
                 taps7=a.get('taps7'), bio_off=a.get('link') if a.get('bio_tracked') is False else None, url=a.get('url'))
        pic = a.get('pfp') or ''
        if pic.startswith('data:image/') and ';base64,' in pic:
            raw = base64.b64decode(pic.split(',', 1)[1]); path = os.path.join(d, 'a', name + '.jpg')
            s['pic'] = (a.get('pfp_at') or 'x')[:10]
            try:
                with open(path, 'rb') as f: have = f.read()
            except OSError: have = b''
            if have != raw:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'wb') as f: f.write(raw)
        summary.append({k: v for k, v in s.items() if v is not None})
        keep = {r['id']: r for _, r in sorted((x for x in mine['out'] if views(x[1]) is not None), key=lambda x: -views(x[1]))[:BEST]}
        keep.update({r['id']: r for _, r in mine['out'][:NEWEST]})
        save(os.path.join(d, 'p', name + '.json'), dict(name=name, posts=[row(r) for r in keep.values()], of=len(mine['out']),
                                                       next=[row(r) for _, r in booked[:5]]))

    lists, rows = {}, {}
    for n in NETWORKS:
        lists[n] = {}
        for w, span in WINDOWS.items():
            pick = [r for t, r in ranked if net[r['account']] == n and views(r) and (span is None or t >= now - timedelta(days=span))][:TOP]
            lists[n][w] = [r['id'] for r in pick]; rows.update({r['id']: r for r in pick})
    save(os.path.join(d, 'top.json'), dict(posts={i: row(r) for i, r in rows.items()}, lists=lists))
    latest = []
    for n in NETWORKS:
        latest += [x for x in timed if x[1]['status'] in ('published', 'failed') and net[x[1]['account']] == n][:LATEST]
    latest.sort(key=lambda x: x[0], reverse=True)
    save(os.path.join(d, 'latest.json'), dict(posts=[row(r) for _, r in latest], limit=LATEST))
    coming = sorted((x for x in timed if x[1]['status'] in BOOKED), key=lambda x: x[0])
    ready = sorted((x for x in timed if x[1]['status'] == 'pending'), key=lambda x: x[0])
    save(os.path.join(d, 'next.json'), dict(posts=[row(r) for _, r in coming], ready=[row(r) for _, r in ready]))

    data = dict(generated=now.isoformat().replace('+00:00', 'Z'), day=today.isoformat(), accounts=summary,
                blew=[row(rows[i]) for n in NETWORKS for i in lists[n]['week'][:5]], next=[row(r) for n in NETWORKS for _, r in [x for x in coming if net[x[1]['account']] == n][:4]],
                numbers_at=max((r['mt'] for _, r in out if r.get('mt')), default=None),
                first=min((t for t, _ in out), default=now).astimezone(NY).date().isoformat(),
                since=min((x for v in log.values() for x in v), default=None), not_counted=not_counted)
    save(os.path.join(d, 'summary.json'), data, same=lambda s: {k: v for k, v in s.items() if k != 'generated'})
    return data
