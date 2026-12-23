"""studio/insides_video.py: the machine is run, not drawn: one alien per screen, and the march meets the song at 22 left."""
import re, sys
from pathlib import Path
import pytest
np = pytest.importorskip("numpy")
import yaml
REPO = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(REPO / "studio")]
import insides_video as I


def test_the_arithmetic():
    assert abs(I.HZ - 59.541985) < 1e-5 and round(60 * I.HZ / 55) == 65 and abs(60 * I.HZ / 22 - I.BPM) < .5


@pytest.mark.parametrize("seed", [1, 2, 7])
def test_the_machine(seed):
    v = I.Video(seed); m = v.m; t = np.array([l[0] for l in m.log]); n = np.array([l[3] for l in m.log])
    assert np.allclose(np.diff(t), 1 / I.HZ) and n[0] == 55 and n[-1] == 22 and np.all(np.diff(n) <= 0)      # one alien a refresh, none comes back
    s = m.steps; early = s[s < 0]; assert np.allclose(np.diff(early), 55 / I.HZ, atol=1e-6)
    late = s[s > (I.LOCK + 1) * I.BEAT]; assert np.allclose(np.diff(late), 22 / I.HZ, atol=1e-6)
    assert np.abs(v.err).max() < .02                                   # on the beat after the drop, by ear
    assert m.kt[-1] == I.LOCK * I.BEAT and v.pet not in v.order and len(set(v.order)) == 33
    for a in range(44, 55): assert all(8 <= I.RACK['x'] + (a % 11) * I.RACK['dx'] + o[0] <= I.WIDTH - 20 + I.STEP for o in m.off)


def test_wired_and_live():
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    assert "VISUAL['insides'] = 'insides_video.py'; WHOLE |= {'insides'}" in src and "OWN_SOUND |= {'insides'}" in src
    t = [x for x in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if x["style"] == "insides"]
    assert len(t) == 1 and t[0]["campaign"] == "retro_arcade" and not t[0].get("paused")
    cap = (REPO / "campaigns" / "retro_arcade" / "captions" / "insides.txt").read_text(encoding="utf-8")
    assert len([b for b in cap.split('---') if b.strip()]) >= 4 and not re.search(r"comment|tag a|like if|follow|share|space invaders|taito", (cap + (REPO / "studio/animkit/skills/insides/insides.html").read_text(encoding="utf-8")).lower().split('<script')[0])
