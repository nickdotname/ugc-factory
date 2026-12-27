#!/usr/bin/env python3
"""A page's best Instagram videos on its Facebook Page too: a two-week test (docs/brain/playbooks/facebook-test.md).

    python scripts/fb_mirror.py check                 may the token post, and to which Pages? (reads only)
    python scripts/fb_mirror.py plan [--preview N]    fill today's and tomorrow's free slots; --preview prints N picks, writes nothing
    python scripts/fb_mirror.py upload                send the files of what is due to Facebook. Nobody can see them yet
    python scripts/fb_mirror.py publish               make what is uploaded public
    python scripts/fb_mirror.py numbers               each post's views, reach and watch time, and the Page's followers
    python scripts/fb_mirror.py report                Facebook beside Instagram, and what that means

It stands apart from the Instagram publisher on purpose: its own token (FB_TOKEN), its own workflow, its own list
(cqconnect/facebook_posts.json) and no line in accounts.yaml or src/, so nothing that breaks here can stop an Instagram post.

No video goes up twice. Facebook gives an upload its id before anything is public, and the workflow commits that id
between `upload` and `publish`; a run that died half way asks Facebook what became of that id instead of starting again.
Nothing is sent while cqconnect/facebook.json says live: false, nor after `days` days from the first post.
"""
from __future__ import annotations

import argparse, json, os, re, statistics, sys, tempfile, time as clock, uuid
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from yt_mirror import AGE_MAX, AGE_MIN, NY, when  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CONFIG, POSTS = ROOT / 'cqconnect/facebook.json', ROOT / 'cqconnect/facebook_posts.json'
V = 'v27.0'
GRAPH, UPLOAD = 'https://graph.facebook.com/%s/' % V, 'https://rupload.facebook.com/video-upload/%s/' % V
NEEDS = ('pages_manage_posts', 'pages_read_engagement', 'pages_show_list')
FLOOR = 1000                              # views on Instagram a video needs before it is worth sending
COPY_WAIT = timedelta(days=7)             # the same dish again, as on Instagram (docs/brain/learning.md, Variety 6)
MAX_LATE = timedelta(hours=6)
TRIES = 3
RIPE = timedelta(days=2)                  # a post is judged once it is this old
# digital.petri.dish's own first two weeks on Instagram (2026-11-24 to 12-07): 36 posts, median 232 views, 9 of 36 past 1,000
START_SHARE, STOP_SHARE = 0.25, 0.08
INSIGHTS = {'blue_reels_play_count': 'views', 'fb_reels_total_plays': 'plays', 'post_impressions_unique': 'reach',
            'post_video_avg_time_watched': 'watch_ms', 'post_video_followers': 'follows'}


class Refused(Exception):
    """Facebook answered and said no."""


# ---------------------------------------------------------------- what to send

def dish(p: dict) -> str:
    """What the video shows. 'rings' was the only pattern before patterns had names, so the two spellings are one dish."""
    return '%s: %s' % (p.get('style'), re.sub(r' · rings$', '', p.get('what') or ''))


def stuff(p: dict) -> str:
    """The material, for not showing two sands in a row."""
    parts = (p.get('what') or '').split(' · ')
    return parts[2] if p.get('style') == 'satisfy' and len(parts) > 2 else str(p.get('style'))


def words(p: dict) -> str:
    """The Facebook caption: Instagram's first line, the song by name (an @ of Instagram's leads nowhere here), three tags."""
    lines = [l.strip() for l in (p.get('caption') or '').split('\n') if l.strip()]
    first = re.sub(r'\s*[#@]\S+', '', lines[0] if lines else '').strip()
    if not first or first.startswith(('🎧', '[')) or not p.get('song'): return ''
    tags = list(dict.fromkeys(re.findall(r'#\w+', p.get('caption') or '')))
    tags = tags[:2] + ['#simulation'] if '#simulation' in tags[2:] else tags[:3]            # says on every one that it is computer-made
    return '\n'.join([first, '🎧 %s by Close Quarters, from the album EDUCATION' % p['song'], ' '.join(tags)]).strip()


