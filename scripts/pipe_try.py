"""Read-only: every page's public view counts through business_discovery (official API), as one JSON line a page."""
import datetime, json, os, requests, yaml
T = os.environ['IG_TOKEN']; B = 'https://graph.facebook.com/v27.0/'
acc = {a['name']: a for a in yaml.safe_load(open('accounts.yaml'))['accounts']}
src = open('scripts/dash_data.py').read(); i = src.index('HANDLES = {'); H = eval(src[i + 10:src.index('}', i) + 1])
print('now', datetime.datetime.now(datetime.timezone.utc).isoformat())
for name, h in H.items():
    after = ''; rows = []; head = {}
    for _ in range(4):
        f = 'business_discovery.username(%s){id,username,name,followers_count,media_count,media.limit(50)%s{id,timestamp,permalink,like_count,comments_count,view_count}}' % (h, after)
        b = requests.get(B + acc['close_quarters_ig']['channel_id'], params={'fields': f}, headers={'Authorization': 'Bearer ' + T}, timeout=60).json()
        if b.get('error'): print('ERR', h, b['error'].get('code'), str(b['error'].get('message'))[:160]); break
        bd = b['business_discovery']; head = {k: bd.get(k) for k in ('id', 'followers_count', 'media_count')}; m = bd.get('media') or {}
        rows += [[x['id'], x['timestamp'], x.get('view_count'), x.get('like_count'), x.get('comments_count'), x.get('permalink')] for x in m.get('data', [])]
        c = ((m.get('paging') or {}).get('cursors') or {}).get('after')
        if not c: break
        after = '.after(%s)' % c
    print('PAGE', json.dumps([name, h, head, rows], separators=(',', ':')))
