#!/usr/bin/env python3
"""Work out which ingredients of the videos people actually watch, and write that down for the nightly job.

    python studio/learn.py            # reads campaigns/*/posts.json + history.json + recipes.json

For every campaign in studio/nightly.yaml it joins each published post's numbers to the recipe of the
video it used (song, section, look, opening line, lyric style, palette, length) and to when it went out.

A post is scored on the signals Instagram says it ranks Reels by, each as its rank among the campaign's own
posts (0 = worst, 1 = best):

    watched, as a share of length   completion (over 1 = people looped it)     25%
    sends per reach                 people DMing it on: the strongest signal   25%
                                    for reaching people who don't follow you
    fans per reach                  follows the post brought, plus a fifth of  15%
                                    its profile visits: what makes listeners
    views                           how far Instagram pushed it                10%
    saves per reach                 people wanting it again                    10%
    not skipped                     1 - the share who swiped away in the first 15%
                                    3 seconds (Instagram's reels_skip_rate)

(2026-12-07, conversion: until then views were 15% and there was no fans term, so the network learned what gets watched,
not what gets followed. Instagram documents `follows` and `profile_visits` for feed posts and stories, not Reels; the
publisher asks for them per post anyway and keeps them where they come back. A post without them scores the middle on
that measure, so a campaign with none at all is ranked exactly as before, just on the other 85%.)

Ranks are used rather than raw numbers because one runaway post would otherwise drown everything else.
Only posts at least MIN_AGE_H hours old are counted, so a video posted an hour ago is not compared with
one that has had two days. An option's weight is then

    1.0   performs like everything else, or not enough posts yet to say
    2.0   consistently the best                0.5   consistently the worst

and is pulled towards 1.0 until the option has several posts behind it. Recent posts count more than old ones
(a post's say halves every HALF_LIFE days), so the weights follow Instagram as it changes.

Every knob a renderer turned (studio/knobs.py: the pattern, the palette, the window style, the place...)
is a dimension of its own, "knob:<name>", with no list to keep up to date here; so is every caption choice render records
on the post's history entry (`caption_knobs`: "knob:kw", the search keyword line A/B, src/captions.py). For each option the stats
(posts, recency-weighted posts, mean score) go to weights.json for nightly.py's Thompson sampling, and an
option is "retired" (nightly stops choosing it, though a free draw can still bring it back) either when it has had
its chances (MIN_RETIRE posts) and is still clearly below typical, or, sooner, when after MIN_RETIRE_LOW posts its
mean score, pulled a little towards typical, is still under the campaign's 25th percentile post: at 2-5 posts a
night the first rule alone never fired (0 retirements across 1,565 options, 2026-11-26). Weights go to studio/weights.json,
which nightly.py uses to make more of what works while still trying everything; the same thing in words,
with the real numbers beside it, goes to studio/LEARNED.md.

This never fails the nightly job: anything unreadable is skipped and reported.
"""
import glob, datetime, json, math, os, statistics, sys
from zoneinfo import ZoneInfo

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MIN_AGE_H = float(os.environ.get('LEARN_MIN_AGE_H', 20))   # a post younger than this has not had its day yet
PRIOR = 5.0             # posts an option needs before its weight is taken at about half strength
HALF_LIFE = 21.0        # days for a post's say in the stats to halve
MIN_RETIRE = 8          # posts an option needs before it can be retired on its spread alone
MIN_RETIRE_LOW = 4      # posts after which an option under the campaign's 25th-percentile post is retired
# Dimensions written down and shown but not learned from: nightly never chooses the hour (the publisher's slots do), so a
# weight on it would only hand a slot's effect to whatever topic the post carried. They get a table in LEARNED.md, nothing in weights.
DISPLAY_ONLY = ('hour posted',)
MIX = (('done', 0.25), ('sends', 0.25), ('fans', 0.15), ('views', 0.1), ('saved', 0.1), ('held', 0.15))
VISIT = 0.2             # a profile visit counts this much of a follow in `fans`
# A mix for campaigns that want people talking (comments per reach). Nobody uses it today: cq_band and rocket_league did
# until 2026-11-26, when the debate hook angles they were added for had been gone two days and every post carried exactly
# one comment, our own song credit, so `talk` was 1/reach and rewarded the least-reached posts. numbers() now takes that
# own comment off the count, so TALK is usable again when a campaign earns a second comment; put it back here then.
TALK = (('done', 0.25), ('sends', 0.25), ('talk', 0.15), ('views', 0.15), ('saved', 0.05), ('held', 0.15))
MIX_FOR = {}
# Pages whose token may not read insights are read through Instagram's public figures (src/publishers/instagram.py
# read_publicly): views, likes and comments, nothing on watching or sharing. Those posts are ranked on what there is.
PUBLIC_MIX = (('views', 0.8), ('liked', 0.2))
OWN_COMMENTS = 1        # comments on every post that are ours (the first comment credits the song): not people talking
NAMES = {'done': 'completion', 'sends': 'sends per reach', 'talk': 'comments per reach', 'views': 'views',
         'saved': 'saves per reach', 'held': 'not being skipped', 'fans': 'follows and profile visits per reach'}


