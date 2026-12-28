# Discoverability: getting each video found by more of the right people (2026-12-07)

Back to [[README]] · [[accounts]] · [[learning]] · [[pipeline]]. Dylan: "How can we make all of this more optimized? More
seo? More everything!!" This note is the discoverability half (search, recommendation, the cover, other platforms).
Conversion (song credit on screen, Spotify Canvas, learner rewards) is a separate piece of work.

## What drives Reels search and distribution now (sources at the end)

| lever | what the sources say | where we stand |
|---|---|---|
| Ranking signals | Mosseri: the three that matter most are **watch time, likes and sends**; sends weigh a little more with non-followers, likes with followers [1] | learn.py already scores completion, skips, shares, saves ([[learning]]) |
| Originality | Identical copies lose recommendations to the original; accounts that repost without materially changing are dropped from recommendations (Reels since 2024, photos and carousels too since 2026-04-30). A watermark or a speed change does not make something original [2][3] | every video is rendered by us from our own or public-domain material; keep it that way (CLAUDE.md footage rule) |
| Caption keywords | Instagram: "For a post to be found in Search, put keywords and hashtags in the caption, not the comments" [4]. Since the Dec 2025 hashtag cap, Instagram says caption keywords, on-screen text and the picture itself weigh more than hashtags [5] | the `kw` keyword-line A/B (2026-11-30) on every niche page with a keywords.yaml; hashtags stay in the caption (src/captions.py gives the first comment only what is left of five) |
| Hashtags | **5 per post or Reel** since December 2025; generic tags (#explore, #reels) can hurt; a few targeted ones beat many broad ones [5] | every campaign at ≤ 5, all topical; notes pages use 3-4 |
| On-screen text | Read for search by Instagram and Google ("Instagram and Google can read the text inside your posts") [6] | most renderers put a question or title on frame 0 / the first seconds |
| Spoken words | No source confirms speech is indexed for Instagram search; subtitles are text, so they count | lyric styles show the sung line as text |
| Alt text | The Graph API's `alt_text` is **for image posts only: "Reels and stories are not supported"** [7] | nothing to do for Reels; carousels are off |
| Name, username, bio | Instagram: use a handle and profile name related to your content; "Make sure your bio includes keywords about who you are and what your profile is about" [4]. Mosseri: "we look at that bio when we index results" [6]. The Name field is searchable [6] | recommended texts: [[reviews/2026-12-07-profiles]] (phone edits, Dylan) |
| Location | Helps local search [6]; `location_id` is a Page with location data [7] | only nyc.daily.aesthetic is place-bound; left for later (needs a real place Page id per post) |
| Audio name | `audio_name` is set once, at creation [7]; without it the sound is "Original audio" | **done on every direct campaign**: "{song} – Close Quarters" (fact reels too) |
| Cover frame | `thumb_offset` (ms; default 0, the first frame) or `cover_url` (overrides it) [7]. The cover is the Reel everywhere it is not playing: profile grid, Reels tab, search and audio-page grids | **was frame 0 on 25 of 30 campaigns**: now picked per video (below) |
| share_to_feed | true lets the Reel show in Feed and Reels; no placement guaranteed [7] | true on every non-trial post |
| Trial reels | Shown to non-followers first; metrics after ~24 h; auto-share to followers if it performs well in 72 h (`SS_PERFORMANCE`) [8] | close__quarters / dylancantor23 settings unchanged (by rule) |
| Collaborators | up to 3 per Reel [7] | **off by rule**; not touched |
| Posting time | Buffer's 9.6M-post study: evenings (6-11 pm) best on most weekdays, overnight worst; "timing can't save a weak post" [9] | our own data says hour does not matter for us (below) |
| Google | Public posts from professional accounts can appear in Google results since 2025-07-10, if "Allow public photos and videos to appear in search engine results" is on [6] | a phone setting per account: in the profiles note |
| Facebook Reels | Pages publish Reels through `/{page-id}/video_reels` (start, upload, finish), Page token with `pages_manage_posts`, **30 API posts per Page per 24 h** [10] | not built (below) |
| YouTube Shorts | Content ID can claim Shorts that use matched music [11][12]; no Google page found that promises a song link on a Short uploaded with the song baked in (the Shorts audio library route is what gets attribution) | publisher built, no channel connected (below) |

## What the audit found (2026-12-07)

- **audio_name**: set on all 30 live direct campaigns (`funnel.audio_name: "{name} – Close Quarters"`) and on fact reels. Nothing to do.
- **Hashtags**: every caption at ≤ 5 (cap enforced in render and in the publisher); all topical, no #explore / #fyp.
  close__quarters' `#y2k` and `#lyricvideo` are the weakest fit for the band; Dylan's call (bank text).
- **Keyword lines**: on 2 posts in 3 (the `kw` A/B) wherever a keywords.yaml exists. No winner yet in weights.json
  (n ≤ 18 a campaign; none/line/brackets within ±10 % everywhere). The band accounts and the notes pages have no keyword
  banks by an earlier decision (tests/test_caption_keywords.py `NO_KEYWORDS`); left so.
- **First line**: a hook line on every campaign; keywords on line 2, song credit and hashtags on line 3. Instagram shows
  ~125 characters before "more", so the hook and usually the keyword line are both visible.
- **Cover**: only algo_races (3 s), circle_atlas/fourier (5 s) and math_time (5 s) set `cover_at_sec`; every other post
  went out with frame 0, which since the 2026-12-02 openers is often an opener mid-draw (an empty terminal, a run
  command being typed) and in tinycode's case code with an empty picture under it.
- **Posting hours** (cqdash/data.json, 945 published posts at least 30 h old; NY time): against each account's own
  median, 15-17 and 21-23 look ~10 % better and 11 and 12-14 slightly worse, but **within the same account on the same
  day** the bands are flat (12-14 0.95x, 15-17 1.01x, 18-20 0.97x, 21-23 1.08x, 9-11 1.05x; weekday likewise). Per
  account the cells are 1-30 posts each and flip sign between the two cuts. **No window was moved**: the data does not
  support it, and the windows already start at noon from the 11-26 review. Re-run when each account has ~100 posts: for each published post, log(views + 1) minus the mean of its
  account's posts that day, averaged by NY hour band.
- **Profiles**: not readable from a cloud session (the token lives in Actions). From tonight the dashboard data keeps
  each account's display name, bio and website (scripts/dash_data.py, business discovery, read-only), so the next
  review can check them. Recommended texts: [[reviews/2026-12-07-profiles]].

## What changed (PR "discoverability")

1. **A cover per video.** `ugc render` now decodes each rendered file as tiny RGB frames (2 a second, 36x64) and
   `src/cover.py` picks the frame with the most detail, contrast and colour, judged as its weaker neighbour (a settled
   stretch, never a cut), after the opener (≥ 1.5 s and 15 %) and before the last 40 % (the reveal, the winner, the
   answer, the end card), leaning a little later on near-ties (pictures build up). Stored as `cover_at_ms` on the queue
   item and each account's version; topup sends it as `thumb_offset`. Blank or unreadable: None, frame 0 as before. Costs
   ~1 s a video. Checked on real posts from tiny_code (frame 0 = code over an empty picture → the finished picture),
   petri_dish, physics, illusions, notes, ascii, band.
2. **Campaigns that know their cover keep it** (`posting.cover_at_sec` wins): stare_lab 1 s (the question; the auto pick
   landed on "the same blue." reveal), pixel_tests 0.5 s (the "COUNT THE FLASHES" title card; the answer is at the end),
   cq_band, psy_station and lowpoly_stories 0 (frame 0 is drawn as the cover: a face; no lyric; the story's question).
   algo_races, circle_atlas and math_time unchanged.
3. **Profile text in the dashboard data** (display name, bio, website), for the next audit.

## Not done, and why

- **Posting windows**: no signal (above).
- **Alt text**: the API refuses it on Reels.
- **Facebook Page Reels** (built as a test for digital.petri.dish on 2026-12-27: [[playbooks/facebook-test]]; what follows is
  the plan from before, and the in-app setting turned out not to cover API posts): no publisher exists and `IG_TOKEN`'s grant has no `pages_manage_posts`, so it is not a config
  switch. To build: (1) app "Close Quarters Clip Engine" → add `pages_manage_posts` (+ `pages_read_engagement`,
  `pages_show_list`), re-grant from Dylan's Facebook; (2) a `src/publishers/facebook.py` behind the Publisher seam:
  `POST /{page-id}/video_reels upload_phase=start` → `file_url` upload to rupload.facebook.com → `upload_phase=finish
  video_state=PUBLISHED description=<caption>`; Page tokens from `me/accounts` (IG_PAGE_TOKENS already holds two);
  (3) accounts.yaml entries `network: facebook` per Page, ≤ 30 a day each. Only Pages with a public face worth growing
  (the band's) are worth it; most niche Pages are bare link-holders. The no-code alternative is the in-app Accounts
  Center setting that shares Reels to Facebook automatically: whether it applies to API-published Reels is unverified;
  try it on one account and look at its Page.
- **YouTube Shorts**: `src/publishers/youtube.py` is built and wired (publish/topup/metrics carry the `YT_*` secret
  slots), but **no channel is configured** (only the commented example in accounts.yaml; no `outbox/yto-*` items). The
  old Buffer channels (`nickdotname_yt`, `knick_creates_yt`) are in no live campaign (closequarters is paused; it had 8
  views since September). What turns it on is the operator checklist §5 ([[operator-checklist-2026-11-27]]) and
  [[add-youtube-channel]]: Cloud project + OAuth client (`YT_CLIENT_ID/SECRET`), the API audit form (uploads are private
  until it clears), Brand Account channels, phone verification, `scripts/yt_connect.py <n>`, one accounts.yaml entry
  each. Before the first upload, check the distributor's YouTube Content ID setting for EDUCATION: if Content ID is on,
  allow-list the band's channels there, or every Short gets claimed (monetised by the distributor, or blocked if over a
  minute with a claim [12]).

## Sources

1. Social Media Today, "Instagram shares algorithm insights" (2025): https://www.socialmediatoday.com/news/instagram-shares-algorithm-insights-2025/738034/
2. Instagram for Creators, "Recommendations and originality": https://creators.instagram.com/blog/recommendations-and-originality
3. TechCrunch, 2026-04-30, "Instagram restricts reach of content aggregators": https://techcrunch.com/2026/04/30/instagram-restricts-reach-of-content-aggregators-in-new-crackdown/
4. Instagram, "Breaking down how Instagram Search works": https://about.instagram.com/blog/announcements/break-down-how-instagram-search-works/
5. Business Today, 2025-12-19, Instagram limits hashtags to five: https://www.businesstoday.in/technology/news/story/no-more-hashtag-stuffing-instagram-limits-hashtag-usage-to-just-5-per-reel-and-post-507444-2025-12-19
6. Buffer, "Instagram SEO / search": https://buffer.com/library/instagram-search/
7. Meta, IG User Media (container creation) reference: https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media
8. Meta, "Trial reels" (2024-12): https://about.fb.com/news/2024/12/trial-reels-try-content-non-followers-first/
9. Buffer, best time to post on Instagram (9.6M posts): https://buffer.com/resources/when-is-the-best-time-to-post-on-instagram
10. Meta, Reels publishing for Pages: https://developers.facebook.com/docs/video-api/guides/reels-publishing
11. YouTube Help, "Manage Shorts as a rights holder": https://support.google.com/youtube/answer/13053317
12. YouTube Help, "Music eligibility for YouTube Shorts": https://support.google.com/youtube/answer/13486873
