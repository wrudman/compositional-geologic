"""Native 6/8/6 crossed-region edge counts with one uniquely named source edge."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,n=8,winner_end=False):
 rng=np.random.default_rng(seed);step=0;rotation=seed%4;bg=set();y=.43+float(rng.uniform(-.012,.012));a=(1/3-.07,y);b=(1/3+.07,y)
 def tr(p):
  x,y=p
  for _ in range(rotation):x,y=1-y,x
  return x,y
 def vec(p):return Graph.Vector(*tr(p))
 def locate(p):return face_at(*tr(p))
 def add(structure_complexity='current'):
  nonlocal step,bg
  if step==0:
   f=locate((.5,.5));p,q=(0,.82),(1,.82);ok=Split.SplitFaceEE(f,edge_at(f,tr(p)),vec(p),edge_at(f,tr(q)),vec(q));kind='EE';bg={locate((.5,.95))}
  elif step in [1,2]:
   x=step/3;f=locate((x+.04,.3));p,q=(x,0),(x,.82);path=[a,b] if step==1 else ([] if winner_end else [(x-.06,.27),(x+.06,.56)])
   ok=Split.SplitFaceEEPath(f,edge_at(f,tr(p)),edge_at(f,tr(q)),vec(p),vec(q),[vec(z) for z in path]) if path else Split.SplitFaceEE(f,edge_at(f,tr(p)),vec(p),edge_at(f,tr(q)),vec(q));kind='EEPath' if path else 'EE'
  elif step==3:
   f=locate((.1,.4));p=(0,.20);path=[(.20,.30),(.15,.36),(.125,.23),(.075,.30)] if winner_end else [(.20,.29),(.10,.34)];ok=Split.SplitFaceVEPath(f,vertex_at(tr(a)),edge_at(f,tr(p)),vec(p),[vec(z) for z in path]);kind='VEPath'
  elif step==4:
   f=locate((.1,.6));p=(0,.66);ok=Split.SplitFaceVE(f,vertex_at(tr(b)),edge_at(f,tr(p)),vec(p));kind='VE'
  elif step==5 and winner_end:
   f=locate((.9,.6));p,q=(.8,.82),(1,.65);ok=Split.SplitFaceEEPath(f,edge_at(f,tr(p)),edge_at(f,tr(q)),vec(p),vec(q),[vec((.85,.70))]);kind='EEPath'
  else:
   ok=False;kind='EE'
   for _ in range(100):
    fs=[f for f in bg if f in Split.faces and f.area>.025]
    if not fs:break
    f=max(fs,key=lambda f:f.area);before=set(Split.faces);ok=B.RandomlySplitEE(f)
    if ok:bg.discard(f);bg.update(set(Split.faces)-before);break
  if not ok:raise ValueError('C113 controlled twenty-edge split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'native unique source edge with three crossed counts 6/8/6'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
