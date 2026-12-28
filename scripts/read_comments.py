"""Read the comments under our own posts, through Instagram's API: what people said, never who. For the shows whose next episode
is the top comment. Usage: python scripts/read_comments.py <media id> [...]"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'studio'))
import replies as R  # noqa: E402


def main(ids):
    pages = R.page_tokens()
    tokens = list(pages.values()) + [os.environ[k] for k in sorted(os.environ) if k.startswith('IG_TOKEN') and os.environ[k]]
    for mid in ids:
        got = None
        for t in tokens:
            try:
                got = R.graph_all('%s/comments' % mid, t, most=200, fields='text,like_count,username', limit=50)
                break
            except Exception:  # not this page's token
                continue
        print('\n== %s: %s' % (mid, 'could not be read' if got is None else '%d comments' % len(got)))
        for c in sorted(got or [], key=lambda c: -int(c.get('like_count') or 0)):
            print('  %3d likes  %s%s' % (int(c.get('like_count') or 0), '[ours] ' if c.get('username') in R.OURS else '', json.dumps(c.get('text') or '', ensure_ascii=False)))


if __name__ == '__main__':
    main([a for a in sys.argv[1:] if a.isdigit()])