def load(path, default):
    try:
        if not os.path.exists(path): return default
        with open(path) as fh: return json.load(fh)
    except (OSError, ValueError) as exc:
        print('::warning::could not read %s: %s' % (path, exc))
        return default


def numbers(post):
    """views, average seconds watched, shares+saves per view. None for a post with no figures at all."""
    m = {x.get('type'): x.get('value') for x in post.get('metrics') or []}
    if m.get('views') is None:
        return None
    views = float(m['views'] or 0)
    reach = max(float(m.get('reach') or 0) or views, 30.0)            # floored: 2 sends from 5 people is luck
    keep = (float(m.get('shares') or 0) + float(m.get('saves') or 0)) / max(views, 30.0)
    skip = m.get('skipRate')
    fol, vis = m.get('follows'), m.get('profileVisits')
    fans = None if fol is None and vis is None else (float(fol or 0) + VISIT * float(vis or 0)) / reach
    public = m.get('reach') is None and m.get('averageTimeWatched') is None and m.get('shares') is None
    return dict(public=public, liked=float(m.get('reactions') or 0) / max(views, 30.0), views=views, fans=fans, follows=None if fol is None else float(fol or 0), watch=m.get('averageTimeWatched'), keep=keep,
                sends=float(m.get('shares') or 0) / reach, saved=float(m.get('saves') or 0) / reach,
                talk=None if m.get('comments') is None else max(float(m['comments'] or 0) - OWN_COMMENTS, 0.0) / reach,
                held=None if skip is None else 1 - float(skip) / (100.0 if float(skip) > 1 else 1.0),
                shares=float(m.get('shares') or 0), saves=float(m.get('saves') or 0))


def recipes(rec):
    """(creative, clip name) -> what that video is made of."""
    out = {}

    def by_hand(creative, clip, r):
        w = r.get('window') or [0, 0]
        out[(creative, clip)] = dict(section=r.get('section'), look=r.get('background') or r.get('theme'), hook='',
                                     lyrics=None, palette=r.get('palette'), seconds=w[1] - w[0])

    for key, val in (rec.get('clips') or {}).items():
        if not isinstance(val, dict):
            continue
        if 'seed' in val or 'source' in val:                 # the first song was filed without a creative
            by_hand('notta_problem', key, val)
        else:
            for clip, r in val.items():
                if isinstance(r, dict):
                    by_hand(key, clip, r)
    for e in rec.get('nightly') or []:
        if not e.get('clip'):
            continue                                         # made before clip names were recorded
        p = e.get('plan') or {}
        w = e.get('window') or [0, 0]
        out[(e['creative'], e['clip'])] = dict(section=e.get('section'), look=p.get('field') or p.get('wall') or p.get('theme'),
                                               hook=p.get('hook') or '', lyrics=p.get('lyrics'), palette=p.get('pal'),
                                               angle=p.get('hook_angle'), shown=p.get('hook_mode') if p.get('hook') else None,
                                               faces=None if 'faces' not in p else ('with' if p['faces'] else 'without'),
                                               knobs=e.get('knobs') or {}, style=e.get('style'), seconds=w[1] - w[0])
    return out


def ranks(values):
    """Each value's rank among the others, 0..1, ties sharing the middle of their run."""
    order = sorted(values)
    n = len(order)
    if n < 2:
        return [0.5] * n
    return [(order.index(v) + (order.count(v) - 1) / 2) / (n - 1) for v in values]


