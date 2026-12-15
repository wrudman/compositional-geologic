"""Six separated contact heights using native path and vertex splits."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,n=11,tier='simple',neighbors=4):
 step=0;rng=np.random.default_rng(seed);rot=2*(seed%2)
 def tr(p):
  x,y=p
  x+=.018*np.sin(seed*.73)*np.sin(np.pi*x)
  y+=.018*np.cos(seed*.39)*np.sin(np.pi*y)
  for _ in range(rot):x,y=1-y,x
  return x,y
 def vec(p):return Graph.Vector(*tr(p))
 def locate(x,y):return face_at(*tr((x,y)))
 def ee(f,a,b,path=None):
  return Split.SplitFaceEEPath(f,edge_at(f,tr(a)),edge_at(f,tr(b)),vec(a),vec(b),[vec(p) for p in path]) if path else Split.SplitFaceEE(f,edge_at(f,tr(a)),vec(a),edge_at(f,tr(b)),vec(b))
 def ve(f,a,b):return Split.SplitFaceVE(f,vertex_at(tr(a)),edge_at(f,tr(b)),vec(b))
 def add(structure_complexity='current'):
  nonlocal step
  kind='VE'
  if neighbors==4 and step in (3,4):step=5
  if step==0:ok=ee(locate(.5,.5),(.30,0),(.30,1),([(.30,.25),(.41,.36),(.42,.50),(.24,.65),(.30,.82)] if tier=='complex' else [(.30,.25),(.42,.50),(.30,.82)]));kind='EEPath'
  elif step==1:ok=ee(locate(.9,.5),(.62,0),(.62,1),[(.62,.08),(.82,.65),(.62,.92)]);kind='EEPath'
  elif step==2:ok=ve(locate(.1,.2),(.30,.25),(0,.25))
  elif step==3:ok=ve(locate(.1,.9),(.30,.82),(0,.82))
  elif step==4:ok=ve(locate(.9,.05),(.62,.08),(1,.08))
  elif step==5:ok=ve(locate(.9,.97),(.62,.92),(1,.92))
  elif step==6:ok=Split.SplitFaceVVPath(locate(.5,.4),vertex_at(tr((.30,.25))),vertex_at(tr((.62,.08))),[vec((.45,.12))]);kind='VVPath'
  elif step==7:ok=Split.SplitFaceVV(locate(.5,.6),vertex_at(tr((.30,.82))),vertex_at(tr((.62,.92))));kind='VV'
  elif step==8:ok=ve(locate(.1,.5),(.42,.5),(0,.40))
  elif step==9:ok=ve(locate(.1,.57),(.42,.5),(0,.60))
  elif step==10:ok=ve(locate(.95,.65),(.82,.65),(1,.55))
  elif step==11:ok=ve(locate(.95,.74),(.82,.65),(1,.80))
  else:
   ok=False;target=locate(.5,.5)
   for _ in range(100):
    fs=[f for f in Split.faces if f.bounded and f is not target and f.area>.04]
    if not fs:break
    f=fs[int(rng.integers(len(fs)))];ok=B.RandomlySplitEEPath(f,'current') if tier=='complex' and rng.random()<.7 else B.RandomlySplitEE(f)
    if ok:kind=B.last_successful_split['split_type'];break
  if not ok:raise ValueError('C100 six-contact native construction failed at '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C100 six distinct separated contact heights','rotation':rot});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
