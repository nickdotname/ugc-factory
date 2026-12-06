#!/usr/bin/env python3
"""Make one fact reel and hand it to the publisher.

    python studio/post_factreel.py [--spec <carousel slug>] [--account NAME] [--no-post]

A fact reel is a carousel told in at most 12 seconds (MAX_S): the headline and one or two of its slides as text
cards over the visuals, with a stretch of a Close Quarters song under it, ending on the last fact. A pointer to the
carousel ("the rest is in the carousel on our page") is added, card and caption line, only when that carousel is
really up on the account (posted.json and its outbox item published) and the card still fits in 12 s. Reels under
10 s completed at 0.41-0.50, 20 s ones at 0.16 (docs/brain/reviews/2026-11-26). For every account in ACCOUNTS, it takes the next spec in queue(): the oldest carousel already posted that has no reel
yet, then the account's specs that never became carousels (the carousel job is off), part 1s before part 2s; specs
about drugs (DRUGS) are skipped. Recorded in
studio/carousels/reeled.json.
"""
import argparse, datetime, glob, json, os, random, re, subprocess, sys, tempfile, uuid
import yaml

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); CDIR = os.path.join(HERE, 'carousels')
ap = argparse.ArgumentParser(); ap.add_argument('--spec', default=''); ap.add_argument('--account', default=''); ap.add_argument('--no-post', action='store_true'); a = ap.parse_args()
def _json(path):
    with open(path) as fh: return json.load(fh)


def _yaml(path):
    with open(path) as fh: return yaml.safe_load(fh)


posted = _json(os.path.join(CDIR, 'posted.json')) if os.path.exists(os.path.join(CDIR, 'posted.json')) else []
RP = os.path.join(CDIR, 'reeled.json'); reeled = _json(RP) if os.path.exists(RP) else []
specs = {_json(f)['slug']: f for f in glob.glob(os.path.join(CDIR, '**', '*.json'), recursive=True) if os.path.basename(f) not in ('posted.json', 'reeled.json') and _json(f).get('theme') != 'band'}
ACCTS = {x['name']: x for x in _yaml(os.path.join(REPO, 'accounts.yaml'))['accounts']}
# Per look: the renderer that draws the visuals and the tags the caption ends on.
LOOKS = {'retro': ('liminal_video.py', '#nostalgia #2000s #90skids #liminalspaces #y2k'),
         '':      ('psy_video.py',     '#psychedelic #declassified #rabbithole #conspiracy #history')}
OPEN_S, END_S, MAX_S = 2.2, 1.8, 12.0        # headline (at least; 3.4 s for a long one), pointer card, the whole reel (2.8 / 2.4 / ~18-22 s until 2026-11-27)
SLIDES = 2                                    # at most this many slides a reel; a second one only if it fits in MAX_S
ACCOUNTS = ('nostalgia_ig', 'psychedelic_station_ig')     # the only accounts fact reels go to (2026-11-26)
# Fact reels a day per account (the job runs twice a day). psychedelic.station is cut to one (2026-12-06 review: median
# 76 views; its visualiser plus one fact reel is two posts a day); any other account in ACCOUNTS gets both runs.
PER_DAY = {'psychedelic_station_ig': 1}
# psychedelic.station's fact reels were all LSD / psilocybin stories, and Instagram's Recommendation Guidelines keep
# posts about regulated substances out of non-followers' feeds: the account's test batches fell to 0 of 8
# (docs/brain/reviews/2026-11-26). A spec whose headline or slides match this gets no reel (its carousel may be up
# already; that is left alone). The words are the review's list plus the ways our specs say them ("acid trip", Leary).
# "mushrooms" is plural on purpose: project-a119's mushroom cloud is not a drug. Captions are not read (every psy
# caption ends in #psychedelic). Loosen by editing this one line. "CIA" was on it until 2026-11-28 and kept four specs
# with no drug in them off the account (kryptos, acoustic-kitty, project-azorian, stargate). For the record, the drug
# stories did not do worse once posted: huxley 186 views and 16 shares, leary-escape 129 (2026-11-26/27), against a
# median of 139 for the others; this line is a policy precaution, not something the numbers showed.
# 2026-11-29: the subject, wherever the spec says it. The headline and slides were all that was read, so a spec whose
# drug was named only in its slug, its reel hook or its caption (or as "psychedelics", "hallucinogens", "mescaline")
# could get through; "the acid professor's prison break" (11-27) and "part 2 of the cia secretly dosed americans with
# lsd" (11-28) posted only because this filter reached main with PR #199 that night. A word that merely sits beside
# a drug story ("CIA", "Harvard", "prison") is not on it: kryptos, acoustic-kitty, project-azorian and stargate post.
DRUGS = re.compile(r"\b(LSD|acid|psilocybin|psilocybe|psychedelic drugs?|psychedelics|hallucinogens?|hallucinogenic|mescaline|peyote|ayahuasca|"
                   r"magic mushrooms?|mushrooms|shrooms|DMT|MDMA|ecstasy|ketamine|heroin|cocaine|opium|dos(?:e|ed|es|ing)|MK-?Ultra|Leary|Hofmann)\b", re.I)

