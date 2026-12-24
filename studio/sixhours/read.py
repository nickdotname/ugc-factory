"""An episode of Six Hours read aloud:  python studio/sixhours/read.py DAY kokoro [voice] [speed]  |  ... DAY eleven
Leaves studio/sixhours/voice/dayN/NN.ogg + read.json (lines, wav, heard, engine). eleven: one take of the whole episode in the voice of
studio/cast.py PAGES['sixhours']; it needs the key, so runners only, and a reading already paid for comes from the voice-cache branch free."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import soundfile as sf


def main(day, engine='kokoro', voice='am_michael', speed='1.1'):
    from sixhours import episodes as EP
    paras = EP.lines(int(day)); out = os.path.join(HERE, 'voice', 'day%d' % int(day)); keep = []
    if engine == 'eleven':
        import cast, eleven
        pg = cast.PAGES['sixhours']; got = [(y, 48000, w) for y, w in eleven.read_lines([' '.join(p) for p in paras], pg['roles']['narrator'], pg['mood'], 'sixhours', model=pg['model'])]
    else:
        import voice as VO
        got = []
        for p in paras: f, _d, w = VO.speak(' '.join(p), voice, float(speed), tail=.1); y, sr = sf.read(f); got.append((y, sr, w))
    os.makedirs(out, exist_ok=True)
    for i, (p, (y, sr, w)) in enumerate(zip(paras, got)): f = '%02d.ogg' % i; sf.write(os.path.join(out, f), y, sr); keep.append(dict(lines=p, wav=f, heard=[list(x) for x in w], engine=engine))
    with open(os.path.join(out, 'read.json'), 'w') as f: json.dump(keep, f)
    n, d = sum(len(k['heard']) for k in keep), sum(len(y) / sr for y, sr, _ in got); print('%s: %d words, %.1f s, %.2f words/s' % (engine, n, d, n / d))


if __name__ == '__main__': main(*sys.argv[1:])
