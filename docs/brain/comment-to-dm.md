# Comment a word, get a DM (one page: `him_ig`, was @grip.tape.thoughts)

Back to [[README]]. Built 2026-12-29 for the prompt page. **Not live until somebody runs the `cqdm` workflow with `deploy`.**

Somebody comments PIZZA → one DM, "hey 🍕 your 6 prompts are ready" [send them] → they tap → a follower gets the link; anybody else gets
"almost. follow the page first, then tap below" [i'm following] and the check runs again on that tap.

| piece | where |
|---|---|
| words, texts, links, who is answered | `cqdm/rules.json`, read from main within a minute or two: a merge is enough |
| the worker (Cloudflare `cq-dm`) | `cqdm/worker.js` |
| the page the link opens | `cqdm/pages/<name>.json` + its song, served at `/<name>` by the same worker |
| deploy, check, stop | `cqdm` workflow → `scripts/cqdm_setup.py` |
| tests (pretend Meta) | `tests/cqdm_test.mjs`, `tests/test_cqdm.py` |

The comment half is a port of [diwenne/openreply](https://github.com/diwenne/openreply) (MIT). Clubs runs one too; the two share nothing: no app, token,
store or account.

## A word for a new post
Add a block to `rules` in `cqdm/rules.json`: `id`, `words`, the texts, the buttons (20 characters at most), `link` (`/name` for a page here), and `since` = now
(comments from before are never answered; without it a new word would DM a week of old comments). `posts: []` = every post of the page; put media ids there to
use one word twice. The word must be nearly the whole comment (3 words at most), so "that pizza place looks real" gets nothing. Add the word to
`KEYWORDS` in `studio/replies.py` too, or our reply bot answers it as well.

## Which page they are asked to follow
`follow: close__quarters` (2026-12-29, Dylan): the last step before the link asks for Close Quarters, with a button to the profile. Meta only tells us who follows the
page that writes, so this is asked once and taken on their word. Without `follow` the worker really checks the prompt page, as before.

## Close Quarters sends the link (`via`, 2026-12-30)
**On for Thursday's road video** (Dylan, 2026-12-30: "yes let's do that"), to compare with Wednesday's pizza video, where the prompt page sends everything itself. @close__quarters was
connected through Dylan's Facebook like @ascii.terminal.dreams ([[traps]]), saved as `CQ_DM_TOKEN`; its message access was already on.

Meta lets only the page that was commented on write first. So with `via` our DM is a button that opens a chat with @close__quarters; they text it the word, and
**that page really sees whether they follow it**: follower → link, anybody else → "follow us first" with a button to try again. `posted: [from, to]` keeps a rule to posts
published in that time, so one word can work differently on two videos (the first try: Thursday's road video against Wednesday's pizza one).
- Needs, both only Dylan can do: a key that may read DMs: instagram.com logged in as @close__quarters, open connect.closequarters.vip/connect?u=close__quarters, Allow; `connect` saves it as `CQ_DM_TOKEN` (for this worker only, the posting key `IG_TOKEN` is not touched), then `cqdm` → `deploy`; and in the Instagram app of @close__quarters message
  access for connected tools switched on (Meta says "disabled access to Instagram Direct Messaging Outside of Instagram App" until then).
- Until both are there `second_page_ready` on `/status` is false and the rule is passed over: the next rule with the word (the simple version) answers.
- It is the band's own inbox: only the bare word, or somebody already in the flow, gets an answer. Nothing else is stored or answered.
- Counts: `dm sent, via`, `second page: tap by`, `second page: not following`, `second page: delivered`, against `dm sent` and `delivered`.

## More pages, and code instead of prompts (2026-12-30, Dylan: "do this for ascii and tiny code too")
`more` in `cqdm/rules.json`: one entry a page (`account`, `ig_id`, `key` = the secret's name, `mode`, `rules`). @ascii.terminal.dreams has `donut` → `/donut`, a page showing
`cqdm/code/donut.py`, a small file that runs alone in a terminal. **On since 2026-12-30** (key made through Dylan's Facebook, no Instagram password: [[traps]]). How it was connected: connect.closequarters.vip/connect?u=ascii.terminal.dreams (saved as
`ASCII_DM_TOKEN`), message access on in the Instagram app, `cqdm` → `deploy`, then `mode: test`, then `on`. A video may only say "comment DONUT" (`CQ_ASK` for lyric3d_video.py) when that is done.
Only the best pieces ask, about two a week a page.

## An app: the link straight away (`direct`, `ask`; 2026-12-30, Dylan)
@algorithm.races, "clean up" → one DM with the App Store button of Clean Up - Vacuum Simulator. `direct: true`: no follow asked, no tap to wait for, nobody kept. A word may be two words.
`ask` holds what the posts say: `src/offers.py` adds a caption line and a second comment (the song credit stays the first) **when a post goes out**, on captions with one of `tags`, only while the page's `mode` is `on`.
Since 2026-12-31 window, pool, street sweeper and harvest videos carry it too (`ask.also`: their own tags and words). Trials and normal posts alike.
Turning the rule off stops the offer too. The page's key is the one it posts with (`IG_TOKEN_2`, given to the worker as `RACES_DM_TOKEN`).

## Switches
- `mode`: `on` everybody, `test` only `testers`, `off` nobody. **A new word ships `on`** once the page's key passes `check` (Dylan, 2026-12-30: "keep these on by default"; he says so when a test fails).
- Whole thing off: `cqdm` workflow, `off`.
- A reconnected page has a new token: run `deploy` again, the worker holds its own copy of `IG_TOKEN_5`.

## Webhooks and the look every minute
Webhooks bring comments and taps in seconds. A look every minute reads comments and, while a DM waits for an answer, the conversations; it covers for whatever does not
arrive: 0 to 60 seconds plus a few. After a webhook has been seen, that kind is looked at every 5 minutes. The look does not see replies to other comments,
and only the 12 newest posts with comments (plus those in `posts`). `/status` on the worker says which way things came in (`dm by webhook`, `dm by poll`), how long it took (sums of seconds) and Meta's refusals by code.

## What was measured on 2026-12-29 (read only)
- Our token (`IG_TOKEN_5`): system user, never expires, has `instagram_manage_messages` and `instagram_manage_comments`; conversations are readable; a send to a comment that
  does not exist fails on the comment, not on permission.
- The app had no webhook at all and the page was not subscribed. Both are set by API with the app's own secret, nobody has to click.
- `is_user_follow_business` for the one person in the inbox: "(#230) User consent is required". It opens when they write or, we expect, tap. If a tap is not enough, the worker asks
  them once to type "done". If Meta still does not say, the link is sent anyway: a follower is never kept out.
- **Not known until the first real test:** whether Meta sends comment webhooks to our app (its page says Advanced Access; Clubs gets them on Standard), and whether a tap opens the follow field.

## Kept, and not
Durable Object, not KV (the account's KV allowance is spent, [[traps]], and our key may not make a store). Comment ids 8 days; for a person a keyed hash of their id and the rule, 7 days. No names,
no words, nothing in logs. 200 private replies an hour at most; one per comment, ever.
