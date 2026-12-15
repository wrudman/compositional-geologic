"""Native splits with three crossed regions and comparable edge counts."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,total=18,n=17):
 scale=.72 if total==18 else .60;step=0;rng=np.random.default_rng(seed);slope=rng.uniform(-.72,.72);orientation=seed%8
 def transform(p):
  x,y=p;y=y+slope*(x-.5)*4*y*(1-y)
  if orientation>=4:x=1-x
  for _ in range(orientation%4):x,y=1-y,x
  return x,y*scale
 def unorient(p):
  x,y=p;y/=scale
  for _ in range(orientation%4):x,y=y,1-x
  if orientation>=4:x=1-x
  return x,y
 def locate(x,y):return face_at(*transform((x,y)))
 def above_line(face):
  return all((lambda p:p[1]>=.5+slope*(p[0]-.5)+.03)(unorient((v.p.x,v.p.y))) for v in face.vertices)
 def add(structure_complexity='current'):
  nonlocal step
  path=[]
  if step==0:f=locate(.5,.5);a=(.2,0);b=(.4,1);path=[(.2,.5),(.4,.5)]
  elif step==1:f=locate(.8,.5);a=(.75,0);b=(.75,1)
  elif step==2:f=locate(.6,.9);a=(.50,1);b=(.75,.6)
  elif step==3 and total==18:
   f=locate(.9,.8);desired=min(.5,.38+.5*slope) if slope>=0 else max(.5,.62+.5*slope)
   low,high=0.,1.
   for _ in range(50):
    mid=(low+high)/2;warped=mid+slope*.5*4*mid*(1-mid)
    if warped<desired:low=mid
    else:high=mid
   a=(.83,0 if slope>=0 else 1);b=(1,(low+high)/2)
  elif step==4 and total==18:
   f=locate(.1,.6);b=transform((0,.3));ok=Split.SplitFaceVE(f,vertex_at(transform((.2,.5))),edge_at(f,b),Graph.Vector(*b))
   if not ok:raise ValueError('C113 identifying VE rejected')
   B.generation_trace.append({'split_type':'VE','sampling_policy':'C113 source identification'});step+=1;return
  elif step==5 and total==18:f=locate(.6,.2);a=(.5,0);b=(.75,.25)
  else:
   for _ in range(150):
    fs=[f for f in Split.faces if f.bounded and f.area>.04 and above_line(f)]
    if not fs:raise ValueError('No non-crossed background region')
    if B.RandomlySplitEE(fs[int(rng.integers(len(fs)))]):B.generation_trace.append(dict(B.last_successful_split,sampling_policy='C113 background only'));step+=1;return
   raise ValueError('C113 background split limit')
  a,b=transform(a),transform(b);path=[transform(p) for p in path]
  ea,eb=edge_at(f,a),edge_at(f,b);ok=Split.SplitFaceEEPath(f,ea,eb,Graph.Vector(*a),Graph.Vector(*b),[Graph.Vector(*p) for p in path]) if path else Split.SplitFaceEE(f,ea,Graph.Vector(*a),eb,Graph.Vector(*b))
  if not ok:raise ValueError('C113 native split rejected '+str(step))
  B.generation_trace.append({'split_type':'EEPath' if path else 'EE','sampling_policy':'C113 comparable counts','source_slope':slope,'orientation':orientation,'endpoints':[a,b],'path':path});step+=1
 core_add=add;core_steps=6 if total==18 else 3;phase=0
 def reserved_add(structure_complexity='current'):
  nonlocal phase
  if phase==0:
   f=face_at(.5,.5);a=(0,scale);b=(1,scale);ok=Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b))
   if not ok:raise ValueError('C113 reserved band failed')
   B.generation_trace.append({'split_type':'EE','sampling_policy':'C113 reserved background'})
  elif phase<=core_steps:core_add(structure_complexity)
  else:
   ok=False
   for _ in range(100):
    fs=[f for f in Split.faces if f.bounded and f.area>.040001 and min(v.p.y for v in f.vertices)>=scale-1e-8]
    if not fs:raise ValueError('C113 background exhausted')
    f=max(fs,key=lambda f:f.area);ok=B.RandomlySplitEEPath(f,'current') if phase%4==0 else B.RandomlySplitEE(f)
    if ok:B.generation_trace.append(dict(B.last_successful_split,sampling_policy='C113 reserved background'));break
   if not ok:raise ValueError('C113 background failed')
  phase+=1
 with patch.object(B,'AddRandomFace',reserved_add):return B.BuildRandomMap(n,1,1,seed)
