"""Equal point-neighbor native cores, followed by separate background detail construction."""
from unittest.mock import patch
from pathlib import Path
import json
import constructive_equal_sets_v43_Dec14 as core
from existing_map_padding_v103_Dec14 import pad_existing
from constructive_native_retessellate_v107_Dec14 import make_map as enrich
from certify_native_task_proposal_v95_Dec14 import certify
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
 with transactions(),patch.object(core,'pad_existing',lambda m,*a,**kw:m):m=core.make_map(seed,n,'simple',request,variant)
 with transactions():m=pad_existing(m,n,seed,'simple',request)
 if tier=='simple':return m
 import generate_full_dataset_Dec12 as G
 if not certify(m,seed,request):raise ValueError('equal_sets_native_core_task_failed')
 task=m.certified_task_proposals[0];folder=G.OUT/'native_cores';folder.mkdir(exist_ok=True);path=folder/(str(seed)+'_equal_sets.json');path.write_text(json.dumps(G.graph_of(m)))
 r=dict(request,_source_graph=str(path),_source_item_id='equal_sets_native_core_'+str(seed),_source_inputs=task['question_inputs'],_source_evidence=task.get('evidence',{}))
 return enrich(seed+43,n,tier,r,variant)
