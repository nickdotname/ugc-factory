# Footage libraries

Back to [[README]].

## Public domain: `studio/footage.py` → release `footage-library`

Index: `studio/footage/index.json` (every clip: asset, theme, source, licence, page, start, motion).
Queries per theme: `studio/footage/queries.json`. Weekly `footage.yml` (and on any push changing those files):
`purge` (drops clips the block list or the queries no longer allow; never our own), then `fetch --max N`.
Themes with the fewest clips are fetched first.

| theme | sources | used by |
|---|---|---|
| water, nature, city, archive | Wikimedia Commons (PD/CC0 only), Prelinger Archives (PD only), NASA; `svs>` queries: NASA SVS | glitch, cinema, cutout bgs |
| space | NASA Image and Video Library, NASA Scientific Visualization Studio (SVS), Commons | glitch, cinema, cutout bgs |
| silent | Internet Archive and **Library of Congress** films dated 1890–1930 (US public domain by date); `commons>incategory:Videos_of_films_from_YYYY` queries; restorations, colourised copies, trailers and documentaries skipped | vintage, cinema |
| nyc | Commons, Prelinger, silent-era New York films (IA and LoC), **and our own clips** | nyc, cinema, cutout bgs |
| nyc_now | New York as it looks today: **Pexels** (Pexels licence: free to use and adapt, no credit; `PEXELS_API_KEY`). Pieces cut upright 720x1280 in our own grade (`NOW`, `GRADE`), titles about people or logos skipped (`PEOPLE`, `LOGO`) | nyc |
| bright | **NASA** Image and Video Library (`nasa>` queries: launches, RS-25 engine test fires, spacewalks, rovers, landings; US government work, public domain; a title must name the thing itself, `BRIGHT_NASA`, and not be commentary, b-roll, a birthday or a tribute, `BRIGHT_NOT`) and **Prelinger Archives** (`prelinger>` queries: locomotive, streamliner, jet airliner, fireworks, neon, steel mill, foundry, race car, assembly line, roller coaster; public domain only, `licenseurl:*publicdomain*` in the search) | cinema (ascii.cinema.tty) |

**nyc must be New York and not news** (`fits`, 2026-11-24): Commons' "Times Square" / "Grand Central" / "Empire State Building" queries had brought in a 2026 political protest, a Florida rail opening, steam engines and Russian films of 1909-1913. A non-own nyc clip now needs a New York place in its title (`NYC_WORDS`) and none of `NYC_NOT` (protest, parade, fair, football ...); `pull` never serves one that fails, and `purge` removes them.

A query goes to every source its theme lists (`BY_THEME`), unless it starts with `source>` (`loc>Edison`,
`svs>ocean currents`, `commons>incategory:...`, `silent>collection:silent_films AND year:[1895 TO 1899]`), when only
that source gets it. Words in an Internet Archive query must all appear, in any field; a query with `:` is IA syntax.
Every clip records `source`, `key`, `title`, `licence`, `page` (and `year` for pre-1931 films).

**Why silent and Prelinger found so little (fixed 2026-11-24):** (1) `fetch --max 40` was used up by the first
two or three queries (a query gave every film it found, 3 pieces each), so Keaton, Chaplin, Lloyd and Lumière
were never asked; now every query gets one film per turn before any gets a second (`PER_QUERY`). (2) Prelinger
searched only titles/subjects and needed both words there ("skyline", "subway train" are in shot lists, not titles);
now all fields, with `licenseurl:*publicdomain*` in the search itself, 60 hits instead of 6. (3) BLOCK matched
inside harmless words (s*kill*, be*gun*, Es*sex*, pat*riot*ic, *smok*estack, *Indian*a): `SAFE` blanks those first.
For silent films and LoC the long description only has to pass `HARD` (caricature, nudity), so a comedy whose
summary mentions a policeman is no longer lost; titles and subjects still pass the whole BLOCK. (4) The smallest
mp4 was picked, so old films came as 320x240 copies; now the tallest h.264 copy up to 1080 lines, and a copy under
360 lines (`MIN_H`) is skipped.

Each film gives up to 3 silent 10 s pieces (≤960 px tall, motion-checked); black bars (a 4:3 film pillarboxed in a
16:9 scan) are cropped off first (`bars`), and a piece that is more than a third intertitles / black leader is dropped
(`looks`).

