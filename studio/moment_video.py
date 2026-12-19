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


def inner_fx(wav, t, out):
    """The tripper's inner voice: dry when sober, an echo that grows with the trip, a long decay and a slight drift at the
    peak, one echo left over at the comedown (Muse, Voices 2026-12-19: the inner voice's reverb is the trip meter)."""
    if t < 3: return wav
    if t < 6: af = 'aecho=0.8:0.5:180:0.32'
    elif t < 11: af = 'aecho=0.8:0.55:180|360:0.4|0.22,vibrato=f=0.7:d=0.12'
    elif t < 17: af = 'asetrate=23040,aresample=24000,aecho=0.8:0.7:220|520|900|1400:0.5|0.36|0.24|0.14,apad=pad_dur=1.4'
    else: af = 'aecho=0.8:0.4:260:0.25'
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', af, out], capture_output=True, text=True)
    return out if r.returncode == 0 else wav


def npc_fx(wav, t, out):
    """A person of the place: plain and normal when sober and at the comedown; heard through the trip in between, a
    slow wobble and a trailing delay (Dylan: trippy voices from the characters, "delayed with time modulation")."""
    if t < 3 or t >= 17: return wav
    af = 'vibrato=f=0.9:d=0.3,aecho=0.8:0.55:240|480:0.42|0.24,apad=pad_dur=0.8'
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', af, out], capture_output=True, text=True)
    return out if r.returncode == 0 else wav


def plot_voices(sp, tmp):
    """The trip's plot (specs.TRIP_PLOT): every line spoken in its voice, placed at its beat (OUTER half a second late,
    nothing overlapping), and the captions for muted viewing. The comedown's lines (the last two: the twist) always
    play, on time; a line before them that would run into the comedown is left out instead (the first sample run,
    2026-12-19, lost the twist when the early lines ran long). -> ([(wav, at)], subs)"""
    import voice
    plot = sp.get('plot') or []
    said = []
    for k, (t, who, text) in enumerate(plot):
        v = VOICE if who in ('INNER', 'OUTER') else specs.NPC_VOICE.get(who, 'af_sarah')
        said.append(voice.speak(text, voice=v, speed=1.1)[0])
    cd = sp.get('comedown') or 17.0
    lines, subs, free = [], [], 0.0
    for k, ((t, who, text), w) in enumerate(zip(plot, said)):
        final = k >= len(plot) - 2 and t >= cd - 0.5
        at = max(t + (0.5 if who == 'OUTER' else 0.0), free + 0.1)
        if who == 'INNER': w = inner_fx(w, at, os.path.join(tmp, 'in%d.wav' % k))
        elif who != 'OUTER': w = npc_fx(w, at, os.path.join(tmp, 'npc%d.wav' % k))
        d = dur(w); spoken = d - (1.4 if who == 'INNER' and 11 <= at < 17 else 0.8 if who not in ('INNER', 'OUTER') and 3 <= at < 17 else 0.0)
        if not final and at + spoken > cd - 0.2: continue                # would run into the comedown: left out
        if at + min(spoken, 2.5) > sp['dur'] - 0.3: break
        lines.append((w, at)); subs.append(dict(t0=round(at, 2), t1=round(at + max(1.0, spoken), 2), who=who, text=text))
        free = at + spoken
    return lines, subs


def dur(p): return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    mode = os.environ.get('CQ_MOMENT', 'trip'); rng = random.Random(seed * 13 + 5)
    sp = specs.spec('home' if mode == 'memory' else mode, seed, K.pick)
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0; t1 = float(w.split(',')[1]) if w else t0 + 13
    talk = mode == 'trip' and K.pick('talk', ['on', 'on', 'on', 'off'], rng) == 'on'      # 2026-12-19: the place's people speak during the trip
    sp['dur'] = (22.5 if talk else round(max(11.0, min(15.0, t1 - t0)), 2)) if mode == 'trip' else round(max(9.0, min(12.0, t1 - t0)), 2)   # one scene is the whole video
    tmp = tempfile.mkdtemp(prefix='mo-'); intro = os.path.join(tmp, 'intro.mp4'); sp['out'] = intro
    plotted = None
    if talk and sp.get('plot') and K.pick('voice', ['on', 'off'], rng) == 'on':
        # 2026-12-19 (Dylan: "more plot and different voices"; Muse's Story Formats doc): the 5-beat trip, voiced, captioned
        try:
            plotted = plot_voices(sp, tmp); sp['subs'] = plotted[1]; sp['comedown'] = 17.0
        except Exception as exc:
            print('moment: no plot voices (%s)' % exc, file=sys.stderr); K.CHOSEN['voice'] = 'off'; plotted = None
    if talk and not plotted: sp['dur'] = round(max(13.0, min(15.0, t1 - t0)), 2)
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
        if plotted:
            import voice
            quiet = os.path.join(tmp, 'song_q.wav')                    # the peak's one-second silence (Muse: the silence beat)
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', song_wav, '-af', "volume=0:enable='between(t,11.0,12.0)'", quiet], capture_output=True)
            try: audio = voice.mix(quiet if os.path.exists(quiet) else song_wav, plotted[0], os.path.join(tmp, 'mix.m4a'), stems=voice.stems_of(song_dir), t0=t0)
            except Exception as exc: print('moment: plot mix failed (%s)' % exc, file=sys.stderr); K.CHOSEN['voice'] = 'off'
        elif mode == 'trip' and sp.get('say') and not talk and K.pick('voice', ['on', 'off'], rng) == 'on':
            # the narrator: the setup over the muffled start, the absurd moment as it happens (3.1 s)
            try:
                import voice
                said = [voice.speak(line, voice=VOICE)[0] for line in sp['say']]
                lines = [(said[0], .25), (said[1], 3.1)]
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
