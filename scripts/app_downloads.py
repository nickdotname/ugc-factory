"""How many people downloaded our game, for the dashboard: cqdash/apps.json (docs/brain/dashboard.md, 2027-01-01, Dylan).

Clean Up's own private repository (djc8582/last-crumb, `downloads.yml`) asks Apple with its own key and hands the DM worker one number
a day; this reads them from the worker's /status, beside how many game links the comment DM sent. No key and no money here.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

OUT = Path(__file__).resolve().parents[1] / "cqdash" / "apps.json"
APPS = {"6852200092": {"name": "Clean Up", "url": "https://apps.apple.com/us/app/clean-up-vacuum-simulator/id6852200092", "dm": "sent clean-up"}}
STATUS = "https://prompts.closequarters.vip/status"


def update(data: dict[str, Any], status: dict[str, Any], now: str) -> dict[str, Any]:
    """What the worker knows now over what the file had: the worker forgets its counts after 30 days, this file does not."""
    for app, a in APPS.items():
        have = data.setdefault("apps", {}).setdefault(app, {"days": {}, "dms": {}})
        have.update(name=a["name"], url=a["url"])
        have["days"].update(status.get("downloads") or {})
        have["dms"].update({day: n[a["dm"]] for day, n in (status.get("days") or {}).items() if a["dm"] in n})
        data["connected"] = bool(have["days"])
    data["read"] = now
    return data


def main() -> int:
    import requests

    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    status = requests.get(STATUS, timeout=20).json()
    update(data, status, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    OUT.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
