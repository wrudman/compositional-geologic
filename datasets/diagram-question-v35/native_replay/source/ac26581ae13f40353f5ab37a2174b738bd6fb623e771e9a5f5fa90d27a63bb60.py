"""Native two-neighbor target with a concave neighbor crossed beyond the source."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at as base_face_at,edge_at as base_edge_at,vertex_at as base_vertex_at

def make_map(seed,crossed=7,height=.55):
 def face_at(x,y):return base_face_at(x,height*y)
 def edge_at(face,p):return base_edge_at(face,(p[0],height*p[1]))
 def vertex_at(p):return base_vertex_at((p[0],height*p[1]))
 rng=np.random.default_rng(seed);y=.5+float(rng.uniform(-.006,.006));step=0;cap=.46;cuts=[] if crossed==2 else [cap+j*(1-cap)/(crossed-2) for j in range(crossed-2)]
 tasks=[('column',x) for x in cuts]+[('notch',None),('lens',None)]
 if crossed==2:tasks += [('corner',((0,.8),(.2,1),(.05,.9))),('corner',((.7,1),(1,.7),(.9,.9)))]
 def vec(p):return Graph.Vector(p[0],height*p[1])
 def add(structure_complexity='current'):
  nonlocal step
  kind,param=tasks[step]
  if kind=='column':
   x=param;f=face_at(x+.005,.5);a,b=(x,0),(x,1);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));label='EE'
  elif kind=='notch':
   f=face_at(.1,.5);a,b=(0,y-.10),(0,y-.20);ok=Split.SplitFaceSameEdgePath(f,edge_at(f,a),vec(a),vec(b),[vec((.13,y+.06)),vec((.25,y))]);label='SameEdgePath'
  elif kind=='lens':
   a,b=(.13,y+.06),(.25,y);f=face_at(.3,.7);ok=Split.SplitFaceVVPath(f,vertex_at(a),vertex_at(b),[vec((.18,y+.35)),vec((.38,y-.16))]);label='VVPath'
  else:
   a,b,probe=param;f=face_at(*probe);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));label='EE'
  if not ok:raise ValueError('Two-neighbor all native split failed '+str(step))
  B.generation_trace.append({'split_type':label,'sampling_policy':'native concave two-neighbor extension target'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(len(tasks)+1,1,1,seed)
