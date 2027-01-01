# Dashboard: dashboard.closequarters.vip

Back to [[README]].

- **What:** `cqdash/index.html` (one page, rebuilt 2026-12-25). Pages (all-time views, today / 7 / 30 days, a row per page,
  tap for its posts), Blew up, Posted, Up next; a platform switch over all of it. It loads `cqdash/d/*.json`
  (`scripts/dash_pages.py`), a screen at a time, straight from raw.githubusercontent.com, so no Worker deploy is needed.
- **All time** = the newest views figure of every post of ours ever recorded in `campaigns/*/posts.json`, once per post,
  by account (a renamed page keeps its posts). Not in it, and said on the page: posts without numbers, the.loose.change
  before it was ours, the old Buffer TikTok/YouTube channels, posts made by hand in the app, Clubs.
- **Today / 7 / 30 days** = how much the total grew, from `cqdash/views.json` (back-filled to 2026-11-22 from old
  data.json commits). A post whose first numbers come over 2 days late has them moved to the day it went out.
- **YouTube and TikTok** read "not connected yet" until `accounts.yaml` has an account with that `network` and a direct
  `provider:`; then it appears by itself (`handle:` is its name on the page, optional `url:` its address). They are in `d/` only: `data.json` stays Instagram's.
- **Rules that keep it from crashing an iPhone:** no `<video>` until one is tapped and only one ever; 20 rows at a time;
  pictures 108 px wide; one `Intl.DateTimeFormat` per format, never per row; a refresh touches only rows that changed.
- **Post links and pictures** (`scripts/dash_links.py`): 40 posts a run, most watched first, 8 s at most. Until a post has
  its link the row opens the page on Instagram instead.
- **Data:** `scripts/dash_data.py`, run by `publish.yml` every 5 minutes; it rewrites `data.json` only when
  something changed (so "updated N min ago" can be older than 5 min on a quiet night). It knows each account's
  handle (`HANDLES`), its bio-link path (`LINKS`, the table in `link/README.md`), which knobs say what a video is
  about (`WHAT`; pages in `OFF`, like the deleted @math.explainers, are not shown), drops Clubs (`NOT_CQ`) and, for @the.loose.change, everything posted before it was a Close
  Quarters account (`OURS_ONLY`). The daily show there comes from its own log, `studio/show/posts.json`. Profile pictures and counts: one Graph call per account once a day (its own
  token, else business_discovery by handle through one of ours), falling back to `campaigns/*/brand/profile.jpg`.
- **Game downloads** (2027-01-01, Dylan): Clean Up's private repo `djc8582/last-crumb` asks Apple once a day with its own key (`downloads.yml`,
  first downloads only; secret `ASC_VENDOR`) and posts one number a day to the DM worker's `/downloads`, which checks GitHub's signature that
  the call comes from that repo's main branch. `app_downloads.yml` here copies them from `/status` into `cqdash/apps.json`, with the game
  links the DM sent (`sent clean-up`). The count is public, money and other apps never leave the private job.
- **Clubs** (`#/clubs`, 2026-12-28, Dylan asked for it): posts, comments and what is booked on @clubs.create and @nickbenakcasting. Its
  numbers come from `clubs.json` on the `stats` branch of `djc8582/clubs-social`, written there about every 20 minutes with Clubs' own keys.
  Only the page reads it: no Clubs data, key or account is in this repository, and none of it counts in the other screens. `NOT_CQ` stays.
  Up next has a preview of each post: tap for its slides, or a small copy of its video (`next-*` on that branch), and the caption.
  Comments come without the names of the people who wrote them (that branch is public); comments that only say "create" are counted, not listed.
- **Serving:** Cloudflare Worker `cq-dashboard` on the `closequarters.vip` zone serves the page and data from
  `raw.githubusercontent.com` main, and refuses any request without Cloudflare Access's JWT header. It serves
  only `index.html` and `data.json`; the page gets `d/` from GitHub itself.
- **Access:** Cloudflare Zero Trust application "dashboard" with policy "Dylan and Nick only" (email allow-list,
  One-time PIN login). The emails live only in that policy, never in this public repo. The workers.dev URL is off. A
  sign-in lasts a month (`cloudflare` workflow, Dylan 2026-12-25: "easier to get into").
