import datetime, importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("take_back", Path(__file__).resolve().parents[1] / "scripts" / "take_back.py")
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
NOW = datetime.datetime(2026, 12, 23, 21, tzinfo=datetime.timezone.utc)
HELD = {"a": {"account": "x", "due": "2026-12-24T23:00:00+00:00"}, "old": {"account": "x", "due": "2026-12-23T17:30:00+00:00"}, "ep": {"account": "x", "due": "2026-12-24T01:00:00+00:00"}}


def test_only_the_named_posts():
    assert T.checked("c", ["a"], NOW, HELD, {"ep"}) == {"a": "x"}


@pytest.mark.parametrize("ids", [["a", "nope"], ["old"], ["ep"]])
def test_anything_doubtful_stops_it_all(ids):
    with pytest.raises(SystemExit): T.checked("c", ids, NOW, HELD, {"ep"})
