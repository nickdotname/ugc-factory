"""Pull the MakeHuman data the close-up people need (studio/planet/hero.py) into $CQ_MHDATA (default /tmp/mhdata).

    python studio/planet/mhdata.py

All CC0 (MakeHuman's and MPFB2's assets; the code of those projects is not used): the base mesh and its default
skeleton and weights from github.com/makehumancommunity/makehuman, the macro and expression targets from
github.com/makehumancommunity/mpfb2. Sparse, blob-filtered clones: ~40 MB on disk, nothing else is kept.
"""
import os, shutil, subprocess, tempfile

OUT = os.environ.get('CQ_MHDATA', '/tmp/mhdata')
REPOS = [
    ('https://github.com/makehumancommunity/makehuman', [('makehuman/data/3dobjs/base.obj', '3dobjs/base.obj'),
                                                         ('makehuman/data/rigs/default.mhskel', 'rigs/default.mhskel'),
                                                         ('makehuman/data/rigs/default_weights.mhw', 'rigs/default_weights.mhw')]),
    ('https://github.com/makehumancommunity/mpfb2', [('src/mpfb/data/targets/macrodetails', 'targets/macrodetails'),
                                                     ('src/mpfb/data/targets/expression/units', 'targets/expression/units')]),
]


def main():
    if os.path.exists(os.path.join(OUT, '3dobjs', 'base.obj')) and os.path.isdir(os.path.join(OUT, 'targets', 'expression')):
        print('mhdata: already in', OUT); return
    for url, items in REPOS:
        tmp = tempfile.mkdtemp(prefix='mh_')
        subprocess.run(['git', 'clone', '-q', '--filter=blob:none', '--no-checkout', '--depth', '1', url, tmp], check=True)
        subprocess.run(['git', '-C', tmp, 'checkout', 'HEAD', '--'] + [a for a, _b in items], check=True)
        for a, b in items:
            dst = os.path.join(OUT, b); os.makedirs(os.path.dirname(dst), exist_ok=True)
            src = os.path.join(tmp, a)
            if os.path.isdir(src): shutil.copytree(src, dst, dirs_exist_ok=True)
            else: shutil.copy(src, dst)
        shutil.rmtree(tmp, ignore_errors=True)
    print('mhdata: ready in', OUT)


if __name__ == '__main__':
    main()
