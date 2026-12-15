"""Five incident regions plus one nonincident region using native splits."""
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed):
 step=0
 def add(structure_complexity='current'):
  nonlocal step
  if step==0:f=face_at(.5,.5);a=(0,.5);b=(1,.5);ok=Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b))
  elif step==1:f=face_at(.5,.8);a=(.5,1);b=(.5,.5);ok=Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b))
  elif step==2:f=face_at(.8,.7);p=(1,.8);ok=Split.SplitFaceVE(f,vertex_at((.5,.5)),edge_at(f,p),Graph.Vector(*p))
  elif step==3:f=face_at(.5,.2);p=(.5,0);ok=Split.SplitFaceVE(f,vertex_at((.5,.5)),edge_at(f,p),Graph.Vector(*p))
  else:f=face_at(.1,.9);a=(0,.72);b=(.28,1);ok=Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b))
  if not ok:raise ValueError('Native junction construction rejected')
  B.generation_trace.append({'split_type':'VE' if step in (2,3) else 'EE','sampling_policy':'C079 nonincident distractor'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(6,1,1,seed)
