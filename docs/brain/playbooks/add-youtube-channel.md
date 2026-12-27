# Playbook: add a YouTube channel (direct, no Buffer)

Back to [[README]] · see [[accounts]], [[pipeline]], [[traps]]. The publisher is `src/publishers/youtube.py`; its
posts wait in `outbox/yto-*.json` beside Instagram's and the same `publish.yml` sends them at their slot.

## 0. What Google requires, honestly

Read this before the first channel; several steps take days and the quota numbers disagree between sources.

- **One Cloud project, one OAuth client.** APIs & Services → enable **YouTube Data API v3** → Credentials →
  OAuth client ID, type **Web application** (section 2). Its client id and secret end up as the GitHub secrets
  `YT_CLIENT_ID` and `YT_CLIENT_SECRET`, shared by every channel. The project is `close-quarters-518816`.
- **Consent screen: published, not "Testing".** A Testing screen ends refresh tokens after seven days. It needs a home
  page, a privacy page (`connect.closequarters.vip/connect/privacy`, in `cqconnect/worker.js`) and the domain. Google
  shows "Google hasn't verified this app" to whoever connects a channel: that is us, so Advanced → continue is fine.
- **Public uploads.** Google dropped the rule that locked uploads from unaudited projects to private on 2026-11-02 (read
  2026-12-25). If a public upload still lands private, that rule is why: submit the *Audit and Quota Extension Form*.
- **Quota.** The cached docs say 10,000 units a day per project, 1,600 per upload (six uploads); later reports say
  uploads got a bucket of their own around 100 a day. **The figures conflict: read them in the Cloud Console
  (APIs & Services → YouTube Data API v3 → Quotas) and ask for more on the same form.** The publisher keeps its own
  ledger (`outbox/youtube_quota.json`, YouTube's Pacific day) and refuses to start an upload past the cap; the cap
  defaults to 100 uploads and 10,000 units and is set with the workflow env `YT_DAILY_UPLOADS`. A refusal logs
  `quota_exhausted`; the post waits for the next run.
- **Brand Account channels under one Google login.** youtube.com → avatar → Switch account → View all channels →
  Create a channel. Each is picked in the consent chooser, so each needs its own refresh token (`YT_REFRESH_TOKEN_n`).
- **Verification, once.** One phone number verifies two channels a year, so only @algorithmraces is verified (phone and
  ID, 2026-12-25): YouTube asked for that before a second channel could be made. The rest stay unverified: fewer uploads a
  day and nothing over 15 minutes, which Shorts never need.
- **Handles take no dots** (@algorithmraces). The create form's picture picker cannot be filled from a script; Studio →
  Customization → Profile can.
- **Shorts are detected, not declared:** vertical (or square) and under three minutes. Our renders are 1080x1920 and
  under 60s. No `#Shorts` needed, but it does no harm.
- **Scopes:** `youtube.upload` (the insert) and `youtube.readonly` (the figures). Watch time needs the YouTube
  Analytics API, a different scope and endpoint: not built, see the TODO in the publisher.
- Everything in `CLAUDE.md` still applies: no band footage on niche channels, no bait, public-domain or own footage.

## 1. The channel (operator, ~10 min)
1. Create the Brand Account channel under the band's Google login; handle, picture, description linking the band.
2. No verification (see section 0).
3. In YouTube Studio → Settings → Upload defaults: nothing needed; the publisher sends title, description, tags,
   category 10 (Music), public, not made for kids, on every upload.

## 2. The token (from any phone)
1. Add the channel to `cqconnect/youtube.json` (id, name, next free `YT_REFRESH_TOKEN_n`, 1-30) and merge it.
2. Dylan opens **connect.closequarters.vip/connect/yt**, taps the channel, picks the same channel on Google's list, ticks
   both boxes, Continue. A wrong pick is refused and nothing is kept.
3. The `connect` job (every 15 minutes) saves the token, and the client id and secret, as GitHub secrets.

The worker `cq-connect` needs the secret `YT_CLIENT_SECRET`. The operator pastes it once as a GitHub secret; the
`cloudflare` workflow (dispatch) deploys `cqconnect/worker.js` and hands it over. That job needs the GitHub secret
`CLOUDFLARE_API_TOKEN` (Workers Scripts: Edit; Access: Apps and Policies: Edit). The OAuth client is type **Web application**, redirect
`https://connect.closequarters.vip/connect/yt/callback`. `scripts/yt_connect.py` is the old laptop way and still works
with a Desktop client.

## 3. The repo (PR)
1. `accounts.yaml`:
   ```yaml
   - name: rotation_yt
     network: youtube
     provider: youtube
     api_key_secret: YT_REFRESH_TOKEN_3
     channel_id: UCxxxxxxxxxxxxxxxxxxxxxx     # the id yt_connect.py printed
     post_type: short
     title_strategy: require                 # Shorts show ~40 characters of a 100-character title
     notify_subscribers: false               # on only for a channel posting once or twice a day
     slot_offset_min: 0
   ```
2. `tests/test_accounts.py`: bump the account count.
3. No campaign: `scripts/yt_mirror.py` feeds every channel that is in both `cqconnect/youtube.json` and `accounts.yaml` from
   its page's best Instagram videos. A channel with videos uploaded by hand gets them listed in `cqconnect/youtube_sent.json`.
4. Workflows that build publishers (`publish.yml`, `topup.yml`, `metrics.yml`) need the env lines
   `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN_1` … `YT_REFRESH_TOKEN_30` (and `YT_DAILY_UPLOADS` to change
   the cap). Like the `IG_TOKEN_n` slots, they are named once and never edited per account.
5. Update [[accounts]] and [[log]].

## 4. First posts and checks
- `publish.yml` with `account=rotation_yt`, `dry_run=true` shows what is held. `now=true` sends the earliest.
- The outbox item records `video_id` and `processing` (`processed`, or `uploaded` while YouTube still works).
  `status: failed` with `rejected`/`duplicate` means YouTube refused the file: look at it in Studio.
- Log events: `youtube_post_published`, `quota_exhausted` (the ledger said no), `youtube_quota_refused` (YouTube
  said no: `quotaExceeded` or `uploadLimitExceeded`; the post waits), `youtube_reauth_needed` (names the secret to
  refill with `yt_connect.py`; the channel is skipped until then).
- Private uploads on a public setting mean Google still wants the audit. Nothing in the repo fixes that.
- Figures: `videos.list part=statistics` → views, reactions (likes), comments, into the same `PostMetrics` the
  Instagram posts use. No watch time yet.
