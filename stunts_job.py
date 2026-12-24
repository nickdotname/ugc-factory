import sys, os, subprocess, urllib.parse, concurrent.futures as cf
sys.path.insert(0, 'studio')
import footage as F
out = sys.argv[1]
SRC = {'steamboat': ('steamboat_bill_ipod', 2700, 1400), 'general': ('the_general_ipod', 4500, 1816), 'safety': ('safety-last-1923-silent-film-noir-comedy-short', 0, 681), 'safety2': ('harold-lloyd-safety-last-1922', 2700, 1714),
       'oneweek': ('one_week_1920', 0, 1337), 'cops': ('Cops', 0, 1085), 'hospitality': ('OurHospitalityBusterKeatonsilent', 3000, 1520), 'sherlock': ('sherlockjr1924_201909', 1300, 1374), 'neverweaken': ('NeverWeaken', 0, 1684), 'girlshy': ('harold-lloyd-girl-shy-1924', 3100, 1489)}
def one(k):
    ident, a, n = SRC[k]
    fs = [f for f in F._open('https://archive.org/metadata/' + ident)['files'] if f['name'].lower().endswith(('.mp4', '.mpeg', '.mpg', '.avi', '.mov'))]
    fs.sort(key=lambda f: (f['name'].lower().endswith('.mp4'), int(f.get('size') or 0)), reverse=True)
    u = 'https://archive.org/download/%s/%s' % (ident, urllib.parse.quote(fs[0]['name']))
    p = '%s/%s.mp4' % (out, k)
    for t in range(3):
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(a), '-i', u, '-t', str(n), '-an', '-vf', 'fps=1,scale=192:144', '-g', '10', '-c:v', 'libx264', '-crf', '30', p], capture_output=True, text=True, timeout=1500)
        if os.path.exists(p) and os.path.getsize(p) > 50000: break
    return k, u, r.stderr[-200:], os.path.exists(p) and os.path.getsize(p)
with cf.ThreadPoolExecutor(4) as ex:
    with open(out + '/log.txt', 'w') as fh:
        for f in [ex.submit(one, k) for k in SRC]:
            try: s = str(f.result())
            except Exception as e: s = 'ERR ' + str(e)[:300]
            print(s, flush=True); fh.write(s + '\n')
