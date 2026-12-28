"""FOUR ROOMMATES, ONE FREE ROOM (Fixation from 8.145 s, 43 s, 2026-12-28; Dylan's yes to the script). A told film: the lines are spoken, not sung.
Four people on one couch, and the couch is against a door that says FREE ROOM. Something knocks, on the song's beat. Each says why the room is
his, each worse than the one before. On the drop (24.0) the door opens: Dave never moved out, they moved a couch. The last picture is the first
one with him on the couch. Every time below is a second of the FILM; B(n) is the song's n-th beat in it."""
import math
S0, BEAT = 8.1451, .49938
B = lambda n: round(n * BEAT, 3)
DROP = B(48)

AT = dict(red=3.35, blue=7.5, kim=11.3, green=15.6, pipes=22.3, dave=27.95, bread=32.15, last=41.95)
SPOKEN = [
    dict(who='red', at=AT['red'], read="[matter of fact] Dave moved out. I get his room. Mine has no window.", text="Dave moved out. I get his room. Mine has no window."),
    dict(who='blue', db=3, at=AT['blue'], read="[tired, flat] I sleep in the shower. You people keep showering.", text="I sleep in the shower. You people keep showering."),
    dict(who='kim', db=1.5, at=AT['kim'], read="[sleepy, flat] I sleep in the fridge. I get out when somebody wants milk.", text="I sleep in the fridge. I get out when somebody wants milk."),
    dict(who='green', db=5, at=AT['green'], read="[polite, deadpan] I don't live here. I came to fix the wifi. In 2019.", text="I don't live here. I came to fix the wifi. In 2019."),
    dict(who='red', db=2, at=AT['pipes'], read="[dismissive] Pipes.", text="Pipes."),
    dict(who='dave', db=2.5, at=AT['dave'], read="[exhausted, hoarse] I never moved out. You moved a couch.", text="I never moved out. You moved a couch."),
    dict(who='dave', db=5, at=AT['bread'], read="[flat] I'm getting a sandwich.", text="I'm getting a sandwich."),
    dict(who='dave', db=2, at=AT['last'], read="[mouth full, flat] Pipes.", text="Pipes.")]

# ---- small tools
def merge(*ds): out = {}; [out.update(d) for d in ds]; return dict(sorted(out.items()))
def pulses(times, amp=1.0, base=0.0):
    """a value that jumps at each of `times` and settles; times: [(second, how hard)]"""
    k = {-1.0: base}
    for t, a in times: k.update({t - .034: base, t: base + amp * a, t + .07: base - .35 * amp * a, t + .15: base + .12 * amp * a, t + .23: base})
    return dict(sorted(k.items()))
def vec(base, i, times, amp):
    p = pulses(times, amp); return {t: [b + (v if n == i else 0) for n, b in enumerate(base)] for t, v in p.items()}
def steps(t0, t1, f, reach=.34, lift=.16, w=.2, rest=((-.25, 0, .02), (.25, 0, -.02))):
    """feet of somebody who walks between t0 and t1, f steps a second"""
    k = {t0 - .12: [list(rest[0]), list(rest[1])]}; n = int((t1 - t0) * 15)
    for i in range(n + 1): t = t0 + (t1 - t0) * i / n; q = (t - t0) * f * math.pi; k[round(t, 3)] = [[-w, lift * max(0, math.cos(q)), reach * math.sin(q)], [w, lift * max(0, -math.cos(q)), -reach * math.sin(q)]]
    k[t1 + .14] = [list(rest[0]), list(rest[1])]; return k
def swings(t0, t1, f, side, r=.3, y=.1, z=.12):
    k = {}; n = int((t1 - t0) * 15)
    for i in range(n + 1): t = t0 + (t1 - t0) * i / n; q = (t - t0) * f * math.pi; k[round(t, 3)] = [side * .7, y, z - side * r * math.sin(q)]
    return k
def bobs(t0, t1, f, h=1.06, a=.05): return {round(t0 + i / 15, 3): h + a * abs(math.cos(i / 15 * f * math.pi)) for i in range(int((t1 - t0) * 15) + 1)}

# ---- he knocks: two beats of every four, quietly while they talk, harder when they stop
KNOCK = [(B(n), .8) for n in (1, 2, 5, 6)] + [(B(n), .4) for n in (9, 10, 13, 14, 17, 18, 21, 22, 25, 26, 29, 30, 33, 34, 37, 38)] + [(B(40), .7), (B(41), .8), (B(42), .95), (B(43), 1.1), (B(44), 1.2)]
AGAIN = [(B(82), .8), (B(83), .85)]
HOME, FAR = [0, 0, -.62], [0, 0, 6.35]
# the flight: a shove, two hops, half a turn, and the front wall
F1 = DROP + 1.3; FLY = [round(DROP + i / 30, 3) for i in range(40)] + [round(F1 + i * .05, 3) for i in range(1, 9)]
def fly(t):
    u = min(1, max(0, (t - DROP) / (F1 - DROP))); e = 1 - (1 - u) ** 2.1; hop = .62 * abs(math.sin(math.pi * min(1, u / .52))) if u < .52 else .24 * abs(math.sin(math.pi * (u - .52) / .3)) if u < .82 else 0
    a = max(0, t - F1); q = math.exp(-9 * a) * math.cos(26 * a) if t >= F1 else 0
    return dict(at=[.35 * math.sin(math.pi * u), hop + .08 * abs(q) * (a > 0), HOME[2] + (FAR[2] - HOME[2]) * e], yaw=180 * (u * u * (3 - 2 * u)), pitch=-11 * math.sin(math.pi * min(1, u * 1.6)) + 7 * math.sin(math.pi * u * 3) * (1 - u) - 6 * q * (a > 0), roll=9 * math.sin(math.pi * 2 * u) * (1 - .4 * u))
