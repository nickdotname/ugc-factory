"""On-screen line banks that do not repeat themselves (2026-12-19).

    import linebank
    lines = linebank.load(path)                       # {'*': [...], 'scoop': [...]}: `key: line`, or a bare line for every key
    line = linebank.fresh(lines['*'] + lines.get('scoop', []), 'petri_dish', 'question', rng)

A renderer is one process per video and keeps no state, but every video nightly makes is written into its campaign's
recipes.json (`nightly` entries: date, plan). fresh() reads which lines (plan[field]) that campaign has put on screen in
the last DAYS days and draws from the ones it has not. When every line has been shown inside the window (a bank smaller
than the page's volume), it draws from the quarter shown longest ago, so the gap between two uses of a line is as long
as the bank allows. Two videos rendered side by side on the same night cannot see each other, so they can draw the same
line; the bigger the bank, the rarer.
"""
import datetime, json, os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = 60


def _rd(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def load(path):
    """`key: line` for one key (a scene, a disturbance), a bare line for every key ('*'). '#' starts a comment."""
    out = {}
    if os.path.exists(path):
        for raw in _rd(path).splitlines():
            s = raw.strip()
            if not s or s.startswith('#'): continue
            head = s.split(' ')[0]
            key, txt = (s.partition(':')[0], s.partition(':')[2]) if head.endswith(':') else ('*', s)
            out.setdefault(key.strip(), []).append(txt.strip())
    return out


def shown(campaign, field, today=None, recipes=None):
    """{line: the last date it was on screen} from the campaign's recipes.json (plan[field] of each nightly entry)."""
    if recipes is None:
        try:
            with open(os.path.join(REPO, 'campaigns', campaign, 'recipes.json')) as fh: recipes = json.load(fh)
        except (OSError, ValueError):
            recipes = {}
    out = {}
    for e in (recipes.get('nightly') or []) if isinstance(recipes, dict) else []:
        line = (e.get('plan') or {}).get(field) if isinstance(e, dict) else None
        if not line: continue
        d = str(e.get('date') or '')
        if d > out.get(line, ''): out[line] = d
    return out


def fresh(options, campaign, field, rng, today=None, recipes=None, days=DAYS):
    """One of options the campaign has not shown in the last `days` days; if there is none, one of those shown longest ago."""
    options = list(dict.fromkeys(options))
    if not options: return ''
    pick = rng.choice(options)                          # the dice are rolled either way
    last = shown(campaign, field, recipes=recipes)
    today = today or datetime.date.today()
    floor = (today - datetime.timedelta(days=days)).isoformat()
    free = [o for o in options if last.get(o, '') < floor]
    if pick in free: return pick
    if free: return free[rng.randrange(len(free))]
    old = sorted(options, key=lambda o: last.get(o, ''))
    return old[rng.randrange(max(1, len(old) // 4))]
