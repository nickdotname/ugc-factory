#!/usr/bin/env python3
"""Style `arcade3d` (@retro.vibes.arcade): every video is another 3D game of 1995-2006 that never existed.

2026-12-23, after Dylan's "they kind of all just feel the same" (12 of the page's last 21 posts were one car chase and one
kitchen fire): the two template scenes are gone. Each WORLD has its own genre, machine, lens, light, palette, lettering, places
and joke, and one thing to wait for that lands on a beat:

    pause   an adventure somebody paused in the middle of a fight, and what they all do until the controller is picked up
    kart    a kart race on a breakfast table; the driver is an egg, SHELL goes down with every knock
    snow    a snowboard run in office clothes; the coffee leaves the mug on the big jump, and comes back
    farm    everything grows on the beat but one; then she pulls
    fish    THIS LAKE HAS 1 FISH, and what the fish thinks of what it has caught

    python studio/arcade3d_video.py SONG_DIR SEED OUT.mp4 [--frames auto|0.5,3 [--sheet X.png]]      (CQ_WINDOW="t0,t1"; CQ_KNOBS)

The pages are studio/animkit/skills/worlds/<world>.js on the shared console kit.js (vertex light, a real shadow, painted textures;
no template, nothing downloaded). Time in a world is counted in the song's beats, 32 of them; pause and fish end on the picture they began with, the others on their payoff.
Games, names and characters are ours. Knobs: world (the subject), look (its palette), hook (its line)."""
import os, random, subprocess, sys, tempfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K, pagetake as PT
BUILD = os.path.join(HERE, 'animkit', 'skills', 'worlds', 'build.py')
BEATS = 32

# hooks: the line on screen, true to what happens. looks: names for the world's palettes, in the order of the list in its page.
# fx: (sound of studio/sfx.py, beat, gain), under the song.
WORLDS = {
    'pause': dict(looks=['terracotta', 'sandstone'], hooks=['what they do when<br>you press pause', 'you paused it<br>for 2 days', 'pov: you went<br>to eat dinner'],
                  fx=[('select', 0, .7), ('thud', 3.4, .8)] + [('click', 5 + i, .6) for i in range(3)] + [('pop', 8 + i, .5) for i in range(4)] + [('select', 24, 1), ('error', 24.3, .6), ('crash', 25.3, .7), ('whoosh', 27.5, .8), ('hit', 30.4, .8), ('select', 31.2, .8)]),
    'kart': dict(looks=['gingham', 'mint'], hooks=["don't break<br>the egg", 'the driver<br>is an egg', 'one of them<br>is fragile'],
                 fx=[('blip', 0, .6), ('blip', 1, .6), ('crack', 6, 1), ('whoosh', 9.2, .7), ('crack', 11, 1), ('ding', 13, .9), ('whoosh', 13.2, .7), ('thud', 16.3, .8), ('crack', 18, 1), ('boom', 20.1, .5), ('crack', 22.5, 1), ('crack', 27, 1), ('win', 28, .9), ('crack', 30, 1), ('chime', 30.2, .8)]),
    'snow': dict(looks=['noon', 'lagoon'], hooks=["he can't spill<br>the coffee", 'late for work', 'the coffee<br>must survive'],
                 fx=[('thud', 2, .7), ('whoosh', 5, .7), ('thud', 6, .6), ('tick', 9, .8), ('tick', 10, .8), ('tick', 11, .8), ('whoosh', 13, .8), ('whoosh', 18, 1), ('error', 20.5, .6), ('thud', 26, 1), ('pop', 29, 1), ('chime', 29.1, .8), ('ding', 30, .7), ('ding', 30.4, .7), ('error', 30.9, .5)]),
    'farm': dict(looks=['carrot', 'radish'], hooks=["one of them<br>won't grow", 'she tried<br>everything', 'day 1 of<br>growing this'],
                 fx=[('pop', 1, .7), ('pop', 2, .7), ('pop', 3, .7), ('rain', 4, .4)] + [('crack', 17 + 2 * i, .3 + .15 * i) for i in range(3)] + [('boom', 23, 1), ('thud', 24.6, .7), ('win', 23.95, .9)]),
    'fish': dict(looks=['jade', 'brass'], hooks=['THIS LAKE<br>HAS 1 FISH', 'IT SAYS THERE<br>IS 1 FISH', 'DO NOT FISH<br>IN THIS LAKE'],
                 fx=[('whoosh', 5, .7), ('pop', 6, .8)] + [('blip', 8 + i, .6) for i in range(8)] + [('boom', 20, 1), ('blip', 26, .8), ('error', 28, .7), ('whoosh', 28.9, 1), ('thud', 30.6, .8)]),
}
SHEET = [0, 1.6, 3.4, 5.4, 7, 9.5, 11.5, 13.5, 15, 17, 18.6, 20.6, 22, 23.6, 25, 26.6, 28.6, 30.6]      # beats of --frames auto


