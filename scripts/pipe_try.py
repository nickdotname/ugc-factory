"""Read-only: can the stored tokens reach the two repaired pages; and how many of our own comments carry a reply from the same page. Counts only."""
import collections, json, os, datetime, requests, yaml
B = 'https://graph.facebook.com/v27.0/'
acc = [a for a in yaml.safe_load(open('accounts.yaml'))['accounts'] if a.get('provider') == 'instagram']
pages = json.loads(os.environ.get('IG_PAGE_TOKENS') or '{}')
print('now', datetime.datetime.now(datetime.timezone.utc).isoformat()[:19])
def get(path, tok, **p): return requests.get(B + path, params=p, headers={'Authorization': 'Bearer ' + tok}, timeout=60).json()
for a in acc:
    if a['name'] in ('her_ig', 'cinema_ig'):
        uid = str(a['channel_id'])
        for label, tok in (('slot ' + a['api_key_secret'], os.environ.get(a['api_key_secret'], '')), ('page token', pages.get(uid, ''))):
            if not tok: print('REACH', a['name'], label, 'none stored'); continue
            r = get(uid, tok, fields='username,media_count'); e = r.get('error') or {}
            q = get(uid + '/content_publishing_limit', tok, fields='quota_usage'); print('REACH', a['name'], label, r.get('username') or 'NO code %s %s' % (e.get('code'), str(e.get('message'))[:110]), '| publishing', 'ok' if q.get('data') else 'no')
r = get('me/accounts', os.environ['IG_TOKEN'], fields='name,instagram_business_account{id,username}', limit=100)
print('PAGES without instagram:', [p['name'] for p in r.get('data', []) if not p.get('instagram_business_account')], '| cinema linked:', any((p.get('instagram_business_account') or {}).get('id') == '17841474330049873' for p in r.get('data', [])))
tot = collections.Counter(); noauthor = collections.Counter()
for a in acc:
    uid = str(a['channel_id']); tok = pages.get(uid) or os.environ.get(a['api_key_secret'], '')
    r = get(uid + '/media', tok, limit=25, fields='timestamp,comments.limit(50){username,from,timestamp,replies.limit(20){username,from,timestamp}}')
    if r.get('error'): print(a['name'], 'ERR', r['error'].get('code')); continue
    me = get(uid, tok, fields='username').get('username')
    who = lambda c: (c.get('username') or (c.get('from') or {}).get('username'), str((c.get('from') or {}).get('id')))
    c = collections.Counter(); own = 0
    for m in r.get('data', []):
        for k in (m.get('comments') or {}).get('data', []):
            if who(k) == (None, 'None'): noauthor[a['name']] += 1
            mine = me in who(k) or uid in who(k); own += mine
            for q in (k.get('replies') or {}).get('data', []):
                if mine and (me in who(q) or uid in who(q)): c[q['timestamp'][:13]] += 1
    tot.update(c); print(a['name'], me, 'own comments', own, 'self-replies', sum(c.values()), 'last', max(c, default='-'))
print('TOTAL', dict(sorted(tot.items()))); print('no author', dict(noauthor))
