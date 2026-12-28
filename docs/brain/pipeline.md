# Pipeline: the daily clock

All times New York (UTC−5 in winter). Back to [[README]].

| when (NY) | UTC | job | what it does |
|---|---|---|---|
| every 5 min | */5 | `publish.yml` | sends due Instagram posts from `outbox/`, posts first comments, answers "what song is this?" comments, and with `OPENAI_API_KEY` some other comments with a short model reply, once a quarter hour (`studio/replies.py`, what each video shows in `studio/reply_facts.py` + `studio/reply_context.json`, state in `replies/state.json`), refreshes `cqdash/data.json`, starts the jobs below on the minutes listed |
| 00:52 | 05:52 | `earthdata.yml` | satellites, flights, earthquakes for [[styles#earth]] |
| 01:45 | 06:45 | `studio.yml` | `studio/nightly.py`: new videos for every target in `studio/nightly.yaml` → each song's clip library (GitHub release `assets-<campaign>-<song>`). On runs with a `notes*` target it also installs node 22 and `remotion/` (npm and the Chrome Headless Shell cached) for the text pages' `engine: remotion` half ([[remotion]]); if that fails the pages are drawn with PIL |
| 01:45 | 06:45 | `studio.yml` × 7 | the heavy pages (`own_runner` in `studio/nightly.yaml`: what.if.town, the.loose.change, nyc, physics, psychedelic.station, nostalgia, algorithm.races) each on a runner of their own, beside the plain nightly (2026-12-20) |
| 06:30 | 11:30 | `render.yml` | a second render for the own-runner pages, which finish after 08:30 |
| 03:30 | 08:30 | `render.yml` | `ugc render` (first waits, up to an hour, for a studio run that is still going): picks unused library videos per campaign up to `posts_per_day × max_backlog_days` (1), writes `campaigns/<c>/queue.json`; each video's grid cover is picked here (`src/cover.py` → `cover_at_ms`, sent as `thumb_offset`; a campaign's `posting.cover_at_sec` wins) |
| 04:00, 08:00, 10:00, 16:00 | 09:00, 13:00, 15:00, 21:00 | `topup.yml` | books queued posts into the next free slots of each account (Instagram → `outbox/igo-*.json`; Buffer → Buffer's queue) |
| (off since 2026-11-27; `gh workflow run carousel.yml` by hand) | | `carousel.yml` | info carousels: reached 3–18 people each, so no longer scheduled |
| 17:45 20:45 | 22:45 01:45 | `factreel.yml` | fact reels: nostalgia, and psychedelic.station with non-drug specs only; booked ≥ 60 min from the account's other posts |
| 01:30 | 06:30 | `metrics.yml` | every account's per-post numbers → `campaigns/<c>/posts.json` (Buffer too: the only run that spends Buffer requests; campaigns whose accounts all post directly skip Buffer) |
| every 3 h | 00:30 03:30 09:30 12:30 15:30 18:30 21:30 | `metrics.yml --instagram-only` | the Instagram accounts' numbers, so the dashboard and [[learning]] are never more than a few hours behind |
| by hand | | `canvas.yml` | Spotify Canvas loops for the 15 tracks (`studio/canvas.py`) into a release `canvas-<date>-<run>`; [[spotify-canvas]] |
| by hand | | `read_comments.yml` | what people wrote under a few of our own posts, most liked first, without their names (`scripts/read_comments.py`; input: Instagram media ids). Reads only; for the shows whose next episode is the top comment |
| Mon 04:41 | 09:41 Mon | `footage.yml` | grows the public-domain footage library ([[footage]]) |
| Mon/Thu | | `retro.yml` | PS2-style clips made on Kaggle GPUs for retro.vibes.arcade |

GitHub's own cron in `publish.yml` (8,23,38,53) is only a backup; the Worker is the clock, and `clock.yml` (2026-12-21) starts publish on any 5-minute mark the Worker misses. The daily jobs fire only in the
first 5 minutes of their quarter hour (`m % 15 < 5`), so the 5-minute cadence doesn't start them three times.

The order matters: **studio before render before topup.** Render is demand-driven: it fills tomorrow and stops.
So if studio ran late, render that night finds nothing new, and the gap shows up a day later (fixed 2026-11-23 by
moving render to 08:30 UTC, after studio).

## Where state lives (all in the repo, committed by the jobs)

- `campaigns/<c>/config.yaml`: creatives (one per song), accounts, posting window (`start_hour`/`end_hour`,
  `posts_per_day`, `slot_offset_min`), funnel (first comments, CTA), selection rules.
- `campaigns/<c>/queue.json`: rendered posts waiting for a slot. `history.json`: what was used (dedupe).
  `posts.json`: published posts and their numbers. `recipes.json`: what each library video was made of (knobs).
- `outbox/igo-*.json`: Instagram posts booked for a slot (status QUEUED → PUBLISHING → PUBLISHED).
- `cqdash/data.json`: the dashboard's numbers. `cqdash/repost.md` / `repost.json`: yesterday's best network posts to repost by hand ([[dashboard]]).
- `studio/weights.json`: what [[learning]] concluded.
- `studio/songs/<slug>/`: each song's master, stems, lyrics timing, beat grid ([[songs]]).

## Posting

- Instagram accounts post **directly** through the Graph API (`src/publishers/instagram.py`, token `IG_TOKEN`).
  A post is made as a container, then published at its slot; then the first comment is added (failure of the
  comment never fails the post). Each post makes two commits: `publishing <id>` (the claim, pushed before
  Instagram is asked to publish) and `published <id>` (the result). A post left at `publishing` is asked about,
  never sent again.
- @the.loose.change (`nickdotname_ig`) still posts through **Buffer** (`BUFFER_API_KEY`). Buffer sends trial reels too: the show
  (`post_file.yml`) is a regular reel, everything the nightly makes there is a trial ([[learning]]).
- Slots: `upcoming_slots` per campaign; `topup` refuses minutes another campaign or the network already holds
  on the same account (`publisher.scheduled_slots`), so two posts never land on one minute.
  A day is full at `posts_per_day` posts for the account (lineup posts with an `at:` are exempt).
  A top-up fills today and tomorrow. By hand, `days` (2 to 4) fills further ahead on the Instagram accounts: `gh workflow run topup.yml -f dry_run=false -f days=3`.
- Posting windows are daytime (9–23 NY, per campaign). Nothing posts overnight by design.

## Failure handling worth knowing

- A creative whose library is exhausted is skipped, not fatal (`select_batch_multi`).
- A render that fails validation (clip too short) frees its slot for another (`cli.py`, `freed_slots`).
- A rendered file over the 100 MB cap is encoded once more at the bitrate that fits (`_fit_size`, 2026-12-22). It used to be refused and
  picked again at the next render: one finished 80 s `spirit` story cost psychedelic.station a slot in five renders running.
- **Several styles can share one slot** (2026-12-28): a `style_quota` key may name them, `"boarding|socks|phonebook|crossing|checkout": 1`.
  Render gives the slot to the one posted longest ago that has a new video (level: in the order written); booking never puts two of them on
  one day, nor one of them twice within 4 days (`TURN_DAYS`, src/variety.py); the nightly makes one of them a night, the one made longest ago,
  so a video that fails is asked for again the next night. Each keeps its own target with `per_night: 1`.
- **A format can start on a day** (2026-12-28): `posts_from: 2027-01-02` on its nightly target. It is made from three nights before, nothing of
  it is booked before that day, and until then its slot is left out of what render makes, because its first days are booked by hand.
  `shown: [any]` says which subjects those hand-booked films had, oldest first: the nightly begins with another, and render takes the
  subject shown longest ago (`_subject_turn`), so the toys go water, bands, marble, water. Films booked by hand are not in
  history.json: neither turn counts them, only the order of the key does.
- **A new style's first video goes to the front** (`_debut_styles`, 2026-12-22): a style in the page's `style_quota` that the page has never
  posted, and whose nightly target is not paused, is rendered even when the backlog is full (at most 2 a run), and top-up books one of
  it before the older clips. posts_per_day is unchanged. Before, `hollow` and `spinodd` waited behind 12 carried clips.
- `repeats: false` + `dedupe_on: [hook]`: a library video is posted once, ever. Libraries refill nightly. Render
  re-hashes history under today's `dedupe_on` (`_rehashed`), so an entry hashed under older rules still counts.
- A library clip whose recipe hits a `retire:` in `studio/nightly.yaml`, or whose style is dropped there (`per_night: 0`
  everywhere, or no target), is never picked by render and is cancelled by topup if already queued (`_retired_clips`).
  Already-booked `outbox/` posts are not touched: cancel those one by one.
- nightly: a renderer that refuses its stretch (exit 3) gets up to two others (`refill`, 2026-12-22), other songs first; not the
  punch lines or postcard, whose picture is planned for the one stretch. The log says `instead: <file>`.
- nightly pushes a campaign's `recipes.json` as soon as its clips are in the library (`push_recipes`, 2026-12-22), so a render that
  starts before the night is over knows each clip's style.
- nightly: one target crashing no longer stops the targets after it (`run_target`); footage styles (`SHOWS_FOOTAGE`)
  render one video at a time so each sees what the night's earlier videos showed; `mix:` on a target fixes the first
  videos' value of a knob (earth `scene`, illusions `kind`).
