"""Public-domain paintings and prints for the museum-zoom page (studio/zoom_video.py).

    python studio/art.py fetch [--max N]     (GitHub Actions: find, download and upload new works)
    python studio/art.py pull                (download the library into studio/art/cache)
    python studio/art.py details             (GitHub Actions: the paintings of studio/detail/works.json that the release lacks)

Only works their museum releases as public domain / CC0, at full size:
  nga        The National Gallery of Art, Washington (open data on GitHub; open-access images over IIIF)
  cleveland  The Cleveland Museum of Art Open Access (share_license_status CC0, the "print" image, ~3400 px)
  aic        The Art Institute of Chicago (is_public_domain, IIIF at up to 3000 px)
Each image is kept at up to 6000 px on its long side, uploaded to the GitHub release "art-library" and recorded in
studio/art/index.json with title, artist, date, museum, licence and the museum's page. Rendering only reads that
library. The queries are in studio/art/queries.json ("met>Bruegel" asks one museum, a plain query asks all three).

What is never taken: nudes, scenes of violence or martyrdom, battles, and caricature (BLOCK, on the title, the
artist's note and the museum's tags), and any picture that is mostly skin or too small to zoom into.
"""
import glob, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(HERE, 'art')
INDEX = os.path.join(DIR, 'index.json'); QUERIES = os.path.join(DIR, 'queries.json'); CACHE = os.path.join(DIR, 'cache')
REPO = os.environ.get('GITHUB_REPOSITORY', 'nickdotname/ugc-factory'); RELEASE = 'art-library'
UA = {'User-Agent': 'CloseQuartersArt/1.0 (https://closequarters.vip) python-urllib/3',
      'AIC-User-Agent': 'CloseQuartersArt (https://closequarters.vip)'}   # the Art Institute asks callers to name themselves
MIN_SIDE, MAX_SIDE, PER_QUERY = 2400, 6000, 4

BLOCK = re.compile(r'nud|naked|venus|bath|susanna|leda\b|dana[eë]|bathsheba|nymph|odalisque|toilet|bacchan|satyr|cupid|'
                   r'eros\b|psyche|lucretia|cleopatra|judith|holofernes|salome|martyr|crucifi|flagellat|lament|pieta|pietà|'
                   r'entomb|deposition|massacre|execution|behead|torture|murder|rape|abduct|battle|war\b|siege|slaughter|'
                   r'corpse|death|dead|dying|wound|hunt|harem|slave|blackamoor|caricature|erotic|shunga|lovers|seduc|'
                   r'kiss|embrace|breast|courtesan|brothel|bordello|toilette|abuse|tender|romance|dirty|yoshiwara|fight|sacrific|prisoner|smok', re.I)


def _open(url, raw=False, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                data = r.read()
                return data if raw else json.loads(data)
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 404) or k == tries - 1: raise
            time.sleep(5 * (k + 1))
        except (urllib.error.URLError, TimeoutError):
            if k == tries - 1: raise
            time.sleep(5 * (k + 1))


def _yr(v):
    m = re.search(r'\b(1[0-9]\d\d)\b', str(v or ''))
    return int(m.group(1)) if m else None


def index():
    try:
        with open(INDEX) as f: return json.load(f)
    except (OSError, ValueError): return {'works': [], 'seen': []}


# ---------------------------------------------------------------- sources: each yields dict(key, title, artist, date, museum, licence, page, url)
def met(q, n=PER_QUERY):
    ids = (_open('https://collectionapi.metmuseum.org/public/collection/v1/search?' + urllib.parse.urlencode(dict(hasImages='true', q=q))) or {}).get('objectIDs') or []
    got = 0
    for oid in ids[:80]:
        if got >= n: return
        key = 'met:%d' % oid
        if key in SEEN: continue
        o = _open('https://collectionapi.metmuseum.org/public/collection/v1/objects/%d' % oid); time.sleep(0.1)
        tags = ' '.join(t.get('term', '') for t in o.get('tags') or [])
        if not o.get('isPublicDomain') or not o.get('primaryImage'): continue
        if blocked('%s %s %s %s' % (o.get('title'), tags, o.get('objectName'), o.get('classification'))): continue
        got += 1
        yield dict(key=key, title=o.get('title') or '', artist=o.get('artistDisplayName') or '', date=o.get('objectDate') or '',
                   kind=(o.get('classification') or o.get('objectName') or '').lower(), museum='The Met', licence='Public Domain (The Met Open Access, CC0)', page=o.get('objectURL') or '', url=o['primaryImage'])


