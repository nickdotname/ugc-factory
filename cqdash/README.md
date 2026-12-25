# dashboard.closequarters.vip

Every account's schedule and numbers on one page, for Dylan and Nick: what is lined up and when (New York time),
what went out, and how each post did (views, likes, comments, sends, saves, average watch time). Tap a post to watch it.

- `index.html`: the page (no build step). **Pages** (all-time views, today / 7 / 30 days, every page as a row; tap one for
  its posts, best first), **Blew up**, **Posted**, **Up next**, and a switch for All / Instagram / YouTube / TikTok.
- `d/`: the small files the page loads, one per screen and one per page (`scripts/dash_pages.py` says what each holds).
- `views.json`: each page's all-time views at the end of each New York day, which is what "last 7 days" is counted from.
- `links.json`: each post's address on Instagram (`scripts/dash_links.py`, filled a few posts per run).
- `data.json`: everything of the last 60 days in one file, for the jobs that read it. The page does not load it any more.
  Rewritten, like `d/`, by `scripts/dash_data.py` at the end of every publish run.
- `followers.json`: one row per account per day (followers, following, posts), 90 days, appended by the same script.
- `worker.js`: the Cloudflare Worker on the domain. It serves `index.html` and `data.json` from `main` (the page fetches
  `d/` from GitHub's raw address itself, so the Worker needs no redeploy), so merging a change here is all
  it takes to update the page.

Sign-in is **Cloudflare Access** on the domain, with a policy that allows only the two of us by email (a one-time code
is mailed at each sign-in). The emails live in that policy, not in this public repository. To add or remove someone:
Cloudflare → Zero Trust → Access controls → Applications → dashboard → Policies (policy "Dylan and Nick only"). Login method: One-time PIN.

Everything shown is already in this repository (it is public): the page puts it in one place, it does not reveal more.
