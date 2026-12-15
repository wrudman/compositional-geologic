"""Native eight-region centroid-distance control with one optional bent interface."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def core(seed,k):
 rng=np.random.default_rng(seed);graded=1.16**np.arange(k);widths=np.r_[.08,.92*graded/graded.sum()];cuts=np.cumsum(widths)[:-1];step=0
 # Native input jitter keeps varied geometry without changing the graded order.
 cuts[:-1]+=rng.uniform(-.002,.002,len(cuts)-1)
 def vec(p):return Graph.Vector(*p)
 def add(structure_complexity='current'):
  nonlocal step
  x=float(cuts[step]);f=face_at(min(x+.02,.99),.5);a=(x,0);b=(x,1)
  path=[(x+shift,y) for shift,y in zip((.023,-.023,.023,-.023,.023),(.24,.37,.50,.63,.76))] if step>=3 else None
  ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(p) for p in path]) if path else Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b))
  if not ok:raise ValueError('Graded centroid-strip native split failed '+str(step))
  B.generation_trace.append({'split_type':'EEPath' if path else 'EE','sampling_policy':'graded full-height native centroid strips'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(k+1,1,1,seed)

def make_map(seed,n,tier,request,variant=0):
 from existing_map_padding_v139_Dec14 import pad_existing
 from trial_native_transactions_Dec11 import transactions
 k=int(request['property_level'])
 with transactions():
  m=core(seed,k)
  return pad_existing(m,n,seed,tier,request)
