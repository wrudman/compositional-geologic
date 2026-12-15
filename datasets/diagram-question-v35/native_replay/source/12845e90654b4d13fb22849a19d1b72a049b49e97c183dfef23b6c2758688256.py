"""Six native constituent strips with an interior straight / one-bend chain."""
import math
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,n,tier,request,variant=0):
 import json
 from contact_background_proposals_Dec11 import split_background
 from trial_native_transactions_Dec11 import guarded,transactions
 answer=json.loads(request['_target_category']) if request.get('_target_category') else 'Yes'
 rng=np.random.default_rng(seed)
 step=0;xs=[.16,.32,.5,.67,.84];base=float(rng.uniform(.40,.48));rise=(math.tan(math.atan(.32)+math.radians(20))-.32) if answer=='No' else 0
 def y(x):return base+.32*x+max(0,x-.84)*rise
 def add(structure_complexity='current'):
  nonlocal step
  if step==0:
   f=face_at(.5,.5);a=(0,base);b=(1,y(1));ea,eb=edge_at(f,a),edge_at(f,b)
   ok=Split.SplitFaceEEPath(f,ea,eb,Graph.Vector(*a),Graph.Vector(*b),[Graph.Vector(.84,y(.84))]) if answer=='No' else Split.SplitFaceEE(f,ea,Graph.Vector(*a),eb,Graph.Vector(*b));kind='EEPath' if answer=='No' else 'EE'
  elif step<6:
   x=xs[step-1];f=face_at(x+.01,.9);a=(x,y(x));b=(x+float(rng.uniform(-.05,.05)),1)
   if answer=='No' and x==.84:ok=Split.SplitFaceVE(f,vertex_at(a),edge_at(f,b),Graph.Vector(*b));kind='VE'
   else:ok=Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b));kind='EE'
  else:
   ok=False
   candidates=[f for f in Split.faces if f.bounded and all(v.p.y<=y(v.p.x)+1e-7 for v in f.vertices)]
   for attempt in range(100):
    candidates.sort(key=lambda f:-f.area)
    face=candidates[int(rng.integers(min(3,len(candidates))))]
    if guarded(lambda f,path=False:split_background(f,path=False),face,False):
     ok=True;kind='EE';break
  if not ok:raise ValueError('C038 six-chain native split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C038 six-edge interior chain, one 20-degree bend for No'});step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):m=B.BuildRandomMap(n,1,1,seed)
 m.chain_source_labels={face_at((a+b)/2,.9).letter for a,b in zip([0]+xs,xs+[1])};m.chain_line_y=y;return m
