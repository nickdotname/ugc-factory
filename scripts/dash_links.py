#!/usr/bin/env python3
"""Each post's address on Instagram, and a small picture of the ones people watched, for the dashboard.

Instagram gives a post's web address (`permalink`) and its cover (`thumbnail_url`) only when asked with the account's own
token, so scripts/dash_data.py asks for a few posts on every refresh, the most watched first, and never for the same post
twice: links in cqdash/links.json, pictures (108 px wide, about 4 kB) in cqdash/d/t/. Read-only.

It runs inside the publish job, so it is bounded: PER_RUN posts, SECONDS in all, one request per account, and an account
that refuses is left alone until the next day.
"""
from __future__ import annotations

import io
import json
import os
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

HOSTS = {'instagram': 'https://graph.instagram.com/v27.0/', 'facebook': 'https://graph.facebook.com/v27.0/'}
PER_RUN = 40
SECONDS = 8
PIC_VIEWS = 500            # a post with fewer views gets a link and no picture: the repository stays small
UA = 'Mozilla/5.0 (ugc-factory dashboard)'


def _get(url, token=None):
    head = {'User-Agent': UA, **({'Authorization': 'Bearer ' + token} if token else {})}
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=5) as r: return r.read()


def _load(path, default):
    try:
        with open(path) as f: return json.load(f)
    except (OSError, ValueError):
        return default


def picture(raw):
    from PIL import Image
    im = Image.open(io.BytesIO(raw)).convert('RGB'); im.thumbnail((108, 192))
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=70, optimize=True); return buf.getvalue()


def fetch(root, folder, accounts, posts, now=None):
    """Returns how many links were added. Without tokens in the environment (a laptop, the tests) it does nothing."""
    try: page_tokens = json.loads(os.environ.get('IG_PAGE_TOKENS') or '{}')
    except ValueError: page_tokens = {}
    acc = {}
    for a in accounts:
        if a.get('provider') != 'instagram' or not a.get('channel_id'): continue
        tok = (page_tokens.get(str(a['channel_id'])) if a.get('login') == 'facebook' else None) or os.environ.get(a.get('api_key_secret') or '')
        if tok: acc[a['name']] = (HOSTS.get(a.get('login') or 'instagram'), tok)
    if not acc: return 0
    path = os.path.join(folder, 'links.json'); store = _load(path, {})
    links = store.setdefault('links', {}); refused = store.setdefault('refused', {})
    today = (now or datetime.now(timezone.utc)).date().isoformat(); end = time.monotonic() + SECONDS
    tdir = os.path.join(folder, 'd', 't'); nopic = store.setdefault('nopic', [])
    seen = lambda r: (r.get('m') or {}).get('views') or 0
    # a post that took off after its link was read is asked for once more, for its picture
    todo = lambda r: r['id'] not in links or (seen(r) >= PIC_VIEWS and links[r['id']] and r['id'] not in nopic
                                              and not os.path.exists(os.path.join(tdir, r['id'] + '.jpg')))
    want = [r for r in posts if r['status'] == 'published' and r['id'].startswith('igo-') and r['account'] in acc
            and refused.get(r['account']) != today and todo(r)]
    want.sort(key=lambda r: -seen(r))
    groups, before, had = {}, json.dumps(store, sort_keys=True), len(links)
    for r in want[:PER_RUN]:
        media = _load(os.path.join(root, 'outbox', r['id'] + '.json'), {}).get('media_id')
        if media: groups.setdefault(r['account'], {})[str(media)] = r
        else: links[r['id']] = ''                      # nothing to ask for: do not come back to it every run
    pics = []
    for name, group in groups.items():
        if time.monotonic() > end: break
        host, tok = acc[name]
        ask = lambda ids: json.loads(_get(host + '?' + urllib.parse.urlencode(dict(ids=','.join(ids), fields='permalink,thumbnail_url')), tok))
        got, gone = {}, set()
        try: got = ask(group)
        except Exception as e:                         # one deleted post refuses the whole question: ask for a few alone
            for media in list(group)[:3]:
                if time.monotonic() > end: break
                try: got.update(ask([media]))
                except Exception: gone.add(media)
            if not got:                                # never the token: only that it was refused
                print('post links for %s: %s' % (name, str(e)[:120])); refused[name] = today; continue
        for media, r in group.items():
            if media not in got and media not in gone: continue      # not asked yet: next time
            x = got.get(media) or {}; url = x.get('permalink') or ''
            links[r['id']] = url if url.startswith('https://www.instagram.com/') else ''
            if seen(r) >= PIC_VIEWS:
                if x.get('thumbnail_url'): pics.append((r['id'], x['thumbnail_url']))
                else: nopic.append(r['id'])

    def one(job):
        pid, url = job; dest = os.path.join(tdir, pid + '.jpg')
        if time.monotonic() > end or os.path.exists(dest): return
        try:
            raw = picture(_get(url)); os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as f: f.write(raw)
        except Exception as e:
            print('picture of %s: %s' % (pid, str(e)[:80])); nopic.append(pid)
    if pics:
        with ThreadPoolExecutor(8) as ex: list(ex.map(one, pics))
    if json.dumps(store, sort_keys=True) != before:
        with open(path + '.tmp', 'w') as f: json.dump(store, f, indent=0, sort_keys=True)
        os.replace(path + '.tmp', path)
    return len(links) - had
