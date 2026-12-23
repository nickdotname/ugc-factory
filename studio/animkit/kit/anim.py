#!/usr/bin/env python3
"""Shared helpers for the animation skills. Standard library only (plus ffmpeg and npx on the PATH).

A builder fills a skill's template.html with its spec and renders it with HyperFrames:
    anim.build(template, defaults, duration=lambda spec: 4.0, three=False)

From the command line:
    python3 kit/anim.py sheet <video.mp4> <out.jpg> [n]     # contact sheet; the red frame is Instagram's safe area
    python3 kit/anim.py still <video.mp4> <t> <out.jpg>     # one frame
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent
HYPERFRAMES = 'hyperframes@0.8.34'
W, H, FPS = 1080, 1920, 30
SAFE_TOP, SAFE_BOTTOM, SAFE_SIDE = 220, 1500, 100      # Instagram covers the top ~220 px and the bottom ~420 px


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def duration(video):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(video)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy(src, dst)


def check_setup(three):
    missing = []
    if not (KIT / 'vendor' / 'gsap.min.js').exists():
        missing.append('GSAP')
    if three and not (KIT / 'node_modules' / 'three' / 'build' / 'three.module.js').exists():
        missing.append('three.js')
    if missing:
        sys.exit(f'{" and ".join(missing)} not found: run  bash "{KIT}/setup.sh"  once, then build again')


def load_spec(path, defaults):
    spec = json.loads(Path(path).read_text(encoding='utf-8'))
    for k, v in defaults.items():
        spec.setdefault(k, v)
    unknown = sorted(set(spec) - set(defaults) - {'out', 'hold', 'template'})
    if unknown:
        print(f'note: ignoring unknown spec fields: {", ".join(unknown)}')
    return spec


def prepare(template, spec, dur, work, three=False):
    """writes the render folder: index.html with the spec filled in, fonts, GSAP and (if needed) three.js"""
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    html = Path(template).read_text(encoding='utf-8')
    data = json.dumps(spec, ensure_ascii=False).replace('</', '<\\/')
    (work / 'index.html').write_text(html.replace('__SPEC__', data).replace('__DURATION__', f'{dur:.3f}'), encoding='utf-8')
    for f in (KIT / 'fonts').glob('*.woff2'):
        link(f, work / 'fonts' / f.name)
    link(KIT / 'vendor' / 'gsap.min.js', work / 'vendor' / 'gsap.min.js')
    for name, src in (spec.get('files') or {}).items():      # big data a page fetches itself: {name: path} -> data/<name>
        link(Path(src), work / 'data' / name)
    if three:
        t = KIT / 'node_modules' / 'three'
        link(t / 'build' / 'three.module.js', work / 'vendor' / 'three' / 'three.module.js')
        for rel in ['environments/RoomEnvironment.js', 'geometries/RoundedBoxGeometry.js', 'utils/BufferGeometryUtils.js',
                    # post-processing for the blox story kit (2026-12-19): ambient occlusion, bloom, depth of field
                    'postprocessing/EffectComposer.js', 'postprocessing/RenderPass.js', 'postprocessing/ShaderPass.js', 'postprocessing/MaskPass.js',
                    'postprocessing/Pass.js', 'postprocessing/OutputPass.js', 'postprocessing/UnrealBloomPass.js', 'postprocessing/GTAOPass.js',
                    'postprocessing/BokehPass.js', 'shaders/CopyShader.js', 'shaders/LuminosityHighPassShader.js', 'shaders/OutputShader.js',
                    'shaders/GTAOShader.js', 'shaders/PoissonDenoiseShader.js', 'shaders/BokehShader.js', 'math/SimplexNoise.js',
                    'objects/Reflector.js',                # the one-take music video's wet ground (2026-12-19)
                    'loaders/TTFLoader.js', 'loaders/FontLoader.js', 'libs/opentype.module.js']:      # letters of clay (2026-12-21)
            link(t / 'examples' / 'jsm' / rel, work / 'vendor' / 'three' / 'addons' / rel)


def hyperframes(*args):
    npx = shutil.which('npx') or 'npx'      # Windows: npx is npx.cmd, CreateProcess can't find a bare 'npx'
    return subprocess.run([npx, '--yes', HYPERFRAMES, *map(str, args)],
                          capture_output=True, text=True, errors='replace')


def chrome():
    return dict(os.environ, HYPERFRAMES_BROWSER_PATH=os.environ.get('HYPERFRAMES_BROWSER_PATH') or shutil.which('google-chrome') or '')


def direct(work, out, *args):
    """shoot.mjs: the page's frames taken by us instead of by HyperFrames (docs/brain/playbooks/direct-capture.md)"""
    return subprocess.run(['node', str(KIT / 'shoot.mjs'), str(work), str(out), *map(str, args)], env=chrome(), capture_output=True, text=True)


