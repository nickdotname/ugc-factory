"""studio/songcard.py: the small card over the last seconds. Pure parts, and one short burn over a drawn clip."""
import json, os, re, subprocess, sys
import pytest, yaml

np = pytest.importorskip('numpy'); pytest.importorskip('PIL')      # the studio's packages; the "studio tests" job has them

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio'))
import credit, songcard as S

CFG = yaml.safe_load(open(os.path.join(REPO, 'studio', 'nightly.yaml'), encoding='utf-8'))
LIVE = dict(CFG, songcard=dict(CFG['songcard'], live=True))


def test_the_one_setting_turns_it_off():
    assert CFG['songcard']['live'] is True       # 2026-12-23, Dylan
    off = dict(CFG, songcard=dict(CFG['songcard'], live=False))
    assert S.env(off, 'petri_dish', 'satisfy') == {} and S.env({}, 'petri_dish', 'satisfy') == {}
    assert S.pick({}, 'satisfy', 7) is None
    assert S.finish('/nowhere.mp4', '', 'satisfy', None, ()) is False


def test_only_the_listed_pages_and_styles_with_a_place():
    assert S.env(LIVE, 'petri_dish', 'satisfy')['CQ_SONGCARD_SHARE']
    assert S.env(LIVE, 'stare_lab', 'hue') == {} and S.env(LIVE, 'notes_her', 'notes_her') == {}
    for style in ('ghost', 'lift', 'spinodd', 'tests8', 'kickgame', 'timing', 'bodybeat'):      # an answer or a game is still up at the end
        assert S.env(LIVE, 'illusions', style) == {} and S.pick({'CQ_SONGCARD_SHARE': '1'}, style, 1) is None
    made = {(t['campaign'], t['style']) for t in CFG['targets']}
    for camp in CFG['songcard']['campaigns']: assert any((camp, s) in made for s in S.SPOTS), camp


def test_one_in_three_on_its_own_dice():
    env = S.env(LIVE, 'petri_dish', 'satisfy'); got = [S.pick(env, 'satisfy', s) for s in range(1000, 7000)]
    assert .31 < got.count('on') / len(got) < .36 and got == [S.pick(env, 'satisfy', s) for s in range(1000, 7000)]
    assert S.pick({}, 'satisfy', 1, {'songcard': 'on'}) == 'on'                      # --set songcard=on, for a sample


def test_inside_the_safe_area_and_off_the_payoff():
    kinds = [dict(progress='counter', kind='cloud', line='0'), dict(progress='none', kind='ames', line='3')]
    for style in S.SPOTS:
        for k in kinds:
            y = S.spot(style, k); assert y + 10 >= 246 and y + S.CH <= 1500, style      # (the first ink is 16 px in)
            assert S.LEFT.get(style, S.X0) + 16 >= 40 and S.LEFT.get(style, S.X0) + S.CW <= 930
    assert S.spot('satisfy', dict(progress='counter')) < 400                         # "100% repaired" is at the foot
    assert S.spot('illusion', dict(kind='walker')) is None and S.spot('wash', dict(line='2')) is None


def test_in_and_out_on_the_beat_and_gone_before_the_loop_fade():
    for dur in (8.4, 10.0, 13.77, 21.3):
        for gap in (.35, .49, .7):
            beats = [.13 + gap * i for i in range(80)]; a, b, c, d = S.times(dur, beats)
            grid = beats + [x + gap / 2 for x in beats]; near = lambda t: min(abs(t - x) for x in grid) < 1e-6
            assert near(b) and near(c) and a < b < c < d
            assert d <= dur - S.CLEAR + 1e-6 and a >= dur - S.LAST - 1e-6 and 1.5 < d - a <= S.LAST
        a, b, c, d = S.times(dur); assert dur - S.LAST - 1e-6 <= a < b < c < d <= dur - S.CLEAR + 1e-6      # no beats known
    assert S.times(6.0) is None


