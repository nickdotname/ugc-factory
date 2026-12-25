#!/usr/bin/env python3
"""The reading of one episode of `headvoice`: the whole conversation in one go (ElevenLabs text-to-dialogue), so that the voices answer each other.
Runs only on a runner (workflow `headvoice`, step read); booked on the network's ledger (studio/eleven.py), so the same words are never paid twice.
About 260 credits for episode 1. Writes studio/headvoice/voice/epN/read.mp3 + read.json, which go into the repo.

    python studio/headvoice/read.py N"""
import base64, hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))


def request(ep):
    import cast
    from headvoice import episodes as EP
    who = cast.PAGES['headvoice']['roles']; how = lambda h, t: '%s %s' % (h, t); return dict(inputs=[dict(text=how(h, t), voice_id=who[w]['id']) for w, t, h, _g in EP.E[ep]['lines']], model_id='eleven_v4', settings=dict(stability=.4), seed=7)


def keep(rec, vd):
    """The ledger's record -> the two small files the film reads."""
    a = rec['alignment']; r = lambda v: [round(x, 3) for x in v]; os.makedirs(vd, exist_ok=True)
    with open(os.path.join(vd, 'read.mp3'), 'wb') as f: f.write(base64.b64decode(rec['audio']))
    with open(os.path.join(vd, 'read.json'), 'w') as f: json.dump(dict(credits=rec['credits'], chars=''.join(a['characters']), at=r(a['character_start_times_seconds']), end=r(a['character_end_times_seconds']), segments=[[round(s['start_time_seconds'], 3), round(s['end_time_seconds'], 3), s['character_start_index'], s['character_end_index']] for s in rec['segments']]), f)


def main():
    import eleven as E
    ep = int(sys.argv[1]); body = request(ep); key = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:20]; rec = E.store().find(key)
    if not rec:
        n = E.cost(' '.join(i['text'] for i in body['inputs']), body['model_id']); E.guard('headvoice', n); r, h = E._http(E.API + '/v1/text-to-dialogue/with-timestamps?output_format=mp3_44100_128', body, {'xi-api-key': E._key()}, timeout=240)
        paid = int(float(h.get('character-cost') or n)); rec = dict(name='headvoice ep %d' % ep, inputs=body['inputs'], model=body['model_id'], credits=paid, audio=r['audio_base64'], alignment=r['alignment'], segments=r['voice_segments']); E.store().put('reads/%s/headvoice.%s.%d.json' % (E.today(), key, paid), rec)
    keep(rec, os.path.join(HERE, 'voice', 'ep%d' % ep)); print('ep %d read, %d credits' % (ep, rec['credits']))


if __name__ == '__main__': main()
