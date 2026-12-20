"""Every choice a video makes that the learner can steer, in one place.

A renderer asks for each choice through this module instead of rolling its own dice:

    field = knobs.pick('field', ['kaleido', 'tunnel', 'bryce', 'bryce'], rng)     # repeats = the default odds
    grain = knobs.flag('grain', 0.5, rng)

and gets the renderer's own random pick, unless the nightly job chose that knob for this video
(CQ_KNOBS='{"field": "tunnel", "grain": "true"}'), in which case it gets that. The dice are rolled either
way, so forcing one knob never changes what the others come out as.

Every knob asked for is recorded with its whole menu: the renderer writes knobs.record() into the
video's .json, nightly.py keeps it in recipes.json, learn.py scores every knob's options from the posts'
numbers, and nightly.py chooses the next videos' knobs from those scores (Thompson sampling: options that
have done well are chosen more, options with few posts still get tried, consistent losers are retired).
A new knob, or a new option on an old one, needs no other change: it shows up on the menu the first
time it is rendered and is tried from then on.

A pick is recorded the moment it is made, so a knob a renderer asks for and then does not use (illusion_video
picks a `shape` for every kind, but only some kinds draw one; tests8 picked `flashes`/`read` tests it never
showed) would be scored against posts it had no part in. When a renderer finds a pick it will not use, it
says so and the knob is left out of the record:

    shape = knobs.pick('shape', SHAPES, r)
    if kind not in ('cloud', 'wheel'): knobs.drop('shape')        # this video has no shape to learn from

A knob whose value is None or '' is also ignored by learn.py.
"""
import json, os

try:
    FORCED = {str(k): str(v) for k, v in json.loads(os.environ.get('CQ_KNOBS') or '{}').items()}
except ValueError:
    FORCED = {}
# Options a renderer must not draw for this video (nightly.yaml `cap:`, e.g. no band piece when the page's last three
# videos had one): CQ_EXCLUDE='{"scene": ["dance", "education"]}'. The whole menu is still recorded.
try:
    EXCLUDE = {str(k): {str(o) for o in v} for k, v in json.loads(os.environ.get('CQ_EXCLUDE') or '{}').items()}
except ValueError:
    EXCLUDE = {}
# A knob's share set by hand in nightly.yaml (`dice:` on a target, e.g. mind's kind {mind: 3, drug: 1}): these odds replace the
# renderer's own for that knob, an option at 0 is never drawn, and a forced option at 0 is not taken (CQ_DICE).
try:
    DICE = {str(k): {str(o): float(w) for o, w in v.items()} for k, v in json.loads(os.environ.get('CQ_DICE') or '{}').items()}
except (ValueError, AttributeError):
    DICE = {}
MENU, CHOSEN, WEIGHTS = {}, {}, {}      # WEIGHTS: the renderer's own odds for a knob, which nightly starts its learning from


def name_of(v):
    """How an option is written down: True -> 'true', None -> 'none', 0.5 -> '0.5'."""
    if v is None: return 'none'
    if isinstance(v, bool): return 'true' if v else 'false'
    return str(v)


def pick(name, options, rng, weights=None):
    """One of options: the forced one if nightly chose it, else a random draw (weights, or repeats, set the odds)."""
    opts = list(options)
    if name in DICE:
        dw = [DICE[name].get(name_of(o), 0.0) for o in opts]
        if sum(dw) > 0: weights = dw
    v = rng.choices(opts, weights=weights)[0] if weights else rng.choice(opts)
    if name in EXCLUDE and name_of(v) in EXCLUDE[name]:        # a capped option: draw again from the rest (same dice)
        keep = [k for k, o in enumerate(opts) if name_of(o) not in EXCLUDE[name]]
        if keep:
            ws = [weights[k] for k in keep] if weights else None
            v = opts[rng.choices(keep, weights=ws)[0] if ws and sum(ws) > 0 else rng.choice(keep)]
    want = FORCED.get(name)
    if want is not None:
        on = next((o for o in opts if name_of(o) == want), None)
        if on is None:          # nightly asked for an option this renderer no longer has: say so (nightly.py drew_other)
            import sys
            print('knobs: %s=%s is not on the menu %s; drew %s' % (name, want, [name_of(o) for o in opts], name_of(v)), file=sys.stderr)
        elif name in DICE and DICE[name].get(name_of(on), 0.0) <= 0:
            import sys
            print('knobs: %s=%s has no share tonight (CQ_DICE); drew %s' % (name, want, name_of(v)), file=sys.stderr)
        elif name in EXCLUDE and name_of(on) in EXCLUDE[name]:
            import sys
            print('knobs: %s=%s is capped tonight (CQ_EXCLUDE); drew %s' % (name, want, name_of(v)), file=sys.stderr)
        else: v = on
    MENU[name] = list(dict.fromkeys(name_of(o) for o in opts))
    CHOSEN[name] = name_of(v)
    if weights: WEIGHTS[name] = {name_of(o): float(w) for o, w in zip(opts, weights)}
    return v


def flag(name, p, rng):
    """True with probability p, unless nightly chose."""
    return pick(name, [True, False], rng, weights=[p, 1 - p])


def drop(name):
    """Forget a pick the renderer did not use, so it is not written into the video's record and never scored."""
    MENU.pop(name, None); CHOSEN.pop(name, None); WEIGHTS.pop(name, None)


def record():
    """What goes in the video's .json: the knobs chosen and every knob's menu."""
    return dict(knobs=dict(CHOSEN), menu={k: list(v) for k, v in MENU.items()}, weights={k: dict(v) for k, v in WEIGHTS.items()})
