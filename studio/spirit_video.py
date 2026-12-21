#!/usr/bin/env python3
"""Style `spirit` (@psychedelic.station, 2026-12-20): the duo, Red in the Santa hat and Blue in the elf hat, at night,
talking with a spirit that has come to them during the trip: what it is (a fur face, a mushroom, an old tree, the moon, a
cactus, a jellyfish, a frog) and where they sit (their living room, a forest clearing, the desert at dusk, a city rooftop,
a lake dock, a crystal cave, a beach) are knobs, so consecutive posts look different. A quiet, funny, kind two-way
conversation: the being has big eyes that blink and look at whoever is talking, brows that move with the mood, a mouth
that moves on the voice's word timings, and its own idle motion; hard cuts close-up to close-up on who speaks (a wide to
open, a big close-up on the turn), italic subtitles low on screen one phrase at a time, an end card with the episode's
title and the song (OWN_CREDIT).
After a reference reel Dylan sent ("Chris and Cal"): the idea only; our scripts, characters, room and creature.

Every line is voiced by Kokoro (studio/voice.py), one voice per character; the song is ducked 15 dB under the speech and
its singer muted under the words (voice.mix with the stems). No voice (Kokoro missing in a cloud session, the model not
reachable) = no video (exit 3): the conversation is the format. Snapshots (--snap) time the lines from their length.

Scripts: studio/spirit/scripts.py. Page: studio/animkit/skills/sims/spirit.html on the shared sims kit (build_spirit.py).
Knobs: script (SUBJECT; drawn deep 4 : light 1 by the script's `depth`, scripts.DEPTH_WEIGHT); being (what the spirit is: face, mushroom, tree, moon, cactus, jelly, frog; Dylan 2026-12-21 "the
spirit should be different, sometimes a mushroom in the woods"); place (where: room, forest, desert, rooftop, lake, cave,
beach; drawn with PAIRS so fitting pairs come up more but any pair can); spirit (the being's light colour: its own menu per
being, HUES); spiritvoice (a Kokoro voice from the being's own short list, BEING_VOICES); paper (the wallpaper, room only);
voice (always on: the AI-voice label in src/cli.py follows knobs.voice). The scripts' {me} {seat} {in_place} ... words are
filled for the being and place (scripts.fill).

    python studio/spirit_video.py SONG_DIR SEED OUT.mp4 [--snap 1.5,8,20]    (CQ_WINDOW="t0,t1": t0 is where the song starts)
"""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import knobs as K
from spirit import scripts as S

VOICES = {'RED': 'am_puck', 'BLUE': 'am_fenrir'}             # the duo; the spirit's is the `spiritvoice` knob
SPIRIT_VOICES = {'fable': ('bm_fable', 0.9), 'emma': ('bf_emma', 0.92), 'george': ('bm_george', 0.9), 'isabella': ('bf_isabella', 0.92),
                 'lewis': ('bm_lewis', 0.86), 'nicole': ('af_nicole', 0.95), 'onyx': ('am_onyx', 0.9), 'michael': ('am_michael', 0.92),
                 'sky': ('af_sky', 0.92), 'aoede': ('af_aoede', 0.92), 'daniel': ('bm_daniel', 0.92), 'echo': ('am_echo', 0.94)}
BEINGS = ('face', 'mushroom', 'tree', 'moon', 'cactus', 'jelly', 'frog')
PLACES = ('room', 'forest', 'desert', 'rooftop', 'lake', 'cave', 'beach')
BEING_VOICES = {'face': ('fable', 'emma'), 'mushroom': ('george', 'isabella'), 'tree': ('lewis', 'fable'), 'moon': ('nicole', 'emma'),
                'cactus': ('onyx', 'michael'), 'jelly': ('sky', 'aoede'), 'frog': ('daniel', 'echo')}
HUES = {'face': ('jade', 'jade', 'teal', 'violet'), 'mushroom': ('amber', 'violet', 'teal'), 'tree': ('moss', 'amber'), 'moon': ('silver', 'silver', 'gold'),
        'cactus': ('rose', 'gold'), 'jelly': ('cyan', 'violet', 'rose'), 'frog': ('lime', 'teal')}