def trial_ids():
    """The posts that went out as trial reels (outbox/igo-*.json `trial`), by outbox id (what history.json and posts.json file
    a post under) and by Instagram media id. A trial is shown only to people who do not follow the page, so it nearly always
    reaches fewer: it is ranked against other trials, never against the page's normal reels (2026-12-16: trial options were
    being scored as losers and retired). Until 2026-12-21 this returned media ids alone, which no post is filed under, so
    not one trial was ever recognised."""
    out = set()
    for f in glob.glob(os.path.join(REPO, 'outbox', 'igo-*.json')):
        d = load(f, {})
        if d.get('trial') in (True, 'True', 'true'): out |= {str(d[k]) for k in ('id', 'media_id') if d.get(k)}
    for f in glob.glob(os.path.join(REPO, 'campaigns', '*', 'history.json')):    # trials sent through Buffer (the.loose.change) have no outbox file
        for h in load(f, {}).get('entries') or []: out |= {str(p) for p in h.get('trial_post_ids') or ()}
    return out


def scores(ns, mix):
    """One score per post (0 worst, 1 best): its rank on each measure of `mix` among the posts it can be compared with.
    Trials are ranked among trials and normal reels among normal reels; a post known only by its public figures (`public`:
    the account's token may not read insights) among the others like it, on PUBLIC_MIX. A post with no figure for a measure
    scores the middle on it. (2026-12-16 to 12-21 the middle was added to every normal reel on top of its rank, so means sat
    near 0.9 instead of 0.5: nightly's dice took any option with posts over one without, and 4 posts were enough to retire
    an ordinary one.)"""
    out = [0.5] * len(ns)
    lanes = {}
    for i, n in enumerate(ns): lanes.setdefault((bool(n.get('trial')), bool(n.get('public'))), []).append(i)
    for (_, public), members in lanes.items():
        total = {i: 0.0 for i in members}
        for key, share in (PUBLIC_MIX if public else mix):
            have = [i for i in members if ns[i].get(key) is not None]
            rk = dict(zip(have, ranks([ns[i][key] for i in have])))
            for i in members: total[i] += share * rk.get(i, 0.5)
        for i, v in total.items(): out[i] = v
    return out


