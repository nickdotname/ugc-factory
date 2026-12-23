#!/usr/bin/env python3
"""A lyric gag verse as a night drive past 1950s roadside neon (engine `neon` of the `gags` style, 2026-12-22).

    python studio/gags_neon.py studio/songs/prologue SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png (stills, seconds from the start)]

Every word is a sign: painted sheet metal, bent glass, chasing bulbs, a wet road that reflects them. One lap of the road is the film, so it loops.
  studio/animkit/skills/neon/glass.js   the sign shop (cut-outs, tubes, our own one-stroke alphabet, bulbs), sky, road, bloom (three.js)
  studio/animkit/skills/neon/<slug>.js  one song's staging and the drive
studio/gags_video.py calls main(song_dir, seed, out, verse); a song without staging exits 3."""
import json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
KIT = os.path.join(HERE, 'animkit', 'skills', 'neon')


def main(song_dir, seed, out, verse=None):
    import knobs as K, pagetake as PT
    slug = os.path.basename(os.path.normpath(song_dir))
    if not os.path.exists(os.path.join(KIT, slug.replace('-', '_') + '.js')): print('no neon staging for', slug); sys.exit(3)
    if verse is None:
        with open(os.path.join(HERE, 'gags.json'), encoding='utf-8') as fh: verse = next(v for v in json.load(fh)[slug] if v.get('engine') == 'neon')
    song = PT.song_of(song_dir); t0 = verse['t0']; dur = round(verse['t1'] - t0, 3)
    K.pick('verse', [verse['key']], random.Random(seed))
    sp = dict(song=slug.replace('-', '_'), dur=dur, credit='%s  ·  @close__quarters' % song['title'])
    PT.run_html('gags', os.path.join(KIT, 'build_neon.py'), sp, dict(scenes=[dict(name=verse['key'], t0=0, t1=dur)], start=t0, dur=dur, beats=[]), song_dir, out, dict(what='gags'))


if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]))