def candidates(posts: list[dict], page: str, now: datetime) -> list[dict]:
    """The page's proven videos, best first. Only what a style made: a film of a series makes no sense on its own."""
    good = [p for p in posts if p.get('handle') == page and p.get('status') == 'published' and p.get('posted') and p.get('style') and p.get('what')
            and AGE_MIN <= now - when(p['posted']) <= AGE_MAX and ((p.get('m') or {}).get('views') or 0) >= FLOOR
            and p.get('style') != 'sides' and str(p.get('video') or '').endswith('.mp4') and words(p)]
    return sorted(good, key=lambda p: -p['m']['views'])


def pick(good: list[dict], sent: list[dict], slot: datetime) -> dict | None:
    """The most watched one that is not a copy of anything within a week, nor (while there is a choice) the material of the two before it."""
    used = {s['source'] for s in sent}
    lines = {s['caption'].split('\n')[0].lower() for s in sent}
    recent = {s['dish'] for s in sent if abs(slot - when(s['slot'])) < COPY_WAIT}
    before = [s['stuff'] for s in sorted(sent, key=lambda s: s['slot']) if when(s['slot']) < slot][-2:]
    fresh = [p for p in good if p['id'] not in used and dish(p) not in recent and words(p).split('\n')[0].lower() not in lines]
    return next((p for keep in (before, before[-1:], []) for p in fresh if stuff(p) not in keep), None)      # better a sand again than an empty slot


def free_slots(sent: list[dict], cfg: dict, now: datetime, days: int = 2) -> list[datetime]:
    """Open slots from now on, never past the end of the test."""
    today = now.astimezone(NY).date()
    times = [time.fromisoformat(s) for s in cfg['slots']]
    taken = {when(s['slot']) for s in sent}
    out = [datetime.combine(today + timedelta(days=d), t, NY).astimezone(timezone.utc) for d in range(days) for t in times]
    out = [s for s in out if s > now + timedelta(minutes=10) and s not in taken]
    return [s for s in out if s < min([*taken, *out]) + timedelta(days=cfg['days'])]


def there(url: str) -> bool:
    try: return requests.get(url, headers={'Range': 'bytes=0-1'}, timeout=60, stream=True).status_code < 400
    except requests.RequestException: return False


def item(p: dict, page: str, slot: datetime) -> dict:
    return dict(id='fbo-%s' % uuid.uuid4(), page=page, source=p['id'], status='queued', slot=slot.isoformat(), dish=dish(p), stuff=stuff(p),
                caption=words(p), video=p['video'], ig_views=p['m']['views'], tries=0)


def plan(posts: list[dict], data: list[dict], cfg: dict, now: datetime, preview: int = 0, exists=None) -> list[dict]:
    new = []
    for c in cfg['pages']:
        good = candidates(data, c['page'], now)
        mine = [s for s in posts if s['page'] == c['page'] and s['status'] != 'dropped']
        slots = free_slots(mine, cfg, now, days=cfg['days'] + 1 if preview else 2)
        for slot in slots[:preview] if preview else slots:
            while (p := pick(good, mine, slot)) and not (exists or there)(p['video']): good.remove(p)
            if not p: print('%s: nothing good enough for %s' % (c['page'], slot.astimezone(NY).strftime('%a %b %d %H:%M'))); continue
            it = item(p, c['page'], slot); mine.append(it); new.append(it)
            print('%s: %s  %-38s %7d on Instagram  %s' % (c['page'], slot.astimezone(NY).strftime('%a %b %d %H:%M'), it['dish'], it['ig_views'], it['caption'].split('\n')[0]))
    return new


# ---------------------------------------------------------------- Facebook

