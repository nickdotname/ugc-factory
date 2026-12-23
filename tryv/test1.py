"""The first paid tests: one text a page, the voices and models that are left after measuring the free previews."""
import json, os, sys; sys.path[:0] = ['studio']
import cast, eleven, soundfile as sf, copy
cast.PAGES['test'] = dict(live=False, night=2700, roles={}); cast.NIGHT = 2700
os.makedirs('out/t1', exist_ok=True)
SHOW = ["This is Close Quarters. They have thirty days to hit a thousand followers, or their landlord turns their practice room into a pickleball court.",
        "Right now, they have three hundred and eleven. They made a whole album in this room. Fifteen songs. And Gary, the landlord, is already measuring.", "So Dylan has an idea. One thousand flyers."]
BLOX = ["In this town you're born with ten thousand words. Then you're silent. Forever.", "Our neighbor ran out at nineteen. He has waved at his kids ever since.", "My brother Blue spent his on bedtime stories. For me.", "Every night I asked for one more. He always said yes."]
TRIP = ["can the people we lose still see us?", "yep. ready.", "the words are... swimming. just say her name. say her name normal.", "she knows. she always knew.", "she can. that's the problem."]
T, F, M = 'eleven_v4_turbo', 'eleven_v4', 'eleven_multilingual_v2'
JOBS = [('show', SHOW, cast.CHRIS, T, 'plain'), ('show', SHOW, cast.CHRIS, F, 'plain'), ('show', SHOW, cast.CHRIS, T, 'lively'), ('show', SHOW, cast.ED, T, 'plain'), ('show', SHOW, cast.ED, F, 'plain'),
        ('blox', BLOX, cast.DREW, T, 'plain'), ('blox', BLOX, cast.LAWRENCE, T, 'plain'), ('blue', ["Are you okay, bro?", "No. Save them."], cast.WARREN, T, 'plain'),
        ('trip', TRIP, cast.MATTHEW, T, 'plain'), ('trip', TRIP, cast.HOLLIS, T, 'plain'), ('trip', TRIP, cast.SAWYER, T, 'plain'),
        ('tags', ["[quickly, deadpan] So Dylan has an idea. One thousand flyers. But the print shop charges ten cents a page, and they have eleven dollars."], cast.CHRIS, T, 'plain')]
print('before', eleven.account())
for page, lines, v, m, mood in JOBS:
    n = '%s_%s_%s_%s' % (page, v['name'].split(' ')[0].lower(), {T: 'turbo', F: 'v4', M: 'm2'}[m], mood)
    try:
        y, w = eleven.raw('\n\n'.join(lines), v, mood, 'test', model=m); sf.write('out/t1/%s_raw.wav' % n, y, 48000)
        L = eleven.read_lines(lines, v, mood, 'test', model=m); print(n, 'raw %.1f s, %d words; cut into' % (len(y) / 48000, len(w)), [round(len(p) / 48000, 2) for p, _ in L], w[:4])
        import numpy as np; gap = np.zeros(int(.16 * 48000), 'float32'); sf.write('out/t1/%s.wav' % n, np.concatenate([q for p, _ in L for q in (p, gap)]), 48000)
        json.dump([x for _, x in L], open('out/t1/%s.json' % n, 'w'))
    except Exception as e: print(n, 'FAILED', type(e).__name__, str(e)[:300])
print('after', eleven.account(), 'ledger', eleven.store().spent(eleven.today()))
