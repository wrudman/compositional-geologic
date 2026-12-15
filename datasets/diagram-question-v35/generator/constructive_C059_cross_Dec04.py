"""Native split construction with a controlled union boundary and constituents."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed,constituents,edges,tier,n=12):
 rng=np.random.default_rng(seed);step=0;rotation=seed%4;bg=set();bends=edges-4
 ys=np.linspace(0,1,bends+2);xs=np.array([.55+rng.uniform(-.02,.02)]+[.55+(-1)**i*.065+rng.uniform(-.008,.008) for i in range(bends)]+[.55+rng.uniform(-.02,.02)])
 cuts=sorted([j/constituents+rng.uniform(-.015,.015) for j in range(1,constituents)])
 if constituents==6 and edges==12:cuts=[y+rng.uniform(-.005,.005) for y in [1.5/9,2.5/9,4.5/9,6.5/9,7.5/9]]
 def tr(p):
  x,y=p
  for _ in range(rotation):x,y=1-y,x
  return x,y
 def vec(p):return Graph.Vector(*tr(p))
 def locate(x,y):return face_at(*tr((x,y)))
 def add(structure_complexity='current'):
  nonlocal step,bg
  if step==0:
   f=locate(.5,.5);a=(xs[0],0);b=(xs[-1],1)
   if bends:ok=Split.SplitFaceEEPath(f,edge_at(f,tr(a)),edge_at(f,tr(b)),vec(a),vec(b),[vec((x,y)) for x,y in zip(xs[1:-1],ys[1:-1])]);kind='EEPath'
   else:ok=Split.SplitFaceEE(f,edge_at(f,tr(a)),vec(a),edge_at(f,tr(b)),vec(b));kind='EE'
   if ok:bg={locate(.9,.5)}
  elif step<constituents:
   y=cuts[step-1];x=float(np.interp(y,ys,xs));f=locate(.1,min(y+.02,.99));a=(0,y);b=(x,y);ok=Split.SplitFaceEE(f,edge_at(f,tr(a)),vec(a),edge_at(f,tr(b)),vec(b));kind='EE'
  else:
   ok=False;kind='EE'
   for _ in range(100):
    fs=[f for f in bg if f in Split.faces and f.area>.03]
    if not fs:break
    f=fs[int(rng.choice(len(fs),p=np.array([f.area for f in fs])/sum(f.area for f in fs)))];before=set(Split.faces);path=tier=='complex' and rng.random()<.7
    ok=B.RandomlySplitEEPath(f,'current') if path else B.RandomlySplitEE(f)
    if ok:bg.discard(f);bg.update(set(Split.faces)-before);kind=B.last_successful_split['split_type'];break
  if not ok:raise ValueError('C059 native split rejected at step '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C059 controlled union boundary with native constituent and background splits'});step+=1
 with patch.object(B,'AddRandomFace',add):m=B.BuildRandomMap(n,1,1,seed)
 boundaries=[0]+cuts+[1];m.c059_source_labels={locate(.1,(a+b)/2).letter for a,b in zip(boundaries,boundaries[1:])};return m
