# Learning: how posts steer the next videos

Back to [[README]].

1. **Knobs.** Renderers make every choice through `studio/knobs.py`; each video's knobs are saved in its
   campaign's `recipes.json`, and `menu` there grows as renderers offer new options.
2. **Numbers.** `metrics.yml` / the publisher pull each published post's figures into `campaigns/*/posts.json`
   (views, reach, watch time, skip rate, shares, saves, follows...).
3. **Scores.** `studio/learn.py` ranks each post within its campaign on the signals Instagram ranks Reels by
   (completion carries the most weight), joins it to its recipe, and writes per-option statistics and per-song /
   per-section weights to `studio/weights.json`, retiring options that keep losing.
   A page read only through public figures ([[playbooks/insights-tokens]]) is ranked on views 80% and likes per view 20%.
4. **Choosing.** `studio/nightly.py` picks songs and sections (fewest videos first, weighted by what gets watched),
   then knobs by Thompson sampling over those statistics; 20% of videos (`EXPLORE`) are left entirely to chance so
   new looks keep getting tried. `--set k=v` forces a look for a run (try a new format now).
5. **Cut length.** Videos are the whole stretch, a 10–20 s tight cut from the strongest line, or (picture styles)
   a 6–9 s loop; that choice is learned too (`knob:cut`).

6. **Caption knobs (2026-11-30).** Choices made for the caption at booking, not by a renderer, are recorded on the
   post's queue item and history entry as `caption_knobs` (a clip can go out twice with different captions, so they
   can't live in its recipe). learn.py adds each one as `knob:<name>`, scored like any renderer knob. The first is
   **`kw`**, the search keyword line ([[styles]] "Captions"): `none | line | brackets`, 1:1:1 on its own dice per video
   (`src/captions.py pick_keywords`, seeded by the item id), only on clips whose style has a line in the campaign's
   `keywords.yaml`. The dice don't read weights.json yet: once `knob:kw` has a clear winner (LEARNED.md), lean the draw
   or keep the winner by hand.