def plan(song, t0):
    """(start in the song, beats from there): the first bar line at or after t0 from which 32 beats can still play. A song counted faster than 170 a minute is taken two by two."""
    bt = list(song.get('beat_times') or []) or [i * .5 for i in range(400)]
    if len(bt) > 40 and (bt[40] - bt[0]) / 40 < .345: bt = bt[::2]
    last = max(0, len(bt) - BEATS - 3); i = next((k for k in range(0, len(bt), 4) if bt[k] >= t0 - .02), last); i = min(i, last // 4 * 4)
    b = [round(x - bt[i], 4) for x in bt[i:i + BEATS + 4]]; st = (b[-1] - b[0]) / max(1, len(b) - 1)
    while len(b) < BEATS + 4: b.append(round(b[-1] + st, 4))
    return bt[i], b


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); r = random.Random('worlds:%d' % seed); song = PT.song_of(song_dir)
    world = K.pick('world', sorted(WORLDS), r); W = WORLDS[world]; look = K.pick('look', ['a', 'b'], r); hook = K.pick('hook', ['0', '1', '2'], r, weights=[3, 1, 1])
    start, beats = plan(song, PT.window_start(30.0)); dur = beats[BEATS]
    sp = dict(world=world, pal='ab'.index(look), say=dict(hook=W['hooks'][int(hook)]), title='\u266a %s \u2014 %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')), seed=seed % 97 + 1, beats=beats, dur=dur)
    if '--frames' in sys.argv and sys.argv[sys.argv.index('--frames') + 1] == 'auto':
        at = lambda q: beats[int(q)] + (q % 1) * (beats[int(q) + 1] - beats[int(q)]); sys.argv[sys.argv.index('--frames') + 1] = ','.join('%.2f' % at(q) for q in SHEET)
    p = dict(scenes=[dict(name=world, t0=0, t1=dur)], start=start, dur=dur, beats=beats)
    if not PT.run_html('arcade3d', BUILD, sp, p, song_dir, out, dict(what='%s (%s): %s' % (world, W['looks'][sp['pal']], sp['say']['hook'].replace('<br>', ' ')))): return
    # the game's own sounds under the song, on its beats
    import sfx
    tmp = tempfile.mkdtemp(prefix='a3d-'); wav, av = os.path.join(tmp, 'song.wav'), os.path.join(tmp, 'o.mp4'); at = lambda q: beats[int(q)] + (q % 1) * (beats[int(q) + 1] - beats[int(q)])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-vn', wav], check=True)
    a = sfx.master(sfx.lay(wav, sfx.track([(n, at(q), g) for n, q, g in W['fx']], dur, os.path.join(tmp, 'fx.wav')), os.path.join(tmp, 'laid.wav'), db=-14), os.path.join(tmp, 'a.m4a'), lufs=-11)
    if subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-i', a, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', av]).returncode == 0: shutil.move(av, out)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__': main()
