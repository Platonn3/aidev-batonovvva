import json
import platform
import subprocess
from pathlib import Path

root = Path.cwd()
commands = [
    ['git', 'rev-parse', 'HEAD'],
    ['sysctl', '-n', 'hw.memsize', 'hw.logicalcpu'],
    ['docker', 'info', '--format', '{{json .NCPU}} {{json .MemTotal}}'],
    ['docker', 'stats', '--no-stream', '--format', '{{.Name}} CPU={{.CPUPerc}} MEM={{.MemUsage}}'],
    ['docker', 'compose', 'exec', '-T', 'db', 'postgres', '--version'],
    ['backend/.venv/bin/python', '--version'],
    ['node', '--version'],
]
results = []
for command in commands:
    result = subprocess.run(command, capture_output=True, text=True)
    results.append(dict(command=command, output=(result.stdout + result.stderr).strip(), exit_code=result.returncode))
record = dict(platform=platform.platform(), measurements=results,
              pool=dict(size=10, max_overflow=10, pre_ping=True),
              argon2=dict(memory_kib=65536, time_cost=3, parallelism=4, concurrency=4),
              unavailable=['per-process CPU/RAM during load until sampled', 'monetary/token budget'],
              estimate='Smoke wall 5.447827s for 2s window; full 360s windows + up to two 30s grace + two startup allowances: <=430s; investigate >860s. No tests run concurrently. Dev remains idle on separate DB/ports.')
(root/'lab/lab10/evidence/t015-environment.json').write_text(json.dumps(record, indent=2, ensure_ascii=False)+'\n')
print(json.dumps(record, indent=2, ensure_ascii=False))
