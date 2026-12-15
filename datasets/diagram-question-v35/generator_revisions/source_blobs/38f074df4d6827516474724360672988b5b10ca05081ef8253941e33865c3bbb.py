"""Replace a small native background partition while retaining the exact task workload."""
from pathlib import Path
import json,math
from constructive_native_coarsen_v95_Dec14 import make_map as coarsen
from constructive_native_grow_v105_Dec14 import make_map as grow
from certify_native_task_proposal_v95_Dec14 import certify
from physical_geometry_signature_Dec14 import signature,native_graph

def make_map(seed,n,tier,request,variant=0):
 import generate_full_dataset_Dec12 as G
 source=json.loads(Path(request['_source_graph']).read_text());source_n=len(source['regions'])
 if source_n!=n:raise ValueError('repartition_source_N_mismatch')
 iv=sum(1e-8<v['x']<1-1e-8 and 1e-8<v['y']<1-1e-8 for v in source['vertices']);steps=1+(seed%2)
 if n-steps<3:steps=1
 intermediate=dict(request,region_count=n-steps,_simple_max_iv=max(0,iv-(3 if steps==1 else 5)),_complex_min_iv=0)
 m=coarsen(seed,n-steps,'simple',intermediate,variant)
 if not certify(m,seed,intermediate):raise ValueError('repartition_intermediate_task_invalid')
 task=m.certified_task_proposals[0];folder=G.OUT/'native_cores';folder.mkdir(exist_ok=True);path=folder/(str(seed)+'_repartition.json');path.write_text(json.dumps(G.graph_of(m)))
 rr=dict(request,_source_graph=str(path),_source_item_id='native_repartition_core_'+str(seed),_source_inputs=task['question_inputs'],_source_evidence=task.get('evidence',{}))
 result=grow(seed+37,n,tier,rr,variant)
 if signature(native_graph(result))==signature(source):raise ValueError('repartition_did_not_change_physical_geometry')
 return result
