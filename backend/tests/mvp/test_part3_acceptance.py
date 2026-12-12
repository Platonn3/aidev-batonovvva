"""Independent-review gaps: every PATCH field, Origin, and held row lock."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

TRIP = {"title": "Казань", "destination": "Казань", "start_date": "2027-06-01", "end_date": "2027-06-05"}
EVENT = {"title": "Прогулка по улице Баумана", "event_date": "2027-06-01", "event_time": "10:00", "description": "Главная пешеходная улица Казани", "location": "ул. Баумана"}


@pytest.fixture
def shared(client, app):
    trip = client.post('/api/v1/trips', json=TRIP).json()['trip']
    base = '/api/v1/trips/' + trip['id']
    event = client.post(base + '/events', json=EVENT).json()['event']
    token = client.post(base + '/invitations').json()['url'].split('/')[-1]
    member = TestClient(app, base_url='https://testserver', headers={'Origin': 'https://testserver'})
    assert member.post('/api/v1/auth/register', json={'email':'boris@example.com','password':'Example9!'}).status_code == 201
    assert member.post('/api/v1/invitations/' + token + '/join').status_code == 200
    return trip, event, member


def test_trip_patch_every_field_persists_for_both_members(client, shared, engine):
    trip, _, member = shared
    base = '/api/v1/trips/' + trip['id']
    changes = {'title':'Казань, 01.06–05.06', 'destination':'Казанский Кремль', 'start_date':'2027-06-02', 'end_date':'2027-06-06'}
    expected = {**trip, **changes}
    response = client.patch(base, json=changes)
    assert response.status_code == 200
    assert response.json()['trip'] == expected
    for reader in [client, member]:
        assert reader.get(base).json()['trip'] == expected
        assert reader.get('/api/v1/trips').json()['items'] == [expected]
    with engine.connect() as conn:
        row = conn.execute(text('SELECT * FROM trips WHERE id=:id'), {'id':trip['id']}).mappings().one()
        assert {key:str(row[key]) for key in expected} == expected


def test_event_patch_every_field_and_clear_optional_values(client, shared, engine):
    trip, event, member = shared
    base = '/api/v1/trips/' + trip['id']
    path = base + '/events/' + event['id']
    changes = {'title':'Музей естественной истории Татарстана', 'description':'Зал сибирского мамонта', 'location':'Казанский Кремль', 'event_date':'2027-06-02', 'event_time':'14:00'}
    expected = {**event, **changes}
    response = client.patch(path, json=changes)
    assert response.status_code == 200 and response.json()['event'] == expected
    for reader in [client, member]:
        assert reader.get(base).json()['events'] == [expected]
        assert reader.get(base + '/events').json()['items'] == [expected]
    response = client.patch(path, json={'location':None, 'description':''})
    expected = {**expected, 'location':None, 'description':''}
    assert response.status_code == 200 and response.json()['event'] == expected
    for reader in [client, member]:
        assert reader.get(base).json()['events'] == [expected]
    with engine.connect() as conn:
        row = conn.execute(text('SELECT title,description,location FROM events WHERE trip_id=:trip AND id=:id'), {'trip':trip['id'],'id':int(event['id'])}).one()
        assert tuple(row) == (expected['title'], '', None)


@pytest.mark.parametrize('origin', [None, 'https://other.example'])
@pytest.mark.parametrize('method,kind', [('PATCH','trip'),('DELETE','trip'),('PATCH','event'),('DELETE','event')])
def test_s6_wrong_or_missing_origin_has_no_writes(client, shared, engine, origin, method, kind):
    trip, event, _ = shared
    path = '/api/v1/trips/' + trip['id']
    if kind == 'event':
        path += '/events/' + event['id']
    def snapshot():
        with engine.connect() as conn:
            return {table:conn.execute(text('SELECT * FROM ' + table + ' ORDER BY 1,2')).all() for table in ['users','sessions','trips','memberships','events','invitations']}
    before = snapshot()
    client.headers.pop('Origin', None)
    headers = {} if origin is None else {'Origin':origin}
    kwargs = {'json':{'title':'Музей естественной истории Татарстана'}} if method == 'PATCH' else {}
    response = client.request(method, path, headers=headers, **kwargs)
    assert response.status_code == 403 and response.json()['error']['code'] == 'csrf_failed'
    assert snapshot() == before


def test_add_event_holds_trip_row_lock_during_counter_allocation(client, app, engine, monkeypatch):
    trip = client.post('/api/v1/trips', json=TRIP).json()['trip']
    base = '/api/v1/trips/' + trip['id'] + '/events'
    reached, release = Event(), Event()
    original = app.state.trips.events.create
    def held_create(*args):
        reached.set()
        assert release.wait(5), 'test did not release allocation stage'
        return original(*args)
    monkeypatch.setattr(app.state.trips.events, 'create', held_create)
    with ThreadPoolExecutor(max_workers=1) as pool:
        request = pool.submit(client.post, base, json=EVENT)
        try:
            assert reached.wait(3), 'request did not reach allocation stage'
            with pytest.raises(OperationalError) as caught:
                with engine.begin() as conn:
                    conn.execute(text('SELECT id FROM trips WHERE id=:id FOR UPDATE NOWAIT'), {'id':trip['id']})
            assert caught.value.orig.sqlstate == '55P03'
        finally:
            release.set()
            response = request.result(timeout=5)
    assert response.status_code == 201 and response.json()['event']['id'] == '1'
    monkeypatch.setattr(app.state.trips.events, 'create', original)
    assert client.post(base, json=EVENT).json()['event']['id'] == '2'
