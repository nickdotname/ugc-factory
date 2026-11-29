"""The bridge from the Python renderers to the Remotion project in remotion/ (TypeScript, React, headless Chrome).

A renderer that has a Remotion version decides everything in Python (the line, the knobs, the timing, the layout),
writes it as props, and asks this module for the frames:

    import remotion as R
    if R.available():
        R.render('NotesCard', props, '/tmp/x.part.mp4')       # 1080x1920, 30 fps, h264 crf 18, no audio
        R.sheet('NotesCard', props, [20, 140, 250], '/tmp/sheet.png')   # the repo's --frames contact sheet

The video comes back silent, like the numpy renderers' .part.mp4: the song is muxed afterwards by the renderer's own
code (beat.audio_clip), so the handoff to nightly.py is unchanged. When node, npx or remotion/node_modules is missing
(a cloud session, a nightly that did not install it), available() is False and the renderer uses its own drawing;
when a render fails, RemotionError is raised and the renderer falls back the same way.

The project is bundled once per change of its sources (`npx remotion bundle` into remotion/build, keyed by a hash of
remotion/src, the config and the lockfile, under a file lock so parallel renders bundle once) and every render and
still uses that bundle, which saves ~15 s a video. Licence: Remotion's free licence covers individuals and teams of up
to 3 people (docs/brain/remotion.md).

Environment: CQ_REMOTION=0 turns it off; CQ_CRF (default 18) and CQ_PRESET (x264 preset, default veryfast);
CQ_REMOTION_THREADS (Chrome tabs, default 2); CQ_CHROME a Chrome to use instead of Remotion's own headless shell
(the cloud sessions cannot download it).
"""
import fcntl, hashlib, json, os, shutil, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
ROOT = os.path.join(REPO, 'remotion')                 # the Remotion project
FONTS = os.path.join(REPO, 'fonts')                    # served as its public dir: the repo's OFL fonts, no copies
BUILD = os.path.join(ROOT, 'build')
W, H, FPS = 1080, 1920, 30
TIMEOUT = 900


class RemotionError(RuntimeError):
    """Remotion could not draw this (not installed, or the render failed): the caller falls back to its own drawing."""


def available():
    """True when a Remotion render can run here: switched on, node and npx found, the project's packages installed."""
    if os.environ.get('CQ_REMOTION', '1') in ('0', 'off', 'false', 'no'): return False
    if not (shutil.which('node') and shutil.which('npx')): return False
    return os.path.isdir(os.path.join(ROOT, 'node_modules', '@remotion', 'cli'))


def _source_hash():
    h = hashlib.sha1()
    paths = [os.path.join(ROOT, f) for f in ('package-lock.json', 'remotion.config.ts')]
    for d, _, fs in os.walk(os.path.join(ROOT, 'src')):
        paths += [os.path.join(d, f) for f in fs]
    for p in sorted(paths):
        if os.path.exists(p): h.update(os.path.relpath(p, ROOT).encode()); h.update(open(p, 'rb').read())
    return h.hexdigest()[:16]


def _browser():
    chrome = os.environ.get('CQ_CHROME')
    return ['--browser-executable=' + chrome] if chrome else []


def bundle_cmd(out_dir):
    return ['npx', '--no-install', 'remotion', 'bundle', 'src/index.ts', '--out-dir', out_dir, '--public-dir', FONTS, '--log=error']


def bundle():
    """The serve URL (a folder) of the bundled project, bundling only when the sources changed since the last time."""
    if not available(): raise RemotionError('remotion is not installed (cd remotion && npm ci)')
    want = _source_hash(); stamp = os.path.join(BUILD, '.cq-hash')
    with open(os.path.join(ROOT, '.bundle.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if os.path.exists(stamp) and open(stamp).read() == want: return BUILD
        tmp = BUILD + '.tmp'; shutil.rmtree(tmp, ignore_errors=True)
        r = subprocess.run(bundle_cmd(tmp), cwd=ROOT, capture_output=True, text=True, timeout=TIMEOUT)
        if r.returncode: raise RemotionError('remotion bundle failed:\n' + (r.stderr or r.stdout)[-1500:])
        open(os.path.join(tmp, '.cq-hash'), 'w').write(want)
        shutil.rmtree(BUILD, ignore_errors=True); os.replace(tmp, BUILD)
    return BUILD


def write_props(props, path):
    """props as the JSON file Remotion reads (--props=path); numbers are plain floats, so numpy values are converted."""
    def plain(v):
        if hasattr(v, 'tolist'): return v.tolist()
        if hasattr(v, 'item'): return v.item()
        raise TypeError('not JSON: %r' % (v,))
    with open(path, 'w') as f: json.dump(props, f, default=plain, separators=(',', ':'))
    return path


def render_cmd(serve, comp, props_path, out):
    """The `npx remotion render` command line: 1080x1920 at 30 fps (the composition's), h264, yuv420p, no audio."""
    return ['npx', '--no-install', 'remotion', 'render', serve, comp, out, '--props=' + props_path,
            '--codec=h264', '--crf=' + os.environ.get('CQ_CRF', '18'), '--x264-preset=' + os.environ.get('CQ_PRESET', 'veryfast'),
            '--pixel-format=yuv420p', '--muted', '--overwrite', '--concurrency=' + os.environ.get('CQ_REMOTION_THREADS', '2'),
            '--log=error', '--timeout=60000'] + _browser()


def still_cmd(serve, comp, props_path, frame, out):
    """The `npx remotion still` command line for one frame (a contact sheet is a few of these)."""
    return ['npx', '--no-install', 'remotion', 'still', serve, comp, out, '--props=' + props_path, '--frame=%d' % frame,
            '--image-format=png', '--overwrite', '--log=error'] + _browser()


def _run(cmd):
    try: r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e: raise RemotionError('%s: %s' % (cmd[3], e))
    if r.returncode: raise RemotionError('remotion %s failed (exit %d):\n%s' % (cmd[3], r.returncode, (r.stderr.strip() or r.stdout.strip())[-1500:]))


def render(comp, props, out):
    """Render composition comp with props to out (a silent mp4). Raises RemotionError on any failure."""
    serve = bundle()
    with tempfile.TemporaryDirectory(prefix='cq-remotion-') as d:
        _run(render_cmd(serve, comp, write_props(props, os.path.join(d, 'props.json')), os.path.abspath(out)))
    if not os.path.exists(out): raise RemotionError('remotion render wrote nothing')
    return out


def stills(comp, props, frames, out_dir):
    """PNG paths of the given frames, drawn by `npx remotion still`."""
    serve = bundle(); paths = []
    props_path = write_props(props, os.path.join(out_dir, 'props.json'))
    for f in frames:
        p = os.path.join(out_dir, 'f%05d.png' % f); _run(still_cmd(serve, comp, props_path, f, p)); paths.append(p)
    return paths


def sheet(comp, props, frames, out, n=None):
    """The repo's contact sheet (each frame at 360x640, side by side) from Remotion stills; frames past the end are
    clamped to the last frame, as the numpy renderers do."""
    from PIL import Image
    if n: frames = [min(f, n - 1) for f in frames]
    with tempfile.TemporaryDirectory(prefix='cq-remotion-') as d:
        ims = [Image.open(p).convert('RGB').resize((360, 640)) for p in stills(comp, props, frames, d)]
    s = Image.new('RGB', (360 * len(ims), 640))
    for k, im in enumerate(ims): s.paste(im, (360 * k, 0))
    s.save(out); return out
