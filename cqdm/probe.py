"""What does Meta really give our app for the comment-to-DM page?  python cqdm/probe.py   (cqdm.yml, job "probe")

Read only, except one send addressed to a comment that does not exist: Meta's answer to it says whether we may send at all
(a permission error) or not (an error about the comment). Nobody can receive it. Prints counts, field names and error
codes; never a token, a name, an id of a person or a word anybody wrote.
"""
import json, os, sys, urllib.error, urllib.parse, urllib.request

APP = '1880800686386898'
FB, IG = 'https://graph.facebook.com/v25.0/', 'https://graph.instagram.com/v25.0/'


def ask(url, token, body=None, **params):
    if params: url += '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=40) as r: return json.load(r)
    except urllib.error.HTTPError as exc:
        try: return {'error': json.load(exc).get('error') or {}}
        except ValueError: return {'error': {'message': 'HTTP %s' % exc.code}}
    except Exception as exc: return {'error': {'message': type(exc).__name__}}


def why(d, *hide):
    e = d['error']; s = '%s (code %s/%s)' % (e.get('message'), e.get('code'), e.get('error_subcode'))
    for h in hide: s = s.replace(h, '[hidden]')
    return s[:300]


def main():
    rules = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rules.json')))
    uid, token, secret = rules['ig_id'], os.environ['IG_TOKEN'].strip(), os.environ['META_APP_SECRET'].strip()
    app = '%s|%s' % (APP, secret); hide = (token, secret)
    d = ask(FB + 'debug_token', app, input_token=token)
    if 'error' in d: print('debug_token:', why(d, *hide))
    else:
        d = d['data']; print('token: type %s, valid %s, app is ours %s, expires %s' % (d.get('type'), d.get('is_valid'), d.get('app_id') == APP, d.get('expires_at')))
        print('  permissions:', ' '.join(sorted(d.get('scopes') or [])))
    d = ask(FB + APP, app, fields='name,link,category'); print('app:', why(d, *hide) if 'error' in d else d.get('name'))
    d = ask(FB + APP + '/subscriptions', app)
    if 'error' in d: print('app webhooks:', why(d, *hide))
    else:
        print('app webhooks: %d' % len(d['data']))
        for s in d['data']: print('  %s active=%s host=%s fields=%s' % (s.get('object'), s.get('active'), urllib.parse.urlparse(s.get('callback_url') or '').hostname, ','.join(f['name'] for f in s.get('fields') or [])))
    for host, name in ((FB, 'facebook'), (IG, 'instagram')):
        print('--', name)
        d = ask(host + 'me', token, fields='id,username' if host == FB else 'id,user_id,username'); print('me:', why(d, *hide) if 'error' in d else '@%s, id is the page %s' % (d.get('username'), uid in (str(d.get('id')), str(d.get('user_id')))))
        for who in (uid, 'me'):
            d = ask(host + who + '/subscribed_apps', token); print('subscribed_apps on %s:' % ('id' if who == uid else 'me'), why(d, *hide) if 'error' in d else [x.get('subscribed_fields') for x in d.get('data', [])])
        d = ask(host + uid + '/conversations', token, platform='instagram', fields='id,updated_time,participants', limit=5)
        print('conversations:', why(d, *hide) if 'error' in d else '%d readable, fields %s' % (len(d['data']), sorted({k for c in d['data'] for k in c})))
        for c in ([] if 'error' in d else d['data'][:3]):
            other = [p['id'] for p in (c.get('participants') or {}).get('data', []) if str(p.get('id')) != uid]
            m = ask(host + c['id'], token, fields='messages.limit(3){id,created_time,from}'); print('  messages:', why(m, *hide) if 'error' in m else '%d' % len((m.get('messages') or {}).get('data', [])))
            for o in other[:1]:
                p = ask(host + o, token, fields='is_user_follow_business'); print('  follow field:', why(p, o, *hide) if 'error' in p else 'readable: %s' % ('is_user_follow_business' in p))
        d = ask(host + uid + '/messages', token, body={'recipient': {'comment_id': '1'}, 'message': {'text': 'x'}}); print('send to a comment that does not exist:', why(d, *hide) if 'error' in d else 'ACCEPTED?')
        d = ask(host + uid + '/media', token, fields='id,comments_count', limit=40)
        if 'error' in d: print('media:', why(d, *hide)); continue
        n = rows = withfrom = 0; keys = set()
        for m in [m for m in d['data'] if m.get('comments_count')][:6]:
            c = ask(host + m['id'] + '/comments', token, fields='id,timestamp,username,from', limit=50); n += 1
            if 'error' in c: print('comments:', why(c, *hide)); break
            for x in c['data']: rows += 1; keys |= set(x); withfrom += bool((x.get('from') or {}).get('id'))
        print('media: %d read, comments on %d of them: %d, %d with an author id, fields %s' % (len(d['data']), n, rows, withfrom, sorted(keys)))
    cf = os.environ.get('CLOUDFLARE_API_TOKEN', '').strip(); acc = 'https://api.cloudflare.com/client/v4/'
    if cf:
        print('-- cloudflare')
        a = (ask(acc + 'accounts', cf).get('result') or [{}])[0].get('id') or 'b98caccd9777a9ee5057d4005016ba3d'
        for what, path in (('workers', 'accounts/%s/workers/scripts' % a), ('kv stores', 'accounts/%s/storage/kv/namespaces' % a), ('worker domains', 'accounts/%s/workers/domains' % a), ('zones', 'zones'), ('d1', 'accounts/%s/d1/database' % a), ('subdomain', 'accounts/%s/workers/subdomain' % a)):
            r = ask(acc + path, cf); v = r.get('result'); print('%s: %s' % (what, 'refused' if v is None else [x.get('id') if what == 'workers' else x.get('title') or x.get('hostname') or x.get('name') for x in v] if isinstance(v, list) else 'readable'))


if __name__ == '__main__': sys.exit(main())
