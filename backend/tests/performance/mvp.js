// Approved before implementation: lab/lab10/t015-load-profile.md, 0869e16.
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Counter, Trend } from 'k6/metrics';

const operations = ['register', 'login', 'me', 'logout', 'trip_list', 'trip_create',
  'trip_detail', 'trip_patch', 'trip_delete', 'members', 'event_list',
  'event_create', 'event_patch', 'event_delete', 'invite_create', 'preview', 'join'];
const latency = Object.fromEntries(operations.map(n => [n, new Trend(`${n}_latency`, true)]));
const counts = Object.fromEntries(operations.map(n => [n, new Counter(`${n}_requests`)]));
const errors = new Counter('mvp_errors');
const cycles = new Counter('complete_cycles');
const duration = Number(__ENV.WINDOW_SECONDS || 300);
const base = __ENV.BASE_URL || 'https://host.docker.internal:8443';
const prefix = __ENV.RUN_PREFIX;
if (!prefix) throw new Error('RUN_PREFIX is required');
const end = 'window-ended';
const failed = 'contract-failed';
export const options = {
  scenarios: { mvp: { executor: 'constant-vus', vus: Number(__ENV.VUS || 50),
    duration: `${duration}s`, gracefulStop: '30s' } },
  insecureSkipTLSVerify: true,
  thresholds: __ENV.PHASE === 'warmup' ? { mvp_errors: ['count==0'] } : {
    http_req_duration: ['p(95)<=500'], mvp_errors: ['count==0'],
  },
};
export function setup() { return { deadline: Date.now() + duration * 1000 }; }
export default function(data) {
  const organizer = new http.CookieJar();
  const participant = new http.CookieJar();
  const guest = new http.CookieJar();
  const pair = role => ({ email: `${prefix}-${__VU}-${__ITER}-${role}@example.com`, password: 'Example9!' });
  const opair = pair('organizer'), ppair = pair('participant');
  function call(name, jar, method, path, body, status, predicate = () => true) {
    if (Date.now() >= data.deadline) throw end;
    const response = http.request(method, `${base}/api/v1${path}`,
      body === null ? null : JSON.stringify(body), {
        jar, headers: { Origin: 'https://localhost:8443', 'Content-Type': 'application/json' },
        tags: { name }, timeout: '10s',
        // Expected 404s are verified below and retained in latency statistics.
        responseCallback: http.expectedStatuses(status),
      });
    latency[name].add(response.timings.duration);
    counts[name].add(1);
    let json = null;
    try { if (status !== 204) json = response.json(); } catch (_) { /* checked below */ }
    const valid = check(response, { [`${name}: status and contract`]: r => {
      try { return r.status === status && (status === 204 ? !r.body : json !== null && predicate(json)); }
      catch (_) { return false; }
    }});
    errors.add(valid ? 0 : 1);
    if (!valid) throw failed;
    return json;
  }
  try {
    const ou = call('register', organizer, 'POST', '/auth/register', opair, 201,
      j => j.user.email === opair.email && typeof j.user.id === 'string').user;
    const same = user => j => j.user.id === user.id && j.user.email === user.email;
    call('me', organizer, 'GET', '/auth/me', null, 200, same(ou));
    const tripInput = { title: 'Казань', destination: 'Казань', start_date: '2027-06-01', end_date: '2027-06-05' };
    const trip = call('trip_create', organizer, 'POST', '/trips', tripInput, 201,
      j => j.trip.organizer_id === ou.id && Object.keys(tripInput).every(k => j.trip[k] === tripInput[k])).trip;
    const path = `/trips/${trip.id}`;
    const eventInput = { title: 'Прогулка по улице Баумана', event_date: '2027-06-01',
      event_time: '10:00', description: 'Главная пешеходная улица Казани', location: 'ул. Баумана' };
    const validEvent = owner => j => j.event.owner_id === owner && j.event.trip_id === trip.id &&
      Object.keys(eventInput).every(k => j.event[k] === eventInput[k]);
    const oe = call('event_create', organizer, 'POST', `${path}/events`, eventInput, 201, validEvent(ou.id)).event;
    const invite = call('invite_create', organizer, 'POST', `${path}/invitations`, null, 201,
      j => typeof j.url === 'string' && /^https:\/\/localhost:8443\/join\/[A-Za-z0-9_-]{43}$/.test(j.url));
    const token = invite.url.split('/').pop();
    const invitation = `/invitations/${token}`;
    call('logout', organizer, 'POST', '/auth/logout', null, 204);
    call('login', organizer, 'POST', '/auth/login', opair, 200, same(ou));
    call('me', organizer, 'GET', '/auth/me', null, 200, same(ou));
    call('preview', guest, 'GET', invitation, null, 200,
      j => j.valid === true && j.requires_auth === true && Object.keys(j).sort().join(',') === 'requires_auth,valid');
    const pu = call('register', participant, 'POST', '/auth/register', ppair, 201,
      j => j.user.email === ppair.email && j.user.id !== ou.id).user;
    call('join', participant, 'POST', `${invitation}/join`, null, 200,
      j => j.trip_id === trip.id && j.already_member === false);
    call('join', participant, 'POST', `${invitation}/join`, null, 200,
      j => j.trip_id === trip.id && j.already_member === true);
    const memberCheck = members => members.length === 2 &&
      members.some(m => m.user.id === ou.id && m.role === 'organizer') &&
      members.some(m => m.user.id === pu.id && m.role === 'participant');
    const eventCheck = events => events.length === 1 && events[0].id === oe.id && events[0].owner_id === ou.id;
    const detailCheck = j => j.trip.id === trip.id && memberCheck(j.members) && eventCheck(j.events);
    const listCheck = j => j.items.some(t => t.id === trip.id);
    call('trip_list', participant, 'GET', '/trips', null, 200, listCheck);
    call('trip_detail', participant, 'GET', path, null, 200, detailCheck);
    call('members', participant, 'GET', `${path}/members`, null, 200, j => memberCheck(j.items));
    call('event_list', participant, 'GET', `${path}/events`, null, 200, j => eventCheck(j.items));
    const pe = call('event_create', participant, 'POST', `${path}/events`, eventInput, 201, validEvent(pu.id)).event;
    const patchCheck = event => j => j.event.id === event.id && j.event.owner_id === event.owner_id && j.event.event_time === '14:00';
    call('event_patch', participant, 'PATCH', `${path}/events/${pe.id}`, { event_time: '14:00' }, 200, patchCheck(pe));
    call('event_delete', participant, 'DELETE', `${path}/events/${pe.id}`, null, 204);
    call('logout', participant, 'POST', '/auth/logout', null, 204);
    call('login', participant, 'POST', '/auth/login', ppair, 200, same(pu));
    call('me', participant, 'GET', '/auth/me', null, 200, same(pu));
    call('logout', participant, 'POST', '/auth/logout', null, 204);
    call('trip_list', organizer, 'GET', '/trips', null, 200, listCheck);
    call('trip_detail', organizer, 'GET', path, null, 200, detailCheck);
    call('members', organizer, 'GET', `${path}/members`, null, 200, j => memberCheck(j.items));
    call('event_list', organizer, 'GET', `${path}/events`, null, 200, j => eventCheck(j.items));
    call('event_patch', organizer, 'PATCH', `${path}/events/${oe.id}`, { event_time: '14:00' }, 200, patchCheck(oe));
    call('event_delete', organizer, 'DELETE', `${path}/events/${oe.id}`, null, 204);
    call('trip_patch', organizer, 'PATCH', path, { end_date: '2027-06-06' }, 200,
      j => j.trip.id === trip.id && j.trip.end_date === '2027-06-06');
    call('trip_delete', organizer, 'DELETE', path, null, 204);
    const notFound = j => j.error.code === 'not_found';
    call('trip_detail', organizer, 'GET', path, null, 404, notFound);
    call('preview', guest, 'GET', invitation, null, 404, notFound);
    call('logout', organizer, 'POST', '/auth/logout', null, 204);
    cycles.add(1);
    sleep(1);
  } catch (error) {
    if (error !== end && error !== failed) throw error;
  }
}
