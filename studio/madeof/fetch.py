"""The scans of the `madeof` style, from Wikimedia Commons (run on GitHub Actions: this is the only step that needs the web).

    python studio/madeof/fetch.py OUT_DIR [key ...]

Reads the file names in works.json, asks Commons for each file's licence and page, keeps it only when Commons marks it
public domain or CC0, and writes OUT_DIR/<key>.jpg (1,800 px on the long side) and OUT_DIR/found.json."""
import json, os, re, sys, time, urllib.parse, urllib.request
import cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); LONG = 1800
UA = {'User-Agent': 'art-library-fetch/1.0 python-urllib/3'}      # the client name studio/detail/fetch.py uses; a bare python-urllib is refused (403)


def get(url, raw=False):
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r: b = r.read(); return b if raw else json.loads(b)
        except Exception as e:
            print('  retry', k, e, getattr(e, 'headers', {}).get('Retry-After'), (e.read()[:200] if hasattr(e, 'read') and k == 0 else ''), flush=True)
            if getattr(e, 'code', 0) == 403: return None; time.sleep(4 * (k + 1))
    return None


def main(out, keys):
    os.makedirs(out, exist_ok=True); found = {}
    for w in json.load(open(os.path.join(HERE, 'works.json')))['works']:
        if keys and w['key'] not in keys: continue
        q = dict(action='query', format='json', prop='imageinfo', iiprop='url|size|extmetadata', iiurlwidth=1920, redirects=1, titles='File:' + w['file'])
        d = get('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(q)); p = next(iter(d['query']['pages'].values())) if d else {}
        if 'imageinfo' not in p:
            s = get('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(dict(action='query', format='json', list='search', srnamespace=6, srlimit=12, srsearch='%s %s' % (w['artist'], w['title']))))
            print('MISSING', w['key'], '; there is:', [x['title'] for x in (s or {}).get('query', {}).get('search', [])], flush=True); continue
        ii = p['imageinfo'][0]; m = ii['extmetadata']; lic = m.get('LicenseShortName', {}).get('value', '')
        if not re.search(r'public domain|cc0|pdm', lic, re.I): print('NOT FREE', w['key'], lic); continue
        im = cv2.imdecode(np.frombuffer(get(ii.get('thumburl') or ii['url'], True), np.uint8), cv2.IMREAD_COLOR); s = LONG / max(im.shape[:2])
        if s < 1: im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        cv2.imwrite(os.path.join(out, w['key'] + '.jpg'), im, [cv2.IMWRITE_JPEG_QUALITY, 90])
        found[w['key']] = dict(page=ii['descriptionurl'], licence=lic, full=[ii['width'], ii['height']], credit=re.sub('<[^>]+>', '', m.get('Credit', {}).get('value', ''))[:160])
        print('ok', w['key'], im.shape, found[w['key']], flush=True); time.sleep(1.5)
    json.dump(found, open(os.path.join(out, 'found.json'), 'w'), indent=1)


if __name__ == '__main__': main(sys.argv[1], sys.argv[2:])