def ride(t, loc):
    f = fly(t); a = math.radians(f['yaw']); x, y, z = loc; return [f['at'][0] + x * math.cos(a) + z * math.sin(a), y + .55 * f['at'][1], f['at'][2] - x * math.sin(a) + z * math.cos(a)]
COUCH_FLY = {q: {t: fly(t)[q] for t in FLY} for q in ('at', 'yaw', 'pitch', 'roll')}

# ---- people
CAST = {
    'red': dict(shirt='#c8302a', pants='#39415a', skin='#eec7a4', hat='santa', hair='#4a2a18', shoes='#2a2422'),
    'blue': dict(shirt='#2f7fd8', robe='#eaf3fb', pants='#39415a', skin='#dcae84', hat='elf', hair='#3a2418', shoes='#e8dcc4'),
    'kim': dict(shirt='#ff8fb4', stripes='#fff0f4', pants='#5a4a86', skin='#f3cfae', hair='#1c1518', cut='long', shoes='#fff4e0'),
    'green': dict(shirt='#46a94e', pants='#4a3c30', skin='#a86e48', hair='#1c120e', cap='#2f7a38', belt=1, shoes='#5a3c22'),
    'dave': dict(shirt='#a9cdee', stripes='#f6fbff', pants='#a9cdee', skin='#f0c8a4', hair='#8a5228', cut='tuft', longbeard='#96592c', brow='#6a3c1a', shoes='#f2e6d0'),
}
NOD = pulses(KNOCK, 5)
def sit(who, **o):
    p = dict(red=dict(at=[-1.08, 0, .06], ry=5, tilt=-3), kim=dict(at=[0, 0, -.02], ry=0), blue=dict(at=[1.08, 0, .06], ry=-5, tilt=3), green=dict(at=[0, 0, -.56], ry=0, hip=2.0, feet=[[-.34, 1.3, .3], [.34, 1.3, .3]]))[who]
    return {**dict(on='couch', pose='chair', hip=.92, lean=2, nod=NOD, lb=[-.24, .12, .52], rb=[.24, .12, .52], lhand='open', rhand='open', lpole=[-.35, -1, -.3], rpole=[.35, -1, -.3]), **p, **o}
ROUTER = dict(router={'in': 'kim.head', 'off': [0, 1.02, .12], 'rot': [0, 0, 0]})          # Green has put it on Kim's head; it blinks
def four(red={}, blue={}, kim={}, green={}):
    return dict(red=sit('red', **{**dict(mood='flat', gaze=[0, 0]), **red}), blue=sit('blue', **{**dict(mood='tired', gaze=[0, 0]), **blue}), kim=sit('kim', **{**dict(mood='worn', gaze=[0, 0]), **kim}), green=sit('green', **{**dict(mood='hopeful', gaze=[0, 0], rb=[.34, .2, .5], lb=[-.34, .2, .5]), **green}))
SHOVED = dict(couch=dict(at=vec(HOME, 2, KNOCK, .07), pitch=pulses(KNOCK, 1.6)), door=dict(shake=pulses(KNOCK, 1), sign=merge({-1: 0}, {B(40): 0, B(40) + .1: 2, B(42): 2, B(42) + .1: 5, B(43): 5, B(43) + .1: 9, B(44): 9, B(44) + .08: 19, B(44) + .25: 15})))

