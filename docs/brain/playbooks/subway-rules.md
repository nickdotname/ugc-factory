# Playbook: the rules of the subway (`subwayrules`, @nyc.daily.aesthetic)

Back to [[README]] · styles: [[styles]]. One rule every New Yorker knows and everybody else enjoys, broken by somebody who should have known.
Built 2026-12-25 after Dylan's "NYC is starting to do better w those subway videos tho. I think stuff like that could be a lot better."

## What the L and 7 films (`held`) taught
People stay for the stop (the song is cut where the train is cut, the clock goes on). People swipe because frame 0 is a small train in a wide
city with four things to read and nobody to look at. So here: a face in frame 0, one line of text, the same song trick inside a story.

## The files
- `studio/subway3d/film.py`: the clock (beats of Subway Maintenance, 90.00 a minute) and one function a shot: who stands where, what his face does.
- `studio/subway3d/people.py`: `Person.draw(...)`: lids, brows, gaze, mouth, puffed cheeks, `green`, hands and feet by point, `squash`, and `glass=y`: whatever
  passes that plane is pressed flat, softly, in the right order (a hard clamp makes black holes where layers meet). `Fish`: tie, briefcase, smell.
- `studio/subway3d/car.py`: `Car.show(hide=...)` takes walls away by letter (L R left and right wall, b B benches, H straps, P poles, S sign, E the end with the window, C ceiling),
  `Car.say(rows, words lit, where, turned)` writes on the amber sign; `Outside`: the tunnel, and a closed station that goes by; `Platform`.
- `studio/subway3d_video.py`: the sound, the rule on screen, the credit, the film. All of the noises are made there; no recordings.

## To make the next rule
1. The rule in under seven words. Who breaks it, what it costs, and which change in the song is the joke (a stop, a return, a sung line that is the announcement). The record itself stays untouched: no filter, no stretch.
2. Bars first, in `film.py`'s constants; then `CUTS`; then the shots. Only confirmed words on the sign ("that station is under maintenance").
3. Stills on this machine: `python studio/subway3d/film.py OUT --at 0,4.4,17 --w 270 --samples 8` (4 s each, needs bpy).
4. Push to `subway-try` with "draft" (all of it, small, 5 minutes), look at the motion, then "film" (two to two and a half hours on six machines), then
   "again RUN 300-329" for shots that need another go. Results on branch `subway-out`. Nothing is posted.

## Rules of the house for these
No operator's name, logo, bullet or map. Nobody real; skins are candy colours and lips a darker shade of the same, so nobody is a kind of person: tan skin with red lips and a wide
grin was in the first take and is out. A face that turns green goes by way of yellow, because straight across is brown. The joke is never on somebody poor or ill:
the empty car is empty because of a fish with a job. Nobody is hurt.
