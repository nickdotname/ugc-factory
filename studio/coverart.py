"""Pictures for the ASCII cover-art format (studio/cover_video.py): a short, hand-picked list, not a crawl.

    python studio/coverart.py fetch      (GitHub Actions, art.yml: download what is missing, upload it to the release)
    python studio/coverart.py pull       (download the release into studio/coverart/cache/)

Every entry in PINNED is one named picture, with where it comes from and its licence:
  - public-domain paintings: The Met Open Access (CC0) where the Met owns the work; otherwise the museum's own
    public-domain scan on Wikimedia Commons (PD-Art: a faithful photo of a 2D work whose artist died before 1930,
    public domain in the US and in the source country);
  - NASA photographs (US government work, public domain), from the NASA Image and Video Library;
  - Close Quarters' own album cover (EDUCATION), from the band's Spotify page (oEmbed thumbnail, 640 px). It is
    the band's own artwork: `band: true` keeps it to the band's accounts unless it is band-free (cover_video.py).
The index (studio/coverart/index.json) records title, artist, year, source, licence and page for each picture. The
pictures themselves are small (1600 px) and kept in the repo, studio/coverart/pictures/ (the first two went to the
release `cover-art` before that; path() still reads it).
Cloud sessions cannot reach these sites; art.yml runs this on GitHub Actions.
"""
import json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(HERE, 'coverart')
INDEX = os.path.join(DIR, 'index.json'); CACHE = os.path.join(DIR, 'cache'); PICS = os.path.join(DIR, 'pictures')
REPO = os.environ.get('GITHUB_REPOSITORY', 'nickdotname/ugc-factory'); RELEASE = 'cover-art'
UA = {'User-Agent': 'CloseQuartersCoverArt/1.0 (https://closequarters.vip) python-urllib/3'}
MAX_SIDE = 1600                 # kept in the repo (studio/coverart/pictures/, ~250 KB each): letters need no more

COMMONS_PD = 'Public domain (PD-Art: artist died before 1930; Wikimedia Commons)'
PINNED = [
    # key, title, artist, year, how to find it
    dict(key='great_wave', title='The Great Wave off Kanagawa', artist='Katsushika Hokusai', year='c. 1831',
         search='Great Wave off Kanagawa Hokusai'),
    dict(key='wheat_cypresses', title='Wheat Field with Cypresses', artist='Vincent van Gogh', year='1889',
         search='Wheat Field with Cypresses Van Gogh Metropolitan'),
    dict(key='water_lilies', title='Bridge over a Pond of Water Lilies', artist='Claude Monet', year='1899',
         search='Bridge over a Pond of Water Lilies Monet Metropolitan'),
    dict(key='irises', title='Irises', artist='Vincent van Gogh', year='1890', search='Irises Van Gogh 1890 Metropolitan'),
    dict(key='water_pitcher', title='Young Woman with a Water Pitcher', artist='Johannes Vermeer', year='c. 1662',
         search='Young Woman with a Water Pitcher Vermeer'),
    # the pinned file is the 1888 river, not the 1889 village: seen on a frame 2026-12-21, the title was wrong until then
    dict(key='starry_night', title='Starry Night Over the Rhône', artist='Vincent van Gogh', year='1888',
         search='Van Gogh Starry Night Google Art Project'),
    dict(key='scream', title='The Scream', artist='Edvard Munch', year='1893',
         commons='File:Edvard Munch, 1893, The Scream, oil, tempera and pastel on cardboard, 91 x 73 cm, National Gallery of Norway.jpg'),
    dict(key='earthrise', title='Earthrise', artist='William Anders, Apollo 8, NASA', year='1968', nasa='as08-14-2383'),
    dict(key='blue_marble', title='The Blue Marble', artist='Apollo 17 crew, NASA', year='1972', nasa='as17-148-22727'),
    # 2026-12-27, glitch.archive.exe: whole things on black that anybody knows at once, like the Blue Marble (`bytes`, 1,524)
    dict(key='jupiter', title='Jupiter Portrait', artist='Cassini, NASA/JPL/Space Science Institute', year='2000', nasa='PIA04866'),
    dict(key='saturn', title='The Greatest Saturn Portrait', artist='Cassini, NASA/JPL/Space Science Institute', year='2004', nasa='PIA06193'),
    dict(key='moon_man', title='Buzz Aldrin on the Moon', artist='Neil Armstrong, Apollo 11, NASA', year='1969', nasa='as11-40-5903'),
    dict(key='bootprint', title='Bootprint on the Moon', artist='Buzz Aldrin, Apollo 11, NASA', year='1969', nasa='as11-40-5877'),
    dict(key='education', title='EDUCATION', artist='Close Quarters', year='2026', band=True,
         spotify='https://open.spotify.com/album/79He5pOQsqaCvkb3B4il9Z'),
]