DUSTS = [[t, x, 5.25, -1.2, 1.9, .55 * a, 1.3] for t, a in KNOCK if a > .6 for x in (0,)]
sets = {
  'flat': [
    dict(air=dict(name='air', up='#cfe2ff', down='#b08a66', power=.85)),
    dict(floor=dict(size=[10.6, 9.4], at=[0, 0, 2.9], wood='#b07a4a', rep=4, rough=.5)),
    dict(wall=dict(name='back', size=[10.6, 6.3], at=[0, 0, -1.62], color='#f0b060', holes=[[0, 2.1, 5.3]], skirt='#fff0d8')),
    dict(wall=dict(name='left', size=[9.4, 6.3], at=[-5.2, 0, 2.9], ry=90, color='#e89a58', skirt='#fff0d8')),
    dict(wall=dict(name='right', size=[9.4, 6.3], at=[5.2, 0, 2.9], ry=-90, color='#e89a58', skirt='#fff0d8')),
    dict(wall=dict(name='front', size=[10.6, 6.3], at=[0, 0, 7.4], ry=180, color='#f0b060', skirt='#fff0d8')),
    dict(box=dict(name='roof', size=[10.6, .1, 9.4], at=[0, 6.35, 2.9], color='#fff2dc')),
    dict(freedoor=dict(name='door', at=[0, 0, -1.55], w=2.1, h=5.3, color='#2f8f94')),
    dict(dream=dict(name='dream', at=[0, 0, -1.75])),
    dict(couch=dict(name='couch', at=HOME, color='#8a5ad0', w=3.3)),
    dict(router=dict(name='router', at=[0, -9, 0], s=1.0)),
    dict(sandwich=dict(name='bread', at=[0, -9, 0], s=1.0)),
    dict(counter=dict(name='c1', at=[-4.55, 0, 3.4], ry=90, w=4.2, color='#4f9a94', sink=True)),
    dict(box=dict(name='boxes', size=[1.2, .9, 1.0], at=[4.2, .45, 1.0], color='#c89a62')), dict(box=dict(name='boxes2', size=[.9, .7, .8], at=[4.25, 1.25, 1.0], color='#d8aa70')),
    dict(box=dict(name='tv', size=[2.6, .5, .6], at=[2.6, .25, 7.0], color='#7a4a30')),
    dict(pendant=dict(name='pend', at=[0, 5.35, 2.6], color='#ff7a4a')),
    dict(dust=dict(name='dust', count=130)),
    dict(spot=dict(name='key', at=[-2.6, 5.9, 5.8], to=[0, 1.9, -.6], color='#fff0d6', power=62, angle=40, soft=.9, far=16)),
    dict(glow=dict(name='fill', at=[2.6, 3.6, 4.4], color='#ffd2a0', power=11, reach=12)),
    dict(spot=dict(name='back2', at=[2.0, 5.9, -.4], to=[0, 2.2, 6.0], color='#ffe8c8', power=40, angle=44, soft=.9, far=14, lit=0)),
    dict(spot=dict(name='sun', at=[1.4, 5.4, -8.4], to=[0, 1.0, .8], color='#fff0c0', power=95, angle=34, soft=.5, far=22, lit=0)),
    dict(glow=dict(name='day', at=[0, 3.6, -4.2], color='#fff2d8', power=22, reach=13, lit=0)),
  ],
  'cupboard': [
    dict(air=dict(name='air', up='#ffe6c0', down='#a87a50', power=.6)), dict(floor=dict(size=[4, 3], at=[0, 0, 0], wood='#a06a40', rep=1)), dict(cupboard=dict(name='cup', at=[0, 0, 0])),
    dict(wall=dict(name='w1', size=[4, 6], at=[-3.25, 0, .06], color='#f0b060', bare=True)), dict(wall=dict(name='w2', size=[4, 6], at=[3.25, 0, .06], color='#f0b060', bare=True)), dict(box=dict(name='lintel', size=[2.6, 2, .1], at=[0, 5.6, 0], color='#f0b060')),
    dict(spot=dict(name='key', at=[-1.4, 4.4, 3.6], to=[.1, 2.3, -.6], color='#fff0d8', power=24, angle=34, soft=.9)), dict(glow=dict(name='bulb', at=[-.05, 3.5, -.2], color='#ffc878', power=5, reach=5)),
  ],
  'bath': [
    dict(air=dict(name='air', up='#dff2ff', down='#a8c0c4', power=.7)), dict(floor=dict(size=[6, 6], at=[0, 0, 1.6], a='#f4f0e6', b='#7fc4cc', rep=2)), dict(shower=dict(name='sh', at=[0, 0, 0])),
    dict(wall=dict(name='w1', size=[4, 6], at=[-3.3, 0, .0], color='#8ed0d4', bare=True)), dict(wall=dict(name='w2', size=[4, 6], at=[3.3, 0, .0], color='#8ed0d4', bare=True)), dict(box=dict(name='lintel', size=[2.7, 1.4, .1], at=[0, 5.8, -.4], color='#8ed0d4')),
    dict(pillow=dict(name='pil', at=[-.42, 1.05, -1.42], rot=[-14, 8, 6], s=.95)), dict(quilt=dict(name='qu', at=[0, .62, -.72], rot=[-20, 0, 0], size=[1.5, .5, 1.1])), dict(umbrella=dict(name='umb', at=[0, -9, 0])), dict(toothbrush=dict(name='tb', at=[0, -9, 0], s=1.5)),
    dict(spot=dict(name='key', at=[-1.2, 5.2, 4.4], to=[0, 1.6, -.8], color='#f4fbff', power=34, angle=34, soft=.9)), dict(glow=dict(name='fill', at=[1.4, 2.6, 2.4], color='#ffe0c0', power=4, reach=8)),
  ],
  'kitchen': [
    dict(air=dict(name='air', up='#ffe8cc', down='#b08a66', power=.6)), dict(floor=dict(size=[7, 6], at=[0, 0, 1.6], wood='#b07a4a', rep=3)), dict(wall=dict(name='w', size=[8, 6], at=[0, 0, -1.5], color='#e89a58')),
    dict(fridge=dict(name='fr', at=[0, 0, -.1], empty=True, stuck=[['note', -.3, 2.4, -5], ['photo', .2, 2.2, 6]])), dict(quilt=dict(name='qu', at=[0, .74, -.42], rot=[-24, 0, 0], size=[1.2, .52, .8], colors=['#ff8fb4', '#fff0f4', '#8a7ad0', '#ffd86a'])), dict(pillow=dict(name='pil', at=[.34, 1.72, -1.12], rot=[0, 0, -8], s=.8)),
    dict(milk=dict(name='milk', at=[0, -9, 0], s=.95)), dict(bowl=dict(name='egg', at=[-.45, 2.76, -.9], s=.8)), dict(butter=dict(name='bt', at=[.35, 2.76, -.8])),
    dict(spot=dict(name='key', at=[1.6, 4.8, 4.4], to=[0, 1.6, -.6], color='#fff0d8', power=20, angle=34, soft=.9)), dict(glow=dict(name='cold', at=[0, 2.6, -.2], color='#d4eeff', power=2.2, reach=4)),
  ],
}

IN = ['front', 'dream']                                      # the far wall is behind the lens; nobody has seen the good room yet
WIDE = dict(hand=.5, blur=.12, focus=7.6)
def wide(t0, t1, a=0, b=1): return dict(WIDE, **{'from': [{t0: 0, t1: 0}, 2.95, {t0: 7.35 - .35 * a, t1: 7.35 - .35 * b}], 'to': [0, 2.62, -.6]}, fov=48)
w = lambda who, i: [l for l in SPOKEN if l['who'] == who][0]['at'] + i
R2, U2, K2, G2 = w('red', 2.42), w('blue', 1.86), w('kim', 2.04), w('green', 3.2)
D2, D3 = AT['dave'] + 2.6, AT['bread']
IN2 = 34.95; SLAM = B(74); PUSH = 38.65; SAT = B(80)

