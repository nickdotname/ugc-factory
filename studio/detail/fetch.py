"""The pictures of the `detail` style (studio/detail_video.py): famous paintings whose hidden details are written down in
studio/detail/works.json, each from the one named file on Wikimedia Commons (a flat photograph of a public-domain work).

    python studio/detail/fetch.py OUT_DIR [KEY ...]      (GitHub Actions: the cloud sessions cannot reach Commons)

Checks that Commons marks the file public domain, keeps it at up to MAX px on its long side as OUT_DIR/<key>.jpg and
prints one line per work (size, licence, page). studio/art.py `pinned` uploads them to the art-library release."""
import glob, io, json, os, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'art-library-fetch/1.0 python-urllib/3'}
MAX = 8000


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
    most = work.get('max', MAX); big = max(i['width'], i['height']) / most               # a gigapixel scan is decoded straight at 1/2, 1/4 or 1/8 of its size
    how = cv2.IMREAD_REDUCED_COLOR_8 if big >= 8 else cv2.IMREAD_REDUCED_COLOR_4 if big >= 4 else cv2.IMREAD_REDUCED_COLOR_2 if big >= 2 else cv2.IMREAD_COLOR
    img = cv2.imdecode(np.frombuffer(_open(url, raw=True), np.uint8), how)
    if img is None: print('%-12s could not be decoded' % work['key']); return None
    if work.get('crop'):                                  # the panel without its frame: shares of the width and height
        x0, y0, x1, y1 = work['crop']; h, w = img.shape[:2]; img = img[round(y0 * h):round(y1 * h), round(x0 * w):round(x1 * w)]
    s = most / max(img.shape[:2])
    if s < 1: img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    p = os.path.join(out, work['key'] + '.jpg'); cv2.imwrite(p, img, [cv2.IMWRITE_JPEG_QUALITY, 87])
    print('%-12s %s x %s -> %d x %d, %.1f MB, %s, %s' % (work['key'], i['width'], i['height'], img.shape[1], img.shape[0], os.path.getsize(p) / 1e6, lic, i.get('descriptionurl')))
    return p


if __name__ == '__main__':
    os.environ.setdefault('OPENCV_IO_MAX_IMAGE_PIXELS', str(1 << 34))
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); want = sys.argv[2:]
    with open(os.path.join(HERE, 'works.json')) as f: works = json.load(f)['works']
    for p in sorted(glob.glob(os.path.join(HERE, '..', 'flight', '*.json'))):        # the layered flights' paintings (studio/flight_video.py), under the same rules
        with open(p) as f: works.append(json.load(f))
    for w in works:
        if not want or w['key'] in want: fetch(w, out)
