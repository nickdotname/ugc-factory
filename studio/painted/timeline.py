"""When everything happens. The words' times come from reads/script.json (cut.py), the song's from its own beats. No libraries: the workflow's plan reads this too."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30
SONG, S_IN, S_BAR, S_END = 'prologue', 110.56, 110.73, 126.02          # the song comes in on "another wonder" and goes out on "echoes in the hallway"
#        id   who      gap before, words
LINES = [('g1', 'guy', .30, "Hi. I lost an umbrella."), ('c1', 'clerk', .30, "You've lost eleven."), ('g2', 'guy', .40, "Um, just the black one."), ('c2', 'clerk', .30, "They're all the black one."),
         ('c3', 'clerk', .75, "While you're here."), ('c4', 'clerk', .30, "The summer you were nine."), ('g3', 'guy', .85, "I didn't know I lost that."), ('c5', 'clerk', .35, "Nobody does. They come in about the umbrella."),
         ('l1', 'laugh', .55, ""), ('g4', 'guy', -.35, "Wait. That's my grandpa."), ('c7', 'clerk', .35, "The night shift loves him."), ('g5', 'guy', .50, "I can't carry all this. I took the bus."), ('g6', 'guy', 1.15, "Is there, like, a storage fee?"), ('c8', 'clerk', .45, "You've been paying it."),
         ('g7', 'guy', 1.30, "And this one?"), ('c9', 'clerk', .40, "That's you. The one who kept drawing."), ('g8', 'guy', .90, "Is he mad at me?"), ('c10', 'clerk', .45, "No. He thinks you went to get a pencil.")]
HUSH = 1.45                                                     # after the last word, before the song
try: R = json.load(open(os.path.join(HERE, 'reads', 'script.json')))
except OSError: R = {}
T, t = {}, 0.0
for i, who, gap, text in LINES:
    d = R[i]['dur'] if i in R else (1.9 if who == 'laugh' else .28 * len(text.split()) + .25); t += gap; T[i] = (round(t, 3), round(t + d, 3)); t += d
DROP = round((t + HUSH) * FPS) / FPS; END = DROP + S_END - S_IN; N = round(END * FPS); at = lambda s: DROP + s - S_IN      # at: a moment of the song on the film's clock
try: BEATS = [at(b) for b in json.load(open(os.path.join(HERE, '..', 'songs', SONG, 'song.json')))['beat_times'] if S_IN - .01 <= b <= S_END + .02]
except OSError: BEATS = []
BARS = BEATS[::4]
if __name__ == '__main__': print('drop %.2f end %.2f' % (DROP, END), N); [print(k, v) for k, v in T.items()]; print([round(b, 2) for b in BARS])