def drug_text(sp, slug=''):
    """Everything a spec says about its subject: slug (hyphens read as spaces), headline, slides, reel hook, caption.
    The caption's tag line is left out: every psychedelic.station caption ends in #psychedelic."""
    cap = '\n'.join(l for l in str(sp.get('caption') or '').split('\n') if '#' not in l)
    return ' '.join([slug.replace('-', ' '), sp.get('headline') or '', str(sp.get('reel_hook') or ''), cap] + [str(s[1]) for s in sp.get('slides') or []])

def drug_spec(slug):
    return bool(DRUGS.search(drug_text(_json(specs[slug]), slug)))

def carousel_up(slug, name):
    """Whether this spec's carousel is on the account's profile: posted by post_carousel.py and its post published.
    (The carousel job is off since 2026-11-26, so a reel must not point people at a carousel that is not there.)"""
    for p in posted:
        if p.get('slug') != slug or p.get('account') != name: continue
        f = os.path.join(REPO, 'outbox', '%s.json' % p.get('post'))
        if not os.path.exists(f) or _json(f).get('status') == 'published': return True
    return False

def plan_cards(spec, part, pointer):
    """The cards ([t0, t1, big, small]) and the reel's length: the headline on frame 0, then the slides that fit in
    MAX_S at their reading time (at most SLIDES; part 2 picks up where part 1 stopped), then the pointer card only when
    `pointer` and it fits. Otherwise the reel ends on the last fact and loops to the headline."""
    start = 0 if part == 1 else len(plan_cards(spec, 1, False)[0]) - 1                     # the slides part 1 did not tell
    opener = spec['headline'] if part == 1 else 'Part 2: ' + spec['headline'][0].lower() + spec['headline'][1:]
    t = round(max(OPEN_S, min(3.4, 0.25 * len(opener.split()))), 2)                          # a long headline gets the time to read it
    cards = [[0, t, '', opener]]
    for b, txt, *_ in spec['slides'][start:start + SLIDES]:                                    # a slide may also name its pictures
        d = read_time(txt)
        if len(cards) > 1 and t + d > MAX_S: break
        cards.append([round(t, 2), round(t + d, 2), b, txt]); t += d
    if pointer and t + END_S <= MAX_S:
        cards.append([round(t, 2), round(t + END_S, 2), 'the rest', 'the whole story and its sources are in the carousel on our page.']); t += END_S
    return cards, round(t, 2)

def read_time(text):
    """Seconds a slide stays up: a beat for the big word, then ~4 words a second, kept between 3 and 5.5 s."""
    return min(5.5, max(3.0, 1.2 + 0.26 * len(text.split())))

def reel_line(spec):
    """The caption's first line for a reel: the carousel's hook without its 'slide 5 is ...' sentence (there are no
    slides in a reel), or the spec's own reel_hook when it has one."""
    if spec.get('reel_hook'): return spec['reel_hook']
    first = spec['caption'].split('\n')[0]
    kept = [x for x in re.split(r'(?<=[.!?])\s+', first) if not re.search(r'\b(slide|swipe)\b', x, re.I)]
    return ' '.join(kept).strip() or spec['headline'].rstrip('.').lower()

count = {}
for r in reeled: count[r['slug']] = count.get(r['slug'], 0) + 1

