"""Diagnostic-only aggregate timings; no arguments, hashes or tokens recorded."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

root = Path.cwd()
source = r'''
import sys, os
if sys.argv[0].endswith('/scripts/serve_tls.py'):
    import atexit, json, time, math
    open(os.environ['TIMING_RESULT'],'w').write(json.dumps({'hook_initialized':True}))
    from threading import Lock
    sys.path.insert(0, os.environ['TIMING_BACKEND'])
    from app.auth import service
    samples, lock = {}, Lock()
    def timed(name, fn):
        def wrapper(*args, **kwargs):
            start = time.monotonic()
            try:
                return fn(*args, **kwargs)
            finally:
                with lock:
                    samples.setdefault(name, []).append((time.monotonic()-start)*1000)
                    if len(samples[name]) == 1 or len(samples[name]) % 32 == 0:
                        save()
        return wrapper
    for name in ['register','login','current','logout']:
        setattr(service.AuthService,name,timed('service_'+name,getattr(service.AuthService,name)))
    from types import SimpleNamespace
    original_hasher=service.PASSWORDS.hasher
    service.PASSWORDS.hasher=SimpleNamespace(**{name:timed('argon_'+name,getattr(original_hasher,name)) for name in ['hash','verify']})
    for name in ['hash','verify']:
        setattr(service.PASSWORDS,name,timed('limited_'+name,getattr(service.PASSWORDS,name)))
    def save():
        report={}
        for name, values in samples.items():
            ordered=sorted(values)
            report[name]={'count':len(values),'avg_ms':sum(values)/len(values),'p95_ms':ordered[math.ceil(.95*len(values))-1],'max_ms':max(values)}
        open(os.environ['TIMING_RESULT'],'w').write(json.dumps(report))
    atexit.register(save)
'''
with tempfile.TemporaryDirectory(prefix='travelmate-auth-timing-') as temporary:
    directory=Path(temporary)
    (directory/'sitecustomize.py').write_text(source)
    resultfile=directory/'timings.json'
    result=subprocess.run([sys.executable,'scripts/load.py',('--smoke' if '--smoke' in sys.argv else '--diagnostic')],env={**os.environ,'PYTHONPATH':str(directory),'TIMING_BACKEND':str(root/'backend'),'TIMING_RESULT':str(resultfile)})
    print('AGGREGATE INTERNAL TIMINGS (instrumented diagnostic, not acceptance):',flush=True)
    if resultfile.exists():
        values=json.loads(resultfile.read_text())
        print(json.dumps(values,indent=2),flush=True)
    else:
        print('No timing result; server hook failed',flush=True)
    raise SystemExit(result.returncode)
