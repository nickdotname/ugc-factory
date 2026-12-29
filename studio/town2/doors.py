"""Stills of "pick a door" (films/doors.js), drawn with the page of the NYC films. python studio/town2/doors.py OUT_DIR"""
import shutil, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; SK = R / 'animkit' / 'skills' / 'whatif'; sys.path.insert(0, str(R / 'animkit' / 'kit')); import anim
out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=True); work = out / '.doors.page'
spec = dict(stop=99, comment='', hits=[], drop_at=1, title='', big='', after='', credit='', cue={}, says=[], dur=3., shots=[dict(id=n, at=float(i), end=float(i + 1), clock='') for i, n in enumerate(('pick', 'fridge', 'party'))])
anim.prepare(SK / 'page.html', spec, 3., work, True); [shutil.copy(SK / f, work / f) for f in ('kit.js', 'sets.js')]; shutil.copy(SK / 'films' / 'doors.js', work / 'film.js')
subprocess.run(['node', R / 'animkit' / 'kit' / 'shoot.mjs', work, out, '--at', '0.5,1.5,2.5'], check=True); [f.replace(out / ('doors_%d.png' % (i + 1))) for i, f in enumerate(sorted(out.glob('frame-*.png')))]; shutil.rmtree(work)
