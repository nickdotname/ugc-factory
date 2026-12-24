#!/usr/bin/env python3
"""Reads the @clubs.create test reels (Clubs himself, the host) once in ElevenLabs and keeps them in studio/clubs/voice.
Runners only (the key is a GitHub secret); goes through studio/eleven.py, so every limit in studio/cast.py applies."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))


def cast_voice(n):
    import cast
    return getattr(cast, n)


S = {
 'v1': ["One of the biggest labels in hip hop started in this dorm room.", "It's 1984. NYU, room seven twelve. And Rick here has drum machines stacked to the ceiling.", "He makes a record. And for the address, he just puts his dorm room.", "Which is insane. Because now strangers are mailing demo tapes to a college student.", "And one of them's from a teenager called LL Cool J.", "But Rick can't do this alone. So he teams up with Russell Simmons.", "And that dorm room becomes Def Jam.", "He didn't need a studio. He needed one other person.", "Which is kind of my whole thing. Hi. I'm Clubs."],
 'v2': ["Nobody in this building is famous yet.", "First floor. Two guys meet in the dorms. They need a bassist, so they run an ad. And exactly one person replies.", "That band is the Pixies.", "Second floor. These two have animation class together. And they are not impressed with each other.", "Their movie wins seven Oscars.", "Third floor. First gig ever. Battle of the bands. They come in third. Out of four.", "That's Vampire Weekend.", "See, nobody in here looked like a big deal. They just found each other early.", "And the top floor? Still empty. So who are you bringing?"],
 'v3': ["You would've scrolled right past this.", "It's 2009. Some student needs music for his first short film. It's five minutes long.", "Swipe left? Yeah. Most people would.", "One guy didn't. He's a student too. And they write the score in a dorm room.", "The director was Ryan Coogler. The composer was Ludwig Göransson.", "They make Fruitvale Station together. Then Creed. Then Black Panther. Then Sinners.", "Sixteen years. Same two guys. And now they've both got Oscars.", "So next time somebody's weird little project comes up, maybe swipe up."],
 'v4': ["Four students. One dorm. Guess the band.", "Behind door one, a guy studying ancient history.", "Door two. Maths and astronomy. Great at parties.", "Door three. Mechanical engineering.", "Door four, anthropology. He's the drummer. Obviously.", "Clue one. It's London, 1996.", "Clue two. Their first band name was Pectoralz. With a Z.", "Clue three. Every album they've ever made went to number one in the UK.", "If you got it on clue one, I'm a little scared of you."],
 # the dealer (test for @nickbenakcasting): one line in, one line a project, one line out
 'dealer': ["Sit down. I got five New York casting calls tonight.", "Short Film with a Twist. They need actors.", "Existential Short. Kinda funny, kinda not. Actors.", "Comedy Sketch Anthology, over in Brooklyn. Actors and writers.", "Digital Comedy Skit. Comedians, this one's yours.", "And The Shadow Boxer. They still need a lead.", "All on Clubs. Free to apply. So, you in?"],
}
VOICE = {'dealer': cast_voice('SAWYER')}


def main():
    import soundfile as sf, cast, eleven
    out = os.path.join(HERE, 'voice'); os.makedirs(out, exist_ok=True)
    print('characters', sum(len(l) for v in S.values() for l in v), eleven.account())
    for n, lines in S.items():
        if os.path.exists(os.path.join(out, n + '.json')): continue
        try: got = eleven.read_lines(lines, VOICE.get(n, cast.DREW), 'plain' if n in VOICE else 'brisk', 'clubs', 48000, 'eleven_v4')
        except eleven.Unavailable as exc: print('::warning::%s: %s' % (n, exc)); continue
        rec = []
        for i, (y, ws) in enumerate(got): sf.write(os.path.join(out, '%s_%d.wav' % (n, i)), y, 48000, subtype='PCM_16'); rec.append(dict(text=lines[i], dur=round(len(y) / 48000, 3), words=ws))
        json.dump(rec, open(os.path.join(out, n + '.json'), 'w')); print(n, sum(r['dur'] for r in rec))
    return 0


if __name__ == '__main__': sys.exit(main())