7. **Openers (2026-12-02).** Every active picture style tries two or three openers of its own against `none`: what moves
   in the first 1.2 s (a run command typed in, a 3-2-1, a count ticking up, a punch-in...). `studio/opener.py` picks the
   `opener` knob on its own dice (1:1:1, so the renderer's other knobs come out as before) and records it like any knob,
   so learn.py scores `knob:opener` with no change and nightly leans toward winners. Its own metric is the skip rate
   (`held`, 15% of the score); read that column first. Text pages have none. Why and what: [[research/openers]].

8. **Fans (2026-12-07).** The score now has a `fans` term, 15%: (follows + 0.2 × profile visits) per reach, from the
   per-post `follows` / `profile_visits` the publisher now asks Instagram for (`_FAN_INSIGHTS`; Instagram documents them
   for feed posts and stories, not Reels, so an account that refuses them 3 times in a run is not asked again that run).
   Views went 15 → 10% and completion and sends 30 → 25% each. A post without the figures scores the middle on it, so a
   campaign with none is ranked as before on the other 85%. The `credit` knob (the song on screen, [[styles]]) is
   scored like any knob, so the network learns which way of naming the song makes fans.

`studio/tried.json` / `clicks.json` hold side experiments (hooks, link clicks). The dashboard's account cards show
which knob values are winning ([[dashboard]]).

Open PR #75 adds **fresh subjects**: a video's subject knob (math topic, psy field, vintage tint, nyc kind...)
never repeats the account's most recent ones, so a winner can't be posted four times running.

## The trial lane (2026-12-15)
A new style, or a new option of an old one, starts as a **trial reel** on its page: shown to people who do not follow
it, kept off the profile, and added to the profile by Instagram itself if it does well (`trial_graduation:
SS_PERFORMANCE`). In `studio/nightly.yaml` a target takes `trial: true` (every video) or `trial: {knob: [options]}`
(only videos that drew one); `nightly.py lane` writes `plan.trial` into the recipe and the posting core sends those
as trials **on accounts that have trial reels** (accounts.yaml `trial_lane: true`: physics_ig, ascii_ig, tinycode_ig,
since 2026-12-15; Instagram hands the feature out page by page and the operator says which). Everywhere else a marked
video is a normal reel. Trial reels report views like any other, so the learner still sees them. When an option has earned its
place, take it off the `trial` list. Instagram offers trial reels account by account and the API does not say to whom:
a lane trial it refuses is posted as a normal reel (`trial_refused` on the outbox item, `trial_optional` asks for it; a post sent by hand with post_file.yml asks for it since 2026-12-27: one fish video for eye.trick.lab failed at its slot without it); the two band accounts post
trials only and never fall back.

**Through Buffer (@the.loose.change, 2026-12-23).** While the daily show runs, only the show is on that page's grid: every
nick_studio target has `trial: true`, and `trial_lane: true` on `nickdotname_ig` sends them as trials with Buffer's
`trialReelGraduationStrategy: manual` (`automatic` would let Instagram put a good one on the grid). Nothing falls back:
if Buffer refuses it, or keeps it without the trial setting, the post is not made; if Instagram refuses it at its slot
(the page lost trial reels; Instagram asks a professional account for about 200 followers), Buffer leaves it in `error`. To look: run the **diagnose**
workflow with campaign `nick_studio` (read-only; run on 2026-12-23, the live schema had it all): a trial reads `TRIAL (manual)`, a refusal shows Instagram's words, and the last
line says whether Buffer's schema still has what we send. history.json keeps the ids in `trial_post_ids`, for the learner and
the dashboard. `posting.keep_clear_at` keeps these posts more than two hours from the show's 20:00.

## Knobs inside an experiment (2026-12-16)
The experiment board compares styles; a style marked `experiment: true` in `studio/nightly.yaml` also gets a table of its
own knobs (`learn.py knob_table`, the second table in `studio/EXPERIMENTS.md`, keys `style/knob=value/lane` in
`studio/experiments.json`): every value of every knob the style draws, its posts and median views against the style's own
median in the same lane (trials against trials), with the board's thresholds (5 posts; winning >= 1.3x, losing <= 0.6x)
and `retired` where learn.py has stopped choosing it. Built for the breakdown's `mode` (seven takes on the sound) and
`look` (seven pictures), so the daily review can retire a losing take by hand (`retire: {mode: [...]}` on the target)
or leave it to learn.py's own rule, which already works on every knob. New values start at equal odds (the renderer
draws `mode` and the new looks with no weights), so each gets posts before the learner leans.

## Variety: no page looks the same day after day (2026-12-23)
Why: [[reviews/2026-12-23-sameness]]. The rules are in `src/variety.py`, used by the nightly choice and by booking; `scripts/sameness.py` measures.

