#!/usr/bin/env python3
"""Take exactly the named posts back from Buffer: python scripts/take_back.py <campaign> <post id> [...]

Only posts that campaigns/<campaign>/backend_queue.json says Buffer still holds for a time to come, never one of the
daily show (studio/show/posts.json). Any id that fails a check stops the run before anything is deleted."""
import datetime, json, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(p, empty):
    with open(os.path.join(REPO, p), encoding="utf-8") as fh: return json.load(fh) if os.path.exists(os.path.join(REPO, p)) else empty


def checked(campaign, ids, now, held, show):
    """The posts to take back, {id: account}; raises SystemExit when one is unknown, due already, or an episode."""
    out = {}
    for i in ids:
        post = held.get(i)
        if not post: raise SystemExit(f"{i}: not among the posts {campaign} has in Buffer")
        if i in show: raise SystemExit(f"{i}: an episode of the show")
        if datetime.datetime.fromisoformat(post["due"].replace("Z", "+00:00")) <= now: raise SystemExit(f"{i}: due already")
        out[i] = post["account"]
    return out


def main(argv):
    campaign, ids = argv[0], [i for a in argv[1:] for i in a.replace(",", " ").split()]
    if not ids: raise SystemExit("no post ids")
    held = _load(f"campaigns/{campaign}/backend_queue.json", {"posts": {}})["posts"]; show = {p["id"] for p in _load("studio/show/posts.json", [])}
    todo = checked(campaign, ids, datetime.datetime.now(datetime.timezone.utc), held, show)
    import yaml
    sys.path.insert(0, REPO)
    from src.logging import get_logger
    from src.publishers.buffer import BufferPublisher
    with open(os.path.join(REPO, "accounts.yaml"), encoding="utf-8") as fh: accounts = {a["name"]: a for a in yaml.safe_load(fh)["accounts"]}
    for i, name in todo.items():
        a = accounts[name]; BufferPublisher(os.environ[a["api_key_secret"]], get_logger(command="take_back"), organization_id=a.get("organization_id")).delete_post(i); print("took back", i, "of", name)


if __name__ == "__main__": main(sys.argv[1:])