def cleveland(q, n=PER_QUERY):
    p = dict(q=q, cc0=1, has_image=1, limit=60)
    if q.startswith('painting:'): p.update(q=q[9:].strip(), type='Painting')       # "cleveland>painting:landscape": oil and tempera only, no prints
    res = (_open('https://openaccess-api.clevelandart.org/api/artworks/?' + urllib.parse.urlencode(p)) or {}).get('data') or []
    got = 0
    for o in res:
        if got >= n: return
        key = 'cleveland:%s' % o.get('id')
        img = ((o.get('images') or {}).get('print') or {}).get('url')
        if key in SEEN or not img or o.get('share_license_status') != 'CC0': continue
        if blocked('%s %s %s' % (o.get('title'), o.get('type'), ' '.join(o.get('culture') or []))): continue
        got += 1
        who = ((o.get('creators') or [{}])[0] or {}).get('description') or ''
        yield dict(key=key, title=o.get('title') or '', artist=re.sub(r'\s*\(.*$', '', who), date=o.get('creation_date') or '',
                   kind=(o.get('type') or '').lower(), museum='The Cleveland Museum of Art', licence='CC0 (Cleveland Museum of Art Open Access)', page=o.get('url') or '', url=img)


def aic(q, n=PER_QUERY):
    p = dict(q=q, limit=60, fields='id,title,artist_title,date_display,image_id,is_public_domain,classification_title,subject_titles,term_titles')
    res = (_open('https://api.artic.edu/api/v1/artworks/search?' + urllib.parse.urlencode(p)) or {}).get('data') or []
    got = 0
    for o in res:
        if got >= n: return
        key = 'aic:%s' % o.get('id')
        if key in SEEN or not o.get('is_public_domain') or not o.get('image_id'): continue
        if blocked('%s %s %s %s' % (o.get('title'), o.get('classification_title'), ' '.join(o.get('subject_titles') or []), ' '.join(o.get('term_titles') or []))): continue
        got += 1
        yield dict(key=key, title=o.get('title') or '', artist=o.get('artist_title') or '', date=o.get('date_display') or '',
                   kind=(o.get('classification_title') or '').lower(), museum='The Art Institute of Chicago', licence='CC0 (Art Institute of Chicago)', page='https://www.artic.edu/artworks/%s' % o['id'],
                   url='https://www.artic.edu/iiif/2/%s/full/3000,/0/default.jpg' % o['image_id'], alt='https://www.artic.edu/iiif/2/%s/full/1686,/0/default.jpg' % o['image_id'])


_NGA = {}


def _nga_tables():
    """The National Gallery of Art's open data (CC0, on GitHub): objects and their published images, read once."""
    import csv
    if not _NGA:
        base = 'https://raw.githubusercontent.com/NationalGalleryOfArt/opendata/main/data/'
        for name in ('objects', 'published_images'):
            path = os.path.join(DIR, 'nga_%s.csv' % name)
            if not os.path.exists(path):
                with open(path, 'wb') as f: f.write(_open(base + name + '.csv', raw=True))
            csv.field_size_limit(10 ** 8)
            with open(path, newline='', encoding='utf-8') as f: _NGA[name] = list(csv.DictReader(f))
        _NGA['img'] = {}
        for r in _NGA['published_images']:
            if r.get('viewtype') == 'primary' and r.get('openaccess') == '1': _NGA['img'][r['depictstmsobjectid']] = r
    return _NGA


def nga(q, n=PER_QUERY):
    """The National Gallery of Art, Washington: open-access images (public domain works, CC0) with the gallery's own
    description of each picture, which is checked against the block list too."""
    t = _nga_tables(); words = [w.lower() for w in q.split()]; got = 0
    for o in t['objects']:
        if got >= n: return
        hay = set(re.findall(r'[a-zà-ÿ]+', ('%s %s' % (o.get('title'), o.get('attribution'))).lower()))        # whole words: "monet" is not in "Simonet"
        if not all(w in hay for w in words): continue
        if q.split()[0][:1].isupper() and (o.get('classification') or '').lower() != 'painting': continue   # a painter's name: his paintings, not prints after him
        if (o.get('classification') or '').lower() not in ('painting', 'print', 'drawing'): continue
        img = t['img'].get(o['objectid']); key = 'nga:%s' % o['objectid']
        if not img or key in SEEN or int(img.get('width') or 0) < MIN_SIDE and int(img.get('height') or 0) < MIN_SIDE: continue
        if blocked('%s %s %s' % (o.get('title'), o.get('medium'), img.get('assistivetext'))): continue
        got += 1
        yield dict(key=key, title=o.get('title') or '', artist=o.get('attribution') or '', date=o.get('displaydate') or '',
                   kind=(o.get('classification') or '').lower(), museum='National Gallery of Art', licence='CC0 (National Gallery of Art open access)',
                   page='https://www.nga.gov/collection/art-object-page.%s.html' % o['objectid'], url=img['iiifurl'] + '/full/!5000,5000/0/default.jpg',
                   alt=img['iiifurl'] + '/full/!3000,3000/0/default.jpg')


