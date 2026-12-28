#!/usr/bin/env python3
"""nyc.daily.aesthetic, style `slice`: one take round a New York block after a stolen slice (2026-12-22).

    python studio/slice_video.py SONG_DIR SEED OUT.mp4                     (CQ_WINDOW="t0,t1" picks the stretch of song)
    python studio/slice_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

A pigeon takes the food out of a man's hand while he looks at his phone. The camera flies after it once round the block
and it changes hands on a beat about every two seconds: a cab roof, a deli's awning, five rats, a stickball bat, a sofa
on a bicycle, a hydrant (a steam stack in the cold), the picket line's inflatable rat, double dutch, the roof of the
elevated train, a bath in a rooftop water tank, a washing line. A small window shows him the whole time, still
scrolling, now and then biting the air. The last landing is his hand, he takes the bite he thinks he has been taking,
the pigeon comes in again and the film is back at its first frame.

Why: New York pages live on what New Yorkers do not react to (reviews/2026-12-22-niche-winners.md: the row that will not
look at the showtime dancer), and this page's postcards had no event and nothing to wait for.

What differs from night to night (all knobs): block (five real ones), light (golden, day, dusk, snow), item, first and
order of the stops (8 street gags for 6 places), the hook, his clothes and every house. True things: the streets of each
block really meet, and an elevated line stands only where one runs over that street (BLOCKS). The houses, the shop names
and everything that happens are made up. No logos, no line bullets, no real people."""
import json, math, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K

FPS = 30
# A block: streets in the order the camera flies them with the houses on its left (so the block is the right way round on a
# map: 37 Av westbound, left into 81 St, left into Roosevelt Av, left into 82 St); el = the line over the third, or None, the words under the hook, building kinds, shop signs.
BLOCKS = {
    'jackson-heights': dict(streets=['37 Av', '81 St', 'Roosevelt Av', '82 St'], el='7', where='Jackson Heights, Queens', boro='queens', kinds=['prewar', 'low', 'tenement'], shops=['PANADERIA', 'SARI PALACE', 'MOMO', 'FARMACIA', 'JEWELERS', 'TAQUERIA', 'PHONE REPAIR', 'BAKERY']),
    'astoria': dict(streets=['32 St', '30 Av', '31 St', '31 Av'], el='N', where='Astoria, Queens', boro='queens', kinds=['tenement', 'low', 'tenement'], shops=['BAKERY', 'FISH MARKET', 'CAFE', 'OLIVE OIL', 'PHARMACY', 'BUTCHER', 'PIZZA', 'LAUNDROMAT']),
    'bensonhurst': dict(streets=['85 St', '20 Av', '86 St', '21 Av'], el='D', where='Bensonhurst, Brooklyn', boro='brooklyn', kinds=['low', 'tenement', 'low'], shops=['PORK STORE', 'PASTRY SHOP', 'FRUIT MARKET', 'BUBBLE TEA', 'PHARMACY', 'NAILS', 'PIZZA', 'SHOE REPAIR']),
    'fordham': dict(streets=['Walton Av', 'E 181 St', 'Jerome Av', 'E Burnside Av'], el='4', where='Jerome Av, the Bronx', boro='bronx', kinds=['prewar', 'tenement', 'prewar'], shops=['AUTO GLASS', 'CUCHIFRITOS', 'BARBER SHOP', 'FARMACIA', 'UNISEX SALON', '99c & UP', 'LAUNDROMAT', 'BOTANICA']),
    'east-village': dict(streets=['St Marks Pl', '1 Av', 'E 7 St', 'Avenue A'], el=None, where='East Village, Manhattan', boro='manhattan', kinds=['tenement', 'tenement', 'brownstone'], shops=['RECORDS', 'RAMEN', 'TATTOO', 'PIEROGI', 'VINTAGE', 'PIZZA', 'BOOKS', 'EGG CREAMS']),
}
TIMES = ['golden', 'day', 'dusk', 'snow']
ITEMS = {'slice': 'slice', 'bagel': 'bagel', 'pretzel': 'pretzel'}
STREET = ['cab', 'awning', 'rats', 'stickball', 'couch', 'hydrant', 'inflatable', 'dutch']
WHAT = {'cab': 'a cab roof', 'awning': 'a deli awning', 'rats': 'five rats', 'stickball': 'a stickball bat', 'couch': 'a sofa on a bike', 'hydrant': 'the hydrant', 'inflatable': 'an inflatable rat', 'dutch': 'double dutch', 'train': 'the el', 'tank': 'a bath in a water tank', 'laundry': 'a washing line'}
HOOKS = {'noticed': "his {i} got stolen.<br>he hasn't noticed.", 'holding': 'he still thinks<br>he has his {i}.', 'phone': 'new yorker loses {i}.<br>does not look up.', 'again': 'his {i} is gone.<br>he is still on his phone.'}
ENDS = {'slice': 'never looked up.', 'bagel': 'never looked up.', 'pretzel': 'never looked up.'}
HIM = [dict(skin='#d99a6c', top='#d8452e', hat='#ffb52e'), dict(skin='#7a4a2e', top='#2f6fd0', hat='#ff7f50'), dict(skin='#f1c49b', top='#38855c', hat='#e8455a'), dict(skin='#5b3522', top='#f0b02a', hat='#2f6fd0')]
LEGS = 10


