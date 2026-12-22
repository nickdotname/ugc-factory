#!/usr/bin/env python3
"""Style `spirit` (@psychedelic.station, 2026-12-20): the duo, Red in the Santa hat and Blue in the elf hat, at night,
talking with a spirit that has come to them during the trip.
2026-12-21 (Dylan: "vary the spirit conversations even more so something crazy happens at first", rabbit hole, Gulliver): every
episode is filmed in acts (S.stage): an impossible thing is already happening on frame one, the place under the talk changes
three to five times, the camera never holds long, a glowing line drawing acts out the hardest line, and every frame is repainted
with brush strokes (studio/paint: brush.c, inserts.py, film.py). The being: what it is (a fur face, a mushroom, an old tree, the moon, a
cactus, a jellyfish, a frog, a black hole, a stone head, a television) and where they sit (their living room, a forest clearing, the desert at dusk, a city rooftop,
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
BEINGS = ('face', 'mushroom', 'tree', 'moon', 'cactus', 'jelly', 'frog', 'blackhole', 'stone', 'tv')      # the last three 2026-12-21
PLACES = ('room', 'forest', 'desert', 'rooftop', 'lake', 'cave', 'beach')      # where it starts and ends; between, the acts go anywhere (S.stage: also space, doors)
BEING_VOICES = {'face': ('fable', 'emma'), 'mushroom': ('george', 'isabella'), 'tree': ('lewis', 'fable'), 'moon': ('nicole', 'emma'),
                'cactus': ('onyx', 'michael'), 'jelly': ('sky', 'aoede'), 'frog': ('daniel', 'echo'),
                'blackhole': ('onyx', 'lewis'), 'stone': ('lewis', 'george'), 'tv': ('echo', 'nicole')}
HUES = {'face': ('jade', 'jade', 'teal', 'violet'), 'mushroom': ('amber', 'violet', 'teal'), 'tree': ('moss', 'amber'), 'moon': ('silver', 'silver', 'gold'),
        'cactus': ('rose', 'gold'), 'jelly': ('cyan', 'violet', 'rose'), 'frog': ('lime', 'teal'),
        'blackhole': ('amber', 'violet', 'cyan'), 'stone': ('amber', 'silver', 'teal'), 'tv': ('cyan', 'rose', 'violet')}
# the odds of each place for each being (in PLACES order): fitting pairs likely (mushroom in the forest or a cave, the moon
# over a rooftop, a beach or the desert, the frog on the lake), every pair possible
PAIRS = {'face':     (4, 2, 1, 2, 1, 2, 1),
         'mushroom': (1, 6, 0.5, 1, 1, 4, 0.5),
         'tree':     (1, 5, 1, 1, 3, 0.5, 1),
         'moon':     (1, 1, 3, 5, 3, 0.3, 4),
         'cactus':   (1, 0.5, 7, 2, 0.5, 0.5, 1),
         'jelly':    (1, 1, 0.5, 1, 3, 3, 4),
         'frog':     (1, 2, 0.3, 0.7, 7, 1, 1),
         'blackhole': (1, 1, 6, 4, 3, 0.5, 4),
         'stone':    (0.5, 3, 5, 0.5, 1, 2, 6),
         'tv':       (1, 6, 4, 2, 1, 2, 3)}
# 2026-12-22: the storytellers (studio/narrator.py) read the bank's scripts; the Kokoro voices above are the fallback for a whole episode.
# A script keeps ONE spirit reading (cast_of), and the being it comes out of changes that reading: BEING_PITCH and SPIRIT_FX.
CAST = {'RED': 'narrator', 'BLUE': 'blue'}
BEING_PITCH = {'mushroom': .7, 'tree': -1.6, 'cactus': -.6, 'jelly': 1.8, 'frog': -1.0, 'blackhole': -3.0, 'stone': -2.2, 'tv': .5, 'moon': .4}      # semitones, tape-style: bigger thing, bigger throat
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
             'frog': 'aecho=0.8:0.45:40:0.18,lowshelf=g=3:f=150',
             'blackhole': 'aecho=0.8:0.65:120|260:0.32|0.22,lowshelf=g=6:f=140',
             'stone': 'aecho=0.8:0.6:70|150:0.3|0.2,lowshelf=g=5:f=150',
             'tv': 'highpass=f=260,lowpass=f=3600,aecho=0.8:0.35:22:0.15'}


def cast_of(key):
    """The spirit's reader for a script: its own `voice`, else one of the four by the script's name, so each is read once."""
    import narrator as N
    return S.SCRIPTS[key].get('voice') or N.SPIRITS[sum(map(ord, key)) % len(N.SPIRITS)]


def lines_of(key): return [(CAST.get(w) or cast_of(key), S.spoken(t)) for w, t, _m in S.SCRIPTS[key]['lines']]


def being_fx(being, wav, dur, out, told=False):
    """The spirit's treatment on a clip -> (path, seconds, stretch): its pitch (tape-style, so a big thing is also slower), its room."""
    r = 2 ** (BEING_PITCH.get(being, 0) / 12) if told else 1.0; keep = 1 / (1 + (1 / r - 1) * .35)      # a third of the slow-down stays: it is part of the size
    af = ('asetrate=%d,aresample=24000,atempo=%.4f,' % (24000 * r, keep / r) if told and r != 1 else '') + SPIRIT_FX.get(being, SPIRIT_FX['face'])
    ok = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', af, out], capture_output=True).returncode == 0
    return (out, dur / keep, 1 / keep) if ok else (wav, dur, 1.0)


