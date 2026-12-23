"""Free facts before any character is spent: the plan, the reset, the candidate voices, and their preview clips (previews cost nothing)."""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
K = (os.environ.get('ELEVENLABS_API_KEY') or '').strip(); os.makedirs('out/previews', exist_ok=True)
def get(p, **q):
    r = urllib.request.Request('https://api.elevenlabs.io' + p + ('?' + urllib.parse.urlencode(q) if q else ''), headers={'xi-api-key': K})
    try: return json.load(urllib.request.urlopen(r, timeout=40))
    except urllib.error.HTTPError as e: print('HTTP', e.code, p, e.read()[:200].decode('utf8', 'replace').replace(K, '***')); return {}
s = get('/v1/user/subscription')
print('SUB', {k: s.get(k) for k in ('tier', 'character_count', 'character_limit', 'next_character_count_reset_unix', 'can_extend_character_limit', 'billing_period', 'voice_slots_used', 'voice_limit', 'professional_voice_slots_used')})
print('resets in days', round(((s.get('next_character_count_reset_unix') or 0) - time.time()) / 86400, 1))
for m in get('/v1/models') or []:
    if m.get('can_do_text_to_speech'): print('MODEL', m['model_id'], {k: v for k, v in m.items() if k in ('token_cost_factor', 'model_rates', 'can_use_style', 'can_use_speaker_boost', 'maximum_text_length_per_request', 'max_characters_request_subscribed_user', 'concurrency_group')})
seen = {}
def add(vs, why):
    for v in vs or []:
        if v['voice_id'] not in seen: seen[v['voice_id']] = dict(v, why=why)
Q = ['Sawyer Midnight Storyteller', 'Callum Husky Trickster', 'Baxter Dry Calm Aussie', 'Wyatt Seasoned Mentor', 'Darian Warm Grounded', 'Florence Atmospheric', 'Warren Effortless', 'Elara', 'Lawrence Bright',
     'deadpan', 'dry humor', 'wry', 'mockumentary', 'storyteller funny', 'claymation', 'comedy narrator', 'bored', 'sleepy', 'grumpy', 'landlord', 'mysterious', 'whisper', 'dreamy', 'ethereal', 'cosmic', 'meditative deep', 'philosopher', 'surreal', 'late night', 'curious', 'campfire', 'eerie narrator']
for q in Q: add(get('/v1/shared-voices', page_size=5, search=q, language='en').get('voices'), q)
ids = ['cG5aywCwo02La1qAJKNJ', '4shqZ2jK7t37e5duLcNt', 'YUV6QMQkHFvJu0y8DX2t', '1sDiiDl7HEMvI0T00P5z', 'RIxlkEgVTlW2XuYWyYjL', 'MFZUKuGQUsGJPQjTS4wC', 'VWH2c3eNaWZMOIq4VMUS', 'NOpBlnGInO9m6vDvFkFC', 'q0IMILNRPxOgtBTS4taI', 'yj30vwTGJxSHezdAGsv9', '1SM7GgM6IMuvQlz2BwM3', 'NNl6r8mD7vthiJatiJt1']
for q in ('Dry Sarcastic', 'Deadpan Friendly', 'Deadpan Southern', 'Cobalt Stone', 'Deadpan Cynic', 'Warm Grounded Storyteller', 'Drew Casual', 'Jessa Easygoing', 'Mark Casual Relaxed', 'Bradford Expressive', 'Spuds Oxley', 'Cornelius', 'Austin Deep Raspy'):
    add(get('/v1/shared-voices', page_size=3, search=q, language='en').get('voices'), q)
json.dump(list(seen.values()), open('out/voices.json', 'w'), indent=0)
for v in seen.values():
    print('V | %s | %s | %s %s %s %s | %s | year %s | notice %s | free %s | rate %s | models %s | %s' % (v['name'][:50], v['voice_id'], v.get('gender'), v.get('age'), v.get('accent'), v.get('use_case'), v.get('category'), v.get('usage_character_count_1y'), v.get('notice_period'), v.get('free_users_allowed'), v.get('rate'), [x.get('model_id') for x in (v.get('verified_languages') or []) if x.get('language') == 'en'][:4], (v.get('description') or '')[:260].replace('\n', ' ')))
    try: open('out/previews/%s.mp3' % v['voice_id'], 'wb').write(urllib.request.urlopen(urllib.request.Request(v['preview_url'], headers={'User-Agent': 'python'}), timeout=40).read())
    except Exception as e: print('no preview', v['voice_id'], str(e)[:80])
