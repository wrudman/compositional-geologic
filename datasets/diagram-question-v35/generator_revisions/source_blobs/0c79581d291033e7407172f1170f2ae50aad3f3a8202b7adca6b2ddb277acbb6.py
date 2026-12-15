"""Native two-neighbor target with a concave neighbor crossed beyond the source."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,n,tier,request,variant=0):
 crossed=2
 rng=np.random.default_rng(seed);y=.5+float(rng.uniform(-.006,.006));step=0;cap=.46;cuts=[] if crossed==2 else [cap+j*(1-cap)/(crossed-2) for j in range(crossed-2)]
 tasks=[('column',x) for x in cuts]+[('notch',None),('lens',None)]
 # Reserve a compact lower-right rectangle and split the upper-right corner.
 levels=np.linspace(.16,.66,n-3)+rng.uniform(-.003,.003,n-3)
 for t in levels:tasks.append(('corner',((t,1),(1,t),(.97,.97))))
 # Split each diagonal band across its long dimension.
 for i in range(0):
  lo,hi=levels[i:i+2];x=(1+hi)/2
  tasks.append(('corner',((x,1+lo-x),(x,1+hi-x),(x,1+(lo+hi)/2-x))))
 # Lower-right background below the supporting line.
 tasks.append(('corner',((.68,0),(1,.115),(.9,.04))))
 for i in range(0):
  lo,hi=levels[i:i+2];x=hi+.19
  tasks.append(('corner',((x,1+lo-x),(x,1+hi-x),(x,1+(lo+hi)/2-x))))
 tasks=tasks[:n-1]
 def vec(p):return Graph.Vector(*p)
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
   a,b,probe=param;f=face_at(*probe)
   total=round(2.5*n)-4
   count=total//(n-3)+int(step-2<total%(n-3))
   points=[]
   for k in range(1,count+1):
    t=k/(count+1);shift=.040*(-1)**k
    points.append(vec(((1-t)*a[0]+t*b[0]+shift,(1-t)*a[1]+t*b[1]+shift)))
   ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),points);label='EEPath'

  if not ok:raise ValueError('Two-neighbor all native split failed '+str(step))
  B.generation_trace.append({'split_type':label,'sampling_policy':'native concave two-neighbor extension target'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(len(tasks)+1,1,1,seed)
