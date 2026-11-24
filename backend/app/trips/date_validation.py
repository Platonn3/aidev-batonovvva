"""Validation of trip date ranges."""

from datetime import date


class InvalidTripDateRange(ValueError):
    """The trip ends before it starts."""


def validate_trip_dates(start_date: date, end_date: date) -> None:
    """Validate the order of the trip dates."""
    if end_date < start_date:
        raise InvalidTripDateRange
