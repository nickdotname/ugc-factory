"""scripts/preflight_scope.py: a pull request checks only the campaigns it can have changed (2026-12-09, the job
token's hourly allowance was spent by three full checks and the art fetch was refused)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from preflight_scope import scope

ALL = ["ascii_art", "clubs", "museum_zoom", "nostalgia"]


def test_a_renderer_or_a_note_checks_no_campaign():
    assert scope(["studio/art.py", "docs/brain/log.md", "tests/test_art_adopt.py"], ALL) == []


def test_a_campaign_file_checks_that_campaign():
    assert scope(["campaigns/museum_zoom/config.yaml", "campaigns/nostalgia/captions/dream.txt", "studio/nightly.yaml"], ALL) == ["museum_zoom", "nostalgia"]


def test_anything_the_check_runs_on_checks_them_all():
    for f in ("src/cli.py", "accounts.yaml", "requirements.txt", ".github/workflows/preflight.yml", "campaigns/_shared/x.yaml", "campaigns/README.md"):
        assert scope(["studio/art.py", f], ALL) == ALL, f


def test_an_unknown_diff_checks_them_all():
    assert scope([], ALL) == ALL
    assert scope(["__all__"], ALL) == ALL


def test_a_campaign_that_was_deleted_is_not_asked_for():
    assert scope(["campaigns/gone/config.yaml"], ALL) == []
