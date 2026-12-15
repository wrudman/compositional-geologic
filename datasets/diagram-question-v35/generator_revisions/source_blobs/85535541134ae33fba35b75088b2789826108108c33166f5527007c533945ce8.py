"""Native interior target with seven point-only neighbors at several contacts."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import build_contacts,face_at

def make_map(seed,n=18):
 original=B.BuildRandomMap;rng=np.random.default_rng(seed);used_contacts=set()
 def intercept(count,*args,**kwargs):
  core=B.AddRandomFace;step=0
  def add(structure_complexity='current'):
   nonlocal step
   if step<8:core(structure_complexity)
   else:
    target=face_at(.5,.5);ok=False;kind='EE'
    if step<11:
     candidates=[]
     for f in Split.faces:
      if not f.bounded or f is target or f.area<.06:continue
      common=set(f.vertices)&set(target.vertices)
      if len(common)==1 and next(iter(common)).num not in used_contacts:candidates.append((f,next(iter(common))))
     rng.shuffle(candidates)
     for f,v in candidates:
      edges=list(f.edges);rng.shuffle(edges)
      for e in edges:
       if e.head is v or e.tail is v:continue
       p=Graph.Vector((e.tail.p.x+e.head.p.x)/2,(e.tail.p.y+e.head.p.y)/2);ok=Split.SplitFaceVE(f,v,e,p)
       if ok:used_contacts.add(v.num);kind='VE';break
      if ok:break
    else:
     for _ in range(120):
      fs=[f for f in Split.faces if f.bounded and f is not target and f.area>.028]
      if not fs:break
      f=fs[int(rng.integers(len(fs)))];ok=B.RandomlySplitEEPath(f,'current') if rng.random()<.6 else B.RandomlySplitEE(f)
      if ok:kind=B.last_successful_split['split_type'];break
    if not ok:raise ValueError('Interior seven-neighbor native split failed '+str(step))
    B.generation_trace.append({'split_type':kind,'sampling_policy':'C098 interior target with distributed contacts'})
   step+=1
  with patch.object(B,'AddRandomFace',add):return original(n,*args,**kwargs)
 with patch.object(B,'BuildRandomMap',intercept):return build_contacts(seed)
