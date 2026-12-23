#!/usr/bin/env python3
"""Lyrics as gags, style `gags` (2026-12-22): a rubber-hose cartoon of Dylan where every phrase of a verse is its own staged joke, taken at its
word, and the words are things in the scene.

    python studio/gags_video.py studio/songs/hair-of-the-dog SEED OUT.mp4 [--frames 1,5,9 --sheet X.png]

Dylan, 2026-12-22, about a rapper's lyric videos: "We should prob do some stuff like this too." What they do: one gag a phrase, props that carry
over, one palette, letters with weight. The staging is written by hand for each song (studio/animkit/skills/gags/<song>.js over toon.js), so a
song plays its one verse; the words' times come from the song's lines.json. Exits 3 for a song with no staging."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K, pagetake as PT
BUILD = os.path.join(HERE, 'animkit', 'skills', 'gags', 'build_gags.py')
SONGS = {'hair-of-the-dog': dict(key='hair', first='Hair', t0=39.74, last='horsie', t1=53.5)}


def words_of(song_dir, t0, t1):
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as fh: lines = json.load(fh)
    return [[w, round(s - t0, 3)] for _end, ws in lines for w, s in ws if t0 <= s < t1]


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); slug = os.path.basename(os.path.normpath(song_dir)); v = SONGS.get(slug)
    if not v: print('no staging for', slug); sys.exit(3)
    song = PT.song_of(song_dir); t0 = v['t0']; dur = round(v['t1'] - t0, 3); words = [w for w in words_of(song_dir, t0, v['t1'])]
    n = next(i for i, (w, _s) in enumerate(words) if re.sub(r'\W', '', w) == v['last']); words = words[:n + 1]
    sp = dict(song=v['key'], dur=dur, words=words, beats=[round(b - t0, 3) for b in song['beat_times'] if t0 - .5 <= b < v['t1']], credit='♪ %s · @close__quarters' % song['title'])
    K.pick('verse', [v['key']], __import__('random').Random(seed))
    PT.run_html('gags', BUILD, sp, dict(scenes=[dict(name=v['key'], t0=0, t1=dur)], start=t0, dur=dur, beats=sp['beats']), song_dir, out, dict(what='gags'))


if __name__ == '__main__': main()
