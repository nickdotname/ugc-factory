"""The YouTube channel's narrator (Drew, ElevenLabs v4), directed line by line: python studio/youtube/read.py studio/youtube/pieces.json OUT
Runs on a runner only (it has the key). Every reading is kept on voice-cache under the page `youtube`, so a push never buys the same piece twice.
CAP is a hard ceiling for the whole script over all days, retakes included, and TODAY one for this UTC day; studio/eleven.py's own limits (month, day, the show's share) still hold."""
import base64, hashlib, json, os, sys, urllib.error
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cast, eleven as E

CAP, TODAY, RATE = 8402, 2201, {      # Dylan's yeses: the cave (365) and about 2,300 for the rest, 2026-12-26; about 200 for video 2's scene 1 and about 1,800 for its other scenes, 2026-12-27; about 150 for video 3's scene 1 and about 1,600 for its other scenes, 2026-12-27 (scenes 2 to 5 first, the rest after the daily reset)
    'eleven_v4': .40, 'eleven_v4_turbo': .20}
cast.PAGES['youtube'] = dict(account='youtube', live=False, night=3200, model='eleven_v4', mood='plain', roles={})


def one(p, out):
    v = cast.DREW; m = p.get('model', 'eleven_v4_turbo'); st = dict(stability=p.get('stability', .3), similarity_boost=.8); text = p['text']
    k = hashlib.sha256(json.dumps([text, v['id'], m, st, p.get('take', 0)], sort_keys=True).encode()).hexdigest()[:20]
    rec = E.store().find(k)
    if not rec:
        n = int(-(-len(text) * RATE[m] // 1)); had = E.store().spent(E.today(), 'youtube'); al_ = sum(int(q.split('.')[-2]) for q in E.store().list() if q.split('/')[2].startswith('youtube.'))
        if al_ + n > CAP or had + n > TODAY: print('STOP %s: %d spent (%d today), needs %d' % (p['name'], al_, had, n), flush=True); return
        E.guard('youtube', E.cost(text, m))
        body = dict(text=text, model_id=m, voice_settings=st, seed=int(k[:7], 16))
        try: r, h = E._http('%s/v1/text-to-speech/%s/with-timestamps?output_format=mp3_44100_128' % (E.API, v['id']), body, {'xi-api-key': E._key()}, timeout=180)
        except urllib.error.HTTPError as e: print('REFUSED %s: %d %s' % (p['name'], e.code, e.read()[:200].decode('utf8', 'replace').replace(E._key(), '***')), flush=True); return
        paid = int(float(h.get('character-cost') or n)); al = r.get('alignment') or r.get('normalized_alignment') or {}
        rec = dict(text=text, voice=v['name'], id=v['id'], model=m, settings=st, credits=paid, words=E.words_of(al) if al else [], audio=r['audio_base64'])
        ok = E.store().put('reads/%s/youtube.%s.%d.json' % (E.today(), k, paid), rec); print('%s: %d characters, %d credits%s' % (p['name'], len(text), paid, '' if ok else ' NOT KEPT'), flush=True)
    else: print(p['name'], 'already kept', flush=True)
    open(os.path.join(out, p['name'] + '.mp3'), 'wb').write(base64.b64decode(rec['audio'])); json.dump({x: rec[x] for x in rec if x != 'audio'}, open(os.path.join(out, p['name'] + '.json'), 'w'))


if __name__ == '__main__':
    out = sys.argv[2]; os.makedirs(out, exist_ok=True); a = E.account(); print('before: used %(used)d of %(limit)d, %(days).0f days left' % a, '| today, all pages:', E.store().spent(E.today()), flush=True)
    for p in json.load(open(sys.argv[1])): one(p, out)
    a = E.account(); print('after: used %(used)d of %(limit)d' % a, '| today, all pages:', E.store().spent(E.today()), '| youtube:', E.store().spent(E.today(), 'youtube'))