def learn(camp, zone, now, trials=None):
    cdir = os.path.join(REPO, 'campaigns', camp)
    posts = load(os.path.join(cdir, 'posts.json'), {}).get('posts') or {}
    if isinstance(posts, list):                              # older caches were a list
        posts = {p.get('post_id'): p for p in posts if isinstance(p, dict)}
    rec = load(os.path.join(cdir, 'recipes.json'), {})
    made = recipes(rec)
    # When a campaign's libraries are started afresh the clip names start again too, so a post is read against
    # the videos its own library held: the archive before `since`, the current ones after.
    before = recipes(rec.get('archive') or {})
    since = rec.get('since') if rec.get('archive') else None
    since = datetime.datetime.fromisoformat(str(since).replace('Z', '+00:00')) if since else None
    rows, young = [], 0
    trials = trial_ids() if trials is None else trials
    for h in load(os.path.join(cdir, 'history.json'), {}).get('entries') or []:
        ids = set((h.get('post_ids') or {}).values()) | {h.get('buffer_post_id')}
        for pid in sorted(i for i in ids if i and i in posts):
            n = numbers(posts[pid])
            sent = posts[pid].get('sent_at')
            if n is None or not sent:
                continue
            when = datetime.datetime.fromisoformat(str(sent).replace('Z', '+00:00'))
            if (now - when).total_seconds() < MIN_AGE_H * 3600:
                young += 1
                continue
            queued = h.get('timestamp')
            queued = datetime.datetime.fromisoformat(str(queued).replace('Z', '+00:00')) if queued else when
            book = made if not rec.get('archive') or (since is not None and queued >= since) else before
            a = book.get((h.get('creative'), h.get('hook'))) or {}
            secs = a.get('seconds') or 0
            n['done'] = n['watch'] / secs if secs and n.get('watch') is not None else None   # a 7s loop watched 6s beats a 20s clip watched 8s
            opts = {
                'song': h.get('creative'),
                'section': '%s/%s' % (h.get('creative'), a['section']) if a.get('section') else None,
                'look': a.get('look'),
                'style': a.get('style'),
                'opening line': ('with' if a.get('hook') else 'without') if a else None,
                'hook': a.get('hook') or None,
                'hook angle': a.get('angle'),
                'hook style': a.get('shown'),
                'faces': a.get('faces'),
                'lyrics': a.get('lyrics'),
                'palette': a.get('palette'),
                'length': None if not secs else 'under 10s' if secs < 10 else 'under 20s' if secs < 20 else '20-35s' if secs < 35 else 'over 35s',
                'hour posted': '%02d:00' % when.astimezone(zone).hour,
                'caption': (h.get('caption') or '').split('\n')[0] or None,
            }
            if isinstance(opts['palette'], (list, tuple)):       # a list of colours: name it by its first one
                first = opts['palette'][0] if opts['palette'] else None
                opts['palette'] = '#%02x%02x%02x' % tuple(first[:3]) if isinstance(first, (list, tuple)) and len(first) >= 3 else None
            for name, val in (a.get('knobs') or {}).items():
                if val in (None, ''): continue                   # a knob the renderer dropped or never set says nothing
                opts['knob:' + name] = val
            # Caption choices made at booking, not by the renderer (src/captions.py: kw, the search keyword line) live on
            # the post's history entry: one clip can go out twice with different captions.
            for name, val in (h.get('caption_knobs') or {}).items():
                if val not in (None, ''):
                    opts['knob:' + name] = val
            n['age'] = (now - when).total_seconds() / 86400
            n['trial'] = str(pid) in trials
            rows.append((n, {k: str(v) for k, v in opts.items() if v not in (None, '')}))
    if not rows:
        return dict(posts=0, waiting=young, weights={}), ['%d posts are too new to count yet.' % young if young else 'No posts with numbers yet.', '']

    # one score per post: its rank on each measure, mixed
    score = scores([r[0] for r in rows], MIX_FOR.get(camp, MIX))
    med = lambda xs: statistics.median(xs) if xs else 0
    text = ['%d posts counted%s. Typical post: %d views, %.1f seconds watched.' % (
        len(rows), ' (%d more are too new)' % young if young else '',
        med([r[0]['views'] for r in rows]), med([r[0]['watch'] for r in rows if r[0].get('watch') is not None])), '']
    weights, stats, retired = {}, {}, {}
    q25 = statistics.quantiles(score, n=4)[0] if len(score) > 1 else 0.0   # a campaign's own bar for "clearly below typical"
    named = ('style', 'opening line', 'hook', 'hook angle', 'hook style', 'faces', 'song', 'section', 'look', 'lyrics', 'palette', 'length', 'hour posted', 'caption')
    for dim in named + tuple(sorted({d for _, o in rows for d in o if d.startswith('knob:')})):
        groups = {}
        for (n, opts), s in zip(rows, score):
            if dim in opts:
                groups.setdefault(opts[dim], []).append((s, n))
        if not groups:
            continue
        shown = dim in DISPLAY_ONLY
        if not shown: weights[dim] = {}; stats[dim] = {}
        table = []
        for opt, items in groups.items():
            k = len(items)
            wt = [0.5 ** (n['age'] / HALF_LIFE) for _, n in items]; keff = sum(wt)
            mean = sum(w_ * s for w_, (s, _) in zip(wt, items)) / keff
            lean = (mean - 0.5) * 2 * keff / (keff + PRIOR)     # -1..1, shrunk while there are few (recent) posts
            w = round(2 ** lean, 2)
            if not shown:
                stats[dim][opt] = [k, round(keff, 2), round(mean, 3)]; weights[dim][opt] = w
                sd = (max(mean * (1 - mean), 0.02) / (keff + 2)) ** 0.5
                post = (mean * keff + 0.5) / (keff + 1)          # the mean with one typical post's worth of doubt in it
                if len(groups) > 1 and ((k >= MIN_RETIRE and mean + 2 * sd < 0.45) or (k >= MIN_RETIRE_LOW and post < q25)):
                    retired.setdefault(dim, []).append(opt)
            views = med([n['views'] for _, n in items])
            watch = med([n['watch'] for _, n in items if n.get('watch') is not None])
            kept = 1000 * sum(n['shares'] + n['saves'] for _, n in items) / max(1.0, sum(n['views'] for _, n in items))
            table.append((w, opt, k, views, watch, kept))
        if len(table) > 1:
            text.append('**%s**%s' % (dim, ' (shown, not learned: the publisher sets this)' if shown else ''))
            for w, opt, k, views, watch, kept in sorted(table, reverse=True)[:10]:
                text.append('- %s: weight %.2f — %d post%s, %d views, %.1fs watched, %.0f shares+saves per 1,000 views' % (
                    opt[:70], w, k, '' if k == 1 else 's', views, watch, kept))
            text.append('')
    if retired:
        text.append('**retired** (no longer chosen: %d posts clearly below typical, or %d posts under the campaign\'s 25th percentile, %.2f)' % (MIN_RETIRE, MIN_RETIRE_LOW, q25))
        text += ['- %s: %s' % (d, ', '.join(o)) for d, o in sorted(retired.items())] + ['']
    return dict(posts=len(rows), waiting=young, typical_views=med([r[0]['views'] for r in rows]), weights=weights, stats=stats, retired=retired,
                styles=style_table(rows, score, born(rec, now)), knobs=knob_table(rows, retired)), text


