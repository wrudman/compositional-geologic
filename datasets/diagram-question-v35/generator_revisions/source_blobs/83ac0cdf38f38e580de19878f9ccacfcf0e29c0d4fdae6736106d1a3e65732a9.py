"""Seven distinct consecutive sides via native corner cuts; protect target."""
from unittest.mock import patch
import numpy as np,math
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed,n=8):
 rng=np.random.default_rng(509070000 if n>8 else seed);step=0;rotation=seed%4;scale=.68
 for _ in range(400000):
  a,b,c,d,e,f=rng.uniform(.08,.92,6)
  if b+.07>=c or d+.07>=e or min(a*b,(1-c)*d,(1-e)*(1-f))<.04:continue
  lengths=sorted([1-a,f,e-d,c-b,math.hypot(a,b),math.hypot(1-c,d),math.hypot(1-e,1-f)])
  if lengths[-1]/lengths[0]>6 or min(y/x for x,y in zip(lengths,lengths[1:]))<1.2:continue
  if max(a,b)/min(a,b)>3 or max(1-c,d)/min(1-c,d)>3 or max(1-e,1-f)/min(1-e,1-f)>3:continue
  if .5/a+.5/b<=1 or .5/(1-c)+.5/d<=1 or .5/(1-e)+.5/(1-f)<=1:continue
  break
 else:raise ValueError('No readable seven-side cut parameters')
 if n>8:rng=np.random.default_rng(seed)
 def tr(p):
  x,y=p;x*=scale;y*=scale
  for _ in range(rotation):x,y=1-y,x
  return x,y
 def add(structure_complexity='current'):
  nonlocal step
  target=face_at(*tr((.5,.5)))
  if step<2:
   pa,pb=([((scale,0),(scale,1)),((0,scale),(scale,scale))][step])
   def rot(p):
    x,y=p
    for _ in range(rotation):x,y=1-y,x
    return x,y
   pa,pb=rot(pa),rot(pb);ok=Split.SplitFaceEE(target,edge_at(target,pa),Graph.Vector(*pa),edge_at(target,pb),Graph.Vector(*pb));kind='EE'
  elif step<5:
   pa,pb=[((0,a),(b,0)),((c,0),(1,d)),((1,e),(f,1))][step-2];pa,pb=tr(pa),tr(pb);ok=Split.SplitFaceEE(target,edge_at(target,pa),Graph.Vector(*pa),edge_at(target,pb),Graph.Vector(*pb));kind='EE'
  else:
   ok=False;kind='EE'
   for _ in range(150):
    fs=[r for r in Split.faces if r.bounded and r is not target and r.area>(.04 if n<=8 else .012)]
    if not fs:break
    r=fs[int(rng.choice(len(fs),p=np.array([f.area for f in fs])/sum(f.area for f in fs)))]
    ok=B.RandomlySplitEEPath(r,'current') if n>8 and rng.random()<.3 else B.RandomlySplitEE(r)
    if ok:kind=B.last_successful_split['split_type'];break
  if not ok:raise ValueError('Seven-side native split failed '+str(step)+' areas '+str([round(r.area,3) for r in Split.faces if r.bounded and r is not target]))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C107 native seven-sided target, protected from background splits','rotation':rotation});step+=1
 with patch.object(B,'AddRandomFace',add),patch.object(Graph,'smallDist',.025),patch.object(Split,'MIN_AREA_THRESHOLD',.008 if n>8 else .02):return B.BuildRandomMap(n,1,1,seed)
