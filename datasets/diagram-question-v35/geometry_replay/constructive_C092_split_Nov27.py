"""Varied native split constructions with isolated collinear vertex hits.
All locations are supplied to native splits; no post-split coordinate changes.
"""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed,mode,region_count=5,hit_count=1):
 rng=np.random.default_rng(seed);y=rng.uniform(.42,.58);slope=rng.uniform(-.7,.7);left=rng.uniform(.35,.40);right=rng.uniform(.54,.59);step=0;orientation=seed%8
 def transform(p):
  x,z=p
  if orientation>=4:x=1-x
  for _ in range(orientation%4):x,z=1-z,x
  return x,z
 def line(x):return y+slope*(x-.5)
 def add(structure_complexity='current'):
  nonlocal step
  if step==0:
   query=(.5,.5);a=(left,0);b=(right,1);path=[(left,line(left)),(right,line(right))]
  elif step==1:
   query=(.1,.5);a=(0,.12);b=(0,.9);path=[(.19,line(.19))]
  elif step==2 and hit_count>=2:
   query=(.85,.5)
   if hit_count==2:a=(.80,0);b=(.91,1);path=[(.74,line(.74))]
   else:a=(.62,0);b=(.98,0);path=[(.69,line(.69)),(.78,.18),(.87,line(.87))]
  else:
   for attempt in range(150):
    fs=[f for f in Split.faces if f.bounded and f.area>.06]
    f=fs[int(rng.integers(len(fs)))];kind=str(rng.choice(['EE','VE','VV']));fn={'EE':B.RandomlySplitEE,'VE':B.RandomlySplitVE,'VV':B.RandomlySplitVV}[kind]
    if fn(f):
     B.generation_trace.append(dict(B.last_successful_split,sampling_policy='directed C092 native background'));step+=1;return
   raise ValueError('Native background split limit')
  f=face_at(*transform(query));a,b=transform(a),transform(b);path=[transform(p) for p in path];ea,eb=edge_at(f,a),edge_at(f,b);kind='SameEdgePath' if ea is eb else 'EEPath'
  ok=Split.SplitFaceSameEdgePath(f,ea,Graph.Vector(*a),Graph.Vector(*b),[Graph.Vector(*p) for p in path]) if ea is eb else Split.SplitFaceEEPath(f,ea,eb,Graph.Vector(*a),Graph.Vector(*b),[Graph.Vector(*p) for p in path])
  if not ok:raise ValueError('Native directed split rejected')
  B.generation_trace.append({'split_type':kind,'internal_bend_count':len(path),'is_path_split':True,'sampling_policy':'directed C092 isolated collinear vertex','construction_family':'hits on both sides' if hit_count>=2 else 'single left-side hit','orientation':orientation,'slope':slope,'endpoints':[a,b],'path':path});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(region_count,1,1,seed)