- **States:** a booked post past its slot shows "posting now" for up to 30 minutes (the 5-minute publisher, then
  Instagram's processing), then "overdue". Rendered videos with no slot yet ("pending") are listed apart under
  "Ready, waiting for a free slot", with no time: their render-time slot may have gone to another video. Buffer
  posts read "sent to buffer" until Buffer's numbers confirm them. Failed posts show in Posted with their reason.
- **Numbers:** from `campaigns/*/posts.json`, written by `metrics.yml` (every 3 hours for Instagram, daily for
  Buffer). A post in two campaigns' caches (an account handed from a paused campaign to a live one) takes the newest
  read, an older copy filling only a missing figure (2026-12-23). Each post says how old its numbers are ("as of 2 h ago"); totals count only posts that have numbers
  and say how many do. Before 2026-11-23 metrics ran on GitHub's cron, which skipped days: numbers froze.
- **Insights denied** (red line on an account card): every post the account published in the last 24 h is without
  numbers although the oldest went out over 6 h ago, so the 3-hourly metrics run has had its turn and Instagram
  answered nothing. Buffer accounts (read once a day) are left out of the check. Usually a token that cannot read
  that account's insights: see [[traps]].
- **Repost by hand** (`cqdash/repost.md`, `repost.json`, and `repost` in data.json; 2026-12-07): every refresh,
  `scripts/repost_list.py` lists the top 8 network posts published yesterday (New York), ranked on follows, shares,
  saves, profile visits, then views, without the two band accounts' own posts, each with its mp4 link and song. Dylan
  reposts the ones he likes from @close__quarters / @dylancantor23 as trial reels with the clip's sound at 0 and the song
  added from Instagram's music, so the reel carries the real track (the network's own posts cannot). Read it on GitHub:
  the page itself does not show it yet.
- **Followers** (`cqdash/followers.json`, one row per account per day, 90 days kept): `followers_count`,
  `follows_count` and `media_count` come free with the daily profile-picture call. `data.json` carries, per
  account, `followers`, `follows`, `media`, `followers_at` (the row's day), `followers_7d` (the change since the
  row 7 days back, else the oldest row within the week) with `followers_since` (that row's day), and
  `followers_log` (the last 14 days). The card shows the count, the delta ("+12 · 7d", "−3 · 2d" while the log is
  young) and the grid size. If `followers.json` is missing on a runner, the log is rebuilt from the old
  `data.json`'s `followers_log`, so a delta survives an uncommitted file. **`publish.yml` must `git add
  cqdash/followers.json` beside `data.json` for the 90 days to accumulate** (until then the 14-day log in
  `data.json` is all there is).
- **Bio-link taps:** `dash_data.py` reads `<link_base>/stats` (site.yaml; `link/worker.js`, no secret) every run
  and gives each account `link` (its path), `taps` (7 daily counts), `taps7` and `tap_last` (the latest tap's
  time). The card shows "N bio taps 7d · last 3 h ago" (or "none yet"). When the worker cannot be read the last
  numbers stand. The same stats feed `studio/clicks.json` nightly (`studio/learn.py`).

`data.json` only ever gains fields: an older page reads a newer file and the other way round.

Adding an account: add its handle to `HANDLES`, its bio-link path to `LINKS` (and `link/worker.js` SOURCES,
`link/README.md`, `studio/learn.py` LINK_NAMES; `tests/test_dash_data.py` checks the first two agree) and its
style's subject knobs to `WHAT`.

## Bio taps, and what they can say (2026-12-21)
- `taps7` = taps on the page's own link in 7 days, `taps_ig` = those opened inside the Instagram app (from the worker deployed after 2026-12-21), `listens7` = what they opened next (closequarters.vip's `track.js`, or the worker's own page).
- `bio_tracked: false` = the page's bio opens closequarters.vip or another page's path, so its taps are counted under nobody.
- Baseline 12-12 to 12-21: 38 taps with a page's name on them across the network; `direct` (46) and `other` (10) belong to no page. Too few to rank pages: compare months, not days.
