"""Native two-contact layout: three point-only neighbors at each frame endpoint."""
from unittest.mock import patch
import math,numpy as np
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,n=8):
 rng=np.random.default_rng(seed);h=.20+rng.uniform(-.025,.025);angles=[math.radians(a+rng.uniform(-1,1)) for a in [25,45,65]];right_angles=[math.radians(a+rng.uniform(-1,1)) for a in [110,135,160]];step=0;rotation=seed%4
 def tr(p):
  x,y=p
  for _ in range(rotation):x,y=1-y,x
  return x,y
 def vec(p):return Graph.Vector(*tr(p))
 def add(structure_complexity='current'):
  nonlocal step
  if step==0:
   a,b=(0,h),(1,h);f=face_at(*tr((.5,h)));ok=Split.SplitFaceEE(f,edge_at(f,tr(a)),vec(a),edge_at(f,tr(b)),vec(b));kind='EE'
  elif step<=3:
   theta=angles[step-1];dx,dy=math.cos(theta),math.sin(theta);t=min(1/dx,(1-h)/dy);end=(t*dx,h+t*dy);f=face_at(*tr((.03*dx,h+.03*dy)));ok=Split.SplitFaceVE(f,vertex_at(tr((0,h))),edge_at(f,tr(end)),vec(end));kind='VE'
  elif step<=6:
   theta=right_angles[step-4];dx,dy=math.cos(theta),math.sin(theta);slope=math.tan(angles[0]);t=slope/(dy-slope*dx);end=(1+t*dx,h+t*dy);f=face_at(*tr((1+.03*dx,h+.03*dy)));ok=Split.SplitFaceVE(f,vertex_at(tr((1,h))),edge_at(f,tr(end)),vec(end));kind='VE'
  else:
   ok=False;kind='EE'
   for _ in range(150):
    target=face_at(*tr((.5,h/2)));fs=[f for f in Split.faces if f.bounded and f is not target and f.area>.028]
    if not fs:break
    f=fs[int(rng.integers(len(fs)))];ok=B.RandomlySplitEEPath(f,'current') if rng.random()<.6 else B.RandomlySplitEE(f)
    if ok:kind=B.last_successful_split['split_type'];break
  if not ok:raise ValueError('Distributed native contact split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C098 two separated frame contact groups','rotation':rotation});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
