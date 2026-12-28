#!/usr/bin/env python3
"""Style `quest` (@retro.vibes.arcade): one episode of STUCK IN LEVEL ONE, the show inside a 1998 console game (studio/quest/episodes.py).

    python studio/quest_video.py DAY OUT.mp4 [--voices DIR] [--frames auto|dense|1.2,3 --sheet OUT.png]

DIR (default studio/quest/voice/day<DAY>) holds the reading (studio/quest/read.py). The episode's song runs the whole way under it, singer
out and low while she talks, and comes up in full when the two play it. The page: studio/animkit/skills/quest (quest.js = the cast, the
HUD and the text box; <level>.js = the level and its shots) on the console kit of skills/worlds."""
import json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagetake as PT
from quest import episodes as EP
from show_video import KEY, on_words, phrase_rows

BUILD = os.path.join(HERE, 'animkit', 'skills', 'quest', 'build.py')
YEAR, SAID = '1998', 'nineteen ninety-eight'
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
spoken = lambda line: line.replace(YEAR, SAID)


def script(day):
    """The paragraphs as they are read."""
    return [[spoken(l) for l, _ in p] for p in EP.E[day]['script'] if p[0] != 'song']


def years(W):
    """The year is said as three words and written as one."""
    out, i = [], 0
    while i < len(W):
        if [KEY(w[0]) for w in W[i:i + 3]] == ['nineteen', 'ninety', 'eight']: out.append((YEAR + W[i + 2][0][5:], W[i][1], W[i + 2][2])); i += 3
        else: out.append(W[i]); i += 1
    return out


def layout(ep, V, moment, read):
    """The episode on its clock: shots, words, sounds. V: {lines: reading}; read(wav) -> (samples, rate); moment: the song's line."""
    import numpy as np
    t, shots, rows, wavs, fx, votes, lives, hit, send = 0.0, [], [], [], [], {}, [[-1, ep['lives']]], None, None
    for p in ep['script']:
        song = p[0] == 'song'
        if song:
            hit = t; d = moment['t_end'] - moment['hit'] + 1.15; send = t + d
            parts = [('', p[2], [(w, round(t + a - moment['hit'], 3), 0) for w, a in moment['words']], t, t + d)]
        else:
            L = [spoken(l) for l, _ in p]; v = V[tuple(L)]; y, sr = read(v['wav']); y = y if y.ndim == 1 else y.mean(1); T = on_words(L, v['heard'], len(y) / sr); parts = []; at = t
            for k, ((_l, x), W) in enumerate(zip(p, T)):              # the reading stays whole; it is opened up only where a line asks for a silence
                a = 0.0 if k == 0 else (T[k - 1][-1][2] + W[0][1]) / 2; b = len(y) / sr if k == len(T) - 1 else (W[-1][2] + T[k + 1][0][1]) / 2; q = int(.006 * sr); piece = y[int(a * sr):int(b * sr)].copy(); piece[:q] *= np.linspace(0, 1, q); piece[-q:] *= np.linspace(1, 0, q)
                d = len(piece) / sr; end = at + d + x.get('hold', 0) + (.13 if k == len(T) - 1 else 0); ws = years([(w, round(at + m - a, 3), round(at + n - a, 3)) for w, m, n in W]); wavs.append((piece, sr, at, d)); rows += [dict(r, talk=round(at + d, 3)) for r in phrase_rows(ws, end)]; parts.append((L[k], x, ws, at, end)); at = end
        for _l, x, W, a, b in parts:
            def when(c, W=W, a=a):
                if not isinstance(c, str): return a + c
                hits = [w[1] for w in W if KEY(w[0]) == KEY(c)]
                if not hits: raise ValueError('nobody says %r in %r' % (c, _l))
                return hits[0]
            s = dict(at=x['at'], t0=round(a, 3), t1=round(b, 3), cues=[round(when(c), 3) for c in x.get('cues', [])])
            if 'stamp' in x: s['stamp'] = [x['stamp'][0], 0.0 if x['stamp'][1] == 0 else round(when(x['stamp'][1]) - .04, 3)]
            if 'life' in x: lives.append([s['cues'][0], x['life']])
            if 'vote' in x: votes[x['vote']] = round(a + .08, 3)
            fx += [(n, round(max(0, when(c)), 3), g) for n, c, g in x.get('fx', [])]; shots.append(s)
        t = parts[-1][4]
    return dict(shots=shots, rows=rows, wavs=wavs, fx=fx, votes=votes, lives=lives, hit=hit, send=send, dur=round(t, 3))


