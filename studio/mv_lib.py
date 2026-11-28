#!/usr/bin/env python3
"""The band's own posted videos, whole, for the music-video style (studio/mv_video.py).

    python studio/mv_lib.py pull        # download every clip in studio/mv/index.json into studio/mv/cache/

studio/mv/index.json lists them: which song, where in it the video starts (song seconds at the video's first frame,
from `lofi_add.py match`; negative when the video opens before the music), its length, whether it is turned on its
side (`rotate`: the picture is a landscape video laid sideways in a portrait frame), the stretches of the song where
its picture is not usable (`skip`: a title card, black), and whether videos built from it post as trial reels.
The files sit in the band-video release (.github/workflows/band-video.yml fetches them through the Graph API) and
are downloaded on first use into studio/mv/cache/ (not in git). The repo is public, so a plain HTTPS download works
anywhere, with or without gh."""
import json, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, 'mv'); INDEX = os.path.join(DIR, 'index.json'); CACHE = os.path.join(DIR, 'cache')
REPO = os.environ.get('GITHUB_REPOSITORY', 'nickdotname/ugc-factory')


def index():
    return json.load(open(INDEX)) if os.path.exists(INDEX) else {'release': 'band-video', 'clips': []}


def clips_for(slug):
    return [c for c in index()['clips'] if c['song'] == slug]


def usable(c):
    """The song stretches (t0, t1) where clip c has a usable picture: its whole length minus its skip stretches."""
    runs = [(c['offset'], c['offset'] + c['duration'])]
    for a, b in sorted(c.get('skip') or []):
        runs = [p for r0, r1 in runs for p in ((r0, min(r1, a)), (max(r0, b), r1)) if p[1] - p[0] > 0.05]
    return runs


def covering(slug, t0, t1):
    """The clips whose usable picture holds the whole of t0..t1."""
    return [c for c in clips_for(slug) if any(a <= t0 and t1 <= b for a, b in usable(c))]


def cover(slug, win):
    """How much of a stretch some clip's usable picture covers (0..1), sampled every half second."""
    runs = [r for c in clips_for(slug) for r in usable(c)]
    ts = [win[0] + k * 0.5 for k in range(int((win[1] - win[0]) / 0.5) + 1)]
    return sum(any(a <= t <= b for a, b in runs) for t in ts) / max(1, len(ts))


def fetch(c):
    """The local path of clip c's video, downloaded from the release on first use."""
    p = os.path.join(CACHE, c['asset'])
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        url = 'https://github.com/%s/releases/download/%s/%s' % (REPO, index().get('release', 'band-video'), c['asset'])
        tmp = p + '.part'; urllib.request.urlretrieve(url, tmp); os.replace(tmp, p)
    return p


if __name__ == '__main__':
    if sys.argv[1:] == ['pull']:
        for c in index()['clips']: print(c['id'], fetch(c))
    else:
        sys.exit(__doc__)