def _open(url, raw=False, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                data = r.read()
                return data if raw else json.loads(data)
        except (urllib.error.URLError, TimeoutError) as exc:
            if k == tries - 1 or getattr(exc, 'code', 0) in (403, 404): raise
            time.sleep(4 * (k + 1))


def index():
    try:
        with open(INDEX) as f: return json.load(f)
    except (OSError, ValueError): return {'pictures': []}


def met(p):
    q = urllib.parse.urlencode(dict(hasImages='true', q=p['met']))
    ids = (_open('https://collectionapi.metmuseum.org/public/collection/v1/search?' + q) or {}).get('objectIDs') or []
    for oid in ids[:30]:
        o = _open('https://collectionapi.metmuseum.org/public/collection/v1/objects/%d' % oid); time.sleep(0.1)
        if (o.get('isPublicDomain') and o.get('primaryImage') and p['met'].lower() in (o.get('title') or '').lower()
                and p['met_artist'].lower() in (o.get('artistDisplayName') or '').lower()):
            return o['primaryImage'], dict(source='The Met', licence='Public Domain (The Met Open Access, CC0)', page=o.get('objectURL') or '')
    raise LookupError('not at the Met: %s' % p['met'])


def commons(p):
    q = urllib.parse.urlencode(dict(action='query', titles=p['commons'], prop='imageinfo', iiprop='url|extmetadata', iiurlwidth=1920, format='json'))
    page = next(iter(_open('https://commons.wikimedia.org/w/api.php?' + q)['query']['pages'].values()))
    ii = page['imageinfo'][0]; lic = (ii.get('extmetadata', {}).get('LicenseShortName', {}) or {}).get('value', '')
    if 'public domain' not in lic.lower() and 'pd' not in lic.lower(): raise LookupError('not public domain on Commons: %s (%s)' % (p['commons'], lic))
    return ii.get('thumburl') or ii['url'], dict(source='Wikimedia Commons', licence=COMMONS_PD, page=ii.get('descriptionurl', ''))


def search(p):
    """The best public-domain match on Wikimedia Commons for a painting's name (the museums' own scans are there)."""
    q = urllib.parse.urlencode(dict(action='query', generator='search', gsrsearch=p['search'] + ' filetype:bitmap', gsrnamespace=6,
                                    gsrlimit=10, prop='imageinfo', iiprop='url|size|extmetadata', iiurlwidth=1920, format='json'))
    pages = sorted(_open('https://commons.wikimedia.org/w/api.php?' + q).get('query', {}).get('pages', {}).values(), key=lambda x: x.get('index', 99))
    for page in pages:
        ii = (page.get('imageinfo') or [{}])[0]; lic = ((ii.get('extmetadata') or {}).get('LicenseShortName') or {}).get('value', '')
        if ii.get('width', 0) >= 1200 and ('public domain' in lic.lower() or lic.lower().startswith('pd') or 'cc0' in lic.lower()):
            return ii.get('thumburl') or ii['url'], dict(source='Wikimedia Commons', licence=COMMONS_PD, page=ii.get('descriptionurl', ''), file=page.get('title'))
    raise LookupError('nothing public domain on Commons for %r' % p['search'])


def nasa(p):
    items = _open('https://images-api.nasa.gov/search?' + urllib.parse.urlencode(dict(nasa_id=p['nasa'])))['collection']['items']
    if not items: raise LookupError('not at NASA: %s' % p['nasa'])
    got = _open(items[0]['href']) if items[0].get('href') else []
    hrefs = [h if isinstance(h, str) else h.get('href', '') for h in got]
    jpg = [h for h in hrefs if h.lower().endswith('.jpg')]
    best = next((h for h in jpg if '~large' in h), None) or next((h for h in jpg if '~orig' in h), None) or jpg[0]
    return best.replace('http://', 'https://'), dict(source='NASA Image and Video Library', licence='Public Domain (NASA)',
                                                     page='https://images.nasa.gov/details/%s' % p['nasa'])


def spotify(p):
    o = _open('https://open.spotify.com/oembed?' + urllib.parse.urlencode(dict(url=p['spotify'])))
    return o['thumbnail_url'], dict(source='Close Quarters (own artwork, via Spotify)', licence='Own work (Close Quarters)', page=p['spotify'])


def fetch():
    import numpy as np, cv2
    idx = index(); have = {e['key'] for e in idx['pictures']}
    os.makedirs(PICS, exist_ok=True); new = []
    for p in PINNED:
        if p['key'] in have: continue
        how = next(f for f in (met, search, commons, nasa, spotify) if f.__name__ in p)
        try:
            url, meta = how(p)
            img = cv2.imdecode(np.frombuffer(_open(url, raw=True), np.uint8), cv2.IMREAD_COLOR)
            if img is None: raise ValueError('not an image: %s' % url)
            h, w = img.shape[:2]; s = min(1.0, MAX_SIDE / max(h, w))
            if s < 1: img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
            name = p['key'] + '.jpg'; cv2.imwrite(os.path.join(PICS, name), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
            e = {k: v for k, v in p.items() if k in ('key', 'title', 'artist', 'year', 'band')}
            e.update(meta, asset=name, w=img.shape[1], h=img.shape[0]); idx['pictures'].append(e); new.append(e)
            print('+ %s (%dx%d) %s' % (p['key'], img.shape[1], img.shape[0], meta['licence']), flush=True)
        except Exception as exc:
            print('  - %s: %s' % (p['key'], exc), flush=True)
        time.sleep(0.5)
    idx['pictures'].sort(key=lambda e: e['key'])
    os.makedirs(DIR, exist_ok=True)
    with open(INDEX, 'w') as f: json.dump(idx, f, indent=1, ensure_ascii=False); f.write('\n')
    print('%d new, %d in all' % (len(new), len(idx['pictures'])))


def _api(method, url, data=None, ctype='application/json'):
    """GitHub REST with the job's token (gh's release commands have failed on the ubuntu26 runners)."""
    tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    req = urllib.request.Request(url, data=data, method=method, headers={'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json',
                                                                          'Content-Type': ctype, 'User-Agent': 'ugc-factory'})
    with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read() or b'{}')


def upload(files):
    api = 'https://api.github.com/repos/%s/releases' % REPO
    try: rel = _api('GET', api + '/tags/' + RELEASE)
    except urllib.error.HTTPError:
        rel = _api('POST', api, json.dumps(dict(tag_name=RELEASE, name='Cover art (public domain, NASA, our own)',
                                                 body='Pictures for the ASCII cover-art format. Sources and licences: studio/coverart/index.json')).encode())
    have = {a['name']: a['id'] for a in rel.get('assets', [])}
    for f in files:
        name = os.path.basename(f)
        if name in have: _api('DELETE', api + '/assets/%d' % have[name])
        _api('POST', 'https://uploads.github.com/repos/%s/releases/%d/assets?name=%s' % (REPO, rel['id'], name), open(f, 'rb').read(), 'image/jpeg')
        print('  uploaded', name, flush=True)


def path(key):
    """The local file of one picture, downloaded from the release on first use (None if it is not in the library)."""
    e = next((x for x in index()['pictures'] if x['key'] == key), None)
    if e is None: return None
    if os.path.exists(os.path.join(PICS, e['asset'])): return os.path.join(PICS, e['asset'])
    p = os.path.join(CACHE, e['asset'])
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        url = 'https://github.com/%s/releases/download/%s/%s' % (REPO, RELEASE, e['asset'])
        try: urllib.request.urlretrieve(url, p + '.part'); os.replace(p + '.part', p)
        except Exception:
            rel = json.loads(subprocess.run(['gh', 'api', 'repos/%s/releases/tags/%s' % (REPO, RELEASE)], capture_output=True, text=True, check=True).stdout)
            aid = next(a['id'] for a in rel['assets'] if a['name'] == e['asset'])
            with open(p, 'wb') as fh:
                fh.write(subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream', 'repos/%s/releases/assets/%d' % (REPO, aid)], capture_output=True, check=True).stdout)
    return p


def entry(key):
    return next((x for x in index()['pictures'] if x['key'] == key), None)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'fetch': fetch()
    elif cmd == 'pull': print([path(e['key']) for e in index()['pictures']])
    else: sys.exit(__doc__)