def born(rec, now):
    """style -> days since the page first made it (recipes.json), the age an experiment is judged by."""
    out = {}
    for e in (rec.get('nightly') or []):
        try: d = datetime.date.fromisoformat(str(e.get('date'))[:10])
        except ValueError: continue
        st = e.get('style')
        if st: out[st] = min(out.get(st, d), d)
    return {st: (now.date() - d).days for st, d in out.items()}


def style_table(rows, score, age_of=None):
    """style -> {'trial'|'normal': {n, views (median), sends (per 1,000 reached, mean), done (median completion), score
    (mean), first (age in days of its oldest post)}}: what the experiment board compares (EXPERIMENTS.md)."""
    med = lambda xs: statistics.median(xs) if xs else None
    out = {}
    for (n, opts), sc in zip(rows, score):
        st = opts.get('style')
        if not st: continue
        g = out.setdefault(st, {}).setdefault('trial' if n.get('trial') else 'normal', dict(v=[], s=[], d=[], sc=[], age=[]))
        g['v'].append(n['views']); g['s'].append(1000 * (n.get('sends') or 0.0)); g['sc'].append(sc); g['age'].append(n.get('age', 0))
        if n.get('done') is not None: g['d'].append(n['done'])
    age_of = age_of or {}
    def peers(st, lane, ages):
        """[how many passed, how many] of the page's other styles' posts in this lane, sent while this style was running."""
        lo, hi = min(ages) - SAME_DAYS, max(ages) + SAME_DAYS
        v = [n['views'] for n, o in rows if o.get('style') not in (None, st) and ('trial' if n.get('trial') else 'normal') == lane and lo <= n.get('age', 0) <= hi]
        return [sum(x >= PASS for x in v), len(v)]
    return {st: {lane: dict(peers=peers(st, lane, g['age']), n=len(g['v']), views=med(g['v']), over=sum(v >= PASS for v in g['v']), sends=round(sum(g['s']) / len(g['s']), 2), done=med(g['d']), score=round(sum(g['sc']) / len(g['sc']), 3),
                            first=age_of.get(st, round(max(g['age']), 1)))
                 for lane, g in lanes.items()} for st, lanes in out.items()}


def knob_table(rows, retired=None):
    """style -> knob -> option -> lane -> {n, views (median), base (the style's median in that lane), ratio}: how each
    value of each knob a style draws does against the style as a whole (2026-12-16, Dylan: "all of these Mackey styled
    posts need to be varying and experiment as well": the breakdown's `mode` and `look` are judged here, value by value).
    `retired` marks the options learn() has retired on the page."""
    med = lambda xs: statistics.median(xs) if xs else None
    by = {}
    for n, opts in rows:
        st = opts.get('style')
        if not st: continue
        lane = 'trial' if n.get('trial') else 'normal'
        by.setdefault(st, {}).setdefault(lane, []).append((n, opts))
    out = {}
    for st, lanes in by.items():
        for lane, items in lanes.items():
            base = med([n['views'] for n, _ in items])
            groups = {}
            for n, opts in items:
                for dim, v in opts.items():
                    if dim.startswith('knob:'): groups.setdefault(dim[5:], {}).setdefault(v, []).append(n['views'])
            for knob, vals in groups.items():
                if len(vals) < 2: continue                        # a knob with one value says nothing about its values
                for v, views in vals.items():
                    m = med(views)
                    out.setdefault(st, {}).setdefault(knob, {}).setdefault(v, {})[lane] = dict(
                        n=len(views), views=m, base=base, ratio=round(m / base, 2) if base else None,
                        retired=v in ((retired or {}).get('knob:' + knob) or ()))
    return out


