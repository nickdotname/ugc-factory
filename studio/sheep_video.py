#!/usr/bin/env python3
"""retro.vibes.arcade `sheep` (2026-12-28, a sample until Dylan has seen it): GET 1 SHEEP IN THE BARN, a farm game of 2001 that never existed, with one job.

    python studio/sheep_video.py OUT.mp4 [--beats 0,1.4,7.5 --sheet x.png]

A goat butts a sheep at an open barn door. Every try it comes back bigger (1, 2, 4, 9), the last one rolls up the whole yard and goes over the
sky, and on the song's drop it comes down 4,000 big: the barn is in the sheep, and the counter turns itself round. Then the wool blows off and the
goat is running again, so it ends on the picture it began with. 44 beats, 21.6 s, Talk from its first beat (1.351 s); the drop is beat 28.
Page: studio/animkit/skills/worlds/sheep.js on arcade3d's console kit. The song is laid in as it is; the game's own few sounds lie quietly on top."""
import os, subprocess, sys, tempfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagetake as PT
BUILD = os.path.join(HERE, 'animkit', 'skills', 'worlds', 'build.py')
SONG, START, BEATS = 'talk', 0, 44
FX = [('thud', 1, 1), ('hit', 1.75, .8), ('pop', 3.45, .7), ('error', 2.0, .4), ('thud', 7, 1), ('thud', 7.7, .7), ('pop', 9, 1), ('thud', 10, .8), ('thud', 13, 1), ('hit', 13.9, .8), ('thud', 14.9, .9), ('pop', 15.1, .6), ('boom', 19, .8), ('whoosh', 21.9, .8), ('boom', 28, .8), ('win', 29.6, .7), ('thud', 33, .8), ('thud', 35, .8), ('thud', 37, .9), ('pop', 38, 1), ('whoosh', 38.1, .7)]


def main():
    out = os.path.abspath(sys.argv[1]); song_dir = os.path.join(HERE, 'songs', SONG); song = PT.song_of(song_dir); bt = song['beat_times'][START:]; t0 = bt[0]; b = [round(x - t0, 4) for x in bt[:BEATS + 4]]; dur = b[BEATS]; at = lambda q: b[int(q)] + (q % 1) * (b[int(q) + 1] - b[int(q)])
    if '--beats' in sys.argv: i = sys.argv.index('--beats'); sys.argv[i] = '--frames'; sys.argv[i + 1] = ','.join('%.3f' % at(float(x)) for x in sys.argv[i + 1].split(','))
    sp = dict(world='sheep', pal=0, say={}, title='\u266a %s \u2014 Close Quarters' % song['title'], seed=5, beats=b, dur=dur); p = dict(scenes=[dict(name='sheep', t0=0, t1=dur)], start=t0, dur=dur, beats=b)
    if not PT.run_html('sheep', BUILD, sp, p, song_dir, out, dict(what='goat: get 1 sheep in the barn')): return
    import sfx
    tmp = tempfile.mkdtemp(prefix='sheep-'); av = os.path.join(tmp, 'o.mp4'); fx = sfx.track([(n, at(q), g) for n, q, g in FX], dur, os.path.join(tmp, 'fx.wav'))
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-ss', '%.4f' % t0, '-t', '%.4f' % dur, '-i', PT.master_of(song_dir), '-i', fx, '-filter_complex', '[1:a]aresample=48000,aformat=channel_layouts=stereo,anull[a];[2:a]aresample=48000,aformat=channel_layouts=stereo,volume=-16dB[b];[a][b]amix=inputs=2:normalize=0:duration=first[o]', '-map', '0:v', '-map', '[o]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', av])
    if r.returncode == 0: shutil.move(av, out)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__': main()
