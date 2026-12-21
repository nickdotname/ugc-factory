"""The pictures of the `detail` style (studio/detail_video.py): famous paintings whose hidden details are written down in
studio/detail/works.json, each from the one named file on Wikimedia Commons (a flat photograph of a public-domain work).

    python studio/detail/fetch.py OUT_DIR [KEY ...]      (GitHub Actions: the cloud sessions cannot reach Commons)

Checks that Commons marks the file public domain, keeps it at up to MAX px on its long side as OUT_DIR/<key>.jpg and
prints one line per work (size, licence, page). studio/art.py `pinned` uploads them to the art-library release."""
import io, json, os, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'CloseQuartersArt/1.0 (https://closequarters.vip) python-urllib/3'}
MAX = 9000


def _open(url, raw=False):
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r: d = r.read()
            return d if raw else json.loads(d)
        except Exception as exc:
            if k == 4: raise
            print('   retry %s: %s' % (url[:90], exc)); time.sleep(8 * (k + 1))


def info(title):
    q = urllib.parse.urlencode(dict(action='query', format='json', titles='File:' + title, prop='imageinfo', iiprop='url|size|extmetadata', redirects=1))
    page = next(iter(_open('https://commons.wikimedia.org/w/api.php?' + q)['query']['pages'].values()))
    return (page.get('imageinfo') or [None])[0]


def search(words):
    q = urllib.parse.urlencode(dict(action='query', format='json', generator='search', gsrnamespace=6, gsrlimit=20, gsrsearch=words, prop='imageinfo', iiprop='url|size'))
    ps = (_open('https://commons.wikimedia.org/w/api.php?' + q).get('query') or {}).get('pages') or {}
    return sorted(((p['imageinfo'][0]['width'], p['imageinfo'][0]['height'], p['title']) for p in ps.values() if p.get('imageinfo')), reverse=True)[:6]


def fetch(work, out):
    import cv2, numpy as np
    i = info(work['file'])
    if not i: print('%-12s MISSING %s; found: %s' % (work['key'], work['file'], search(work['title'] + ' ' + work['artist']))); return None
    lic = ((i.get('extmetadata') or {}).get('LicenseShortName') or {}).get('value', '')
    if not ('public domain' in lic.lower() or lic.lower().startswith(('pd', 'cc0'))): print('%-12s NOT PD: %s' % (work['key'], lic)); return None
    os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(1 << 34)
    url = i['url']
    if i['width'] * i['height'] > 5e8:                      # a gigapixel scan: Commons' own 1/n copy is enough
        q = urllib.parse.urlencode(dict(action='query', format='json', titles='File:' + work['file'], prop='imageinfo', iiprop='url', iiurlwidth=7680))
        url = next(iter(_open('https://commons.wikimedia.org/w/api.php?' + q)['query']['pages'].values()))['imageinfo'][0]['thumburl']
    img = cv2.imdecode(np.frombuffer(_open(url, raw=True), np.uint8), cv2.IMREAD_COLOR)
    s = MAX / max(img.shape[:2])
    if s < 1: img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    p = os.path.join(out, work['key'] + '.jpg'); cv2.imwrite(p, img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print('%-12s %s x %s -> %d x %d, %.1f MB, %s, %s' % (work['key'], i['width'], i['height'], img.shape[1], img.shape[0], os.path.getsize(p) / 1e6, lic, i.get('descriptionurl')))
    return p


if __name__ == '__main__':
    os.environ.setdefault('OPENCV_IO_MAX_IMAGE_PIXELS', str(1 << 34))
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); want = sys.argv[2:]
    with open(os.path.join(HERE, 'works.json')) as f: works = json.load(f)['works']
    for w in works:
        if not want or w['key'] in want: fetch(w, out)
