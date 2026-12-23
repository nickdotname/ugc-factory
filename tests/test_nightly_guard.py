"""Importing studio/nightly.py must not start the night (2026-12-23: it did, twice, by mistake)."""
import os, subprocess, sys
import pytest
STUDIO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio')


def test_importing_the_night_does_not_run_it():
    pytest.importorskip('yaml')
    r = subprocess.run([sys.executable, '-c', 'import nightly'], cwd=STUDIO, capture_output=True, text=True, timeout=60)
    assert r.returncode != 0 and 'runs the whole night' in r.stderr
