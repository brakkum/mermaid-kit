import stat
from pathlib import Path

import pytest

FAKE = Path(__file__).with_name("fake_mmdc.py")


@pytest.fixture
def fake_mmdc(monkeypatch):
    """Point the kit at the stand-in renderer."""
    FAKE.chmod(FAKE.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("MMDC", str(FAKE))
    return FAKE