# the odds of each place for each being (in PLACES order): fitting pairs likely (mushroom in the forest or a cave, the moon
# over a rooftop, a beach or the desert, the frog on the lake), every pair possible
PAIRS = {'face':     (4, 2, 1, 2, 1, 2, 1),
         'mushroom': (1, 6, 0.5, 1, 1, 4, 0.5),
         'tree':     (1, 5, 1, 1, 3, 0.5, 1),
         'moon':     (1, 1, 3, 5, 3, 0.3, 4),
         'cactus':   (1, 0.5, 7, 2, 0.5, 0.5, 1),
         'jelly':    (1, 1, 0.5, 1, 3, 3, 4),
         'frog':     (1, 2, 0.3, 0.7, 7, 1, 1)}
SPEEDS = (1.0, 1.08, 1.16)                                    # the whole script read faster when it would pass MAX_DUR
LEAD, GAP, BEAT, HOLD, ENDCARD = 0.5, 0.32, 0.85, 1.4, 2.7    # first line, between lines, the '...' beat, after the last line, the end card
MIN_DUR, MAX_DUR = 45.0, 89.0
DUCK_DB, VOICE_LUFS = -15.0, -14.0
SPIRIT_FX = {'face': 'aecho=0.8:0.5:55|110:0.22|0.12,lowshelf=g=2:f=180',     # a little room round the spirit, a little weight
             'mushroom': 'aecho=0.8:0.5:45|90:0.2|0.1,lowshelf=g=2:f=200',
             'tree': 'aecho=0.8:0.55:70|140:0.25|0.15,lowshelf=g=4:f=160',     # an old, woody voice
             'moon': 'aecho=0.8:0.6:90|180:0.28|0.18,lowshelf=g=1:f=180',      # far away and big
             'cactus': 'aecho=0.8:0.4:35:0.15,lowshelf=g=1:f=200',             # dry desert air
             'jelly': 'chorus=0.6:0.9:50|60:0.4|0.32:0.25|0.4:2|1.3,aecho=0.8:0.5:60:0.2',
             'frog': 'aecho=0.8:0.45:40:0.18,lowshelf=g=3:f=150'}


def estimate(text, speed=1.0):
    """Seconds of speech when there is no voice (snapshots): ~2.7 words a second."""
    n = len(text.split())
    return round(0.35 + n / (2.7 * speed), 3)


def align(text, words, dur):
    """The written words of a line with their times: Kokoro's own word timings when they line up one to one with the
    text's words, else the text's words spread over the spoken span by their length (punctuation kept for subtitles)."""
    tw = text.split()
    if not tw: return []
    if words and len(words) == len(tw): return [(w, round(s, 3), round(e, 3)) for w, (_x, s, e) in zip(tw, words)]
    a = words[0][1] if words else 0.05
    b = words[-1][2] if words else max(a + 0.2, dur - 0.1)
    total = sum(len(w) + 1 for w in tw); out, at = [], a
    for w in tw:
        d = (b - a) * (len(w) + 1) / total; out.append((w, round(at, 3), round(at + d * 0.92, 3))); at += d
    return out


def plan(script, said, speed_of=None):
    """Where every line goes. said(k) -> (seconds, [(word, start, end)]) for line k. -> (lines, dur): each line with its
    start/end in video seconds, absolute word times and subtitle phrases; the end card after the last line's hold."""
    lines, t = [], LEAD
    for k, (who, text, mood) in enumerate(script['lines']):
        if k: t += BEAT if text.startswith('...') else GAP
        n, words = said(k)
        ws = [(w, round(t + s, 3), round(t + e, 3)) for w, s, e in align(S.spoken(text), words, n)]
        if text.startswith('...') and ws: ws[0] = ('...' + ws[0][0], ws[0][1], ws[0][2])
        subs = [dict(t0=round(a, 3), t1=round(b + 0.18, 3), text=c) for c, a, b in S.chunks(ws)]
        for i in range(len(subs) - 1): subs[i]['t1'] = min(subs[i]['t1'], subs[i + 1]['t0'])
        if subs: subs[-1]['t1'] = round(max(subs[-1]['t1'], t + n), 3)
        lines.append(dict(k=k, who=who, text=text, mood=mood, t0=round(t, 3), t1=round(t + n, 3), words=[list(w) for w in ws], subs=subs))
        t += n
    end = round(t + HOLD, 3)
    return lines, end, round(end + ENDCARD, 2)


