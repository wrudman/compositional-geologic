"""Six native constituent strips with an interior straight / one-bend chain."""
import math
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,answer):
 rng=np.random.default_rng(seed)
 step=0;xs=[.16,.32,.5,.67,.84];base=.25;rise=(math.tan(math.atan(.32)+math.radians(20))-.32) if answer=='No' else 0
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
   for _ in range(100):
    f=face_at(.5,.12);es=list(f.edges)
    ea,eb=[es[i] for i in rng.choice(len(es),2,replace=False)]
    ta,tb=rng.uniform(.25,.75,2)
    a=Graph.Vector(ea.tail.p.x*(1-ta)+ea.head.p.x*ta,ea.tail.p.y*(1-ta)+ea.head.p.y*ta);b=Graph.Vector(eb.tail.p.x*(1-tb)+eb.head.p.x*tb,eb.tail.p.y*(1-tb)+eb.head.p.y*tb)
    ok=Split.SplitFaceEE(f,ea,a,eb,b);kind='EE'
    if ok:break
  if not ok:raise ValueError('C038 six-chain native split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C038 six-edge interior chain, one 20-degree bend for No'});step+=1
 with patch.object(B,'AddRandomFace',add):m=B.BuildRandomMap(12,1,1,seed)
 m.chain_source_labels={face_at((a+b)/2,.9).letter for a,b in zip([0]+xs,xs+[1])};m.chain_line_y=y;return m
