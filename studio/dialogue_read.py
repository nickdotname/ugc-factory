#!/usr/bin/env python3
"""The one shouted line of a `dialogue` film, read once by ElevenLabs and kept in studio/dialogue/reads (on Actions: the key is a secret there).

    python studio/dialogue_read.py OUT_DIR            # OUT/<film>-1.ogg, -2.ogg ...: the takes; the film's yaml names the one it uses

Behind studio/eleven.py's guard, ledger and cache. The page is added here and not in cast.py: nothing of it is ever bought at night."""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cast, eleven
TAKES = {'broom': ['[shouting, furious] Some of us are trying to SLEEP!', '[yelling up at the ceiling] SOME of us are trying to sleep!']}

if __name__ == '__main__':
    import soundfile as sf
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); v = dict(cast.SORREL, tempo=1.0, cap=.2); cast.PAGES['dialogue'] = dict(account='what.if.town', live=False, night=75, model='eleven_v4', mood='plain', roles=dict(woman=v))
    for film, lines in TAKES.items():
        assert eleven.cost(eleven.script(lines, 'plain'), 'eleven_v4') <= 75
        for i, (y, w) in enumerate(eleven.read_lines(lines, v, 'plain', 'dialogue', 48000, 'eleven_v4'), 1):
            t = tempfile.mktemp(suffix='.wav'); sf.write(t, y, 48000); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', t, '-c:a', 'libopus', '-b:a', '96k', os.path.join(out, '%s-%d.ogg' % (film, i))], check=True); print(film, i, '%.2f s' % (len(y) / 48000), w)
        rec = eleven.held(eleven.script(lines, 'plain'), v, 'plain', 'eleven_v4'); print('credits', rec and rec.get('credits'))
