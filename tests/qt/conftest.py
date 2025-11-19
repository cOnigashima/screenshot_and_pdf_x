"""Common fixtures for Qt GUI tests.

pytest-qt automatically provides:
- qtbot: for widget testing, event handling, signal waiting
- qapp: QApplication instance (auto-managed)
"""

import pytest


@pytest.fixture(scope="session")
def qapp_args():
    """Override QApplication arguments for headless testing."""
    return []