def order(rng, el, first=None, time='golden'):
    """The nine stops after the theft: four in the street, the el (or something that throws it up), the roof, the line, two in the street."""
    pool = STREET[:]; rng.shuffle(pool)
    if first in pool: pool.remove(first); pool.insert(0, first)
    up = None
    if not el:
        up = next(k for k in ('hydrant', 'stickball', 'inflatable') if k != first); pool.remove(up)
    s = pool[:6]
    # the sofa and the cab both ride the road and the hydrant and the rat both stand at the kerb: not one after the other
    return ['steal'] + s[:4] + [up or 'train', 'tank', 'laundry'] + s[4:6]


def clock(song, t0, song_dir):
    """The eleven landings and the length, in seconds from the start: every landing a beat, about 1.9 s apart, and the
    whole thing whole beats long, so the song's own pulse carries every hand-over."""
    import beat as audio, soundfile as sf
    spb = 60.0 / song['tempo']; n = max(2, int(round(1.9 / spb)))
    if n % 2 and n > 3: n = n - 1 if abs((n - 1) * spb - 1.9) < abs((n + 1) * spb - 1.9) else n + 1
    tail = int(math.ceil(2.4 / spb)); import pagetake as PT
    last = math.floor((audio.beat_of_time(song, sf.info(PT.master_of(song_dir)).duration) - n * LEGS - tail - 1) / 4) * 4      # it must end inside the song
    b0 = max(0, min(int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4), last))
    ts = audio.time_of_beat(song, b0); at = [audio.time_of_beat(song, b0 + n * i) - ts for i in range(LEGS + 1)]
    return ts, [round(float(x), 4) for x in at], round(float(audio.time_of_beat(song, b0 + n * LEGS + tail) - ts), 3)


def plan(song_dir, seed, t0):
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as f: song = json.load(f)
    rng = random.Random(seed * 104729 + 17)
    block = K.pick('block', sorted(BLOCKS), rng); time = K.pick('time', TIMES, rng); item = K.pick('item', list(ITEMS), rng, [3, 1, 1])
    first = K.pick('first', STREET, rng); hook = K.pick('hook', list(HOOKS), rng); b = BLOCKS[block]
    ts, at, dur = clock(song, t0, song_dir); gags = order(rng, b['el'], first, time); him = rng.choice(HIM); shops = b['shops'][:]; rng.shuffle(shops)
    air = [round(at[2] + .4, 2), round(at[5] + .3, 2), round(at[8] + .2, 2)]
    sp = dict(seed=seed * 31 + 7, n=int(round(dur * FPS)), dur=dur, at=at, gags=gags, time=time, item=item, el=bool(b['el']), kinds=b['kinds'], low=1.0, shops=shops, streets=b['streets'], where=b['where'], him=him,
              air=air, pig=[round(at[3] + .6, 2), round(at[6] + .6, 2)], hook=HOOKS[hook].format(i=ITEMS[item]), end=ENDS[item], endAt=.75, credit='\u266a %s, Close Quarters' % song.get('title', ''))
    return sp, ts, dict(gags=gags, block=block)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; w = os.environ.get('CQ_WINDOW')
    sp, ts, info = plan(song_dir, seed, float(w.split(',')[0]) if w else 23.0)
    if '--spec' in sys.argv:
        with open(out, 'w') as f: json.dump(sp, f)
        return
    import pagetake as PT
    tmp = tempfile.mkdtemp(prefix='slice-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json')
    with open(sj, 'w', encoding='utf-8') as f: json.dump(dict(spec=sp, dur=sp['dur'], out=vid), f, ensure_ascii=False)
    cmd = [sys.executable, os.path.join(HERE, 'animkit', 'skills', 'slice', 'build_slice.py'), sj]; env = PT.chrome_env(); env.setdefault('CQ_WORKERS', '1')      # one Chrome: software GL uses every core already, several fight over them (19 min against 10)
    print('slice:', info['block'], sp['time'], sp['item'], ' > '.join(sp['gags']), '| %.1f s from %.2f' % (sp['dur'], ts), flush=True)
    try:
        if '--frames' in sys.argv:
            import glob
            import onetake_video as OT
            fr = [min(int(x), sp['n'] - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            r = subprocess.run(cmd + ['--snap', ','.join('%.4f' % (f / FPS) for f in fr)], env=env, capture_output=True, text=True); fs = sorted(glob.glob(os.path.join(tmp, 'v.snaps', '*.png')))
            if not fs: sys.exit('slice: no frames\n' + r.stdout[-1500:] + r.stderr[-1500:])
            OT.sheet(fs, ['%d' % f for f in fr], out); return
        r = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if not os.path.exists(vid): sys.exit('slice: the page failed\n' + r.stdout[-2000:] + r.stderr[-2000:])
        PT.mux(vid, song_dir, ts, sp['dur'], out)
        with open(out[:-4] + '.json', 'w', encoding='utf-8') as f: json.dump(dict(K.record(), plan=dict(info, t0=round(ts, 3), t1=round(ts + sp['dur'], 3))), f, ensure_ascii=False)
        print('done', out, '%.1f s' % sp['dur'])
    finally: shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__': main()