# Instagram shows a new Reel to ~100-200 people and sends about one in four of ours on to 1,000-3,000 (2026-12-21, 1,456 posts:
# hardly any land in between; 2,158 posts with the blind pages read the same). So a style's median is a coin that lands on 150 or 1,600, and five posts of the same style can
# read as a winner or a loser. PASS is the line between the two groups; a verdict also needs the share of posts over it to
# differ by more than luck (`luck`), and is `level` until it does.
# Whole pages also have good and bad days (nine two-size pages, 924 posts: the day explains more than chance even inside one
# style, p=0.002), so a style that ran only in a good week looks like a winner. A verdict is checked against the page's other
# posts from the same days too (`peers`, SAME_DAYS either side) once there are EXP_MIN of them. The weights are not corrected
# for the day: tried on the same posts, it did not predict the next six days better (correlation 0.49 against 0.53).
PASS, LUCK, SAME_DAYS = 800, 0.1, 1.0


def luck(a, n, b, m):
    """How likely a gap this wide between a of n and b of m posts over PASS is when both have the same chance (one-sided,
    Fisher's exact test). 1.0 when either side has no posts."""
    if not n or not m: return 1.0
    if a * m < b * n: a, n, b, m = b, m, a, n
    hits, total = a + b, n + m
    return sum(math.comb(hits, k) * math.comb(total - hits, n - k) for k in range(a, min(n, hits) + 1) if n - k <= total - hits) / math.comb(total, n)


EXP_MIN, EXP_WIN, EXP_LOSE = 5, 1.3, 0.6      # posts before a verdict; median views against the page's established styles, same lane


