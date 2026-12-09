"""Which campaigns the preflight of a pull request, or of the push that merges it, has to check (.github/workflows/preflight.yml, discover).

stdin: the files the change touches, one per line. argv: every campaign. stdout: the campaigns to check.

A campaign's check reads campaigns/<slug>/, the shared campaign files, accounts.yaml and the posting core in src/. So a
change under campaigns/<slug>/ means that campaign; a change to anything the check itself runs on means all of them;
and a pull request that touches none of it (a renderer, a note in docs/brain/) means none: nothing a campaign's check
reads is different. When the list of files could not be worked out, all of them.
"""
import sys

EVERY = ('src/', 'accounts.yaml', 'requirements', '.github/workflows/preflight.yml', 'scripts/preflight_scope.py', 'campaigns/_')


def scope(changed, campaigns):
    changed = [c.strip() for c in changed if c.strip()]
    if not changed or '__all__' in changed: return list(campaigns)
    picked = set()
    for f in changed:
        if f.startswith(EVERY): return list(campaigns)
        if f.startswith('campaigns/'):
            part = f.split('/')
            if len(part) < 3: return list(campaigns)          # a file directly in campaigns/: shared
            picked.add(part[1])
    return [c for c in campaigns if c in picked]


if __name__ == '__main__':
    print('\n'.join(scope(sys.stdin.read().splitlines(), sys.argv[1:])))
