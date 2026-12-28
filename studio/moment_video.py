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


PLOT_SPEEDS = (1.1, 1.18, 1.25)                 # Kokoro speeds: the normal one, then faster when a line that must play doesn't fit
PLOT_MAX_DUR = 24.0                             # a comedown that runs long may stretch the video this far (nightly.yaml: join 24)
PLOT_GAP = 0.1                                  # between two lines
PEAK_SLIDE = 1.5                                # the peak line may start this late when the escalation runs long


def plan_plot(plot, length, dur, cd=17.0, speeds=PLOT_SPEEDS, max_dur=PLOT_MAX_DUR):
    """Where every line of a trip's plot goes. plot: [(t, who, text)]; length(k, speed, at) -> seconds of speech of line k
    read at `speed` and starting at `at`. Two kinds of line always play: the peak line (the first with 11 <= t < cd) and
    the comedown's lines (t >= cd: the twist). Everything else is fitted around them, read faster if that saves it and
    left out if not; the comedown is read faster, then the video grows (to max_dur), then the comedown starts at cd.
    Nothing overlaps. -> ([(k, at, speed, seconds)], dur)"""
    lead = lambda k: 0.5 if plot[k][1] == 'OUTER' else 0.0
    finals = [k for k, b in enumerate(plot) if b[0] >= cd]
    body = [k for k in range(len(plot)) if k not in finals]
    peak = next((k for k in body if plot[k][0] >= 11.0), None)
    pre = [k for k in body if peak is None or k < peak]; post = [k for k in body if peak is not None and k > peak]
    limit = cd - 0.2                                           # the trip's lines are over by here

    def lay(ks, free, deadline, speed):
        """In order, each at its beat or right after the one before; a line that would pass the deadline is left out."""
        out = []
        for k in ks:
            at = max(plot[k][0] + lead(k), free + PLOT_GAP if out or free else free)
            for sp_ in [x for x in speeds if x >= speed]:
                n = length(k, sp_, at)
                if at + n <= deadline: out.append((k, at, sp_, n)); free = at + n; break
        return out, free

    placed, free = [], 0.0
    if peak is None:
        placed, free = lay(pre, 0.0, limit, speeds[0])
    else:
        t_pk = plot[peak][0] + lead(peak); best = None
        for vp, vk in sorted(((a, b) for a in speeds for b in speeds), key=lambda x: (max(x), sum(x))):
            n = length(peak, vk, t_pk)
            start_max = min(t_pk + PEAK_SLIDE, limit - n)          # the latest the peak line may start
            fits = start_max >= t_pk
            if not fits: start_max = max(11.0, limit - n)          # too long even so: it starts early, in the silence
            got, end = lay(pre, 0.0, start_max - PLOT_GAP, vp)
            at = max(min(t_pk, start_max), end + PLOT_GAP if got else 0.0)
            pk = (peak, at, vk, length(peak, vk, at)); more, over = lay(post, at + pk[3], limit, vk)
            score = (fits, len(got) + len(more))                   # what comes after the peak counts too: in a plot every line causes the next (2026-12-22)
            if best is None or score > best[0]: best = (score, got + [pk] + more, over)
            if fits and len(got) + len(more) == len(pre) + len(post): break
        placed, free = best[1], best[2]
    if finals:
        floor = free + PLOT_GAP if placed else 0.0

        def tail(speed, pull=0.0):
            out, f = [], floor - PLOT_GAP
            for j, k in enumerate(finals):
                at = max(plot[k][0] + lead(k) - (pull if j == 0 else 0.0), f + PLOT_GAP)
                n = length(k, speed, at); out.append((k, at, speed, n)); f = at + n
            return out, f
        for v in speeds:
            out, end = tail(v)
            if end <= dur - 0.3: break
        if end > dur - 0.3:
            over = end + 0.3 - max_dur
            if over > 0: out, end = tail(speeds[-1], min(over, max(0.0, plot[finals[0]][0] + lead(finals[0]) - cd)))
            dur = min(max_dur, max(dur, round(end + 0.3 + 0.049, 1)))
        placed += out
    return placed, dur


