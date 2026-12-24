"""The two shows where the top comment is the next episode (styles typein and reply_date, 2026-12-24)."""
import json, os, re, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
import typed_in


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f: return f.read()


def test_a_comment_is_cleaned_or_refused():
    assert typed_in.clean('  Give them a CHAIR \U0001fa91!!!!!! ') == 'give them a chair !!!' and typed_in.clean('caf\u00e9 \u201cnow\u201d') == 'cafe now'
    for bad in ('', '\U0001f602\U0001f602', 'see www.x.com', 'evil.com', 'hi @somebody', '#ad now', 'call 212 555 0100', 'x' * 37, 'a' * 19, '\u0000'):
        with pytest.raises(typed_in.Refused): typed_in.clean(bad)


@pytest.mark.parametrize('style,campaign', [('typein', 'ascii_art'), ('reply_date', 'notes_date')])
def test_wired_and_paused(style, campaign):
    yaml = pytest.importorskip('yaml'); n = _rd('studio', 'nightly.py'); assert "VISUAL['%s'] = '%s_video.py'" % (style, style) in n
    for name in ('WHOLE', 'OWN_CREDIT', 'SUBJECT'): assert "'%s'" % style in re.search(r'^%s = \{[^\n]*' % name, n, re.M).group(0)
    t = [x for x in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if x.get('style') == style]
    assert len(t) == 1 and t[0]['paused'] is True and t[0]['campaign'] == campaign
    assert style not in yaml.safe_load(_rd('campaigns', campaign, 'config.yaml'))['selection']['style_quota']
    blocks = _rd('campaigns', campaign, 'captions', style + '.txt').split('\n---\n')[1:]; assert len(blocks) >= 4
    assert all('{name}' in b and not re.search(r'tag (a|your)|follow|like if|comment below', b, re.I) for b in blocks)


def test_the_room_remembers(tmp_path):
    pytest.importorskip('cv2'); pytest.importorskip('soundfile'); import typein_video as T
    f = str(tmp_path / 's.json'); json.dump(dict(show='x', typed=[]), open(f, 'w'))
    T.add('A chair', 'object', 'chair', 'for me?', f); T.add('make it rain', 'weather', 'rain', '', f)
    assert [(e['day'], e['text']) for e in T.load(f)['typed']] == [(2, 'a chair'), (3, 'make it rain')]
    with pytest.raises(SystemExit): T.add('fly', 'action', 'fly', '', f)
    v = T.Video(os.path.join(REPO, 'studio', 'songs', 'notta-problem'), 1, state=f); assert v.day == 3 and len(v.typed) == 2 and 15 <= v.n / 30 <= 20
    assert v.frame(300).shape == (1920, 1080, 3)


def test_the_real_states_are_day_one_or_clean():
    pytest.importorskip('cv2'); pytest.importorskip('soundfile'); import typein_video as T, reply_date_video as R
    T.load(); d = R.load()['days'][0]; assert d['sent'] == '' and len(d['drafts']) == 2


def test_the_card_fits_and_grows_a_day(tmp_path):
    pytest.importorskip('cv2'); pytest.importorskip('soundfile'); import reply_date_video as R
    f = str(tmp_path / 'h.json'); open(f, 'w').write(_rd('studio', 'notes', 'help_state.json').strip())
    n = len(R.load(f)['days']); R.add('x' * 15 + ' ' + 'y' * 15 + ' ' + 'z' * 15 + ' and more', 'he goes on ' * 5, 'she waits ' * 6, 'one more try here|and another one', f)
    v = R.Video(os.path.join(REPO, 'studio', 'songs', 'talk'), 1, 30.0, path=f); v.draw_card()
    assert v.e['day'] == n + 1 and v.bottom <= R.T.SAFE_Y[1] + 1