def experiments(cfg, campaigns):
    """The experiment board (2026-12-16, Dylan: "make the experimenting with formats very smart and test well"). Every
    style on a page against the page's other styles in the same lane (trials against trials: a trial reaches only
    non-followers), median views. After EXP_MIN posts a style is `winning` at EXP_WIN x the others' median or better,
    `losing` at EXP_LOSE x or worse, else `level`; under EXP_MIN it is `running`. Styles the page started within 21 days
    (or a target marked `experiment: true`) are flagged `new`. Sends per 1,000 are shown but too sparse to decide on.
    Nothing is changed by this: the verdicts are for the operator and the daily review."""
    marked = {(t['campaign'], t['style']) for t in cfg['targets'] if t.get('experiment')}
    rows, board = [], {}
    for camp, res in sorted(campaigns.items()):
        styles = res.get('styles') or {}
        for st, lanes in sorted(styles.items()):
            for lane, a in sorted(lanes.items()):
                others = [l2[lane] for s2, l2 in styles.items() if s2 != st and l2.get(lane) and l2[lane]['n'] >= 2]
                bv = statistics.median([b['views'] for b in others]) if others else None
                ratio = (a['views'] / bv) if (bv and a['views'] is not None) else None
                if a['n'] < EXP_MIN or ratio is None: verdict = 'running'
                elif ratio >= EXP_WIN: verdict = 'winning'
                elif ratio <= EXP_LOSE: verdict = 'losing'
                else: verdict = 'level'
                # split pages only: where nothing on the page is ever sent on, the medians are all there is
                hits, rest, m = a.get('over') or 0, sum(b.get('over') or 0 for b in others), sum(b['n'] for b in others)
                if verdict in ('winning', 'losing') and 0 < hits + rest < a['n'] + m and luck(hits, a['n'], rest, m) > LUCK: verdict = 'level'
                ph, pn = a.get('peers') or (0, 0)
                if verdict in ('winning', 'losing') and pn >= EXP_MIN and ph + hits > 0:
                    better = hits * pn > ph * a['n']
                    if better != (verdict == 'winning') or luck(hits, a['n'], ph, pn) > LUCK: verdict = 'level'
                new = (camp, st) in marked or (a.get('first') is not None and a['first'] <= 21)
                board.setdefault(camp, {})['%s/%s' % (st, lane)] = dict(a, base_views=bv, ratio=None if ratio is None else round(ratio, 2), verdict=verdict, new=new)
                rows.append('| %s | %s%s | %s | %d | %s | %d of %d | %s | %s | %s | **%s** |' % (camp, st, ' (new)' if new else '', lane, a['n'], a['views'], hits, a['n'], bv, '-' if ratio is None else '%.2fx' % ratio, a['sends'], verdict))
    text = ['# Experiments', '', 'Updated by studio/learn.py. Each style against the page\'s other styles in the same lane (median views; trials',
            'against trials). A verdict needs %d posts: winning is %.1fx the others or better, losing %.1fx or worse. (new) = started within' % (EXP_MIN, EXP_WIN, EXP_LOSE),
            '21 days or marked `experiment: true` in nightly.yaml.', '',
            '"Sent on" is how many of its posts passed %d views, the line between Instagram\'s first small audience and the next; a winner or loser' % PASS,
            'has to differ there by more than luck too, also against the page\'s other posts of the same days (pages have good and bad days).', '',
            '| page | style | lane | posts | median views | sent on | others | ratio | sends/1k | verdict |', '|---|---|---|---|---|---|---|---|---|---|'] + (rows or ['| none yet | | | | | | | | | |'])
    # Inside an experiment: every value of every knob against the style's own median, same lane (the breakdown's `mode`,
    # `look`, `accent`...). Same thresholds; a value the learner has retired says so. The daily review retires losers by
    # hand (nightly.yaml `retire:`) or lets learn.py's own rule do it.
    krows = []
    for camp, res in sorted(campaigns.items()):
        for st, knobs in sorted((res.get('knobs') or {}).items()):
            if (camp, st) not in marked: continue
            for knob, vals in sorted(knobs.items()):
                for v, lanes in sorted(vals.items()):
                    for lane, a in sorted(lanes.items()):
                        r = a.get('ratio')
                        verdict = 'retired' if a.get('retired') else 'running' if a['n'] < EXP_MIN or r is None else 'winning' if r >= EXP_WIN else 'losing' if r <= EXP_LOSE else 'level'
                        board.setdefault(camp, {})['%s/%s=%s/%s' % (st, knob, v, lane)] = dict(a, verdict=verdict)
                        krows.append('| %s | %s | %s | %s | %s | %d | %s | %s | %s | **%s** |' % (camp, st, knob, v, lane, a['n'], a['views'], a['base'], '-' if r is None else '%.2fx' % r, verdict))
    text += ['', '## Knobs inside the experiments', '',
             'Each value of each knob of a style marked `experiment: true`, against that style\'s median views in the same lane. Same',
             'thresholds as above; `retired` = learn.py stopped choosing it.', '',
             '| page | style | knob | value | lane | posts | median views | style | ratio | verdict |', '|---|---|---|---|---|---|---|---|---|---|'] + (krows or ['| none yet | | | | | | | | | |'])
    return board, text


LINK_NAMES = {'cq': 'close__quarters', 'dc': 'dylancantor23', 'psy': 'psychedelic.station', 'nostalgia': 'nostalgia.hub.vhs',
              'math': 'math.explainers', 'glitch': 'glitch.archive.exe', 'ascii': 'ascii.terminal.dreams', 'physics': 'physics.bounce.lab',
              'earth': 'earth.data.live', 'retro': 'retro.vibes.arcade', 'rocket': 'rocket.league.lit', 'loose': 'the.loose.change',
              'vintage': 'vintage.media.archive', 'nyc': 'nyc.daily.aesthetic', 'tinycode': 'tiny.code.loops', 'cinema': 'ascii.cinema.tty',
              'petri': 'digital.petri.dish', 'illusions': 'rotation.illusions', 'races': 'algorithm.races', '8bit': '8bit.tests',
              'notes': 'moth.ate.my.notes', 'toon': 'rubberhose.radio', 'zoom': 'zoom.into.art', 'date': 'situationship.notes',
              'lowpoly': 'what.if.town', 'college': 'dining.hall.philosopher', 'eyetrick': 'eye.trick.lab', 'fourier': 'fourier.reveal',
              'her': 'crying.in.trader.joes', 'him': 'grip.tape.thoughts'}   # one tracked bio-link path per account (link/README.md)

