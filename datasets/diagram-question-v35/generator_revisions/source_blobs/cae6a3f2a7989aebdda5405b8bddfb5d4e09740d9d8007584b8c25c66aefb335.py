"""Measure gains from constrained per-type selection against a fixed incumbent."""
from pathlib import Path
import json,collections
from selection_joint_Dec13 import select,cell,tok
p=Path('outputs/full_dataset_Dec12')
def load(name):return json.loads((p/name).read_text())
plan=load('plan.json')
old=load('dataset.json')['items']
cache=load('physical_signature_cache_Dec14.json')
pool=collections.defaultdict(list)
for x in load('candidate_pool.json')['items']:
    sig=cache.get(x['graph_path'])
    if sig:pool[x['condition_id']].append(dict(x,diagram_signature=sig))
used={cache[x['graph_path']]:x['condition_id'] for x in old}
rows=[]
for cid in sorted(pool):
    requests=[r for r in plan['requests'] if r['condition_id']==cid]
    previous=sum(x['condition_id']==cid for x in old)
    if previous==len(requests):continue
    candidates=[x for x in pool[cid] if used.get(x['diagram_signature'],cid)==cid]
    chosen,report=select(candidates,requests,p,plan['config']['seed'],time_limit=8,infeasible=plan['infeasible'])
    if len(chosen)>previous:
        for x in chosen:used[x['diagram_signature']]=cid
        rows.append(dict(condition_id=cid,gain=len(chosen)-previous,items=[x['item_id'] for x in chosen]))
        Path('outputs/selection_by_type_trial_Dec14.json').write_text(json.dumps(rows))
