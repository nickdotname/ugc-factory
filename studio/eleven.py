#!/usr/bin/env python3
"""ElevenLabs, paid once: read(text, voice, mood) -> (wav, seconds, [(word, start, end)]).

Every read is kept for good on the repo's `voice-cache` branch (and in ~/.cache/cq-voices), under a key made of the text, the
voice, the model and the settings, so the same words in the same voice are never bought twice. The branch is also the ledger:
a file is reads/<UTC day>/<page>.<key>.<credits>.json, so its listing alone says what tonight has cost.

Before each paid read the account's own counter is asked (never past cast.MONTH, nor the plan's limit), then the ledger (never
past cast.NIGHT a day, nor the page's own `night`), and a page that is not the show leaves the show's share for every day until
the reset. If any of that cannot be checked, nothing is bought. Whatever stops a read is raised as Unavailable; studio/voice.py
turns that into the free voice for the whole video, so a night never dies of it and a video never changes voice half way.

The key is read from ELEVENLABS_API_KEY (a GitHub secret, runners only) and appears in no message."""
import base64, hashlib, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cast

API = 'https://api.elevenlabs.io'
BRANCH = 'voice-cache'
LOCAL = os.path.expanduser(os.environ.get('CQ_VOICE_CACHE') or '~/.cache/cq-voices')
# a mood: a direction said before every line (v4 has no speed setting, but it follows one: [quickly] measured +25%), and
# settings on top of the voice's own
MOODS = {'plain': ('', {}), 'brisk': ('[quickly] ', {}), 'wry': ('[quickly, deadpan] ', {}), 'bored': ('[quickly, bored, deadpan] ', {}), 'close': ('[softly] ', {}), 'lively': ('', dict(stability=.3))}


LATE = .06                                       # ElevenLabs' word starts sit this far behind the sound (186 words of the show against a transcriber: median +0.085 s)


class Unavailable(RuntimeError):
    """No paid read: use the free voice."""


def _key(): return (os.environ.get('ELEVENLABS_API_KEY') or '').strip()


def _http(url, body=None, headers=None, method=None, timeout=60):
    """-> (json, headers). HTTPError is left to the caller."""
    r = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=dict(headers or {}, **({'Content-Type': 'application/json'} if body is not None else {})), method=method)
    with urllib.request.urlopen(r, timeout=timeout) as f: return json.loads(f.read() or b'null'), f.headers


# ---- the store: a branch of files, written through GitHub's API, so parallel jobs need no clone ---------------------------
class Store:
    def __init__(self):
        self.token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or ''; self.repo = os.environ.get('GITHUB_REPOSITORY') or ''
        self.on = bool(self.token and self.repo); self.files = None

    def api(self, path, body=None, method=None):
        return _http('https://api.github.com/repos/%s/%s' % (self.repo, path), body, {'Authorization': 'Bearer ' + self.token, 'Accept': 'application/vnd.github+json', 'User-Agent': 'cq-voices'}, method)[0]

    def list(self, fresh=False):
        """{path: blob sha} of the branch; {} when it does not exist yet."""
        if self.files is None or fresh:
            try: t = self.api('git/trees/%s?recursive=1' % BRANCH)
            except urllib.error.HTTPError as e:
                if e.code != 404: raise
                self.files = {}; return self.files
            if t.get('truncated'): raise Unavailable('the voice ledger is too long to read whole')      # a cut list would undercount
            self.files = {x['path']: x['sha'] for x in t['tree'] if x['type'] == 'blob' and x['path'].startswith('reads/')}
        return self.files

    def find(self, key):
        p = next((p for p in self.list() if p.split('.')[-3] == key), None)
        return json.loads(base64.b64decode(self.api('git/blobs/' + self.files[p])['content'])) if p else None

    def spent(self, day, page=None):
        """Credits booked on a UTC day (by one page, or by all)."""
        return sum(int(p.split('.')[-2]) for p in self.list(fresh=True) if p.startswith('reads/%s/' % day) and (page is None or p.split('/')[2].split('.')[0] == page))

    def _branch(self):
        tree = self.api('git/trees', dict(tree=[dict(path='README.md', mode='100644', type='blob', content='Every ElevenLabs reading this repo has paid for (studio/eleven.py). Never delete: a missing file is bought again.\n')]))
        c = self.api('git/commits', dict(message='voice cache', tree=tree['sha'], parents=[]))
        try: self.api('git/refs', dict(ref='refs/heads/' + BRANCH, sha=c['sha']))
        except urllib.error.HTTPError as e:
            if e.code != 422: raise                                          # 422: another job made it first

    def put(self, path, rec):
        body = dict(message='voice: ' + path.split('/')[-1], branch=BRANCH, content=base64.b64encode(json.dumps(rec).encode()).decode())
        for i in range(6):
            try: self.files = dict(self.files or {}, **{path: self.api('contents/' + path, body, 'PUT')['content']['sha']}); return True
            except urllib.error.HTTPError as e:
                if e.code == 404 and i == 0: self._branch(); continue
                if e.code == 422 and 'sha' in e.read().decode('utf8', 'replace'): return True              # already there
                time.sleep(1 + 2 * i)                                        # 409: another job committed at the same moment
            except OSError: time.sleep(1 + 2 * i)
        return False


