"""The connect page names the account of a token that belongs to a business portfolio (2026-12-30)."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
JS = """
import { whoIs } from './worker.mjs'; import assert from 'node:assert/strict';
const A = '17841452655545194', yaml = '\\n  - name: ascii_ig\\n    handle: "ascii.terminal.dreams"\\n    channel_id: "' + A + '"\\n';
let open = true;
globalThis.fetch = async (u) => {
  u = String(u); const say = (b, ok = true) => ({ ok, status: ok ? 200 : 400, json: async () => b, text: async () => b });
  if (u.includes('accounts.yaml')) return say(yaml);
  if (u.includes('/' + A + '?')) return open ? say({ id: A, username: 'ascii.terminal.dreams' }) : say({}, false);
  if (u.includes('facebook.com') && u.includes('/me?')) return say({ id: '1', name: 'system user' });
  return say({}, false);
};
assert.deepEqual(await whoIs('t', 'ascii.terminal.dreams', {}), { ig_id: A, username: 'ascii.terminal.dreams', host: 'facebook-business' });
assert.equal(await whoIs('t', 'somebody.else', {}), null); assert.equal(await whoIs('t', '', {}), null);
open = false; assert.equal(await whoIs('t', 'ascii.terminal.dreams', {}), null);
"""


def test_a_portfolio_token_is_matched_to_the_account_of_the_link(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("no node")
    (tmp_path / "worker.mjs").write_text((ROOT / "cqconnect" / "worker.js").read_text())
    (tmp_path / "t.mjs").write_text(JS)
    out = subprocess.run([node, "t.mjs"], cwd=tmp_path, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
