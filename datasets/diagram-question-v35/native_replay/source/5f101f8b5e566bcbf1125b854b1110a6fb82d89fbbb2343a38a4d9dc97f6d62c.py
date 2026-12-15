"""Native six-crossing construction with controlled point-neighbor answers 0--3."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at as base_face_at,edge_at as base_edge_at,vertex_at as base_vertex_at

def make_map(seed,neighbors=4,answer_count=0,height=.55):
 def face_at(x,y):return base_face_at(x,height*y)
 def edge_at(face,p):return base_edge_at(face,(p[0],height*p[1]))
 def vertex_at(p):return base_vertex_at((p[0],height*p[1]))
 rng=np.random.default_rng(seed);y=.5+float(rng.uniform(-.006,.006));L=.15;R=.85;left=.35;right=.65;low=.05;high=y+.08
 yl=low if answer_count in [1,2,3] else high;yr=low if answer_count in [2,3] else high
 near=3 if answer_count==3 else 2;remote=6-near;nl=remote//2;nr=remote-nl
 tasks=[('EE',(L,0),(L,1),(.5,.5)),('EE',(R,0),(R,1),(.9,.5)),('EEPath',(L,yl),(R,yr),(.5,.7),[(left,y),(right,y)]),('VE',(left,y),(left,0),(.5,.2)),('VE',(right,y),(right,0),(.6,.2)),('EE',(left,.30),(right,.30),(.5,.4)),('VE',(left,y),(left,1),(.25,.8)),('VE',(right,y),(right,1),(.75,.8)),('VE',(left,.30),(.45,0),(.5,.1))]
 if answer_count!=3:tasks.append(('VE',(right,.30),(.55,0),(.6,.05)))
 if answer_count==3:tasks.append(('VEPath',(left,y),(L,.70),(.23,.7),[(.25,y-.05)]))
 if neighbors==4 and answer_count==3:tasks.append(('EE',(L,.75),(left,.75),(.25,.9)))
 if neighbors==7:
  tasks += ([('VE',(left,y),(L,.94),(.25,.9)),('VE',(right,y),(R,.70),(.75,.65)),('VE',(right,y),(R,.94),(.75,.9))] if answer_count==3 else [('VE',(left,y),(L,.70),(.23,.65)),('VE',(left,y),(L,.94),(.25,.9)),('VE',(right,y),(R,.78),(.75,.75))])
 for j in range(1,nl):
  x=L*j/nl;tasks.append(('EE',(x,0),(x,1),(x+.005,.5)))
 for j in range(1,nr):
  x=R+(1-R)*j/nr;tasks.append(('EE',(x,0),(x,1),(x+.005,.5)))
 step=0
 def vec(p):return Graph.Vector(p[0],height*p[1])
 def add(structure_complexity='current'):
  nonlocal step
  task=tasks[step];kind,a,b,probe=task[:4];f=face_at(*probe)
  if kind=='EE':ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b))
  elif kind=='VE':ok=Split.SplitFaceVE(f,vertex_at(a),edge_at(f,b),vec(b))
  elif kind=='EEPath':ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(z) for z in task[4]])
  else:ok=Split.SplitFaceVEPath(f,vertex_at(a),edge_at(f,b),vec(b),[vec(z) for z in task[4]])
  if not ok:raise ValueError('Controlled C099 split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'native point-neighbor count and line-crossing count controls'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(len(tasks)+1,1,1,seed)
