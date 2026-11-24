"""Checks for the date-order portion of FR-003."""

from datetime import date

import pytest

from app.trips.date_validation import InvalidTripDateRange, validate_trip_dates


@pytest.mark.parametrize(
    ("start_date", "end_date"),
    [
        (date(2027, 6, 1), date(2027, 6, 5)),
        (date(2027, 6, 1), date(2027, 6, 1)),
        (date(2027, 12, 31), date(2028, 1, 1)),
    ],
    ids=["normal", "same-day", "year-boundary"],
)
def test_valid_trip_dates_return_none(start_date: date, end_date: date) -> None:
    assert validate_trip_dates(start_date, end_date) is None


def test_end_before_start_raises_value_error_subclass() -> None:
    assert issubclass(InvalidTripDateRange, ValueError)
    with pytest.raises(InvalidTripDateRange):
        validate_trip_dates(date(2027, 6, 1), date(2027, 5, 1))
