"""Put the comment-to-DM worker (cqdm/worker.js) up, and tell Meta to send it our one page's comments and messages.

    python scripts/cqdm_setup.py check      read only: may our Cloudflare key and Meta token do this? what is in place?
    python scripts/cqdm_setup.py deploy     worker, its every-minute look, its address, then Meta's webhooks
    python scripts/cqdm_setup.py off        Meta stops sending, the every-minute look stops. The page of prompts stays up

Run by .github/workflows/cqdm.yml, which has the secrets: CLOUDFLARE_API_TOKEN, META_APP_SECRET, IG_TOKEN (the page's own).
The log is public: it says yes or no, never a token, an address of anything else on the account, or an id of a person.
Deploying sends nobody anything by itself: cqdm/rules.json says who is answered ("mode": off, test, on).
"""
from __future__ import annotations

import hashlib, hmac, json, os, sys, time, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CF, FB = 'https://api.cloudflare.com/client/v4', 'https://graph.facebook.com/v25.0'
APP_ID = '1880800686386898'                       # the Close Quarters app (an app id is public)
WORKER, ZONE, HOST, TAG = 'cq-dm', 'closequarters.vip', 'prompts.closequarters.vip', 'v1'
FIELDS = 'comments,messages,messaging_postbacks'
NEEDS = {'instagram_basic', 'instagram_manage_comments', 'instagram_manage_messages'}


class No(Exception): pass


CQ_ID = '17841467020770402'                     # @close__quarters


def ask(method: str, url: str, key: str, body: bytes | None = None, kind: str = 'application/json') -> dict:
    req = urllib.request.Request(url, data=body, method=method, headers={'Authorization': 'Bearer ' + key, 'Content-Type': kind, 'User-Agent': 'cq-setup'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as exc:
        try: d = json.load(exc)
        except ValueError: d = {}
        e = d.get('error') or (d.get('errors') or [{}])[0]
        why = '%s (code %s)' % (e.get('message'), e.get('code')) if isinstance(e, dict) else str(e)
        for v in (key, os.environ.get('META_APP_SECRET', ''), os.environ.get('IG_TOKEN', '')):
            if v: why = why.replace(v, '[hidden]')
        raise No('%s: %s' % (exc.code, why[:200])) from None


def cf(method: str, path: str, body=None, kind: str = 'application/json'):
    raw = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
    return ask(method, CF + path, os.environ['CLOUDFLARE_API_TOKEN'].strip(), raw, kind).get('result')


def fb(method: str, path: str, key: str, **params) -> dict:
    q = urllib.parse.urlencode(params)
    return ask(method, '%s/%s%s' % (FB, path, '?' + q if q and method != 'POST' else ''), key, q.encode() if method == 'POST' else None, 'application/x-www-form-urlencoded')


def app_key() -> str: return '%s|%s' % (APP_ID, os.environ['META_APP_SECRET'].strip())


def page_key() -> str: return os.environ['IG_TOKEN'].strip()


def verify_token(secret: str) -> str:
    """The same word worker.js makes: Meta says it back once, when the webhook is set."""
    return hmac.new(secret.encode(), b'cq-dm verify', hashlib.sha256).hexdigest()[:40]


def rules() -> dict: return json.loads((ROOT / 'cqdm' / 'rules.json').read_text())


def home() -> tuple[str, str]:
    """(account, zone) of closequarters.vip."""
    z = cf('GET', '/zones?name=' + ZONE) or []
    if len(z) != 1: raise No('the key does not see %s' % ZONE)
    return z[0]['account']['id'], z[0]['id']


def tag_of(acc: str) -> tuple[bool, str | None]:
    row = next((w for w in cf('GET', '/accounts/%s/workers/scripts' % acc) or [] if w['id'] == WORKER), None)
    return row is not None, (row or {}).get('migration_tag')


def upload(code: str, base: str, secrets: dict, first: bool) -> tuple[bytes, str]:
    meta = {'main_module': 'worker.js', 'compatibility_date': '2026-11-01', 'observability': {'enabled': False},
            'bindings': [{'type': 'durable_object_namespace', 'name': 'DESK', 'class_name': 'Desk'}, {'type': 'plain_text', 'name': 'BASE', 'text': base}]
            + [{'type': 'secret_text', 'name': k, 'text': v} for k, v in secrets.items()]}
    if first: meta['migrations'] = {'new_tag': TAG, 'steps': [{'new_sqlite_classes': ['Desk']}]}
    b = uuid.uuid4().hex
    out = ''.join('--%s\r\nContent-Disposition: form-data; name="%s"; filename="%s"\r\nContent-Type: %s\r\n\r\n%s\r\n' % (b, n, n, t, v)
                  for n, t, v in (('metadata', 'application/json', json.dumps(meta)), ('worker.js', 'application/javascript+module', code))) + '--%s--\r\n' % b
    return out.encode(), 'multipart/form-data; boundary=' + b


def fetch(url: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'cq-setup'}), timeout=20) as r: return r.status, r.read(400).decode('utf-8', 'replace')
    except urllib.error.HTTPError as exc: return exc.code, ''
    except Exception as exc: return 0, type(exc).__name__


