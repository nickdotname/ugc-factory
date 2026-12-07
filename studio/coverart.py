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
The index (studio/coverart/index.json) records title, artist, year, source, licence and page for each picture.
Cloud sessions cannot reach these sites; art.yml runs this on GitHub Actions.
"""
import json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(HERE, 'coverart')
INDEX = os.path.join(DIR, 'index.json'); CACHE = os.path.join(DIR, 'cache')
REPO = os.environ.get('GITHUB_REPOSITORY', 'nickdotname/ugc-factory'); RELEASE = 'cover-art'
UA = {'User-Agent': 'CloseQuartersCoverArt/1.0 (https://closequarters.vip) python-urllib/3'}
MAX_SIDE = 2400

COMMONS_PD = 'Public domain (PD-Art: artist died before 1930; Wikimedia Commons)'
PINNED = [
    # key, title, artist, year, how to find it
    dict(key='great_wave', title='The Great Wave off Kanagawa', artist='Katsushika Hokusai', year='c. 1831',
         met='Under the Wave off Kanagawa', met_artist='Hokusai'),
    dict(key='wheat_cypresses', title='Wheat Field with Cypresses', artist='Vincent van Gogh', year='1889',
         met='Wheat Field with Cypresses', met_artist='Gogh'),
    dict(key='water_lilies', title='Bridge over a Pond of Water Lilies', artist='Claude Monet', year='1899',
         met='Bridge over a Pond of Water Lilies', met_artist='Monet'),
    dict(key='irises', title='Irises', artist='Vincent van Gogh', year='1890', met='Irises', met_artist='Gogh'),
    dict(key='water_pitcher', title='Young Woman with a Water Pitcher', artist='Johannes Vermeer', year='c. 1662',
         met='Young Woman with a Water Pitcher', met_artist='Vermeer'),
    dict(key='starry_night', title='The Starry Night', artist='Vincent van Gogh', year='1889',
         commons='File:Van Gogh - Starry Night - Google Art Project.jpg'),
    dict(key='scream', title='The Scream', artist='Edvard Munch', year='1893',
         commons='File:Edvard Munch, 1893, The Scream, oil, tempera and pastel on cardboard, 91 x 73 cm, National Gallery of Norway.jpg'),
    dict(key='earthrise', title='Earthrise', artist='William Anders, Apollo 8, NASA', year='1968', nasa='as08-14-2383'),
    dict(key='blue_marble', title='The Blue Marble', artist='Apollo 17 crew, NASA', year='1972', nasa='as17-148-22727'),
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
    q = urllib.parse.urlencode(dict(action='query', titles=p['commons'], prop='imageinfo', iiprop='url|extmetadata', iiurlwidth=MAX_SIDE, format='json'))
    page = next(iter(_open('https://commons.wikimedia.org/w/api.php?' + q)['query']['pages'].values()))
    ii = page['imageinfo'][0]; lic = (ii.get('extmetadata', {}).get('LicenseShortName', {}) or {}).get('value', '')
    if 'public domain' not in lic.lower() and 'pd' not in lic.lower(): raise LookupError('not public domain on Commons: %s (%s)' % (p['commons'], lic))
    return ii.get('thumburl') or ii['url'], dict(source='Wikimedia Commons', licence=COMMONS_PD, page=ii.get('descriptionurl', ''))


def nasa(p):
    items = _open('https://images-api.nasa.gov/search?' + urllib.parse.urlencode(dict(nasa_id=p['nasa'])))['collection']['items']
    if not items: raise LookupError('not at NASA: %s' % p['nasa'])
    hrefs = [h['href'] for h in _open(items[0]['href'])] if items[0].get('href') else []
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
    os.makedirs(CACHE, exist_ok=True); new = []
    for p in PINNED:
        if p['key'] in have: continue
        how = next(f for f in (met, commons, nasa, spotify) if f.__name__ in p)
        try:
            url, meta = how(p)
            img = cv2.imdecode(np.frombuffer(_open(url, raw=True), np.uint8), cv2.IMREAD_COLOR)
            if img is None: raise ValueError('not an image: %s' % url)
            h, w = img.shape[:2]; s = min(1.0, MAX_SIDE / max(h, w))
            if s < 1: img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
            name = p['key'] + '.jpg'; cv2.imwrite(os.path.join(CACHE, name), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
            e = {k: v for k, v in p.items() if k in ('key', 'title', 'artist', 'year', 'band')}
            e.update(meta, asset=name, w=img.shape[1], h=img.shape[0]); idx['pictures'].append(e); new.append(e)
            print('+ %s (%dx%d) %s' % (p['key'], img.shape[1], img.shape[0], meta['licence']), flush=True)
        except Exception as exc:
            print('  - %s: %s' % (p['key'], exc), flush=True)
        time.sleep(0.5)
    if new:
        r = subprocess.run(['gh', 'api', 'repos/%s/releases/tags/%s' % (REPO, RELEASE)], capture_output=True)
        if r.returncode:
            subprocess.run(['gh', 'api', '-X', 'POST', 'repos/%s/releases' % REPO, '-f', 'tag_name=' + RELEASE, '-f', 'name=Cover art (public domain, NASA, our own)',
                            '-f', 'body=Pictures for the ASCII cover-art format. Sources and licences: studio/coverart/index.json'], check=True, capture_output=True)
        files = [os.path.join(CACHE, e['asset']) for e in new]
        subprocess.run(['gh', 'release', 'upload', RELEASE, '-R', REPO, '--clobber'] + files, check=True)
    idx['pictures'].sort(key=lambda e: e['key'])
    os.makedirs(DIR, exist_ok=True)
    with open(INDEX, 'w') as f: json.dump(idx, f, indent=1, ensure_ascii=False); f.write('\n')
    print('%d new, %d in all' % (len(new), len(idx['pictures'])))


def path(key):
    """The local file of one picture, downloaded from the release on first use (None if it is not in the library)."""
    e = next((x for x in index()['pictures'] if x['key'] == key), None)
    if e is None: return None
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
