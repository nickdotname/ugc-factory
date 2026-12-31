#!/usr/bin/env python3
"""Texts from a bot of ours to Dylan's own phone, on a clock, while the phone is being filmed (notes pages, 2026-12-31).
    texts.py SCRIPT [START_EPOCH]      token in TEXTS_BOT_TOKEN; the chat is the one that pressed Start. The token is never printed."""
import json, os, sys, time, urllib.parse, urllib.request
NAMES = {}
S = {
 'long': [(3 * i, 'test %d' % i) for i in range(1, 25)],
 'test': [(0, 'test'), (6, 'can we talk')],
 'vacuum': [(4, 'can we talk'), (11, 'hello?'), (17, 'i can see you\'re online'), (24, 'what are you doing'), (31, 'are you VACUUMING'), (38, 'you\'ve never vacuumed our apartment'), (45, 'not once'), (52, 'ok i\'m leaving'), (58, 'you missed a spot')],
 'mom': [(4, 'hi honey its mom'), (11, 'did you eat'), (18, 'your father is asking if you ate'), (26, 'why does it say you are cleaning'), (34, 'you have never cleaned'), (42, 'is somebody holding your phone'), (50, 'blink twice'), (57, 'ok love you clean your real room')],
 'landlord': [(4, 'Hi, its your landlord.'), (12, 'The rent is due today.'), (20, 'I can hear a vacuum.'), (28, 'You do not own a vacuum.'), (37, 'Is that a lawn mower.'), (46, 'You live on the 4th floor.'), (55, 'Ok. The floor looks good though.')],
}
def call(m, **q):
    try: return json.load(urllib.request.urlopen('https://api.telegram.org/bot%s/%s' % (os.environ['TEXTS_BOT_TOKEN'].strip(), m), urllib.parse.urlencode(q).encode() if q else None, timeout=20))
    except urllib.error.HTTPError as e: sys.exit('%s: Telegram says %d' % (m, e.code))
    except Exception as e: sys.exit('%s: %s' % (m, type(e).__name__))
def main(a):
    if not os.environ.get('TEXTS_BOT_TOKEN', '').strip(): sys.exit('no key yet: secret TEXTS_BOT_TOKEN')
    who = {u['message']['chat']['id'] for u in call('getUpdates')['result'] if u.get('message', {}).get('chat', {}).get('type') == 'private'}
    if len(who) != 1: sys.exit('%d people pressed Start; it has to be exactly one' % len(who))
    c = who.pop(); t0 = float(a[1]) if len(a) > 1 else time.time() + 2; print('starts in %.1f s' % (t0 - time.time()), flush=True)
    for s, text in S[a[0]]: time.sleep(max(0, t0 + s - time.time())); call('sendMessage', chat_id=c, text=text); print('%5.1f %s' % (time.time() - t0, text), flush=True)
if __name__ == '__main__': main(sys.argv[1:])