def call(method: str, url: str, token: str, **kw) -> dict:
    """One request. The token goes in a header, never in the address, and never into an error."""
    kw.setdefault('timeout', 60)
    headers = {'Authorization': 'OAuth ' + token, **kw.pop('headers', {})}
    try: r = requests.request(method, url if url.startswith('http') else GRAPH + url, headers=headers, **kw)
    except requests.RequestException as exc: raise ConnectionError(type(exc).__name__) from None
    try: body = r.json()
    except ValueError: body = {}
    e = body.get('error') if isinstance(body, dict) else None
    if e or r.status_code >= 400:
        e = e if isinstance(e, dict) else {}
        said = ('%s (code %s/%s, http %s)' % (e.get('message') or 'no reason given', e.get('code'), e.get('error_subcode'), r.status_code)).replace(token, '[token]')
        if r.status_code >= 500 or e.get('is_transient'): raise ConnectionError(said[:300])
        raise Refused(said[:300])
    return body


def pages(user_token: str) -> dict[str, dict]:
    """{Instagram id: its Facebook Page with the Page's own token}, for every Page this token manages."""
    out, url, params = {}, 'me/accounts', dict(fields='id,name,tasks,access_token,followers_count,instagram_business_account{id}', limit=100)
    while url:
        body = call('GET', url, user_token, params=params)
        for p in body.get('data') or []:
            ig = (p.get('instagram_business_account') or {}).get('id')
            if ig and p.get('access_token'):
                mask(p['access_token']); out[str(ig)] = p
        url, params = (body.get('paging') or {}).get('next'), None
        if url: url = re.sub(r'([?&])access_token=[^&]*&?', r'\1', url)      # it is in the header already
    return out


def mask(v: str) -> None:
    if v and os.environ.get('GITHUB_ACTIONS'): print('::add-mask::' + v, flush=True)


def ours(cfg: dict) -> dict[str, dict]:
    token = os.environ.get('FB_TOKEN', '').strip()
    if not token: raise SystemExit('FB_TOKEN is not set: Dylan opens connect.closequarters.vip/connect/fb once (docs/brain/playbooks/facebook-test.md)')
    mask(token)
    all_ = pages(token)
    got = {c['page']: all_[c['ig_id']] for c in cfg['pages'] if c['ig_id'] in all_}
    for c in cfg['pages']:
        if c['page'] not in got: print('%s: this token does not manage its Facebook Page' % c['page'])
    return got


def check(cfg: dict) -> int:
    have = {p['permission'] for p in call('GET', 'me/permissions', os.environ.get('FB_TOKEN', '').strip() or 'none').get('data') or [] if p.get('status') == 'granted'}
    missing = [n for n in NEEDS if n not in have]
    got = ours(cfg)
    for name, p in got.items(): print('%s: Page "%s" (%s), %s followers, may post: %s' % (name, p['name'], p['id'], p.get('followers_count'), 'CREATE_CONTENT' in (p.get('tasks') or [])))
    print('missing permissions: %s' % (', '.join(missing) or 'none'))
    if 'read_insights' not in have: print('no read_insights: posts go out, but views and watch time cannot be read')
    return 1 if missing or len(got) < len(cfg['pages']) else 0


def state(video_id: str, token: str) -> tuple[str, str]:
    """('live' | 'ready' | 'working' | 'error', detail) for an uploaded video."""
    s = call('GET', video_id, token, params=dict(fields='status')).get('status') or {}
    phase = lambda n: (s.get(n + '_phase') or {})  # noqa: E731
    for n in ('uploading', 'processing', 'publishing'):
        if phase(n).get('status') == 'error' or phase(n).get('errors') or phase(n).get('error'):
            return 'error', json.dumps(phase(n).get('errors') or phase(n).get('error') or n)[:300]
    if s.get('video_status') == 'error': return 'error', 'Facebook could not use the file'
    if phase('publishing').get('status') == 'complete': return 'live', ''
    if phase('publishing').get('status') == 'in_progress': return 'working', 'publishing'
    if phase('uploading').get('status') == 'complete' or s.get('video_status') in ('upload_complete', 'ready'): return 'ready', ''
    return 'working', str(s.get('video_status'))


