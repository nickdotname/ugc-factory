"""The samples, through the renderers' own planning: Day 1 whole, one blox story, one trip, in the cast voice and the runner-up."""
import json, os, shutil, sys, traceback; sys.path[:0] = ['studio', 'studio/show', 'studio/animkit', 'studio/mathviz']
import cast, eleven, voice, eleven_read
cast.NIGHT = 4500; os.environ['CQ_ELEVEN_PAGES'] = 'blox,trip,show'
for p in cast.PAGES.values(): p['night'] = 2600
os.makedirs('out/t2', exist_ok=True); print('before', eleven.account())
def step(name, f):
    try: f()
    except Exception: print(name, 'FAILED'); traceback.print_exc(limit=3)
D = [v['lines'] for v in json.load(open('studio/show/voice/day1/read.json'))]; json.dump(D, open('/tmp/day1.json', 'w')); json.dump(D[:3], open('/tmp/open.json', 'w'))
step('show ed', lambda: eleven_read.main('/tmp/day1.json', 'out/t2/show_ed'))
step('show chris', lambda: eleven_read.main('/tmp/open.json', 'out/t2/show_chris', voice=cast.CHRIS))
import blox_video as B
def blox(tag, v):
    cast.PAGES['blox']['roles'].update(n=v, red=v); st = B.STORIES['words']
    assert voice.book('blox', [(w, B.clean(t), B.VOICES[w], B.SPEED[w]) for w, t, _s, _x in st['beats']])
    d = 'out/t2/blox_' + tag; os.makedirs(d, exist_ok=True); sp, vs, _ = B.build('words', d, voice.speak)
    json.dump(dict(clips=[(os.path.basename(w), o, x) for w, o, x in vs], dur=sp['dur'], words=sp['words']), open(d + '/plan.json', 'w')); print('blox', tag, sp['dur'], 's')
step('blox drew', lambda: blox('drew', cast.DREW)); step('blox lawrence', lambda: blox('lawrence', cast.LAWRENCE))
import moment_video as M, specs
def trip(tag, v):
    cast.PAGES['trip']['roles'].update(INNER=v, OUTER=v); plot = specs.TRIP_PLOTS['funeral'][0]['beats']; d = 'out/t2/trip_' + tag; os.makedirs(d, exist_ok=True)
    sp = dict(plot=plot, dur=22.5, comedown=17.0); lines, subs = M.plot_voices(sp, d); assert voice.engine() == 'eleven', 'free voice'
    keep = []
    for i, (w, at) in enumerate(lines): f = 'l%d.wav' % i; shutil.copy(w, os.path.join(d, f)); keep.append((f, at))
    json.dump(dict(clips=keep, subs=subs, dur=sp['dur']), open(d + '/plan.json', 'w')); print('trip', tag, sp['dur'], 's', len(subs), 'of', len(plot), 'lines', [(s['speed'], s['t0'], s['t1']) for s in subs])
step('trip matthew', lambda: trip('matthew', cast.MATTHEW)); step('trip hollis', lambda: trip('hollis', cast.HOLLIS))
print('after', eleven.account(), 'ledger', eleven.store().spent(eleven.today()), 'listing', len(eleven.store().list()))
