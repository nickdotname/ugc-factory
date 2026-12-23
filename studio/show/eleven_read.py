"""A whole episode in the show's ElevenLabs voice, read as ONE take and cut into its paragraphs:

    show_video.py SONG 2 day.json --script;  python studio/show/eleven_read.py day.json studio/show/voice/day2 [mood]

Same files as read.py leaves (NN.ogg + read.json: lines, wav, heard), so show_video.py --voices takes either. Needs the key, so it
runs on a GitHub runner; a reading already paid for is taken from the voice-cache branch. On any trouble it exits 3 and says why:
then read the episode with read.py (Chatterbox) as before."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import cast, eleven, soundfile as sf


def main(script, out, mood=None, voice=None):
    pg = cast.PAGES['show']; paras = json.load(open(script)); os.makedirs(out, exist_ok=True)
    got = eleven.read_lines([' '.join(p) for p in paras], voice or pg['roles']['narrator'], mood or pg['mood'], 'show', model=pg['model'])
    keep = []
    for i, (lines, (y, words)) in enumerate(zip(paras, got)):
        f = '%02d.ogg' % i; sf.write(os.path.join(out, f), y, 48000); keep.append(dict(lines=lines, wav=f, heard=words))
    json.dump(keep, open(os.path.join(out, 'read.json'), 'w')); return keep


if __name__ == '__main__':
    try: main(*sys.argv[1:4])
    except eleven.Unavailable as exc: print('::warning::the show was not read: %s' % exc); sys.exit(3)