1. **A style's week.** A subject (`SUBJECT`) rests seven days, so a style gets as many posts in seven days as it has subjects: two scenes, two posts.
   `weekly: N` on a target in `studio/nightly.yaml` sets the number by hand (harmo, holo). Not held to it: a **winner** (its last ten counted
   posts have a median past 800, or twice the rest of its page's and past 300), whose subjects also rest a week (three days until 2026-12-23), and a style with fewer than three counted posts.
2. **Whose slot it becomes.** `spread`: a freed slot goes to the page's style with the most left to show, at most one extra a style; still short, slots go
   back to the styles that gave them up, the least over first; a `weekly:` style again only when nothing else is left. The night's total never drops. Films that are made
   once (`ONCE`, `NO_REFILL`) never get an extra one. The log says `retro_arcade boss: 2 tonight, not 1`.
3. **The subject** is one the page has not shown for a week as far as the menu allows, else the one seen longest ago. `ALSO` names what
   else is seen at once (the statue's world, the pen's palette, the time of day) and takes turns the same way.
4. **Render** spreads the day's quota by the same numbers (nightly leaves them in recipes.json, `variety`), counts what is already waiting
   as part of the day, and picks clips whose subject has rested first (`_varied_quota`, `_rested` in `src/cli.py`).
5. **Booking** gives each slot the waiting clip least like the posts on either side of it (`clash`): same subject or same company
   (`cast:` on a target, e.g. the two dolls), then the same colour (`colour` in the recipe, six frames, `studio/look.py`), then the same style. It only
   chooses the order: with nothing else waiting, the clip goes out.

6. **Copies are a week apart** (2026-12-26). A subject's hold shrinks when a style has few subjects, so what *looks* like the same video has a rule
   of its own: nightly keeps a print of every video (`print` in recipes.json: eight 9 x 16 frames, `studio/look.py`), and booking never puts two clips of
   one style and subject whose prints match (`src/lookalike.py`, `COPY`) within seven days of each other on a page. Nothing else waiting: the slot stays open. A
   booked post that breaks the rule is moved to a week after its twin by the next top-up (`_space_booked`), or cancelled when its render would be deleted first;
   posts made by hand are never moved. `copies_apart: N` on a target in `studio/nightly.yaml` sets another number of days for one style (digital.petri.dish's
   `satisfy`: 1, its sand dish is the same picture every time and is shown every time), **for as long as it pays** (`_copy_wait`, 2026-12-27): when the
   middle one of a video's last three showings that are at least a day and a half old drew under twice the page's usual (the median of its last 30 days), that
   video waits the full week, and booked copies of it move at the next top-up. Each picture is judged by itself, so sand can go on while pink waits. It goes back to the
   short wait when the last three pay again. The log says `copy_stopped_paying`. `studio/prints.json` holds the prints of clips rendered before the rule; it can go after 2027-01-20.
7. **A subject that comes back wears something else**: `NEW_LOOK` in `studio/nightly.py` names the knob (palette, arena, paint) that must differ from the last
   times the page showed that subject. Give a new style a line there when it has such a knob.

## Two takes of one question (2026-12-23)
math.explainer's `doubling` posts sand and blocks in two takes, knob `take`: `still` (a fixed eye that only pulls back) and `flying` (a
travelling camera, ants, crowds). Dylan: "We'll just test out the different ones". `dice: {take: {still: 1, flying: 1}}` on the target in
`studio/nightly.yaml` keeps it an even toss, so the learner scores `knob:take` but cannot lean on it. **Decide at about 6 posts of each**, each a week old or so:
compare median views, skip rate and watch time (as a share of the video's length: a flying blocks is four beats longer than a still one), sand with sand and blocks with
blocks, trials with trials. Then drop the loser with `retire: {take: [...]}` and its weight at 0 in `dice`, or take the `dice` line out and let the learner lean. If they
are level, keep both. Only two of the five questions have takes and the style makes at most one video a night, so 6 of each takes about a month. The sand post
made on 2026-12-23 (Suspended, `slate`) has no `take` on record: it is a still one. Pond, dominoes and penny have one take and record none.

## The song card against without (2026-12-23; off until `songcard: live`)
`knob:songcard` (`on` | `off`, one in three `on`) is rolled on the video's seed, recorded only on videos that could have had the card, and kept off
the menu, so nightly does not lean on it before there is something to know. **Read it at about 15 `on` posts a page**: views, watch and skip in `knob:songcard`
(LEARNED.md), and whether bio taps and Spotify's active listeners moved, which no per-post figure shows. A page's own style against itself, trials with trials.

What the older ways of naming the song did, 2026-12-23, each post against the median of its own page, style and lane: **nothing measurable**.
`credit` persistent / end / both / none: 1.00 / 1.00 / 1.00 / 1.02 of the median views (643 posts), watch 0.99 to 1.01, skipped 46 to 51%.
`endcard` (the big band over the middle) on 0.97, off 1.04 (255 posts), watch 1.01 against 0.99. No Reel reports follows, so none of it says what the credit did for the band.
`tag` is too new for numbers.

## Page health (2026-12-23)
[[HEALTH]] says every morning which pages grow, improve, slip or are stuck, and lists under "Stop making these" the live formats with 8 posts in three weeks and
no post past 450 views. **The daily experiments review reads it first** and gives those slots to the page's best approved format, or to an approved one not tried there
yet (never above posts_per_day, never a page's only format, and count a rebuilt format from its rebuild). Two weeks stuck with a new line-up: say so to Dylan
with a proposal (a different idea, or resting the page). Why: [[reviews/2026-12-23-page-health]].

## A right result that looks wrong (2026-12-24)
The vacuum race that passed 484K views in 15 hours had 34 likes on "Tf. Nearest dirt was done first": its floor looked clean for 2-3 s while one crumb was left. A close finish gets argued
about, so **keep it close and show the proof after the end**: light up what the loser missed, never before. And draw exactly what is counted (the old track was painted a little wider than the counted one).
