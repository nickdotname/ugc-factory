"""An episode read aloud:  python studio/sixhours/read.py EP free | eleven
Leaves studio/sixhours/voice/epN/NN.ogg + read.json (who, line, wav, heard, engine). free: Kokoro. eleven: the voices of studio/cast.py
PAGES['sixhours'], one take a person; needs the key, so runners only, and what was paid for once comes from the voice-cache branch for
nothing. A hand has its owner's voice, played faster and higher (PITCH, in studio/sixhours_video.py)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import soundfile as sf
FREE = dict(priest=('bm_george', 1.12), red=('am_michael', 1.15), blue=('am_puck', 1.15))
OWNER = lambda who: who.replace('hand', '')


def main(ep, engine='free'):
    from sixhours import episodes as EP
    ls = EP.lines(int(ep)); out = os.path.join(HERE, 'voice', 'ep%d' % int(ep)); got = {}
    if engine == 'eleven':
        import cast, eleven
        pg = cast.PAGES['sixhours']; print('characters:', sum(len(t) for _w, t in ls))
        for p in FREE:
            ks = [i for i, (w, _t) in enumerate(ls) if OWNER(w) == p]
            for i, (y, w) in zip(ks, eleven.read_lines([ls[i][1] for i in ks], pg['roles'][p], pg['mood'], 'sixhours', model=pg['model'])): got[i] = (y, 48000, w)
    else:
        import voice as VO
        for i, (w, t) in enumerate(ls): v, sp = FREE[OWNER(w)]; f, _d, h = VO.speak(t, v, sp, tail=.08); y, sr = sf.read(f); got[i] = (y, sr, h)
    os.makedirs(out, exist_ok=True); keep = []
    for i, (w, t) in enumerate(ls): y, sr, h = got[i]; f = '%02d.ogg' % i; sf.write(os.path.join(out, f), y, sr); keep.append(dict(who=w, line=t, wav=f, heard=[list(x) for x in h], engine=engine))
    with open(os.path.join(out, 'read.json'), 'w') as f: json.dump(keep, f)
    print(engine, len(ls), 'lines, %.1f s' % sum(len(y) / sr for y, sr, _ in got.values()))


if __name__ == '__main__': main(*sys.argv[1:])
