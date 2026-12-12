"""Validate strict JSON shapes before database writes (ADR-004)."""

import re
from datetime import date

from .date_validation import InvalidTripDateRange, validate_trip_dates
from .errors import TripError

TRIP_FIELDS = {"title", "start_date", "end_date", "destination"}


def stored_text(value):
    """PostgreSQL UTF-8 text cannot represent NUL or unpaired surrogates."""
    if not isinstance(value, str) or "\0" in value:
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def object_fields(payload, allowed, partial=False):
    if not isinstance(payload, dict):
        raise TripError("validation_failed")
    errors = {key: "Проверьте поля" for key in payload.keys() - allowed}
    if not partial:
        errors.update({key: "Проверьте поля" for key in allowed - payload.keys()})
    if errors or (partial and not payload):
        raise TripError("validation_failed", errors)
    return payload


def trip_payload(payload, current=None):
    object_fields(payload, TRIP_FIELDS, partial=current is not None)
    values = {**(current or {}), **payload}
    errors = {}
    for field in ["title", "destination"]:
        if not stored_text(values[field]) or not values[field].strip():
            errors[field] = "Проверьте поля"
    dates = {}
    for field in ["start_date", "end_date"]:
        value = values[field]
        try:
            if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                raise ValueError
            dates[field] = date.fromisoformat(value)
        except ValueError:
            errors[field] = "Проверьте поля"
    if not errors:
        try:
            validate_trip_dates(dates["start_date"], dates["end_date"])
        except InvalidTripDateRange:
            errors["end_date"] = "Дата окончания должна быть позже даты начала"
    if errors:
        raise TripError("validation_failed", errors)
    return {key: values[key] for key in TRIP_FIELDS}


EVENT_FIELDS = {"title", "event_date", "event_time", "description", "location"}


def event_payload(payload, current=None):
    if not isinstance(payload, dict):
        raise TripError("validation_failed")
    if payload.keys() - EVENT_FIELDS or (current is not None and not payload):
        raise TripError(
            "validation_failed", {k: "Проверьте поля" for k in payload.keys() - EVENT_FIELDS}
        )
    values = {**(current or {}), **payload}
    errors = {}
    if not stored_text(values.get("title")) or not values["title"].strip():
        errors["title"] = "Укажите название мероприятия"
    try:
        value = values.get("event_date")
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError
        date.fromisoformat(value)
    except ValueError:
        errors["event_date"] = "Укажите дату мероприятия"
    if not isinstance(values.get("event_time"), str) or not re.fullmatch(
        r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", values["event_time"]
    ):
        errors["event_time"] = "Проверьте поля"
    if not stored_text(values.get("description")):
        errors["description"] = "Проверьте поля"
    if values.get("location") is not None and not stored_text(values["location"]):
        errors["location"] = "Проверьте поля"
    if errors:
        raise TripError("validation_failed", errors)
    return {key: values.get(key) for key in EVENT_FIELDS}