def main():
    import soundfile as sf
    day, out = int(sys.argv[1]), os.path.abspath(sys.argv[2]); ep = EP.E[day]; vdir = arg('--voices', os.path.join(HERE, 'quest', 'voice', 'day%d' % day)); song_dir = os.path.join(HERE, 'songs', ep['song'])
    from receipt_video import sung_words
    with open(os.path.join(vdir, 'read.json')) as f: V = {tuple(v['lines']): v for v in json.load(f)}
    with open(os.path.join(HERE, 'punchlines.json'), encoding='utf-8') as f: M = {m['id']: m for m in json.load(f)['moments']}
    m = M[next(p[1] for p in ep['script'] if p[0] == 'song')]; m = dict(m, words=[(w.strip(',.;:"'), a) for w, a in sung_words(song_dir, m)])
    P = layout(ep, V, m, lambda w: sf.read(os.path.join(vdir, w))); song = PT.song_of(song_dir); song0 = m['hit'] - P['hit']; dur = P['dur']; tmp = tempfile.mkdtemp(prefix='quest-')
    sp = dict(level=ep['level'], day=day, levels=EP.LEVELS, title=ep['title'], shots=P['shots'], rows=P['rows'], lives=P['lives'], sung=[[w, round(a - song0, 3)] for w, a in m['words']], hit=P['hit'], send=round(P['send'], 3), vote=list(ep['vote']), voteT=[P['votes']['A'], P['votes']['B']],
              bill=round(ep['minutes'] * EP.RATE, 2), minutes=ep['minutes'], rate=EP.RATE, credit='\u266a %s / close quarters' % song['title'].lower(), beats=[round(b - song0, 3) for b in song['beat_times'] if -4 <= b - song0 < dur + 3], dur=dur, seed=7)
    vid, sj = os.path.join(tmp, 'v.mp4'), os.path.join(tmp, 'v.json'); sp['out'] = vid
    with open(sj, 'w') as f: json.dump(sp, f, ensure_ascii=False)
    print('quest: day %d, %.1f s, the song at %.1f-%.1f' % (day, dur, P['hit'], P['send']), flush=True)
    if '--frames' in sys.argv:
        a = arg('--frames'); D = (.12, .5, .88) if a == 'dense' else (.7,); times = [.02] + [s['t0'] + (s['t1'] - s['t0']) * k for s in P['shots'] for k in D] if a in ('auto', 'dense') else [float(q) for q in a.split(',')]
        rr = subprocess.run([sys.executable, BUILD, sj, '--snap', ','.join('%.3f' % q for q in times)], env=PT.chrome_env(), capture_output=True, text=True); print(rr.stdout[-600:], rr.stderr[-1500:]); snaps = sj[:-5] + '.snaps'
        files = sorted(os.path.join(snaps, f) for f in os.listdir(snaps) if f.endswith('.png')) if os.path.isdir(snaps) else []
        if files: PT.OT.sheet(files, [os.path.basename(f).split('-at-')[-1][:-4] for f in files], arg('--sheet', out[:-4] + '.png'))
        shutil.rmtree(tmp, ignore_errors=True); return
    rr = subprocess.run([sys.executable, BUILD, sj], env=PT.chrome_env(), capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('quest scene failed:\n%s%s' % (rr.stdout[-2000:], rr.stderr[-2000:]))
    import sfx, voice as VO
    wavs = []
    for i, (y, sr, at, d) in enumerate(P['wavs']): f = os.path.join(tmp, '%02d.wav' % i); sf.write(f, y, sr); wavs.append((f, at, d))
    clip, mix = os.path.join(tmp, 's.wav'), os.path.join(tmp, 'm.m4a'); talk = [(0.0, P['hit'] - .1), (P['send'], dur)]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % song0, '-t', '%.3f' % dur, '-i', PT.master_of(song_dir), '-af', 'afade=t=out:st=%.2f:d=0.6' % (dur - .6), clip], check=True)
    r = subprocess.run(VO.mix_cmd(clip, wavs, mix, -15.0, VO.stems_of(song_dir), song0, mute=talk, duck=talk), capture_output=True, text=True)
    if r.returncode: sys.exit('mix failed: ' + r.stderr[-600:])
    a = sfx.master(sfx.lay(mix, sfx.track(P['fx'], dur, os.path.join(tmp, 'fx.wav')), os.path.join(tmp, 'laid.wav'), db=-13), os.path.join(tmp, 'a.m4a'), lufs=-13)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', a, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-af', 'alimiter=limit=0.75:attack=3:release=60:level=disabled', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(knobs=dict(day=day), plan=dict(t0=round(song0, 3), t1=round(song0 + dur, 3))), f)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out)


if __name__ == '__main__': main()