def runner(i, x, lane, t0):
    """one of them, off the couch and through the good door: i-th in"""
    t1 = t0 + 1.45; return dict(at={t0: [x, 0, 5.3], t0 + .75: [x * .35 + lane * .6, 0, .3], t0 + 1.0: [lane, 0, -1.7], t1: [lane * 1.8, 0, -5.7]}, ry=180, pose='stand', hip=bobs(t0, t1, 5.6, 1.0, .1), feet=steps(t0, t1, 5.6, .55, .34), lean=16, nod=-8, mood='glad', open=.75, lb=swings(t0, t1, 5.6, -1, .5, .35, .3), rb=swings(t0, t1, 5.6, 1, .5, .35, .3), lhand='open', rhand='open')

shots = [
  # 1  frame 0: four on a couch, the couch against the door. It knocks
  dict(at=0, set='flat', hide=IN, cam=wide(0, 3.4), props={**ROUTER, **SHOVED, 'dust': dict(puffs=[d for d in DUSTS if d[0] < 4])},
       act=four(red=dict(twist={0: 0, .25: 14, .7: 14, 1.0: 0, 2.0: 0, 2.25: 10, 2.7: 0}, mood={1.3: 'flat', 1.7: 'smug'}, turn={0: 14, .9: 14, 1.3: 0}, gaze={0: [.6, 0], 1.2: [0, 0]}), kim=dict(tilt={0: 5, .25: 9, .6: -7, 1.0: 6, 1.5: 0, 2.1: -7, 2.6: 0}, mood='worn', shrug=1.2), blue=dict(twist={0: 0, .35: -16, .8: -4, 2.0: -14, 2.6: 0}, turn={0: -16, 1.0: 0, 2.0: -20, 2.8: 0}, gaze={0: [-.6, 0], 1.0: [0, 0]}, mood='frown'),
                green=dict(turn={0: 0, 1.0: 0, 1.25: -28, 1.9: -28, 2.3: 0}, gaze={0: [0, 0], 1.05: [-.6, -.2], 2.0: [0, 0]}, mood={1.0: 'hopeful', 1.3: 'wary', 2.3: 'hopeful'}))),
  # 2  Red: his case, then the room he has
  dict(at=3.4, set='flat', hide=IN, props={**ROUTER, **SHOVED}, cam=dict([('from', [{3.4: -.75, 5.7: -.82}, 2.5, {3.4: 2.75, 5.7: 2.45}]), ('to', [-.98, 2.2, -.6])], fov=45, hand=.7, focus='red', blur=.35),
       act=four(red=dict(turn={3.4: 3, 4.5: -2}, mood={3.5: 'smug', 4.6: 'plain', 5.5: 'flat'}, nod={3.4: 0, 3.9: -4, 4.3: 3, 4.75: -3, 5.2: 2}, gaze=[0, 0], rb={3.5: [.24, .12, .52], 4.55: [.24, .12, .52], 4.8: [.12, .55, .62], 5.5: [.12, .55, .62]}, rhand='point'), kim=dict(turn=-24, gaze=[-.6, .1], mood='flat'), green=dict(nod=14, gaze=[-.4, -.5]))),
  dict(at=R2, set='cupboard', cam=dict([('from', [.08, 2.55, {R2: 3.7, 7.5: 3.35}]), ('to', [.1, 2.4, -.6])], fov=45, hand=.7, focus='red', blur=.2),
       act=dict(red=dict(at=[-.32, 0, -.52], ry={R2: 0, R2 + .4: 6}, pose='stand', mood={R2 + .5: 'soft', 7.1: 'flat'}, turn={R2: 0, R2 + .35: 20, 6.8: 20, 7.05: -4}, nod={R2: 0, R2 + .35: -9, 6.8: -9, 7.05: 2}, gaze={R2: [.1, 0], R2 + .3: [.7, .5], 6.8: [.7, .5], 7.0: [0, 0]}, lb=[-.36, .1, .5], rb={R2 + .1: [.5, .1, .4], R2 + .45: [.72, .75, .5], 6.95: [.72, .75, .5], 7.25: [.5, .1, .4]}, rhand='open'))),
  # 3  Blue: the shower
  dict(at=7.5, set='flat', hide=IN, props={**ROUTER, **SHOVED}, cam=dict([('from', [{7.5: .72, 9.3: .8}, 2.5, {7.5: 2.75, 9.3: 2.45}]), ('to', [.98, 2.25, -.6])], fov=45, hand=.7, focus='blue', blur=.35),
       act=four(blue=dict(turn={7.5: 0, 8.4: 4}, mood='tired', cock={7.6: 0, 8.3: -5}, gaze={7.5: [0, 0], 8.4: [.1, -.1], 9.0: [-.7, 0]}, shrug={8.2: 0, 8.5: 1.3, 9.0: 0}), kim=dict(turn=20, gaze=[.6, 0], mood='flat'), green=dict(nod=14, gaze=[.4, -.5]))),
  dict(at=U2, set='bath', cam=dict([('from', [.02, 2.35, {U2: 4.75, 11.3: 4.35}]), ('to', [.1, 2.12, -.7])], fov=45, hand=.7, focus='blue', blur=.18),
       props={'umb': {'in': 'blue.r', 'level': [0, .22, -.1], 'rot': [0, 0, 9]}, 'tb': {'in': 'kim.l', 'off': [0, -.1, .16], 'rot': [80, 0, 40]}, 'sh': dict(run={U2 + .62: 0, U2 + .8: 1}, tap={U2 + .25: 0, U2 + .7: 170}, roof=3.55, roofx=.15)},
       act=dict(blue=dict(at=[-.3, .2, -.8], ry=4, pose='floor', hip=.4, lean=-3, mood={U2: 'dozy', U2 + .55: 'dozy', U2 + .85: 'flat'}, gaze={U2: [0, 0], 10.4: [.6, .1], 10.9: [0, 0]}, turn={10.2: 0, 10.4: 18, 10.85: 0}, rh=[.42, 2.0, -.42], rpole=[1, -.6, .2], lb=[-.3, .2, .5]),
                kim=dict(at=[1.42, 0, .62], ry=-48, pose='stand', mood='worn', gaze=[-.3, 0], turn=12, lh={round(U2 + i * .17, 2): [.98 + .09 * (i % 2), 2.28, 1.12] for i in range(12)}, rh={U2: [1.12, 2.0, -.1], U2 + .3: [1.08, 2.25, -.3], U2 + .7: [1.08, 2.2, -.36]}, rhand='fist', lpole=[-.4, -1, .5]))),
  # 4  Kim: the fridge
  dict(at=11.3, set='flat', hide=IN, props={**ROUTER, **SHOVED}, cam=dict([('from', [{11.3: .1, 13.3: 0}, 2.55, {11.3: 2.75, 13.3: 2.45}]), ('to', [0, 2.35, -.6])], fov=45, hand=.7, focus='kim', blur=.35),
       act=four(kim=dict(mood={11.4: 'worn', 13.0: 'flat'}, nod={11.3: 4, 12.0: 0, 12.7: 5}, gaze={11.3: [0, 0], 12.6: [0, -.1]}, lb=[-.1, .5, .42], rb=[.1, .5, .42], lhand='fist', rhand='fist', shrug={11.4: .5, 12.2: 1.4}), red=dict(turn=24, gaze=[.6, 0]), blue=dict(turn=-24, gaze=[-.6, 0], mood='worn'), green=dict(nod=20, gaze=[0, -.7], mood='wary'))),
  dict(at=K2, set='kitchen', cam=dict([('from', [{K2: .15, 15.6: .05}, 2.2, {K2: 4.5, 15.6: 4.1}]), ('to', [-.02, 1.95, -.6])], fov=45, hand=.7, focus='kim', blur=.18),
       props={'fr': dict(open={K2: 8, K2 + .4: 118}), 'milk': {'in': 'kim.l', 'level': [0, -.2, .12], 'rot': [0, 20, 0]}},
       act=dict(kim=dict(at=[.08, .12, -.84], size=.86, ry=-6, pose='floor', hip=.62, feet=[[-.24, .1, .74], [.24, .1, .7]], mood='dozy', noblink=True, cock=11, nod={K2: 9, 14.4: 9, 14.7: 5}, lh={K2: [-.42, .98, -.05], 14.05: [-.42, .98, -.05], 14.6: [-.62, 1.72, .42], 15.6: [-.62, 1.72, .42]}, rb=[.3, .15, .5], lpole=[-.6, -1, 0]),
                blue=dict(at=[-1.55, 0, 1.15], ry=128, pose='stand', mood='flat', gaze=[.2, -.3], turn=-22, nod=10, lh={14.2: [-1.35, 1.5, .8], 14.75: [-.8, 1.72, .55]}, lhand='open', rb=[.7, -.05, .1]))),
  # 5  Green, who lives nowhere
  dict(at=15.55, set='flat', hide=IN, props={**ROUTER, **SHOVED}, cam=dict([('from', [0, 3.75, {15.55: 2.75, G2: 2.4}]), ('to', [0, 3.5, -1.1])], fov=45, hand=.7, focus='green', blur=.35),
       act=four(green=dict(mood={15.6: 'hopeful', 17.6: 'soft', 18.7: 'plain'}, nod={15.6: 0, 16.4: -4, 17.2: 3, 18.3: 0}, turn={15.6: -5, 16.8: 4, 18.4: 0}, cock={16.4: 0, 16.9: 5, 18.6: 0}))),
  dict(at=G2, set='flat', hide=IN, props={**ROUTER, **SHOVED}, cam=dict([('from', [0, {G2: 3.3, 19.5: 3.05}, {G2: 4.5, 19.5: 6.2, 20.4: 6.4}]), ('to', [0, {G2: 2.9, 19.5: 2.7}, -.6])], fov=48, hand=.5, focus=6.4, blur=.12),
       act=four(red=dict(turn={G2: 18, 19.2: 44}, nod={G2: 0, 19.2: -20}, gaze={G2: [.2, 0], 19.1: [.6, .6]}, mood='startled'), kim=dict(nod={G2: 0, 19.3: -30}, gaze=[0, .8], mood='wary'), blue=dict(turn={G2: -18, 19.25: -44}, nod={G2: 0, 19.25: -20}, gaze={G2: [-.2, 0], 19.1: [-.6, .6]}, mood='startled'), green=dict(mood={19.2: 'plain', 19.8: 'hopeful'}, open={19.7: 0, 19.71: 0}, turn={19.5: 0, 19.9: -16, 20.3: 14}, gaze={19.4: [0, -.2], 19.8: [-.6, -.7], 20.2: [.6, -.7]}))),
  # 6  nobody talks. It knocks harder, the sign slips
  dict(at=B(41) - .06, set='flat', hide=IN, props={**ROUTER, **SHOVED, 'dust': dict(puffs=[d for d in DUSTS if d[0] > 19.5])}, cam=wide(20.4, 22.4, 1, 1.6),
       act=four(red=dict(gaze={21.0: [0, 0], 21.2: [.5, .3], 21.9: [-.5, .2], 22.2: [0, 0]}, mood='wary', lean=0), blue=dict(gaze={20.9: [0, 0], 21.1: [-.4, .5], 22: [0, 0]}, mood='wary'), kim=dict(mood='wary', gaze={21.4: [0, 0], 21.6: [0, .6]}), green=dict(mood='startled', turn={20.6: 0, 21.0: -40, 21.7: 38, 22.1: 0}, gaze=[0, -.2]))),
  dict(at=22.25, set='flat', hide=IN, props={**ROUTER, **SHOVED}, cam=dict([('from', [-.9, 2.42, {22.25: 2.05, 23.95: 1.6}]), ('to', [-1.0, 2.24, -.6])], fov=45, hand=.35, focus='red', blur=.4),
       act=four(red=dict(mood={22.3: 'smug', 23.2: 'smug', 23.5: 'plain', 23.8: 'wary'}, cock={22.2: 0, 22.5: 5, 23.2: 0}, gaze={22.3: [0, 0], 23.3: [0, 0], 23.55: [.75, .1]}, shrug={22.25: 0, 22.5: 1.2, 22.9: 0}, noblink=True), kim=dict(turn=-20, gaze=[-.5, .1], mood='wary'), green=dict(nod=12, mood='wary'))),
  # 7  THE DROP
  dict(at=DROP - .034, set='flat', hide=['dust'], light=.95,
       cam=dict([('from', {t: ride(t, [0, 2.75 - .1 * min(1, (t - DROP)), 4.7]) for t in FLY}), ('to', {t: ride(t, [0, 2.45, 0]) for t in FLY})], fov={DROP: 52, DROP + .35: 62, F1: 58, F1 + .5: 54}, hand=1.2, roll={DROP: 0, DROP + .4: -7, DROP + .85: 6, F1: 0}, jolt={F1 - .03: 0, F1: 1.6, F1 + .3: 0}, focus=4.9, blur=.08),
       props=dict(couch=COUCH_FLY, router={'in': {DROP + 1.0: 'kim.head', DROP + 1.05: ''}, 'off': [0, 1.02, .12], 'rot': [0, 0, 0]}, door=dict(open={DROP: 0, DROP + .2: 128, DROP + .36: 112, DROP + .55: 118}, sign=16), sun=dict(lit={DROP - .03: 0, DROP + .1: 1}), day=dict(lit={DROP - .03: 0, DROP + .1: 1}), back2=dict(lit={DROP + .4: 0, F1: 1}), key=dict(lit={DROP + .5: 1, F1: .8})),
       act={**{n: sit(n, nod={DROP: 0, DROP + .12: -20, F1 - .02: -8, F1 + .08: 26, F1 + .45: 0}, lean={DROP: 2, DROP + .12: -10, F1: -4, F1 + .08: 22, F1 + .5: 2}, mood={DROP + .05: 'shocked', F1 + .55: 'startled'}, open={DROP: 0, DROP + .1: 1, F1 + .1: 1, F1 + .5: .12}, twist={DROP: 0, DROP + .3: 9 * s, DROP + .7: -8 * s, F1 + .3: 0}, tilt={DROP: 0, DROP + .35: 8 * s, DROP + .8: -9 * s, F1 + .2: 0}, noblink=True,
                        lb={DROP: [-.24, .12, .52], DROP + .16: [-.62, 1.5, .3], DROP + .5: [-.8, 1.35, .4], DROP + .8: [-.55, 1.55, .3], F1 + .05: [-.6, 1.2, .5], F1 + .5: [-.24, .14, .52]}, rb={DROP: [.24, .12, .52], DROP + .16: [.62, 1.55, .3], DROP + .5: [.5, 1.6, .4], DROP + .8: [.8, 1.35, .3], F1 + .05: [.6, 1.2, .5], F1 + .5: [.24, .14, .52]}) for n, s in (('red', -1), ('blue', 1), ('kim', .6), ('green', -.7))},
            'dave': dict(at=[0, 0, -1.95], ry=0, pose='stand', mood='flat', rb=[.42, .95, .62], rhand='fist', lb=[-.7, -.05, .1])}),
  # 8  who it was
  dict(at=F1 + .95, set='flat', hide=['router', 'front'], cam=dict([('from', [0, 2.7, {F1 + .95: 4.9, 28.1: 4.2}]), ('to', [0, 2.35, -1.9])], fov=45, hand=.5, focus='dave', blur=.15), light=.92,
       props=dict(couch=dict(at=FAR, yaw=180), door=dict(open=118, sign=15), sun=dict(lit=1), day=dict(lit=1), key=dict(lit=.75), dust=dict(puffs=[[F1 + .7, 0, 4.7, -1.2, 1.8, .5, 1.6]])),
       act=dict(dave=dict(at=[0, 0, -1.9], ry=0, pose='stand', mood='flat', swing={26: 0, 27: 1, 28: 0}, rb={26.8: [.42, .95, .62], 27.05: [.42, .95, .62], 27.5: [.7, -.02, .12]}, rhand={0: 'fist'}, lb=[-.7, -.05, .1], gaze={26.4: [0, 0], 27.3: [0, 0]}, nod={26.2: 0, 27.6: 4}))),
  dict(db=2.5, at=AT['dave'] + .2, set='flat', hide=['router', 'front'], light=.92, cam=dict([('from', [{28.1: .25, 30.5: .15}, 2.62, {28.1: 1.75, 30.5: 1.3}]), ('to', [0, 2.3, -1.9])], fov=45, hand=.7, focus='dave', blur=.35),
       props=dict(couch=dict(at=FAR, yaw=180), door=dict(open=118, sign=15), sun=dict(lit=1), day=dict(lit=1), key=dict(lit=.75)),
       act=dict(dave=dict(at=[0, 0, -1.9], ry=4, pose='stand', mood={28.2: 'tired', 29.7: 'flat'}, turn={28.2: -4, 28.9: 3, 29.6: 0}, nod={28.3: 2, 28.8: -4, 29.5: 4, 30.1: 0}, gaze=[0, 0], rb=[.7, -.03, .12], lb=[-.7, -.03, .12], swing={28.2: .2, 29.4: -.2}))),
  # 9  "...a couch." They look at it
  dict(at=D2, set='flat', hide=['router'], light=.95, cam=dict([('from', [0, 2.85, {D2: .55, D3: .85}]), ('to', [0, 2.45, 6.35])], fov=45, hand=.5, focus=5.6, blur=.1),
       props=dict(couch=dict(at=FAR, yaw=180), door=dict(open=118), sun=dict(lit=.5), day=dict(lit=1), back2=dict(lit=1.35), key=dict(lit=.6)),
       act={n: sit(n, nod={31.0: 0, 31.0 + d: 0, 31.3 + d: 26, 32.0: 26}, gaze={31.0 + d: [0, 0], 31.2 + d: [0, -.8]}, mood={30.6: 'startled', 31.5 + d: m}, turn={31.0 + d: 0, 31.3 + d: q}) for n, d, m, q in (('red', .05, 'worn', 8), ('blue', .2, 'worn', -8), ('kim', .32, 'flat', 0), ('green', .5, 'wary', 0))}),
  # 10  he has been in there three weeks
  dict(at=D3, set='flat', hide=['router', 'front'], light=.92, cam=dict([('from', [.55, 2.6, {D3: 1.7, 34: 1.55}]), ('to', [{D3: .05, 33.2: .05, 33.9: .3}, 2.32, -1.9])], fov=45, hand=.7, focus={D3: 3.5, 33.2: 3.4, 33.8: 1.6}, blur=.3),
       props=dict(couch=dict(at=FAR, yaw=180), door=dict(open=118, sign=15), sun=dict(lit=1), day=dict(lit=1), key=dict(lit=.75)),
       act=dict(dave=dict(at={33.15: [0, 0, -1.9], 33.6: [-.25, 0, -.7], 34.05: [-1.1, 0, 1.6]}, ry={D3: 6, 33.1: 6, 33.35: -16}, pose='stand', hip=merge({D3: 1.06}, bobs(33.15, 34.1, 3.4)), feet=steps(33.15, 34.1, 3.4), mood='flat', gaze={D3: [0, 0], 32.9: [0, 0], 33.15: [-.6, 0]}, nod={32.2: 0, 32.6: 5, 33.0: 0}, lb=merge({D3: [-.7, 0, .12]}, swings(33.15, 34.1, 3.4, -1)), rb=merge({D3: [.7, 0, .12]}, swings(33.15, 34.1, 3.4, 1)), swing={33.1: 0, 33.5: -1.2}))),
  # 11  four people, an empty room
  dict(at=34.0, set='flat', hide=['router'], light=1.0, cam=dict([('from', [0, 2.85, {34.0: 1.1, IN2: 1.7}]), ('to', [0, 2.5, 6.35])], fov=45, hand=.5, focus=5.2, blur=.1),
       props=dict(couch=dict(at=FAR, yaw=180), door=dict(open=118), sun=dict(lit=.5), day=dict(lit=1), back2=dict(lit=1.7), key=dict(lit=.6)),
       act={n: sit(n, mood={34.0: 'startled', 34.3: 'awe', 34.75: 'glad'}, gaze={34.0: [0, 0], 34.42: [0, 0], 34.55: [q, 0], 34.75: [0, 0]}, turn={34.4: 0, 34.55: 26 * q, 34.72: 26 * q, 34.85: 0}, lean={34.75: 2, IN2: 16}, open={34.2: 0, 34.4: .25, 34.8: .7}, noblink=True) for n, q in (('red', 1), ('blue', -1), ('kim', .7), ('green', -.3))}),
  dict(at=IN2, set='flat', hide=['router'], light=.9, cam=dict([('from', [{IN2: 0, 36.6: .1}, 2.5, {IN2: -7.6, 36.6: -7.9}]), ('to', [0, 2.35, 2.0])], fov=48, hand=.8, focus={IN2: 8, 36.3: 3.2}, blur=.12),
       props=dict(couch=dict(at=FAR, yaw=180), door=dict(open=118, sign=15), sun=dict(lit=.35, at=[1.4, 5.4, -6.9], to=[0, 1.2, 3]), day=dict(lit=.75), back2=dict(lit=1), key=dict(lit=.8)),
       act=dict(red=runner(0, -1.0, -.42, IN2 - .02), blue=runner(1, 1.0, .46, IN2 + .1), kim=runner(2, 0, .05, IN2 + .3), green=runner(3, .3, -.1, IN2 + .55))),
  # 12  the door
  dict(at=36.55, set='flat', hide=['router', 'front'], cam=wide(36.55, PUSH, 1, 1.4),
       props=dict(couch=dict(at=[0, -9, 0]), door=dict(open={36.55: 118, SLAM - .2: 100, SLAM: 0}, shake=pulses([(SLAM, 1.6)], 1), sign={SLAM: 15, SLAM + .1: -9, SLAM + .3: 6, SLAM + .5: 0}), sun=dict(lit={36.55: .8, SLAM - .05: .5, SLAM: 0}), day=dict(lit={36.55: .8, SLAM - .05: .5, SLAM: 0}), dust=dict(puffs=[[SLAM, 0, 5.25, -1.2, 1.9, .6, 1.3]]), bread={'in': 'dave.r', 'level': [0, .06, .24], 'rot': [0, 20, 0], 's': 1.25}, dream={}),
       act=dict(dave=dict(at={36.9: [-3.2, 0, 1.5], 37.65: [-.55, 0, 1.0]}, ry={36.9: 95, 37.5: 95, 37.75: 135, 38.0: 135, 38.25: 22}, pose='stand', hip=merge(bobs(36.9, 37.65, 3.6), {37.8: 1.06}), feet=steps(36.9, 37.65, 3.6), mood='flat', turn={37.7: 0, 37.85: 12, 38.0: 12, 38.2: -14}, gaze={38.0: [0, .2], 38.2: [0, 0]}, lb=merge(swings(36.9, 37.65, 3.6, -1), {37.8: [-.7, 0, .1]}), rb=[.35, .5, .6], nod=0))),
  dict(at=PUSH, set='flat', hide=['router', 'front', 'dream'], cam=wide(PUSH, SAT, 1.4, 1),
       props=dict(couch=dict(at={PUSH - .3: [0, 0, 3.4], SAT - .32: [0, 0, -.7], SAT - .2: HOME}, pitch=pulses([(SAT - .3, 1)], 2)), door=dict(shake=pulses([(SAT - .3, 1)], 1)), bread={'at': [.0, .84, 0], 's': 1.25} if 0 else {'at': [0, -9, 0]}),
       act=dict(dave=dict(at={PUSH - .3: [0, 0, 4.95], SAT - .32: [0, 0, .85], SAT - .2: [0, 0, .95]}, ry=180, pose='stand', hip=bobs(PUSH - .3, SAT, 3.6, .96), feet=steps(PUSH - .3, SAT - .3, 3.6, .4), lean=24, nod=-10, mood='flat', lb=[-.45, .72, .72], rb=[.45, .72, .72], lhand='open', rhand='open'))),
  # 13  the first picture again
  dict(at=SAT, set='flat', hide=['router', 'front', 'dream'], cam=wide(SAT, 43, 1, 0),
       props=dict(couch=dict(at=vec(HOME, 2, AGAIN, .07), pitch=pulses([(SAT + .1, 2.2)] + AGAIN, 1.6)), door=dict(shake=pulses(AGAIN, 1)), bread={'in': 'dave.r', 'level': [0, .04, .2], 'rot': [0, 10, {SAT: 0, 40.6: 0, 40.8: 24}], 's': 1.15}),
       act=dict(dave=sit('kim', hip={SAT: 1.35, SAT + .12: .84, SAT + .26: .94}, nod=merge(pulses(AGAIN, 5), {40.5: 0, 40.78: 12, 40.95: 2}), mood={40.7: 'flat', 40.9: 'munch', 41.8: 'flat'}, open={40.5: 0, 40.68: .95, 40.82: .1}, chew={40.86: 0, 40.9: 1, 41.8: 1, 41.85: 0, 42.62: 0, 42.7: .8}, rb={SAT: [.3, .5, .6], 40.5: [.3, .5, .6], 40.75: [.13, 1.02, .66], 40.95: [.13, 1.02, .66], 41.25: [.36, .55, .62]}, lb=[-.35, .12, .5], gaze={41.35: [0, 0], 41.5: [.7, .3], 41.85: [0, 0]}, swing={SAT: -1, SAT + .4: .4, 41: 0}))),
]

