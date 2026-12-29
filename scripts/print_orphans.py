#!/usr/bin/env python3
"""Library clips no recipe knows, given a print, so booking can tell when one is a film the page has already shown.

    python scripts/print_orphans.py CAMPAIGN [CAMPAIGN ...] [--since 2026-12-18] [--write]

On 2026-12-24 every own-runner page's studio ran twice; the second run's recipes replaced the first's, the first run's clips stayed in the
library with no recipe, and booking (which only compared prints of clips with a recipe) sent the same films again a day or two later: 1,977 views
then 157, 1,342 then 130. This lists such clips, says which one each is a second render of, and with --write puts the pair in
studio/prints.json under one print, so booking keeps them a week apart like any other copy. Nothing is deleted, posted or booked. Needs `gh` and ffmpeg."""
import json, os, subprocess, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [REPO, os.path.join(REPO, 'studio')]
import look
from src import lookalike

NAME = os.environ.get('GITHUB_REPOSITORY', 'nickdotname/ugc-factory'); FILE = os.path.join(REPO, 'studio', 'prints.json')


def orphans(assets, recipes, prints):
    """assets: [(creative, clip, made, id, size)]. The clips with no recipe and no print, in order."""
    known = {(str(e.get('creative')), str(e.get('clip'))) for e in recipes.get('nightly') or []}
    return [a for a in assets if (a[0], a[1]) not in known and '%s/%s' % (a[0], a[1]) not in prints]


def twins(clip, assets):
    """The library clips that could be the same film rendered again: one song, one day, one size to within a hundredth. A second run
    of a night starts from the same seeds, so it makes the same film; its file differs by a few hundred bytes."""
    return [a for a in assets if a[:2] != clip[:2] and a[0] == clip[0] and a[2][:10] == clip[2][:10] and abs(a[4] - clip[4]) <= .01 * max(a[4], clip[4])]


def is_twin(secs_a, secs_b, dist):
    """One length to the frame, and pictures that are not two different films (a pane that breaks a frame later is .5 apart)."""
    return abs(secs_a - secs_b) < .05 and dist is not None and dist <= .6


def gh(path, *more): return subprocess.run(['gh', 'api', path, *more], capture_output=True, check=True).stdout


def library(camp, since):
    import yaml
    out = []
    for c in yaml.safe_load(open(os.path.join(REPO, 'campaigns', camp, 'config.yaml')))['creatives']:
        try: rel = json.loads(gh('repos/%s/releases/tags/%s' % (NAME, c['assets_release'])))
        except (subprocess.CalledProcessError, KeyError): continue
        page = 1
        while True:
            rows = json.loads(gh('repos/%s/releases/%d/assets?per_page=100&page=%d' % (NAME, rel['id'], page))); page += 1
            out += [(c['name'], r['name'], r['created_at'], r['id'], r['size']) for r in rows if r['name'].startswith('hook_') and r['created_at'][:10] >= since]
            if len(rows) < 100: break
    return sorted(out, key=lambda r: r[2])


SEEN = {}


def film(a):
    """(its print, how long it is) of a library clip, downloaded once."""
    if a[3] not in SEEN:
        with tempfile.NamedTemporaryFile(suffix='.mp4') as f:
            f.write(gh('repos/%s/releases/assets/%d' % (NAME, a[3]), '-H', 'Accept: application/octet-stream')); f.flush()
            d = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f.name], capture_output=True, text=True).stdout
            SEEN[a[3]] = (look.print_of(f.name), float(d or 0))
    return SEEN[a[3]]


def main():
    a = sys.argv[1:]; since = a[a.index('--since') + 1] if '--since' in a else '2026-12-18'; camps = [x for x in a if not x.startswith('--') and x != since]
    book = json.load(open(FILE))
    for camp in camps:
        rec = json.load(open(os.path.join(REPO, 'campaigns', camp, 'recipes.json'))); mine = book.setdefault(camp, {}); own = {'%s/%s' % (e.get('creative'), e.get('clip')): e['print'] for e in rec.get('nightly') or [] if e.get('print')}
        lib = library(camp, since)
        for o in orphans(lib, rec, mine):
            p, secs = film(o); name = '%s/%s' % o[:2]; found = None
            for t in twins(o, lib):
                q, s2 = film(t); k = '%s/%s' % t[:2]; q = own.get(k) or mine.get(k) or q
                if is_twin(secs, s2, lookalike.distance(p, film(t)[0])): found = k; p = q; mine.setdefault(k, q); break
            print(camp, name, o[2][:16], 'the same film as ' + found if found else 'no twin', flush=True)
            if p: mine[name] = p
    if '--write' in a: json.dump(book, open(FILE, 'w'), indent=0); print('written', FILE)


if __name__ == '__main__': main()
