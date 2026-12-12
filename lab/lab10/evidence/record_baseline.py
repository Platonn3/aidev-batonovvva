import subprocess, sys, time, re, json
from pathlib import Path
root=Path.cwd()
name=sys.argv[1]
command=sys.argv[2:]
start=time.monotonic()
run_cwd=root
if command[:1] == ['--backend']:
    run_cwd=root/'backend'
    command=command[1:]
p=subprocess.run(command, cwd=run_cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
elapsed=time.monotonic()-start
output=p.stdout.replace(str(root), '<REPOSITORY>').replace(str(Path.home()), '<USER_HOME>')
output=re.sub(r'session=[A-Za-z0-9_-]+', 'session=<REDACTED>', output)
output=re.sub(r'(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{43}(?![A-Za-z0-9_-])', '<TOKEN_REDACTED>', output)
output='\n'.join(line.rstrip() for line in output.splitlines())+'\n'
log=f'command: {command!r}\ncwd: {str(run_cwd).replace(str(root), '<REPOSITORY>')}\n{output}\nexit_code={p.returncode}\nelapsed_seconds={elapsed:.6f}\n'
(root/'lab/lab10/evidence'/f'{name}.txt').write_text(log)
print(log[-6000:])
sys.exit(p.returncode)
