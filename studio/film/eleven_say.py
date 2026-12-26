"""The voiceovers of the lands, in ElevenLabs (Dylan, 2026-12-26: "maybe include a voice over using eleven labs").

    python studio/film/eleven_say.py park OUTDIR        -> park_00.ogg ... + park.json [{line, wav, sec}]

Needs the key, so it runs on a runner (film-samples.yml, "say": ["park"] in try.json). One take a script, bought once and kept on
voice-cache; exits 3 and says why when nothing could be bought."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))

SAY = {
    # the.loose.change's village, read by the voice of the Gary show; Dylan saw these lines and said "Animate and record"
    # second cut (Dylan: "Comments decide what move in period. They get more control")
    'village2': dict(role='tape', mood='brisk', lines=["This town's empty. Whatever you comment moves in.", 'Five ducks? Done.', "Giant frog. That's the bass.", 'And a crown. Sure.', 'Rocks? Drums.', 'Every comment sings a word.', "That one's yours.", 'The comments run this town.']),
    'village': dict(role='tape', mood='brisk', lines=['You comment who moves in. They join the song.', 'Some ducks? They just hum.', "A frog? That's the bass.", 'Some rocks? Drums.', 'And everyone gets one word.', "That one's empty.", 'The comments pick who sings it.']),
    'park2': dict(role='park', mood='brisk', lines=['You comment a ride. Something moves in.', 'The comments pick what moves in next.']),      # Dylan: "it needs to be clear that commenting is what controls it"
    'park': dict(role='park', mood='brisk', lines=['You name a ride. Something moves in.', "Roller coaster? That's a sea serpent.", "Night light? The dragon's mostly asleep.", 'Carousel? She glows for free.', 'Swings? Just mind the antlers.', 'Ferris wheel? He turns it by hand.', 'Nobody asked for the whale. He just likes it here.', 'So. What moves in next?']),
}


def cut(y, words, lines, sr=48000):
    """The take cut into its lines: each new line starts after the last silence before the time ElevenLabs gives its first word
    (those times run up to half a second late on short lines, never early)."""
    import re
    import numpy as np
    h = sr // 100; e = np.sqrt(np.convolve(y ** 2, np.ones(2 * h) / (2 * h), 'same'))[::h]; d = [(a, b) for a, b in np.flatnonzero(np.diff(np.r_[0, (e < .006).astype(int), 0])).reshape(-1, 2) if b - a > 8]; k = 0; at = []
    for l in lines[:-1]: k += len([x for x in l.split() if re.search(r'\w', x)]); t = words[k][1] * 100; at.append([q for q in d if sum(q) / 2 < t - 2][-1])
    assert len(set(at)) == len(lines) - 1, 'two lines ended in one silence'
    a = [int(np.argmax(e > .006))] + [b for _, b in at]; z = [q for q, _ in at] + [len(e) - int(np.argmax(e[::-1] > .006))]; return [y[max(0, (p - 3) * h):(q + 6) * h] for p, q in zip(a, z)]


def main(name, out):
    import cast, eleven, soundfile as sf
    S = SAY[name]; pg = cast.PAGES['film']; os.makedirs(out, exist_ok=True); keep = []
    try: y, w = eleven.raw(eleven.script(S['lines'], S['mood']), pg['roles'][S['role']], S['mood'], 'film', model=pg['model']); got = cut(y, w, S['lines'])
    except eleven.Unavailable as exc: print('::warning::%s was not read: %s' % (name, exc)); sys.exit(3)
    for i, (l, y) in enumerate(zip(S['lines'], got)): f = '%s_%02d.ogg' % (name, i); sf.write(os.path.join(out, f), y, 48000); keep.append(dict(line=l, wav=f, sec=round(len(y) / 48000, 3))); print('%.2f s  %s' % (len(y) / 48000, l))
    json.dump(keep, open(os.path.join(out, name + '.json'), 'w'))


if __name__ == '__main__': main(*sys.argv[1:3])
