#!/usr/bin/env python3
"""Which postcard moments a video shows (nyc.daily.aesthetic, style `postcard`). No Blender here: the nightly job
(studio/nightly.py) and the renderer (studio/postcard_render.py) both call plan() with the same seed, knobs and
history and get the same answer, so the job knows what tonight's earlier videos will show before any is rendered.

2026-12-19, Dylan: "we need to make sure the ... nyc aesthetic ... are making content that's different everyday". With
five moments and 4-5 a video every video was the same five shots. Now:
  - a video's lead (its first shot, the subject nightly.py keeps fresh: SUBJECT postcard -> lead) is never one of the
    page's recent leads when another is left;
  - the other shots are the moments shown least lately: tonight's earlier videos count most, then last night's, then
    the night before, and a moment shown lately beside a shot this video already has costs more again, so no video
    comes back as the same run of shots (where the pool allows; a small pool has to repeat);
  - two moments on the same set (the two subway cars, the two bodegas) never share a video;
  - the fireworks close a video and only when the last few did not;
  - `turn`, how many times the page has shown a moment, goes to moments.py, which walks that moment's camera and hour
    in order: a moment that does come back is not the same picture.

History: a list, oldest first, of [date, [moments of one video, lead first]] (history_of() reads it out of
recipes.json's `nightly`; tonight's videos are appended as they are planned, dated 'tonight').
"""
import random

# Moments that passed a frame check (stills looked at, two or more variants each). 2026-12-17: the first five.
# 2026-12-19: + pizza, coney, steamstack (fixed: framing, a real steam volume), halal, ferry, laundromat (new).
# Not drawn: hydrant (the spray still reads as sparks), dimsum (the cart is a grey box, faces turned away), stoop (flat
# facade, stiff poses), fitted (a 15 s episode with subtitles, not a montage shot). See docs/brain/styles.md (postcard).
READY = ['train7', 'coffee', 'busker', 'dominoes', 'rooftop', 'pizza', 'coney', 'steamstack', 'halal', 'ferry', 'laundromat']
FINALE = {'rooftop'}                              # fireworks close a video, never open it
SETS = {'train7': 'subway', 'busker': 'subway', 'coffee': 'bodega', 'bodegacat': 'bodega', 'steamstack': 'midtown', 'halal': 'midtown'}   # one of a set per video
LINES = ['how new york must feel like...', 'how nyc must feel like...', 'how new york must feel at night...',
         'how the city must feel like...', 'pov: you grew up in new york']
WEIGHTS = (4, 2, 1)                               # tonight, last night, the night before


def leads(ready=None): return [m for m in (ready or READY) if m not in FINALE]


def history_of(entries):
    """recipes.json `nightly` entries -> the history plan() takes (postcard videos only, oldest first)."""
    out = []
    for e in entries or []:
        ms = (e.get('plan') or {}).get('moments')
        if e.get('style') == 'postcard' and ms: out.append([str(e.get('date') or ''), [str(m) for m in ms]])
    return out


def _nights(history):
    """The history's videos by night, newest night first: [[moments, ...], ...]."""
    days = []
    for d, ms in history:
        if not days or days[-1][0] != d: days.append((d, []))
        days[-1][1].append(list(ms))
    return [v for _d, v in reversed(days)]


def turn_of(moment, history): return sum(1 for _d, ms in history if moment in ms)


def plan(seed, knobs=None, history=None, ready=None):
    """{'lead', 'shots': [moment, ...], 'turns': {moment: n}, 'line'} for one video."""
    knobs, history, ready = dict(knobs or {}), list(history or []), list(ready or READY)
    rng = random.Random(seed); nights = _nights(history)
    n = int(knobs.get("shots") or rng.choice([4, 4, 5]))        # 4 mostly: three videos a night out of ~a dozen moments
    stale = {}                                                       # how lately each moment was shown
    for w, vids in zip(WEIGHTS, nights):
        for ms in vids:
            for m in set(ms): stale[m] = stale.get(m, 0) + w
    pool = leads(ready); rng.shuffle(pool)
    pool.sort(key=lambda m: stale.get(m, 0))                         # stable: the shuffle decides between equals
    lead = knobs.get('lead')
    if lead not in pool:                                             # never one that led tonight, then not last night's, then...
        led = [{ms[0] for ms in vids if ms} for vids in nights[:3]] + [set()] * 3
        lead = min(pool, key=lambda m: (m in led[0], m in led[1], m in led[2]))   # min is stable: ties keep the freshest-first order
    shots, sets = [lead], {SETS.get(lead, lead)}
    fin = [m for m in ready if m in FINALE and stale.get(m, 0) < WEIGHTS[0]]      # not twice in a night
    want_fin = bool(fin) and (rng.random() < (0.7 if not any(m in FINALE for vids in nights[:1] for ms in vids for m in ms) else 0.3))
    body = n - 1 if want_fin else n
    recent = [(w, set(ms)) for w, vids in zip(WEIGHTS, nights) for ms in vids]
    def cost(m):                                                     # shown lately, and shown lately beside what this video has already
        return stale.get(m, 0) + 3 * sum(w * len(v & set(shots)) for w, v in recent if m in v)
    while len(shots) < body:
        free = [m for m in pool if m not in shots and SETS.get(m, m) not in sets]
        if not free: break
        m = min(free, key=cost)                                      # min is stable: the shuffle decides between equals
        shots.append(m); sets.add(SETS.get(m, m))
    seen = [v - FINALE for _w, v in recent]
    if len(shots) > 2 and set(shots) - FINALE in seen:                # the same run as a recent video: swap its last shot
        alt = [m for m in sorted(pool, key=cost) if m not in shots and SETS.get(m, m) not in sets - {SETS.get(shots[-1], shots[-1])}]
        for m in alt:
            if (set(shots[:-1]) | {m}) - FINALE not in seen: shots[-1] = m; break
    for m in pool:                                                   # a pool too small for the set rule: fill up anyway
        if len(shots) >= body: break
        if m not in shots: shots.append(m)
    if want_fin: shots.append(sorted(fin, key=lambda m: stale.get(m, 0))[0])
    line = knobs.get('line') if knobs.get('line') in LINES else rng.choice(LINES)
    return dict(lead=lead, shots=shots, turns={m: turn_of(m, history) for m in shots}, line=line)
