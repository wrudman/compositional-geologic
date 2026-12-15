"""A six-sided interior target, six edge neighbors, native splits only."""
from unittest.mock import patch
import numpy as np,math
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,tier,n=12,geometry_seed=None):
 rng=np.random.default_rng(seed if geometry_seed is None else geometry_seed);step=0
 for _ in range(40000):
  lb=(rng.uniform(.22,.42),rng.uniform(.10,.32));lm=(rng.uniform(.10,.25),rng.uniform(.4,.65));lt=(rng.uniform(.22,.42),rng.uniform(.72,.92));rb=(rng.uniform(.58,.78),rng.uniform(.08,.30));rm=(rng.uniform(.75,.90),rng.uniform(.35,.62));rt=(rng.uniform(.58,.78),rng.uniform(.72,.92));poly=[lb,rb,rm,rt,lt,lm];ls=sorted(math.dist(a,b) for a,b in zip(poly,poly[1:]+poly[:1]))
  if min(b/a for a,b in zip(ls,ls[1:]))<1.2:continue
  break
 else:raise ValueError('No separated six-edge lengths')
 if geometry_seed is not None:rng=np.random.default_rng(seed)
 def vec(p):return Graph.Vector(*p)
 def ve(f,p,end):return Split.SplitFaceVE(f,vertex_at(p),edge_at(f,end),vec(end))
 def add(structure_complexity='current'):
  nonlocal step
  kind='VE'
  if step<2:
   path=[lb,lm,lt] if step==0 else [rb,rm,rt];a=(path[0][0],0);b=(path[-1][0],1);f=face_at(.5,.5) if step==0 else face_at(.95,.5);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(p) for p in path]);kind='EEPath'
  elif step==2:ok=Split.SplitFaceVV(face_at(.5,.5),vertex_at(lb),vertex_at(rb));kind='VV'
  elif step==3:ok=Split.SplitFaceVV(face_at(.5,.6),vertex_at(lt),vertex_at(rt));kind='VV'
  elif step==4:ok=ve(face_at(.05,lm[1]),lm,(0,lm[1]))
  elif step==5:ok=ve(face_at(.95,rm[1]),rm,(1,rm[1]))
  else:
   target=face_at(.5,.5);ok=False
   for _ in range(80):
    fs=[f for f in Split.faces if f.bounded and f is not target and f.area>.04]
    if not fs:break
    f=fs[int(rng.integers(len(fs)))];eligible=[e for e in f.edges if e.reverse.leftFace is not target]
    if len(eligible)<2:continue
    ea,eb=[eligible[j] for j in rng.choice(len(eligible),2,replace=False)];ta,tb=rng.uniform(.25,.75,2)
    pa=Graph.Vector(ea.tail.p.x+ta*(ea.head.p.x-ea.tail.p.x),ea.tail.p.y+ta*(ea.head.p.y-ea.tail.p.y));pb=Graph.Vector(eb.tail.p.x+tb*(eb.head.p.x-eb.tail.p.x),eb.tail.p.y+tb*(eb.head.p.y-eb.tail.p.y))
    path=tier=='complex' and rng.random()<.6
    ok=Split.SplitFaceEEPath(f,ea,eb,pa,pb,B.RandomPath(f,pa,pb,'current')) if path else Split.SplitFaceEE(f,ea,pa,eb,pb)
    if ok:B.RecordSuccessfulSplit('EEPath' if path else 'EE')
    if ok:kind=B.last_successful_split['split_type'];break
  if not ok:raise ValueError('C121 native split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C121 irregular interior six-sided target and native background'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
