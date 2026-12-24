import sys, json, urllib.parse
sys.path.insert(0, 'studio')
import footage as F
out = sys.argv[1]
FILMS = {'steamboat': ('Steamboat Bill', 'keaton', 1928), 'general': ('The General', 'keaton', 1926), 'safety': ('Safety Last', 'lloyd', 1923), 'oneweek': ('One Week', 'keaton', 1920),
         'threeages': ('Three Ages', 'keaton', 1923), 'cops': ('Cops', 'keaton', 1922), 'hospitality': ('Our Hospitality', 'keaton', 1923), 'sherlock': ('Sherlock', 'keaton', 1924),
         'sevenchances': ('Seven Chances', 'keaton', 1925), 'girlshy': ('Girl Shy', 'lloyd', 1924), 'neverweaken': ('Never Weaken', 'lloyd', 1921), 'speedy': ('Speedy', 'lloyd', 1928)}
res = {}
def j(u): return json.loads(F._open(u))
for k, (t, who, y) in FILMS.items():
    rows = []
    try:
        q = 'mediatype:movies AND title:("%s") AND (%s)' % (t, who)
        d = j('https://archive.org/advancedsearch.php?' + urllib.parse.urlencode([('q', q), ('rows', 40), ('output', 'json'), ('sort[]', 'downloads desc')] + [('fl[]', x) for x in ('identifier', 'title', 'year', 'licenseurl', 'downloads')]))
        for r in d['response']['docs'][:25]:
            try:
                m = j('https://archive.org/metadata/' + urllib.parse.quote(r['identifier']))
                fs = [(f['name'], f.get('height'), f.get('length'), f.get('size'), f.get('source'), f.get('format')) for f in m.get('files', []) if f['name'].lower().endswith(('.mp4', '.mkv', '.avi', '.mpg', '.mpeg', '.ogv', '.m4v', '.webm', '.mov'))]
                r['files'] = fs[:8]; r['desc'] = F._clean(str(m.get('metadata', {}).get('description', '')))[:300]
            except Exception as e: r['err'] = str(e)[:80]
            rows.append(r)
    except Exception as e: rows.append({'err': str(e)[:200]})
    com = []
    try:
        d = j('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(dict(action='query', format='json', generator='search', gsrsearch='filetype:video "%s" %s' % (t, who), gsrnamespace=6, gsrlimit=15, prop='videoinfo', viprop='url|size|extmetadata')))
        for p in d.get('query', {}).get('pages', {}).values():
            v = p['videoinfo'][0]; em = v.get('extmetadata', {})
            com.append(dict(title=p['title'], url=v['url'], h=v.get('height'), w=v.get('width'), dur=v.get('duration'), size=v.get('size'), lic=em.get('LicenseShortName', {}).get('value'), src=F._clean(em.get('Credit', {}).get('value', ''))[:200], page=v.get('descriptionurl')))
    except Exception as e: com.append({'err': str(e)[:200]})
    res[k] = dict(ia=rows, commons=com); print(k, len(rows), len(com))
json.dump(res, open(out + '/list.json', 'w'), indent=1)
