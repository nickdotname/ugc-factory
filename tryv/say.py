"""The show's day 1, a piece of it, in a few ElevenLabs voices."""
import json, os, sys, urllib.request, urllib.error
K = os.environ['ELEVENLABS_API_KEY'].strip(); os.makedirs('out', exist_ok=True)
T = ("This is Close Quarters. They have thirty days to hit a thousand followers, or their landlord turns their practice room into a pickleball court. "
     "So Dylan has an idea. One thousand flyers. But the print shop charges ten cents a page, and they have eleven dollars. So... a hundred and ten flyers. "
     "They tape them to every pole, every bus stop, and one very slow dog. And by six o'clock, they have one new follower. "
     "It's Gary. He wants to know why there's a flyer on his car.")
V = {'1_liam_viral_storyteller': 'VCgLBmBjldJmfphyB8sZ', '2_adam_the_famous_one': 'hWnML2XRpykt4MG3bS1i', '3_chris_dry_sarcastic': 'cG5aywCwo02La1qAJKNJ', '4_dot_dry_sarcastic': 'VWH2c3eNaWZMOIq4VMUS',
     '5_spuds_southern_grandpa': 'NOpBlnGInO9m6vDvFkFC', '6_deadpan_cynic': 'RIxlkEgVTlW2XuYWyYjL', '7_jessica_playful': 'r1KmysJdVYZjJCm4mL3b', '8_mark_natural': 'UgBBYS2sOqTuMpoF3BR0', '9_movie_trailer': 'FF7KdobWPaiR0vkcALHF'}
for n, v in V.items():
    for m in ('eleven_v4', 'eleven_v3', 'eleven_multilingual_v2'):
        r = urllib.request.Request('https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_128' % v, data=json.dumps(dict(text=T, model_id=m, voice_settings=dict(stability=.45 if 'multi' in m else .5, similarity_boost=.8))).encode(), headers={'xi-api-key': K, 'Content-Type': 'application/json'})
        try: b = urllib.request.urlopen(r, timeout=120).read(); open('out/%s.mp3' % n, 'wb').write(b); print(n, m, len(b)); break
        except urllib.error.HTTPError as e: print(n, m, e.code, e.read()[:200].decode('utf8', 'replace').replace(K, '***'))