CAST = {'INNER': 'narrator', 'OUTER': 'narrator', 'AUNT': 'woman', 'MOM': 'woman', 'TEACHER': 'elder', 'DAD': 'elder'}      # 2026-12-22: the storytellers (studio/narrator.py); Kokoro is the fallback for a whole plot


def lines_of(plot): return [(CAST.get(who, 'woman'), text) for _t, who, text in plot]


def plot_voices(sp, tmp):
    """The trip's plot (specs.TRIP_PLOT): every line spoken in its voice, placed at its beat (OUTER half a second late,
    nothing overlapping), and the captions for muted viewing. The peak line and the comedown's lines (the twist) always
    play (plan_plot): the lines around them are read faster or left out, and sp['dur'] grows up to PLOT_MAX_DUR when the
    last line needs it (the first sample runs, 2026-12-19, lost the twist, then Question 14's peak and last line).
    -> ([(wav, at)], subs)"""
    import voice
    plot = [tuple(b) for b in (sp.get('plot') or [])]
    cd = sp.get('comedown') or 17.0
    said, bank = {}, {}
    free = lambda who: VOICE if who in ('INNER', 'OUTER') else specs.NPC_VOICE.get(who, 'af_sarah')
    paid = voice.book('trip', [(who, text, free(who), PLOT_SPEEDS[0]) for _t, who, text in plot])
    try:                                                                  # not bought: the storytellers' bank, then Kokoro
        if paid or os.environ.get('CQ_NARRATOR_OFF'): raise voice.VoiceUnavailable('ElevenLabs reads it' if paid else 'off')
        bank = voice.clips('trip-%s' % sp.get('plotname'), lines_of(plot), tmp)
    except Exception as exc: print('moment: no storytellers (%s)' % exc, file=sys.stderr)
    sp['narrator'] = 'chatterbox' if bank else 'eleven' if paid else 'kokoro'

    def say(k, speed):
        if (k, speed) not in said:
            t, who, text = plot[k]
            if bank: said[(k, speed)] = voice.faster(bank[k], speed / PLOT_SPEEDS[0], os.path.join(tmp, 'p%02d_%s.wav' % (k, speed)))[:2]
            else: said[(k, speed)] = voice.speak(text, voice=free(who), speed=speed)[:2]
        return said[(k, speed)]

    def length(k, speed, at):                     # the peak's INNER is tape-slowed (inner_fx: asetrate 23040 of 24000)
        return say(k, speed)[1] * (24000 / 23040.0 if plot[k][1] == 'INNER' and 11 <= at < 17 else 1.0)

    placed, sp['dur'] = plan_plot(plot, length, sp['dur'], cd)
    placed.sort(key=lambda x: x[1])
    lines, subs = [], []
    for j, (k, at, speed, n) in enumerate(placed):
        t, who, text = plot[k]; w = say(k, speed)[0]
        if who == 'INNER': w = inner_fx(w, at, os.path.join(tmp, 'in%d.wav' % k))
        elif who != 'OUTER': w = npc_fx(w, at, os.path.join(tmp, 'npc%d.wav' % k))
        nxt = placed[j + 1][1] if j + 1 < len(placed) else sp['dur']
        t1 = max(at + n, min(at + 1.0, nxt - 0.05))               # a caption stays a second at least, never into the next
        lines.append((w, at)); subs.append(dict(t0=round(at, 2), t1=round(t1, 2), who=who, text=text, speed=speed))
    return lines, subs


SECOND = {'funeral': ('classroom', 'dinner'), 'classroom': ('dinner', 'funeral'), 'dinner': ('classroom', 'funeral'), 'home': ('classroom', 'dinner')}


