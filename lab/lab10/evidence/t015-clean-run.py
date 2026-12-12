"""Verify a tracked revision in a fresh source tree and Python/Node install."""
import io,json,subprocess,tarfile,tempfile,time
from pathlib import Path

root=Path.cwd()
sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
source=subprocess.check_output(['git','archive',sha])
start=time.monotonic()
with tempfile.TemporaryDirectory(prefix='travelmate-t015-clean-') as directory:
    clean=Path(directory)
    with tarfile.open(fileobj=io.BytesIO(source)) as archive:
        archive.extractall(clean,filter='data')
    print('CLEAN SOURCE SHA:',sha,flush=True)
    print('Fresh source, fresh venv, npm ci; existing Docker volume and package caches retained.',flush=True)
    print('Estimate: prior setup12s + check19s + E2E35s + TLS/cookie10s + DB5s =81s; investigate >162s. Monetary budget unavailable.',flush=True)
    for target in ['dev-setup','test-db-up','test-db-upgrade','check','test-db','test-e2e','test-tls','test-https-cookie']:
        (root/'.local/t015-clean-stage.txt').write_text(target)
        before=time.monotonic()
        print('\nCOMMAND: make '+target,flush=True)
        result=subprocess.run(['make',target],cwd=clean)
        print(json.dumps({'target':target,'exit_code':result.returncode,'elapsed_seconds':time.monotonic()-before}),flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)
        if time.monotonic()-start>162:
            raise SystemExit('Exceeded 2x forecast; stop and investigate')
    print('All clean-copy commands passed.',flush=True)
