"""Native radial cores with the requested unequal, overlapping point-neighbor sets."""
from pathlib import Path
import json
from constructive_varied_junction_Dec04 import star_contacts
from existing_map_padding_v103_Dec14 import pad_existing
from constructive_native_retessellate_v107_Dec14 import make_map as enrich
from certify_native_task_proposal_v95_Dec14 import certify
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
 if request['condition_id']!='C-102' or request.get('_target_category')!='"No"':raise ValueError('unequal_star_requires_C102_No')
 sectors=int(request['property_level'])//2+3
 if n<sectors:raise ValueError('unequal_star_core_exceeds_N')
 with transactions():m=star_contacts(seed,sectors,False)
 with transactions():m=pad_existing(m,n,seed,'simple',request)
 if tier=='simple':return m
 import generate_full_dataset_Dec12 as G
 if not certify(m,seed,request):raise ValueError('unequal_star_task_not_found')
 x=m.certified_task_proposals[0];folder=G.OUT/'native_cores';folder.mkdir(exist_ok=True);path=folder/(str(seed)+'_unequal_star.json');path.write_text(json.dumps(G.graph_of(m)))
 r=dict(request,_source_graph=str(path),_source_item_id='unequal_star_native_core_'+str(seed),_source_inputs=x['question_inputs'],_source_evidence=x.get('evidence',{}))
 return enrich(seed+59,n,tier,r,variant)
