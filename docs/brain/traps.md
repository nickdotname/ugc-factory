# Traps: what broke, why, and the fix

Back to [[README]]. The older Clubs-era traps are in `CONTEXT.md` §7 and `HANDOFF.md` §5.

## Meta / Instagram accounts

- 2026-12-24, the show, two faults in one file that looked finished. (1) **It had no ending:** the band's line comes at 23.8 s of the song but at 30.8 s of the episode, so the music had to start 7 s before the song does; ffmpeg took the negative `-ss` silently, the singing was 7 s off its lyrics and `-shortest` cut the picture to the short sound. `lead_in()` in studio/show_video.py fills those seconds on the beat, and the finished file's frames are counted. (2) **Three torn frames** (black at the bottom) from HyperFrames, exit 0, at the same place on the runner every time and not in another cut on another machine: a stretch that `faults()` finds is drawn again in halves. Day 4 tore four more, at every try again, and a pose that is still torn in the smallest piece is now held over from its neighbour (`mend()`).
- **An account must be Creator (professional) and linked to a Facebook Page before the API can see it.** Signing up
  isn't enough. `business_discovery` finds any professional account (handy for its id); `me/accounts` only shows
  Pages the app was granted.
- **Popups die if you touch their opener.** "Connect Instagram" on a Page, and "Generate Access Token" in the Graph
  API Explorer, open a popup that reports back to the tab that opened it. Reloading or navigating that tab before
  the popup finishes loses the result silently ("No Instagram connected"). Start the flow, then only *look*.
- **The Instagram popup uses whichever Instagram account the browser is logged into.** With several accounts in
  one Chrome, it will offer the wrong one. Log the right account into instagram.com first, or choose
  "Use another profile" / "Switch accounts".
- **Login challenges go to the contact points on the account's own Meta Accounts Center**, which may differ from
  your Facebook account's (vintage's offered a relative's number until Dylan confirmed his own).
- **Linking a Page from the Instagram phone app** ("Edit profile → Facebook Page") failed with "Something went
  wrong"; the web flow from the Page's Settings → Linked accounts worked.
- **Granting the app:** choose "Opt in to all current and future Pages / Instagram accounts" so new accounts need
  no re-grant (done 2026-11-23). After any grant, refresh `IG_TOKEN` (Explorer → Copy token → Debugger → Extend).
- **Pages are created under Dylan's Facebook** even for Nick's account, so one token covers every account.
- **Facebook caps new Pages per profile.** After several in a day, "Create Page" does nothing on screen; the
  response says "You have created too many Pages recently." Wait a day, or have Nick create the Page and give
  Dylan full control (Page settings → Page access), then link it from Dylan's side as usual.
- **"Opt in to future accounts" isn't enough for a brand-new Page:** `me/accounts` didn't list Tiny Code until
  Generate Access Token was run again and the new Page and account were ticked; then refresh `IG_TOKEN`.

## Repeats
- 2026-12-24, the L train rendered two nights running and posted twice in two days. Two holes, one after the other. (1) **A menu of one is never asked for:** `held` had the L made and only the 7 left; `choose()` and `freshen()` pass over a knob with a single option, so the renderer was asked for nothing, rolled its own dice over both films and drew the L. `last_one()` in nightly.py now asks by name, and a film `held` has ever made is dropped if it is drawn again. (2) **The booking hold shrinks with the menu:** with two subjects a subject's hold is (2 - 1) / posts a day, so a day, not `REPEAT_NIGHTS`. The hold stays (pages with short menus would post nothing), and what looks the same has its own week (`src/lookalike.py`).

## Queue and posting

- **Render before studio = an empty day a day later.** Render is demand-driven; it used to run before the nightly
  studio, so new videos waited a day. Render now runs at 08:30 UTC, after studio (06:45).
- **Studio running past the 08:30 render = an empty day for whoever finished last.** Studio grew to ~1 h 50 min
  (12-10 ended 08:36, 12-14 08:35), so the pages it draws last (circle_atlas, stare_lab, notes) were uploaded after
  their render had looked: 2026-12-14 circle_atlas had nothing to book and @fourier.reveal missed a slot. Render's
  `discover` job now waits (up to an hour) while the latest studio run is queued or in progress.
  **The wait alone did not help (2026-12-16):** a dispatched run's jobs check out the commit it was dispatched at, so
  render (dispatched 08:31, after waiting until 08:43) read the 08:12 `recipes.json`, without the clips studio pushed at
  08:42. A clip with no recipe has no style, so `style_quota` fell back to old clips and render dropped them all as
  repeats (`repeat_dropped ... kept: 0`) on nine campaigns; stare_lab booked nothing and @eye.trick.lab went quiet.
  Render's checkouts now take the branch tip (`ref: ${{ github.ref_name }}`).
  **And the wait has a limit (2026-12-22):** the nightly ran to 11:06, render gave up waiting at 09:33 and rendered 20 videos whose
  recipes were pushed only at 11:06. With no style on record they took the page's general caption, and mazerun, sinksort and downhill
  counted as short although their clips were picked. nightly now pushes recipes page by page, render waits for *any* studio run (it
  only looked at the newest), and nostalgia and algo_races have runners of their own.
- **Double-booked minutes.** A hand-run render plus already-booked posts produced two posts on one minute; topup
  now also avoids minutes the network already holds (`scheduled_slots`).
- **One exhausted creative used to fail the whole campaign**, and one too-short clip failed the render; both are
  now skipped (`creative_exhausted`, `item_rejected`).
- **The same post sent twice.** A run that waits its turn behind another sender (fact reel, carousel, the run
  before it) is checked out at the commit that *started* it, so a post the earlier job just sent still read as
  unsent and went out again; the two then changed the same outbox file, the push failed, and every other post that
  run had sent lost its record and was sent again five minutes later. It happened three times (Nov 21 13:00 and
  22:15, Nov 24 10:55 New York; seven extra posts). `publish-due` now pulls the branch before reading the outbox
  (`vcs.sync`), pushes a `publishing` claim for each post before asking Instagram to publish it, and pushes the
  result straight after with `vcs.record`, which cannot be refused. A failed `publish.yml` run is the sign to look
  for: `gh api '...workflows/publish.yml/runs?status=failure'`.
- **GitHub cron is late and skips.** The 5-minute clock is a Cloudflare Worker; GitHub's cron is only the backup.
  Cloudflare's settings UI needs its "Unsaved changes → Save" bar clicked or nothing changes.
- **"Base branch was modified"** when merging: refresh the PR page and merge again.
- **Overnight looks empty by design:** posting windows are daytime, and the queue only holds about a day ahead
  (`max_backlog_days: 1`), so the dashboard rarely shows more than tomorrow.
- **A lone 502 from the media site failed a whole campaign's topup** (retro_arcade, 04:00 New York, 2026-11-24: `MediaStoreError ... not publicly readable (HTTP 502)`; the same video posted fine that afternoon). `assert_publicly_readable` (src/assets.py) now asks again after 4 s and 12 s on 5xx, 429 or a dropped connection; 401/403/404 still stop at once.

## Studio and media

- Cloud sessions can't download from archive.org / Wikimedia; GitHub Actions can. Get footage via the releases.
- `prep_song.py` writes .flac stems and a symlinked master.wav; the renderers want .ogg. Convert, then run
  `beatmap.py` (it needs `stems/Drums.ogg`).