def test_nothing_is_drawn_before_or_after():
    c = S.Card('Talk'); when = (1.0, 1.25, 3.0, 3.25)
    assert not c.at(.9, when).any() and not c.at(3.25, when).any() and c.at(2, when)[..., 3].max() == 255


def test_the_title_under_it_and_the_card_are_never_up_together():
    c = S.Card('Talk', top=S.TOP, fades=S.FADES['satisfy'], colour=(9, 9, 9)); when = (1.0, 1.0 + S.IN_S, 3.0, 3.0 + S.OUT_S)
    row, title, card = S.PAD + 50, 100, 600                                          # x 100 is beside the card, on the title's row; x 600 is on the card
    for f in range(30, 110):
        a = c.at(f / 30, when)
        if a[S.PAD + 130, card, 3] > 60: assert a[row, title, 3] > 245, f            # any card at all: the title is gone


def test_the_words_state_a_fact():
    assert not re.search(r'listen|link|follow|comment|tag|save|stream now|tap', S.LINE, re.I)


def test_the_song_cards_turn_replaces_the_end_card(monkeypatch):
    song = os.path.join(REPO, 'studio', 'songs', 'talk')
    for mode in ('end', 'both', 'persistent', 'none', 'tag'):
        monkeypatch.setenv('CQ_KNOBS', json.dumps({'credit': mode})); monkeypatch.delenv('CQ_SONGCARD', raising=False)
        import knobs; monkeypatch.setattr(knobs, 'FORCED', {'credit': mode}, raising=False)
        plain = credit.Credit('satisfy', 5, 300, song); monkeypatch.setenv('CQ_SONGCARD', 'on'); card = credit.Credit('satisfy', 5, 300, song)
        assert plain.mode == card.mode                                               # the same draw
        if card.mode in ('end', 'both'): assert plain.card_on(280) and not card.card_on(280)
        if card.mode == 'both': assert card.small(280)
        if card.mode == 'tag': assert card.card_on(280)


def test_nightly_wires_it_once():
    src = open(os.path.join(REPO, 'studio', 'nightly.py'), encoding='utf-8').read()
    assert src.count('_songcard.env(cfg, camp, style)') == 1 and src.count('_songcard.finish(') == 1
    assert "menu', {})['songcard']" not in src                                       # not on the menu: nightly must not lean on it yet


@pytest.mark.skipif(subprocess.run(['which', 'ffmpeg'], capture_output=True).returncode != 0, reason='no ffmpeg')
def test_burned_in_the_length_and_the_loop_stay(tmp_path):
    song = tmp_path / 'song'; song.mkdir(); beats = [round(.2 + .5 * i, 3) for i in range(60)]
    (song / 'song.json').write_text(json.dumps(dict(title='Talk', artist='Close Quarters', beat_times=beats)))
    sr = 8000; rng = np.random.default_rng(3); y = (rng.standard_normal(sr * 30) * .2).astype(np.float32)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', str(song / 'master.wav')], input=y.tobytes(), check=True)
    out = str(tmp_path / 'v.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=0x203040:s=540x960:r=30:d=9', '-ss', '7', '-t', '9', '-i', str(song / 'master.wav'), '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', out], check=True)
    json.dump(dict(knobs=dict(palette='a')), open(out[:-4] + '.json', 'w'))
    assert S.finish(out, str(song), 'turing', 'on', ('23', '6M', '12M', 'ultrafast'))
    rec = json.load(open(out[:-4] + '.json')); assert rec['knobs'] == dict(palette='a', songcard='on') and abs(rec['songcard']['start'] - 7) < .03 and 'menu' not in rec
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', out, '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, 960, 540).astype(int); assert len(f) == 270
    moved = [i for i in range(270) if np.abs(f[i] - f[0]).max() > 24]
    assert min(moved) >= 270 - 91 and max(moved) < 270 - 8                             # up for the last three seconds only, gone for the loop fade
