"""The readings of one day, from the run's artifacts to the repo:  python studio/show/gather.py DOWNLOADED_DIR studio/show/voice/day2
Every paragraph's .wav becomes NN.ogg, and read.json says what is in it (the same files eleven_read.py leaves)."""
import glob, json, os, sys
import soundfile as sf


def main(src, out):
    os.makedirs(out, exist_ok=True); keep = []
    for i, f in enumerate(sorted(glob.glob(os.path.join(src, '**', '*.json'), recursive=True), key=os.path.basename)):
        d = json.load(open(f)); y, sr = sf.read(os.path.join(os.path.dirname(f), d['wav'])); d['wav'] = '%02d.ogg' % i; sf.write(os.path.join(out, d['wav']), y, sr); keep.append(d)
    json.dump(keep, open(os.path.join(out, 'read.json'), 'w')); return keep


if __name__ == '__main__':
    for d in main(*sys.argv[1:3]): print(d['wav'], d['heard'][-1][2], ' '.join(d['lines']))
