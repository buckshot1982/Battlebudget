import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app  # noqa: E402
from config import TestConfig  # noqa: E402


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.test_client() as c:
        yield c
