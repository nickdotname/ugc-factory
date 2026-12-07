# Spotify Canvas: a loop behind each EDUCATION track

Back to [[README]] · [[styles]] · [[songs]]. Made 2026-12-07 (conversion work: the network's viewers who do go to Spotify
should land on a track that moves).

A Canvas is the 3-8 s vertical loop that replaces the album art in Spotify's Now Playing view. Spotify's own guidelines
(support.spotify.com/artists/article/canvas-guidelines, read 2026-12-07): 3-8 seconds, vertical 9:16, 720-1080 px tall,
MP4 or JPG; avoid talking or singing (it can't sync with the song), rapid cuts and intense flashing; keep key content away
from the edges (some phones crop them); the song and artist name are already on screen, so leave them out. Our loops follow
all of it: picture only, no words, no logos, no band.

## What makes them

`studio/canvas.py` (one track: `python studio/canvas.py OUT_DIR <slug> [--source plasma]`). Each track gets one of the
network's best picture styles by track number, in turn: tiny.code.loops' **plasma**, rotation.illusions' turning dot
**cloud**, digital.petri.dish's sand **groove**, tiny.code.loops' **metaballs**, **rose**, **tunnel** (then round again).
The picture moves to the track's tempo (a soft swell on every beat, never a flash) from its loudest stretch. Output
`NN-<slug>.mp4`, 608x1080, 30 fps, no sound, ~7-8 s, plus `canvas.json` (style, length and a seam measure per track:
1.0 means the jump from the last frame to the first is an ordinary frame step).

Loops are seamless: the fields are drawn 24 frames past the loop and cross-faded back into the start; the dot cloud makes
exactly one turn per loop; the sand dish is the renderer's own loop (it heals and fades into frame 0), retimed to fit 8 s.

## Steps for Dylan

1. GitHub → Actions → **canvas** → Run workflow (leave both boxes blank for all 15; or give slugs, or one `source` for
   all). ~30-40 minutes. It makes a release named `canvas-<date>-<run>`; open it and download the 15 mp4s (or one by
   one on the phone).
2. Look at each one on your phone, looped. Re-run with another `source` for any you don't like (e.g. `songs:
   talk`, `source: cloud`).
3. Spotify for Artists (web, artists.spotify.com): **Music** → pick the track → **Add Canvas** → upload its mp4 → confirm.
   On the phone app: **Music** → the track → **Canvas**. You need to be the first main artist, a main artist on the track
   and release, or an Admin/Editor of the artist profile.
4. Spotify reviews a Canvas before it goes live (it shows in Spotify for Artists once approved). Do all 15; then the
   two best converters (Won't Be the Same Again, Notta Problem) are the ones to check first in the Now Playing view.
5. Later: Spotify for Artists shows per-track Canvas stats (views, and how it moved saves/shares/profile visits);
   swap a loop that does worse than the track's no-Canvas baseline.
