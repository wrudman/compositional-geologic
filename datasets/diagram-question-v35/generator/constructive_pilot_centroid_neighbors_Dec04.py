"""Native same-N alternative to the seven centroid-neighbor construction.
Extra turns stay outside the inner clipped neighbor polygons.
"""
import math
from unittest.mock import patch
import Graph,Split,BuildRandomMap as B,numpy as np
from constructive_centroid_neighbors_Dec04 import make_map as original_map

def make_map(seed,tier,n=14,neighbors=7):
 base_map=original_map
 if neighbors==5:
  from constructive_five_centroid_neighbors_Dec05 import make_map as base_map
 elif neighbors!=7:raise ValueError("Only five or seven neighbors supported")
 original=Split.SplitFaceEEPath;calls=0
 def curved(face,ea,eb,pa,pb,path):
  nonlocal calls
  calls+=1
  if calls==1 and tier=='complex' and len(path)==1:
   c=path[0];dx,dy=pa.x-c.x,pa.y-c.y;length=math.hypot(dx,dy);ux,uy=dx/length,dy/length
   path=[Graph.Vector(c.x+ux*.42-uy*.055,c.y+uy*.42+ux*.055),Graph.Vector(c.x+ux*.30,c.y+uy*.30),c]
  return original(face,ea,eb,pa,pb,path)
 original_build=B.BuildRandomMap
 def grow(_n,x,y,build_seed,*args,**kwargs):
  original_add=B.AddRandomFace;step=0;rng=np.random.default_rng(seed);phase=float(rng.uniform(.15,.5));rng=np.random.default_rng(seed+9)
  def add(structure_complexity='current'):
   nonlocal step
   if step<2*neighbors-1:original_add(structure_complexity)
   else:
    from constructive_HK_contact_examples_Nov27 import face_at
    from pilot_background_proposals_Dec04 import split_background
    target=face_at(.5+.05*math.cos(phase+math.pi/neighbors),.5+.05*math.sin(phase+math.pi/neighbors));vs=set(target.vertices);protected={f for f in Split.faces if f.bounded and (f is target or bool(vs & set(f.vertices)))};ok=False
    for _ in range(120):
     fs=sorted([f for f in Split.faces if f.bounded and f not in protected and f.area>.02],key=lambda f:-f.area)
     if not fs:break
     f=fs[0] if rng.random()<.8 else fs[int(rng.integers(len(fs)))];ok=split_background(f,path=tier=='complex' and rng.random()<.4)
     if ok:break
    if not ok:raise ValueError('Protected centroid-neighbor background proposal failed')
    B.generation_trace.append({'split_type':'EE','sampling_policy':'native background beyond protected centroid neighbors'})
   step+=1
  with patch.object(B,'AddRandomFace',add):return original_build(n,x,y,build_seed,*args,**kwargs)
 with patch.object(Split,'SplitFaceEEPath',curved),patch.object(B,'BuildRandomMap',grow):return base_map(seed)
