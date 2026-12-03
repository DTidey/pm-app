"""SQLAlchemy 2.1 runtime checks -- packet 004-dependency-lines (AC2, AC3).

SQLAlchemy 2.1 installs greenlet only through the `asyncio` extra. The pytest configuration
turns SQLAlchemy deprecation warnings into errors.
"""

from __future__ import annotations

import importlib.metadata
import warnings

import pytest
from sqlalchemy.exc import SADeprecationWarning, SAPendingDeprecationWarning


# AC2: SQLAlchemy 2.1 asks for greenlet only through the asyncio extra, and it is installed
def test_greenlet_installed_for_asyncio_extension() -> None:
    assert importlib.metadata.version("sqlalchemy").startswith("2.1.")
    requires = importlib.metadata.requires("sqlalchemy") or []
    assert [r for r in requires if r.startswith("greenlet")] == ['greenlet>=1; extra == "asyncio"']
    assert importlib.metadata.version("greenlet")


# AC3: a SQLAlchemy deprecation or pending deprecation fails the test that triggers it
@pytest.mark.parametrize("category", [SADeprecationWarning, SAPendingDeprecationWarning])
def test_sqlalchemy_deprecation_warnings_are_errors(category: type[Warning]) -> None:
    with pytest.raises(category):
        warnings.warn("deprecated in SQLAlchemy", category, stacklevel=1)
