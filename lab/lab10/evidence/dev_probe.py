import os, signal, subprocess, time, urllib.request, urllib.error
p = subprocess.Popen(['make', 'dev'], env={**os.environ, 'DATABASE_URL': 'postgresql+psycopg://postgres@127.0.0.1:55439/travelmate_test'}, start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
start=time.monotonic()
def get(url):
    try:
        with urllib.request.urlopen(url, timeout=0.5) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
try:
    while True:
        if p.poll() is not None:
            raise RuntimeError('make dev exited before readiness')
        try:
            status, body = get('http://127.0.0.1:5173/')
            if status == 200 and 'src/main.tsx' in body:
                break
        except (urllib.error.URLError, TimeoutError):
            pass
        if time.monotonic()-start > 25:
            raise RuntimeError('startup timeout')
        time.sleep(0.1)
    assert get('http://127.0.0.1:8000/api/v1/auth/me')[0] == 401
    assert get('http://127.0.0.1:5173/api/v1/auth/me')[0] == 401
    assert get('http://127.0.0.1:5173/api/v1/trips')[0] == 404
    print('PASS: make dev, Vite root 200, API/proxy auth 401, trips 404; isolated test DB')
    print('startup_seconds=', round(time.monotonic()-start, 3))
finally:
    if p.poll() is None:
        os.killpg(p.pid, signal.SIGINT)
    try:
        output,_=p.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        output,_=p.communicate()
    print(output)
