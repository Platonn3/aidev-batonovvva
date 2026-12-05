import http from 'k6/http';
import { check, sleep } from 'k6';
import { Counter, Trend } from 'k6/metrics';

const errors = new Counter('auth_errors');
const latency = Object.fromEntries(['register','login','me','logout'].map(name => [name, new Trend(`${name}_latency`, true)]));
const duration = Number(__ENV.WINDOW_SECONDS || 300);
const base = __ENV.BASE_URL || 'https://host.docker.internal:8443';
const prefix = __ENV.RUN_PREFIX;
if (!prefix) throw new Error('RUN_PREFIX must identify an isolated load run');
export const options = {
  scenarios: { auth: { executor: 'constant-vus', vus: Number(__ENV.VUS || 50), duration: `${duration}s`, gracefulStop: '30s' } },
  insecureSkipTLSVerify: true,
  thresholds: __ENV.PHASE === 'warmup' ? { auth_errors: ['count==0'] } : { http_req_duration: ['p(95)<=500'], auth_errors: ['count==0'] },
};
export function setup() { return { deadline: Date.now() + duration * 1000 }; }
export default function(data) {
  const pair = { email: `${prefix}-${__VU}-${__ITER}@example.com`, password: 'Example9!' };
  let expectedUser;
  const params = { headers: { Origin: 'https://localhost:8443', 'Content-Type': 'application/json' }, timeout: '10s' };
  function call(operation, method, body, expected) {
    if (Date.now() >= data.deadline) return null;
    const response = http.request(method, `${base}/api/v1/auth/${operation}`, body, { ...params, tags: { name: operation } });
    latency[operation].add(response.timings.duration);
    const valid = check(response, { 'expected status and user': r => {
      if (r.status !== expected) return false;
      if (expected === 204) return r.body === '' || r.body === null;
      let user; try { user = r.json('user'); } catch { return false; }
      if (!user || user.email !== pair.email) return false;
      if (!expectedUser) expectedUser = user.id;
      return user.id === expectedUser;
    }});
    errors.add(valid ? 0 : 1);
    return valid;
  }
  if (!call('register', 'POST', JSON.stringify(pair), 201)) return;
  if (!call('me', 'GET', null, 200)) return;
  if (!call('logout', 'POST', null, 204)) return;
  if (!call('login', 'POST', JSON.stringify(pair), 200)) return;
  if (!call('me', 'GET', null, 200)) return;
  if (!call('logout', 'POST', null, 204)) return;
  sleep(1);
}