`BLOCK` (in footage.py) rules a film out on its title/subject/description: sex, alcohol/tobacco ads, war and
weapons, racist caricature terms, crime, medical, adverts. Metadata can't catch everything, especially in 1920s
cartoons: watch the first vintage posts and add a frame check if anything slips (see [[backlog]]).


The silent theme is small (Nov 2026: 7 films, 21 usable clips; 6 of them are 320x240 copies of Nosferatu), so vintage posts repeat films often. The Veil Dance (Schleiertanz, 1906) is blocked: its dancers wear body stockings that read as nude at phone size. More silent films (Keaton, Chaplin, Lloyd, Lumière and city films are in `queries.json` but nothing from them is in the library yet) would help vintage more than any look change.

`footage.TRADEMARK` keeps live characters out of the toons pull (Mickey, Betty Boop, Felix, ... and, since 2026-11-27, Steamboat
Willie and Barnacle Bill by title); a toons entry dated after 1930 is out whatever its title (Aristocrats of Fashion is 1940).

## Our own clips

- **NYC** (PR #94): add Google Drive links (shared "anyone with the link"), one per line, to
  `studio/footage/inbox/nyc.txt` and commit; `footage-inbox.yml` cuts each into 10 s pieces under theme `nyc`.
  `python studio/footage.py own THEME LINK...` does the same by hand.
- **Rocket League**: `studio/rocket_lib.py` → release `rocket-library`, index `studio/rocket/index.json`, with
  each clip's "moments" (goal explosions, big hits) found from sound and picture. Clips were added from a shared
  Drive folder by a one-off `rocket-inbox` workflow.
- **Band footage** (lofi and cutout styles): `studio/lofi/index.json`, from the band's own dance videos. Band only on
  @close__quarters and @dylancantor23. **Adding a video** (`studio/lofi_add.py`, 2026-11-28): `match VIDEO` finds the
  song and the second it starts at from the music (refuses under 0.4 correlation); `cut VIDEO OUT --id NAME --who a,b`
  (Python 3.11 with `pip install mediapipe==0.10.14`, no download) cuts each person out, tells two people apart by how
  they look (a = cap / long coat, b = curly hair; learned from the first frame where they stand apart), follows each
  with a 9:16 crop so they fill the frame like the older clips, holds the nearest clean frame where they overlap, and
  with `--clean-watermark` paints out Instagram's "@account" stamp from a saved reel (the original phone file is
  better); `index ... [--trial] [--outdoors]` files the clips. Put the tars in `studio/lofi/inbox/`: `lofi-inbox.yml`
  moves them into the lofi-library release on merge (a cloud session cannot upload release assets), and the renderers
  read them from the inbox until then. A `trial` clip makes every video built from it a trial reel (src/cli.py
  `_trial_clips`) and goes first in nightly until 3 videos per clip; `outdoors` keeps the "our living room" line off it.
  Where two clips of one person cover the same seconds, the newer one is used.
  **From one of our own reels:** Actions → `lofi-from-reel` with the reel's link, a short id and who is in it: it fetches the
  posted video through the Graph API (no saved-reel stamp), then runs match, cut and index, and puts the tars straight in
  the release. `match` places a video longer than the song too (a whole-song take, offset negative for a lead-in) and
  refuses one cut from several stretches; `cut` assumes an upright take of the people named, so look at its frames. Instagram withholds the file of a reel whose sound it has licensed; then the phone file is the way in.
  - **plaza** (2026-11-28): Dylan and Nick in the plaza, Won't Be the Same Again 111.3-123.7 s, saved from Instagram
    (stamp painted out), `trial` and `outdoors`. Reel DYAbj5mMzBb (posted 2026-05-06) is the whole-song Paris montage
    (see the band-video section below): the plaza dance is in it, but on its side and intercut with other shots every few
    seconds, so `cut` (one upright take) flipped identities and it was not filed (2026-11-28). It plays as is in the `mv` style.

## The band's posted music videos: `studio/mv/index.json` → release `band-video`

