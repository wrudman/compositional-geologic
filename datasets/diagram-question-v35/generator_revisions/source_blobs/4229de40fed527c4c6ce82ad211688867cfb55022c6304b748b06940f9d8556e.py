"""Native equal point-neighbor sets with turn-safe, separated lens contacts."""
from pathlib import Path
import json,numpy as np
from constructive_shared_neighbors_v112_Dec14 import build
from existing_map_padding_v103_Dec14 import pad_existing
from constructive_native_arch_repartition_v121_Dec14 import make_map as enrich
from certify_native_task_proposal_v95_Dec14 import certify
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
 if request['condition_id']!='C-102' or request.get('_target_category')!='"Yes"':raise ValueError('equal_lenses_requires_C102_Yes')
 count=int(request['property_level'])//2
 if count not in (2,4,6) or n<2*count+3:raise ValueError('equal_lenses_core_exceeds_N')
 ys=list(np.linspace(.12,.88,count)) if count==6 else list(np.linspace(.16,.84,count))
 with transactions():m=build(seed,point_only=True,extra=0,shared_count=count,contact_heights=ys)
 with transactions():m=pad_existing(m,n,seed,'simple',request)
 if tier=='simple':return m
 import generate_full_dataset_Dec12 as G
 if not certify(m,seed,request):raise ValueError('equal_lenses_task_not_found')
 task=m.certified_task_proposals[0];folder=G.OUT/'native_cores';folder.mkdir(exist_ok=True);path=folder/(str(seed)+'_equal_lenses.json');path.write_text(json.dumps(G.graph_of(m)))
 r=dict(request,_source_graph=str(path),_source_item_id='equal_lenses_native_core_'+str(seed),_source_inputs=task['question_inputs'],_source_evidence=task.get('evidence',{}))
 return enrich(seed+47,n,tier,r,variant)
