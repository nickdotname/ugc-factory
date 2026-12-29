"""What the commit message asks of town2-try -> the jobs (see .github/workflows/town2_try.yml)."""
import json, os, re, urllib.request
w = os.environ['M'].split('\n')[0].split(); what, film, jobs, nums = 'none', 'sun', [], [x for x in w if re.fullmatch(r'\d+', x)]; par = 2
par = next((int(x[1:]) for x in w if re.fullmatch(r'x[123]', x)), 2)
if w and w[0] == 'voice': what = 'voice'
elif len(w) > 2 and w[0] in ('sun', 'harbour') and w[1] in ('stills', 'film', 'rest'):
    film = w[0]; what = 'stills' if w[1] == 'stills' else 'film'; H = os.path.dirname(os.path.abspath(__file__))
    if what == 'stills': f = w[2].split(','); assert all(x.isdigit() for x in f); jobs = [q for q in (','.join(f[i::par]) for i in range(par)) if q]; nums = nums[1:] if ',' not in w[2] else nums; jobs = [j + ',' if False else j for j in jobs]
    else:
        C = json.load(open(os.path.join(H, film + '.json')))['pieces']; r = [tuple(map(int, x.split('-'))) for x in w if re.fullmatch(r'\d+-\d+', x)]; C = [c for c in C if not r or any(a <= c[0] < b for a, b in r)]; have = set()
        if w[1] == 'rest':
            try: have = {x['name'] for x in json.load(urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/%s/contents/%s_film?ref=town2-out' % (os.environ['GITHUB_REPOSITORY'], film), headers={'Authorization': 'Bearer ' + os.environ['T']})))}
            except Exception: pass
        jobs = ['%d-%d' % (a, b) for a, b in C if '%s_%04d.mkv' % (film, a) not in have]
nums += ['100', '12'][len(nums):]
print('what=%s\nfilm=%s\njobs=%s\nscale=%s\nspp=%s\npar=%d' % (what, film, json.dumps(jobs), nums[0], nums[1], par))
