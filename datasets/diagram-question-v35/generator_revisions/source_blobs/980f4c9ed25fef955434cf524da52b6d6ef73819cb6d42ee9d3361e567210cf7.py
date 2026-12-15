"""Native split-only maps for testing newly adopted summed boundary workloads.
No task/filter or structural-category definitions are changed.
"""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,pieces=3,total=24,n=12,asymmetric=False,varied_turns=False,mark_bends=False,target_top=.82):
 rng=np.random.default_rng(seed);step=0;rotation=seed%4;top=target_top;target_splits=pieces-1;bg=set();markers=[]
 bends=[(total-8)//2] if pieces==2 else [2,(total-12)//2-2]
 def tr(p):
  x,y=p
  for _ in range(rotation):x,y=1-y,x
  return x,y
 def vec(p):return Graph.Vector(*tr(p))
 def locate(p):return face_at(*tr(p))
 def add(structure_complexity='current'):
  nonlocal step,bg
  kind='EEPath'
  if step==0:
   f=locate((.5,.5));a=(0,top);b=(1,top);ok=Split.SplitFaceEE(f,edge_at(f,tr(a)),vec(a),edge_at(f,tr(b)),vec(b));kind='EE';bg={locate((.5,.95))}
  elif step<=target_splits:
   j=step-1;k=bends[j];x=(j+1)/pieces;f=locate((x+.04,.3));a=(x,0);b=(x,top)
   if pieces==3 and j==0:path=[(x-.07,.43),(x+.07,.43)]
   elif pieces==2 and asymmetric:
    a=(.1,0);b=(1,.75*top);path=[(.1+.9*(i+1)/(k+1)+(-1)**i*.035,.75*top*(i+1)/(k+1)) for i in range(k)]
   else:path=[(x+(-1)**i*(rng.uniform(.035,.105) if varied_turns else .065+rng.uniform(-.008,.008)),top*(i+1)/(k+1)) for i in range(k)]
   ok=Split.SplitFaceEEPath(f,edge_at(f,tr(a)),edge_at(f,tr(b)),vec(a),vec(b),[vec(p) for p in path])
   if mark_bends and j==target_splits-1:markers.extend(path)
  elif mark_bends and step<=target_splits+len(markers):
   point=markers[step-target_splits-1];f=locate((point[0]-.018,point[1]));v=vertex_at(tr(point));ok=False;kind='VE'
   for _ in range(100):
    eligible=[e for e in f.edges if v not in (e.tail,e.head)]
    if not eligible:break
    e=eligible[int(rng.integers(len(eligible)))];t=float(rng.uniform(.2,.8));q=Graph.Vector(e.tail.p.x+t*(e.head.p.x-e.tail.p.x),e.tail.p.y+t*(e.head.p.y-e.tail.p.y));ok=Split.SplitFaceVE(f,v,e,q)
    if ok:break
  else:
   ok=False;kind='EE'
   for _ in range(100):
    fs=[f for f in bg if f in Split.faces and f.area>.018]
    if not fs:break
    f=max(fs,key=lambda f:f.area);before=set(Split.faces);ok=B.RandomlySplitEE(f)
    if ok:bg.discard(f);bg.update(set(Split.faces)-before);kind=B.last_successful_split['split_type'];break
  if not ok:raise ValueError('Summed boundary workload native split failed at '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'controlled boundary-count targets with reserved background'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
