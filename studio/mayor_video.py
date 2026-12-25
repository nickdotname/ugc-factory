#!/usr/bin/env python3
"""@what.if.town, "the comments are the mayor" (style `mayor`, 2026-12-24): a series where the top comment is the next day's law.

    python studio/mayor_video.py SONG_DIR SEED OUT.mp4                      CQ_KNOBS='{"story":"ep1"}' picks the day
    python studio/mayor_video.py SONG_DIR SEED X --frames auto|1,5,9        stills (the kept read gives the real times)
    python studio/mayor_video.py laws [float,lava]                          every law, or these, on one street: a still each

The days: studio/mayor_days.py (data). The town, the laws and the shots: animkit/skills/blox/mayor_kit.js, on the town-law page (law.html).
Timing, sound and the frame capture are townlaw_video.py's. How to make the next day: docs/brain/playbooks/mayor-day.md."""
import json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import mayor_days as D
import townlaw_video as T

READS = os.path.join(HERE, 'mayor_reads')


def lines(name):
    """A kept read, line by line: [(start, end, [(word, from, to)])] in seconds of its mp3. The [directions] were never spoken: a line is cut from
    its first letter, and its words are timed from there."""
    j = json.load(open(os.path.join(READS, name + '.json'), encoding='utf-8')); a = j['alignment']; ch, t0, t1 = a['characters'], a['character_start_times_seconds'], a['character_end_times_seconds']; out = []
    for s in j['segments']:
        i, k = s['character_start_index'], s['character_end_index']; text = ''.join(ch[i:k]); quiet = {n for m in re.finditer(r'\[[^\]]*\]', text) for n in range(*m.span())}; ws, cur = [], None
        for n, c in enumerate(text):
            if n in quiet or c.isspace(): cur = None; continue
            if cur is None: cur = [c, t0[i + n], t1[i + n]]; ws.append(cur)
            else: cur[0] += c; cur[2] = t1[i + n]
        a0 = max(s['start_time_seconds'], ws[0][1] - .04); out.append((a0, s['end_time_seconds'], [(w, p - a0, q - a0) for w, p, q in ws]))
    return out


def reader(st):
    """speak() for a day whose read is kept in the repo: hands out its lines in order. None when the day has none (then voice.book reads it)."""
    name = st.get('read')
    if not name: return None
    todo = iter(lines(name)); src = os.path.join(READS, name + '.mp3')

    def speak(text, voice=None, speed=1.0, out_wav=None):
        a, b, ws = next(todo); want = T.BV.clean(text).split()
        if [re.sub(r'\W', '', w).lower() for w in want] != [re.sub(r'\W', '', w[0]).lower() for w in ws]: raise SystemExit('mayor: the read says %r, the day says %r' % (' '.join(w[0] for w in ws), text))
        d = b - a; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % a, '-t', '%.3f' % d, '-i', src, '-af', 'afade=t=in:d=0.01,afade=t=out:st=%.3f:d=0.02' % (d - .02), '-ac', '1', '-ar', '24000', out_wav], check=True)
        return out_wav, d, ws
    return speak


def extra(st, sp):
    sp.update(mayor=st['mayor'], strikes=st['strikes'])


def laws(names):
    """A still of the same street under every law: what a comment can ask for today."""
    tmp = tempfile.mkdtemp(prefix='mayor-laws-'); who = [['bus', 2.0, -1.7, 1.2], ['dogwalk', -3.6, 6.2, 1.2], ['gran', 2.8, 7.4, -.8], ['cone', .2, 8.6, 1.0], ['robbery', 1.6, -5.8, 1.2], ['hen', -2.6, 1.8, -.4], ['pigeons', 2.4, 10.2, .4, {'n': 4}], ['man', -1.6, 3.4, -.8, {'n': 'c5'}], ['jogger', 4.4, 4.0, -1.0]]
    cam = [[.8, 5.6, 21], [.6, 5.4, 20], [0, 3.6, 0], [0, 3.6, 0], 46]; n = len(names); ts = []
    # one law a page: noon is the same second for all of a film
    for k in names:
        sp = dict(shots=[dict(do='street', law=k, at='noon', cam=cam, who=who, t0=0, t1=9)], words=[], cards=[dict(t0=0, t1=9, lines=['*' + k.upper()])], hud=[], dur=9, quiet=[1.0], strikes=[], seed=1, scale=.6, credit='', mayor=dict(no='Nº 2', law_text='x', next='Nº 3'), drums=[(i * .4387 + 1, 'ks'[i % 2], 1.0) for i in range(18)], per=.4387)
        sj = os.path.join(tmp, k + '.json'); json.dump(sp, open(sj, 'w')); r = subprocess.run([sys.executable, os.path.join(HERE, 'animkit', 'skills', 'blox', 'build_law.py'), sj, '--folder'], capture_output=True, text=True)
        if r.returncode: sys.exit(r.stdout + r.stderr)
        r = subprocess.run(['node', os.path.join(HERE, 'animkit', 'kit', 'shoot.mjs'), r.stdout.strip().splitlines()[-1], os.path.join(tmp, k), '--at', '3.6'], capture_output=True, text=True)
        if r.returncode: sys.exit(k + ': ' + r.stderr[-1500:])
        ts.append(os.path.join(tmp, k, os.listdir(os.path.join(tmp, k))[0])); print(k, ts[-1], flush=True)
    return ts


if __name__ == '__main__':
    if sys.argv[1:2] == ['laws']: laws(sys.argv[2].split(',') if len(sys.argv) > 2 else list(D.LAWS))
    else: T.main(D.STORIES, 'mayor', reader, extra)