def told(key, being, tmp):
    """The episode from the storytellers' bank: {line: (wav, seconds, [(word, start, end)])}, every line its own clip."""
    import voice, soundfile as sf
    out = {}
    for i, take in enumerate(voice.perform('spirit-' + key, lines_of(key), tmp)):
        y, sr = sf.read(take['wav'], dtype='float32')
        for n, (k, a, b, ws) in enumerate(take['lines']):
            z = take['lines'][n + 1][1] - .03 if n + 1 < len(take['lines']) else take['dur']; w = os.path.join(tmp, 't%02d.wav' % k)
            sf.write(w, y[int(max(0, a - .03) * sr):int(z * sr)], sr); d, off = z - max(0, a - .03), max(0, a - .03); ws = [(x, s - off, e - off) for x, s, e in ws]; q = 1.0
            if S.SCRIPTS[key]['lines'][k][0] == 'SPIRIT': w, d, q = being_fx(being, w, d, os.path.join(tmp, 't%02d_fx.wav' % k), told=True)
            out[k] = (w, d, [(x, s * q, e * q) for x, s, e in ws])
    return out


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


EST = ('far', 'orbit', 'top', 'wide')                            # how an act opens: where are we now
EST_AT = {'lilliput': ('far', 'feet'), 'hole': ('top', 'far', 'wide'), 'table': ('far', 'orbit', 'wide'), 'space': ('far', 'orbit', 'wide')}      # places with a view of their own
POOL = {'SPIRIT': ('spirit', 'spirit2', 'eyes', 'low', 'side'), 'RED': ('RED', 'REDside', 'REDx'), 'BLUE': ('BLUE', 'BLUEside', 'BLUEx')}
REACT = {'SPIRIT': ('duolow', 'duo', 'far'), 'RED': ('eyes', 'BLUEside', 'far'), 'BLUE': ('spirit2', 'REDside', 'far')}
EVENT_SHOT = {'heads': 'duo', 'wire': 'orbit', 'frozen': 'orbit', 'hue': 'duo'}      # the others open on their own camera, `ev` (spirit.html setCam), `ev2` its other side