def seconds(work):
    m = re.search(r'data-duration="([\d.]+)"', (Path(work) / 'index.html').read_text(encoding='utf-8'))
    return float(m.group(1)) if m else 4.0


def say(*a):
    print(*a, flush=True)
    if os.environ.get('CQ_SHOOT_LOG'):
        with open(os.environ['CQ_SHOOT_LOG'], 'a') as f: print(*a, file=f)      # the styles' own scripts keep only the end of what is printed here


def compare(work, times, theirs):
    """CQ_SHOOT_CHECK=1 beside --snap / --frames: the same moments through shoot.mjs, how far apart the two pictures are, and
    what a frame costs. A style may switch (CQ_DIRECT) when every moment is under 2."""
    from PIL import Image, ImageChops, ImageStat
    mine = Path(work) / 'direct'; r = direct(work, mine, '--at', ','.join(f'{t:g}' for t in times), '--dur', seconds(work)); say('direct:', (r.stdout + r.stderr).strip()[-300:])
    for t, a, b in zip(sorted(times), theirs, sorted(mine.glob('frame-*.png'), key=lambda f: float(f.stem.split('-')[2]))):
        x, y = Image.open(a).convert('RGB').resize((270, 480)), Image.open(b).convert('RGB').resize((270, 480)); say(f'direct: at {t:g} s the pictures differ by {sum(ImageStat.Stat(ImageChops.difference(x, y)).mean) / 3:.2f} of 255')
        shutil.copy(b, Path(a).with_name(Path(a).stem + '-direct.png'))
    say('direct:', direct(work, '-', '--time', 40, '--dur', seconds(work)).stdout.strip())


def twice(work, out):
    """CQ_SHOOT_CHECK=film: this folder as a film both ways, the encoders included: frames, length, and how far apart the same frame is,
    beside how far apart its neighbours are (a film that is a frame late shows there). Then it stops: a check makes no video."""
    from PIL import Image, ImageChops, ImageStat
    a, b, shots = out.with_name(out.stem + '-hf.mp4'), out.with_name(out.stem + '-direct.mp4'), Path(os.environ.get('CQ_SHOOT_SHEET') or out.parent); t0 = time.time()
    hyperframes('render', work, '-o', a, '--fps', FPS, '-q', 'high'); t1 = time.time(); r = direct(work, b, '--dur', seconds(work), '--fps', FPS); t2 = time.time()
    if not (a.exists() and b.exists()): say('film: one of them made nothing', r.stderr.strip()[-500:]); sys.exit('check')
    n = [int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', str(f)], capture_output=True, text=True).stdout.strip().strip(',') or 0) for f in (a, b)]
    say(f'film: {seconds(work):.2f} s, frames {n[0]} and {n[1]}, HyperFrames {t1 - t0:.0f} s, direct {t2 - t1:.0f} s')
    for f in (a, b): say('film:', f.name, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=color_range,color_space,color_primaries,color_transfer,bit_rate', '-of', 'csv=p=0', str(f)], capture_output=True, text=True).stdout.strip())
    def frame(f, i):
        q = shots / f'{f.stem}-{i:05d}.png'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(f), '-vf', f'select=eq(n\\,{i}),scale=270:480', '-frames:v', '1', str(q)], capture_output=True); return Image.open(q).convert('RGB')
    gap = lambda x, y: sum(ImageStat.Stat(ImageChops.difference(x, y)).mean) / 3
    pick = [int(min(n) * k / 8) + 1 for k in range(8)]; hyperframes('snapshot', work, '--at', ','.join('%g' % (i / FPS) for i in pick[1::3])); still = sorted((Path(work) / 'snapshots').glob('frame-*.png'), key=lambda f: int(re.search(r'\d+', f.stem).group()))
    for i, f in zip(pick[1::3], still):          # which of the two is the page: HyperFrames' own still says
        z = Image.open(f).convert('RGB').resize((270, 480), Image.BICUBIC); say(f"film: frame {i} against HyperFrames' still: its film {gap(z, frame(a, i)):.2f}, direct {gap(z, frame(b, i)):.2f}; mean colour", *[[round(c, 1) for c in ImageStat.Stat(q).mean] for q in (z, frame(a, i), frame(b, i))])
    for i in pick:
        x = frame(a, i); m = [ImageStat.Stat(z).mean for z in (x, frame(b, i))]
        say(f'film: frame {i}: {gap(x, frame(b, i)):.2f} of 255; one frame early {gap(x, frame(b, i - 1)):.2f}, late {gap(x, frame(b, min(i + 1, min(n) - 1))):.2f}; mean colour', *[[round(c, 1) for c in q] for q in m])
    sys.exit('check')


