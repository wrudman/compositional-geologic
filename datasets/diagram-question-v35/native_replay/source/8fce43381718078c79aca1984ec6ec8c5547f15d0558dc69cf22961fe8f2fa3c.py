"""Native interior lens cores for two edge-neighbor extension questions."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_core(seed,category='none',height=.55):
 rng=np.random.default_rng(seed);y=.5+float(rng.uniform(-.005,.005));step=0;orientation=4*((seed//11)%2)
 def tr(p):
  x,y=p
  if orientation>=4:x=1-x
  for _ in range(orientation%4):x,y=1-y,x
  return x,height*y
 def vec(p):return Graph.Vector(*tr(p))
 def face(p):return face_at(*tr(p))
 def edge(f,p):return edge_at(f,tr(p))
 def vertex(p):return vertex_at(tr(p))
 a=(.20+float(rng.uniform(-.008,.008)),y+.08);b=(.40+float(rng.uniform(-.008,.008)),y-.04);c=(.28+float(rng.uniform(-.006,.006)),y+.36)
 def add(*args,**kwargs):
  nonlocal step
  if step==0:
   f=face((.5,.5));pa,pb=(0,y-.10),(0,y-.20);ok=Split.SplitFaceSameEdgePath(f,edge(f,pa),vec(pa),vec(pb),[vec(a),vec(b)]);kind='SameEdgePath'
  elif step==1:
   f=face((.5,.7));ok=Split.SplitFaceVVPath(f,vertex(a),vertex(b),[vec(c)]);kind='VVPath'
  elif step==2:
   f=face((.05,.8));end=(.07,1);ok=Split.SplitFaceVE(f,vertex(a),edge(f,end),vec(end));kind='VE'
  else:
   f=face((.75,.6));end=(.70,1);ok=Split.SplitFaceVE(f,vertex(b),edge(f,end),vec(end));kind='VE'
  if not ok:raise ValueError('two_neighbor_lens_split_rejected_'+str(step))
  B.generation_trace.append(dict(split_type=kind,sampling_policy='native interior lens with point-only exit caps',answer_mode=category,orientation=orientation));step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(5 if category=='none' else 4,1,1,seed)
