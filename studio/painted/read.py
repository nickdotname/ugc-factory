#!/usr/bin/env python3
"""The voices of `painted` films, free (Chatterbox in invented voices, as studio/whatif/tell.py): every take of every breath is kept, with its
word times, so that each line can be chosen by itself.  A runner's python:  read.py VOICE OUTDIR"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SET = {'guy_soft': dict(ex=(.45, .55, .5, .65), cfg=(.4, .35, .35, .3), pace=2.9), 'guy_dry': dict(ex=(.5, .6, .55, .7), cfg=(.4, .35, .3, .35), pace=3.3),
       'flat': dict(ex=(.35, .45, .4, .5), cfg=(.5, .45, .4, .5), pace=3.0), 'elder': dict(ex=(.45, .6, .5, .35), cfg=(.4, .3, .35, .45), pace=2.9)}
GUY = {'a': "Hi. I lost an umbrella. Um, just the black one.", 'b': "I didn't know I lost that. Wait. That's my grandpa.",
       'c': "I can't carry all this. I took the bus. Is there, like, a storage fee?", 'd': "And this one? Is he mad at me?"}
CLERK = {'a': "You've lost eleven. They're all the black one.", 'b': "While you're here. The summer you were nine.", 'c': "Nobody does. They come in about the umbrella.",
         'd': "The night shift loves him. You've been paying it.", 'e': "That's you. The one who kept drawing.", 'f': "No. He thinks you went to get a pencil."}
LAUGH = {'l1': "Heh heh heh. Ha ha ha ha! Oh, dear. Ha ha!", 'l2': "Ha! Ha ha ha ha ha. Oh, ho ho, that's good."}

SET.update(calm=dict(ex=(.25, .35, .3, .4), cfg=(.5, .45, .4, .5), pace=2.5), blue=dict(ex=(.55, .7, .6, .75), cfg=(.4, .35, .45, .3), pace=3.5)); SET['suit'] = dict(ex=(.6, .75, .65, .8), cfg=(.45, .4, .35, .5), pace=3.5)
# episode 2, the barber: who reads what (calm is his own voice, as the mirror has it)
_G = {'a': "Just a little off the top. I don't know, honestly.", 'b': "I'd have to ask somebody.", 'c': "I stopped.", 'd': "I don't know who that is."}
_R = {'a': "Off the top of what? Not for money.", 'b': "Is there anything you actually want?", 'c': "You used to sing.", 'd': "You should look."}
_B = {'a': "So, what are we doing today? What do you do?", 'b': "Ah. Consulting. Big plans this weekend?", 'c': "Married! Nice.", 'd': "Good for you. I never could.", 'e': "There he is. Recognize him?", 'f': "That's the fade, man. You wanna see the back?"}
# episode 3, the network
_N = {'a': "Is there any signal out here? I've got one bar.", 'b': "So who invented it? So AI was always going to happen?", 'c': "Is it going to take my job?", 'd': "I send emails. About the other emails.", 'e': "Then what am I for?"}
_D = {'a': "There has been signal here for four hundred million years. That's me.", 'b': "Nobody invents it. Things that connect, connect.", 'c': "First, cells. Then roots. Then cities. Then the thing in your hand.", 'd': "Somebody was always going to plug it in. What is your job?", 'e': "Let it have that.", 'f': "The roots never asked me that. You're the part that asks.", 'g': "Look down."}
THREE = {'kid': _N, 'deep': _D}; SET.update(kid=dict(ex=(.5, .6, .55, .7), cfg=(.4, .35, .45, .35), pace=3.3), deep=dict(ex=(.4, .55, .45, .6), cfg=(.4, .35, .45, .35), pace=2.7))
# episode 4, the DMV: the clerk is somebody else every time, so the clerk is five voices
FOUR = {'blue': {'a': "Finally. I've been here since nine.", 'b': "I just need to renew my license.", 'c': "Those aren't me.", 'd': "Can she hurry up?", 'f': "What about my dad?"},
        'elder': {'a': "Not yet. You'll see how tired he was."}, 'suit': {'a': "You've been here since the beginning."}, 'woman': {'a': "Which one?", 'b': "Be nice. You're her next.", 'c': "Number one.", 'd': "Look here, please."},
        'kid': {'a': "Not at the same time."}}
SET.update(woman=dict(ex=(.5, .65, .6, .75), cfg=(.4, .35, .45, .3), pace=3.2), hush=dict(ex=(.35, .5, .4, .55), cfg=(.45, .35, .4, .3), pace=2.5))
TWO = {'guy_soft': _G, 'calm': _R, 'suit': _B, 'blue': _B}
# episodes 5, 6, 7 (the man in the doorway, the thread, the guest) are read together: "ep5 read blue kid woman"
SPOOKY = {'blue': {'5a': "There's a man in the doorway. What does he want?", '5b': "He was further away before. What's he waiting for?", '6a': "You've got a thread. Right there. In the air.", '6b': "It's loose. It keeps going.", '6c': "Is anybody there? Hello?", '7a': "Come on. No he didn't.", '7b': "You. You were telling me about the dog."},
          'kid': {'5c': "Yeah. That's just him. He's only waiting.", '5d': "No. You were. I never looked in the hat.", '7c': "So the guy goes, that's not my dog. Swear to God.", '7d': "Hey. Who are you talking to? I just got here.", '7e': "I don't have a dog. What dog?"},
          'woman': {'6d': "Where? Don't pull it.", '6e': "What did you just do? Okay. Stop. That one was me.", '7f': "Who are you talking to?"}}
STOCK = ('elder', 'blue', 'suit', 'kid', 'deep', 'woman', 'hush')


def main(who, out, ep='1'):
    import numpy as np, soundfile as sf, torch, librosa, narrator as N
    N.VOICES[who] = dict(SET[who], ref=who if who in STOCK else 'tell_guy_soft' if who == 'calm' else 'tell_' + who); os.makedirs(out, exist_ok=True); m, asr = N.models(); v = N.VOICES[who]; rec = []
    only = sys.argv[4:] or None
    todo = dict(GUY if who.startswith('guy') else CLERK)
    if who == 'elder': todo.update(LAUGH)
    if ep != '1': todo = {'2': TWO, '3': THREE, '4': FOUR, '5': SPOOKY}[ep][who]
    for b, text in todo.items():
        N.conds(m, who)
        for k in range(5 if ep == '1' else 6):
            torch.manual_seed(31 + 97 * k + ord(b[-1])); y = np.asarray(m.generate(text, exaggeration=v['ex'][k % 4], cfg_weight=v['cfg'][k % 4], temperature=.8).squeeze(), 'float32').reshape(-1); sr = m.sr
            h = [(x.word.strip(), float(x.start), float(x.end)) for s in asr.transcribe(librosa.resample(y, orig_sr=sr, target_sr=16000), word_timestamps=True, language='en', condition_on_previous_text=False)[0] for x in s.words]
            f = '%s-%s%d' % (who, b, k); sf.write(os.path.join(out, f + '.flac'), y, sr); r = dict(f=f, text=text, dur=round(len(y) / sr, 2), heard=' '.join(x[0] for x in h), raw=h, words=N.fit(text, h) if h else [], pitch=N.pitch(y, sr)); rec.append(r); print('@@', f, r['dur'], r['pitch'], r['heard'], flush=True)
    json.dump(rec, open(os.path.join(out, who + '.json'), 'w'), indent=0)


if __name__ == '__main__': main(*sys.argv[1:4])
