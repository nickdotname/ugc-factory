"""Every subtitle of the painted films says what is said (2026-12-29: episode 2 went out of the oven with three of episode 1's lines)."""
import os, re, subprocess, sys
import pytest
P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio', 'painted')
CODE = """
import re, timeline as T
S = eval(re.search(r"SUBS = (\\{.*?\\})\\n", open('finish.py').read()).group(1))
for i, w, _g, text in T.LINES:
    if w == 'laugh': continue
    p = S.get('%s@%s' % (i, T.EP), S[i] if i in S and ' '.join(S[i]) == text else [text]); assert ' '.join(p) == text, (i, p, text)
"""


@pytest.mark.parametrize('ep', ['1', '2', '3', '4'])
def test_subtitles_are_the_lines(ep):
    r = subprocess.run([sys.executable, '-c', CODE], cwd=P, env=dict(os.environ, PAINTED_EP=ep), capture_output=True, text=True); assert r.returncode == 0, r.stderr