def shots(lines, turn, end, acts=((0, 'room', 'sit'),), events=(), rng=None):
    """The cut list. Every act opens on a view of the place it has jumped to; then whoever talks, from an angle not used just
    before; nothing is held past ~3.4 s (a long line cuts at a phrase to the listener and back); the big close-up on the turn."""
    rng = rng or random.Random(1); out = []; starts = {k for k, _p, _q in acts}; est = list(EST); rng.shuffle(est); ne = 0
    in_ev = {k: kind for a, b, kind in events for k in range(a, b + 1)}

    def pick(pool):
        prev = [o['name'] for o in out[-3:]]; c = [n for n in pool if n not in prev] or [n for n in pool if not prev or n != prev[-1]] or list(pool); return rng.choice(c)

    def cut(at, name, push=.06):
        if out and at - out[-1]['t0'] < .55: return
        out.append(dict(t0=round(max(0.0, at), 3), name=name, push=push))
    for i, l in enumerate(lines):
        at = max(0.0, l['t0'] - .12) if i else 0.0; k = l['k']
        if k in in_ev:
            wide = EVENT_SHOT.get(in_ev[k], 'ev')
            if k - 1 not in in_ev or k in starts: cut(at, wide)
            elif in_ev[k] in ('copies', 'eye'): cut(at, 'ev' if wide == 'ev' and out[-1]['name'] != 'ev' else 'ev2')
            else: cut(at, ('spirit2' if in_ev[k] == 'flip' else 'ev2' if wide == 'ev' else 'duolow') if l['who'] == 'SPIRIT' else pick((l['who'], l['who'] + 'x')))
            if l['t1'] - l['t0'] > 3.6 and l['subs'][1:]: cut(l['subs'][len(l['subs']) // 2]['t0'] - .06, 'ev2' if wide == 'ev' else 'duo')
            continue
        if k == turn and l['who'] == 'SPIRIT': cut(at, 'spiritx', .12); first = False
        elif k in starts:
            pl = dict((a, p) for a, p, _q in acts)[k]; own = EST_AT.get(pl); cut(at, own[sum(o['name'] in own for o in out) % 2] if own else est[ne % len(est)], .05); ne += 1; first = True
        else: cut(at, pick(POOL[l['who']])); first = False
        last, n = at, 0
        for s in l['subs'][1:]:
            hold = 1.9 if first and not n else 2.9
            if s['t0'] - last > hold and l['t1'] - s['t0'] > .8:
                cut(s['t0'] - .06, pick(POOL[l['who']] if n % 2 == 0 and first or n % 2 == 1 else REACT[l['who']])); last = s['t0']; n += 1
    lt = lines[-1]
    if 'foot' in lt['text'] and acts[-1][1] == 'lilliput': cut(lt['t0'] + .9, 'shoe', .1)
    elif lt['k'] not in in_ev: cut(lt['t1'] + .2, 'duolow' if lt['who'] == 'SPIRIT' else 'eyes', .05)
    out.append(dict(t0=round(end, 3), name='end', push=.12))
    return out


TINT = {'jade': (190, 255, 226), 'teal': (176, 244, 255), 'violet': (228, 204, 255), 'amber': (255, 226, 168), 'moss': (222, 248, 176), 'silver': (226, 234, 255), 'gold': (255, 230, 170),
        'rose': (255, 206, 224), 'cyan': (184, 244, 255), 'lime': (222, 255, 176)}      # the spirit's words, in its own light


def np_frame(b, F):
    import numpy as np
    return np.frombuffer(b, np.uint8).reshape(F.H, F.W, 3).copy()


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
    acts, events, inserts = S.stage(key, place, random.Random(seed * 31 + 5))
    script = S.fill_acts(S.SCRIPTS[key], being, acts)
    try: song = json.load(open(os.path.join(song_dir, 'song.json')))
    except (OSError, ValueError): song = {}
    credit = '%s · %s' % (song.get('title') or os.path.basename(song_dir.rstrip('/')).replace('-', ' ').title(), song.get('artist') or 'Close Quarters')
    tmp = tempfile.mkdtemp(prefix='spirit-')
    voiced = {}
    if snap:
        said = lambda k: (estimate(S.spoken(script['lines'][k][1])), [])
        lines, end, dur = plan(script, said)
    else:
        bank = {}
        try:
            import voice
            try:
                if os.environ.get('CQ_NARRATOR_OFF'): raise voice.VoiceUnavailable('off')
                bank = told(key, being, tmp)
            except voice.VoiceUnavailable as exc: print('spirit: the storytellers are not here (%s): Kokoro reads it' % exc, file=sys.stderr)
            for speed in SPEEDS:
                def said(k, speed=speed):
                    who, text, _m = script['lines'][k]
                    if bank and (k, speed) not in voiced:
                        wav, n, words = bank[k]
                        if speed != 1:
                            w2 = os.path.join(tmp, 'b%02d_%s.wav' % (k, speed)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', 'atempo=%s' % speed, w2], check=True)
                            wav, n, words = w2, n / speed, [(w, s / speed, e / speed) for w, s, e in words]
                        voiced[(k, speed)] = (wav, n, words)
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
    cl = shots(lines, script['turn'], end, acts, events, random.Random(seed * 17 + 3))
    f = lambda t: round(t * 30) / 30                                # acts are cut on whole frames
    ev = [dict(k=kind, t0=0.0 if a == 0 else round(lines[a]['t0'] - .1, 3), t1=round(max(lines[b]['t1'] + (.25 if b < len(lines) - 1 else 99), 2.6 if a == 0 else 0), 3)) for a, b, kind in events]
    for e in ev: e['t1'] = min(e['t1'], round(end + (.5 if e['k'] in ('flop', 'heads', 'behind') else 0), 3)) if e['t1'] > end else e['t1']
    edge = [0.0] + [f(lines[k]['t0'] - .12) for k, _p, _q in acts[1:]] + [f(dur)]
    base = dict(total=f(dur), end=end, lines=lines, shots=cl, title=script['title'], credit=credit, hue=hue, paper=paper, seed=seed, being=being, events=ev, painted=True)
    takes = []
    for i, (_k, pl, pose) in enumerate(acts):
        sj = os.path.join(tmp, 'act%d.json' % i); o = os.path.join(tmp, 'act%d.mp4' % i)
        with open(sj, 'w', encoding='utf-8') as fh: json.dump(dict(base, off=edge[i], dur=round(edge[i + 1] - edge[i], 4), place=pl, pose=pose, out=o), fh, ensure_ascii=False)
        takes.append((sj, o, pl))
    ins = []
    for k, name in inserts:                                         # the drawing: from the line's first second to its end, 3-6 s
        l = lines[k]; a = l['t0'] + min(.9, .2 * (l['t1'] - l['t0'])); z = min(l['t1'] + .15, a + 6.2)
        if z - a > 2.2: ins.append((round(a, 3), round(z, 3), name))
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    build = os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_spirit.py')
    if snap:                                                        # stills: auto = the middle of every shot, painted like the film
        from paint import film as F, inserts as I
        import cv2
        ts = [min(c['t0'] + .5, (cl[n + 1]['t0'] if n + 1 < len(cl) else dur) - .05) for n, c in enumerate(cl)] + [.2] + [a + (z - a) * .7 for a, z, _n in ins] if snap == 'auto' else [float(x) for x in snap.split(',')]
        os.makedirs(out, exist_ok=True); brush = F.brush_bin(); words = F.Words(TINT.get(hue, (200, 240, 230)))
        for i, (sj, o, pl) in enumerate(takes):
            mine = sorted({round(t, 2) for t in ts if edge[i] <= t < edge[i + 1]})
            if not mine: continue
            r = subprocess.run([sys.executable, build, sj, '--snap', ','.join('%.2f' % (t - edge[i]) for t in mine)], env=env, capture_output=True, text=True); sd = o[:-4] + '.snaps'
            if not os.path.isdir(sd): print(r.stdout[-1200:], r.stderr[-1200:]); continue
            for t, fn in zip(mine, sorted(os.listdir(sd))):
                im = cv2.cvtColor(cv2.resize(cv2.imread(os.path.join(sd, fn)), (F.W, F.H)), cv2.COLOR_BGR2RGB)
                if brush: im = np_frame(subprocess.run([brush] + F.brush_args(pl, seed + i), input=im.tobytes(), capture_output=True).stdout, F)
                for a, z, name in ins:
                    if a <= t < z: im = I.over(im, name, (t - a) / (z - a), t - a, 1.0)
                q = F.sub_at(lines, t)
                if q and t < end: words.put(im, *q)
                if t >= end: words.end(im, script['title'], credit, 1.0)
                cv2.imwrite(os.path.join(out, '%06.2f.jpg' % t), cv2.cvtColor(im, cv2.COLOR_RGB2BGR))
        print('script', key, being, place, hue, sv, 'dur', dur, 'acts', [(edge[i], a[1], a[2]) for i, a in enumerate(acts)], 'events', ev, 'inserts', ins, 'shots', len(cl), [(c['t0'], c['name']) for c in cl])
        shutil.rmtree(tmp, ignore_errors=True); return
    for sj, o, pl in takes:
        r = subprocess.run([sys.executable, build, sj], env=env, capture_output=True, text=True)
        if not os.path.exists(o): sys.exit('spirit act in %s failed:\n' % pl + r.stdout[-2500:] + r.stderr[-2500:])
    from paint import film as F
    silent = os.path.join(tmp, 'spirit.mp4')
    F.film([(o, pl) for _s, o, pl in takes], silent, lines, ins, end, f(dur), script['title'], credit, TINT.get(hue, (200, 240, 230)), seed=seed)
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
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264',
                        '-crf', os.environ.get('CQ_CRF', '20'), '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record()
    rec['spec'] = dict(script=key, being=being, place=place, title=script['title'], dur=dur, speed=used, narrator='chatterbox' if bank else 'kokoro', lines=len(lines), shots=len(cl), acts=[p for _k, p, _q in acts], events=[e['k'] for e in ev], inserts=[n_ for _a, _z, n_ in ins])
    json.dump(dict(rec, plan=dict(t0=round(t0, 3), t1=round(t0 + dur, 3), script=key)), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
    print('done', out, rec['knobs'], '%.1f s' % dur)


if __name__ == '__main__':
    main()
