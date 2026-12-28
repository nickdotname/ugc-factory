#!/usr/bin/env python3
"""The 3D ground of earth.data.live: studio/earth3d.py writes the spec. terra.html draws the modes people, under and drain;
drops.html is a page of its own (spec.page)."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

if __name__ == '__main__':
    try: page = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))['spec'].get('page', 'terra.html')
    except (IndexError, KeyError, OSError, ValueError): page = 'terra.html'
    anim.build(HERE / Path(page).name, {'spec': {}, 'files': {}, 'dur': 18.0}, duration=lambda s: float(s['dur']), three=True)