def takes(place, second, total, cd=17.0, rng=None):
    """A plotted trip in four takes (2026-12-21, after the spirit episodes' acts): the impossible thing is already happening on
    frame one; the person comes along to another place; the place is a dollhouse and somebody is looking in; and then it is
    quiet, the same room, nothing wrong, for the line that re-reads the first. -> [spec overrides], back to back, `total` long.
    Until now the first 3 s were a man standing in a room and 9 s in the middle were abstract shapes (62% skipped)."""
    r = rng or random.Random(1); f = lambda t: round(t * 30) / 30
    a, b, c, d = 0.0, f(6.2), f(10.9), f(cd - 0.1)
    look = r.choice(['low', 'wide']); side = r.choice(['dutch', 'face'])
    # (no 'pov' shot in the first take: from inside the face it came out as a brown blur)
    out = [dict(place=place, at=a, end=b, inner=4.3, on=.5, geo=.12, box=1, cuts=[[0, 'npc' if place != 'home' else 'low'], [1.5, look], [3.1, 'face'], [4.6, 'dutch']]),
           dict(place=second, at=b, end=c, inner=3.3, on=.75, geo=.35, guest=place, cuts=[[0, 'wide'], [1.4, 'guest'], [2.8, side], [3.8, 'npc']]),
           dict(place=place, at=c, end=d, inner=5.0, on=.6, geo=.2, giant=1, t3=5.0 + (d - c) - 1.5, cuts=[[0, 'giant'], [2.0, 'giantface'], [3.4, 'doll']]),
           dict(place=place, at=d, end=f(total), inner=1.0, on=0.0, geo=0.0, calm=1, cuts=[[0, 'wide'], [min(2.4, (total - d) / 2), 'face']])]
    return out


