"""Reject a native proposal unless the unchanged task pipeline verifies its exact setting."""
import numpy as np,random
from taxonomy_geometry_20261112 import MapView
from final_batch_selection_Dec04 import primary

def certify(m,seed,request):
 import generate_full_dataset_Dec12 as G
 state=np.random.get_state();python_state=random.getstate()
 try:
  V=MapView(m);V.seed=seed;V.global_condition='unclassified';V.c042_preserve_lower=True
  G.apply_targets(V,[request],{G.cell(request):request['_target_category']} if request.get('_target_category') is not None else {})
  graph=G.graph_of(m);specs=G.read_specs();cid,p,f=[request[z] for z in ('condition_id','property_level','feature_level')]
  for x in G.stream(V,specs,{cid:[(p,f)]}):
   if (x['condition_id'],x['property_level'],x['feature_level'])!=(cid,p,f):continue
   if G.extra_controls(x,graph) and (request.get('_target_category') is None or primary(x)==request['_target_category']):
    m.certified_task_proposals=[x];return True
  return False
 finally:np.random.set_state(state);random.setstate(python_state)
