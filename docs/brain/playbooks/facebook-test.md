# Playbook: digital.petri.dish on Facebook, a two-week test

Back to [[README]] · [[accounts]] · [[research/discoverability]]. Dylan, 2026-12-27, on trying petri alone for two weeks:
"Sure do it". Code: `scripts/fb_mirror.py`, `.github/workflows/fb_mirror.yml`, `cqconnect/facebook.json` (the switch),
`cqconnect/facebook_posts.json` (what went out, with its numbers).

## The plan
- **Two a day**, 13:00 and 20:00 New York, 28 posts, then it stops by itself (`days: 14`).
- **Only videos that already did well on Instagram** (1,000 views or more), most watched first: sand, lilac, pink, foam. The same
  dish waits a week, and two posts in a row never show the same material. Films of a series and `sides` stay out.
- **Caption**: Instagram's first line, "🎧 <song> by Close Quarters, from the album EDUCATION", three tags, one of them
  #simulation. No Instagram @ (it leads nowhere on Facebook), no link.
- **What it is measured against**: petri's own first two weeks on Instagram (11-24 to 12-07): 36 posts, median 232 views, 9 of 36
  past 1,000. A Page with no followers should not be held against today's Instagram page.
  - **add pages**: a quarter of the posts or more pass 1,000 views (7 of 28)
  - **stop**: 2 of 28 or fewer do
  - in between: two more weeks
  `fb-mirror` with `do: report` prints it, each video beside its Instagram views.

## What was checked first (2026-12-27)
- **Instagram's own "share reels to Facebook" switch does not cover posts made through the API**: a scheduler's user reports it
  shares only what is posted by hand (community.make.com thread 89050), Metricool lists it as not possible, and petri's Page
  has never had a post. So Facebook needs a publisher of its own.
- **An unpublished Meta app posts to Facebook where only the app's own people can see it** (Meta, "App modes": anything made in
  Development mode "can only be seen by role users"). Ours was unpublished on 12-27. Instagram does not work that way, which
  is why it never showed. Publishing asks for a privacy page: `connect.closequarters.vip/connect/privacy`.
- No App Review: Standard Access covers Pages run by people with a role on the app.
- The Page exists, is empty, and Dylan has full control of it (`ig-check` 12-21: CREATE_CONTENT, MANAGE).
- **AI label**: Meta asks for one on realistic video or sound made or changed digitally. These are drawn dishes with a counter on
  them, made by our own code, not by an AI model, and the caption says simulation: none is set. Look again before adding a page
  whose videos could pass for real.
- Facebook takes 3 to 90 seconds, 9:16, and 30 posts per Page a day through the API.
- Buffer would also work (no app to publish) but its three free channels per login are taken and it reports reach, not views or
  watch time, for Reels.

## Dylan's steps (once, on a computer)
1. developers.facebook.com → **Close Quarters Clip Engine** → App settings → Basic → Privacy policy URL:
   `https://connect.closequarters.vip/connect/privacy` → Save.
2. Use cases → **Add use cases** → Content management → **Manage everything on your Page** → Save. Then Customize on it, and Add
   next to **pages_manage_posts** and **read_insights**.
3. **Publish** (left menu) → Publish.
4. Open **connect.closequarters.vip/connect/fb** → Continue. If it asks which Pages: all current and future ones.

The token lands in `FB_TOKEN` within 15 minutes (`connect.yml`), apart from `IG_TOKEN`; `tokens.yml` keeps it fresh. The page asks
for Page permissions only, so Instagram's token keeps what it has. Run `ig-check` after it all the same.

## Switching it on
1. `cloudflare` workflow (deploys the connect page), before step 4.
2. After step 4: `fb-mirror` with `do: check` (permissions, the Page), then `do: preview`.
3. Dylan's yes to the first posts, then `live: true` in `cqconnect/facebook.json`.
4. After the first post, open its link **signed out**: if it cannot be seen, the app is still unpublished.
To stop at once: `live: false`.

## When something fails
- An upload gets Facebook's id before anything is public, and that id is committed between uploading and publishing. A run that dies
  asks Facebook about the id; it never uploads the same video again.
- Three refusals drop a post (`status: dropped`, with Facebook's words in `error`). A slot more than six hours old is dropped too.
- Code 200 or 10: the permission is missing or the Page was not ticked: step 4 again. Code 190: the token died, step 4 again.
