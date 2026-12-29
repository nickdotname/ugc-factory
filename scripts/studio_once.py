#!/usr/bin/env python3
"""One night, one studio run a campaign. Prints go=yes or go=no (studio.yml, job `once`).

2026-12-24: the 06:45 start was sent twice, three minutes apart. The runs of one campaign waited for each other (the concurrency group), then
the second made the same films from the same seeds and its recipes replaced the first's: about ten pages posted films twice. So a run nobody
asked for in particular (no count, no set, not `again`) stands down when another one for the same campaign ran, or is running, in the last six hours."""
import datetime, json, os, subprocess, sys

HOURS = 6


def title(campaign): return 'studio · ' + (campaign or 'nightly')


def go(runs, me, name, now, hours=HOURS):
    """runs: GitHub's own (id, display_title, status, conclusion, created_at). No when an earlier run of this name, started within
    `hours`, made its videos or is still at it; a failed or cancelled one does not count."""
    for r in runs:
        if r['id'] >= me or r['display_title'] != name: continue
        if now - datetime.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')) > datetime.timedelta(hours=hours): continue
        if r['status'] != 'completed' or r['conclusion'] == 'success': return False
    return True


def main():
    e = os.environ; yes = True
    if not (e.get('COUNT') or e.get('SET') or e.get('AGAIN') in ('yes', 'true')):
        try:
            rows = json.loads(subprocess.run(['gh', 'api', 'repos/%s/actions/workflows/studio.yml/runs?per_page=100' % e['GITHUB_REPOSITORY']], capture_output=True, check=True, text=True).stdout)['workflow_runs']
            yes = go(rows, int(e['GITHUB_RUN_ID']), title(e.get('CAMPAIGN')), datetime.datetime.now(datetime.timezone.utc))
        except Exception as exc: print('could not ask GitHub (%s): going ahead' % exc, file=sys.stderr)      # a night with no videos is worse than a night made twice
    if not yes: print('::notice::%s already ran tonight: nothing made. Start it with again=yes to make more.' % title(e.get('CAMPAIGN')), file=sys.stderr)
    print('go=' + ('yes' if yes else 'no'))


if __name__ == '__main__': main()
