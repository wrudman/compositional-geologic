"""Recheck coordinated type-level replacements under the original full plan."""
from pathlib import Path
import json, collections
from selection_joint_Dec13 import select,cell
root=Path('outputs/full_dataset_Dec12')
def read(name):
    return json.loads((root/name).read_text())
plan=read('plan.json')
previous=read('dataset.json')['items']
rows=json.loads(Path('outputs/selection_by_type_trial_Dec14.json').read_text())
replace={r['condition_id'] for r in rows}
ids={i for r in rows for i in r['items']}
pool=read('candidate_pool.json')['items']
cache=read('physical_signature_cache_Dec14.json')
chosen=[x for x in previous if x['condition_id'] not in replace]+[x for x in pool if x['item_id'] in ids]
work=[dict(x,diagram_signature=cache[x['graph_path']]) for x in chosen]
result,report=select(work,plan['requests'],root,plan['config']['seed'],time_limit=40,infeasible=plan['infeasible'])
report['formal_selection']=False
folder=Path('outputs/coordinated_selection_trial_Dec14')
folder.mkdir(exist_ok=True)
(folder/'report.json').write_text(json.dumps(report))
(folder/'selected_identities.json').write_text(json.dumps([[cell(x),x['graph_path'],x['answer_quota_category']] for x in result]))
print(len(result),report['complete_pairs'],report['hard_violations'])
