"""Persistence across two real server processes, on the separate test DB."""
import http.cookiejar,json,sys,time,urllib.error,urllib.request
from pathlib import Path

root=Path.cwd()
sys.path.insert(0,str(root/'scripts'))
from local_runtime import local_server
base='http://localhost:8000'
jar=http.cookiejar.CookieJar()
client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

def call(method,path,body=None,expected=200):
    payload=json.dumps(body).encode() if body is not None else None
    request=urllib.request.Request(base+'/api/v1'+path,data=payload,method=method,headers={'Origin':base,'Content-Type':'application/json'})
    with client.open(request) as response:
        assert response.status==expected
        return json.load(response) if expected!=204 else None

with local_server('serve_built.py',8000,arguments=('--test',)):
    user=call('POST','/auth/register',{'email':f'part3-restart-{time.time_ns()}@example.com','password':'Example9!'},201)['user']
    trip=call('POST','/trips',{'title':'Казань','destination':'Казань','start_date':'2027-06-01','end_date':'2027-06-05'},201)['trip']
    path='/trips/'+trip['id']
    event=call('POST',path+'/events',{'title':'Прогулка по улице Баумана','event_date':'2027-06-01','event_time':'10:00','description':'Главная пешеходная улица Казани','location':'ул. Баумана'},201)['event']
    before=call('GET',path)
    cookie=next(c.value for c in jar if c.name=='session')
print('PASS: first server created account, trip, organizer membership and event; stopped')
with local_server('serve_built.py',8000,arguments=('--test',)):
    assert call('GET','/auth/me')['user']==user
    assert call('GET',path)==before
    assert before['trip']==trip and before['events']==[event]
    assert before['members'][0]['user']==user and before['members'][0]['role']=='organizer'
    call('POST','/auth/logout',expected=204)
    request=urllib.request.Request(base+'/api/v1'+path,headers={'Cookie':'session='+cookie})
    try:
        urllib.request.urlopen(request)
        raise AssertionError('Revoked session granted trip access')
    except urllib.error.HTTPError as error:
        assert error.code==401
print('PASS: second server preserved all data/session; logout revoked old token; no cookie/token output')
