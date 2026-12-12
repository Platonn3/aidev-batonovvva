import json, subprocess, time
from pathlib import Path

root = Path.cwd()
records = []
for index in range(24):
    start = time.monotonic()
    item = {'sample': index, 'nominal_elapsed_seconds': round(index * 15, 2)}
    ids = subprocess.run(['docker','ps','-q','--filter','ancestor=grafana/k6@sha256:3d8e5c7f1d53ec59408c2ffbd9943602a0985ffcbd4a2430ec00f3ffca89796e'],capture_output=True,text=True)
    command = ['docker','stats','--no-stream','--format','{{.Name}} CPU={{.CPUPerc}} MEM={{.MemUsage}}','travelmate-lab9-db-1',*ids.stdout.split()]
    measured = subprocess.run(command,capture_output=True,text=True)
    item['docker'] = {'output': measured.stdout.strip(), 'exit_code': measured.returncode}
    ps = subprocess.run(['ps','-axo','pid,pcpu,rss,args'],capture_output=True,text=True)
    item['tls_api'] = [line.split(None,3)[:3] for line in ps.stdout.splitlines() if str(root/'scripts/serve_tls.py') in line and 'ps -axo' not in line]
    records.append(item)
    (root/'lab/lab10/evidence/t015-resource-samples.json').write_text(json.dumps({'note':'Elapsed fields are nominal 15-second schedule slots, not exact measured timestamps. API ps pcpu is lifetime average, RSS is KiB. Docker CPU is sampled utilization; samples start after load startup, not full continuous monitoring.', 'samples':records},indent=2)+'\n')
    if (root/'lab/lab10/evidence/t015-mvp-load.txt').exists():
        break
    time.sleep(max(0,15-(time.monotonic()-start)))
print(f'{len(records)} resource samples saved')
