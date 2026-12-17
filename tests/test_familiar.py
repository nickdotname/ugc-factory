"""studio/familiar_video.py (retro.vibes.arcade, style `familiar`): one held PS2 vista and a nostalgia line."""
import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
BAIT = re.compile(r"comment|tag a friend|like if|follow for|share this", re.I)


def test_familiar_is_wired():
    src = (REPO / "studio" / "nightly.py").read_text()
    assert "VISUAL['familiar'] = 'familiar_video.py'" in src and "'familiar'" in src.split('WHOLE = ')[1].split('\n')[0]
    t = [t for t in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text())['targets'] if t.get('style') == 'familiar']
    assert len(t) == 1 and t[0]['campaign'] == 'retro_arcade' and not t[0].get('paused')
    assert 'familiar' in (REPO / ".github" / "workflows" / "studio.yml").read_text()


def test_familiar_captions_clean():
    text = (REPO / "campaigns" / "retro_arcade" / "captions" / "familiar.txt").read_text()
    blocks = [b for b in text.split('---') if b.strip()]
    assert len(blocks) >= 5
    for b in blocks:
        assert '{name}' in b and not BAIT.search(b.split('#')[0])


def test_rooftop_set_registered():
    src = (REPO / "studio" / "listen" / "rooms.py").read_text()
    assert "class Rooftop(" in src and "'rooftop': Rooftop" in src
    assert "SETS = ['rooftop']" in (REPO / "studio" / "familiar_video.py").read_text()