def queue(name):
    """The specs waiting for a reel on one account, next first, as (part already told, order, slug): every part 1 before
    any part 2; the carousels already posted first (oldest first), then the specs written for the account that never
    became a carousel. The carousel job is off since 2026-11-26, so without the second group the account's reels would
    stop once the posted carousels each had two (psychedelic.station: tunguska, habakkuk, numbers-stations, paperclip,
    gulf-of-tonkin, snow-white were waiting). Drug specs are skipped."""
    out, seen = [], set()
    for i, p in enumerate(posted):
        s = p.get('slug')
        if p.get('account') == name and s in specs and s not in seen: out.append((count.get(s, 0), i, s)); seen.add(s)
    for j, s in enumerate(sorted(specs)):
        if s in seen: continue
        try: own = _json(specs[s]).get('account')
        except (OSError, ValueError): continue
        if own == name: out.append((count.get(s, 0), len(posted) + j, s))
    # a part 2 goes out in the order its part 1 did best: the stories people watched come back first (nostalgia's toy,
    # arcade and shop stories got test batches 6 of 6; its internet-shutdown dates 2 of 9)
    first = {r['slug']: part1_views(r.get('post')) for r in reeled if r.get('account') == name and r.get('part', 1) == 1}
    out = [(c, -first.get(s, 0) if c == 1 else i, s) for c, i, s in out]
    return sorted(k for k in out if k[0] < 2 and not drug_spec(k[2]))

_VIEWS = None
def part1_views(post):
    """A posted reel's views, from its campaign's posts.json (0 while the numbers are not in)."""
    global _VIEWS
    if _VIEWS is None:
        _VIEWS = {}
        for f in glob.glob(os.path.join(REPO, 'campaigns', '*', 'posts.json')):
            try: d = _json(f)
            except (OSError, ValueError): continue
            for pid, v in (d.get('posts', d) if isinstance(d, dict) else {}).items():
                if isinstance(v, dict) and isinstance(v.get('metrics'), list):
                    _VIEWS[pid] = next((m.get('value') or 0 for m in v['metrics'] if m.get('type') == 'views'), 0)
    return _VIEWS.get(post, 0)

def clear_slot(channel_id, now, gap_min=60):
    """The first minute from now at least gap_min from every post the account holds or has sent (outbox/). topup keeps
    its own slots an hour apart and the publisher holds a post that follows another within MIN_GAP, but a post due
    'now' from this job landed beside whatever topup had already booked for the next hour: psychedelic.station had 62
    of 88 posts within 45 minutes of another (docs/brain/reviews/2026-11-26). The same helper is in post_carousel.py."""
    times = []
    for f in glob.glob(os.path.join(REPO, 'outbox', '*.json')):
        it = _json(f)
        if str(it.get('channel_id')) != str(channel_id) or it.get('status') not in ('queued', 'publishing', 'published'): continue
        try: t = datetime.datetime.fromisoformat(it.get('published_at') if it.get('status') == 'published' else it.get('scheduled_for'))
        except (TypeError, ValueError): continue
        times.append(t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc))
    gap, when = datetime.timedelta(minutes=gap_min), now
    while when < now + datetime.timedelta(hours=24) and any(abs(when - t) < gap for t in times): when += datetime.timedelta(minutes=5)
    return when

def made_lately(channel_id, hours=20):
    """Fact reels this job booked for the account in the last `hours` (outbox/ items served from a render-factreels-
    release). A rolling window, not a date: the two runs (22:45 and 01:45 UTC) fall on different UTC days."""
    since, n = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours), 0
    for f in glob.glob(os.path.join(REPO, 'outbox', '*.json')):
        it = _json(f)
        if str(it.get('channel_id')) != str(channel_id) or '/render-factreels-' not in str(it.get('video_url') or ''): continue
        try: t = datetime.datetime.fromisoformat(str(it.get('created_at')))
        except ValueError: continue
        if (t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)) >= since: n += 1
    return n

