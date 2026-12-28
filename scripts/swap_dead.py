"""Give a dropped format's booked slots back, so the top-up right after fills them with what works (Dylan, 2026-12-27: "Why aren't all the
accounts booking optimized content every day?"). Posts are booked a day or two ahead: when a style goes to `per_night: 0` or is paused, its
booked posts went out all the same (10 of retro.vibes.arcade's 13 on 12-27 were formats dropped that morning).

    python scripts/swap_dead.py CAMPAIGN [--dry]

Only posts of the nightly styles, only from two hours ahead, soonest first, and never more than there are finished videos of a live style waiting
to take the slots: a page does not go quiet for it. Films booked by hand have no style and are never touched."""
import glob, json, os, sys
from datetime import datetime, timedelta, timezone
import yaml

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WHY = 'its format was dropped after it was booked; the slot goes to a live one'


def swaps(campaign, targets, posts, now):
    """The ids to cancel, soonest first."""
    mine = [t for t in targets if t.get('campaign') == campaign]; known = {t['style'] for t in mine}
    live = {t['style'] for t in mine if int(t.get('per_night') or 0) > 0 and not t.get('paused')}
    ours = [p for p in posts if p.get('campaign') == campaign and p.get('style') in known]
    stock = sum(p['status'] == 'pending' and p['style'] in live for p in ours)
    due = lambda p: datetime.fromisoformat(p['due'].replace('Z', '+00:00'))
    dead = sorted((p for p in ours if p['status'] == 'queued' and p['style'] not in live and p.get('due') and due(p) > now + timedelta(hours=2)), key=due)
    return [p['id'] for p in dead[:stock]]


def main():
    c = sys.argv[1]
    with open(os.path.join(HERE, 'studio', 'nightly.yaml'), encoding='utf-8') as fh: T = yaml.safe_load(fh)['targets']
    with open(os.path.join(HERE, 'cqdash', 'data.json'), encoding='utf-8') as fh: P = json.load(fh)['posts']
    for i in swaps(c, T, P, datetime.now(timezone.utc)):
        for f in glob.glob(os.path.join(HERE, 'outbox', i + '*.json')):
            with open(f, encoding='utf-8') as fh: item = json.load(fh)
            if item.get('status') != 'queued': continue
            print('swap', c, i, item.get('scheduled_for'))
            if '--dry' in sys.argv: continue
            item.update(status='cancelled', error=WHY)
            with open(f, 'w', encoding='utf-8') as fh: json.dump(item, fh, ensure_ascii=False, indent=2, sort_keys=True); fh.write('\n')


if __name__ == '__main__': main()
