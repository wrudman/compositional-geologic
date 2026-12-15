"""Native interior source bump; six edge-neighbors all crossed by its line."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,neighbors=6,unique_source=False,crossed_goal=None):
 rng=np.random.default_rng(seed);step=0;delta=float(rng.uniform(-.004,.004));p=(.40,.28+delta);q=(.46,.36+delta);ys=[.20,.50,.70,.85] if neighbors==6 else [.20,.70];path=[(.16,.20),p,q,(.30,.50)];marker=(1,.08)
 tasks=[('path',None),('marker',None)]+[('horizontal',y) for y in ys]
 if unique_source:tasks=[('path',None),('marker',None),('horizontal',.20),('source_corner',None)]+[('horizontal',y) for y in ([.74,.84,.92] if neighbors==7 else [] if neighbors==4 else [.80,.92])]
 if unique_source and neighbors==4 and crossed_goal==7:tasks += [('far_upper',x) for x in [.738,.86]]+[('middle_upper',None)]
 if neighbors==4 and not unique_source:tasks += [('remote',(.55,.70)),('remote',(.85,1.0))]
 def vec(z):return Graph.Vector(*z)
 def add(structure_complexity='current'):
  nonlocal step
  kind,param=tasks[step]
  if kind=='path':
   f=face_at(.5,.5);a,b=(.12,0),(.30,1);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(z) for z in path]);label='EEPath'
  elif kind=='marker':
   f=face_at(.8,.5);ok=Split.SplitFaceVE(f,vertex_at(p),edge_at(f,marker),vec(marker));label='VE'
  elif kind=='source_corner':
   f=face_at(.7,.6);end=(1,.48);ok=Split.SplitFaceVEPath(f,vertex_at(q),edge_at(f,end),vec(end),[vec((.53,.58))]);label='VEPath'
  elif kind=='middle_upper':
   a,b=(.738,.81),(.86,.81);f=face_at(.80,.85);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));label='EE'
  elif kind=='far_upper':
   x=param;bottom=.58+(x-.53)*(.48-.58)/(1-.53);a,b=(x,bottom),(x,1);f=face_at(x+.004,(bottom+1)/2);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));label='EE'
  elif kind=='remote':
   x,top=param;bottom=p[1]+(x-p[0])*(marker[1]-p[1])/(1-p[0]) if top==.70 else .70;a,b=(x,bottom),(x,top);f=face_at(x+.01,(bottom+top)/2);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));label='EE'
  else:
   y=param;a=(.16,y) if y==.20 else (.30,y);b=(p[0]+(y-p[1])*(1-p[0])/(marker[1]-p[1]),y) if y==.20 else (1,y)
   f=face_at(a[0]+.03,y+.001)
   if y in [.20,.50]:ok=Split.SplitFaceVE(f,vertex_at(a),edge_at(f,b),vec(b));label='VE'
   else:ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));label='EE'
  if not ok:raise ValueError('C120 all-neighbor native split failed '+str(step))
  B.generation_trace.append({'split_type':label,'sampling_policy':'native source bump with controlled edge-neighbor crossing'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(len(tasks)+1,1,1,seed)
