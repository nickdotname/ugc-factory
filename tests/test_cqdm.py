"""The comment-to-DM worker (cqdm/worker.js) against a pretend Meta, and the word its setup script shares with it."""
import json, shutil, subprocess, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cqdm_setup as S  # noqa: E402

node = pytest.mark.skipif(not shutil.which("node"), reason="no node here")


@node
def test_the_worker():
    r = subprocess.run(["node", "--test", "tests/cqdm_test.mjs"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout[-4000:] + r.stderr[-2000:]


@node
def test_setup_and_worker_make_the_same_handshake_word():
    js = "import('./cqdm/worker.js').then(async m => console.log(await m.verifyToken('abc')))"
    out = subprocess.run(["node", "-e", js], cwd=ROOT, capture_output=True, text=True, timeout=60).stdout.strip()
    assert out == S.verify_token("abc") and len(out) == 40


def test_the_store_is_made_once():
    first, _ = S.upload("x", "https://a", {"IG_TOKEN": "t"}, True); again, _ = S.upload("x", "https://a", {"IG_TOKEN": "t"}, False)
    assert b"new_sqlite_classes" in first and b"new_sqlite_classes" not in again


def test_the_page_is_the_one_in_accounts_yaml():
    yaml = pytest.importorskip("yaml")
    r = json.loads((ROOT / "cqdm" / "rules.json").read_text())
    a = next(a for a in yaml.safe_load((ROOT / "accounts.yaml").read_text())["accounts"] if a["name"] == r["account"])
    assert str(a["channel_id"]) == r["ig_id"] and a["api_key_secret"] == "IG_TOKEN_5"
