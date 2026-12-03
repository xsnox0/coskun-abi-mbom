import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mbom import db  # noqa: E402


@pytest.fixture
def conn(tmp_path):
    c = db.init(str(tmp_path / "test.db"))
    yield c
    c.close()


@pytest.fixture
def root():
    return ROOT
