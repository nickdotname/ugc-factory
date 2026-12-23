"""The campaigns a workflow's matrix should start a job for, as JSON.

    python scripts/campaigns.py [--only SLUG] [--live]

--only  a run dispatched for one campaign starts that job alone. It used to start all 40, each installing ffmpeg and
        then skipping its work: on 2026-12-20 two such runs went red on a page nobody had asked for.
--live  leave out paused campaigns (posting.paused): they render and book nothing. Not for metrics: a paused page's
        old posts still have numbers.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def slugs(root: Path, only: str = "", live: bool = False) -> list[str]:
    out = sorted(p.name for p in (root / "campaigns").iterdir() if p.is_dir() and not p.name.startswith("_"))
    if only:
        if only not in out:
            raise SystemExit(f"::error::no campaign {only!r}")
        return [only]
    if not live:
        return out

    def paused(slug: str) -> bool:
        try:
            config = yaml.safe_load((root / "campaigns" / slug / "config.yaml").read_text(encoding="utf-8")) or {}
            return bool((config.get("posting") or {}).get("paused"))
        except (OSError, yaml.YAMLError, AttributeError):
            return False                     # let its own job fail and say why
    return [s for s in out if not paused(s)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=""); ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    found = slugs(ROOT, a.only.strip(), a.live)
    print("found:", " ".join(found), file=sys.stderr)
    print("campaigns=" + json.dumps(found))
