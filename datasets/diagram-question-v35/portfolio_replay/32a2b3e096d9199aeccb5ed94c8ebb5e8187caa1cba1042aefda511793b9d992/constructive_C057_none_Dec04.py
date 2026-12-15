"""Native boundary-bridge example: line crosses remote regions but no target neighbor.
No filters changed; exposes whether extra collinear overlaps are currently allowed.
"""
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,crossed=2,point_extras=0):
 step=0
 tasks=[('EE',(.25,0),(.25,1),(.5,.5)),('EE',(.75,0),(.75,1),(.8,.5)),('EE',(.25,.5),(.75,.5),(.5,.6)),('EE',(.4,0),(.4,.5),(.5,.3)),('EE',(.6,0),(.6,.5),(.65,.3)),('EE',(.4,.2),(.6,.2),(.5,.3))]
 if point_extras==-2:tasks=tasks[:3]+[('Notch',(.4,.5),(.6,.5),(.5,.3))]
 left=crossed//2;right=crossed-left
 for j in range(1,left):
  x=.25*j/left;tasks.append(('EE',(x,0),(x,1),(x+.005,.5)))
 for j in range(1,right):
  x=.75+.25*j/right;tasks.append(('EE',(x,0),(x,1),(x+.005,.5)))
 extras=[('VE',(.4,.5),(.4,1),(.35,.75)),('VE',(.6,.5),(.6,1),(.65,.75)),('VE',(.4,.2),(.55,0),(.5,.1))]
 if point_extras>0:tasks+=extras[:point_extras]
 def vec(p):return Graph.Vector(*p)
 def add(structure_complexity='current'):
  nonlocal step
  kind,a,b,probe=tasks[step];f=face_at(*probe)
  if kind=='Notch':ok=Split.SplitFaceSameEdgePath(f,edge_at(f,a),vec(a),vec(b),[vec((.4,.2)),vec((.6,.2))])
  else:ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b)) if kind=='EE' else Split.SplitFaceVE(f,vertex_at(a),edge_at(f,b),vec(b))
  if not ok:raise ValueError('Boundary-bridge split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'native boundary bridge feasibility; extra overlap is explicit'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(len(tasks)+1,1,1,seed)
