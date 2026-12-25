#!/usr/bin/env python3
"""Lyrics as gags, style `gags` (2026-12-22): a rubber-hose cartoon of Dylan where every phrase of a verse is its own staged joke, taken at its
word, and the words are things in the scene.

    python studio/gags_video.py studio/songs/hair-of-the-dog SEED OUT.mp4 [--frames 1,5,9 --sheet X.png]

Dylan, 2026-12-22, about a rapper's lyric videos: "We should prob do some stuff like this too." What they do: one gag a phrase, props that carry
over, one palette, letters with weight. The staging is written by hand for each song (studio/animkit/skills/gags/<song>.js over toon.js), so a
song plays the verses written for it (studio/gags.json); the words' times come from the song's lines.json. Exits 3 when no live verse is left."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K, pagetake as PT
BUILD = os.path.join(HERE, 'animkit', 'skills', 'gags', 'build_gags.py')
with open(os.path.join(HERE, 'gags.json'), encoding='utf-8') as _fh: VERSES = json.load(_fh)      # {slug: [{key, live, t0, t1, last, engine, hook, hook_line, opener}]}


def verse_of(slug):
    """The verse to draw: the one named (CQ_GAG_VERSE, to look at one that is not live yet), else the song's first live verse the
    page has not shown (CQ_GAG_SHOWN, a JSON list of slug/key from nightly.py). A verse is one film, so it is made once."""
    vs = VERSES.get(slug) or []; want = os.environ.get('CQ_GAG_VERSE'); shown = json.loads(os.environ.get('CQ_GAG_SHOWN') or '[]')
    if want: return next((v for v in vs if v['key'] == want), None)
    return next((v for v in vs if v.get('live') and '%s/%s' % (slug, v['key']) not in shown), None)


def words_of(song_dir, t0, t1):
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as fh: lines = json.load(fh)
    return [[w, round(s - t0, 3)] for _end, ws in lines for w, s in ws if t0 <= s < t1]


def opener_of(seed, v):
    """The cold open for this film (studio/openers3d): the knob says whether, the verse which (`opener` in gags.json: the event that suits it).
    A verse without a `hook` (the start of its line worth quoting, song seconds: the switch lands on it) goes out plain, and so does one whose clip is missing."""
    from openers3d import join as COLD                    # here, not at the top: asking which verse is next (tests/test_gags.py) needs no numpy
    o = COLD.ask(seed)
    if o == 'none': return o
    if not v.get('hook'): return COLD.drop('no hook on %s in gags.json' % v['key'])
    if v.get('opener') in COLD.NAMES and 'opener' not in K.FORCED and COLD.ready(v['opener']): o = K.CHOSEN['opener'] = v['opener']
    return COLD.fine(o)


def cold(song_dir, out, opener, v):
    if opener != 'none' and os.path.exists(out):
        from openers3d import join as COLD
        COLD.put(out, song_dir, opener, v['t0'], v['hook'])


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); slug = os.path.basename(os.path.normpath(song_dir)); v = verse_of(slug)
    if not v: print('no verse left to stage in', slug); sys.exit(3)
    looking = '--frames' in sys.argv
    if v.get('engine'):                                  # a verse in another material has a renderer of its own (gags_<engine>.py: main(song_dir, seed, out, verse))
        import importlib; opener = opener_of(seed, v) if not looking else 'none'; importlib.import_module('gags_' + v['engine']).main(song_dir, seed, out, v)
        return cold(song_dir, out, opener, v)
    song = PT.song_of(song_dir); t0 = v['t0']; dur = round(v['t1'] - t0, 3); words = [w for w in words_of(song_dir, t0, v['t1'])]
    n = next(i for i, (w, _s) in enumerate(words) if re.sub(r'\W', '', w) == v['last']); words = words[:n + 1]
    sp = dict(song=v['key'], dur=dur, words=words, beats=[round(b - t0, 3) for b in song['beat_times'] if t0 - .5 <= b < v['t1']], credit='♪ %s · @close__quarters' % song['title'])
    K.pick('verse', [v['key']], __import__('random').Random(seed))
    opener = opener_of(seed, v) if not looking else 'none'
    PT.run_html('gags', BUILD, sp, dict(scenes=[dict(name=v['key'], t0=0, t1=dur)], start=t0, dur=dur, beats=sp['beats']), song_dir, out, dict(what='gags')); cold(song_dir, out, opener, v)


if __name__ == '__main__': main()