def up(base: str, tries: int = 12) -> bool:
    """The worker answers Meta's handshake at this address (a new address needs a minute or two)."""
    q = urllib.parse.urlencode({'hub.mode': 'subscribe', 'hub.verify_token': verify_token(os.environ['META_APP_SECRET'].strip()), 'hub.challenge': '4242'})
    for k in range(tries):
        if fetch('%s/webhook?%s' % (base, q)) == (200, '4242'): return True
        if k < tries - 1: time.sleep(15)
    return False


def check() -> int:
    bad, uid = 0, rules()['ig_id']
    try:
        acc, _ = home(); there, _ = tag_of(acc)
        print('cloudflare: %s found, its workers are readable; %s %s' % (ZONE, WORKER, 'is up' if there else 'is not up yet'))
        try: cf('GET', '/accounts/%s/workers/durable_objects/namespaces' % acc); print('cloudflare: Durable Objects readable')
        except No as no: print('cloudflare: Durable Objects not readable (%s)' % no)
        try: cf('GET', '/accounts/%s/workers/domains?hostname=%s' % (acc, HOST)); print('cloudflare: worker addresses readable')
        except No as no: print('cloudflare: worker addresses not readable (%s): the worker gets a workers.dev address' % no)
        print('cloudflare: a workers.dev name %s' % ('exists' if (cf('GET', '/accounts/%s/workers/subdomain' % acc) or {}).get('subdomain') else 'does not exist'))
    except No as no: print('cloudflare: %s' % no); bad += 1
    try:
        d = fb('GET', 'debug_token', app_key(), input_token=page_key())['data']; lack = NEEDS - set(d.get('scopes') or [])
        print('meta: token valid %s, our app %s, %s' % (d.get('is_valid'), d.get('app_id') == APP_ID, 'missing ' + ' '.join(sorted(lack)) if lack else 'has what a DM needs')); bad += bool(lack) or not d.get('is_valid')
        subs = [s for s in fb('GET', APP_ID + '/subscriptions', app_key()).get('data', []) if s.get('object') == 'instagram']
        print('meta: the app %s' % ('sends ' + ','.join(sorted(f['name'] for f in subs[0].get('fields', []))) if subs else 'has no Instagram webhook yet'))
        mine = [f for x in fb('GET', uid + '/subscribed_apps', page_key()).get('data', []) for f in x.get('subscribed_fields') or []]
        print('meta: the page %s' % ('sends ' + ','.join(mine) if mine else 'is not subscribed yet'))
    except No as no: print('meta: %s' % no); bad += 1
    try: fb('GET', CQ_ID, page_key(), fields='id'); fb('GET', CQ_ID + '/conversations', page_key(), platform='instagram', limit='1', fields='id'); print('second page: the first key opens its chats too')
    except No as no: print('second page, with the first key: %s' % no)
    for m in rules().get('more', []):
        if not os.environ.get(m['key'], '').strip(): print('%s: no key yet' % m['account']); continue
        try:
            k = os.environ[m['key']].strip(); d = fb('GET', 'debug_token', app_key(), input_token=k)['data']; lack = NEEDS - set(d.get('scopes') or [])
            print('%s: token valid %s, our app %s, %s' % (m['account'], d.get('is_valid'), d.get('app_id') == APP_ID, 'missing ' + ' '.join(sorted(lack)) if lack else 'has what a DM needs'))
            fb('GET', m['ig_id'] + '/conversations', k, platform='instagram', limit='1', fields='id'); print('%s: its chats can be read' % m['account'])
        except No as no: print('%s: %s' % (m['account'], no))
    if os.environ.get('CQ_TOKEN', '').strip():                                   # the page that checks who follows (rules.json `via`)
        try:
            k = os.environ['CQ_TOKEN'].strip(); d = fb('GET', 'debug_token', app_key(), input_token=k)['data']; lack = NEEDS - set(d.get('scopes') or [])
            print('second page: token valid %s, our app %s, %s' % (d.get('is_valid'), d.get('app_id') == APP_ID, 'missing ' + ' '.join(sorted(lack)) if lack else 'has what a DM needs'))
            mine = [f for x in fb('GET', CQ_ID + '/subscribed_apps', k).get('data', []) for f in x.get('subscribed_fields') or []]; print('second page: %s' % ('sends ' + ','.join(mine) if mine else 'is not subscribed yet'))
            fb('GET', CQ_ID + '/conversations', k, platform='instagram', limit='1', fields='id'); print('second page: its chats can be read')
        except No as no: print('second page: %s' % no); bad += 1
    return 1 if bad else 0


