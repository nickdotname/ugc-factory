"""NYC open data for the nycdata videos: public complaint counts by place and hour (no addresses kept), outlines, the subway timetable."""
import json, os, sys, time, urllib.parse, urllib.request
os.makedirs('out', exist_ok=True); B = 'https://data.cityofnewyork.us/resource/'
def get(u, raw=False):
    for k in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'nyc.daily.aesthetic data video'}), timeout=180).read(); return b if raw else json.loads(b)
        except Exception as e: print('retry', u[:120], e, getattr(e, 'read', lambda: b'')()[:200], flush=True); time.sleep(8)
def soda(ds, **q): return get(B + ds + '.json?' + urllib.parse.urlencode({'$' + k: v for k, v in q.items()}))
def pull(name, where, sel='created_date,latitude,longitude,borough,incident_zip,descriptor'):
    rows, o = [], 0
    while True:
        r = soda('erm2-nwe9', select=sel, where=where + ' AND latitude IS NOT NULL', order='created_date', limit=50000, offset=o)
        if not r: break
        rows += r; o += 50000
        if len(r) < 50000: break
    out = [[x['created_date'][:16], round(float(x['latitude']), 4), round(float(x['longitude']), 4), x.get('borough', '')[:2], x.get('incident_zip', ''), x.get('descriptor', '')] for x in rows]
    json.dump(out, open('out/%s.json' % name, 'w'), separators=(',', ':')); print(name, len(out), out[:1], out[-1:], flush=True)
print(soda('erm2-nwe9', select='descriptor,count(*) as n', where="complaint_type='Rodent' AND created_date>='2026-01-01'", group='descriptor', order='n DESC', limit=10))
print(soda('erm2-nwe9', select='complaint_type,descriptor,count(*) as n', where="descriptor like '%Ice Cream%' AND created_date>='2025-01-01'", group='complaint_type,descriptor', limit=10))
print(soda('erm2-nwe9', select='complaint_type,descriptor,count(*) as n', where="created_date>='2025-12-31T18:00:00' AND created_date<'2026-01-01T08:00:00'", group='complaint_type,descriptor', order='n DESC', limit=25))
pull('rats', "complaint_type='Rodent' AND descriptor='Rat Sighting' AND created_date>='2026-01-01'")
pull('nye', "complaint_type like 'Noise%' AND created_date>='2025-12-31T18:00:00' AND created_date<'2026-01-01T08:00:00'")
pull('icecream', "descriptor like '%Ice Cream%' AND created_date>='2025-01-01'")
for n, ds in (('boro', 'gthc-hcne'), ('nta', '9nt8-h7nd')):
    b = get(B + ds + '.geojson?$limit=500', True); print(n, len(b or b'')); open('out/%s.geojson' % n, 'wb').write(b or b'')
dogs = soda('nu7n-tubp', select='upper(animalname) as name,zipcode,count(*) as n', where="animalname IS NOT NULL", group='name,zipcode', order='n DESC', limit=50000); json.dump(dogs, open('out/dogs.json', 'w')); print('dogs', len(dogs or []), (dogs or [])[:5])
for u in ('https://rrgtfsfeeds.s3.amazonaws.com/gtfs_subway.zip', 'http://web.mta.info/developers/data/nyct/subway/google_transit.zip'):
    b = get(u, True); print(u, len(b or b''))
    if b: open('out/gtfs.zip', 'wb').write(b); break