def due(posts: list[dict], status: str, now: datetime) -> list[dict]:
    return [p for p in posts if p['status'] == status and when(p['slot']) <= now]


def failed(p: dict, why: str, drop: bool = False) -> None:
    p['tries'] += 1; p['error'] = why
    print('%s: %s' % (p['dish'], why))
    if drop or p['tries'] >= TRIES: p['status'] = 'dropped'


def upload(posts: list[dict], cfg: dict, now: datetime) -> int:
    """Files up, nothing public. Each gets the id that `publish` finishes."""
    bad = 0; waiting = due(posts, 'queued', now)
    if not waiting: return 0
    where = ours(cfg)
    for p in waiting:
        if now - when(p['slot']) > MAX_LATE: failed(p, 'its slot passed more than six hours ago', drop=True); continue
        if p['page'] not in where: bad += 1; continue
        page = where[p['page']]; token = page['access_token']
        try:
            with tempfile.NamedTemporaryFile(suffix='.mp4') as f:
                with requests.get(p['video'], timeout=300, stream=True) as r:
                    r.raise_for_status()
                    for chunk in r.iter_content(1 << 20): f.write(chunk)
                f.flush(); size = os.path.getsize(f.name)
                video = str(call('POST', page['id'] + '/video_reels', token, data=dict(upload_phase='start')).get('video_id') or '')
                if not video.isdigit(): raise Refused('Facebook gave no video id')
                f.seek(0)
                call('POST', UPLOAD + video, token, data=f, headers={'offset': '0', 'file_size': str(size)}, timeout=900)
            p.update(status='uploaded', video_id=video, error=None)
            print('%s: uploaded, not public yet' % p['dish'])
        except (Refused, ConnectionError, requests.RequestException) as exc:
            bad += 1; failed(p, str(exc) if isinstance(exc, (Refused, ConnectionError)) else type(exc).__name__)
    return bad


def publish(posts: list[dict], cfg: dict, now: datetime, wait: float = 10.0, looks: int = 18) -> int:
    bad = 0; waiting = due(posts, 'uploaded', now)
    if not waiting: return 0
    where = ours(cfg)
    for p in waiting:
        if p['page'] not in where: bad += 1; continue
        page = where[p['page']]; token = page['access_token']
        try:
            how, why = state(p['video_id'], token)
            asked = p.get('finished')
            if how in ('ready', 'working') and (not asked or now - when(asked) > timedelta(hours=1)):
                p['finished'] = now.isoformat()                                 # after this the answer is read, and it is asked again only an hour on
                call('POST', page['id'] + '/video_reels', token, data=dict(upload_phase='finish', video_id=p['video_id'], video_state='PUBLISHED', description=p['caption']))
                how = 'working'
            for _ in range(looks):
                if how in ('live', 'error'): break
                clock.sleep(wait); how, why = state(p['video_id'], token)
            if how == 'live':
                p.update(status='published', published=datetime.now(timezone.utc).isoformat(), error=None)
                try: p['link'] = 'https://www.facebook.com' + str(call('GET', p['video_id'], token, params=dict(fields='permalink_url')).get('permalink_url') or '')
                except (Refused, ConnectionError): p['link'] = 'https://www.facebook.com/reel/' + p['video_id']
                print('%s: public, %s' % (p['dish'], p['link']))
            elif how == 'error': bad += 1; failed(p, why, drop=True)
            else: print('%s: Facebook is still working on it; the next run looks again' % p['dish'])
        except Refused as exc: bad += 1; failed(p, str(exc))
        except ConnectionError as exc: bad += 1; p['error'] = str(exc); print('%s: %s; the next run asks what became of it' % (p['dish'], exc))
    return bad


