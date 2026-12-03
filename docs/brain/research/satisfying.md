# Satisfying dishes: what the "oddly satisfying" pages do (the `satisfy` style)

Research for `studio/satisfy_video.py`, 2026-12-02. Asked by Dylan for @digital.petri.dish after an @artvids reel (401
likes) captioned "A visual representation of the healing power of time": a round dish of white foam turning under a
fixed comb bar; a spoon scoops out a blob; turn by turn the bar sweeps material back until the grooves are perfect
again. Back to [[styles]], [[accounts]], [[research/openers]].

## Why petri_dish needs it (the numbers, cqdash/data.json, 2026-12-02)

22 posts with figures, median 190 views (2nd of 19 accounts by median, behind rotation.illusions' 1,780), best 254, 4
shares in total. The goal arc (food/race, posts from 11-29) raised average watch to ~4.4 s and cut the skip rate from
~75% to ~55%, but views stayed at 191-249. The slime mould is steady and has no tail. nightly.yaml now runs satisfy 2 :
alife 1 a night (`mix: {scene: {groove: 1}}` keeps the reference format in every night).

## What the format is (sources)

- The genre: dominoes, slime, soap and sand cutting, pressure washing, hydraulic presses; the explanations offered are
  a preference for symmetry, pattern and repetition, interest in how materials behave and in hand movements, a light
  hypnotic effect and stress relief (Wikipedia, "Oddly satisfying videos", citing NYT and Wired:
  https://en.wikipedia.org/wiki/Oddly_satisfying_videos). Other overviews: Live Science
  (https://www.livescience.com/62091-oddlysatisfying-videos-satisfying.html), Discover
  (https://www.discovermagazine.com/why-are-oddly-satisfying-videos-sosatisfying-218).
- Kinetic sand cutting (Vice, https://vice.com/en/article/9k9xm7/the-oddly-satisfying-strangely-soothing-world-of-sand-slicing-videos):
  the maker credits "the mix of shape, color, and sound", precision ("the shapes I create lend to this type of exact
  visual"), and the variety of ways material comes apart: "cutting, scooping and smashing"; melon-baller scooping was the
  new move. Know Your Meme on the trend: https://knowyourmeme.com/memes/kinetic-sand-asmr-videos; pastel sand on a
  minimalist ground (HuffPost: https://www.huffpost.com/entry/kinetic-sand-cutting-instagram-asmr_n_57a9d182e4b0aae2a5a13290).
- Sand tables: Bruce Shapiro's Sisyphus, a steel ball pulled by a magnet under the sand, drawing and erasing patterns
  for ever (Make: https://makezine.com/article/craft/gorgeous-kinetic-table-art-bruce-shapiro/; My Modern Met:
  https://mymodernmet.com/bruce-shapiro-sisyphus-kinetic-sand-table; Raspberry Pi:
  https://www.raspberrypi.com/news/sisyphus-kinetic-art-table/).

## What we took from it

1. **One object, top-down, filling the frame, on black.** No hands in shot for long, no faces (niche page: no band).
2. **Disturb, then restore.** The payoff is the return to a perfect state, so the end must be visibly perfect and should
   be frame 0 again: a seamless loop makes replays (completion, the network's biggest ranking weight) free.
3. **Motion from frame 0.** The dish is turning and the tool is already gliding in on frame 0; the disturbance lands on a
   strong beat 1.0-2.6 s in (the drop), inside the ~1.4 s decision window and the 3-second skip measure.
4. **Material reads as material.** What makes the reference work is the light: grooves with soft shadows and occlusion,
   a grain that turns with the dish, a pile of scraped material riding ahead of the bar. A flat diagram would not.
5. **Precision and inevitability.** Healing takes several passes (each pass leaves `settle` of the dent, 0.34-0.55),
   so viewers watch the dent get shallower turn by turn: the "healing power of time".
6. **Words**: at most one neutral, poetic top line in the reference's style (campaigns/petri_dish/satisfy_lines.txt), the
   credit, nothing else; no asks.

## Built (2026-12-02)

`groove` (the reference; scoop / swirl / pour; foam, kinetic sand, pastel pink, black sand; comb or tines), `ferro`
(ferrofluid spikes on the beat, a mirror at both ends), `sisyphus` (a sand-table ball drawing a rose, a petal a beat).
Not built: marbling (that is `ebru_video.py`, kept for the planned marbled.by.math page), cells dividing to fill a dish
(a good fourth scene: the same "fills perfectly" payoff).

## Ideas for later

- Sound: the reference has scraping sound; ours is the song only. A soft scrape under the music on each pass is possible
  but would change the audio the post's credit names: not without Dylan.
- A slight perspective (camera tilted ~20 degrees) would make ferrofluid spikes read better than straight down.
- `knob:disturb` and `knob:material` will say which disturbance and look hold viewers; scoop is weighted 3 : 2 : 1 to start.
