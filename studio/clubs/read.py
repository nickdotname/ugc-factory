#!/usr/bin/env python3
"""Reads the @clubs.create test reels (Clubs himself, the host) once in ElevenLabs and keeps them in studio/clubs/voice.
Runners only (the key is a GitHub secret); goes through studio/eleven.py, so every limit in studio/cast.py applies."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
S = {
 'v1': ["This NYU dorm room became a record label.", "It's 1984, and a student named Rick Rubin is making beats in here.", "He puts his dorm address right on the records.", "So people start mailing him demo tapes.", "One of them is from a teenager called LL Cool J.", "Then he teams up with Russell Simmons, and this dorm room becomes Def Jam.", "So go knock on somebody's door."],
 'v2': ["Nobody in this building is famous yet.", "First floor. Two guys meet in the dorms and run an ad for a bassist. One person replies.", "That's the Pixies.", "Second floor. Two students in an animation class. Neither one is impressed by the other.", "Their movie wins seven Oscars.", "Third floor. First gig ever, campus battle of the bands. They come third. Out of four.", "Vampire Weekend.", "Top floor's empty. That one's yours."],
 'v3': ["It's 2009. Would you have swiped up on this?", "Student film, five minutes long, needs a composer.", "Nobody knows this guy. He's just a student.", "But one other student says yes, and they write the score in a dorm room.", "That's Ryan Coogler, and that's Ludwig Göransson.", "Then they make Fruitvale Station. Creed. Black Panther. Sinners.", "Sixteen years later, same two guys, both holding Oscars.", "And the next one starts with a post."],
 'v4': ["Four students. One dorm. Guess the band.", "Door one studies ancient history.", "Door two, maths and astronomy.", "Door three, mechanical engineering.", "And door four, anthropology.", "It's London, 1996, and their first band name is Pectoralz.", "Every album they've made hit number one in the UK.", "Got it? Comment it. No googling."],
}


def free(n, lines):
    """A stand-in in the free voice (Kokoro), so the pictures can be timed while the paid voice waits: studio/clubs/standin."""
    import shutil, voice
    out = os.path.join(HERE, 'standin'); os.makedirs(out, exist_ok=True); rec = []
    if os.path.exists(os.path.join(out, n + '.json')): return
    for i, l in enumerate(lines): p, d, ws = voice.speak(l, 'am_puck', 1.12); shutil.copy(p, os.path.join(out, '%s_%d.wav' % (n, i))); rec.append(dict(text=l, dur=round(d, 3), words=ws))
    json.dump(rec, open(os.path.join(out, n + '.json'), 'w'))


def main():
    import soundfile as sf, cast, eleven
    out = os.path.join(HERE, 'voice'); os.makedirs(out, exist_ok=True)
    print('characters', sum(len(l) for v in S.values() for l in v), eleven.account())
    for n, lines in S.items():
        if os.path.exists(os.path.join(out, n + '.json')): continue
        try: got = eleven.read_lines(lines, cast.DREW, 'brisk', 'clubs', 48000, 'eleven_v4')
        except eleven.Unavailable as exc: print('::warning::%s: %s' % (n, exc)); free(n, lines); continue
        rec = []
        for i, (y, ws) in enumerate(got): sf.write(os.path.join(out, '%s_%d.wav' % (n, i)), y, 48000, subtype='PCM_16'); rec.append(dict(text=lines[i], dur=round(len(y) / 48000, 3), words=ws))
        json.dump(rec, open(os.path.join(out, n + '.json'), 'w')); print(n, sum(r['dur'] for r in rec))
    return 0


if __name__ == '__main__': sys.exit(main())