def P(t, k, g, pan=0): return [t, k, g, pan]
sounds = [P(t, 'pound', .55 * a) for t, a in KNOCK] + [P(t + .02, 'scratch', .1 * a) for t, a in KNOCK if a > .6] + [P(R2, 'latch', .3), P(U2 + .4, 'tap', .5), P(K2, 'seal', .5), P(14.75, 'plate', .12),
  P(DROP, 'burst', 1.0), P(DROP + .02, 'rush', .5), P(DROP + .68, 'crash', .35), P(DROP + 1.07, 'crash', .22), P(F1, 'crash', .75), P(F1 + .03, 'spring', .4),
  P(SLAM, 'burst', .7), P(SLAM + .3, 'latch', .5), P(PUSH, 'drag', .6), P(SAT - .3, 'crash', .4), P(SAT + .1, 'spring', .35), P(40.78, 'crunch', .7), P(41.1, 'crunch', .35)] + [P(t, 'pound', .6 * a) for t, a in AGAIN]
sounds += [P(33.2 + i / 3.4, 'step', .28, .3) for i in range(3)] + [P(IN2 + .1 + i / 11, 'step', .3) for i in range(17)] + [P(36.95 + i / 3.4, 'step', .25, -.4) for i in range(4)]
FILM = dict(name='roommates', crf=17, draft=True, song='fixation', song_from=S0, to=43.0, spoken=SPOKEN, voices=dict(red='DREW', blue='WARREN', kim='SORREL', green='CHRIS', dave='SAWYER'), song_db=-2.5, voice_db=3.5, room_gain=.5,
            cast=CAST, sets=sets, shots=shots, sounds=sounds, room=dict(rain=[U2 + .75, 11.3, .12]), open=dict(t1=3.3, html='four roommates.<br>one free room'))
FILM['from'] = 0.0
