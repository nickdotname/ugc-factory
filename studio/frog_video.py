#!/usr/bin/env python3
"""retro.vibes.arcade `frog` (2026-12-27): THE FROG GAME, a numbered story in the world of `jump`. A frog, a fly, and a game that loses a piece every
level because he keeps eating what the fly sits on: the JUMP button, then PAUSE, then the score, then the floor (studio/frog/episodes.py).

    python studio/frog_video.py EPISODE OUT.mp4 [--frames 0,2.5 --sheet X.png]

The page is `jump`'s own (studio/animkit/skills/jump/jump.html) with frog.js (the cast) and frog<N>.js (the episode) put into it. An episode has one
song and one place in it, chosen by hand: he eats on the beat where the song drops. Booked by hand, one time each: not a nightly style."""
import os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagetake as PT
from frog.episodes import E
BUILD = os.path.join(HERE, 'animkit', 'skills', 'jump', 'build_jump.py')


def plan(song, ep):
    """The episode's clock: beat 0 is the downbeat nearest ep['from']; the story is written in beats."""
    b = song['beat_times']; dn = song.get('downbeats') or song.get('downbeat_times') or b[::4]; a = min(dn, key=lambda x: abs(x - ep['from'])); b = [x - a for x in b if x >= a - 1e-3]; n = ep['beats']
    at = lambda q: b[int(q)] + (q % 1) * (b[int(q) + 1] - b[int(q)]); hs = [0] + [10 ** k for k in range(8)]
    jumps = [dict(t0=at(u), t1=at(v), h0=hs[k], h1=hs[k + 1], hold=round((at(u + w) - at(u)) / (at(v) - at(u)), 4)) for k, (u, v, w) in enumerate(ep['jumps'])]
    return a, at, dict(jumps=jumps, pop=at(ep['pop']), fall=at(ep['fall']), land=at(ep['land']), dur=round(at(n), 3), B=[round(x, 4) for x in b[:int(n) + 6]], beats=[round(x, 3) for x in b[:int(n) + 4]])


def main():
    n, out = int(sys.argv[1]), os.path.abspath(sys.argv[2]); ep = E[n]; song_dir = os.path.join(HERE, 'songs', ep['song']); song = PT.song_of(song_dir); a, at, sp = plan(song, ep)
    sp.update(episode='frog%d' % n, hero='frog', light=ep['light'], start=ep['start'], beyond='levels', line='', say=ep['say'], title=song['title'], seed=ep['seed'])
    p = dict(scenes=[dict(name='frog%d' % n, t0=0, t1=sp['dur'])], start=a, dur=sp['dur'], beats=sp['beats'])
    if '--beats' in sys.argv: sys.argv += ['--frames', ','.join('%.3f' % at(float(q)) for q in sys.argv[sys.argv.index('--beats') + 1].split(','))]
    if not PT.run_html('frog', BUILD, sp, p, song_dir, out, dict(what='level %d' % n)): return
    import sfx                                                 # the game's own sounds, quiet, under the whole master
    tmp = tempfile.mkdtemp(prefix='frog-'); wav, av = os.path.join(tmp, 'song.wav'), os.path.join(tmp, 'o.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-vn', wav], check=True)
    m = sfx.master(sfx.lay(wav, sfx.track([(k, max(0, at(q)), g) for k, q, g in ep['fx']], sp['dur'], os.path.join(tmp, 'fx.wav')), os.path.join(tmp, 'laid.wav'), db=-13), os.path.join(tmp, 'a.m4a'), lufs=-12)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-i', m, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', av], check=True); shutil.move(av, out); shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__': main()
