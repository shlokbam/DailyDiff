"""
Tests for edition naming: editions are named by the IST date, only Mon/Wed/Fri (IST)
are edition days, and EDITION_DATE overrides both.
"""

import os
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

import run_agent
from run_agent import resolve_edition_date


def _utc(y, m, d, hh, mm):
    return datetime(y, m, d, hh, mm, tzinfo=timezone.utc)


def test_wednesday_morning_ist_is_wednesday_edition():
    assert resolve_edition_date(_utc(2026, 12, 9, 3, 30), None) == "2026-12-09"


def test_ist_midnight_boundary():
    assert resolve_edition_date(_utc(2026, 12, 9, 18, 29), None) == "2026-12-09"  # Wed 23:59 IST
    assert resolve_edition_date(_utc(2026, 12, 9, 18, 31), None) is None  # Thu 00:01 IST


def test_non_edition_days_return_none():
    assert resolve_edition_date(_utc(2026, 12, 8, 5, 0), None) is None  # Tuesday
    assert resolve_edition_date(_utc(2026, 12, 12, 5, 0), None) is None  # Saturday


def test_override_skips_weekday_check():
    assert resolve_edition_date(_utc(2026, 12, 8, 5, 0), "2026-12-08") == "2026-12-08"


def test_empty_override_is_ignored():
    assert resolve_edition_date(_utc(2026, 12, 8, 5, 0), "") is None
    assert resolve_edition_date(_utc(2026, 12, 9, 5, 0), "") == "2026-12-09"


def test_malformed_override_raises():
    with pytest.raises(ValueError):
        resolve_edition_date(_utc(2026, 12, 9, 5, 0), "2026-12-32")
    with pytest.raises(ValueError):
        resolve_edition_date(_utc(2026, 12, 9, 5, 0), "tomorrow")


class _FixedDatetime(datetime):
    """datetime whose now() is pinned to Tuesday 2026-12-08 05:00 UTC."""
    @classmethod
    def now(cls, tz=None):
        return _utc(2026, 12, 8, 5, 0).astimezone(tz) if tz else _utc(2026, 12, 8, 5, 0)


def test_main_on_non_edition_day_does_nothing(tmp_path):
    with patch.dict(os.environ, {"EDITION_DATE": ""}), \
         patch("run_agent.datetime", _FixedDatetime), \
         patch("run_agent.DATA_DIR", tmp_path), \
         patch("run_agent.init_db") as init_db, \
         patch("run_agent.create_agent_graph") as factory:
        run_agent.main()
    init_db.assert_not_called()
    factory.assert_not_called()
    assert list(tmp_path.iterdir()) == []


def test_main_with_malformed_override_fails_before_work(tmp_path):
    with patch.dict(os.environ, {"EDITION_DATE": "tomorrow"}), \
         patch("run_agent.DATA_DIR", tmp_path), \
         patch("run_agent.init_db") as init_db:
        with pytest.raises(ValueError):
            run_agent.main()
    init_db.assert_not_called()


def test_override_is_normalised_to_zero_padded_date():
    """A hand-typed '2026-12-9' must name the same edition as '2026-12-09', or a re-run publishes a duplicate."""
    assert resolve_edition_date(_utc(2026, 12, 11, 5, 0), "2026-12-9") == "2026-12-09"
    assert resolve_edition_date(_utc(2026, 12, 11, 5, 0), "2026-1-09") == "2026-01-09"
