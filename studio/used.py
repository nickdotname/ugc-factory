"""What footage an account has already shown, so no two of its videos show the same seconds of the same clip.

Instagram's 2026 originality rule recommends only the first of two near-identical videos. rocket.league.lit showed it
plainly (2026-11-28): every post whose footage an earlier post had already shown (94-100% of its frames) got 7-17 views,
every post of unseen footage 136-381. A renderer that cuts from a footage library records what it used in the json
beside its video (`footage`: keys, or `segments`: [key, t0, t1]); nightly keeps that in the campaign's recipes.json and
hands each renderer the account's record through CQ_USED (a json file), and the renderer skips what is in it.

    import used
    U = used.load()                        # {} when nightly did not pass one (a contact sheet by hand)
    used.seen(U, key)                      # this clip (any part of it) is in an earlier video
    used.overlap(U, key, t0, t1)           # seconds of [t0, t1] already shown from this clip
    used.free(U, key, t0, t1, need)        # the first stretch of `need` seconds inside [t0, t1] nobody has seen, or None
"""
import json, os


def of_recipe(r):
    """The footage record a renderer's json carries, in one shape: {'footage': [keys], 'segments': [[key, t0, t1], ...]}."""
    keys = list(r.get('footage') or r.get('clips') or [])
    segs = [[str(s[0]), float(s[1]), float(s[2])] for s in (r.get('segments') or []) if len(s) >= 3]
    keys += [s[0] for s in segs if s[0] not in keys]
    out = {}
    if keys: out['footage'] = [str(k) for k in keys]
    if segs: out['segments'] = segs
    return out


def gather(entries):
    """An account's record from its recipes.json `nightly` entries: every key, and every shown stretch per key. A key
    whose stretches were never recorded counts as wholly shown."""
    keys, segs = {}, {}
    for e in entries:
        for k in e.get('footage') or []: keys[k] = keys.get(k, 0) + 1
        for k, a, b in e.get('segments') or []: segs.setdefault(k, []).append([a, b])
    return {'keys': keys, 'segments': segs}


def write(entries, path):
    with open(path, 'w') as fh: json.dump(gather(entries), fh)
    return path


def load():
    p = os.environ.get('CQ_USED')
    if not p or not os.path.exists(p): return {}
    try:
        with open(p) as fh: return json.load(fh)
    except ValueError: return {}


def seen(U, key):
    return key in (U.get('keys') or {})


def overlap(U, key, t0, t1):
    """Seconds of [t0, t1] of this clip an earlier video showed. Wholly shown (no stretches recorded) counts as all of it."""
    if not seen(U, key): return 0.0
    segs = (U.get('segments') or {}).get(key)
    if not segs: return float(t1 - t0)
    return sum(max(0.0, min(t1, b) - max(t0, a)) for a, b in segs)


def free(U, key, t0, t1, need, step=0.25):
    """The first stretch of `need` seconds inside [t0, t1] that no earlier video showed, as (a, b), or None."""
    if not seen(U, key): return (t0, t0 + need) if t1 - t0 >= need else None
    segs = (U.get('segments') or {}).get(key)
    if not segs: return None
    a = t0
    while a + need <= t1 + 1e-6:
        if all(b <= a or s >= a + need for s, b in segs): return (a, a + need)
        a += step
    return None
