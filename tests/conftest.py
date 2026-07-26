"""Shared pytest fixtures for Foodie tests."""

from __future__ import annotations

import pytest

from foodie.db import session as db_session


@pytest.fixture(autouse=True)
def fresh_database():
    """Point the app at a throwaway in-memory database for each test."""

    db_session.configure_engine("sqlite:///:memory:")
    yield
