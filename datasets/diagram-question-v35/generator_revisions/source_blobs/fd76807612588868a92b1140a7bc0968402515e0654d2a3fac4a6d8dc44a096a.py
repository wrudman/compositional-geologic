"""Native partition chains with a branch for low mean-neighbor comparisons."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier='simple'):
 rng=np.random.default_rng(seed);step=0;strips=n-1
 widths=rng.uniform(.85,1.15,strips);xs=np.r_[0,np.cumsum(widths)/sum(widths)];branch=max(1,min(strips-2,strips//2));yb=float(rng.uniform(.38,.62))
 def shape(x):
  if tier=='simple':return []
  count=2+(int(round(x*strips))+seed)%2
  return [Graph.Vector(x+.04*(1 if j%2==0 else -.15),float(y)) for j,y in enumerate(np.linspace(0,1,count+2)[1:-1])]
 def add(*args,**kwargs):
  nonlocal step
  if step<strips-1:
   x=float(xs[step+1]);f=face_at(min(.999,x+.005),.01);a,b=(x,0),(x,1);path=shape(x)
   ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),Graph.Vector(*a),Graph.Vector(*b),path) if path else Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b));kind='EEPath' if path else 'EE'
  else:
   # The final branch uses a currently existing boundary, not an assumed straight edge.
   f=face_at(float((xs[branch]+xs[branch+1])/2),.01)
   sides=[e for e in f.edges if min(e.tail.p.y,e.head.p.y)<=yb<=max(e.tail.p.y,e.head.p.y) and abs(e.tail.p.y-e.head.p.y)>.01]
   hits=[]
   for e in sides:
    lo,hi=e.tail.p,e.head.p;x=lo.x+(hi.x-lo.x)*(yb-lo.y)/(hi.y-lo.y);hits.append((x,e))
   hits.sort(key=lambda z:z[0]);left,right=hits[0],hits[-1]
   ok=Split.SplitFaceEE(f,left[1],Graph.Vector(left[0],yb),right[1],Graph.Vector(right[0],yb));kind='EE' 
  if not ok:raise ValueError('degree_chain_native_split_rejected_'+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'degree chain with native branch; variable spacing'});step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
