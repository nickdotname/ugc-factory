"""When everything happens. The words' times come from reads/script.json (cut.py), the song's from its own beats. No libraries: the workflow's plan reads this too."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30
EP = os.environ.get('PAINTED_EP', '1'); READS = 'reads' if EP == '1' else 'reads' + EP
P5, P6, P7 = (39.81, 52.0), (112.74, 124.28), (102.17, 114.47)      # where each song comes in and goes out
if EP == '1':
    SONG, S_IN, S_BAR, S_END = 'prologue', 110.56, 110.73, 126.02          # the song comes in on "another wonder" and goes out on "echoes in the hallway"
    #        id   who      gap before, words
    LINES = [('g1', 'guy', .30, "Hi. I lost an umbrella."), ('c1', 'clerk', .30, "You've lost eleven."), ('g2', 'guy', .40, "Um, just the black one."), ('c2', 'clerk', .30, "They're all the black one."),
             ('c3', 'clerk', .75, "While you're here."), ('c4', 'clerk', .30, "The summer you were nine."), ('g3', 'guy', .85, "I didn't know I lost that."), ('c5', 'clerk', .35, "Nobody does. They come in about the umbrella."),
             ('l1', 'laugh', .55, ""), ('g4', 'guy', -.35, "Wait. That's my grandpa."), ('c7', 'clerk', .35, "The night shift loves him."), ('g5', 'guy', .50, "I can't carry all this. I took the bus."), ('g6', 'guy', 1.15, "Is there, like, a storage fee?"), ('c8', 'clerk', .45, "You've been paying it."),
             ('g7', 'guy', 1.30, "And this one?"), ('c9', 'clerk', .40, "That's you. The one who kept drawing."), ('g8', 'guy', .90, "Is he mad at me?"), ('c10', 'clerk', .45, "No. He thinks you went to get a pencil.")]
    HUSH = 1.45                                                     # after the last word, before the song
elif EP == '2':                                                # the barber. The man in the mirror speaks to him alone; what he answers, the barber takes for an answer to him
    SONG, S_IN, S_BAR, S_END = 'wont-be-the-same-again', 37.90, 37.92, 51.64      # "you keep on thinking about me ... this shit won't be the same again ... no, you can't keep looking at that"
    LINES = [('b1', 'barber', .35, "So, what are we doing today?"), ('g1', 'guy', .30, "Just a little off the top."), ('r1', 'me', .45, "Off the top of what?"), ('b2', 'barber', .55, "What do you do?"), ('r2', 'me', .35, "Not for money."), ('g2', 'guy', .55, "I don't know, honestly."), ('b3', 'barber', .35, "Ah. Consulting."),
             ('b4', 'barber', .50, "Big plans this weekend?"), ('r3', 'me', .35, "Is there anything you actually want?"), ('g3', 'guy', .75, "I'd have to ask somebody."), ('b5', 'barber', .30, "Married! Nice."), ('r4', 'me', 1.0, "You used to sing."), ('g4', 'guy', .80, "I stopped."), ('b6', 'barber', .45, "Good for you. I never could."),
             ('b7', 'barber', 1.35, "There he is. Recognize him?"), ('g5', 'guy', .75, "I don't know who that is."), ('b8', 'barber', .30, "That's the fade, man."), ('b9', 'barber', .45, "You wanna see the back?"), ('r5', 'me', .55, "You should look.")]
    HUSH = 1.0
elif EP == '3':                                                # the network. What it says of itself holds up (network.py)
    SONG, S_IN, S_BAR, S_END = 'myth-of-sisyphus', 40.26, 40.28, 54.32      # "and yes I heard what you said ... and that's okay"
    LINES = [('g1', 'sam', .35, "Is there any signal out here?"), ('m1', 'old', .55, "There has been signal here for four hundred million years."), ('g2', 'sam', .45, "I've got one bar."), ('m2', 'old', .45, "That's me."), ('g3', 'sam', 1.35, "So who invented it?"), ('m3', 'old', .45, "Nobody invents it. Things that connect, connect."), ('m4', 'old', .55, "First, cells. Then roots. Then cities. Then the thing in your hand."),
             ('g4', 'sam', .60, "So AI was always going to happen?"), ('m5', 'old', .40, "Somebody was always going to plug it in."), ('g5', 'sam', .60, "Is it going to take my job?"), ('m6', 'old', .45, "What is your job?"), ('g6', 'sam', .60, "I send emails. About the other emails."), ('m7', 'old', .85, "Let it have that."),
             ('g7', 'sam', 1.20, "Then what am I for?"), ('m8', 'old', .90, "The roots never asked me that. You're the part that asks."), ('m9', 'old', 1.60, "Look down.")]
    HUSH = .9
elif EP == '4':                                                # the DMV. The song says it: "now you coming back ... story repeats itself ... gives you an insane lens" (all four lines confirmed, 1.0)
    SONG, S_IN, S_BAR, S_END = 'suspended', 16.19, 16.97, 26.20
    LINES = [('c1', 'gran', .45, "Number one."), ('g1', 'man', .45, "Finally. I've been here since nine."), ('c2', 'barber', .40, "You've been here since the beginning."), ('g2', 'man', .55, "I just need to renew my license."), ('c3', 'mom', .45, "Which one?"), ('g3', 'man', 1.20, "Those aren't me."), ('c4', 'kid', .35, "Not at the same time."),
             ('g4', 'man', .75, "Can she hurry up?"), ('c5', 'mom', .35, "Be nice. You're her next."), ('g6', 'man', 1.75, "What about my dad?"), ('c7', 'dad', .85, "Not yet. You'll see how tired he was."), ('c8', 'gran', 1.60, "Look here, please.")]
    HUSH = .8
elif EP == '5':                                                # the man in the doorway. "Passage (Waiting)": nobody sings
    SONG, S_IN, S_BAR, S_END = 'passage-waiting', P5[0], P5[0], P5[1]
    LINES = [('g1', 'man', 1.7, "There's a man in the doorway."), ('r1', 'mate', .60, "Yeah. That's just him."), ('g2', 'man', .55, "What does he want?"), ('r2', 'mate', .75, "He's only waiting."),
             ('g3', 'man', 1.0, "He was further away before."), ('r3', 'mate', .55, "No. You were."), ('g4', 'man', 1.5, "What's he waiting for?"), ('r4', 'mate', .65, "I never looked in the hat.")]
    HUSH = 2.6
elif EP == '6':                                                # the thread
    SONG, S_IN, S_BAR, S_END = 'suspended', P6[0], P6[0], P6[1]
    LINES = [('g1', 'man', .9, "You've got a thread."), ('s1', 'sis', .45, "Where?"), ('g2', 'man', .40, "Right there. In the air."), ('s2', 'sis', .75, "Don't pull it."), ('g3', 'man', .50, "It's loose."),
             ('s3', 'sis', 2.0, "What did you just do?"), ('g4', 'man', .55, "It keeps going."), ('s4', 'sis', 1.5, "Okay. Stop. That one was me."), ('g5', 'man', 2.6, "Hello?")]
    HUSH = 1.7
elif EP == '7':                                                # the guest. The same friend, twice
    SONG, S_IN, S_BAR, S_END = 'talk', P7[0], P7[0], P7[1]
    LINES = [('p1', 'pal', .55, "So the guy goes, that's not my dog."), ('g1', 'man', .30, "No he didn't."), ('p2', 'pal', .30, "Swear to God."), ('q1', 'pal2', 1.9, "Hey. Who are you talking to?"), ('g2', 'man', .75, "You."),
             ('q2', 'pal2', .65, "I just got here."), ('g3', 'man', 1.6, "You were telling me about the dog."), ('q3', 'pal2', .65, "What dog?"), ('w1', 'voice', 3.4, "Who are you talking to?")]
    HUSH = 1.5
elif EP == 'dinner':                                                       # the dinner. The roast speaks to him alone; what he answers, they take for an answer to them
    SONG, S_IN, S_BAR, S_END = 'talk', 15.12, 15.12, 28.89      # one bar of breath in, then the drums; "I go to talk" at 23.75
    LINES = [('r1', 'roast', .45, "You look tired."), ('s1', 'son', .60, "I'm fine."), ('m1', 'mom', .35, "Nobody asked, honey."), ('m2', 'mom', .35, "Potatoes?"), ('r2', 'roast', .40, "Do you ever feel invisible?"), ('s2', 'son', .60, "Just a little."),
             ('d1', 'dad', 1.35, "How's the car?"), ('r3', 'roast', .35, "When did you last cry?"), ('s3', 'son', .65, "Tuesday. On the highway."), ('d2', 'dad', .45, "That'll be the brakes."), ('r4', 'roast', 1.0, "Have you told them?"), ('s4', 'son', .65, "They didn't ask."),
             ('m3', 'mom', .50, "Ask what, honey?"), ('s5', 'son', 1.40, "Nothing. It's really good."), ('r5', 'roast', .45, "Thank you."), ('d3', 'dad', .75, "Who wants to say grace?"), ('r6', 'roast', .60, "I would love to.")]
    HUSH = 1.0
try: R = json.load(open(os.path.join(HERE, READS, 'script.json')))
except OSError: R = {}
T, t = {}, 0.0
for i, who, gap, text in LINES:
    d = R[i]['dur'] if i in R else (1.9 if who == 'laugh' else .28 * len(text.split()) + .25); t += gap; T[i] = (round(t, 3), round(t + d, 3)); t += d
DROP = round((t + HUSH) * FPS) / FPS; END = DROP + S_END - S_IN; N = round(END * FPS); at = lambda s: DROP + s - S_IN      # at: a moment of the song on the film's clock
try: BEATS = [at(b) for b in json.load(open(os.path.join(HERE, '..', 'songs', SONG, 'song.json')))['beat_times'] if S_IN - .01 <= b <= S_END + .02]
except OSError: BEATS = []
BARS = [b for b in BEATS if min(abs(b - at(S_BAR) - k) for k in [4 * q * (BEATS[-1] - BEATS[0]) / max(1, len(BEATS) - 1) for q in range(12)]) < .06] if EP == '4' else BEATS[::4]
if __name__ == '__main__': print('drop %.2f end %.2f' % (DROP, END), N); [print(k, v) for k, v in T.items()]; print([round(b, 2) for b in BARS])
