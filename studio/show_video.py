#!/usr/bin/env python3
"""Style `show` (@the.loose.change): one episode of the 30-day story (studio/show/episodes.py) as a comic that moves.

    python studio/show_video.py SONG_DIR DAY OUT.mp4 --voices DIR [--n 312] [--frames auto --sheet OUT.png]

DIR holds the lines already spoken (<name>.json: who, text, wav, dur, heard words with times). The song runs the whole way
under it, singer out and low while they talk, and comes up in full, with its words on screen, when the band plays. The
page is build_show.py on the skit engine. --n: @close__quarters' real follower count that day."""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, soundfile as sf
import pagetake as PT, voice as VO
from show import episodes as EP
from receipt_video import sung_words

GAP = .13
SK = os.path.join(HERE, 'animkit', 'skills'); BUILD = {'comic': os.path.join(SK, 'sims', 'build_show.py'), 'clay': os.path.join(SK, 'clay', 'build_clay.py')}
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def phrases(text, heard, t0, dur):
    """The words as written, on the times they were heard: two to four at a time, a new phrase at every stop."""
    ws = text.split(); W = VO.proportional(text, dur) if len(heard) != len(ws) else [(w, h[1], h[2]) for w, h in zip(ws, heard)]
    out, cur = [], []
    for i, (w, a, b) in enumerate(W):
        cur.append((w, a, b))
        if w[-1] in '.,?!' or len(cur) == 4 or len(' '.join(x[0] for x in cur)) > 15 or i == len(W) - 1: out.append(cur); cur = []
    rows = [dict(text=' '.join(x[0] for x in c).rstrip('.,'), t0=round(t0 + c[0][1], 3)) for c in out]
    for r, q in zip(rows, rows[1:]): r['t1'] = q['t0']
    rows[-1]['t1'] = round(t0 + dur + .12, 3); rows[0]['t0'] = round(t0, 3)
    return rows


