"""How many people downloaded our games, for the dashboard: cqdash/apps.json (docs/brain/dashboard.md, 2027-01-01, Dylan).

Apple's daily Sales and Trends report, first downloads only (no updates, no re-downloads), one number a day per app listed
in APPS. Nothing else from the report is kept or printed: it also holds money and every other app on the account, and this
repository is public. Beside it, how many game links the comment DM sent that day (the worker's own counts).
Needs ASC_ISSUER_ID, ASC_KEY_ID, ASC_KEY (the .p8 file's text) and ASC_VENDOR; without them only the DM count is written.
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import io
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable

OUT = Path(__file__).resolve().parents[1] / "cqdash" / "apps.json"
APPS = {"6852200092": {"name": "Clean Up", "url": "https://apps.apple.com/us/app/clean-up-vacuum-simulator/id6852200092", "dm": "sent clean-up"}}
REPORTS = "https://api.appstoreconnect.apple.com/v1/salesReports"
STATUS = "https://prompts.closequarters.vip/status"
FIRST = {"1", "1F", "1T", "F1"}     # first downloads: iPhone, universal, iPad, Mac
BACK = 60                           # days read the first time
LATE = 3                            # the newest days are read again: Apple may still be adding to them


def first_downloads(tsv: str) -> dict[str, int]:
    """{app id: first downloads} in one daily report, for the apps in APPS only."""
    got = {app: 0 for app in APPS}
    for row in csv.DictReader(io.StringIO(tsv), delimiter="\t"):
        app = (row.get("Apple Identifier") or "").strip()
        if app in got and (row.get("Product Type Identifier") or "").strip() in FIRST:
            got[app] += int(float(row.get("Units") or 0))
    return got


def token(env: dict[str, str]) -> str:
    import jwt

    now = int(time.time())
    return jwt.encode({"iss": env["ASC_ISSUER_ID"], "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                      env["ASC_KEY"].replace("\\n", "\n"), algorithm="ES256", headers={"kid": env["ASC_KEY_ID"]})


def report(day: str, env: dict[str, str], key: str) -> str | None:
    """That day's report, or None when Apple has none (not ready yet, or nothing happened)."""
    import requests

    r = requests.get(REPORTS, timeout=60, headers={"Authorization": f"Bearer {key}", "Accept": "application/a-gzip"}, params={
        "filter[frequency]": "DAILY", "filter[reportType]": "SALES", "filter[reportSubType]": "SUMMARY",
        "filter[vendorNumber]": env["ASC_VENDOR"], "filter[reportDate]": day, "filter[version]": "1_0"})
    if r.status_code == 404:
        return None
    if r.status_code != 200:
        raise RuntimeError(f"Apple answered {r.status_code}")      # never its text: it can repeat the vendor number
    return gzip.decompress(r.content).decode("utf-8")


def update(data: dict[str, Any], today: dt.date, read: Callable[[str], str | None] | None, dms: dict[str, Any] | None, now: str) -> dict[str, Any]:
    apps = data.setdefault("apps", {})
    for app, a in APPS.items():
        have = apps.setdefault(app, {"days": {}, "dms": {}})
        have.update(name=a["name"], url=a["url"])
        for day, counts in (dms or {}).items():                     # the worker forgets after 30 days, this file does not
            if a["dm"] in counts:
                have["dms"][day] = counts[a["dm"]]
    if read:
        for back in range(BACK, 0, -1):
            day = (today - dt.timedelta(days=back)).isoformat()
            if back > LATE and all(day in apps[app]["days"] for app in APPS):
                continue
            tsv = read(day)
            if tsv is None and back <= LATE:
                continue                                            # not ready: not a zero
            for app, count in (first_downloads(tsv) if tsv else {app: 0 for app in APPS}).items():
                apps[app]["days"][day] = count
        data["read"] = now
    data["connected"] = bool(read) or bool(data.get("read"))
    return data


def main() -> int:
    import requests

    env = {k: (os.environ.get(k) or "").strip() for k in ("ASC_ISSUER_ID", "ASC_KEY_ID", "ASC_KEY", "ASC_VENDOR")}
    missing = [k for k, v in env.items() if not v]
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    try:
        dms = requests.get(STATUS, timeout=20).json().get("days")
    except (requests.RequestException, ValueError, AttributeError):
        dms = None
    now = dt.datetime.now(dt.timezone.utc)
    failed = ""
    try:
        read = None
        if missing:
            print("not connected to Apple yet, missing: " + ", ".join(missing))
        else:
            key = token(env)
            read = lambda day: report(day, env, key)                # noqa: E731
        update(data, now.date(), read, dms, now.isoformat(timespec="seconds"))
    except Exception as exc:  # noqa: BLE001 - what was read before the failure is kept
        failed = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
        print("Apple's report could not be read: " + failed)
    OUT.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
