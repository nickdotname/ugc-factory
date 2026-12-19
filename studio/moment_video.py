#!/usr/bin/env python3
"""Styles `tripintro` (psychedelic.station: studio/animkit/skills/sims/trip.html, the whole trip in the life-sim look) and
`memoryintro` (nostalgia.hub.vhs: studio/animkit/skills/ps2/home.html, PS2 "home before the streetlights come on").
OLDER NOTES (the first version): a character opening, then the page's
own visuals. A life-sim moment (studio/animkit/skills/sims/moment.html, the vendored MIT kit): the Sim at home, a game
message ("You take a huge hit / off to the DMT realm", "You're 9 again / summer break, 2004"), the song muffled as if
through a wall; then the camera dives into his eyes (trip) or the old CRT (memory), a white flash, and the song comes in
full over the page's visuals: psy_video.py (trip) or familiar_video.py (memory, the PS2 vistas).

    python studio/moment_video.py SONG_DIR SEED OUT.mp4     (CQ_MOMENT=trip|memory; CQ_WINDOW="t0,t1"; CQ_KNOBS)"""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'animkit'))
import knobs as K
import specs

AFTER = {'trip': 'psy_video.py', 'memory': 'familiar_video.py'}
VOICE = 'am_michael'                            # psychedelic.station's narrator (Kokoro); one voice for the page
XF = 0.3                                      # the white flash between the two halves


def trippy(wav, pitch, out):
    """A character's line, heard through the trip: slowed and dropped by `pitch` (tape-speed), a slow wow in the pitch,
    and a delay that trails it (the "time modulation" Dylan asked for)."""
    sr = 24000
    af = ('asetrate=%d,aresample=%d,vibrato=f=0.9:d=0.55,aecho=0.8:0.6:240|480|720:0.5|0.32|0.18,'
          'flanger=delay=2:depth=3:speed=0.25,apad=pad_dur=1.2' % (int(sr * pitch), sr))
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', af, out], capture_output=True, text=True)
    if r.returncode: raise RuntimeError('trippy failed: ' + r.stderr[-300:])
    return out


def dur(p): return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    mode = os.environ.get('CQ_MOMENT', 'trip'); rng = random.Random(seed * 13 + 5)
    sp = specs.spec('home' if mode == 'memory' else mode, seed, K.pick)
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0; t1 = float(w.split(',')[1]) if w else t0 + 13
    talk = mode == 'trip' and K.pick('talk', ['on', 'on', 'on', 'off'], rng) == 'on'      # 2026-12-19: the place's people speak during the trip
    sp['dur'] = (round(max(16.0, min(19.0, t1 - t0)), 2) if talk else round(max(11.0, min(15.0, t1 - t0)), 2)) if mode == 'trip' else round(max(9.0, min(12.0, t1 - t0)), 2)   # one scene is the whole video
    tmp = tempfile.mkdtemp(prefix='mo-'); intro = os.path.join(tmp, 'intro.mp4'); sp['out'] = intro
    sj = os.path.join(tmp, 'intro.json'); json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    build = os.path.join(HERE, 'animkit', 'skills', *(('sims', 'build_trip.py') if mode == 'trip' else ('ps2', 'build_home.py')))
    r = subprocess.run([sys.executable, build, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(intro): sys.exit('moment scene failed:\n' + r.stdout[-2000:] + r.stderr[-2000:])
    if True:
        # one scene. trip: the song muffled (through a wall) until the hit lands at 1.75 s, then in full. memory: the song throughout
        af = ("lowpass=f=420:enable='lt(t,1.75)',volume=0.45:enable='lt(t,1.75)'," if mode == 'trip' else "") + "afade=t=in:d=0.3,afade=t=out:st=%.2f:d=0.6" % (dur(intro) - 0.6)
        song_wav = os.path.join(tmp, 'song.wav')
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % t0, '-t', '%.3f' % dur(intro), '-i', os.path.join(song_dir, 'master.ogg'), '-af', af, song_wav], capture_output=True, text=True)
        if r.returncode: sys.exit('song clip failed: ' + r.stderr[-800:])
        audio = song_wav
        if mode == 'trip' and sp.get('say') and K.pick('voice', ['on', 'off'], rng) == 'on':
            # the narrator: the setup over the muffled start, the absurd moment as it happens (3.1 s)
            try:
                import voice
                said = [voice.speak(line, voice=VOICE)[0] for line in sp['say']]
                lines = [(said[0], .25), (said[1], 3.1)]
                if talk:                                  # the place's people, warped, one after another through the trip
                    at = 6.0
                    for k, (who, pitch, line) in enumerate(sp.get('talk') or []):
                        w = trippy(voice.speak(line, voice=who)[0], pitch, os.path.join(tmp, 'talk%d.wav' % k))
                        if at + dur(w) > sp['dur'] - 0.8: break
                        lines.append((w, at)); at += dur(w) + 0.9
                audio = voice.mix(song_wav, lines, os.path.join(tmp, 'mix.m4a'), stems=voice.stems_of(song_dir), t0=t0)
            except Exception as exc:                      # no voice tonight: the music-only version
                print('moment: no narration (%s)' % exc, file=sys.stderr); K.CHOSEN['voice'] = 'off'
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', intro, '-i', audio, '-map', '0:v', '-map', '1:a',
                            '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
        if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
        rec = K.record(); rec['spec'] = {k: v for k, v in sp.items() if k not in ('out',)}
        json.dump(dict(rec, plan=dict(t0=t0, t1=t0 + dur(out))), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
        shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs']); return
    # the page's own visuals, on the same window of the song
    after = os.path.join(tmp, 'after.mp4'); env2 = dict(os.environ); env2.pop('CQ_KNOBS', None)
    r = subprocess.run([sys.executable, os.path.join(HERE, AFTER[mode]), song_dir, str(seed), after], env=env2, capture_output=True, text=True)
    if not os.path.exists(after): sys.exit('%s failed:\n%s' % (AFTER[mode], r.stderr[-2500:]))
    di = dur(intro)
    a0 = max(0.0, t0 - di + XF)
    # intro audio: the song before the window, muffled and low (heard through a wall); then the visuals' own audio in full
    fc = ('[0:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p[v0];[1:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p[v1];'
          '[v0][v1]xfade=transition=fadewhite:duration=%.2f:offset=%.3f[v];'
          '[2:a]atrim=0:%.3f,lowpass=f=420,volume=0.45,afade=t=in:d=0.4[a0];[1:a]anull[a1];[a0][a1]acrossfade=d=%.2f[a]' % (XF, di - XF, di, XF))
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', intro, '-i', after, '-ss', '%.3f' % a0, '-i', os.path.join(song_dir, 'master.ogg'),
                        '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('compose failed: ' + r.stderr[-1500:])
    rec = K.record(); rec['knobs']['after'] = AFTER[mode][:-9]
    bj = after[:-4] + '.json'
    if os.path.exists(bj):                       # the second half's own choices are learnable too (prefixed)
        b = json.load(open(bj))
        for k, v in (b.get('knobs') or {}).items(): rec['knobs']['b_' + k] = v
        for k, v in (b.get('menu') or {}).items(): rec['menu']['b_' + k] = v
    rec['spec'] = {k: v for k, v in sp.items() if k not in ('out', 'template')}
    json.dump(dict(rec, plan=dict(t0=t0, t1=t0 + dur(out) - di)), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
    print('done', out, rec['knobs'])


if __name__ == '__main__':
    main()
