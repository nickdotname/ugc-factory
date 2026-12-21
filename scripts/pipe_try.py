"""Read-only: do public view counts (business_discovery) reach the pages whose own token cannot read insights?"""
import glob, json, os, requests, yaml
T = os.environ['IG_TOKEN']; B = 'https://graph.facebook.com/v27.0/'
acc = {a['name']: a for a in yaml.safe_load(open('accounts.yaml'))['accounts']}
H = {'zoom_ig': 'zoom.into.art', 'lowpoly_ig': 'what.if.town', 'date_ig': 'situationship.notes', 'toon_ig': 'math.explainer', 'him_ig': 'grip.tape.thoughts',
     'college_ig': 'dining.hall.philosopher', 'her_ig': 'crying.in.trader.joes', 'races_ig': 'algorithm.races', 'tests8_ig': '8bit.tests', 'notes_ig': 'moth.ate.my.notes',
     'math_ig': 'math.explainers', 'cinema_ig': 'ascii.cinema.tty', 'physics_ig': 'physics.bounce.lab', 'close_quarters_ig': 'close__quarters'}
out = [json.load(open(f)) for f in glob.glob('outbox/igo-*.json')]
for name, h in H.items():
    f = 'business_discovery.username(%s){username,followers_count,media_count,media.limit(50){id,timestamp,like_count,comments_count,view_count,media_product_type}}' % h
    r = requests.get(B + acc['close_quarters_ig']['channel_id'], params={'fields': f}, headers={'Authorization': 'Bearer ' + T}, timeout=60)
    b = r.json(); e = b.get('error')
    if e: print(h, 'ERROR', e.get('code'), str(e.get('message'))[:200]); continue
    bd = b['business_discovery']; m = bd.get('media', {}).get('data', [])
    mine = {i['media_id']: i for i in out if i.get('channel_id') == acc[name]['channel_id'] and i.get('media_id')}
    first = min((x['timestamp'] for x in m), default='')
    recent = [i for i in mine.values() if str(i.get('published_at')) >= first]
    ids = {x['id'] for x in m}
    print(h, 'followers', bd.get('followers_count'), 'media', len(m), 'with views', sum('view_count' in x for x in m), '| ours since first', len(recent),
          'matched', sum(i['media_id'] in ids for i in recent), 'trials', sum(bool(i.get('trial')) for i in recent), 'trials matched', sum(bool(i.get('trial')) and i['media_id'] in ids for i in recent),
          'x-app-usage', r.headers.get('x-app-usage'))
    print('   ', [(x['timestamp'][5:16], x.get('view_count'), x.get('like_count'), x.get('comments_count')) for x in m[:12]])
