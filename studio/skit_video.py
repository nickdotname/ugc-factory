#!/usr/bin/env python3
"""Style `skit` (the Loose Change, 2026-12-21, paused until Dylan has seen the sample): a ten-second cartoon with the hat
duo in a practice room. Someone has a problem on frame 0, a hard cut to the other one's face by about two seconds, a
caption colour each (red hat red, blue hat blue), and the song answers: the sung line is the punchline, big, word by
word, then one more dry line. The shape is what the band reels that travel have in common (scout notes, 2026-12-21);
the jokes, the characters and the comic-ink look are ours.

    python studio/skit_video.py SONG_DIR SEED OUT.mp4
    python studio/skit_video.py SONG_DIR SEED X --frames auto --sheet OUT.png

Scripts: studio/skits.py, on studio/punchlines.json's measured moments. Cuts land on beats, the answer on the line's
first attack. Knobs: moment (SUBJECT, chosen by nightly.py), script, room (the wall's colour). Vocals in. Exits 3 when
the song has no skit."""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K
import skits as S
from receipt_video import sung_words

READ = (0.95, 0.17)                               # seconds a caption stays: a base, and per word
AFTER = 1.7                                       # the last dry line
ROOMS = ['mint', 'pink', 'sky', 'yellow']
BUILDER = os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_skit.py')


def moments(slug=None):
    with open(os.path.join(HERE, 'punchlines.json'), encoding='utf-8') as f: ms = json.load(f)['moments']
    return [m for m in ms if m['id'] in S.SKITS and (slug is None or m['slug'] == slug)]


def shot(b, t0, t1):
    """One beat of the script as the page wants it: the sixth thing in a beat is what is shown or worn."""
    x = b[5] if len(b) > 5 else {}
    return dict(t0=t0, t1=t1, cam=b[0], text=b[1], by=b[2], red=b[3], blue=b[4], **({'prop': x['prop']} if 'prop' in x else {}),
                **({'wear': x['wear'].split(':')[::-1]} if 'wear' in x else {}))


def plan(m, sk, beats):
    """The shots, in the video's own seconds. The captions before the line are laid back from its first attack, each cut
    on a beat of the song (beats, in song time), each long enough to read."""
    spb = beats[1] - beats[0] if len(beats) > 1 else 0.5
    cuts = [m['hit']]
    for b in reversed(sk['before']):
        need = READ[0] + READ[1] * len(b[1].split()); t = cuts[0] - need
        on = [x for x in beats if x <= t + 0.02]
        cuts.insert(0, max(on) if on and t - max(on) < spb else t)
    t0 = max(0.0, cuts[0]); at = lambda x: round(x - t0, 3)
    shots = [shot(b, at(max(t0, a)), at(b_)) for a, b_, b in zip(cuts, cuts[1:], sk['before'])]
    end = m['t_end'] + 0.12
    shots.append(dict(t0=at(m['hit']), t1=at(end), cam='sing', text='', by=sk['who'], red='sing' if sk['who'] == 'red' else 'freeze', blue='sing' if sk['who'] == 'blue' else 'freeze'))
    for b in sk['after']:
        shots.append(shot(b, at(end), at(end + AFTER))); end += AFTER
    return dict(t0=round(t0, 3), hit=at(m['hit']), sung_end=at(m['t_end'] + 0.12), dur=at(end), shots=shots)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); slug = os.path.basename(os.path.normpath(song_dir))
    ms = moments(slug)
    if not ms: print('skip: no skit for %s' % slug); sys.exit(3)
    r = random.Random(seed * 7919 + 83)
    mid = K.pick('moment', [m['id'] for m in ms], r); m = next(x for x in ms if x['id'] == mid)
    ids = ['%s#%d' % (mid, i + 1) for i in range(len(S.SKITS[mid]))]
    sk = S.SKITS[mid][int(K.pick('script', ids, r).rsplit('#', 1)[1]) - 1]; room = K.pick('room', ROOMS, r)
    import pagetake as PT
    song = PT.song_of(song_dir); beats = [b for b in song.get('beat_times') or [] if b >= m['hit'] - 14]
    p = plan(m, sk, beats); words = [[w.strip(',.;:"'), round(t - p['t0'], 3)] for w, t in sung_words(song_dir, m)]
    rows = []                                      # four or five words to a screen, on two rows
    for w, t in words:
        if rows and len(' '.join(x for x, _ in rows[-1])) + 1 + len(w) <= 22 and len(rows[-1]) < 5: rows[-1].append([w, t])
        else: rows.append([[w, t]])
    if len(rows) > 1 and len(rows[-1]) == 1: last = rows.pop(); rows[-1] += last                   # never one word left on a screen of its own
    sp = dict(scenes=[dict(name='garage', t0=0, t1=p['dur'])], beats=[round(b - p['t0'], 3) for b in beats if b - p['t0'] < p['dur'] + 1], shots=p['shots'], sung=rows, sungEnd=p['sung_end'], hit=p['hit'], who=sk['who'],
              dur=p['dur'], title=song['title'], room=room, seed=seed, set=sk.get('set', ''), credit='♪ %s / %s' % (song['title'].lower(), song.get('artist', 'Close Quarters').lower()))
    if os.environ.get('CQ_TAKE_SCALE'): sp['scale'] = float(os.environ['CQ_TAKE_SCALE'])
    tmp = tempfile.mkdtemp(prefix='skit-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json'); sp['out'] = vid
    with open(sj, 'w') as f: json.dump(sp, f, ensure_ascii=False)
    print('skit:', mid, '| %.1f s, the line at %.2f' % (p['dur'], p['hit']), [(s['cam'], s['text'], s['t0']) for s in p['shots']], flush=True)
    if '--frames' in sys.argv:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        times = [0.0] + [(s['t0'] + s['t1']) / 2 for s in p['shots']] if ts == 'auto' else [float(x) for x in ts.split(',')]
        rr = subprocess.run([sys.executable, BUILDER, sj, '--snap', ','.join('%g' % x for x in times)], env=PT.chrome_env(), capture_output=True, text=True)
        print(rr.stdout[-600:], rr.stderr[-1500:]); snaps = sj[:-5] + '.snaps'
        files = sorted(os.path.join(snaps, f) for f in os.listdir(snaps) if f.endswith('.png')) if os.path.isdir(snaps) else []
        if '--sheet' in sys.argv and files: PT.OT.sheet(files, [os.path.basename(f).split('-at-')[-1][:-4] for f in files], sys.argv[sys.argv.index('--sheet') + 1])
        return
    rr = subprocess.run([sys.executable, BUILDER, sj], env=PT.chrome_env(), capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('skit scene failed:\n%s%s' % (rr.stdout[-2000:], rr.stderr[-2000:]))
    PT.mux(vid, song_dir, p['t0'], p['dur'], out)
    with open(out[:-4] + '.json', 'w') as f:
        json.dump(dict(K.record(), plan=dict(t0=p['t0'], t1=round(p['t0'] + p['dur'], 3), hit=m['hit'], moment=mid, line=m['line'], explicit=bool(m.get('explicit')))), f, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, K.record()['knobs'], '%.1f s' % p['dur'])


if __name__ == '__main__':
    main()
