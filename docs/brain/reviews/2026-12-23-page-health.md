# 2026-12-23: which pages improve, which sink, and how we tell

Back to [[../README]]. Asked by Dylan: "How can we make sure they are actually improving etc and on track to eventually do well compared to just sinking?"
The daily table is [[../HEALTH]] (`scripts/page_health.py`, refreshed by the nightly studio run).

## How to read a page
- Views fall in **two heaps**: 100-200 (the first test audience, then nothing) and 1,000-2,500 (it passed). Few in between. An average hides
  this, so a page is judged on the **share of posts at 450 views or more**.
- What goes with passing (1,589 posts with numbers): skip rate (Spearman -0.64) and watch time (+0.66). Skip under 40%: 70% pass; 60-70%: 18%; over 80%: none.
  Watch 8 s or more: 76%; 4-5 s: 20%; under 3 s: 1% or less. It is a link, not proof of cause: long films also have longer watch times.
- **A page turns on one format.** 8bit.tests went from 9% to 81% in a week when `oddone` arrived (92K, 40K, 24K); digital.petri.dish on `satisfy`.
  No page has turned on more posts of a format that never passed.

## States and what each one means we do
| state | what it is | what we do |
|---|---|---|
| growing | half or more of the week's posts pass | more of the format that does it, one new one beside it as a trial |
| improving / mixed | some formats pass, some never | the slots of those that never pass go to those that do |
| slipping | down 15 points or more on the two weeks before | a new take on the winner first; ideas wear out in about two weeks |
| stuck | nothing passes, the skip rate says the opening | a different idea, not another colour of the same one |
| held back | people stay and it still stops early | Account Status on the phone (Dylan), then judge again |
| hardly shown | median under 60 views, less than the first test audience | the same, before any new format: nobody is seeing them |

**Rules.** A live format with 8 posts in three weeks and no pass is listed under "Stop making these": its slot goes to another approved format of the page.
Exceptions: a page's only format stays until its replacement is approved, and a format rebuilt since is counted from the rebuild. The daily experiments job applies this. posts_per_day is not raised.

## Other accounts, read signed out on 2026-12-23 (views on the first 12 reels)
| account | followers | reels |
|---|---|---|
| @hummrmusic | 4,648 | 2,348 to 1.1M, eight of twelve over 50K: one idea (a hummed tune becomes a song), a new story each time |
| @mackeysmusic | 2,514 | one at 4.5M; the others seen 701 to 15.7K |
| @thechewyorkers | 1,981 | 116 to 2.8M, half under 2,000 |
| @aboutart.tks | 18.2K | 789 to 29.1K, half under 3,100 |
| @rence | 32.6K | 128 to 1,255 |
| @nostalg1ac0re | 898K | 33.6K to 390K |
Small music pages live on rare hits: a 32K-follower artist sits near our numbers on most reels. What the hits share is one readable idea in frame one, not finish.

## Open
- No skip or watch numbers for eleven pages ([[../playbooks/insights-tokens]]): their reasons are guesses.
- Followers partly come from the page following others (ascii.terminal.dreams went from 167 to 626 following), so followers are not used as a sign of health.
- Not rebuilt long enough to judge: `artplay` and `cover` (changed 12-22), retro.vibes.arcade and psychedelic.station (new line-ups 12-23).