def main():
    look = arg('--look', 'clay')
    song_dir, day, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); ep = EP.E[day]; n = int(arg('--n', '312')); vdir = arg('--voices')
    V = json.load(open([os.path.join(vdir, f) for f in sorted(os.listdir(vdir)) if f.endswith('.json')][0])); V = {v['text']: v for v in V}
    M = {m['id']: m for m in json.load(open(os.path.join(HERE, 'punchlines.json'), encoding='utf-8'))['moments']}; fill = lambda s: s.replace('{n}', format(n, ','))
    t, shots, lines, stamps, vt, wavs, hit, sung, send, voteT, vote, song0 = 0.0, [], [], [], [], [], None, [], 0, None, None, 0
    for L in ep['lines']:
        if L[0] == 'song':
            ms = [M[i] for i in L[1]]; hit = t; song0 = ms[0]['hit'] - t; send = ms[-1]['t_end'] + .15 - song0
            shots.append(dict(t0=round(t, 3), t1=round(send, 3), cam='sing', text='', by=L[2], red='sing' if L[2] == 'red' else 'play', blue='sing' if L[2] == 'blue' else 'play'))
            for m in ms:
                row = []
                for w, a in sung_words(song_dir, m):
                    if row and (len(' '.join(x for x, _ in row)) + 1 + len(w) > 22 or len(row) == 5): sung.append(row); row = []
                    row.append([w.strip(',.;:"'), round(a - song0, 3)])
                if row: sung.append(row)
            who_sings = L[2]; t = send + .1; continue
        who, text, cam, red, blue, x = L; v = V[text]; y, sr = sf.read(os.path.join(vdir, v['wav'])); y = y if y.ndim == 1 else y.mean(1); d = len(y) / sr
        end = t + d + (.02 if x.get('tight') else GAP) + x.get('hold', 0); k = int(sr / 30); e = np.array([np.sqrt((y[i:i + k] ** 2).mean()) for i in range(0, len(y), k)]); e = e / (np.percentile(e, 95) + 1e-6)
        ph = phrases(text, v['heard'], t, d); lines.append(dict(who=who, t0=round(t, 3), t1=round(t + d, 3), env=[round(float(q), 2) for q in e], phrases=ph)); wavs.append((os.path.join(vdir, v['wav']), t, d))
        s = dict(t0=round(t, 3), t1=round(end, 3), cam=cam, text='', by=who, red=red, blue=blue)
        if 'prop' in x: s['prop'] = fill(x['prop'])
        if 'wear' in x: s['wear'] = x['wear'].split(':')
        shots.append(s)
        if 'stamp' in x: stamps.append(dict(text=fill(x['stamp'][0]), color=x['stamp'][1], t0=round(t + min(.35, d * .3), 3), t1=round(end, 3)))
        if 'vote' in x: vote = x['vote']; at = [p['t0'] for p in ph if p['text'].startswith(('A', 'Or B', 'the b'))]; voteT = [at[0], next(p['t0'] for p in ph if 'B' in p['text']), round(t + d, 3)]
        t = end
    song = PT.song_of(song_dir); dur = round(t, 3); beats = [round(b - song0, 3) for b in song['beat_times'] if 0 <= b - song0 < dur + 1]
    sp = dict(scenes=[dict(name='garage', t0=0, t1=dur)], beats=beats, shots=shots, sung=sung, sungEnd=send, hit=hit or 0, who=who_sings, dur=dur, title=song['title'], room='yellow', seed=7, credit='♪ %s / close quarters' % song['title'].lower(),
              show=dict(day=day, left=EP.DAYS + 1 - day, n=n, goal=EP.GOAL, lines=lines, stamps=stamps, vote=vote, voteT=voteT), scale=float(os.environ.get('CQ_TAKE_SCALE', '.75')))
    tmp = tempfile.mkdtemp(prefix='show-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json'); sp['out'] = vid; json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    print('show: day %d, %.1f s, the band at %.1f-%.1f' % (day, dur, hit or 0, send), flush=True)
    if '--frames' in sys.argv:
        a = arg('--frames'); times = [.02] + [(s['t0'] * .35 + s['t1'] * .65) for s in shots] if a == 'auto' else [float(q) for q in a.split(',')]
        rr = subprocess.run([sys.executable, BUILD[look], sj, '--snap', ','.join('%.3f' % q for q in times)], env=PT.chrome_env(), capture_output=True, text=True); print(rr.stdout[-400:], rr.stderr[-1500:]); snaps = sj[:-5] + '.snaps'
        files = sorted(os.path.join(snaps, f) for f in os.listdir(snaps) if f.endswith('.png')) if os.path.isdir(snaps) else []
        if files: PT.OT.sheet(files, [os.path.basename(f).split('-at-')[-1][:-4] for f in files], arg('--sheet', out[:-4] + '.png'))
        return
    rr = subprocess.run([sys.executable, BUILD[look], sj], env=PT.chrome_env(), capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('show scene failed:\n%s%s' % (rr.stdout[-2000:], rr.stderr[-2000:]))
    if look == 'clay' and hit:                    # while the band plays the show turns into a comic: that stretch comes from the other page
        off = lambda v: round(v - hit, 3); one = [dict(s, t0=0.0, t1=off(send)) for s in shots if s['cam'] == 'sing']; cj, cv = os.path.join(tmp, 'c.json'), os.path.join(tmp, 'c.mp4')
        json.dump(dict(sp, out=cv, shots=one, hit=0.0, sung=[[[w, off(a)] for w, a in row] for row in sung], sungEnd=off(send), beats=[off(b) for b in beats if b >= hit - .01], dur=off(send), scenes=[dict(name='garage', t0=0, t1=off(send))], show=dict(sp['show'], lines=[], stamps=[], voteT=None)), open(cj, 'w'), ensure_ascii=False)
        rr = subprocess.run([sys.executable, BUILD['comic'], cj], env=PT.chrome_env(), capture_output=True, text=True); joined = os.path.join(tmp, 'j.mp4')
        if not os.path.exists(cv): sys.exit('the comic part failed:\n%s%s' % (rr.stdout[-2000:], rr.stderr[-2000:]))
        a, b = round(hit * 30), round(send * 30)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', cv, '-filter_complex', "[0:v]fps=30,split[x][y];[x]trim=end_frame=%d,setpts=PTS-STARTPTS[p];[1:v]fps=30,trim=end_frame=%d,tpad=stop_mode=clone:stop=3,trim=end_frame=%d,setpts=PTS-STARTPTS[q];[y]trim=start_frame=%d,setpts=PTS-STARTPTS[r];[p][q][r]concat=n=3:v=1[v]" % (a, b - a, b - a, b), '-map', '[v]', '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', joined], check=True); vid = joined
    clip, mix = os.path.join(tmp, 's.wav'), os.path.join(tmp, 'm.m4a')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % song0, '-t', '%.3f' % dur, '-i', PT.master_of(song_dir), '-af', 'afade=t=out:st=%.2f:d=0.7' % (dur - .7), clip], check=True)
    talk = [(0.0, hit - .12), (send, dur)] if hit else [(0.0, dur)]
    r = subprocess.run(VO.mix_cmd(clip, wavs, mix, -15.0, VO.stems_of(song_dir), song0, mute=talk, duck=talk), capture_output=True, text=True)
    if r.returncode: sys.exit('mix failed: ' + r.stderr[-600:])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', mix, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out], check=True)
    json.dump(dict(knobs=dict(day=day), plan=dict(t0=round(song0, 3), t1=round(song0 + dur, 3), n=n)), open(out[:-4] + '.json', 'w')); shutil.rmtree(tmp, ignore_errors=True); print('done', out)


if __name__ == '__main__':
    main()
