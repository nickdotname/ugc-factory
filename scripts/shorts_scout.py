"""What is blowing up on YouTube Shorts in our niches (2026-12-28, Dylan). Through YouTube's own Data API and nothing else: no page
is opened, no video is downloaded. Three pages a day, three searches each, the past 30 days, most viewed first. A reel that beats
its channel's size by a lot is the interesting one: it was the idea that travelled, not the following.

    python scripts/shorts_scout.py            # today's three pages -> cqdash/shorts.json (14 days kept)
    python scripts/shorts_scout.py retro zoom # these pages

Cost: 100 units a search + 2 small reads, ~1,000 of the project's 10,000 a day. We take the idea and the pacing, never footage."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

import requests

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, 'cqdash', 'shorts.json')
API = 'https://www.googleapis.com/youtube/v3/'
KEEP_DAYS = 14          # YouTube's terms: figures are not kept past 30 days
DAYS, LONGEST, TOP = 30, 90, 12
NICHES = {   # page: three searches. Order = turn; the pages still looking for their format come round first
    'retro': ['brick breaker balls satisfying', 'snake game satisfying', 'falling blocks 3d animation'],
    'nostalgia': ['childhood toys nostalgia', 'marble run', '2000s toys you forgot'],
    'zoom': ['art history facts painting', 'van gogh painting story', 'hidden detail famous painting'],
    'sonic': ['close your eyes headphones test', 'hearing test sound', 'music theory trick'],
    'glitch': ['datamosh', 'glitch effect video', 'pixel sorting'],
    'nyc': ['new york at night', 'nyc subway moment', 'new york city facts'],
    'fourier': ['spirograph drawing', 'fourier drawing', 'pendulum art satisfying'],
    'eyetrick': ['optical illusion', 'which one is moving illusion', 'your brain is lying illusion'],
    'tests8': ['find the odd one out', 'eye test only 1%', 'memory test quick'],
    'races': ['algorithm race simulation', 'which one wins simulation', 'sorting algorithm real life'],
    'petri': ['satisfying cleaning', 'sand cutting satisfying', 'pet creature animation'],
    'physics': ['ball simulation satisfying', 'can it stop simulation', 'bouncing balls music'],
    'illusions': ['rotating illusion', 'ambiguous motion illusion', 'shadow illusion'],
    'psychedelic': ['trippy animation', 'psychedelic visuals', 'surreal 3d animation'],
    'earth': ['satellite timelapse', 'earth data map animation', 'flight map visualization'],
    'whatif': ['animated short story funny', 'roblox style animation story', '3d animation comedy'],
    'math': ['math animation', 'geometry proof visual', 'calculus visualized'],
    'tinycode': ['creative coding', 'code art loop', 'shader art'],
    'ascii': ['ascii art animation', 'terminal animation', 'ascii video'],
    'rubberhose': ['1930s cartoon', 'rubber hose animation', 'vintage cartoon edit'],
}
PER_DAY = 3


def todays(day: dt.date) -> list[str]:
    names = list(NICHES)
    k = (day - dt.date(2026, 12, 28)).days * PER_DAY
    return [names[(k + i) % len(names)] for i in range(PER_DAY)]


def seconds(iso: str) -> int:
    m = re.fullmatch(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    d, h, mi, s = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
    return d * 86400 + h * 3600 + mi * 60 + s


def token() -> str:
    r = requests.post('https://oauth2.googleapis.com/token', timeout=30, data={
        'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
        'refresh_token': os.environ['YT_REFRESH_TOKEN_1'], 'grant_type': 'refresh_token'})
    if r.status_code != 200:
        raise SystemExit('YouTube sign-in refused: %s' % r.json().get('error', r.status_code))
    return str(r.json()['access_token'])


def get(what: str, tok: str, **params: object) -> list[dict]:
    r = requests.get(API + what, params=params, headers={'Authorization': 'Bearer ' + tok}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError('%s: %s' % (what, (r.json().get('error') or {}).get('message', r.status_code)))
    return list(r.json().get('items', []))


def rank(videos: list[dict], subs: dict[str, int]) -> list[dict]:
    """Short ones only, one per channel, those that outgrew their channel first."""
    rows = []
    for v in videos:
        s, n = v['snippet'], int(v.get('statistics', {}).get('viewCount', 0))
        length = seconds(v['contentDetails']['duration'])
        if not 3 <= length <= LONGEST:
            continue
        size = subs.get(s['channelId'], 0)
        rows.append({'url': 'https://www.youtube.com/shorts/' + v['id'], 'title': s['title'][:120], 'channel': s['channelTitle'],
                     'views': n, 'subs': size, 'times': round(n / max(size, 1000), 1), 'seconds': length, 'posted': s['publishedAt'][:10]})
    rows.sort(key=lambda r: -(r['views'] * min(r['times'], 50) ** .5))
    seen: set[str] = set()
    return [r for r in rows if not (r['channel'] in seen or seen.add(r['channel']))][:TOP]


def scout(page: str, tok: str, now: dt.datetime) -> list[dict]:
    ids: list[str] = []
    after = (now - dt.timedelta(days=DAYS)).strftime('%Y-%m-%dT%H:%M:%SZ')
    for q in NICHES[page]:
        for it in get('search', tok, part='id', q=q, type='video', videoDuration='short', order='viewCount', publishedAfter=after,
                      maxResults=25, regionCode='US', relevanceLanguage='en'):
            if it['id'].get('videoId') and it['id']['videoId'] not in ids:
                ids.append(it['id']['videoId'])
    videos: list[dict] = []
    for i in range(0, len(ids), 50):
        videos += get('videos', tok, part='snippet,statistics,contentDetails', id=','.join(ids[i:i + 50]))
    chans = sorted({v['snippet']['channelId'] for v in videos})
    subs: dict[str, int] = {}
    for i in range(0, len(chans), 50):
        for c in get('channels', tok, part='statistics', id=','.join(chans[i:i + 50])):
            subs[c['id']] = int(c['statistics'].get('subscriberCount', 0))
    return rank(videos, subs)


def main(argv: list[str]) -> int:
    now = dt.datetime.now(dt.timezone.utc)
    pages = [p for p in argv if p in NICHES] or todays(now.date())
    tok, day, failed = token(), now.date().isoformat(), 0
    try:
        with open(OUT, encoding='utf-8') as fh:
            old = json.load(fh)
    except (OSError, ValueError):
        old = {}
    old = {k: v for k, v in old.items() if k >= (now.date() - dt.timedelta(days=KEEP_DAYS)).isoformat()}
    for p in pages:
        try:
            rows = scout(p, tok, now)
        except RuntimeError as exc:
            print('%s: %s' % (p, exc))
            failed += 1
            continue
        old.setdefault(day, {})[p] = rows
        print('\n== %s' % p)
        for r in rows:
            print('%10d views  %6.1fx  %3ds  %s  %s | %s' % (r['views'], r['times'], r['seconds'], r['url'], r['channel'], r['title']))
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(old, fh, indent=1, ensure_ascii=False)
        fh.write('\n')
    return 1 if failed == len(pages) else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
