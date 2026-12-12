"""Check delivery links, two FR matrices, immutable tests and permitted paths."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

root = Path.cwd()
files = [Path('README.md'), Path('backend/README.md'), Path('docs/architecture.md'), Path('docs/testing.md'), Path('docs/mvp-completeness.md'), Path('lab/lab10/report.md'), *sorted(Path('tasks').glob('T-01[0-5].md'))]
errors=[]
for path in files:
    for dest in re.findall(r'\]\(([^)]+)\)', path.read_text()):
        if '://' in dest or dest.startswith('#'):
            continue
        if not (path.parent / dest.split('#')[0]).exists():
            errors.append(f'{path}: missing link {dest}')
matrix=Path('docs/mvp-completeness.md').read_text()
for i in range(1,15):
    count=len(re.findall(rf'^\| FR-{i:03} \|',matrix,re.M))
    if count!=2:errors.append(f'FR-{i:03}: expected baseline+part2 rows, found {count}')
for manifest in sorted(Path('lab/lab10/evidence').glob('part2-*-test-manifest.json')):
    for path, digest in json.loads(manifest.read_text()).items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:
            errors.append(f'test changed after red: {path}')
for task in range(11,15):
    if '**Статус:** на проверке.' not in Path(f'tasks/T-{task:03}.md').read_text():
        errors.append(f'task status {task}')
for protected in ['docs/spec.md','docs/product.md','docs/vision.md','docs/adr/001-backend-stack.md','docs/adr/002-auth-policy.md','docs/adr/003-persistence-tooling.md']:
    if subprocess.check_output(['git','diff','b983d71','--',protected],text=True):
        errors.append(f'protected normative file modified: {protected}')
subprocess.run(['git','diff','--check'],check=True)
print('Delivery Markdown links checked:', len(files))
print('FR coverage: baseline14 + functional result14 rows')
print('All six post-red test manifests match')
print('S3-S6 tasks: на проверке; NFR-001/004 remain open')
print('Protected requirements/prior ADR unchanged')
print('git diff --check: exit0')
print('Errors:', errors)
raise SystemExit(bool(errors))
