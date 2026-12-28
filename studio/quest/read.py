"""An episode of the arcade show read aloud:  python studio/quest/read.py DAY OUT_DIR kokoro [voice] [speed]  |  ... eleven
Leaves NN.ogg + read.json (lines, wav, heard), what quest_video.py --voices takes. eleven: one take of the whole episode in the voice of
studio/cast.py PAGES['quest']; needs the key, so runners only; a reading already paid for comes from the voice-cache branch for nothing."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import soundfile as sf


def main(day, out, engine='kokoro', voice='af_kore', speed='1.12'):
    import quest_video as Q
    paras = Q.script(int(day)); os.makedirs(out, exist_ok=True); keep = []
    if engine == 'eleven':
        import cast, eleven
        pg = cast.PAGES['quest']; got = [(y, 48000, w) for y, w in eleven.read_lines([' '.join(p) for p in paras], pg['roles']['narrator'], pg['mood'], 'quest', model=pg['model'])]
    else:
        import voice as VO
        got = []
        for p in paras: f, _d, w = VO.speak(' '.join(p), voice, float(speed), tail=.1); y, sr = sf.read(f); got.append((y, sr, w))
    for i, (p, (y, sr, w)) in enumerate(zip(paras, got)):
        f = '%02d.ogg' % i; sf.write(os.path.join(out, f), y, sr); keep.append(dict(lines=p, wav=f, heard=[list(x) for x in w]))
    with open(os.path.join(out, 'read.json'), 'w') as f: json.dump(keep, f)
    n, d = sum(len(k['heard']) for k in keep), sum(len(y) / sr for y, sr, _ in got); print('%s: %d words, %.1f s, %.2f words/s' % (voice if engine != 'eleven' else 'eleven', n, d, n / d))


if __name__ == '__main__': main(*sys.argv[1:])