def deploy() -> int:
    acc, zone = home(); there, tag = tag_of(acc); script = '/accounts/%s/workers/scripts/%s' % (acc, WORKER)
    dev = 'https://%s.%s.workers.dev' % (WORKER, cf('GET', '/accounts/%s/workers/subdomain' % acc)['subdomain'])
    secrets = {'META_APP_SECRET': os.environ['META_APP_SECRET'].strip(), 'IG_TOKEN': page_key(), **({'CQ_TOKEN': os.environ['CQ_TOKEN'].strip()} if os.environ.get('CQ_TOKEN', '').strip() else {}), **{m['key']: os.environ[m['key']].strip() for m in rules().get('more', []) if os.environ.get(m['key'], '').strip()}}; code = (ROOT / 'cqdm' / 'worker.js').read_text()
    if there and tag not in (None, TAG): raise No('%s is at an unknown step: nothing touched' % WORKER)
    body, kind = upload(code, 'https://' + HOST, secrets, tag != TAG); cf('PUT', script, body, kind); print('worker: up')
    cf('POST', script + '/subdomain', {'enabled': True, 'previews_enabled': False})
    base = 'https://' + HOST
    try: cf('PUT', '/accounts/%s/workers/domains' % acc, {'environment': 'production', 'hostname': HOST, 'service': WORKER, 'zone_id': zone}); print('address: %s' % base)
    except No as no: print('address: %s refused (%s), so the worker keeps its workers.dev address' % (HOST, no)); base = dev
    if base != dev and not up(base): print('address: %s does not answer yet, workers.dev is used until the next deploy' % HOST); base = dev
    if not up(base): print('worker: does not answer the handshake: Meta was told nothing'); return 1
    if base == dev: body, kind = upload(code, dev, secrets, False); cf('PUT', script, body, kind)
    print('worker: answers Meta\'s handshake')
    bad = 0
    try:                                                        # replaces only this app's Instagram webhook; it had none on 2026-12-29
        now = [s for s in fb('GET', APP_ID + '/subscriptions', app_key()).get('data', []) if s.get('object') == 'instagram']
        if now and '/webhook' not in str(now[0].get('callback_url')): raise No('the app already sends Instagram events somewhere else: left alone')
        fb('POST', APP_ID + '/subscriptions', app_key(), object='instagram', callback_url=base + '/webhook', fields=FIELDS, include_values='true', verify_token=verify_token(secrets['META_APP_SECRET']))
        fb('POST', rules()['ig_id'] + '/subscribed_apps', page_key(), subscribed_fields=FIELDS); print('meta: webhooks on for this page (%s)' % FIELDS)
    except No as no: print('meta: webhooks not set (%s). The look every minute does the work' % no); bad = 1
    for m in rules().get('more', []):
        if m['key'] not in secrets: print('meta: %s has no key yet' % m['account']); continue
        try: fb('POST', m['ig_id'] + '/subscribed_apps', secrets[m['key']], subscribed_fields=FIELDS); print('meta: webhooks on for %s' % m['account'])
        except No as no: print('meta: %s is not on yet (%s)' % (m['account'], no))
    if secrets.get('CQ_TOKEN'):                                 # `via`: @close__quarters' messages too. Without them, or without its leave, the worker keeps to the simple version
        try: fb('POST', CQ_ID + '/subscribed_apps', secrets['CQ_TOKEN'], subscribed_fields='messages,messaging_postbacks'); print('meta: messages on for the second page')
        except No as no: print('meta: the second page is not on yet (%s)' % no)
    cf('PUT', script + '/schedules', [{'cron': '* * * * *'}]); print('worker: looks every minute')
    print('mode: %s' % rules()['mode'])
    return bad


def off() -> int:
    acc, _ = home(); cf('PUT', '/accounts/%s/workers/scripts/%s/schedules' % (acc, WORKER), []); print('worker: the every-minute look is off')
    fb('DELETE', rules()['ig_id'] + '/subscribed_apps', page_key()); print('meta: the page sends nothing any more')
    return 0


def main(argv: list[str]) -> int:
    job = argv[0] if argv else 'check'
    if job not in ('check', 'deploy', 'off'): print(__doc__); return 2
    lack = [k for k in ('CLOUDFLARE_API_TOKEN', 'META_APP_SECRET', 'IG_TOKEN') if not os.environ.get(k, '').strip()]
    if lack: print('not set: ' + ' '.join(lack)); return 1
    try: return {'check': check, 'deploy': deploy, 'off': off}[job]()
    except No as no: print('stopped: %s' % no); return 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
