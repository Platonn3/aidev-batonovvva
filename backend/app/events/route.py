"""Ordering for already validated API events belonging to one trip."""

from collections.abc import Iterable
from typing import TypedDict


class Event(TypedDict):
    """Existing Event JSON shape; IDs and local dates/times stay strings."""

    id: str
    trip_id: str
    owner_id: str
    title: str
    event_date: str
    event_time: str
    description: str
    location: str | None


def order_route(events: Iterable[Event]) -> list[Event]:
    """Return the same events ordered by date, time and numeric ID.

    Caller validates data, selects one trip and checks membership first.
    """
    return sorted(
        events,
        key=lambda event: (
            event["event_date"],
            event["event_time"],
            int(event["id"]),
        ),
    )
