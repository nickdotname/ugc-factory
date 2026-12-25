"""Voice reads for Dylan to pick from (2026-12-24): conversations read whole by ElevenLabs' dialogue endpoint, so the voices answer each other. Everything is booked on voice-cache."""
import base64, hashlib, json, os, sys, urllib.error
sys.path.insert(0, 'studio')
import cast, eleven as E
from cast import *
cast.PAGES['pilot'] = dict(account='', live=False, night=1500, model='eleven_v4', mood='plain', roles={})
M = 'eleven_v4'
FUNERAL = [
 ('priest', '[solemn, gentle, in a quiet church] And now... a few words from her grandsons.'),
 ('red', '[nervous, speaking up at a microphone] Grandma was... [long pause] [swallows]'),
 ('blue', '[whispering, urgent] Say something.'),
 ('red', '[whispering, scared and amazed] The flowers are breathing.'),
 ('blue', '[whispering through his teeth] Say something ELSE.'),
 ('inner', '[very close and calm, almost a whisper, warm, slow] Hello.'),
 ('blue', '[whispering, frozen] Did you hear that?'),
 ('red', "[whispering] It's in my head."),
 ('blue', "[whispering, more scared] It's in mine too."),
 ('inner', '[very close and calm, slow, friendly] I can help. [pause] Just say what I say.'),
 ('priest', '[kindly, from across the room] Take your time, boys.'),
 ('red', '[whispering, desperate] Grandma was WHAT?')]
TOWN = [
 ('blue', '[flat, unbothered] The mayor quit.'),
 ('red', '[surprised] Did he say why?'),
 ('blue', "[reading a note aloud] It just says... good luck."),
 ('red', '[confused] So who makes the laws now?'),
 ('blue', '[flat] Turn it over.'),
 ('red', '[reading, then dread] The comments. [pause] Oh no.'),
 ('blue', '[matter-of-fact] He left one last law. At noon, everybody walks backwards.'),
 ('red', '[shouting as he goes past, out of breath] How do we FIX this?'),
 ('blue', '[calm, calling back] We need a new law.')]
JOBS = [
 ('funeral-1-calm-man', FUNERAL, dict(priest=JESSE, red=DREW, blue=WARREN, inner=MATTHEW)),
 ('funeral-2-kind-lady', FUNERAL, dict(priest=SAWYER, red=LAWRENCE, blue=WARREN, inner=SORREL)),
 ('funeral-3-british', FUNERAL, dict(priest=JESSE, red=LAWRENCE, blue=CHRIS, inner=HOLLIS)),
 ('mayor', TOWN, dict(red=DREW, blue=WARREN))]
HOUSES = ['Four houses. Free rent for a year. Pick one.', 'A. The beach house.', 'Sea view from every room.', 'Twice a day.', 'B. The treehouse.', 'Fresh air. No neighbors.', "That's the elevator.", "He's doing his best.",
 'C. The mansion. Four hundred rooms.', 'One bathroom.', 'No map.', 'D. The city apartment.', 'Cheap. Cozy. Quiet.', 'Mostly.', 'Every single night.', 'Still happy with your pick?', 'Top comment designs the next house.']
os.makedirs('out', exist_ok=True); log = []

def dialogue(name, lines, who):
    inputs = [dict(text=t, voice_id=who[r]['id']) for r, t in lines]; body = dict(inputs=inputs, model_id=M, settings=dict(stability=.4), seed=7)
    k = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:20]; rec = E.store().find(k)
    if not rec:
        n = E.cost(' '.join(t for _, t in lines), M); E.guard('pilot', n)
        r, h = E._http(E.API + '/v1/text-to-dialogue/with-timestamps?output_format=mp3_44100_128', body, {'xi-api-key': E._key()}, timeout=240)
        paid = int(float(h.get('character-cost') or n)); rec = dict(name=name, inputs=inputs, model=M, credits=paid, audio=r['audio_base64'], alignment=r.get('alignment'), segments=r.get('voice_segments'))
        E.store().put('reads/%s/pilot.%s.%d.json' % (E.today(), k, paid), rec)
    open('out/%s.mp3' % name, 'wb').write(base64.b64decode(rec['audio'])); json.dump({x: rec.get(x) for x in ('name', 'credits', 'alignment', 'segments')}, open('out/%s.json' % name, 'w')); log.append((name, rec['credits'])); print(name, rec['credits'], flush=True)

def houses(name, voice):
    import soundfile as sf, numpy as np
    rec = E.held(E.script(HOUSES, 'plain'), voice, 'plain', 'eleven_v4') or E.buy(E.script(HOUSES, 'plain'), voice, 'plain', 'pilot', 'eleven_v4')
    open('out/%s.ogg' % name, 'wb').write(base64.b64decode(rec['audio'])); json.dump(rec['words'], open('out/%s.json' % name, 'w')); log.append((name, rec['credits'])); print(name, rec['credits'], flush=True)

for j in JOBS + [('houses-1-dry', None, CHRIS), ('houses-2-bright', None, LAWRENCE)]:
    try: houses(j[0], j[2]) if j[1] is None else dialogue(*j)
    except urllib.error.HTTPError as e: print('::warning::%s %d %s' % (j[0], e.code, e.read()[:300].decode('utf8', 'replace').replace(E._key(), '***')), flush=True)
    except E.Unavailable as e: print('::warning::%s %s' % (j[0], e), flush=True)
print('total', sum(c for _, c in log)); assert log