- Fonts: the serif (Fraunces) has no ♪; credits use DejaVuSans.
- OpenCV `remap` wants float32 maps: numpy float64 maths silently upcasts and crashes it.
- GitHub concurrency groups keep one running and **one** pending run: dispatching the same workflow three times
  drops the middle one.
- **Two campaigns on one Buffer channel starve each other**: the cap (`max_buffer_queue`, Buffer's ten) is the
  channel's, and whichever campaign tops up first fills it. Give each a `posting.buffer_share`.
- Old CI renders occasionally segfault when four run in parallel; nightly retries a failed render alone.
- **Every lyric/cut-out render segfaults in `librosa.util.peak_pick`** (even retried alone): librosa caches its
  compiled helpers on disk, and renders starting at the same moment wrote that cache together and broke it.
  nightly.py now builds it once in a single process (`NUMBA_CACHE_DIR` of the run's own) before any render.
- **A song's stems can be shorter than its master** (four songs stop at 100 s). Anything reading stems past
  their end gets silence: use `beat.stretch`, which falls back to the master.

- **Lyrics late at every line change (fixed 2026-11-24).** lyric_video, type and psy picked the line on screen as
  the *first* line still within 0.25 s of its end (cursor: 0.5 s). Lines are mostly back to back, so the old line
  held the screen and the new line's first word came up ~0.28 s late on 449 of 676 line changes. The latest line
  that has started now wins.
- **Stems cut at 100 s.** Four songs' stems stopped at 1:40 while the master ran on, so their lines.json after that
  was evenly spaced guesses (end 99.99) on silence. Re-separated from the master with the same model (2_HP-UVR;
  the first 100 s match the old stems at correlation 0.97–1.0, lag 0) and re-aligned.
- **audio-separator and Whisper medium each want ~3 GB.** Run them one after another in a cloud session, never
  together, or the memory cgroup kills one silently.

## apt hangs on the hosted runners

`sudo apt-get install ffmpeg` sometimes sits for an hour with no output (seen on four jobs on 2026-11-24). The job
shows "Install ffmpeg: in progress" and nothing else. Cancelling and re-running always worked. Workflows now call
`bash scripts/apt_install.sh <packages>`, which gives each try a few minutes and retries three times. If a job is
stuck on any other step for more than ten minutes, cancel it and dispatch it again; the jobs are safe to re-run.
2026-12-22: three tries were not enough four times in two weeks, and on a slow day the step took up to 15 minutes in jobs
that worked. render, studio and preflight now use `.github/actions/apt`, which keeps the .deb files in the Actions cache per
runner image: only the first job on a new image asks a mirror. A run for one campaign starts that job only, and paused campaigns
start none (`scripts/campaigns.py`; a one-page render used to start 40 jobs that each installed ffmpeg).

## The same text-page line twice (2026-11-24)
Videos of one night render in parallel before recipes.json is written, so a renderer that avoids reuse by reading recipes cannot see the other videos of the same night. Choose no-repeat subjects in `nightly.py` (see `fresh_line`), not in the renderer.

## Unified-login accounts had no numbers (2026-11-25)
The five accounts with no Facebook Page (algorithm.races, 8bit.tests, moth.ate.my.notes, grip.tape.thoughts,
crying.in.trader.joes) posted fine but every insights call said "(#10) Application does not have permission".
The app had never been given `instagram_business_manage_insights` (Use cases > Instagram API > Permissions and
features). Added; their tokens had to be generated again to carry it. Those tokens last 60 days:
`.github/workflows/tokens.yml` refreshes them on the 1st and 15th and writes them back (needs `SECRETS_PAT`).
**2026-12-14: still no numbers on any of the ten `IG_TOKEN_2..11` accounts.** A refresh keeps a token's old scopes; each
token has to be generated again in the app dashboard after the permission was added. Check: the metrics job log shows
`instagram_insights_unavailable ... (#10)` for every post of the account.

## Back-to-back posts on one account (2026-11-25)
Reels, carousels and fact reels are queued by separate jobs, so one account sometimes posted twice within minutes.
77 posts went out under 45 minutes after the account's previous one; their median was 72 views against 89 for the
rest. `publish_due` now holds a post while its account's last publish is under `MIN_GAP` (60 min) old.

## Tokens without pasting: "Connect Instagram" (2026-11-25)
`connect.closequarters.vip/connect?u=<handle>` (its own subdomain: the apex is served by Vercel, so a route there never reaches the worker) (Cloudflare Worker `cq-connect`, code in `cqconnect/worker.js`) runs the app's
Unified login. The token it gets back is made long-lived, checked against the handle, encrypted to
`cqconnect/public.pem` and held in KV; `connect.yml` (every 15 min) decrypts it with `CONNECT_PRIVATE_KEY` and saves
it as the account's secret (accounts.yaml channel_id, else `cqconnect/slots.json`). Nobody sees a token. Token slots
are IG_TOKEN..IG_TOKEN_16, all passed by every workflow, so a new account never needs a workflow edit.
Also: a YAML plain scalar may not contain ": " — `run: grep -q "style: lowpoly" ...` made studio.yml unreadable and
every studio run failed with zero jobs until it became a block scalar.

- **No Instagram password needed for a page linked to a Facebook Page** (2026-12-30): the connect link opens Facebook's own dialog; logged into Dylan's Facebook, portfolio
  "Close Quarters" → the account is in the list under Other Portfolios. That token belongs to the portfolio, so `/me` names nobody: `whoIs` asks for the account the link was made for.
- The connect link only fills IG_TOKEN_2 and up. IG_TOKEN is one Facebook token shared by 17 pages; the pickup refuses to overwrite it, and tokens.yml keeps it fresh instead.
- **Tokens without anyone pasting:** `scripts/page_tokens.py` (in tokens.yml, weekly and twice a month) reads
  `me/accounts` with IG_TOKEN and stores never-expiring Page tokens as `IG_PAGE_TOKENS` (JSON, IG id -> token).
  The publisher prefers them. A Page token from a long-lived user token does not expire, and needs no app secret.
  So any account linked to a Facebook Page is covered with no login; Instagram-login (Unified) accounts are not.
- **Connect link "App not active":** `display=page&prompt=login` sends Meta's dialog to business.facebook.com, which shows
  "App not active" for an unpublished app. `display=popup` on www.facebook.com works. New Instagram accounts are not in
  the asset picker until linked: use its "connect a pro account" link and sign in as that account.

## A new campaign's queue.json must carry generated_at (2026-11-25)
The five pages wired on 2026-11-25 were given `{"items": []}` as queue.json. `load_queue` refuses a queue without
`generated_at` (on purpose: it never "recovers" a queue), so render and topup failed for them and nothing posted for
a day. Start a new campaign with `{"generated_at": "1970-01-01T00:00:00Z", "items": []}`, or with no queue.json at all.

## bpy segfaults on the runner without EGL/Mesa (2026-11-25)
The low-poly page's Workbench renderer needs an OpenGL context. GitHub's runner has no libEGL/Mesa, so bpy crashed on
the first frame ("Extension modules: ..." and exit 1). `studio.yml` installs libegl1, libgl1 and libgl1-mesa-dri
before bpy.

## The clock's dispatch can get a 500 (2026-11-25)
At 06:45 UTC GitHub answered the studio dispatch with HTTP 500, so no new videos were made that night and the
accounts with small libraries (illusions, petri, cinema, races, notes) ran dry the next day. `publish.yml` now retries
`gh workflow run` up to five times.

## Originality notice on vintage.media.archive (2026-11-25)
Instagram: "Content you recently shared may go against our originality guidelines and affect your account." The
account cuts famous public-domain films (Nosferatu, Chaplin, Man Ray) with a grade and a frame. Those films are uploaded
everywhere, and a tint and a gate do not stop a match: public domain is not "original" to Instagram. Paused (paused:
true, per_night 0). Loose Change's drop on Nov 17 looked the same. glitch.archive.exe and ascii.cinema.tty use the same
library but change every pixel (datamosh, ASCII), so they are less exposed; watch them.
Fixed the same day: vintage now redraws every frame as ink line art (studio/vintage_video.py, look=ink), into new libraries (assets-vintage_ink-<song>) so no old print-look clip can be posted.

## Two top-ups at once double-booked every video (2026-11-26)
topup.yml had its own cron (47 */4) as well as the clock's 09:00 dispatch: at 08:56 and 09:01 UTC two top-ups ran and
both booked the same rendered videos, 52 duplicate bookings across the network; eye.trick.lab and fourier.reveal
each posted the same video twice an hour apart before it was caught. Fixed three ways: the cron is gone (the clock
alone starts top-ups), the Instagram publisher holds a video only once per account (create_post returns the
existing booking), and publish-due never sends a video the account has already posted. The 52 duplicates were set
to failed, not deleted.

## Found by the 2026-11-26 review (fixed 2026-11-27)

- **A boost is not a quota.** cq_band's `favour_styles {cutout: 3}` never got the cutout style posted: the selector's
  performance medians favoured the older band clips (27 cutouts rendered, at most 3 posted). `selection.style_quota`
  (src/cli.py) now reserves slots per style, never-posted clips first; a boost only tilts what is left.
- **Our own first comment is a comment.** `talk = comments / reach` in learn.py rewarded the lowest-reach posts because
  every post carries exactly one comment, ours. `OWN_COMMENTS` is subtracted and no campaign scores talk by default.
- **Trial reels on the destination account.** 53 of 54 band posts were trials: hidden from followers and off the grid.
  Trial is for a risky format on a niche page, never for the account every credit points at.
- **A denied insights call was a warning.** Ten accounts posted for days with no numbers while metrics stayed green;
  `insights_denied` now turns the campaign red (`::error::`) and `scripts/ig_check.py` prints each token's permissions.
- **A title filter is not a trademark filter.** Steamboat Willie passed `footage.TRADEMARK` because the title lacks
  "mickey"; toons entries are now also judged by year (≤ 1930) and the two films are named in the pattern.
- **Retire stops rendering, not posting.** A retired knob value stays in the library until its clips are used up (liminal's
  office/pool rooms posted two days after being retired); purge the library or wait it out. *Fixed 2026-11-29:* render
  and topup now skip such clips (`src/cli.py _retired_clips`); what is already in `outbox/` still has to be cancelled.
## glitch, vintage and petri went quiet (2026-11-26/27)
Three accounts posted nothing for a day and a half. Two separate bugs, plus small libraries:
- **glitch.archive.exe:** since the `clean` opener (2026-11-25, weighted 3:1) the mosh accumulator was never set
  before the first cut, so `cv2.remap` got an empty image and every clean-opener render crashed (studio's red X on
  27 Nov: `FAIL suspended_s05_glitch`). A cut now starts its melt from the clean frame that was on screen.
- **vintage.media.archive:** the ink libraries (`assets-vintage_ink-<song>`) started numbering at `hook_01`, the
  same names the old print-look library had already posted. History is keyed by creative + file name, so render
  read every new ink clip as a repeat (`repeat_dropped ... kept 0`). Ingest now counts the creative's posted names as
  taken, so a new library continues the numbering. The two ink clips already uploaded as hook_01/02 stay blocked;
  fresh ones get hook_03 and up.
- **petri / glitch / vintage** make one video a night when the 3-night subject rule finds nothing fresh, so one
  crash or one repeat empties the queue. Watch these three first in a health check.

## An account that "does not exist" (2026-11-27, @math.explainers)
Publisher error `Object with ID '<ig id>' does not exist, cannot be loaded due to missing permissions` while other
accounts on the same `IG_TOKEN` post fine, and instagram.com/<handle> says "Profile isn't available": the account was
removed, disabled or renamed on Instagram (or unlinked from its Page). Not a token problem. Pause its campaign and the
nightly target, then ask the operator to open the account in the app (appeal, reactivate, or relink the Page).

## Render made the videos but the queue never reached main (2026-11-28)
- Symptom: an account has nothing booked today; topup logs `queue_empty` for its campaign although `render.yml`
  was green and the render release (`render-<c>-<date>`) has the new mp4s. No `render: <c> <date>` commit on main.
- Cause: the matrix jobs' inline push loop (`for i in 1 2 3 4; do git push && break; git pull --rebase; done`)
  rebased after the 4th rejection and stopped without pushing, and the step still exited 0. With ~40 campaigns
  committing at once, ascii_art, cq_producer, rocket_league and tiny_code lost their renders.
- Fix: every committing matrix job (render, metrics, analytics, queue) now calls `scripts/push_retry.sh`:
  up to 12 attempts with a spread-out sleep, and the step **fails** (red) if the commit never lands.
- Recovery: re-dispatch `render.yml` with `campaign=<c>`, then `topup.yml`.
- **2026-12-22: the retry itself took 2 to 12 minutes.** Its bare `git pull --rebase` on a depth-1 checkout fetched every branch
  (~500, with history) and every release tag. A render job spent 50 s rendering and 5 min committing; metrics, one campaign
  after another, ran 2 to 4 hours with 3 hours between starts, so the next run overlapped it and 32 commits in two days were lost
  to a conflict in `posts.json` (each job read the commit its run was dispatched at). `push_retry.sh` now fetches its own branch
  only, no tags, and metrics, topup, analytics and queue check out the branch tip. `tests/test_push_retry.py` fails a workflow
  that pulls without naming a branch.

## 2026-11-29: studio died on ascii ("dict() got multiple values for keyword argument 'clean'")
`nightly.choose` merged the renderer's odds, the hand `PRIOR` and the learned stats with `dict(a, **b, **c)`, which
raises when b and c share a key. ascii's `clean` layout is in `PRIOR` and, once it had posted, in the learned stats,
so the 29 Nov studio run stopped at ascii and every campaign after it got no new videos. Fixed with a dict literal
(`{**a, **b, **c}`: later beliefs win). Test: `test_choose_merges_renderer_odds_hand_prior_and_stats_on_the_same_option`.

## Found by the 2026-11-29 account review (fixed the same day)
- **Library stock outlived its retire.** `retire:` in nightly.yaml and a dropped style (`per_night: 0`, or no target at
  all, like psy's collage) only stopped new renders; render kept picking old clips (psy spiral/collage booked through
  12-04, nostalgia school/hotel tapes, physics square, tinycode ridges). `_retired_clips` reads nightly.yaml and the
  recipes: render leaves those clips out, topup cancels any still queued. A paused target, or `keep_stock: true`, keeps
  its stock.
- **A quota that the selector could overrun.** cq_band's quota (lofi 1 / cutout 1 / cursor 1 / mv 1) reserved slots,
  but when a style was short the ordinary selector filled its slot with anything (11-30: cutout 2 + band 2). A quota
  style now gets its slots and no more (`_beyond_quota`); on close__quarters a short style leaves the slot empty.
- **`repeats: false` only as strong as the stored hash.** History entries from the 11-22 band library rebuild were
  hashed with the caption in; under `dedupe_on: [hook]` they matched nothing, so only the 4-day hook cooldown kept a
  clip off, and after it the clip came back (close__quarters Myth of Sisyphus hook_01: 54 views, then 0). Render
  re-hashes every entry since recipes.json `since` under today's dedupe rules (`_rehashed`).
- **`plan.caption` is a font on band/producer.** `_clip_cards` opened two dylancantor23 captions with "inter" and
  "anton". Only the text pages' styles (`TEXT_CARD_STYLES`) carry a card now.
- **Same-night renders could not see each other's footage.** All of a night's videos got the same CQ_USED file, so two
  glitch videos showed the same 3.1 s of a Shuttle launch. Styles in nightly's `SHOWS_FOOTAGE` render one at a time and
  the record grows after each.
- **One crashing target emptied the rest of the night.** `run_target` now wraps each nightly.yaml target; this is why
  eye.trick.lab's `hue` never rendered: it reached main with PR #199 (11-29 03:58 UTC), and that night's studio died at
  ascii, before stare_lab. Rendered locally it works (`--only stare_lab`).
- **The drug filter reached main late.** psychedelic.station's "acid professor" (11-27) and "part 2 of ... LSD" (11-28)
  reels went out because `DRUGS` sat on the PR #199 branch until 11-29 03:58 UTC. It now also reads a spec's slug, reel
  hook and caption, and names the subject words (psychedelics, hallucinogens, mescaline...), not bystanders like CIA.

## A page left out of the studio re-run (2026-11-29, @dining.hall.philosopher)
- After the ascii crash the studio was re-run one campaign at a time, and notes_college (also notes_him, circle_atlas)
  was never run. Its library held only posted text cards, render dropped both as repeats (`repeat_dropped kept: 0`),
  and topup found nothing (`available: 0`, `queue_empty`): the page missed its 29 Nov morning slot.
- When re-running studio by hand, run **every** target (blank campaign) or tick off each one in `nightly.yaml`.
- `topup.yml` and `render.yml` dispatched by hand default to `dry_run: true`. Render still commits the queue, but a dry
  top-up books nothing (`dry_run_enabled` in its log). Dispatch topup with `dry_run=false`.

## Two courts in one night (2026-11-29, ascii.terminal.dreams)
- **A forced knob the renderer no longer has is ignored, silently.** recipes.json's `menu` only ever grows, so it still
  listed `fireworks` (dropped from ascii_video.py on 11-24). freshen asked the night's third video for fireworks;
  `knobs.pick` did not find it and drew its own scene, court (weight 5), which the second video had already been
  given. Two court videos went out the same day (one cancelled by PR #212). nightly now picks from `offered()` (the
  latest render's menu, `offers`, or the renderer's `odds`), drops any render whose recorded subject differs from the
  one asked and is recent (`drew_other`), and knobs.pick prints when a forced option is missing. The same stale
  options sat in cinema, glitch, type and tests8 menus.
- **nightly keeps one night apart; topup keeps the account apart.** `_without_repeats` (src/cli.py) reads SUBJECT and
  REPEAT_NIGHTS from studio/nightly.py and will not book a clip whose subject the account published or queued in the
  window (outbox status queued/publishing/published; a Buffer post by when it was booked) or that the same batch
  already books. A held clip stays pending until the window passes.
- **A subject hold is measured from the slot, not from now.** With `distinct` subjects at `per_day` a day the hold is
  (distinct - 1) / per_day days; measured back from a 09:00 top-up it also covered the evening before, so a page
  posting 5 a day from its last day's 5 subjects booked none for slots a full day after them (2026-12-07:
  ascii.terminal.dreams 0 of 8). `_without_repeats(slots=)` ends each clip's window at the slot it will take
  (`_free_slots`), with an hour's grace for posts that go out a few minutes late.
- **The same subject can still look like a rerun.** Every court was the same clay court from the same corner (7,656
  voxels every time). Pixel worlds now vary per seed (`vary()` in each scene, the engine's camera corner and zoom).
  These are not knobs, so the learner cannot score them; they are recorded in `plan.looks` if they need judging later.
  Never mirror a world with lettering on it (`MIRROR = False`: the subway sign read backwards).
- **A caption bank must be true of every video it can land on.** ascii's one bank said "letters" and "light source"
  under voxel worlds. Split banks by what the video is (`captions/<style>-<value>.txt` for a BANK_KNOBS value) and
  test the words. (glitch's datamosh lines are true everywhere: every cut melts, whatever `main` adds on top.)
- **An illusion must survive phone size and IG compression; check a compressed frame.** hue's confetti looked fine
  as a full-size PNG to whoever built it, but on a phone, after Instagram's re-encode, the dots were plain grey and
  a commenter said we forgot the illusion. Before an illusion style goes out, encode a frame at a low bitrate and
  scaled to 720 (`ffmpeg ... -vf scale=720:1280 -crf 32 -pix_fmt yuv420p`), look at it at phone size, and build it
  from the strongest known construction ([[research/munker]]), not a sketch of it.

## A job uploads first and commits its list last (2026-12-08)

art.yml uploads pictures to the `art-library` release, then commits `studio/art/index.json`. On 2026-11-25 three runs overlapped with other pushes, one index commit was lost without an error, and 39 works (every oil painting we had) sat in the release for two weeks with nothing listing them. Fix: `studio/art.py adopt` re-lists orphans on every fetch, and the commit step now exits 1 when the push fails. Check for the same shape wherever a job writes to a release and to the repo: compare the release's asset count with the index now and then (`gh api repos/.../releases/tags/art-library --jq '.assets|length'`).

## A no-repeat subject that is also a footage source can deadlock (2026-12-09)
glitch's SUBJECT was `source`. After a space night the only fresh source was rocket, which glitch.archive had shown in
full, so nightly forced rocket and the renderer skipped (exit 3), night after night, until the page had nothing booked.
A footage renderer that keeps its own never-re-show record (studio/used.py) should not also have its source as the
subject; and a renderer must fall back to another source rather than skip when a forced one is spent.

## Every job shares 1,000 GitHub requests an hour (2026-12-08)

The token Actions gives a job (`GITHUB_TOKEN`) gets 1,000 API requests an hour for the whole repo, not per job. One full preflight run (40 campaigns, each asking for every creative's library) uses about 600. On 2026-12-08 three pull requests were opened in 25 minutes, each also started by hand (the `pull_request` run starts by itself: a hand dispatch doubles it), and the hour was spent: the art fetch was refused three times, a metrics start was refused, and `config` jobs failed with "GitHub rate limit exhausted". The night's studio, render and topup are started by `publish.yml` with the same token, so a spent hour at 06:45 UTC means no new videos.

- Never dispatch `preflight.yml` by hand for a pull request: it is already running. Read the `tests` check on the PR's head commit.
- A pull request, and the push that merges it, now check only the campaigns the change touches (`scripts/preflight_scope.py`; none for a renderer-only change, all for `src/`, `accounts.yaml` or the workflow). A run started by hand still checks all 40, so starting one costs about 600 requests.
- Don't merge between 05:30 and 09:15 UTC (the hour before the studio starts until topup has run), and leave an hour between two merges that each touch `src/`, `accounts.yaml` or the workflow.
- `studio/art.py` waits for the second the allowance comes back (`_wait`) instead of a fixed ten minutes.
- 2026-12-19: the night's studio spent the hour at 09:46 UTC and every ingest after it failed, so petri_dish, illusions, ascii_art, nick_studio and toon_edits rendered and recorded their videos and lost them with the runner (recipes.json says 12-19, the `assets-*` releases don't). `studio/nightly.py` `rate_wait()` now waits for the reset after a failed ingest and tries once more, as long as the run has the time (budget + 30 min). To spot it: a campaign with `nightly` entries for today but no asset uploaded today.
- **The runners are shared too (20 at once, 2026-12-22).** A pull request that touched `src/` started one `config` job per campaign (40);
  with trial renders beside them every runner was taken and the 23:00 publish run waited in line, posts with it. preflight now checks
  the campaigns in one job. Trial workflows (`*-try`) hold runners just the same: run a few at a time around posting hours (17:00-04:00 UTC).
- **2026-12-22: a render run was the biggest spender**: every clip of every library is downloaded, and each was an API call,
  about 2,900 a run. The second render inside the hour (11:47) failed on 19 pages. Clips now come from their public link
  (`browser_download_url`, no API request; the API is the fallback), which leaves the library lists, about 380. (A render job's token read `limit: 5000` on 12-22, not the 1,000 above.) Render also waits up
  to 50 min for the reset (`UGC_RATE_WAIT_SEC` in render.yml) instead of booking nothing. Publish never waits.
- A refused request says so only in its headers (`x-ratelimit-remaining: 0`, `x-ratelimit-reset`); gh prints "API rate limit exceeded for installation".
- The "release not found" answers from `gh release view` / `gh release upload` that evening came inside the same spent hour and were most likely this, not the runner image (fact reels upload with `gh release upload` every day and work). `studio/art.py` was moved to plain REST anyway; `studio/footage.py`, `earthdata.py` and the fact-reel poster still use gh and need no change.

## OpenCV 5 has no face detector (2026-12-10)
- The 12-10 studio run went red on one render: an ascii.cinema.tty band cover (`scene: paris`) crashed in
  `studio/facecheck.py` with `module 'cv2' has no attribute 'CascadeClassifier'`. The runner had installed
  opencv-python-headless 5.1 (unpinned), which moved the Haar cascades out of the main module and requires numpy>=2,
  while kokoro / spaCy later pin numpy back to 1.26 (pip prints the conflict and carries on).
- Every other cv2 call still worked, so only the band pieces (cover scenes education / dance / paris, glitch `source: band`)
  failed, and they fail closed: no face check, no render, nothing posted.
- Fix: `studio/requirements.txt` pins `opencv-python-headless>=4.8,<4.12` (4.11 runs on numpy 1.26 and 2.x).
  Lift the pin only when facecheck has a cascade-free detector and numpy 2 is held across the whole job.

## The two ASCII pages posted the same scene the same day (2026-12-13)

- Symptom (Dylan): "the asciis have been posting duplicates." ascii.terminal.dreams (campaign ascii_art, style
  cover_ascii) and ascii.cinema.tty (campaign ascii_cinema, style cover) draw cover scenes from one shared pool
  (studio/cover_video.py PIECES). The recorded scene knobs showed the same scene on **both pages the same day, every
  day**: earthrise 12-10, rally 12-11, dragon 12-12, starry 12-13. Each page's own freshness was fine (ascii_art ran 12
  distinct scenes in 4 days); they just never saw *each other*.
- Cause: `run_target` built `recent` (what `freshen` avoids) and `drawn` (what `drew_other` drops) from the campaign's
  **own** history only. Two accounts, one pool, independent freshness → daily collisions.
- Fix: `SCENE_SIBLINGS` links the two ASCII campaigns, and `sibling_scenes(camp, today, back=1)` returns the scenes a
  linked page recorded today or the day before. Both `recent` and `drawn` now add those (only when SUBJECT == 'scene').
  Targets render in nightly.yaml order (ascii_art before ascii_cinema), so the page that runs second avoids the first's
  same-day picks; back=1 covers the adjacent day both ways. Test: tests/test_ascii_scene_dedup.py.
- Note: 5 scene-videos a night (cover_ascii 3 + cover 2) from a ~12-scene pool with 2-day cross-memory is tight; when
  the pool is exhausted freshen falls back to least-recently-used (no repeat-of-today, just the oldest). More cover
  scenes would give it room — a reason to keep adding them.

## Copying a reel from a description of it (2026-12-13/14)
Three cuts of the motion illusion and two of the marble board were built from what a screenshot seemed to show, each
shipped, each wrong ("the animals are running, not shaking"; "it doesn't even look like it's moving"). A screenshot holds
no motion. **Before building a format after someone's reel, get the video and measure it**: `cv2.calcOpticalFlowFarneback`
between neighbouring frames (how fast, which way, how uniform), a per-pixel spread over a second (what stays still), a
blown-up crop of two neighbouring frames (what the marks are), the share of black, the colours. Ten minutes; the reel's
field turned out to slide at a constant 10 px a frame with a still texture inside the dog, which none of the guesses were.
Then measure the finished video the same way and put those numbers in the test. And look at a contact sheet of any
figure before it goes into a field: the first animal had legs thinner than the strokes it was meant to be seen through.

## 3D that looks like a programmer made it (2026-12-14)
Blender's Workbench engine (flat shading, no cast light) with untextured primitives reads as a tech demo however it is
graded, and one object turning under a caption is not a video. Both failed with Dylan the day they were made (planet's
first cut; he said the same of what.if.town). What it took: **Cycles** (it runs on the runners' CPUs: ~3 s a picture at
270 x 480 with 8 samples and the denoiser; EEVEE through software GL is three times slower), **a texture on every
surface** (procedural shader nodes cost nothing), **a designed character** with eyes that blink and look, and **a shot
list**: five or six shots of 2 to 3 s, each with something happening in it, cut on beats. Render small and at 15 pictures
a second and scale up with hard pixels: it is the look, and it is what makes Cycles affordable.


## GitHub's backup cron started the 08:30 render twice (2026-12-15)
publish.yml is the clock: only a run in the first 5 minutes of a quarter-hour starts that slot's job, and GitHub's
backup runs (cron :08, :23, :38, :53) were assumed to land outside those windows. On 12-15 the :23 backup started at
08:31, inside the 08:30 slot, so render.yml was dispatched at 08:30 and again at 08:31. The second run queued behind
the first (same concurrency group), then 26 of its jobs failed to rebase their push; nothing was double-booked
(render is demand-driven, top-up holds a video once per account), but the same drift at 06:45 would run studio twice.
Fix: the clock skips a job whose workflow already has a run created in the last 10 minutes (also covers a dispatch
that answered 500 but did start its run).
- **A separated stem is never silent.** Where an instrument is not playing, its stem still holds the bleed of the others,
  10 dB or so under its real level, and an onset picker finds "hits" in it. Judge a stem as playing only against its
  own level across the song (Fixation's drums: -29 dB of bleed against -20 dB of kit), never against an absolute floor;
  where the song has its Ableton project (`beat.project`), take the notes from there. The first `sides` sample put
  "DRUMS" over a stretch with no drums (2026-12-15).
- **`paused: true` on a nightly target does not stop a dispatched run.** `studio.yml` with `campaign=<c>` makes that
  campaign's paused targets too (it is how a ready page gets its first fill). A style that has been turned down has no
  target at all.
- **Two pages, one pool.** When a format is copied to a second page (`cover` → `cover_ascii`, 2026-12-08), split the
  subjects at the same time. ascii.cinema.tty and ascii.terminal.dreams drew the same 13 scenes for a week: near-copies
  on two linked accounts, which is what Instagram's originality ranking demotes, and two pages fishing one audience.

## A bass on its own is silent on a phone (2026-12-16)
"Fix the bass part ... better splitting" on the Talk breakdown. The split was not the fault: htdemucs_ft is the best bass
model the separator offers (12.0 SDR; the others 9.9-12.2) and the stems added back up to the master. Measured, the
bass stem was 70% under 160 Hz and 92% under 320 Hz, strongest at 40 and 82 Hz: a phone speaker plays almost none of
it, so the solo sounded like the song had stopped. The overtones a bass has above that had gone to the `Other` stem with
the guitars. `breakdown_video.overtones` makes them again from the bass stem alone (its low end through a soft curve,
160 Hz-1.2 kHz, at 0.7 of the low end's energy). Lesson: check a solo where it will be played; a stem can be right and
inaudible. The true fix is the real bass track bounced from the song's project, if Dylan exports stems.
## A magic-eye picture with cliff edges tears (2026-12-16)
The "7" posted on rotation.illusions had a band of torn slivers across the picture, exactly as tall as the 7: you could
see where it was without crossing your eyes, and the band made the picture harder to fuse. Cause: `depth_video.py`
copied each pixel from `P - D*z` to its left with `z` a cliff (the `flat` kind; `round` was a square-root dome, just as
steep at its rim). At the shape's left edge the row skipped D px, at its right edge it repeated D px, and both seams
then repeat every P px to the right edge. Fix: the height map's sides never change the repeat by more than 0.4 px per
px (`SLOPE`), the copy blends between two pixels on a slope, and the page off the shape stays exactly flat so the
reveal still cancels to zero. The kinds are now `mesa` and `dome`; `flat` and `round` are retired in nightly.yaml so
stock made the old way is not booked. `tests/test_depth.py` recovers the hidden depth from the finished picture and
checks no column is torn. Lesson: look at the full-size picture, not only the 360-wide sheet, and test the artefact
the viewer sees, not only the reveal.


## A booked Instagram post is cancelled in `outbox/`, not with queue.yml (2026-12-16)
`queue.yml` withdraws what is still in `campaigns/<c>/queue.json`. Once topup has handed a video to the Instagram
publisher its queue item is gone (it is in history.json) and the held post is `outbox/igo-<id>.json`: `queue.yml` then
answers "no queued video has an id starting ...". To pull it, set that file's `"status"` to `"cancelled"` in a PR (what
`InstagramPublisher.delete_post` does), and retire the knob value on the nightly target so the same stock clip is not
booked again.

## A clipped fragment a row reads as machine-written (2026-12-16)
The breakdown's first captions were pairs of clipped fragments ("Now only the bass." / "This was under everything.");
Dylan and Mackey both called the text AI. The reference speaks to the viewer in whole sentences broken over two rows,
about what the sound does to people ("... so you never stop moving"), and gives orders in the game ("Left side, go.").
Write captions as something a person would say out loud to the viewer; let the label name the part.

## studio.yml runs side by side per campaign (2026-12-16)
The concurrency group is `studio-<campaign>` (the nightly is `studio-nightly`). Two dispatches for different pages now
run at once; a dispatch for a page while the nightly is running for every page can make that page's videos twice.
Dispatch per page outside the nightly's hours (06:45-09:00 UTC).

## A trial lane must be read when a clip is booked, not only when it is made (2026-12-16)
`nightly.py lane` stamps plan.trial at render time; stock rendered before a target got `trial:` had no stamp and was
booked as normal reels (physics.bounce.lab marble and smoke, ascii.terminal.dreams cover_ascii scenes). `_trial_clips`
now also asks nightly.yaml. Trials reach only non-followers, so judge them against trials, never against the page's reels.

## Parallel studio runs: the push loop and the API limit (2026-12-16)
Fifteen studio runs at once (one a page) showed two things. 1. The "Record what was made" retry loop died on its first
failed push: `git rebase --abort` exits 128 when no rebase is in progress and the step runs with `bash -e`; now
`|| true`. Two pages' recipes were lost and re-made. 2. All runs share the repo's GitHub API allowance (uploads,
release lookups): nostalgia and illusions hit "rate limit exhausted" after their new video was uploaded. Dispatch at
most ~6 pages at a time, and remember `--count` also makes a page's paused and zero targets.

- **numpy seeds from nightly overflow.** Nightly seeds run to ~10^6; `RandomState(seed * 7919 + i)` passes 2**32 and
  raises. Take any derived seed `% 2**32`. A style choreographed to fixed beats must be in `WHOLE` (studio/nightly.py)
  or nightly hands it a short window and it exits "too short" (2026-12-17: duel, hose).

- **postcard needs the MakeHuman data on the runner.** hero.py reads /tmp/mhdata (studio/planet/mhdata.py pulls it
  from GitHub); the first runner render (2026-12-17) failed with FileNotFoundError base.obj. postcard_render.py now
  pulls it when missing.
- 2026-12-17: one nyc `postcard` video took 67 min on the Actions runner (540x960, 12 samples, ~170 frames). Dropped to 432x768 at 8 samples (the pixel look hides it). If the night still runs long, cache rendered moments instead of rendering every one per video.

## The daily-jobs clock read the time when its step ran, not when the run started (2026-12-18)
publish.yml starts studio, render, topup and metrics from the run in the first 5 minutes of each quarter-hour. It read
`date` at that step, after publishing, replies and the dashboard refresh: on 2026-12-18 the 21:30 run reached the step
at 21:35 and started nothing, so that slot's metrics never ran (the same delay at 06:45 or 08:30 would skip the night's
studio or render). The run now notes its start time in its first step and the slot is taken from that. (The 18:30 slot
was lost the other way: the dispatch got `API rate limit exceeded for installation` five times; see "Parallel studio runs".)

## The publisher's opening `git pull` hung and crashed the run (2026-12-19)
`GitVcs.sync()` pulls before a publish run reads the outbox. From 2026-12-18 23:40 the pull often hung until its
120 s timeout, and `subprocess.TimeoutExpired` crashed the run, which then sent the "publishing to Instagram is failing.
Usually an expired token." alert though Instagram and the token were fine (eleven runs while merges landed, then four
more on a quiet morning, 04:55 to 07:35). Each post went out 5-10 min late on the next run, none missed. Now `sync()`
kills a hung pull after 60 s and tries up to 3 times; if all three hang it raises a plain VcsError.
The same hang hit the pull inside `_push_with_rebase` (a commit rejected because another campaign pushed first):
12:03 top-up, `topup (museum_zoom)` crashed with TimeoutExpired. That pull (and the one in `record()`) now also has a
60 s limit, and a hung pull counts as one failed attempt of the push loop (8 tries), not a crash.
**But the retry itself failed (2026-12-19, 12 publish runs 04:00-16:00):** a timeout kills the `git pull` process
only; the `git fetch` it started keeps running and writes FETCH_HEAD, so the retry's pull saw two merge heads and died
with "fatal: Cannot rebase onto multiple branches" (VcsError, same false alert, posts 5 min late). All three places now
run `git fetch --no-tags` (its own process, killed cleanly; skips the hundreds of release tags) and then
`git rebase --autostash @{upstream}`, which never reads FETCH_HEAD; a fetch that fails (a ref lock) is retried too.
Never go back to `git pull` with a timeout in `src/vcs.py`.

## A bare `git fetch` on a shallow checkout fetches every branch (2026-12-20)
The workflows check out with `fetch-depth: 1`, and `actions/checkout` leaves the default refspec
(`+refs/heads/*:refs/remotes/origin/*`). #444's `git fetch --no-tags` in `src/vcs.py` therefore asked for all ~480
branches, each with its full history behind the shallow tip, out of a 2.7 GB repo: it never finished in 60 s. From
12-19 17:00 most publish runs died in `sync()` (04:00-10:00 UTC on 12-20: none got through), posts went out up to
1.5 h late, two ascii.terminal.dreams posts missed their slot, and the publish run's daily-jobs step never reached
the 21:00/03:00/09:00 top-ups or the night's studio. `vcs.py` (and the web panel) now fetch only the upstream branch
(`origin +refs/heads/main:refs/remotes/origin/main`); `tests/test_vcs_record.py` checks a PR branch is not fetched.
Never add a bare `git fetch`/`git pull` to a job that runs on a shallow checkout: name the branch. The same outage showed the daily-jobs step in `publish.yml` was skipped whenever the publish step failed; it now
runs unless the run was cancelled (`!cancelled()`), so a broken publisher no longer also starves the queue.

## The Worker clock went silent (2026-12-21)
`ugc-publish-timer` stopped starting `publish.yml` after 05:10 UTC; GitHub's backup cron fired only every ~3 h, and its
minutes (:08/:23/:38/:53) never start a daily job, so the 06:30 metrics and 06:45 studio were skipped and the day's posts
would have gone out hours late. Started by hand at 08:08. Backup added: `clock.yml` stays up ~5 h 45 min and, 20 s after
each 5-minute mark, starts `publish.yml` only if no publish run exists from the last 4 minutes (so it is idle while the
Worker works). The Worker itself needs Dylan's Cloudflare sign-in to check (its GitHub token is the usual suspect).
The clock's own cron (`17 */2 * * *`) did not fire either: the 08:20 run ended at 14:06 and nothing published from
14:10 to 16:05 (no posts were due in that gap). Restarted by hand at 16:05; `clock.yml` now starts its next run as
its last step (`if: always()`), held by the `clock` concurrency group until the current one ends, so the backup
clock no longer depends on GitHub's cron while the Worker is down.
It shares the repo's GitHub hour: when the hour is spent (2026-12-22 11:47, two renders) its run check fails, counts as "a run
exists" and starts nothing until the reset (11:45 to 12:05 silent). A hand start with a personal token works meanwhile.

## A slot grid tighter than the hour gap books every second slot (2026-12-21)
Top-up keeps an account's posts an hour apart. 13 a day in a 12:00-23:00 window is a slot every 51 minutes, so each slot was
too close to the one before and every second one was thrown away: petri 6-7 of 13, physics 7 of 13, illusions 6 of 12, 100-110
minutes apart. It looked like a queue-size limit; raising `posting.max_buffer_queue` (#489) changed nothing, because the
fan-out top-up only read the account's own cap (10). Now `_slots_a_day` never makes a grid finer than the gap and
`tests/test_booking_slots.py` fails when a live page asks for more than its window holds.
In the same place: a clip was tried against the first open slot only, and any later booking of its subject blocked it, so
ascii.terminal.dreams booked 0 of 16 waiting clips and physics 1 of 19. `_match_slots` fills slot by slot.

## The learner's scores were off by half a point for five days (2026-12-16 to 12-21)
The change that ranked trials among trials added the "no figure" half point to every normal reel on top of its rank, so the
average score was 0.92 instead of 0.5. nightly's dice (`thompson`) read that as "everything with posts is a sure winner" and
stopped trying new options, and four posts were enough to retire an ordinary one. The trial list held Instagram media ids while
posts are filed under outbox ids, so no trial was ever seen as one. Check: the mean of `stats` in `studio/weights.json`
is about 0.5 on every page, and EXPERIMENTS.md has `trial` rows.

## Views come in two sizes (2026-12-21)
2,158 settled posts, the ten blind pages included (read through Business Discovery): most stop at 100-250 views and the rest go on to
1,000-3,000, few land in between. Nine pages split this way (924 posts). Shuffle tests inside each page, share of the split explained
against what chance alone gives:

| what | explains | chance | |
|---|---|---|---|
| style | 18% | 4% | real |
| style + subject | 40% | 18% | real (algorithm.races: pathfinding 15 of 23 went on, sorting 5 of 25) |
| week, same style | 16% | 5% | real |
| day, same style and week | 41% | 38% | borderline (p 0.05); on 8bit.tests 77% against 42% (p 0.005) |
| hour, same style and week | 36% | 34% | not shown (p 0.14; 21:00 +9 points, 15:00 -9) |
| song, same style and week | 49% | 46% | not shown (p 0.10) |
| gap since the last post, same style and week | 18% | 16% | not shown (p 0.26) |
| trial flag, same style and week | 9% | 9% | not shown (p 0.43, few trials) |

So: count how many posts were sent on (over 800), not only the median, and compare a style with the page's other posts of the same
days. EXPERIMENTS.md does both. Correcting the learner's weights for the day was tried and left out: it did not predict the next six
days better (correlation 0.49 against 0.53, 62 style pairs). what.if.town is not such a page: 2 of 51 posts passed 800, median 194.

## A page answered itself after a rename (2026-12-19 to 12-21)
Of the pages' newest 25 posts, only sonic.dancer and math.explainer had replied to their own song credit (4 each): both had been
renamed and `studio/replies.py` ACCOUNTS still had the old handles. #485 (author id) ended it (last one 01:0x UTC on 12-21, none
since). When a page is renamed, change its handle in ACCOUNTS there, `HANDLES` in dash_data.py and `handle:` in accounts.yaml.
- **2026-12-22: nightly.py used `re` without importing it** (came in with #511, an hour on main) with every test green (tests load its definitions one by one and step over failures). Nothing would have been made for any page that night. Now tests/test_nightly.py checks every name; after any change to nightly.py run `python studio/nightly.py --proof <style>` on a try branch before 06:45 UTC.
- **2026-12-23: `tripintro --frames` rendered the whole video** when the trip was one take (stills only existed for the four-take version), so 20 "contact sheets" were 20 full renders on a runner. Fixed; `--frames auto` = one still a line. If a still takes minutes, check that it is a still.
- **2026-12-22: a close-up framed by an object's nominal size loses its eyes.** `spirit.html` set the camera from the being's scale; a wide face (stone) had its eyes at the frame's edges. Frame by what the shot is OF: measure the eyes (`eyesIn`). Same day: `town-check.yml`'s voiced jobs fail because it installs Kokoro without studio.yml's `pip uninstall ... curated-transformers` (torch.jit.script); it runs on any pushed branch that differs in the town renderer or voice.py.

## A letter picture that looks dark on a phone (2026-12-22)

- `=` and `-` put ink in a third of a 9 x 16 cell, so a fully lit surface was two thirds black stripes: tunnel's art averaged
  24 of 255, 41% of it black. Brightening the colour does not help (the letters were already near full). The colour has to lie
  *behind* the letter (`WASH`, coverviz/page.py), scaled by the letter's own ink. Unscaled at .42, and fed into the glow, it
  turned every scene into blurred pixel art with no letters left: look at a frame at 1080 before raising it.
- cv2 5.0's `putText` only draws on 8-bit pictures: draw the text into a mask and blend it (coverviz/launch.py).
## Try renders (2026-12-22)
- **`anim-try-out` loses files when several helpers publish at once**: publish_try.sh gives up after ten rejected pushes and the job is still green. Push each helper's samples to a branch of its own (`<branch>-out`). Run artifacts can't be downloaded from a cloud session (the storage host is blocked).
- **Try runs share the runners with `publish.yml`**: seven queued render jobs made live posts late. `max-parallel: 2`, one try run at a time, stills locally first.

- **Never `import nightly` in a test or a script**: it is a job, not a module, and starts tonight's rendering (2026-12-22: a test did; it was stopped before anything was uploaded or pushed). Load the one function with `ast`, as tests/test_nightly.py and tests/test_penletter.py do.
## A simulation can die, and the words over it do not know (2026-12-22)
A booked `turing` video was plain orange from 5 s to the end, with "spots.", "scratch it." and "it grows back." over nothing: at that feed and
kill rate the first drops could die out. A renderer that simulates must measure its own payoff (how much of the frame the pattern covers when it
is named) and exit 3 when there is none. Found by looking at the posted file, not by a test.

## A beat tracker that heard 4/3 of the tempo (found and fixed 2026-12-23)
Subway Maintenance was stored as 119.29 BPM: 4/3 of the 90.00 it is played at. `beatmap.py` only searches +-6 BPM around the stored guess, so it could never
get there, and fell back to following the drums ("tracked", R .16), with beats 0.33 to 0.68 s apart and none after 99 s. Measured on the drums stem: a free
scan of 60-200 BPM finds 90.00 (180.00 on the eighths, R .69; 119.29 gives .04), one phase in every 12 s stretch of the 180 s, the kick on 1 and 3 and the snare on 2 and 4
of every bar. `python studio/beatmap.py subway-maintenance@90` wrote it: first downbeat 0.116 s, 270 beats. **`beat_fit` "tracked" with R under .35 means the grid is a
guess.** By the same scan **Notta Problem** (stored 104.72; the drums say 157.00 or its half, 78.5, R .90) and **Silver and Gold** (stored 110.54; 165.04 or
82.52, R .75) are wrong the same way: not changed yet, which of the two tempos is felt as the beat is the band's call. Epilogue, Recess and Passage fit no steady tempo (R under .35).
When you index a grid by frames, use the real hop: 5 ms at 22,050 Hz is 110.25 samples, and rounding it to 110 looked like two missing sixteenths by the end of the song.

- **A black block over a whole three.js frame** (2026-12-23, terra/drops.html): one NaN pixel, spread by the bloom. `pow()` of a number a hair under zero is NaN in GLSL: clamp the base, and clamp what goes into the bloom.
- **`timeout` round a renderer that starts Chrome** (2026-12-23) stops Python only; Chrome and npx go on and hold the job until its own limit. Give the job a short `timeout-minutes` instead.
- **three.js `ShaderPass` copies its uniforms, and a render target's texture cannot be copied: it becomes null and the picture is black, with no error** (2026-12-24, journey_kit.js). Set such textures on `pass.uniforms` after making the pass.
- **Hand-started renders can starve the clock** (2026-12-25): GitHub gives the account a fixed number of runners at once. Several film renders of 8-14 jobs held them all, so publish runs waited 27 minutes, the 06:45 one was cancelled in the queue and the nightly studio never started. Keep film renders to 6 jobs at once and none queued from 06:30 to 07:00 UTC; publish.yml now also starts the studio at 07:15, 07:45 or 08:15 when no run exists since 06:40.
- **The dashboard froze and crashed** (2026-12-25): Posted drew every post at once (2,715 `<video>`, 77,000 elements) and made a new `Intl.DateTimeFormat` for every post for every day in the list, over 100,000 of them; the 5-minute refresh and every return to the tab threw it all away and drew it again. A failed refresh wiped the page. And 879 of 2,639 posted videos had already been deleted with their release, so tapping them opened a black player. The rules that prevent it are in [[dashboard]].

## Cloudflare's 1,000 KV lists a day are for the whole account (2026-12-25)
The dashboard's 5-minute run asked the link worker for `/stats`, 22 lists each: the allowance was gone hours after midnight
UTC, `/connect/pickup` then answered 500 all day (tokens waited until the next day) and bio taps stood still. Now taps are
asked for every 3 hours (`TAPS_EVERY`), and the connect worker also names waiting items in one key it can read without a list.
The connect worker's name in Cloudflare is not `cq-connect`; `scripts/cloudflare_setup.py` finds it by its store.

## Instagram, not our file or Buffer, decides who gets 1080p (2026-12-28, Dylan: "this high def fix we tried to do hasnt worked still")
Read off about 190 public reels in one evening.
- **Seen:** every file we sent was 1080x1920. Every reel under half an hour old was 720p, on five pages that post straight to Instagram; four of the five
  were then seen to change to 1080p 30 to 35 minutes after they were posted, untouched (DheU8FBBa7x, DheWuKugfTA, DheXOP6htl3, DheW8ufhEH8). A reel left at 720p has only Instagram's plain set of versions, a 1080p one its better set.
- **Seen:** views go with it, but are no rule. Of reels with a view count, 0 of 14 under 100 views were 1080p, 51 of 73 with 100-250, 16 of 18 with 250-500,
  54 of 55 above. The odd ones: Gary day 1 with 337 views is 720p, day 4 with 313 is 1080p.
- **Seen:** it happens without Buffer: @close__quarters 10 of 12 at 720p, and psychedelic.station's DhbeZ3WhFhC, 77 s, 522 views, still 720p after a day.
  All six Garys went the same way with the same kind of file, and two are 1080p.
- **Inferred:** Instagram spends its better versions where it expects watching (its head said so in October 2024: a sliding scale, by how much a video is watched).
  What tips one Gary and not another is not known. At 200-350 views, 9 of 9 on the direct pages were 1080p against 1 of 4 on the.loose.change: too few to clear Buffer altogether.
- To read it: signed out, on instagram.com, `fetch('/reel/<code>/', {headers: {Accept: 'text/html'}})`: `original_width`, and the widest `<Representation>`
  (`dash_baseline` = the first, plain set; `vp9` = the better set). Judge a reel's sharpness hours after it is posted, not in the first half hour.
- A finer last encode of ours changes nothing in the 720p version (SSIM .9700 against .9693). What does: a cleaner drawing.
- **three.js: average the samples of a pixel AFTER the light is squeezed.** Gary's scene was drawn in half floats with 4 samples and tone mapped in the finish, so
  a lit sample (2 or 3) beside a dark one won the whole pixel and every edge was a staircase. `clay.html` squeezes by `1 + max` in the material and opens it in the finish.
- **Bumps from `dFdx(height)` come out in 2x2 blocks** (the pixelated make-up of Gary's day 6): work the slope out with the noise (`n4` in `clay.html`) and leave out
  noise finer than a pixel. Asking the height three times looks the same but took 31 minutes for a 19 s part, against 23 this way and about 16 before; the job stops at 60, so an episode is now cut in six.

## The same film twice, because the night was made twice (2026-12-24, found 12-28)
The 06:45 start of the own-runner pages went out twice (06:46 and 06:49 UTC). A campaign's two runs waited for each other, then the second made the
same films from the same seeds and its recipes.json replaced the first's: about ten pages had pairs of one film in their library, one of each with
no recipe. The week between copies (2026-12-26) compares prints of clips that have a recipe, so the other went out a day or two later: 1,977 views then
157, 1,442 then 154, 1,342 then 130. Now: `studio.yml` has a first job, `once` (scripts/studio_once.py), that stands down when the campaign's run of the last six
hours made its videos (`again=yes`, `count` or `set` go past it); booking reads prints of clips without a recipe too; `scripts/print_orphans.py CAMPAIGN
--write` finds such pairs in a library and gives both one print in `studio/prints.json`. Run on physics_sims and lowpoly_stories; the other pages of that night are still to do.