def reel(slug, name):
    """Each posted carousel gets two reels: part 1 tells the first one or two slides, part 2 the next for people who
    saw part 1 (and its own hook for people who didn't)."""
    part = count.get(slug, 0) + 1
    spec = _json(specs[slug]); acct = ACCTS.get(name)
    if not acct: print('skip %s: account %r is not set up yet' % (slug, name)); return None
    renderer, tags = LOOKS.get(spec.get('theme', ''), LOOKS[''])
    rng = random.Random(slug + datetime.date.today().isoformat() + str(part))

    # the cards: the headline on frame 0 (it is the cover and the hook), one or two slides, each up long enough to read
    # (about 4 words a second plus a beat for the big word), and the pointer only when the carousel is really up.
    up = carousel_up(slug, name)
    cards, dur = plan_cards(spec, part, up)

    # the music: a stretch of a Close Quarters song, at its own speed
    songs = []
    for sd in sorted(glob.glob(os.path.join(HERE, 'songs', '*'))):
        sj = os.path.join(sd, 'song.json')
        if not os.path.exists(sj): continue
        s = _json(sj)
        for sec in s.get('sections', []):
            if sec['end'] - sec['start'] >= dur + 1: songs.append((sd, s.get('title') or os.path.basename(sd), sec))
    if not songs: sys.exit('no song stretch long enough')
    sd, title, sec = rng.choice(songs); t0 = round(sec['start'] + rng.uniform(0, sec['end'] - sec['start'] - dur), 2)

    tmp = tempfile.mkdtemp(); cj = os.path.join(tmp, 'cards.json'); json.dump(cards, open(cj, 'w'))
    out = os.path.join(tmp, 'factreel.mp4'); seed = rng.randrange(1000, 10 ** 6)
    env = dict(os.environ, CQ_WINDOW='%s,%s' % (t0, round(t0 + dur, 2)), CQ_CARDS=cj, CQ_LYRICS='none', CQ_HOOK='none', CQ_CRF='23', CQ_PRESET='medium', CQ_MAXRATE='6M', CQ_BUFSIZE='12M')
    if spec.get('place'): env['CQ_PLACE'] = spec['place']          # a retro reel's room matches its story (a mall for Blockbuster)
    r = subprocess.run([sys.executable, os.path.join(HERE, renderer), sd, str(seed), out], env=env, capture_output=True, text=True)
    if r.returncode or not os.path.exists(out): sys.exit('render failed:\n' + r.stderr[-800:])
    print('rendered', out, 'from', title, t0, 'with', renderer)
    if a.no_post: return None

    now = datetime.datetime.now(datetime.timezone.utc); tag = 'render-factreels-' + now.strftime('%Y-%m-%d')
    nm = '%s.mp4' % uuid.uuid4(); os.rename(out, os.path.join(tmp, nm))
    if subprocess.run(['gh', 'release', 'view', tag], capture_output=True, cwd=REPO).returncode != 0:
        subprocess.run(['gh', 'release', 'create', tag, '--title', tag, '--notes', 'Fact reels, served to Instagram by the site.'], check=True, cwd=REPO)
    subprocess.run(['gh', 'release', 'upload', tag, os.path.join(tmp, nm)], check=True, cwd=REPO)
    base = _yaml(os.path.join(REPO, 'site.yaml'))['media_base_url'].rstrip('/')
    first = reel_line(spec) if part == 1 else 'part 2 of ' + spec['headline'].rstrip('.').lower()
    caption = '%s\n%s🎧 %s – @close__quarters %s' % (first, 'the full story, with sources, is the carousel on our page\n' if up else '', title, tags)
    pid = 'igo-' + str(uuid.uuid4()); due = clear_slot(acct['channel_id'], now)
    import collabs                                   # one collab post a day brings the band account in
    collab = collabs.invite(name, sum(1 for r in reeled if r.get('account') == name and r.get('date') == now.strftime('%Y-%m-%d') and r.get('collab')))
    item = dict(id=pid, channel_id=str(acct['channel_id']), status='queued', video_url='%s/%s/%s' % (base, tag, nm), caption=caption, first_comment=None,
                collaborators=collab or None,
                share_to_feed=True, trial=False, trial_graduation=None, audio_id=None, audio_volume=None, video_volume=None,
                audio_name='%s – Close Quarters' % title, scheduled_for=due.isoformat(), created_at=now.isoformat(), attempts=0)
    json.dump(item, open(os.path.join(REPO, 'outbox', pid + '.json'), 'w'), indent=2, sort_keys=True)
    reeled.append(dict(slug=slug, part=part, date=now.strftime('%Y-%m-%d'), post=pid, account=name, song=os.path.basename(sd), window=[t0, round(t0 + dur, 2)], seed=seed, collab=collab))
    count[slug] = part; json.dump(reeled, open(RP, 'w'), indent=1)
    print('held', pid, 'for', name, 'due', due.strftime('%H:%M UTC')); return name

if a.spec:
    if drug_spec(a.spec): sys.exit('%s is about a regulated substance (DRUGS in post_factreel.py): no fact reel' % a.spec)
    made = [reel(a.spec, a.account or _json(specs[a.spec]).get('account', ''))]
else:
    full = {n for n in ACCOUNTS if n in ACCTS and made_lately(ACCTS[n]['channel_id']) >= PER_DAY.get(n, 2)}
    for n in sorted(full): print('skip %s: %d fact reel(s) a day (PER_DAY), already made today' % (n, PER_DAY.get(n, 2)))
    best = {n: c[0] for n in ACCOUNTS if n in ACCTS and n not in full and (not a.account or n == a.account) for c in [queue(n)] if c}
    if not best: print('no spec waiting for a reel'); sys.exit(0)
    made = [reel(k[2], n) for n, k in sorted(best.items())]
made = [m for m in made if m]
if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'], 'a').write('accounts=%s\n' % ' '.join(made))
