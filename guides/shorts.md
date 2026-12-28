# Shorts
Cut three to five from each long video, once it's public. Each one is a single question with its answer, and it has to make sense alone.

- 35 to 50 seconds. Always under a minute: a longer Short with a music claim gets blocked everywhere.
- The first three seconds show the question in big words over the most striking picture.
- One Close Quarters song each, a different one every time, and silence under the demo.
- Captions come from the words themselves. Keep words out of the bottom fifth and the right edge, where YouTube's buttons are.
- The last three seconds name the full video. In the description, mention @CloseQuartersExplains, because links there can't be clicked.

Cuts go in `videos/NAME/shorts.py` (the starter explains the fields), and `examples/shorts/edl.py` has the five real ones. Cut in silences.
```
python3 make.py short NAME CUT words              # length and captions
python3 make.py short NAME CUT sheet out.png 1    # a still every second
python3 make.py short NAME CUT                    # the finished file, under 10 MB
```
Titles and descriptions of the first five are in `examples/shorts/titles-and-descriptions.md`. Your person watches each one before it's scheduled. One a day at 7 PM worked as the plan.