def render(work, out):
    out = Path(out)
    if out.exists():
        out.unlink()
    if os.environ.get('CQ_SHOOT_CHECK') == 'film': twice(work, out)
    if os.environ.get('CQ_DIRECT') == '1':
        r = direct(work, out, '--dur', seconds(work), '--fps', FPS)
        if out.exists() and r.returncode == 0:
            return print(r.stdout.strip().splitlines()[-1])
        print('the direct capture failed, HyperFrames draws it:', r.stderr.strip()[-400:], file=sys.stderr)
    print(f'rendering {out.name} ...', flush=True)
    r = hyperframes('render', work, '-o', out, '--fps', FPS, '-q', 'high', *(['-w', os.environ['CQ_WORKERS']] if os.environ.get('CQ_WORKERS') else []))      # CQ_WORKERS: how many Chromes, when auto is wrong for a page
    if not out.exists():
        sys.exit(f'render failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}')
    print('\n'.join(l.strip() for l in r.stdout.splitlines() if 'rendered in' in l))


def snapshots(work, times, out_dir):
    """quick PNG frames at the given times, without a full render"""
    r = hyperframes('snapshot', work, '--at', ','.join(f'{t:g}' for t in times))
    shots = sorted((work / 'snapshots').glob('frame-*.png'))
    if not shots:
        sys.exit(f'snapshot failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}')
    out_dir.mkdir(parents=True, exist_ok=True)
    if os.environ.get('CQ_SHOOT_CHECK') == '1':
        compare(work, times, sorted(shots, key=lambda f: int(re.search(r'\d+', f.stem).group())))
        shots = sorted((work / 'snapshots').glob('frame-*.png'))
    for f in shots:
        shutil.copy(f, out_dir / f.name)
    print(f'wrote {len(shots)} snapshots to {out_dir}')


def sheet(video, out, n=6):
    """contact sheet of a finished video; the red frame is the part Instagram leaves uncovered"""
    tw, th = 270, 480
    k = tw / W
    draw = (f'drawbox=x={SAFE_SIDE * k:.0f}:y={SAFE_TOP * k:.0f}:w={(W - 2 * SAFE_SIDE) * k:.0f}:'
            f'h={(SAFE_BOTTOM - SAFE_TOP) * k:.0f}:color=red@0.8:t=2')
    rate = n / duration(video)
    run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vf', f'fps={rate:.5f},scale={tw}:{th},{draw},tile={n}x1',
         '-frames:v', '1', out])


def still(video, t, out):
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', video, '-frames:v', '1', out])


def build(template, defaults, duration=lambda spec: 4.0, three=False, check=None):
    """the whole builder CLI:  build.py <spec.json> [--snap 1.5,3.2]  ->  <spec>.mp4 + <spec>.sheet.jpg"""
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        sys.exit(f'usage: {Path(sys.argv[0]).name} <spec.json> [--snap 1.5,3.2]')
    spec_path = Path(args[0]).resolve()
    snap = None
    if '--snap' in args:
        snap = [float(x) for x in args[args.index('--snap') + 1].split(',')]
    check_setup(three)
    spec = load_spec(spec_path, defaults)
    if check:
        check(spec)
    dur = duration(spec) + float(spec.get('hold', 0))
    out = Path(spec['out']) if spec.get('out') else spec_path.with_suffix('.mp4')
    if not out.is_absolute():
        out = spec_path.parent / out
    if spec.get('template'):                      # a customised copy of the skill's template, next to the spec
        template = (spec_path.parent / spec['template']).resolve()
    work = spec_path.parent / '.work' / out.stem
    prepare(template, spec, dur, work, three)
    if snap:
        snapshots(work, snap, out.with_suffix('.snaps'))
        return
    render(work, out)
    sh = out.with_suffix('.sheet.jpg')
    sheet(out, sh)
    print(f'done: {out}\nsheet: {sh}')


def main():
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == 'sheet':
        sheet(a[1], a[2], int(a[3]) if len(a) > 3 else 6)
        print('wrote', a[2])
    elif len(a) == 4 and a[0] == 'still':
        still(a[1], float(a[2]), a[3])
        print('wrote', a[3])
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
