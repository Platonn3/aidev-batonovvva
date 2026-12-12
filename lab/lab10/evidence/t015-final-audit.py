"""Verify final source identity, immutable tests, evidence links and limits."""
import hashlib,json,re,subprocess
from pathlib import Path

root=Path.cwd()
for revision in ['3682360','db96337']:
    subprocess.run(['git','diff','--exit-code',revision,'--','backend/app','backend/migrations','frontend/src'],check=True)
    print('Application source identity:',revision,'PASS')
for manifest in sorted(Path('lab/lab10/evidence').glob('part2-*-test-manifest.json')):
    for path,digest in json.loads(manifest.read_text()).items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest,path
manifest=Path('lab/lab10/evidence/t015-output-test-manifest.json')
for path,digest in json.loads(manifest.read_text()).items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest,path
subprocess.run(['git','diff','--exit-code','f9c648c','--','backend/tests/test_load_output.py'],check=True)
assert not Path('backend/tests/auth/test_http_capacity.py').exists()
withdrawn=Path('lab/lab10/evidence/t015-withdrawn-capacity-test.diff').read_text()
assert '-def test_fifth_auth_service_can_start_' in withdrawn
print('Six original manifests + output manifest unchanged; rejected capacity test explicitly withdrawn with full diff')
subprocess.run(['git','diff','--exit-code','3682360','--','backend/tests/performance/auth.js','backend/tests/performance/mvp.js'],check=True)
print('Both approved workloads unchanged')
files=[Path(p) for p in ['README.md','docs/design.md','docs/architecture.md','docs/testing.md','docs/mvp-completeness.md','lab/lab10/report.md','lab/lab10/demo.md','lab/lab10/t015-load-profile.md','lab/lab10/evidence/t015-independent-review.md']]
for path in files:
    for dest in re.findall(r'\]\(([^)]+)\)',path.read_text()):
        if '://' not in dest and not dest.startswith('#'):
            assert (path.parent/dest.split('#')[0]).exists(),(str(path),dest)
for path in ['docs/spec.md','docs/product.md','docs/vision.md','docs/adr/001-backend-stack.md','docs/adr/002-auth-policy.md','docs/adr/003-persistence-tooling.md']:
    subprocess.run(['git','diff','--exit-code','b983d71','--',path],check=True)
assert '599,35' in Path('docs/mvp-completeness.md').read_text()
assert '**Статус:** в работе.' in Path('tasks/T-015.md').read_text()
clean=Path('lab/lab10/evidence/t015-clean-run.txt').read_text()
assert '189 passed' in clean and '39 passed' in clean and 'exit_code=0' in clean
subprocess.run(['git','diff','--check'],check=True)
print('Final links, unchanged normative requirements/prior ADR, clean-copy evidence and open FAIL status: PASS')
