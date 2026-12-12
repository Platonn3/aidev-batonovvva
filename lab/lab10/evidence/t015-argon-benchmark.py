"""Local diagnostic only; approved Argon2 parameters, no stored hashes."""
import json,time
from concurrent.futures import ThreadPoolExecutor
from argon2 import PasswordHasher

hasher=PasswordHasher(time_cost=3,memory_cost=65536,parallelism=4)
results=[]
for concurrency in [1,2,4,8]:
    start=time.monotonic()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        for _ in pool.map(lambda _:hasher.hash('Example9!'),range(32)):
            pass
    elapsed=time.monotonic()-start
    results.append({'concurrency':concurrency,'hashes':32,'wall_seconds':elapsed,'hashes_per_second':32/elapsed,'theoretical_argon_memory_mib':concurrency*64})
    print(json.dumps(results[-1]),flush=True)
    if concurrency==1:
        estimate=elapsed*4
        print(json.dumps({'estimated_four_runs_seconds':estimate,'monetary_budget':'unavailable','stop_threshold_seconds':estimate*2}),flush=True)
    elif sum(v['wall_seconds'] for v in results)>estimate*2:
        raise SystemExit('Exceeded 2x estimate; stop and investigate')