Whole videos the band posted, played as they are (not cut out) by the `mv` style (studio/mv_video.py). Each entry:
song and offset (`lofi_add.py match`, which handles a whole-song video), duration, `rotate` (a landscape video laid on
its side in a portrait reel: turned upright before use), `skip` (song stretches with no usable picture), `trial`,
and `hooks` true of that video. Adding an entry and pushing makes `band-video.yml` fetch the file through the Graph API
into the release; `python studio/mv_lib.py pull` downloads it (plain HTTPS, the repo is public).
  - **montage** (2026-11-28): reel DYAbj5mMzBb, posted 2026-05-06: "Day 14 of playing music in Paris", the whole of Won't
    Be the Same Again (song -3.4 to 260.6 s). Upright intro card and a title card to video 6.9 s, then a landscape music
    video on its side (busking by a statue, the plaza dance at La Défense, the Arc de Triomphe, the Grande Arche, the
    Bastille column at night), black from video 214.4 s. Usable: song 3.6-210.8 s. `trial`.
    The plaza dance is in it too (sideways, intercut every few seconds); a cut-out of it would need the video turned
    upright and cut per shot (lofi_add `cut` assumes one upright take).

## Made on Kaggle

retro.vibes.arcade's PS2-style clips: `studio/retro_gen.py` runs an open video model (Wan, Apache 2.0) on Kaggle's
free GPUs, orchestrated by `retro.yml` twice a week.

## More sources (researched 2026-11-24, not built yet)

Ranked; see the more-sources PR for the reasoning. Built: Library of Congress (`loc`), NASA SVS (`svs`), Commons
year categories, and the IA/Prelinger fixes above. Pexels for modern New York is on the `cq-worlds` branch
(`PEXELS_API_KEY` secret already exists).

- **Pixabay video API** (Pixabay Content Licence, no credit): a second modern-places source next to Pexels;
  needs a free key as secret `PIXABAY_API_KEY`. Same "places, not people" filter.
- **Europeana** (filter `reusability=open`, `type=VIDEO`; free key `EUROPEANA_API_KEY`): European newsreels and
  early film; many records point at a player, not a file, so the yield is lower than it looks.
- **National Archives (NARA) catalog API v2**: US government films, all PD (Universal Newsreels too), but a key
  is needed (`NARA_API_KEY`, by email) and the content is heavy on war and news; low fit.
- **Stills** (for carousels / still-based styles, `photos.py` today reads Commons only): Smithsonian Open Access
  (CC0, api.data.gov key), the Met and Art Institute of Chicago open-access APIs (CC0, no key), and on Hugging Face
  `madebyollin/soa-full` (Smithsonian CC0) and Spawning's PD12M (12 M public-domain/CC0 images).
- Rejected: IA `classic_tv` and `feature_films` after 1930 (rights by lapse are unproven), IA `stock_footage`
  (uploader-chosen licences), ESA (CC BY-SA, needs credit), Open Images / Polygoon (mostly CC BY-SA), any
  YouTube-sourced dataset (OpenVid etc.).

## What an account has already shown (shown.json)
`studio/used.py` builds each account's record from recipes.json (renders from 2026-11-29 on carry `footage` /
`segments`) plus `campaigns/<c>/shown.json` for what posted before that. The shown.json files were made by matching
every posted frame against the footage library (small central thumbnails, layouts with and without a meme's white
box; checked by eye on a contact sheet):
- rocket_league, toon_edits (2026-11-28).
- nyc_daily (2026-11-29): 19 of the 50 `nyc_now` Pexels keys, from the 7 posted videos that used them. The other
  posts were old film (theme `nyc`, for the retired fact and thennow kinds) and are not recorded: the thumbnails of
  grainy old film matched too many clips to trust.
- glitch_archive (2026-11-29, partial): two space stretches (Titan II / NOAA-M, Artemis II). Most posts before 11-27
  were full-frame moshes in thermal/x-ray tones of sources that are retired now; those could not be matched.
- ascii_cinema: none. Every pixel is redrawn as a letter, so frames do not match the source; its record starts with
  the 11-29 renders.

## Theme `bright` (2026-12-02, for ascii.cinema.tty)

Bright, high-contrast, one-big-subject footage, because type only reads at phone size when the subject is big and lit
(the dark 1910s-20s prints were murky blobs). First fetch: run 46954548159 on branch cinema-source (`footage.yml`
dispatched with the new `themes` input: `-f inputs[themes]=bright -f inputs[max]=84`), 85 pieces from 27 films.
Licences as recorded in the index: NASA pieces `Public Domain (NASA)` with their images.nasa.gov page, Prelinger pieces
`Public Domain (Prelinger Archives)` with their archive.org page. Looked at frame by frame: the RS-25 test fires, the
Saturn V and Artemis II launches, the Perseverance descent, the spacewalk animations, Besler's steam vehicles, the trains
and Master Hands' foundry read well; many NASA hits are people (astronaut tours, spacesuit prep, a webcam interview) and
some Prelinger hits are dramas found by a word in a shot list (Relaxed Wife, Once Upon a Honeymoon): cinema_video.py
keeps those out by title (`SKIP`) or by piece (`SKIP_ASSETS`). The Medicus amateur reels of the 1939 World's Fair are out
entirely (a segregated-era sign in shot).
Also fixed then: `fetch` looked the release up with `gh release view`, which failed on the ubuntu26 runners, and the
`gh release create` after it failed ('tag_name already exists'), losing a 45-minute fetch; it now asks the API.
`python studio/footage.py fetch --max N --themes a,b` fetches only those themes.