# The Met's collection API answered 410 Gone from GitHub's runners in November 2026; it stays here for when it is back.
SOURCES = {'nga': nga, 'cleveland': cleveland, 'aic': aic}
SEEN = set()


def blocked(text):
    return bool(BLOCK.search(text or ''))


def skin(img):
    """The share of a picture that is skin-coloured (YCrCb box), for leaving out nudes no title warned of."""
    import numpy as np, cv2
    small = cv2.resize(img, (400, int(400 * img.shape[0] / img.shape[1])), interpolation=cv2.INTER_AREA)
    y = cv2.cvtColor(small, cv2.COLOR_BGR2YCrCb)
    m = (y[..., 1] > 138) & (y[..., 1] < 173) & (y[..., 2] > 77) & (y[..., 2] < 127) & (y[..., 0] > 80)
    return float(m.mean())


def keep(data, path):
    """Decode, check and save one image; (width, height) or None if it is not worth keeping."""
    import numpy as np, cv2
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None: return None
    h, w = img.shape[:2]
    if max(h, w) < MIN_SIDE or skin(img) > 0.30: return None
    s = min(1.0, MAX_SIDE / max(h, w))
    if s < 1: img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    cv2.imwrite(path, img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return img.shape[1], img.shape[0]


def _wait(exc, now=None):
    """How long to sit out a refused GitHub request. The job token's allowance is hourly and shared with every job in
    the repo: when it is spent the answer is 403 with x-ratelimit-remaining 0 and the second it comes back, and asking
    again before then only fails again (2026-12-09: ten one-minute waits ended the fetch 20 minutes early). So wait
    for that second, an hour at most; any other refusal gets a minute."""
    h = exc.headers or {}
    if h.get('Retry-After', '').isdigit(): return min(3660, int(h['Retry-After']) + 2)
    if h.get('X-RateLimit-Remaining') == '0' and h.get('X-RateLimit-Reset', '').isdigit():
        return min(3660, max(5, int(h['X-RateLimit-Reset']) - int(now if now is not None else time.time()) + 5))
    return 60


def _gh(method, url, data=None, ctype='application/json', waits=6):
    """GitHub REST with the job's token. gh's `release` commands fail on the ubuntu26 runners ("release not found",
    2026-12-08; studio/coverart.py uploads this way too), and the token's hourly allowance is shared with every other
    job, so a 403 / 429 is waited out (see _wait) instead of ending the run with the pictures not uploaded."""
    tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN') or ''
    for k in range(waits + 1):
        req = urllib.request.Request(url, data=data, method=method, headers={'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json', 'Content-Type': ctype, 'User-Agent': 'ugc-factory'})
        try:
            with urllib.request.urlopen(req, timeout=180) as r: return json.loads(r.read() or b'{}')
        except urllib.error.HTTPError as exc:
            if exc.code not in (403, 429, 500, 502, 503) or k == waits: raise
            nap = _wait(exc) if exc.code in (403, 429) else 60
            print('  github %d, waiting %d s (%d/%d)' % (exc.code, nap, k + 1, waits), flush=True); time.sleep(nap)


def release():
    """The art-library release: (id, {asset name: asset id}), every page of its assets. (None, {}) if there is none."""
    try: rel = _gh('GET', 'https://api.github.com/repos/%s/releases/tags/%s' % (REPO, RELEASE))
    except urllib.error.HTTPError as exc:
        if exc.code == 404: return None, {}
        raise
    assets, page = {}, 1
    while True:
        got = _gh('GET', 'https://api.github.com/repos/%s/releases/%d/assets?per_page=100&page=%d' % (REPO, rel['id'], page))
        assets.update({a['name']: a['id'] for a in got})
        if len(got) < 100: return rel['id'], assets
        page += 1


def download(name, asset_id=None):
    """One picture from the release. The repo is public, so the plain download address is tried first: it costs no API
    call (2026-12-08: the art job died on "API rate limit exceeded for installation" while other jobs were running)."""
    try: return _open('https://github.com/%s/releases/download/%s/%s' % (REPO, RELEASE, name), raw=True)
    except Exception:
        if asset_id is None: return b''
        return subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream', 'repos/%s/releases/assets/%s' % (REPO, asset_id)], capture_output=True).stdout


def by_id(src, oid):
    """One work's record, asked for again by its id (for adopt): the same fields the searches give, or None."""
    if src == 'aic':
        o = (_open('https://api.artic.edu/api/v1/artworks/%s?fields=id,title,artist_title,date_display,is_public_domain,classification_title,subject_titles,term_titles' % oid) or {}).get('data') or {}
        if not o.get('is_public_domain'): return None
        return dict(key='aic:%s' % oid, title=o.get('title') or '', artist=o.get('artist_title') or '', date=o.get('date_display') or '', kind=(o.get('classification_title') or '').lower(),
                    museum='The Art Institute of Chicago', licence='CC0 (Art Institute of Chicago)', page='https://www.artic.edu/artworks/%s' % oid,
                    check='%s %s %s' % (o.get('classification_title'), ' '.join(o.get('subject_titles') or []), ' '.join(o.get('term_titles') or [])))
    if src == 'cleveland':
        o = (_open('https://openaccess-api.clevelandart.org/api/artworks/%s' % oid) or {}).get('data') or {}
        if o.get('share_license_status') != 'CC0': return None
        who = ((o.get('creators') or [{}])[0] or {}).get('description') or ''
        return dict(key='cleveland:%s' % oid, title=o.get('title') or '', artist=re.sub(r'\s*\(.*$', '', who), date=o.get('creation_date') or '', kind=(o.get('type') or '').lower(),
                    museum='The Cleveland Museum of Art', licence='CC0 (Cleveland Museum of Art Open Access)', page=o.get('url') or '', check='%s %s' % (o.get('type'), ' '.join(o.get('culture') or [])))
    if src == 'nga':
        t = _nga_tables(); o = next((x for x in t['objects'] if x['objectid'] == str(oid)), None); img = t['img'].get(str(oid))
        if not o or not img: return None
        return dict(key='nga:%s' % oid, title=o.get('title') or '', artist=o.get('attribution') or '', date=o.get('displaydate') or '', kind=(o.get('classification') or '').lower(),
                    museum='National Gallery of Art', licence='CC0 (National Gallery of Art open access)', page='https://www.nga.gov/collection/art-object-page.%s.html' % oid,
                    check='%s %s' % (o.get('medium'), img.get('assistivetext')))
    return None


def adopt(idx, assets=None, size=None):
    """Pictures that are in the release but not in the index: a run uploads its pictures first and commits the index
    last, and when that commit was lost (2026-11-25: 29 Art Institute and 10 National Gallery works, the library's only
    oil paintings, sat unused for two weeks) nothing ever listed them. Each is looked up again by the id in its file
    name, checked against the block list as a new find would be, and recorded. Returns the entries added."""
    import numpy as np, cv2
    if assets is None: assets = release()[1]
    if size is None:
        def size(name):
            data = download(name)
            img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            return None if img is None else (img.shape[1], img.shape[0])
    have = {e['asset'] for e in idx.get('works', [])}; added = []
    for name in sorted(set(assets) - have):
        m = re.match(r'(aic|cleveland|nga)_(\w+)\.jpg$', name)
        if not m: continue
        try: o = by_id(m.group(1), m.group(2))
        except Exception as exc: print('  adopt %s: %s' % (name, exc)); continue
        if not o or blocked('%s %s %s' % (o['title'], o['artist'], o.pop('check', ''))): continue
        wh = size(name)
        if not wh: continue
        e = dict(o, asset=name, w=wh[0], h=wh[1], year=_yr(o['date'])); idx.setdefault('works', []).append(e); added.append(e)
        print('+ adopted %-10s %s, %s' % (m.group(1), e['title'][:50], e['artist'][:30]), flush=True)
    return added


def fetch(maximum):
    idx = index(); seen = set(idx.get('seen', [])); SEEN.clear(); SEEN.update(seen)
    adopted = adopt(idx)
    if adopted:
        with open(INDEX, 'w') as f: json.dump(idx, f, indent=1, ensure_ascii=False); f.write('\n')
    with open(QUERIES) as f: qs = json.load(f)
    work = os.path.join(DIR, 'new'); os.makedirs(work, exist_ok=True); new = []
    jobs = []
    for q in qs:
        src, sep, rest = q.partition('>')
        jobs += [(src, rest.strip())] if sep and src in SOURCES else [(s, q) for s in SOURCES]
    for src, q in jobs:
        if len(new) >= maximum: break
        print('  %s %r' % (src, q), flush=True)
        try:
            for o in SOURCES[src](q):
                if len(new) >= maximum: break
                seen.add(o['key']); SEEN.add(o['key'])
                try: data = _open(o['url'], raw=True)
                except urllib.error.HTTPError:
                    if not o.get('alt'): continue
                    data = _open(o['alt'], raw=True)
                name = re.sub(r'[^a-z0-9]+', '_', o['key'].lower()) + '.jpg'
                size = keep(data, os.path.join(work, name))
                if not size: print('  - %s (small or skin)' % o['title'][:60]); continue
                e = dict(o, asset=name, w=size[0], h=size[1], year=_yr(o['date'])); e.pop('url', None); e.pop('alt', None)
                idx.setdefault('works', []).append(e); new.append(e); print('+ %-10s %s, %s' % (src, e['title'][:50], e['artist'][:30]), flush=True)
                time.sleep(0.5)
        except Exception as exc:
            print('  %s %r: %s' % (src, q, exc))
    idx['seen'] = sorted(seen)
    if new:
        rid, there = release()
        if rid is None:
            rid = _gh('POST', 'https://api.github.com/repos/%s/releases' % REPO, json.dumps(dict(tag_name=RELEASE, name='Art library (public domain)',
                      body='Public-domain and CC0 paintings and prints for the museum-zoom page. Sources and licences: studio/art/index.json')).encode())['id']
        for e in new:
            if e['asset'] in there: continue                                       # already up (a run that died after uploading)
            with open(os.path.join(work, e['asset']), 'rb') as fh:
                _gh('POST', 'https://uploads.github.com/repos/%s/releases/%d/assets?name=%s' % (REPO, rid, e['asset']), fh.read(), 'image/jpeg')
    with open(INDEX, 'w') as f: json.dump(idx, f, indent=1, ensure_ascii=False); f.write('\n')
    print('%d new works, %d in the library' % (len(new), len(idx.get('works', []))))


def pull():
    os.makedirs(CACHE, exist_ok=True)
    want = [e for e in index().get('works', []) if not blocked('%s %s' % (e.get('title'), e.get('artist')))]
    missing = [e for e in want if not os.path.exists(os.path.join(CACHE, e['asset']))]
    ids = None
    for e in missing:
        try: data = _open('https://github.com/%s/releases/download/%s/%s' % (REPO, RELEASE, e['asset']), raw=True, tries=2)   # public: no API call
        except Exception: data = b''
        if not data:                                                              # where github.com is not reachable: the API, with the token
            if ids is None:
                rel = json.loads(subprocess.run(['gh', 'api', '--paginate', 'repos/%s/releases/tags/%s' % (REPO, RELEASE)], capture_output=True, text=True, check=True).stdout)
                ids = {a['name']: a['id'] for a in rel.get('assets', [])}
            if e['asset'] not in ids: continue
            data = subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream', 'repos/%s/releases/assets/%d' % (REPO, ids[e['asset']])], capture_output=True, check=True).stdout
        if data:
            with open(os.path.join(CACHE, e['asset']), 'wb') as fh: fh.write(data)
    return [e for e in want if os.path.exists(os.path.join(CACHE, e['asset']))]


def details():
    """The `detail` style's paintings (studio/detail/fetch.py, from Wikimedia Commons), uploaded as detail_<key>.jpg. One
    already in the release is left alone."""
    sys.path.insert(0, os.path.join(HERE, 'detail'))
    import fetch as D
    with open(os.path.join(HERE, 'detail', 'works.json')) as f: works = [dict(w, asset='detail_%s.jpg' % w['key']) for w in json.load(f)['works']]
    for p in sorted(glob.glob(os.path.join(HERE, 'flight', '*.json'))):               # and the layered flights' (studio/flight_video.py)
        with open(p) as f: w = json.load(f)
        works.append(dict(w, asset='flight_%s.jpg' % w['key']))
    rid, there = release(); work = os.path.join(DIR, 'new'); os.makedirs(work, exist_ok=True); bad = []
    for w in works:
        name = w['asset']
        if name in there: continue
        p = D.fetch(w, work)
        if not p: bad.append(w['key']); continue
        with open(p, 'rb') as fh: _gh('POST', 'https://uploads.github.com/repos/%s/releases/%d/assets?name=%s' % (REPO, rid, name), fh.read(), 'image/jpeg')
        print('+ ' + name, flush=True)
    if bad: sys.exit('not fetched: ' + ', '.join(bad))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'fetch': fetch(int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 60)
    elif cmd == 'details': details()
    elif cmd == 'pull': print(len(pull()), 'works cached')
    else: sys.exit(__doc__)