def shots(lines, turn, end):
    """The cut list: a wide to open; then the speaker's close-up on every line (the spirit alternating straight on / from
    the duo's side, with a wide or a side view every so often and the big close-up on the turn); a long line cuts to the
    listener at 60%; the duo's reaction after the last line; the end card over the spirit's mane."""
    out, sp = [], 0
    for i, l in enumerate(lines):
        at = max(0.0, l['t0'] - 0.12) if i else 0.0
        if i == 0: name = 'wide'
        elif l['who'] == 'SPIRIT':
            sp += 1
            name = 'spiritx' if l['k'] == turn else ('wide' if sp % 5 == 0 else 'side' if sp % 7 == 3 else 'spirit2' if sp % 2 == 0 else 'spirit')
        else: name = l['who']
        if out and out[-1]['name'] == name and name in ('RED', 'BLUE') and i > 0 and lines[i - 1]['who'] == l['who']: pass
        else: out.append(dict(t0=round(at, 3), name=name, push=0.1 if name == 'spiritx' else 0.06))
        if l['t1'] - l['t0'] > 4.6 and i:
            other = 'duo' if l['who'] == 'SPIRIT' else 'spirit'
            out.append(dict(t0=round(l['t0'] + 0.6 * (l['t1'] - l['t0']), 3), name=other, push=0.04))
    last = lines[-1]
    out.append(dict(t0=round(last['t1'] + 0.25, 3), name='duo' if last['who'] == 'SPIRIT' else 'spirit', push=0.05))
    out.append(dict(t0=round(end, 3), name='end', push=0.12))
    return out


def song_len(song_dir):
    try:
        return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(song_dir, 'master.ogg')],
                                    capture_output=True, text=True).stdout)
    except ValueError: return 0.0


