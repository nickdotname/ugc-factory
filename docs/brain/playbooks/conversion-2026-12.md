# Converting the network into EDUCATION streams (2026-12-10)

Back to [[README]] · [[learning]] · [[dashboard]] · [[spotify-canvas]]. Written after Dylan asked to "make this the
strongest possible" and pulled the SoulSpazm/AudioSalad **Source of Streams** for EDUCATION (11/13–12/07): ~767 streams,
Active Discovery 47%, Passive 41%, **Listeners Collection 4.6%**, Algorithmic 0.9%. Bio-link taps the same week ≈17 across
the whole network (tiny.code.loops 5, petri 3, ascii 2, psy 2, the rest ≤1); `out` (which service got pressed) empty.

## The funnel, and where it actually leaks

`content → watch-time → (song's audio page OR bio tap) → listen page → stream → save (compounds)`

- **The landing page converts.** Active Discovery is 47% — when someone seeks the album out, they stream it. So the leak
  is not the link or the page; it is **top-of-funnel volume** (too few taps/searches) and **saves** (Listeners Collection
  4.6%, Algorithmic 0.9% — almost nobody saves, so Spotify's algo never picks it up).
- A 100k-view Reel yields ~100–300 profile visits and ~10–60 link clicks (dynamoi.com, 2026). Our view→tap is in that
  band or below. The link is not the bottleneck; **entry points** are.

## What is already built (do not rebuild)

- **Named original audio on every post.** `funnel.audio_name: "{name} – Close Quarters"` is set on all campaigns, so each
  Reel's sound is filed as original audio under the band + song, not "Original audio" under the niche account.
- **The licensed-audio path, dormant.** `src/cli.py _song_audio()` + the Instagram publisher already send Meta's
  `audio_configuration` (`audio_id`) for Facebook-Login accounts, falling back to the named sound if Instagram refuses.
  It fires only once a song's `ig_audio_id` is set in `studio/songs/<slug>/song.json` — **no song has one yet**, so this
  is off. It needs the track to be in Meta's library first (below).
- **Canvas loops** (`studio/canvas.py`, [[spotify-canvas]], built 12-07): one 7–8 s loop per track, ready to upload.
- **Measurement toggle.** The worker already serves its own all-services listen page (which counts the Spotify/Apple
  press into `out`) when `MODE=page` or `?page=1`; it otherwise forwards to closequarters.vip (Dylan's 12-03 call), which
  is why `out` is empty. Flipping `MODE=page` on cq-listen is a Cloudflare setting, not a code change.
- **Song rotation.** Every campaign lists all 15 tracks; the selector LRU-weights to avoid repeats, with a 12-06 lean to
  `wont_be_the_same_again` (weight 1.3, "converts best on Spotify").

## The research that changes the plan (2026)

- **Do NOT blast one track across the faceless network.** Meta fingerprints Reels by **audio hash + visual hash across
  accounts**; reused audio across a coordinated network "flags the network within days" and throttles reach *before*
  engagement (conbersa, voidmob, socialscalehub, 2026). **Nov-2026 Instagram content-protection explicitly detects
  AI-generated videos that reuse a creator's original audio even when the visuals are altered** (thehypemagazine,
  2026-11-18) — i.e. exactly a faceless network over generated visuals on the band's own audio. The per-account LRU +
  the 1.3 lean means many accounts can land on the same 2–3 tracks on the same day → cross-account audio clustering. The
  safe shape is **spread across all 15 tracks and vary the segment**, never force one track everywhere. (Counterpoint:
  shared *licensed library* audio does not inherently throttle — kontentino — but original-audio reuse by a coordinated
  network with altered visuals is the pattern the Nov update targets. That is us.)
- **Saves + completion are the Spotify lever, not raw streams.** Save rate >20%, repeat-listen >2.0 and low early-skip are
  weighted ~3× raw streams (boost-collective, "2,400 campaigns"). Our Listeners Collection is 4.6%. **Canvas → ~4× saves**
  (artistrack, litnightznews). Saves belong on the band accounts (on-brand) and on Canvas.
- **The audio page is the real discovery vector, and it is gated on the distributor.** Independent artists cannot upload
  to Meta's library directly; the distributor delivers it (SoulSpazm's aggregator → Meta), 5–7 business days after
  release. **If any track on the release is ineligible (uncleared samples, type beats), the ENTIRE release is blocked from
  Meta** (labelgrid, 2026-07). Verify by searching the IG audio picker for "Close Quarters" or `ISRC:<isrc>`. Meta's
  licensed library is cleared for *personal, non-commercial* use, so niche/business accounts may be refused the licensed
  `audio_id` in-app — but the band's own accounts posting their own music are fine, and the publisher falls back to the
  named sound, so turning `ig_audio_id` on is safe either way.
- **Shorter converts** (already in [[learning]]): completion 0.29 under 12 s vs 0.04 over 35 s. Niche clips' job is
  watch-time at the top of the funnel, not the CTA.

## The plan, by owner

**Dylan / SoulSpazm (the real unlocks — these move the needle, not the renderers):**
1. Confirm EDUCATION is in **Meta's Music Library**: social/UGC delivery ticked, whole release monetization-eligible (one
   uncleared sample blocks it all), then search the IG audio picker for "Close Quarters" / ISRC. Give me the IG audio
   id(s) → I set `ig_audio_id` per song and Reels file under the licensed track, credited to the band.
2. Flip **`MODE=page`** on the cq-listen worker for a test week so `out` records tap→which-service-pressed. (Reverses the
   12-03 "ordinary closequarters.vip link" call, but the worker page is all-services, not Spotify-alone. Reversible.)
3. Upload the **Canvas** loops to Spotify for Artists (4× saves on the track people land on).
4. Reconnect the **9 insights tokens** → per-post views flow → view→tap per account becomes computable.

**Me (in-repo, on Dylan's nod — these touch the band's own voice / a deliberate conversion lean):**
5. **Band-account save CTA**: turn on an end card + first comment on cq_band / cq_producer / nick_studio framed around
   *saving* ("save EDUCATION so it comes back"), not just "link in bio". closequarters already has an end card; move it to
   the save framing. Band accounts only — niche loopers stay clean (their reach depends on the loop).
6. **Per-day cross-account song spread**: a selector rule so that on any given night the network spreads across many of
   the 15 tracks even though each account LRU-leans, to avoid audio-fingerprint clustering. Needs Dylan's ok because it
   softens the 12-06 `wont_be_the_same_again` lean.

## How to read whether it worked

Taps alone can't prove streams (the worker can't see past the hand-off, and AudioSalad shows source *category*, never the
referring account). Until `MODE=page` + insights tokens are on, the honest read is **network-wide**: did Active Discovery
(and Other) lift on the days the network drove taps and the new looks shipped? AudioSalad lags 2–3 days, so pull Source of
Streams ~3–4 days after a push and compare the Active line to the tap days. The compounding target is **Listeners
Collection** climbing off 4.6% — that is the saves working.
