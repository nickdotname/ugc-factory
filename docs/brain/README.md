# Close Quarters engine — the brain

An Obsidian vault (open `docs/brain/` as a vault, or just read it on GitHub). Every note links to the others with
`[[name]]`. Start with the one you need:

- [[pipeline]]: the daily clock: what runs when, what each job reads and writes, where the state lives
- [[accounts]]: every account, its campaign, renderer, schedule and how it is connected
- [[styles]]: every video style (renderer) and the knobs it offers
- [[remotion]]: the Remotion project (licence, the Python bridge, which formats use it)
- [[songs]]: the 15 EDUCATION songs and how a song is prepared
- [[footage]]: the footage libraries: public domain, Rocket League, our own clips
- [[learning]]: how the posts' numbers steer the next night's videos
- [[dashboard]]: dashboard.closequarters.vip
- [[traps]]: what broke, why, and the fix: read before touching Meta accounts or the queue
- [[ready-pages]]: pages built and paused, waiting for their Instagram account (with handle ideas)
- [[backlog]]: ideas and half-built things, with enough detail to pick up
- [[log]]: dated changes
- `research/`: [[research/openers]] (the first second of every video), [[research/satisfying-artsy]] (what makes a clip satisfying; what each artsy page tries), [[research/satisfying]] (the satisfying dishes on digital.petri.dish), ring-escape, munker
- `reviews/`: dated whole-network reviews; start with `reviews/2026-11-26/README.md` (every account's verdict and the ranked plan); the latest is [[reviews/2026-12-06]] (volume to the winners, insights fix steps); every live format graded: [[reviews/2026-12-22-format-grades]]
- [[research/discoverability]]: what drives Reels search and reach (2026-12-07), the audit, the cover picker, Facebook and YouTube steps; profile texts in [[reviews/2026-12-07-profiles]]
- [[HEALTH]]: every page's state, refreshed nightly; how to read it: [[reviews/2026-12-23-page-health]]
- `research/`: one note per page's research and plan (`research/what-if-town.md`: the what.if.town review, references and build plan, 2026-12-01)

Playbooks (step by step):
- [[add-account]]: a new Instagram account, from signup to its first post
- [[add-song]]: a new song (with or without vocals)
- [[new-format]]: a new video style
- [[dialogue-film]]: a verse acted as the dialogue of a small film (@what.if.town): the next film is a script file
- [[song-story]]: a film the song leads: one spoken line, then only the song (@what.if.town, `led: song`)
- [[health-check]]: is everything posting? what to look at, in order
- [[add-youtube-channel]]: a YouTube channel posting Shorts through the direct publisher
- [[spotify-canvas]]: Spotify Canvas loops for the 15 tracks (the workflow, then the upload steps)
- [[narration]]: the AI narration on what.if.town (voice, ducking, disclosure)
- [[voices]]: the ElevenLabs voices: who speaks on which page, what they cost, how to switch a page on
- [[operator-checklist-2026-11-27]]: the hand steps left after the 2026-11-26 review (tokens, audio pages, link worker, Google)

## The system in one paragraph

A Cloudflare Worker (`ugc-publish-timer`) starts `publish.yml` every 5 minutes. `publish.yml` sends every
Instagram post whose slot has come (posts wait in `outbox/`), posts a first comment crediting the song, refreshes
the dashboard, and at fixed times starts the daily jobs: **studio** (01:45 New York: render new videos into each
song's clip library), **render** (03:30: turn library videos into queued posts for the next day), **topup**
(04:00, 10:00, 16:00: book queued posts into free slots on each account), plus carousels and fact reels.
`studio/learn.py` scores every published post, and **studio** uses those scores to choose the next night's songs,
sections and looks.

## People

- **Dylan Cantor**: in the band; built and runs this. Owns the Facebook account that manages every Page.
- **Nick**: in the band; runs @the.loose.change and @nyc.daily.aesthetic.
Both can open the dashboard. Personal contact details are deliberately not in this repo.
