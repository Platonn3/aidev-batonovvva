"""Acceptance checks for the ordering component of FR-011, specified in T-002."""

from copy import deepcopy
from itertools import permutations

import pytest

from app.events.route import Event, order_route


@pytest.fixture
def events() -> list[Event]:
    """Full Event payloads: product values from docs/design.md, part 2."""
    return [
        {
            "id": "1",
            "trip_id": "00000000-0000-0000-0000-000000000001",
            "owner_id": "00000000-0000-0000-0000-000000000002",
            "title": "Прогулка по улице Баумана",
            "event_date": "2027-06-01",
            "event_time": "10:00",
            "description": "Главная пешеходная улица Казани",
            "location": "ул. Баумана",
        },
        {
            "id": "2",
            "trip_id": "00000000-0000-0000-0000-000000000001",
            "owner_id": "00000000-0000-0000-0000-000000000002",
            "title": "Музей естественной истории Татарстана",
            "event_date": "2027-06-02",
            "event_time": "14:00",
            "description": "Зал сибирского мамонта",
            "location": "Казанский Кремль",
        },
    ]


def test_full_event_payloads_in_chronological_route(events: list[Event]) -> None:
    """Component acceptance: full API objects survive ordering unchanged."""
    source = [events[1], events[0]]
    before = deepcopy(source)
    result = order_route(source)

    assert result == [events[0], events[1]]
    assert [event["title"] for event in result] == [
        "Прогулка по улице Баумана",
        "Музей естественной истории Татарстана",
    ]
    assert result is not source
    assert result[0] is events[0]
    assert result[1] is events[1]
    assert source == before
    assert source[0] is events[1]
    assert source[1] is events[0]


def test_date_precedes_time_and_id(events: list[Event]) -> None:
    events[0].update(id="10", event_time="14:00")
    events[1].update(id="2", event_time="10:00")
    for source in permutations(events):
        assert [event["id"] for event in order_route(source)] == ["10", "2"]


def test_time_precedes_id(events: list[Event]) -> None:
    events[0].update(id="10", event_date="2027-06-01", event_time="10:00")
    events[1].update(id="2", event_date="2027-06-01", event_time="14:00")
    for source in permutations(events):
        assert [event["id"] for event in order_route(source)] == ["10", "2"]


@pytest.mark.parametrize("larger_id", ["10", "9223372036854775807"])
@pytest.mark.parametrize("reverse", [False, True])
def test_equal_date_and_time_use_numeric_id(
    events: list[Event], larger_id: str, reverse: bool
) -> None:
    events[0].update(id=larger_id)
    events[1].update(id="2", event_date="2027-06-01", event_time="10:00")
    source = list(reversed(events)) if reverse else events
    assert [event["id"] for event in order_route(source)] == ["2", larger_id]


def test_empty_returns_new_list() -> None:
    source: list[Event] = []
    result = order_route(source)
    assert result == []
    assert result is not source


def test_single_event_keeps_optional_location_and_payload(events: list[Event]) -> None:
    events[0]["location"] = None
    source = [events[0]]
    before = deepcopy(source)
    result = order_route(source)
    assert result == before
    assert result is not source
    assert result[0] is events[0]
    assert source == before


def test_one_pass_generator(events: list[Event]) -> None:
    consumed: list[str] = []

    def generate():
        for event in reversed(events):
            consumed.append(event["id"])
            yield event

    source = generate()
    assert order_route(source) == events
    assert consumed == ["2", "1"]
    assert list(source) == []