## Cover art: `studio/coverart.py` → `studio/coverart/pictures/` (2026-12-07)

A short hand-picked list (`PINNED`) for the ASCII cover-art format ([[styles]] `cover`), fetched by `art.yml`
(`python studio/coverart.py fetch`; cloud sessions cannot reach the sources). The pictures are 1600 px JPEGs kept in the
repo (the release `cover-art` holds the first two; uploads from a branch run were refused). Index:
`studio/coverart/index.json` (title, artist, year, source, licence, page per picture).

| key | picture | source | licence |
|---|---|---|---|
| great_wave, wheat_cypresses, water_lilies, irises, water_pitcher, starry_night, scream | Hokusai c. 1831; Van Gogh 1889, 1890, 1889; Monet 1899; Vermeer c. 1662; Munch 1893 | Wikimedia Commons (the museums' own scans; found by `search`, or by file name for The Scream) | Public domain (PD-Art: a faithful photo of a 2D work whose artist died before 1930; recorded per picture with its Commons page) |
| earthrise, blue_marble | Apollo 8 (1968), Apollo 17 (1972) | NASA Image and Video Library | Public domain (NASA, US government work) |
| education | the EDUCATION cover | Close Quarters' own artwork (Spotify oEmbed, 300 px) | own work. **It shows both of us**: a band piece (`band: true`), heavily processed and capped on ascii.cinema.tty, as it is on close__quarters |

`studio/madeof/scans/` (the `madeof` style): nine 1,800 px public-domain scans from Wikimedia Commons, page and licence of each in `studio/madeof/works.json`, kept in the repo because the percentages belong to exactly these files.

The Met's collection API answered 410 Gone on 2026-12-07 (art.py's `met>` queries are affected too). The code scenes
(`starry`, `wave`, `earthrise`) use no picture at all. zoom.into.art's library (studio/art, CC0 museum scans) is
readable too (`fuji_red`, `awa`, `ryogoku` in coverviz/picture.py, off by weight). The band pieces' footage: the lofi
cut-outs (`dance`) and the Paris montage in band-video (`paris`, and glitch's `source: band`, cut once into upright 8 s
pieces in studio/mv/cache/).

## Stunt cuts (2026-12-24)

`studio/stunts/<key>.mp4`: five short pieces of four silent films (1920-1928) for ascii.cinema.tty's `stunt`, 3 MB in all, kept in the repo
because a cloud session cannot upload release assets. Each is three grey pictures stacked: the film, the person, the danger. Which
copy, its licence and dates: [[styles]], "Stunts".
## The ground under `journeys` (2026-12-24)
`studio/data/journeys`, made by `scripts/build_journeys.py` (workflow `journeys-try`): a strip 120 E to 60 W, 15 to 63 N at 40 pixels a degree from NOAA ETOPO 2022 (public domain) and NASA Black Marble 2016 city lights through NASA GIBS (free to use, credit NASA); `world_lights.webp`, the whole world's; `buoy.json`, NOAA Global Drifter Program buoy 300234060018400 (US government data).

## The ground under `rise` and `pangea` (2026-12-24)
Made by `scripts/build_journeys2.py` (workflow `journeys-try`).
- `studio/data/rise`: four places, a 64 km and a 600 km square each. Copernicus DEM GLO-30 / GLO-90, (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved. Pictures: Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2016 & 2017), CC BY 4.0. `_reach`: the lowest sea level that gets to a cell from the open sea.
- `studio/data/pangea`: Scotese, C. R. and Wright, N. M. (2018), PALEOMAP Paleodigital Elevation Models (PaleoDEMS) for the Phanerozoic, CC BY 4.0, https://doi.org/10.5281/zenodo.5460860, made smaller; `newyork_past.json` from the PALEOMAP rotation model in the same record, with pyGPlates.
