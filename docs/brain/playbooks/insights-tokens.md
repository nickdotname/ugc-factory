# Playbook: give a page's token the insights permission

Back to [[README]] · why: [[traps]] "Unified-login accounts had no numbers".

**What is missing.** Ten pages have no Facebook Page and post with a token of their own. Those tokens (`ig-check`, 2026-12-21)
carry `instagram_basic instagram_content_publish instagram_manage_comments instagram_manage_messages ads_*` and **not**
`instagram_manage_insights`, so Instagram answers every insights call with "(#10) Application does not have permission".
They never expire and a refresh keeps the old permissions: each has to be granted again once.

**What works without it (2026-12-21).** `metrics` reads those pages' public views, likes and comments through Business
Discovery (`InstagramPublisher.read_publicly`, asked by one of our Page accounts with `IG_TOKEN`), so the dashboard and
[[learning]] have views. Still missing: watch time, skip rate, reach, shares, saves.

## Steps (Dylan, about 2 minutes a page after step 1)
1. developers.facebook.com → **Close Quarters Clip Engine** → **Facebook Login for Business** → **Configurations** → the
   one called "Instagram API (Unified Login)" (id 1196481663031292) → Edit → Permissions → tick **instagram_manage_insights**
   (listed as `instagram_business_manage_insights` in some versions of the screen) → Save. If it is not in the list: Use
   cases → Instagram API → Customize → Permissions and features → **Add** it there first.
2. In Chrome, log instagram.com in as the page, then open its link and tap **Allow**:

| page | link | secret it refills |
|---|---|---|
| algorithm.races | connect.closequarters.vip/connect?u=algorithm.races | IG_TOKEN_2 |
| 8bit.tests | connect.closequarters.vip/connect?u=8bit.tests | IG_TOKEN_3 |
| grip.tape.thoughts | connect.closequarters.vip/connect?u=grip.tape.thoughts | IG_TOKEN_5 |
| crying.in.trader.joes | connect.closequarters.vip/connect?u=crying.in.trader.joes | IG_TOKEN_6 |
| math.explainer | connect.closequarters.vip/connect?u=math.explainer | IG_TOKEN_7 |
| zoom.into.art | connect.closequarters.vip/connect?u=zoom.into.art | IG_TOKEN_8 |
| situationship.notes | connect.closequarters.vip/connect?u=situationship.notes | IG_TOKEN_9 |
| dining.hall.philosopher | connect.closequarters.vip/connect?u=dining.hall.philosopher | IG_TOKEN_10 |
| what.if.town | connect.closequarters.vip/connect?u=what.if.town | IG_TOKEN_11 |
| moth.ate.my.notes | (once Instagram lifts its restriction) connect.closequarters.vip/connect?u=moth.ate.my.notes | IG_TOKEN_4 |

3. `connect.yml` saves the token within 15 minutes. Run **ig-check**: the page's line must no longer say `MISSING`. Do one page
   first and check it before the other nine.