def numbers(posts: list[dict], cfg: dict, now: datetime) -> int:
    out = [p for p in posts if p['status'] == 'published' and (not p.get('read') or now - when(p['read']) > timedelta(hours=5))]
    if not out: return 0
    bad = 0; where = ours(cfg)
    for p in out:
        if p['page'] not in where: continue
        token = where[p['page']]['access_token']
        try: rows = call('GET', p['video_id'] + '/video_insights', token).get('data') or []       # no metric named: one Facebook retired would fail them all
        except (Refused, ConnectionError) as exc: bad += 1; print('%s: %s' % (p['dish'], exc)); continue
        m = {}
        for r in rows:
            v = ((r.get('values') or [{}])[0]).get('value')
            if r.get('name') in INSIGHTS and isinstance(v, (int, float)): m[INSIGHTS[r['name']]] = v
            elif r.get('name') == 'post_video_likes_by_reaction_type' and isinstance(v, dict): m['likes'] = sum(v.values())
            elif r.get('name') == 'post_video_social_actions' and isinstance(v, dict): m.update({k.lower(): n for k, n in v.items() if k in ('COMMENT', 'SHARE')})
        if m: p['m'] = m; p['read'] = now.isoformat()
    for c in cfg['pages']:
        if c['page'] in where and where[c['page']].get('followers_count') is not None: c['followers'] = where[c['page']]['followers_count']
    return bad


def report(posts: list[dict], data: list[dict], cfg: dict, now: datetime) -> dict:
    """What the test says so far, one entry a page."""
    ig = {p['id']: (p.get('m') or {}).get('views') for p in data}; out = {}
    for c in cfg['pages']:
        seen = [p for p in posts if p['page'] == c['page'] and p['status'] == 'published' and now - when(p['published']) >= RIPE and (p.get('m') or {}).get('views') is not None]
        views = [p['m']['views'] for p in seen]; over = sum(v >= 1000 for v in views)
        r = dict(posts=len(seen), median=statistics.median(views) if views else None, total=sum(views), over_1000=over,
                 same_on_instagram=sum(ig.get(p['source']) or p['ig_views'] for p in seen), followers=c.get('followers'))
        if len(seen) < 20: r['verdict'] = 'too early'
        elif over >= START_SHARE * len(seen): r['verdict'] = 'add pages'
        elif over <= STOP_SHARE * len(seen): r['verdict'] = 'stop'
        else: r['verdict'] = 'two more weeks'
        out[c['page']] = r
        for p in sorted(seen, key=lambda p: -p['m']['views']): print('  %7d Facebook  %7d Instagram  %s' % (p['m']['views'], ig.get(p['source']) or p['ig_views'], p['dish']))
        print('%s: %s' % (c['page'], json.dumps(r)))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument('do', choices=('check', 'plan', 'upload', 'publish', 'numbers', 'report'))
    ap.add_argument('--preview', type=int, default=0); a = ap.parse_args(argv)
    now = datetime.now(timezone.utc)
    cfg = json.loads(CONFIG.read_text()); before = json.dumps(cfg); posts = json.loads(POSTS.read_text())
    if a.do == 'check':
        try: return check(cfg)
        except (Refused, ConnectionError) as exc: print('Facebook said no: %s' % exc); return 1
    data = json.loads((ROOT / 'cqdash/data.json').read_text())['posts'] if a.do in ('plan', 'report') else []
    if a.do == 'report': report(posts, data, cfg, now); return 0
    if a.do == 'plan' and a.preview: plan(posts, data, cfg, now, a.preview); return 0
    if a.do != 'numbers' and not cfg['live']: print('cqconnect/facebook.json says live: false; nothing is sent'); return 0
    if a.do == 'plan': posts += plan(posts, data, cfg, now); bad = 0
    else:
        try: bad = dict(upload=upload, publish=publish, numbers=numbers)[a.do](posts, cfg, now)
        except (Refused, ConnectionError) as exc: print('Facebook said no: %s' % exc); bad = 1
    POSTS.write_text(json.dumps(posts, indent=1, ensure_ascii=False) + '\n')
    if json.dumps(cfg) != before: CONFIG.write_text(json.dumps(cfg, indent=1, ensure_ascii=False) + '\n')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
