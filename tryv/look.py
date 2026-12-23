"""Which ElevenLabs voices we could use. Prints voice names and ids only, never the key or anything about the account's owner."""
import json, os, sys, urllib.request, urllib.parse, urllib.error
K = (os.environ.get('ELEVENLABS_API_KEY') or '').strip()
if not K: sys.exit('no ELEVENLABS_API_KEY in this run')
def get(p, **q):
    r = urllib.request.Request('https://api.elevenlabs.io' + p + ('?' + urllib.parse.urlencode(q) if q else ''), headers={'xi-api-key': K})
    try: return json.load(urllib.request.urlopen(r, timeout=40))
    except urllib.error.HTTPError as e: print('HTTP', e.code, p, e.read()[:300].decode('utf8', 'replace').replace(K, '***')); return {}
s = get('/v1/user/subscription'); print('plan paid:', s.get('tier') not in (None, 'free'), '| characters left:', (s.get('character_limit') or 0) - (s.get('character_count') or 0))
print('models:', [m['model_id'] for m in (get('/v1/models') or []) if m.get('can_do_text_to_speech')])
def show(v): print('  %-46s %s | %s %s %s %s | year %s | notice %s | %s' % (v['name'][:46], v['voice_id'], v.get('gender'), v.get('age'), v.get('accent'), v.get('use_case'), v.get('usage_character_count_1y'), v.get('notice_period'), (v.get('description') or '')[:110].replace('\n', ' ')))
for t, q in [('most used, english', dict(page_size=25, language='en', sort='usage_character_count_1y')), ('characters', dict(page_size=15, language='en', use_cases='characters_animation', sort='usage_character_count_1y')), ('social', dict(page_size=15, language='en', use_cases='social_media', sort='usage_character_count_1y')), ('story', dict(page_size=15, language='en', use_cases='narrative_story', sort='usage_character_count_1y'))] + [(n, dict(page_size=4, search=n, language='en')) for n in ('Adam', 'Brian', 'Liam', 'Jessica', 'sarcastic', 'deadpan', 'movie trailer', 'stoner', 'nature documentary')]:
    print('==', t); [show(v) for v in (get('/v1/shared-voices', **q).get('voices') or [])]
