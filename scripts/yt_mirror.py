#!/usr/bin/env python3
"""A page's best Instagram videos, sent to its YouTube channel too.

    python scripts/yt_mirror.py [--dry-run]

For each channel in cqconnect/youtube.json that has an account in accounts.yaml: fills today's and tomorrow's free slots
(SLOTS, New York time) with the page's most watched video of the last six weeks that YouTube has not had yet. Only what
did clearly better than that page usually does (TIMES the page's median, at least FLOOR views); with nothing good enough
the slot stays empty. Never the same style twice in a row while another is there. What was sent is kept in
cqconnect/youtube_sent.json, hand-uploaded ones included, so no video goes up twice.
"""
from __future__ import annotations

import argparse, json, re, statistics, sys, urllib.request, uuid
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parents[1]
NY = ZoneInfo('America/New_York')
SLOTS = (time(12, 30), time(19, 0))
AGE_MIN, AGE_MAX = timedelta(hours=10), timedelta(days=42)          # most of a video's first answer is in by then
TIMES, FLOOR = 2.0, 1000
LISTEN = 'https://listen.closequarters.vip'


def when(text) -> datetime:
    t = datetime.fromisoformat(str(text).replace('Z', '+00:00'))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def words(post: dict) -> tuple[str, str]:
    """(title, description) from an Instagram caption: its first line, the song, the album link, three hashtags."""
    lines = [l.strip() for l in (post.get('caption') or '').split('\n') if l.strip()]
    first = re.sub(r'[<>]', '', re.sub(r'\s*[#@]\S+', '', lines[0] if lines else '')).strip()
    if not first or first.startswith(('🎧', '[')): return '', ''
    title = (first[0].upper() + first[1:])[:95].rstrip()
    tags = list(dict.fromkeys(re.findall(r'#\w+', post.get('caption') or '')))[:3]
    song = '%s by Close Quarters, from the album EDUCATION' % post['song'] if post.get('song') else 'Close Quarters, from the album EDUCATION'
    return title, '\n'.join([title, '', 'Song: %s' % song, LISTEN, '', ' '.join(tags)]).strip()


def candidates(posts: list[dict], page: str, sent: set[str], now: datetime) -> list[dict]:
    """The page's posts worth sending, best first."""
    mine = [p for p in posts if p.get('handle') == page and p.get('status') == 'published' and p.get('posted')]
    seen = [p for p in mine if AGE_MIN <= now - when(p['posted']) <= AGE_MAX and (p.get('m') or {}).get('views') is not None]
    if len(seen) < 5: return []
    bar = max(FLOOR, TIMES * statistics.median(p['m']['views'] for p in seen))
    good = [p for p in seen if p['m']['views'] >= bar and p['id'] not in sent and str(p.get('video') or '').endswith('.mp4') and words(p)[0]]
    return sorted(good, key=lambda p: -p['m']['views'])


def free_slots(taken: list[datetime], now: datetime) -> list[datetime]:
    today = now.astimezone(NY).date()
    all_ = [datetime.combine(today + timedelta(days=d), s, NY) for d in (0, 1) for s in SLOTS]
    return [s for s in all_ if s > now + timedelta(minutes=20) and not any(abs(s - t) < timedelta(hours=3) for t in taken)]


def pick(good: list[dict], last_style, titles: set[str]) -> dict | None:
    fresh = [p for p in good if words(p)[0].lower() not in titles]
    return next((p for p in fresh if p.get('style') != last_style), fresh[0] if fresh else None)


def there(url: str) -> bool:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'Range': 'bytes=0-1', 'User-Agent': 'cq'}), timeout=60) as r: return r.status < 400
    except OSError: return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument('--dry-run', action='store_true'); a = ap.parse_args(argv)
    now = datetime.now(timezone.utc)
    posts = json.loads((ROOT / 'cqdash/data.json').read_text())['posts']
    channels = json.loads((ROOT / 'cqconnect/youtube.json').read_text())['channels']
    accounts = {str(x['channel_id']): x for x in yaml.safe_load((ROOT / 'accounts.yaml').read_text())['accounts'] if x.get('provider') == 'youtube'}
    log = ROOT / 'cqconnect/youtube_sent.json'; sent = json.loads(log.read_text())
    held = [json.loads(f.read_text()) for f in (ROOT / 'outbox').glob('yto-*.json')]
    for c in channels:
        if c['id'] not in accounts: continue
        done = sent.setdefault(c['page'], [])
        taken = [when(h['scheduled_for']) for h in held if h.get('channel_id') == c['id'] and h.get('scheduled_for')]
        good = candidates(posts, c['page'], {d['id'] for d in done}, now)
        for slot in free_slots(taken, now):
            while (p := pick(good, done[-1].get('style') if done else None, {d['title'].lower() for d in done})) and not there(p['video']):
                print('%s: %s is gone, skipped' % (c['page'], p['id'])); good.remove(p)
            if not p: print('%s: nothing good enough for %s' % (c['page'], slot.strftime('%a %H:%M'))); continue
            good.remove(p); title, text = words(p)
            item = dict(id='yto-%s' % uuid.uuid4(), channel_id=c['id'], status='queued', video_url=p['video'], title=title, caption=text,
                        first_comment=None, notify_subscribers=False, scheduled_for=slot.astimezone(timezone.utc).isoformat(),
                        created_at=now.isoformat(), attempts=0)
            done.append(dict(id=p['id'], style=p.get('style'), title=title, at=item['scheduled_for'], views=p['m']['views']))
            print('%s: %s  %s (%d views on Instagram)' % (c['page'], slot.strftime('%a %H:%M'), title, p['m']['views']))
            if not a.dry_run: (ROOT / 'outbox' / (item['id'] + '.json')).write_text(json.dumps(item, indent=2, sort_keys=True, ensure_ascii=False))
    if not a.dry_run: log.write_text(json.dumps(sent, indent=1, ensure_ascii=False) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
