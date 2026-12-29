"""Is anybody singing in this stretch of the song?

Dylan, 2026-12-29: "none of the accounts should be posting just instrumentals". Three songs have no vocal (Epilogue,
Passage, Recess) and the others have long stretches without one. nightly.py makes nothing from either, and src/cli.py
(_retired_clips) books none of the videos made before. No imports beyond the standard library: both sides load it."""
import json, os

SONGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'songs')
FLOOR = 0.4        # of the stretch's half seconds have a word that started in the last HOLD seconds
HOLD = 1.2
BAND = {'cq_band', 'cq_producer'}      # the band's own pages take a song apart one instrument at a time, the voice among them
_W = {}


def words(slug):
    """The time of every sung word; None when the song has no folder here (then nothing can be said about it)."""
    if slug not in _W:
        try:
            with open(os.path.join(SONGS, slug, 'lines.json'), encoding='utf-8') as fh: rows = json.load(fh)
            _W[slug] = sorted(float(w[1]) for _, ws in rows for w in ws)
        except (OSError, ValueError, TypeError, IndexError):
            _W[slug] = None
    return _W[slug]


def share(slug, win):
    ws = words(slug)
    if ws is None: return 1.0
    n = max(1, int((win[1] - win[0]) * 2)); at = [win[0] + i / 2 for i in range(n)]
    return sum(any(0 <= t - w < HOLD for w in ws) for t in at) / n


def why_not(slug, win=None, campaign=None):
    """None when the video may go out, else the reason in words."""
    if campaign in BAND or not slug or words(slug) is None: return None
    if not words(slug): return 'nobody sings in %s' % slug
    if win and len(win) == 2 and share(slug, win) < FLOOR: return 'hardly any singing in %s %.0f-%.0f s' % (slug, win[0], win[1])
    return None
