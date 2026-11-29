# Review 2, 2026-11-28: the posted videos themselves, best against worst

Back to [[README]] · the first review: `../2026-11-26/README.md`. Five reviewers downloaded the best and worst settled
posts of every account from the library releases, made frame strips, and compared them; the numbers are through
2026-11-28 17:46 UTC. **Every post so far came from the old code on main**: none of PR #199 has posted. The fixes below
are on the PR branch.

## What decides reach on this network (the three findings that cut across accounts)

1. **Never show the same footage or picture twice on one account.** Instagram's 2026 rule recommends only the first of
   near-identical videos, and the numbers follow it exactly:
   - rocket.league.lit: every post whose footage an earlier post had shown (94-100% of its frames, fingerprinted from the
     posted files) got 7-17 views; every post of unseen footage 136-381. With 17 clips it ran out around 11-25.
   - rotation.illusions: kinds that draw a new object every post (cloud, shadow) won 6 of 6 (1,376-2,464); kinds that
     draw the same picture every time (group, wheel) won only their first post (2,378, 2,005), then 190-470.
   - Heavier transformation dilutes it: the band's cut-outs over new backgrounds don't fingerprint as repeats, and lofi
     repeats held their views. nyc partial repeats still got 129-142.
   Fix: `studio/used.py`. Nightly keeps each video's footage record in recipes (`footage`, `segments`) and hands every
   renderer its account's history (`CQ_USED`, plus `campaigns/<c>/shown.json` for what posted before the record).
   rocket, nyc, toons, zoom, retro, glitch, cinema, lofi and cutout skip what was shown (and exit 3 when nothing unseen
   is left). Illusions' group and wheel now draw a different figure every post; 8 more cloud shapes.
2. **Nightly was making one video a night on half the accounts.** The no-repeat-subject window covered more videos than
   a short menu has options (illusions, pixel_tests, tiny_code, algo_races, nyc, rocket, toons, earth: one a night since
   11-25/26). The window now always leaves a night's worth fresh; rocket, nyc and toon left the rule.
3. **The renderers' weights barely reached the choice.** Thompson sampling drew every knob from flat odds, so weights
   only applied to the 10% explore videos (illusions posted 'group' 4 times in 5 on one early win). Renderers now record
   their weights, recipes keep them ('odds'), and the learner starts from them; weight 0 is never drawn.

Also: top-up prefers videos rendered in the last two days (x6), so new code posts before the libraries' older stock.

## Per account

| account | what the best posts do that the worst don't | done on the branch |
|---|---|---|
| rotation.illusions | a new object every post, turning from frame 0 | group/wheel varied per post, 8 new shapes, starting odds cloud > shadow > rest |
| eye.trick.lab | stare·colour: 1,571 and 1,584 on its two posts | stare 2 + hue 1 a night, measure 0 until both have 5 posts |
| close__quarters | a face, front-on and moving, at frame 0; lofi (median 117, most shares) beat cutout (2 settled, both opened without a face) | cutout opens on a face, words off the face, no emptying slides; slots lofi 1 / cutout 1 / cursor 1 / mv 1; four bait-hook band clips muted per song |
| dylancantor23 | all three faceless posts flopped (1, 7, 16) | the producer on screen from frame 0 on every video |
| physics.bounce.lab | fluid, vorticity view, a recognisable non-streamlined shape (guitar 1,369, plane 1,280, headphones 632) | 5 new shapes, cylinder and smoke retired, true captions, words clear of the obstacle |
| earth.data.live | the same data did 1,113 moving at frame 0 and 128 when the dive came at 5 s | dive capped at 4.5 s |
| fourier.reveal | Finland 1,435: the shape is legible by 3 s; Great Britain 157: name at 20 s | every stage two beats, the name by ~6 s, video ends 2.4 s after it |
| ascii.terminal.dreams | a world that builds or something that arrives, 10-20 s (court 1,010, galaxy 793) | short loops retired here, court/bridge/subway/galaxy lead |
| ascii.cinema.tty | a launch where something happens; Méliès stage shots read as a blob | launch reels first, no Méliès opener; repeats cost 1 of 2 posts |
| psychedelic.station | fact reels (7 of 9 tested) over visualisers (3 of 8); bright backgrounds | reels from never-posted specs too; 'CIA' no longer blocks non-drug specs; ~10 days of reels queued |
| nostalgia.hub.vhs | fact reels in lit rooms (6 of 6 tested) vs the dark lab (1 of 7); tapes 0 of 9 | lab lit behind cards; part 2s by part 1 views; a stop rule for tapes |
| rocket.league.lit | unseen footage | footage rule + shown.json from the 27 posted files; 1 a day: ~4-5 days left, then it needs clips |
| nyc.daily.aesthetic | sharp modern clips; archival memes lose | a clip shown is spent; at most 3-4 clips a video; 2 a day: ~5-6 days of Pexels clips left |
| tiny.code.loops | dense pictures (rose, metaballs) over thin lines; the picture must be up early | picture up by ~1.5 s |
| digital.petri.dish | nothing resolves; ring holds longest | branch's food/race arcs not yet posted |
| retro.vibes.arcade | a line on frame 0 (4 of 4 tested); library used 2-3 times over | stays paused until new footage; hook always on |
| zoom / rubberhose / what.if.town / 8bit / races / notes pages | no numbers (insights scope) | frame-0 fixes from the frames: zoom dives by ~2 s, toons never open on a blank shot, what.if.town shows its whole question, races' title drawn, 8bit already fixed |

## What needs the operator now

1. **Merge PR #199.** Nothing above posts until it does.
2. **New footage**: Rocket League clips (~30; the account lasts ~5 days), Pexels/Nick's NYC clips, a band filming session
   (only ~45 s of unseen dance left, 4 of 15 songs covered), new footage or retirement for retro.
3. **New fact-reel specs**: nostalgia by ~Dec 4 (things, toys, shops with a surprising claim; not shutdown dates), psy by ~Dec 8.
4. **Insights scope** on the Unified-login and Page tokens (operator checklist §1): seven accounts are still blind.

Frame strips and contact sheets the reviewers looked at: `scratchpad/review2/<cluster>/` of the 2026-11-28 session.
