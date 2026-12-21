"""One caption line belongs to one account and rests 30 days on it; a post never waits for one (src/cli.py)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from src import cli
from src.models import History, HistoryEntry
from src.ports import SeededRng
from tests.test_same_subject import _log

NOW = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)
CONFIG = """slug: {slug}
timezone: America/New_York
creatives: [{{name: talk, title: Talk, assets_release: assets-{slug}-talk}}]
composition: {{bodies_per_video: 0}}
buffer: {{api_key_secret: BUFFER_API_KEY, channel_id: x}}
notify: {{webhook_secret: DISCORD_WEBHOOK}}
posting: {{paused: {paused}}}
"""


@pytest.fixture()
def campaigns(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "CAMPAIGNS_DIR", tmp_path)

    def make(slug, bank="", posted=(), paused="false"):
        (tmp_path / slug / "captions").mkdir(parents=True)
        (tmp_path / slug / "config.yaml").write_text(CONFIG.format(slug=slug, paused=paused), encoding="utf-8")
        (tmp_path / slug / "captions.txt").write_text(bank, encoding="utf-8")
        (tmp_path / slug / "history.json").write_text(History(entries=[
            HistoryEntry(tuple_hash=str(k), timestamp=when, item_id=str(k), hook="h", bodies=(), music=None, caption=text,
                         creative="talk") for k, (text, when) in enumerate(posted)]).model_dump_json(), encoding="utf-8")
    return make


def test_a_line_another_page_posted_this_month_is_off_limits(campaigns) -> None:
    campaigns("one", "mine\n---\nshared line")
    campaigns("two", "", [("Shared line\n#tag", NOW - timedelta(days=12)), ("old line", NOW - timedelta(days=40))])
    said = cli._said_elsewhere("one", NOW)
    assert "shared line" in said and "old line" not in said


def test_a_line_in_two_banks_has_exactly_one_owner(campaigns) -> None:
    bank = "\n---\n".join(f"line {k}" for k in range(12)) + "\n---\n{name} by us"
    campaigns("one", bank)
    campaigns("two", bank)
    a, b = cli._said_elsewhere("one", NOW), cli._said_elsewhere("two", NOW)
    assert a and b and not a & b and a | b == {f"line {k}" for k in range(12)}


def test_a_paused_page_owns_nothing_in_the_banks(campaigns) -> None:
    campaigns("one", "line 1\n---\nline 2")
    campaigns("two", "line 1\n---\nline 2", paused="true")
    assert cli._said_elsewhere("one", NOW) == set()


def _pick(bodies, said, elsewhere=()):
    log, out = _log()
    return {cli._fresh_caption(bodies, said, elsewhere, NOW, SeededRng(k), log, "captions.txt") for k in range(20)}, out.getvalue()


def test_a_rested_line_of_our_own_comes_first() -> None:
    said = {"a": NOW - timedelta(days=2), "b": NOW - timedelta(days=31)}
    got, log = _pick(["A\n🎧 Talk", "b\n🎧 Talk", "c\n🎧 Talk"], said, {"c"})
    assert got == {"b\n🎧 Talk"} and "caption_bank_dry" not in log


def test_a_dry_bank_gives_the_line_unused_longest_and_never_fails() -> None:
    said = {k: NOW - timedelta(days=d) for k, d in (("a", 2), ("b", 20), ("c", 9), ("d", 5))}
    got, log = _pick(["a", "b", "c", "d"], said)
    assert got == {"b"} and "caption_bank_dry" in log
    got, _ = _pick(["a", "b"], said, {"a", "b"})                        # nothing of our own left at all
    assert got == {"b"}