def clicks(now):
    """Taps on each account's bio link (link/worker.js), last 7 days, kept in studio/clicks.json. This is the
    one number that says whether the videos send people to the music."""
    base = (yaml.safe_load(open(os.path.join(REPO, 'site.yaml'))) or {}).get('link_base') or ''
    path = os.path.join(HERE, 'clicks.json')
    if base:
        try:
            import urllib.request
            req = urllib.request.Request(base.rstrip('/') + '/stats', headers={'User-Agent': 'Mozilla/5.0 (ugc-factory stats)'})
            json.dump(json.loads(urllib.request.urlopen(req, timeout=20).read()), open(path, 'w'), indent=1, sort_keys=True)
        except Exception as exc:
            print('::warning::could not read bio link clicks: %r' % exc)
    data = load(path, {})
    if not data: return []
    days = [(now - datetime.timedelta(days=k)).date().isoformat() for k in range(6, -1, -1)]
    srcs = sorted({s for d in data.values() for s in d})
    out = ['## Bio link taps, last 7 days', '', '| account | ' + ' | '.join(d[5:] for d in days) + ' | total |', '|---|' + '---|' * (len(days) + 1)]
    for s in srcs:
        row = [int((data.get(d) or {}).get(s, 0)) for d in days]
        out.append('| %s | %s | %d |' % (LINK_NAMES.get(s, s), ' | '.join(str(x) for x in row), sum(row)))
    return out + ['']

def main():
    cfg = yaml.safe_load(open(os.path.join(HERE, 'nightly.yaml')))
    now = datetime.datetime.now(datetime.timezone.utc)
    out = {'updated': now.date().isoformat(), 'campaigns': {}}
    lines = ['# What the numbers say', '',
             'Updated %s by studio/learn.py. A weight of 1.0 is typical, 2.0 is consistently the best, 0.5 the worst.' % out['updated'],
             'Each post is ranked on %s.' % ', '.join('%s (%d%%)' % (NAMES[k], round(v * 100)) for k, v in MIX), '']
    for t in cfg['targets']:
        camp = t['campaign']
        try:
            zone = ZoneInfo((yaml.safe_load(open(os.path.join(REPO, 'campaigns', camp, 'config.yaml'))) or {}).get('timezone') or 'UTC')
            result, text = learn(camp, zone, now)
        except Exception as exc:                             # never let a surprise here stop the videos being made
            print('::warning::learning skipped for %s: %r' % (camp, exc))
            result, text = dict(posts=0, weights={}), ['Skipped: %r' % exc, '']
        out['campaigns'][camp] = result
        mix = MIX_FOR.get(camp)
        note = ['Ranked on %s.' % ', '.join('%s (%d%%)' % (NAMES[k], round(v * 100)) for k, v in mix), ''] if mix else []
        lines += ['## %s' % camp, ''] + note + text
    lines += clicks(now)
    board, etext = experiments(cfg, out['campaigns'])
    json.dump(dict(updated=out['updated'], board=board), open(os.path.join(HERE, 'experiments.json'), 'w'), indent=1)
    try:                                                      # nyc.daily.aesthetic: which formats and neighbourhoods have been made
        import nycfeel_places
        etext += [''] + nycfeel_places.coverage_md(json.load(open(os.path.join(REPO, 'campaigns', 'nyc_daily', 'recipes.json'))))
    except Exception as exc:
        print('::warning::nycfeel coverage skipped: %r' % exc)
    open(os.path.join(HERE, 'EXPERIMENTS.md'), 'w').write('\n'.join(etext) + '\n')
    json.dump(out, open(os.path.join(HERE, 'weights.json'), 'w'), indent=1)
    open(os.path.join(HERE, 'LEARNED.md'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('::warning::learn.py failed and was skipped: %r' % exc)
    sys.exit(0)
