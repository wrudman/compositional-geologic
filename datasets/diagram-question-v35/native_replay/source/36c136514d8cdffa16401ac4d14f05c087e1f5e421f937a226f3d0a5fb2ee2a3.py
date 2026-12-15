"""Native source-side contact variants; anchors and all task checks are retained."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,vertex_at,edge_at
def build_contacts_modes(seed,answer_mode="mixed",extra_background_split=False,orientation=0,omit_right_contacts=False,add_background_bend=False,warp=None):
 def transform(p):
  x,y=p
  if warp is not None:
   sx,sy=warp;x,y=x+sx*(y-.5)*4*x*(1-x),y+sy*(x-.5)*4*y*(1-y)
  if orientation>=4:x=1-x
  for _ in range(orientation%4):x,y=1-y,x
  return x,y
 original_face_at,original_vertex_at,original_edge_at=face_at,vertex_at,edge_at
 def locate(x,y):return original_face_at(*transform((x,y)))
 def vertex(p):return original_vertex_at(transform(p))
 def edge(f,p):return original_edge_at(f,transform(p))
 def vector(*p):return Graph.Vector(*transform(p))
 rng=np.random.default_rng(seed);lx=.30+rng.uniform(-.003,.003);rx=.70+rng.uniform(-.003,.003);lb=.40+rng.uniform(-.003,.003);lt=.80+rng.uniform(-.003,.003);rb=.20+rng.uniform(-.003,.003);rt=(.72 if answer_mode=="edge_both" else .65)+rng.uniform(-.003,.003);step=0
 def add(structure_complexity='current'):
  nonlocal step
  step+=1
  if omit_right_contacts and step==5:step=7
  kind='VE';bends=0
  if step==1:
   f=locate(.5,.5);pa=(lx,0);pb=(lx,1);path=[(lx,lb),(.36,.55),(.24,.69),(lx,lt)];ok=Split.SplitFaceEEPath(f,edge(f,pa),edge(f,pb),vector(*pa),vector(*pb),[vector(*p) for p in path]);kind='EEPath';bends=4
  elif step==2:
   f=locate(.8,.5);pa=(rx,0);pb=(rx,1);path=[(rx,rb),(.80,.425),(rx,rt)];ok=Split.SplitFaceEEPath(f,edge(f,pa),edge(f,pb),vector(*pa),vector(*pb),[vector(*p) for p in path]);kind='EEPath';bends=3
  elif step in (3,4):
   y=lb if step==3 else lt;f=locate(.1,.6 if step==3 else .9);p=(0,.95 if step==4 and answer_mode=="edge_both" else y);ok=Split.SplitFaceVE(f,vertex((lx,y)),edge(f,p),vector(*p))
  elif step in (5,6):
   y=rb if step==5 else rt;f=locate(.9,.5 if step==5 else .9);p=(1,rt-.24 if step==6 and answer_mode=="point_both" else rt+.10 if step==6 and answer_mode=="edge_both" else y);ok=Split.SplitFaceVE(f,vertex((rx,y)),edge(f,p),vector(*p))
  elif step==7:
   f=locate(.5,.5);ok=Split.SplitFaceVVPath(f,vertex((lx,lb)),vertex((rx,rb)),[vector(.5,.25)]);kind='VVPath';bends=1
  elif step==8:
   f=locate(.5,.6);ok=Split.SplitFaceVV(f,vertex((lx,lt)),vertex((rx,rt)));kind='VV'
  elif step>=10:
   ok=False;kind='EEPath';bends=1
   for attempt in range(100):
    candidates=[f for f in Split.faces if f.bounded and f.area>.04 and len(f.trueVertices)-1!=8]
    if not candidates:break
    chosen=candidates[int(rng.integers(len(candidates)))]
    if B.RandomlySplitEEPath(chosen,'current'):ok=True;break
  else:
   f=locate(.1,.1);pa=(0,.29);pb=(.23,0)
   ok=Split.SplitFaceEEPath(f,edge(f,pa),edge(f,pb),vector(*pa),vector(*pb),[vector(.10,.08)]);kind='EEPath';bends=1
  if not ok:raise ValueError('Native constructive split rejected at step '+str(step))
  B.generation_trace.append({'split_type':kind,'internal_bend_count':bends,'is_path_split':bends>0,'sampling_policy':'native contact core with controlled source-side crossings','answer_mode':answer_mode,'orientation':orientation,'pre_split_warp':warp})
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(11 if add_background_bend else 8 if omit_right_contacts else 10 if extra_background_split else 9,1,1,seed)