STORE = None
def store():
    global STORE
    if STORE is None: STORE = Store()
    return STORE


# ---- the limits -----------------------------------------------------------------------------------------------------------
def account():
    """dict(used, limit, days) from ElevenLabs' own counter."""
    s, _ = _http(API + '/v1/user/subscription', headers={'xi-api-key': _key()}, timeout=30)
    return dict(used=int(s['character_count']), limit=int(s['character_limit']), days=max(0.0, ((s.get('next_character_count_reset_unix') or 0) - time.time()) / 86400))


def today(): return time.strftime('%Y-%m-%d', time.gmtime())


def cost(text, model=None): return int(-(-len(text) * cast.CREDITS[model or cast.MODEL] // 1))


def guard(page, credits):
    """Raises Unavailable unless `credits` more fit the month, the night, the page's night and the show's reserve."""
    a = account(); left = min(a['limit'], cast.MONTH) - a['used'] - credits
    if left < 0: raise Unavailable('the month is spent (%d of %d)' % (a['used'], a['limit']))
    if page != 'show' and left < cast.SHOW_DAY * a['days']: raise Unavailable('the rest of the month is the show\'s (%d left, %.0f days)' % (left + credits, a['days']))
    s = store()
    if not s.on: raise Unavailable('no ledger here (GITHUB_TOKEN, GITHUB_REPOSITORY): nothing is bought without one')
    if s.spent(today()) + credits > cast.NIGHT: raise Unavailable('tonight\'s limit is reached')
    if s.spent(today(), page) + credits > cast.PAGES.get(page, {}).get('night', 0): raise Unavailable('%s has had its share tonight' % page)
    return left


# ---- one read -------------------------------------------------------------------------------------------------------------
def settings(voice, mood='plain'):
    return dict(dict(stability=voice['stability'], similarity_boost=voice['similarity']), **MOODS[mood][1])


def script(lines, mood='plain'):
    """What is sent for one voice's lines: one text, a paragraph a line, the mood's direction before each."""
    return '\n\n'.join(MOODS[mood][0] + l for l in lines)


def key_of(text, voice, mood='plain', model=None):
    return hashlib.sha256(json.dumps([text, voice['id'], model or cast.MODEL, settings(voice, mood)], sort_keys=True).encode()).hexdigest()[:20]


def words_of(al):
    """[(word, start, end)] from ElevenLabs' character times; [tags] are directions, not words."""
    out, cur, tag = [], None, False
    for c, s, e in zip(al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']):
        if c == '[': tag = True
        if tag or c.isspace():
            if cur: out.append(cur); cur = None
            if c == ']': tag = False
            continue
        cur = [c, s, e] if cur is None else [cur[0] + c, cur[1], e]
    if cur: out.append(cur)
    return [(w, round(s, 3), round(e, 3)) for w, s, e in out if re.search(r'\w', w)]


def held(text, voice, mood='plain', model=None):
    """The kept record of this read, or None. Costs nothing."""
    k = key_of(text, voice, mood, model); p = os.path.join(LOCAL, k + '.json')
    if os.path.exists(p): return json.load(open(p))
    s = store()
    if not s.on: return None
    try: rec = s.find(k)
    except (OSError, ValueError) as exc: raise Unavailable('the voice cache cannot be read (%s): it may already hold this' % type(exc).__name__)
    if rec: os.makedirs(LOCAL, exist_ok=True); json.dump(rec, open(p, 'w'))
    return rec


def buy(text, voice, mood, page, model=None):
    model = model or cast.MODEL
    if not _key(): raise Unavailable('no ELEVENLABS_API_KEY here')
    n = cost(text, model)
    try: guard(page, n)
    except (OSError, ValueError, KeyError) as exc: raise Unavailable('the limits cannot be read (%s)' % type(exc).__name__)
    k = key_of(text, voice, mood, model)
    body = dict(text=text, model_id=model, voice_settings=settings(voice, mood), seed=int(k[:7], 16))
    for i in range(3):
        try: r, h = _http('%s/v1/text-to-speech/%s/with-timestamps?output_format=mp3_44100_128' % (API, voice['id']), body, {'xi-api-key': _key()}, timeout=180); break
        except urllib.error.HTTPError as e:                                  # refused, so not billed: only then is it asked again
            why = e.read()[:160].decode('utf8', 'replace').replace(_key(), '***')
            if e.code not in (429, 500, 502, 503) or i == 2: raise Unavailable('ElevenLabs said %d: %s' % (e.code, why))
            time.sleep(4 * (i + 1))
        except (OSError, ValueError) as exc: raise Unavailable('ElevenLabs did not answer (%s)' % type(exc).__name__)
    paid = int(float(h.get('character-cost') or n)); al = r.get('alignment') or r.get('normalized_alignment') or {}
    f = subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-ac', '1', '-c:a', 'libopus', '-b:a', '64k', '-f', 'ogg', '-'], input=base64.b64decode(r['audio_base64']), capture_output=True)
    rec = dict(text=text, voice=voice['name'], id=voice['id'], model=model, settings=settings(voice, mood), credits=paid, words=words_of(al) if al else [], audio=base64.b64encode(f.stdout).decode() if f.returncode == 0 else r['audio_base64'])
    os.makedirs(LOCAL, exist_ok=True); json.dump(rec, open(os.path.join(LOCAL, k + '.json'), 'w'))
    if not store().put('reads/%s/%s.%s.%d.json' % (today(), page, k, paid), rec): print('::warning::a paid reading could not be kept (%s, %d credits)' % (page, paid), flush=True)
    print('eleven: %s read %d characters for %d credits' % (voice['name'].split(' - ')[0], len(text), paid), flush=True)
    return rec


def samples(rec, sr):
    import numpy as np
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], input=base64.b64decode(rec['audio']), capture_output=True)
    if r.returncode or len(r.stdout) < sr: raise Unavailable('a kept reading does not play')
    return np.frombuffer(r.stdout, 'float32')


def sane(rec, sec):
    """A read whose words and sound do not belong together is not used (it stays in the cache, so it is not bought again)."""
    w = rec['words']; n = len(re.sub(r'\[[^\]]*\]', ' ', rec['text']).split())
    if not w or abs(len(w) - n) > max(1, .1 * n) or not .8 <= len(w) / max(.1, sec) <= 6 or any(b[1] < a[1] - .05 for a, b in zip(w, w[1:])): raise Unavailable('the reading came back wrong (%d words of %d in %.1f s)' % (len(w), n, sec))


def raw(text, voice, mood='plain', page='', sr=48000, model=None):
    """(samples, words) as ElevenLabs read it: from the cache, or bought."""
    rec = held(text, voice, mood, model) or buy(text, voice, mood, page, model)
    y = samples(rec, sr); sane(rec, len(y) / sr)
    return y, [(w, round(max(0.0, s - LATE), 3), e) for w, s, e in rec['words']]


# ---- pace -----------------------------------------------------------------------------------------------------------------
def tighten(y, sr, words, cap):
    """Silences between words longer than `cap` seconds are cut down to it; the word times follow."""
    import numpy as np
    if not cap or len(words) < 2: return y, words
    hop = sr // 100; e = np.sqrt(np.convolve(y ** 2, np.ones(hop) / hop, 'same')); loud = e > .012 * max(1e-6, float(np.percentile(e, 98)) / .2)
    edge = np.flatnonzero(np.diff(np.concatenate([[0], (~loud).astype('int8'), [0]]))); parts, at, cuts = [], 0, []
    for a, b in edge.reshape(-1, 2):
        if a == 0 or b >= len(y) or b - a <= cap * sr: continue
        half = int(cap * sr / 2); q = min(half, int(.004 * sr)); p = y[at:a + half].copy(); p[-q:] *= np.linspace(1, 0, q); parts.append(p); at = b - half; cuts.append((a + half, b - half))
    tail = y[at:].copy(); parts.append(tail); out = np.concatenate(parts)
    def move(t):
        s = t * sr; return round((s - sum(min(s, b) - a for a, b in cuts if s > a)) / sr, 3)
    return out, [(w, move(s), move(t)) for w, s, t in words]


def stretch(y, sr, words, tempo):
    """Faster (or slower) at the same pitch."""
    import numpy as np
    if abs(tempo - 1) < .01: return y, words
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-af', 'atempo=%.4f' % tempo, '-f', 'f32le', '-'], input=y.astype('float32').tobytes(), capture_output=True)
    if r.returncode: raise Unavailable('ffmpeg could not change the pace')
    z = np.frombuffer(r.stdout, 'float32'); k = len(z) / len(y)
    return z, [(w, round(s * k, 3), round(e * k, 3)) for w, s, e in words]


def read(text, voice, mood='plain', page='', out_wav=None, sr=48000, model=None):
    """Read `text` in a voice of the casting table -> (wav, seconds, [(word, start, end)]), at the pace the table asks for."""
    import soundfile as sf
    y, w = raw(script([text], mood), voice, mood, page, sr, model); y, w = tighten(y, sr, w, voice['cap']); y, w = stretch(y, sr, w, voice['tempo'])
    if not out_wav: fd, out_wav = tempfile.mkstemp(prefix='voice-', suffix='.wav'); os.close(fd)
    sf.write(out_wav, y, sr, subtype='PCM_16')
    return out_wav, round(len(y) / sr, 3), w


def read_lines(lines, voice, mood='plain', page='', sr=48000, model=None):
    """Several lines by one voice as ONE read (one breath, one colour: short lines read alone drift), then cut apart in the
    silence between them -> [(samples, words)], word times from each piece's own start."""
    import numpy as np
    y, w = raw(script(lines, mood), voice, mood, page, sr, model); y, w = tighten(y, sr, w, voice['cap']); y, w = stretch(y, sr, w, voice['tempo'])
    counts = [len([x for x in re.sub(r'\[[^\]]*\]', ' ', l).split() if re.search(r'\w', x)]) for l in lines]
    if sum(counts) != len(w): raise Unavailable('the lines cannot be told apart (%d words, %d timed)' % (sum(counts), len(w)))
    out, i, a = [], 0, 0
    for n in counts:
        last = i + n == len(w); b = len(y)
        if not last:                                                       # the quietest 20 ms between this line's last word and the next one's first
            u, v = int(w[i + n - 1][2] * sr), int(w[i + n][1] * sr); u, v = min(u, v), max(u, v); u = max(a + 1, u - sr // 50); v = min(len(y), max(v, u + sr // 25)); h = sr // 50
            e = [float((y[k:k + h] ** 2).mean()) for k in range(u, max(u + 1, v - h), h // 4)]; b = u + int(np.argmin(e)) * (h // 4) + h // 2
        p = y[a:b].copy(); on = np.flatnonzero(np.abs(p) > .012); s, t = (max(0, on[0] - int(.03 * sr)), min(len(p), on[-1] + int(.12 * sr))) if len(on) else (0, len(p)); p = p[s:t]; q = min(len(p) // 2, int(.005 * sr))
        if q: p[:q] *= np.linspace(0, 1, q); p[-q:] *= np.linspace(1, 0, q)
        off = (a + s) / sr; d = len(p) / sr; out.append((p, [(x, round(min(d, max(0, f - off)), 3), round(min(d, max(0, g - off)), 3)) for x, f, g in w[i:i + n]])); a = b; i += n
    return out


def on(page):
    """Is this page's paid voice switched on (cast.py `live`, or CQ_ELEVEN_PAGES=page,page for a try)?"""
    return page in cast.PAGES and (cast.PAGES[page]['live'] or page in (os.environ.get('CQ_ELEVEN_PAGES') or '').split(','))


if __name__ == '__main__':
    a = account(); print('used %(used)d of %(limit)d, %(days).0f days to the reset' % a, '| tonight', store().spent(today()) if store().on else 'no ledger here')
