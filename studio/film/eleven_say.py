"""The voiceovers of the lands, in ElevenLabs (Dylan, 2026-12-26: "maybe include a voice over using eleven labs").

    python studio/film/eleven_say.py park OUTDIR        -> park_00.ogg ... + park.json [{line, wav, heard: [[word, start, end]]}]

Needs the key, so it runs on a runner (film-samples.yml, "say": ["park"] in try.json). One take a script, bought once and kept on
voice-cache; exits 3 and says why when nothing could be bought."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))

SAY = {
    'park': dict(role='park', mood='brisk', lines=['You name a ride. Something moves in.', "Roller coaster? That's a sea serpent.", "Night light? The dragon's mostly asleep.", 'Carousel? She glows for free.', 'Swings? Just mind the antlers.', 'Ferris wheel? He turns it by hand.', 'Nobody asked for the whale. He just likes it here.', 'So. What moves in next?']),
}


def main(name, out):
    import cast, eleven, soundfile as sf
    S = SAY[name]; pg = cast.PAGES['film']; os.makedirs(out, exist_ok=True); keep = []
    try: got = eleven.read_lines(S['lines'], pg['roles'][S['role']], S['mood'], 'film', model=pg['model'])
    except eleven.Unavailable as exc: print('::warning::%s was not read: %s' % (name, exc)); sys.exit(3)
    for i, (l, (y, w)) in enumerate(zip(S['lines'], got)): f = '%s_%02d.ogg' % (name, i); sf.write(os.path.join(out, f), y, 48000); keep.append(dict(line=l, wav=f, sec=round(len(y) / 48000, 3), heard=w)); print('%.2f s  %s' % (len(y) / 48000, l))
    json.dump(keep, open(os.path.join(out, name + '.json'), 'w'))


if __name__ == '__main__': main(*sys.argv[1:3])
