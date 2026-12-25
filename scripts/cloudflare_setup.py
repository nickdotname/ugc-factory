"""The Cloudflare half of the setup, without anyone signing in there (the "cloudflare" workflow, by hand only).

    python scripts/cloudflare_setup.py        needs CLOUDFLARE_API_TOKEN; YT_CLIENT_SECRET if YouTube is to be connected

1. Puts cqconnect/worker.js into the worker cq-connect. Only the code changes: its bindings and secrets stay.
2. Gives that worker YT_CLIENT_SECRET.
3. Lets a sign-in to dashboard.closequarters.vip last a month. Who may sign in is not touched, and that is checked.
Prints no secret, email or id.
"""
from __future__ import annotations

import json, os, sys, urllib.error, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = 'https://api.cloudflare.com/client/v4'
WORKER, DASHBOARD, MONTH = 'cq-connect', 'dashboard.closequarters.vip', '730h'
ACCOUNT = 'b98caccd9777a9ee5057d4005016ba3d'      # an id, not a secret: it is in every Cloudflare check link on this repo
READ_ONLY = {'id', 'uid', 'aud', 'created_at', 'updated_at'}


def call(method: str, path: str, body: bytes | None = None, kind: str = 'application/json'):
    req = urllib.request.Request(API + path, data=body, method=method, headers={
        'Authorization': 'Bearer ' + os.environ['CLOUDFLARE_API_TOKEN'].strip(), 'Content-Type': kind, 'User-Agent': 'cq-setup'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r).get('result')
    except urllib.error.HTTPError as exc:
        try: why = '; '.join(str(e.get('message')) for e in json.load(exc).get('errors', []))
        except ValueError: why = ''
        raise SystemExit('Cloudflare said no to %s (%s): %s' % (method, exc.code, why)) from None


def multipart(code: str) -> tuple[bytes, str]:
    b = uuid.uuid4().hex
    parts = [('metadata', 'metadata.json', 'application/json', json.dumps({'main_module': 'worker.js'})),
             ('worker.js', 'worker.js', 'application/javascript+module', code)]
    out = ''.join('--%s\r\nContent-Disposition: form-data; name="%s"; filename="%s"\r\nContent-Type: %s\r\n\r\n%s\r\n' % (b, n, f, t, v)
                  for n, f, t, v in parts) + '--%s--\r\n' % b
    return out.encode(), 'multipart/form-data; boundary=' + b


def policies(app: dict) -> list:
    return sorted(json.dumps({k: p.get(k) for k in ('name', 'decision', 'include', 'exclude', 'require')}, sort_keys=True)
                  for p in app.get('policies') or [])


def longer_app(app: dict) -> dict:
    """The same application with a month-long session. Its policies are named by id, so none is dropped or rewritten."""
    body = {k: v for k, v in app.items() if k not in READ_ONLY and v is not None}
    body['session_duration'] = MONTH
    if app.get('policies'):
        body['policies'] = [{'id': p['id'], 'precedence': p.get('precedence', i + 1)} for i, p in enumerate(app['policies'])]
    return body


def account() -> str:
    """The account that holds the worker. A token without "Account Settings: Read" lists no accounts, so the known one is asked too."""
    ids = [a['id'] for a in call('GET', '/accounts') or []]
    print('accounts the token lists: %d' % len(ids))
    for i in dict.fromkeys(ids + [ACCOUNT]):
        names = [w.get('id') for w in call('GET', '/accounts/%s/workers/scripts' % i) or []]
        if WORKER in names: return i
        print('an account with %d workers: %s' % (len(names), ', '.join(sorted(map(str, names)))))
    raise SystemExit('no worker called %s in any account this token can see' % WORKER)


def main() -> int:
    if not os.environ.get('CLOUDFLARE_API_TOKEN'): print('CLOUDFLARE_API_TOKEN is not set'); return 1
    acc = '/accounts/' + account()
    body, kind = multipart((ROOT / 'cqconnect' / 'worker.js').read_text())
    call('PUT', '%s/workers/scripts/%s/content' % (acc, WORKER), body, kind); print('connect page: deployed')
    secret = os.environ.get('YT_CLIENT_SECRET', '').strip()
    if secret:
        call('PUT', '%s/workers/scripts/%s/secrets' % (acc, WORKER),
             json.dumps({'name': 'YT_CLIENT_SECRET', 'text': secret, 'type': 'secret_text'}).encode())
        print('connect page: YouTube key set')
    else: print('YT_CLIENT_SECRET is not set yet: YouTube cannot be connected')
    app = next((a for a in call('GET', acc + '/access/apps') or [] if a.get('domain') == DASHBOARD), None)
    if not app: print('dashboard: its Access application was not found'); return 1
    path = '%s/access/apps/%s' % (acc, app['id'])
    app = call('GET', path)
    if not policies(app): print('dashboard: no sign-in rule found, left alone'); return 1
    if app.get('session_duration') != MONTH: call('PUT', path, json.dumps(longer_app(app)).encode())
    after = call('GET', path)
    if policies(after) != policies(app): print('dashboard: THE SIGN-IN RULE CHANGED, look at it in Cloudflare'); return 1
    print('dashboard: a sign-in lasts %s, same people allowed' % after.get('session_duration'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