def dur(p): return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    mode = os.environ.get('CQ_MOMENT', 'trip'); rng = random.Random(seed * 13 + 5)
    sp = specs.spec('home' if mode == 'memory' else mode, seed, K.pick)
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0; t1 = float(w.split(',')[1]) if w else t0 + 13
    snap = sys.argv[sys.argv.index('--frames') + 1] if '--frames' in sys.argv else None       # stills (no voice needed): auto = the middle of every shot
    if mode == 'trip' and K.pick('acts', ['three', 'one', 'four'], random.Random(seed * 11 + 5), [1, 0, 0]) == 'three':      # 2026-12-28: three beats and a payoff on the drop (trip_acts.py); one and four are the older cuts, on request
        import trip_acts
        return trip_acts.make(song_dir, seed, out, sp, K, t0, t1, snap)
    talk = mode == 'trip' and K.pick('talk', ['on', 'on', 'on', 'off'], rng) == 'on'      # 2026-12-19: the place's people speak during the trip
    sp['dur'] = (22.5 if talk else round(max(11.0, min(15.0, t1 - t0)), 2)) if mode == 'trip' else round(max(9.0, min(12.0, t1 - t0)), 2)   # one scene is the whole video
    tmp = tempfile.mkdtemp(prefix='mo-'); intro = os.path.join(tmp, 'intro.mp4'); sp['out'] = intro
    plotted = None
    if talk and sp.get('plot') and K.pick('voice', ['on', 'off'], rng) == 'on' and not snap:
        # 2026-12-19 (Dylan: "more plot and different voices"; Muse's Story Formats doc): the 5-beat trip, voiced, captioned
        try:
            plotted = plot_voices(sp, tmp); sp['subs'] = plotted[1]; sp['comedown'] = 17.0
        except Exception as exc:
            print('moment: no plot voices (%s)' % exc, file=sys.stderr); K.CHOSEN['voice'] = 'off'; plotted = None
    if talk and not plotted: sp['dur'] = round(max(13.0, min(15.0, t1 - t0)), 2)
    if snap and talk and sp.get('plot') and not plotted:                                       # a trip's timing without a narrator: ~0.4 s a word
        placed, sp['dur'] = plan_plot([tuple(x) for x in sp['plot']], lambda k, v, at: .4 * len(sp['plot'][k][2].split()) + .2, 22.5)
        sp['subs'] = [dict(t0=round(at, 2), t1=round(at + max(1, n), 2), who=sp['plot'][k][1], text=sp['plot'][k][2]) for k, at, _v, n in placed]; sp['comedown'] = 17.0; plotted = ([], sp['subs'])
    acts = takes(sp['place'], K.pick('second', list(SECOND[sp['place']]), random.Random(seed * 7 + 3)), sp['dur'], rng=random.Random(seed)) if plotted and K.CHOSEN.get('acts') == 'four' else None
    sj = os.path.join(tmp, 'intro.json')
    with open(sj, 'w') as fh: json.dump(sp, fh, ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    build = os.path.join(HERE, 'animkit', 'skills', *(('sims', 'build_trip.py') if mode == 'trip' else ('ps2', 'build_home.py')))
    if acts:
        parts = []; snaps = os.path.join(tmp, 'all.snaps'); os.makedirs(snaps, exist_ok=True) if snap else None
        for i, tk in enumerate(acts):
            aj, ao = os.path.join(tmp, 'take%d.json' % i), os.path.join(tmp, 'take%d.mp4' % i); n = tk['end'] - tk['at']
            with open(aj, 'w') as fh: json.dump(dict(sp, take=tk, place=tk['place'], dur=round(n, 4), out=ao, hue0=round(.12 * (i % 3), 2), people='place' if tk['place'] != 'home' else 'jesters', words=[]), fh, ensure_ascii=False)
            cmd = [sys.executable, build, aj]
            if snap:
                ed = [c[0] for c in tk['cuts']] + [n]
                cmd += ['--snap', ','.join('%.2f' % x for x in ([.05] if i == 0 else []) + [(p + q) / 2 for p, q in zip(ed, ed[1:])] + ([n - .4] if tk.get('t3') else []))]
            r = subprocess.run(cmd, env=env, capture_output=True, text=True)
            if snap:
                sd = aj[:-5] + '.snaps'
                for fn in sorted(os.listdir(sd)) if os.path.isdir(sd) else []: shutil.copy(os.path.join(sd, fn), os.path.join(snaps, 't%d-%s' % (i, fn)))
                if not os.path.isdir(sd): print(r.stdout[-800:], r.stderr[-800:])
            elif not os.path.exists(ao): sys.exit('trip take %d (%s) failed:\n' % (i, tk['place']) + r.stdout[-2000:] + r.stderr[-2000:])
            parts.append(ao)
        if snap: print('snaps in', snaps); return
        with open(os.path.join(tmp, 'parts.txt'), 'w') as fh: fh.write(''.join("file '%s'\n" % p for p in parts))
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'parts.txt'), '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', intro], capture_output=True, text=True)
    elif snap:                                                       # one take: until 2026-12-23 --frames was ignored here and the whole video was rendered
        ts = ','.join('%.2f' % x for x in ([.05, 1.5, 3.0] + [q['t0'] + .5 for q in (sp.get('subs') or [])[1:]])) if snap == 'auto' else snap
        r = subprocess.run([sys.executable, build, sj, '--snap', ts], env=env, capture_output=True, text=True); print('snaps in', sj[:-5] + '.snaps' if os.path.isdir(sj[:-5] + '.snaps') else r.stdout[-800:] + r.stderr[-800:]); return
    else: r = subprocess.run([sys.executable, build, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(intro): sys.exit('moment scene failed:\n' + r.stdout[-2000:] + r.stderr[-2000:])
    if True:
        # one scene. trip: the song muffled (through a wall) until the hit lands at 1.75 s, then in full. memory: the song throughout
        cd = sp.get('comedown') or 17.0
        if acts: af = "lowpass=f=900:enable='gte(t,%.2f)',volume=0.6:enable='gte(t,%.2f)',afade=t=in:d=0.05,afade=t=out:st=%.2f:d=0.6" % (cd - .1, cd - .1, dur(intro) - 0.6)      # the comedown: the song goes back behind the wall
        else: af = ("lowpass=f=420:enable='lt(t,{0})',volume=0.45:enable='lt(t,{0})',".format(.45 if plotted else 1.75) if mode == 'trip' else "") + "afade=t=in:d=0.3,afade=t=out:st=%.2f:d=0.6" % (dur(intro) - 0.6)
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
        if mode == 'trip':                                              # -19 LUFS voiced, -10 unvoiced until 2026-12-21: one loudness now, peaks held
            import sfx
            audio = sfx.master(audio, os.path.join(tmp, 'master.m4a'))
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', intro, '-i', audio, '-map', '0:v', '-map', '1:a',
                            '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
        if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
        rec = K.record(); rec['spec'] = {k: v for k, v in sp.items() if k not in ('out',)}
        if acts: rec['spec']['takes'] = [x['place'] for x in acts]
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
