#!/usr/bin/env python3
"""The voice of a `sixasks` film, one line per upgrade: Chatterbox, free, in an invented voice. read.py VOICE OUT -> OUT/<id>.wav + voice.json"""
import json, os, shutil, subprocess, sys
import soundfile as sf
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); import narrator as N
N.VOICES['guy_dry'] = dict(ref='tell_guy_dry', ex=(.5, .6, .55, .7), cfg=(.4, .35, .3, .35), pace=3.6); N.VOICES['blue'] = dict(N.VOICES['blue'], pace=3.5)
N.TAKES = 3; C = json.load(open(H + '/street.json')); who, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); cuts = list(C['cuts'].items()); rec = []
ONLY = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None; OLD = 'have/audio/%s' % who; old = {r['id']: r for r in json.load(open(OLD + '/voice.json'))} if ONLY else {}
for s in C['say']:
    if ONLY and s['id'] not in ONLY: shutil.copy('%s/%s.wav' % (OLD, s['id']), out); rec.append(old[s['id']]); continue        # the takes Dylan has heard stay
    y, sr, words, notes = N.read(who, ' '.join(s['say']), log=lambda x: print(x, flush=True)); k = [c[0] for c in cuts].index(s['id']); room = cuts[k + 1][1] - cuts[k][1] - .22; d = len(y) / sr; f = min(1.18, max(1, d / room)); w = '%s/%s.wav' % (out, s['id'])
    sf.write('/tmp/l.wav', y, sr); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/l.wav', '-af', 'atempo=%.4f' % f, w], check=True)
    rec.append(dict(id=s['id'], dur=round(d / f, 3), room=round(room, 2), faster=round(f, 3), words=[[a, round(b / f, 3), round(c / f, 3)] for a, b, c in words], **notes)); print('@@', who, {k: v for k, v in rec[-1].items() if k != 'words'}, flush=True)
json.dump(rec, open(out + '/voice.json', 'w'), indent=0)