def main():
    a = sys.argv[1:]
    snap = None
    if '--snap' in a:
        i = a.index('--snap'); snap = a[i + 1]; a = a[:i] + a[i + 2:]
    song_dir, seed, out = a[0], int(a[1]), os.path.abspath(a[2])
    rng = random.Random(seed * 7919 + 61)
    key = K.pick('script', sorted(S.SCRIPTS), rng, weights=S.weights())        # deep 4 : light 1 (S.DEPTH_WEIGHT)
    being = K.pick('being', list(BEINGS), rng)
    place = K.pick('place', list(PLACES), rng, weights=list(PAIRS.get(being, PAIRS['face'])))
    hue = K.pick('spirit', list(HUES.get(being, HUES['face'])), rng)
    sv = K.pick('spiritvoice', list(BEING_VOICES.get(being, BEING_VOICES['face'])), rng)
    paper = K.pick('paper', ['teal', 'mustard', 'rose', 'sky'], rng)
    if place != 'room': K.drop('paper')                           # only the living room has wallpaper
    K.pick('voice', ['on'], rng)                                   # every line is voiced: the AI-voice label goes on the post
    script = S.fill(S.SCRIPTS[key], being, place)
    try: song = json.load(open(os.path.join(song_dir, 'song.json')))
    except (OSError, ValueError): song = {}
    credit = '%s · %s' % (song.get('title') or os.path.basename(song_dir.rstrip('/')).replace('-', ' ').title(), song.get('artist') or 'Close Quarters')
    tmp = tempfile.mkdtemp(prefix='spirit-')
    voiced = {}
    if snap:
        said = lambda k: (estimate(S.spoken(script['lines'][k][1])), [])
        lines, end, dur = plan(script, said)
    else:
        try:
            import voice
            for speed in SPEEDS:
                def said(k, speed=speed):
                    who, text, _m = script['lines'][k]
                    v, base = SPIRIT_VOICES[sv] if who == 'SPIRIT' else (VOICES[who], 1.0)
                    if (k, speed) not in voiced:
                        wav, n, words = voice.speak(S.spoken(text), voice=v, speed=base * speed, out_wav=os.path.join(tmp, 'l%02d_%s.wav' % (k, speed)))
                        if who == 'SPIRIT':
                            fx = os.path.join(tmp, 'l%02d_%s_fx.wav' % (k, speed))
                            if subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', SPIRIT_FX.get(being, SPIRIT_FX['face']), fx], capture_output=True).returncode == 0: wav = fx
                        voiced[(k, speed)] = (wav, n, words)
                    return voiced[(k, speed)][1], voiced[(k, speed)][2]
                lines, end, dur = plan(script, said)
                used = speed
                if dur <= MAX_DUR: break
        except Exception as exc:                                    # voice.VoiceUnavailable and friends: no conversation, no video
            print('spirit: no voice (%s): nothing made' % str(exc)[:300], file=sys.stderr); shutil.rmtree(tmp, ignore_errors=True); sys.exit(3)
    if dur < MIN_DUR:                                               # a short read: breathe a little more between lines
        extra = (MIN_DUR - dur) / max(1, len(lines))
        for i, l in enumerate(lines):
            sh = extra * (i + 0.5)
            l['t0'] = round(l['t0'] + sh, 3); l['t1'] = round(l['t1'] + sh, 3); l['words'] = [[w, round(s + sh, 3), round(e + sh, 3)] for w, s, e in l['words']]
            for s in l['subs']: s['t0'] = round(s['t0'] + sh, 3); s['t1'] = round(s['t1'] + sh, 3)
        end = round(lines[-1]['t1'] + HOLD, 3); dur = round(end + ENDCARD, 2)
    n = song_len(song_dir)
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 20.0
    grid = song.get('beat_times') or []
    if n and t0 + dur > n - 0.5:                                    # the song ends first: start earlier, on a beat
        t0 = max(0.0, n - 0.5 - dur)
        if grid: t0 = max([g for g in grid if g <= t0] or [0.0])
    sp = dict(dur=dur, end=end, lines=lines, shots=shots(lines, script['turn'], end), title=script['title'], credit=credit, hue=hue, paper=paper, seed=seed, being=being, place=place)
    sj = os.path.join(tmp, 'spirit.json'); sp['out'] = os.path.join(tmp, 'spirit.mp4')
    json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    build = os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_spirit.py')
    if snap:
        if snap == 'auto': snap = ','.join('%.2f' % (s['t0'] + 0.5) for s in sp['shots'])
        r = subprocess.run([sys.executable, build, sj, '--snap', snap], env=env, capture_output=True, text=True)
        os.makedirs(out, exist_ok=True); sd = os.path.join(tmp, 'spirit.snaps')
        for f in sorted(os.listdir(sd)) if os.path.isdir(sd) else []: shutil.copy(os.path.join(sd, f), os.path.join(out, f))
        print(r.stdout[-1500:], r.stderr[-1500:]); print('script', key, being, place, hue, sv, 'dur', dur, 'shots', [(s['t0'], s['name']) for s in sp['shots']])
        if not os.environ.get('CQ_KEEP'): shutil.rmtree(tmp, ignore_errors=True)
        else: print('kept', tmp)
        return
    r = subprocess.run([sys.executable, build, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(sp['out']): sys.exit('spirit scene failed:\n' + r.stdout[-2500:] + r.stderr[-2500:])
    song_wav = os.path.join(tmp, 'song.wav')
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % t0, '-t', '%.3f' % dur, '-i', os.path.join(song_dir, 'master.ogg'),
                        '-af', 'afade=t=in:d=0.6,afade=t=out:st=%.2f:d=1.5' % max(0.0, dur - 1.5), song_wav], capture_output=True, text=True)
    if r.returncode: sys.exit('song clip failed: ' + r.stderr[-800:])
    import voice
    clips = [(voiced[(l['k'], used)][0], l['t0']) for l in lines]
    try:
        audio = voice.mix(song_wav, clips, os.path.join(tmp, 'mix.m4a'), duck_db=DUCK_DB, stems=voice.stems_of(song_dir), t0=t0 - float(song.get('stems_start_sec') or 0.0), lufs=VOICE_LUFS)
        lifted = os.path.join(tmp, 'mix_up.m4a')                 # the whole mix up near the page's other posts (as mind)
        if subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', audio, '-af', 'loudnorm=I=-11:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', lifted], capture_output=True).returncode == 0: audio = lifted
    except Exception as exc:
        print('spirit: voice mix failed (%s): nothing made' % str(exc)[:300], file=sys.stderr); shutil.rmtree(tmp, ignore_errors=True); sys.exit(3)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sp['out'], '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264',
                        '-crf', os.environ.get('CQ_CRF', '20'), '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record()
    rec['spec'] = dict(script=key, being=being, place=place, title=script['title'], dur=dur, speed=used, lines=len(lines), shots=len(sp['shots']))
    json.dump(dict(rec, plan=dict(t0=round(t0, 3), t1=round(t0 + dur, 3), script=key)), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
    print('done', out, rec['knobs'], '%.1f s' % dur)


if __name__ == '__main__':
    main()
