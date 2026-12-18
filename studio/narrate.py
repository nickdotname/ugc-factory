#!/usr/bin/env python3
"""An AI narrator over a finished explainer (earth.data.live / math.explainer, Dylan's friend's idea 2026-12-18: some
with a voice-over, some music only, and let the numbers decide). The captions are the script: fragments that run on
("then your text drops into" + "fibre-optic cable") are read as one sentence, each starting where its caption appears;
a sentence that would run into the next is read faster (up to 1.35x). The music ducks under the voice.

    python studio/narrate.py IN.mp4 EPISODE.py OUT.mp4 [VOICE]      (EPISODE.py: a zd episode with CAPS)"""
import ast, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
VOICE = 'am_michael'
DUCK, LUFS = -20.0, -12.0          # Dylan 2026-12-18: voice louder, music further down under it


def caps_of(path):
    for node in ast.parse(open(path).read()).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == 'CAPS':
            return [(c[0], c[1]) for c in ast.literal_eval(node.value)]
    sys.exit('no CAPS in %s' % path)


def sentences(caps):
    """join a caption to the one before when that one has no end and this one is a short tail."""
    out = []
    for t, s in caps:
        if out and not out[-1][1].rstrip().endswith(('?', '.', '!')) and len(s.split()) <= 4 and t - out[-1][2] < 2.6:
            j = ' ' if out[-1][1].split()[-1] in ('into', 'to', 'of', 'the', 'a', 'phones') else ', '
            out[-1] = (out[-1][0], out[-1][1] + j + s, t)
        else:
            out.append((t, s, t))
    return [(t, s) for t, s, _ in out]


def spoken(s):
    return (s.replace('2πr', 'two pi r').replace('4πr²', 'four pi r squared').replace('πr', 'pi r').replace('²', ' squared')
             .replace('400,000', '400 thousand').replace('30 km', '30 kilometres').replace('=', 'equals'))


def main():
    src, ep, out = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3]); vo = sys.argv[4] if len(sys.argv) > 4 else VOICE
    import voice
    sen = sentences(caps_of(ep)); tmp = tempfile.mkdtemp(prefix='nar-'); clips = []
    end = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
    for i, (t, s) in enumerate(sen):
        room = (sen[i + 1][0] if i + 1 < len(sen) else end) - t - 0.15
        sp = 1.1
        while True:
            wav, d, _ = voice.speak(spoken(s), voice=vo, speed=sp, out_wav=os.path.join(tmp, 'l%02d.wav' % i))
            if d <= room or sp >= 1.35: break
            sp = min(1.35, max(sp + .08, sp * d / max(room, .1) * 1.02))     # faster each try, never slower
        clips.append((wav, t + 0.05))
    song = os.path.join(tmp, 'song.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '2', '-ar', '48000', song], check=True)
    mixed = voice.mix(song, clips, os.path.join(tmp, 'mix.m4a'), duck_db=DUCK, lufs=LUFS)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-i', mixed, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', '-movflags', '+faststart', out], check=True)
    print('done', out, len(clips), 'lines')


if __name__ == '__main__':
    main()
