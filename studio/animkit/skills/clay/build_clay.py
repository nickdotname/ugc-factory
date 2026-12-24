#!/usr/bin/env python3
"""Clay puppets on a paper stage (clay.html): build_clay.py <spec.json> [--snap 1.5,3.2]"""
import base64, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[3]
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
if __name__ == '__main__':
    import anim
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text((HERE / 'clay.html').read_text(encoding='utf-8').replace('__FONT__', base64.b64encode((REPO / 'fonts' / 'Poppins-Bold.ttf').read_bytes()).decode()), encoding='utf-8')
    anim.build(built, {'shots': [], 'show': {}, 'dur': 8.0}, duration=lambda s: float(s.get('span') or s['dur']), three=True)
