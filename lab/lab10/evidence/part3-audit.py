"""Verify the frozen acceptance version and delivery traceability."""
import hashlib,json,re,subprocess
from pathlib import Path

version=json.loads(Path('lab/lab10/evidence/part3-version.json').read_text())
sha=version['source_sha']
subprocess.run(['git','diff','--exit-code',sha,'--','backend','frontend','scripts','Makefile','compose.yaml','.gitignore'],check=True)
print('Frozen application/tests/toolchain identical to acceptance source:',sha)
for folder,digest in version['tree_hashes'].items():
 assert subprocess.check_output(['git','rev-parse',f'{sha}:{folder}'],text=True).strip()==digest
for path,digest in version['locked_inputs_sha256'].items():
 assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest,path
for manifest in [*Path('lab/lab10/evidence').glob('part2-*-test-manifest.json'),Path('lab/lab10/evidence/t015-output-test-manifest.json'),Path('lab/lab10/evidence/part3-additional-test-manifest.json')]:
 for path,digest in json.loads(manifest.read_text()).items():
  assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest,path
print('All original protected manifests and additional acceptance tests unchanged')
clean=Path('lab/lab10/evidence/part3-final-clean-acceptance.txt').read_text()
assert sha in clean and '200 passed' in clean and '42 passed' in clean and 'All clean-copy commands passed.' in clean
assert clean.rstrip().endswith('elapsed_seconds=81.782240')
mutants=json.loads(Path('lab/lab10/evidence/part3-mutation-results.json').read_text())
assert mutants['source_sha']==sha and mutants['baseline_exit_code']==0
assert len(mutants['cases'])==8 and all(c['exit_code']==1 for c in mutants['cases'])
print('Final full acceptance, source SHA and eight mutation failures linked')
files=[Path(p) for p in ['README.md','docs/mvp-completeness.md','docs/testing.md','lab/lab10/report.md','lab/lab10/demo.md','lab/lab10/user-acceptance.md','lab/lab10/evidence/part3-review.md','tasks/T-015.md']]
for path in files:
 for dest in re.findall(r'\]\(([^)]+)\)',path.read_text()):
  if '://' not in dest and not dest.startswith('#'):
   assert (path.parent/dest.split('#')[0]).exists(),(str(path),dest)
report=Path('lab/lab10/report.md').read_text().split('## Часть 3 — доказательства готовности на одной версии',1)[1]
assert len(re.findall(r'^\| FR-\d{3},',report,re.M))==14
for path in ['docs/spec.md','docs/product.md','docs/vision.md','docs/api.md','docs/data-model.md',*map(str,Path('docs/adr').glob('*.md'))]:
 subprocess.run(['git','diff','--exit-code',sha,'--',path],check=True)
assert '**Статус:** готов.' in Path('tasks/T-015.md').read_text()
subprocess.run(['git','diff','--check'],check=True)
print('14-row initial/final matrix, evidence links, normative contracts and user status preserved')
